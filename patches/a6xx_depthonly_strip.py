#!/usr/bin/env python3
"""A6xx-only depth-only pre-raster output stripping experiment."""

from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_shader.cc")
MARKER = "DX29 A6xx depth-only output stripping"
FUNCTION_ANCHOR = "VkResult\ntu_compile_shaders("
LINK_ANCHOR = "   tu_link_shaders(device, nir, MESA_SHADER_STAGES);\n"
HELPER = "/* DX29 A6xx depth-only output stripping.\n * Depth-only pipelines have no fragment shader to consume user varyings.\n * Keep built-in outputs used by fixed-function rasterization and view setup.\n */\nstatic bool\ndx29_a6xx_depthonly_strip_store(nir_builder *b, nir_intrinsic_instr *intr,\n                                void *data)\n{\n   (void)b;\n   (void)data;\n\n   if (intr->intrinsic != nir_intrinsic_store_output &&\n       intr->intrinsic != nir_intrinsic_store_per_view_output)\n      return false;\n\n   unsigned loc = nir_intrinsic_io_semantics(intr).location;\n   switch (loc) {\n   case VARYING_SLOT_POS:\n   case VARYING_SLOT_PSIZ:\n   case VARYING_SLOT_CLIP_DIST0:\n   case VARYING_SLOT_CLIP_DIST1:\n   case VARYING_SLOT_CULL_DIST0:\n   case VARYING_SLOT_CULL_DIST1:\n   case VARYING_SLOT_LAYER:\n   case VARYING_SLOT_VIEWPORT:\n   case VARYING_SLOT_PRIMITIVE_SHADING_RATE:\n   case VARYING_SLOT_CLIP_VERTEX:\n   case VARYING_SLOT_VIEW_INDEX:\n      return false;\n   default:\n      nir_instr_remove(&intr->instr);\n      return true;\n   }\n}\n\nstatic void\ndx29_a6xx_strip_depth_only_outputs(struct tu_device *device,\n                                   nir_shader **nir,\n                                   VkPipelineCreateFlags2KHR pipeline_flags)\n{\n   if (device->physical_device->info->chip != A6XX ||\n       (pipeline_flags & VK_PIPELINE_CREATE_2_LIBRARY_BIT_KHR) ||\n       nir[MESA_SHADER_FRAGMENT])\n      return;\n\n   nir_shader *last =\n      nir[MESA_SHADER_GEOMETRY] ? nir[MESA_SHADER_GEOMETRY] :\n      nir[MESA_SHADER_TESS_EVAL] ? nir[MESA_SHADER_TESS_EVAL] :\n      nir[MESA_SHADER_VERTEX];\n\n   if (!last || last->xfb_info)\n      return;\n\n   bool progress = false;\n   NIR_PASS(progress, last, nir_shader_intrinsics_pass,\n            dx29_a6xx_depthonly_strip_store,\n            nir_metadata_control_flow, NULL);\n\n   if (progress) {\n      NIR_PASS(_, last, nir_opt_dce);\n      NIR_PASS(_, last, nir_opt_dead_cf);\n      NIR_PASS(_, last, nir_opt_dce);\n   }\n}\n\n"
CALL_INSERTION = "   dx29_a6xx_strip_depth_only_outputs(device, nir, pipeline_flags);" + chr(10)


def apply_to_source(source: str) -> str:
    marker_count = source.count(MARKER)
    call_count = source.count(CALL_INSERTION.strip())
    if marker_count or call_count:
        if (marker_count == 1 and call_count == 1 and
                HELPER in source and CALL_INSERTION in source):
            return source
        raise SystemExit(
            "A6xx depth-only patch: partial or corrupted marker state"
        )

    if source.count(FUNCTION_ANCHOR) != 1:
        raise SystemExit(
            "A6xx depth-only patch: expected exactly one tu_compile_shaders definition"
        )
    if source.count(LINK_ANCHOR) != 1:
        raise SystemExit(
            "A6xx depth-only patch: expected exactly one tu_link_shaders call"
        )

    result = source.replace(FUNCTION_ANCHOR, HELPER + FUNCTION_ANCHOR, 1)
    result = result.replace(LINK_ANCHOR, CALL_INSERTION + LINK_ANCHOR, 1)

    if (result.count(MARKER) != 1 or
            result.count(CALL_INSERTION.strip()) != 1 or
            result.count(HELPER) != 1):
        raise SystemExit(
            "A6xx depth-only patch: post-write verification failed"
        )
    return result


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A6xx depth-only patch: Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit(
            "A6xx depth-only patch: persisted-state verification failed"
        )

    print(
        "A6xx depth-only patch: PASS "
        "(A6xx only; no fragment shader; transform feedback and "
        "pipeline libraries preserved)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
