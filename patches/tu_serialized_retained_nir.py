#!/usr/bin/env python3
"""Store retained graphics-pipeline-library NIR as compact serialized blobs.

The transform is the header half of the serialized retained-NIR change.
The paired tu_pipeline.cc patch serializes retained post-link NIR when a
pipeline library is created and deserializes it only when a later LTO pipeline
needs the shader. This avoids keeping large live ralloc NIR trees resident.
"""

from pathlib import Path
import re
import sys

TARGET = Path("src/freedreno/vulkan/tu_pipeline.h")
MARKER = "DX29 retained NIR serialized storage"
SERIALIZED = """struct tu_serialized_nir
{
   void *data;
   size_t size;
};

"""
NIR_SHADERS_RE = re.compile(
    r"struct tu_nir_shaders\n\{\n"
    r"   struct vk_pipeline_cache_object base;\n\n"
    r"   /\* This is optional, and is only filled out when a library pipeline is\n"
    r"    \* compiled with RETAIN_LINK_TIME_OPTIMIZATION_INFO\.\n"
    r"    \*/\n"
    r"   nir_shader \*nir\[(\w+)\];\n\};"
)
LIBRARY_NIR_RE = re.compile(
    r"(   struct \{\n)      nir_shader \*nir;(\n      struct tu_shader_key key;\n)"
)
NEW_NIR_SHADERS = (
    "struct tu_nir_shaders\n"
    "{\n"
    "   struct vk_pipeline_cache_object base;\n\n"
    "   /* This is optional, and is only filled out when a library pipeline is\n"
    "    * compiled with RETAIN_LINK_TIME_OPTIMIZATION_INFO.\n"
    "    *\n"
    "    * Keep retained NIR serialized: live NIR uses multiple 32 KiB ralloc\n"
    "    * slabs per shader and can consume excessive mappings when apps retain\n"
    "    * large numbers of pipeline libraries.\n"
    "    */\n"
    "   struct tu_serialized_nir nir[\\1];\n"
    "};"
)
NEW_LIBRARY_NIR = r"\1      struct tu_serialized_nir nir;\2"


def apply_to_source(source: str) -> str:
    marker_count = source.count(MARKER)
    type_count = source.count("struct tu_serialized_nir")
    if marker_count or type_count:
        if (marker_count == 1 and type_count == 3 and
                "struct tu_serialized_nir nir[" in source and
                "struct tu_serialized_nir nir;" in source):
            return source
        raise SystemExit("Serialized retained NIR: partial or corrupted marker state")

    nir_matches = list(NIR_SHADERS_RE.finditer(source))
    library_matches = list(LIBRARY_NIR_RE.finditer(source))
    if len(nir_matches) != 1 or len(library_matches) != 1:
        raise SystemExit(
            "Serialized retained NIR: expected exactly one retained-NIR array "
            f"and one library-NIR member (array={len(nir_matches)}, "
            f"library={len(library_matches)})"
        )

    count = nir_matches[0].group(1)
    replacement = NEW_NIR_SHADERS.replace(chr(92) + "1", count)
    result = source.replace(nir_matches[0].group(0), SERIALIZED + replacement, 1)
    result = LIBRARY_NIR_RE.sub(NEW_LIBRARY_NIR, result, count=1)
    result = result.replace(
        "struct tu_serialized_nir",
        "/* " + MARKER + " */\nstruct tu_serialized_nir",
        1,
    )

    if (result.count(MARKER) != 1 or
            result.count("struct tu_serialized_nir") != 3 or
            result.count("nir_shader *nir[") != 0 or
            result.count("nir_shader *nir;") != 0):
        raise SystemExit("Serialized retained NIR: post-write verification failed")
    return result


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"Serialized retained NIR: Mesa header missing: {exc.filename}")

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("Serialized retained NIR: persisted-state verification failed")

    print("Serialized retained NIR: PASS (pipeline-library retained NIR stored as blobs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
