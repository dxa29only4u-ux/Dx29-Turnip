#!/usr/bin/env python3
"""A618-only texture sampler bandwidth experiment.

For eligible non-comparison, non-YCbCr, normalized samplers, disable
anisotropic filtering and linear mip interpolation, and apply a small
positive LOD bias. This trades some oblique/distant texture sharpness for
lower texture bandwidth. Only GPU ID 618 is affected.

Runtime controls:
  TU_A618_TEXFAST=0  restore the original sampler settings
  TU_A618_LODBIAS=N  additional bias in hundredths (default 20 = +0.20)
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_sampler.cc")
MARKER = "/* DX29 A618 sampler-bandwidth fast path. */"

INCLUDE_OLD = '#include "tu_util.h"\n'
INCLUDE_NEW = (
    '#include "tu_util.h"\n'
    '#include "common/freedreno_dev_info.h"\n'
    '#include "util/u_debug.h"\n'
    '\n'
    'DEBUG_GET_ONCE_BOOL_OPTION(a618_texfast, "TU_A618_TEXFAST", true)\n'
    'DEBUG_GET_ONCE_NUM_OPTION(a618_lodbias, "TU_A618_LODBIAS", 20)\n'
)

LOD_OLD = (
    '   float max_lod = CLAMP(pCreateInfo->maxLod, 0.0f, 4095.0f / 256.0f);\n'
)
LOD_NEW = (
    LOD_OLD +
    '   float lod_bias = pCreateInfo->mipLodBias;\n'
    f'   {MARKER}\n'
    '   if (CHIP == A6XX && fd_dev_gpu_id(&device->physical_device->dev_id) == 618 &&\n'
    '       debug_get_option_a618_texfast() && !pCreateInfo->compareEnable &&\n'
    '       !ycbcr_conversion && !pCreateInfo->unnormalizedCoordinates) {\n'
    '      aniso = 0;\n'
    '      miplinear = false;\n'
    '      lod_bias = CLAMP(lod_bias + debug_get_option_a618_lodbias() / 100.0f,\n'
    '                       -16.0f, 15.99f);\n'
    '   }\n'
)

BIAS_OLD = '_TEX_SAMP_0_LOD_BIAS(pCreateInfo->mipLodBias)'
BIAS_NEW = '_TEX_SAMP_0_LOD_BIAS(lod_bias)'


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and BIAS_NEW in source and INCLUDE_NEW in source:
            return source
        raise SystemExit("A618 sampler patch: partial or duplicated application")

    if source.count(INCLUDE_OLD) != 1:
        raise SystemExit("A618 sampler patch: util include anchor mismatch")
    if source.count(LOD_OLD) != 1:
        raise SystemExit("A618 sampler patch: max_lod anchor mismatch")
    if source.count(BIAS_OLD) != 2:
        raise SystemExit(
            "A618 sampler patch: expected exactly two original sampler LOD-bias fields"
        )

    result = source.replace(INCLUDE_OLD, INCLUDE_NEW, 1)
    result = result.replace(LOD_OLD, LOD_NEW, 1)
    result = result.replace(BIAS_OLD, BIAS_NEW)
    if result.count(MARKER) != 1 or result.count(BIAS_NEW) != 2:
        raise SystemExit("A618 sampler patch: post-write verification failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A618 sampler patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 sampler patch: idempotence check failed")

    print(
        "A618 sampler-bandwidth experiment: PASS "
        "(eligible samplers only; default LOD bias +0.20; runtime disable available)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
