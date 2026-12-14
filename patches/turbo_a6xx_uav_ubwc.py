#!/usr/bin/env python3
"""Enable experimental storage-image UBWC on Adreno 6xx by default.

Inspired by seph1709/turnip-a6xx-ubwc, based on Mesa 27.0.0-devel
commit cad5ef5553b83009f6e5c805011b653bd72a46db. This is a Dx29
A6xx-only experiment, not an upstream Mesa fix. Set TU_UAV_UBWC=0
in the driver process environment to restore Mesa's conservative behavior.
"""

from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_image.cc")
MARKER = "/* DX29 Turbo: A6xx storage-image UBWC experiment. */"
ANCHOR = (
    "   if (((usage | stencil_usage) & VK_IMAGE_USAGE_STORAGE_BIT) &&\n"
    "       !info->props.supports_uav_ubwc) {\n"
    "      return false;\n"
    "   }\n"
)
REPLACEMENT = (
    "   " + MARKER + "\n"
    "   /* A6xx can opt into UBWC for storage images. This is intentionally\n"
    "    * experimental: workloads that perform unsupported storage-image\n"
    "    * access patterns may show corruption. TU_UAV_UBWC=0 disables it.\n"
    "    */\n"
    "   static const bool dx29_a6xx_uav_ubwc_enabled = []() {\n"
    "      const char *env = getenv(\"TU_UAV_UBWC\");\n"
    "      return !env || atoi(env) != 0;\n"
    "   }();\n"
    "   const bool dx29_allow_a6xx_uav_ubwc =\n"
    "      device->physical_device->info->chip == A6XX &&\n"
    "      dx29_a6xx_uav_ubwc_enabled;\n"
    "\n"
    "   if (((usage | stencil_usage) & VK_IMAGE_USAGE_STORAGE_BIT) &&\n"
    "       !info->props.supports_uav_ubwc && !dx29_allow_a6xx_uav_ubwc) {\n"
    "      return false;\n"
    "   }\n"
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and REPLACEMENT in source:
            return source
        raise SystemExit(
            "A6xx UBWC patch marker exists but its full guarded patch is not intact"
        )

    matches = source.count(ANCHOR)
    if matches != 1:
        raise SystemExit(
            "A6xx UBWC patch: expected exactly one storage-image UBWC guard, "
            f"found {matches}; refusing an approximate edit"
        )

    patched = source.replace(ANCHOR, REPLACEMENT, 1)
    if patched.count(MARKER) != 1 or patched.count(REPLACEMENT) != 1:
        raise SystemExit("A6xx UBWC patch post-write verification failed")

    required = (
        'getenv("TU_UAV_UBWC")',
        "device->physical_device->info->chip == A6XX",
        "!info->props.supports_uav_ubwc && !dx29_allow_a6xx_uav_ubwc",
        "return !env || atoi(env) != 0;",
    )
    missing = [token for token in required if token not in patched]
    if missing:
        raise SystemExit(
            "A6xx UBWC patch failed its guard verification: " + ", ".join(missing)
        )

    return patched


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(
            f"A6xx UBWC patch: {TARGET} not found; run from Mesa source root"
        )

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    check = TARGET.read_text(encoding="utf-8")
    if check.count(MARKER) != 1 or check.count(REPLACEMENT) != 1:
        raise SystemExit("A6xx UBWC patch persisted-state verification failed")

    print(
        "A6xx UBWC patch: PASS "
        "(default enabled on A6xx; TU_UAV_UBWC=0 restores conservative behavior)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
