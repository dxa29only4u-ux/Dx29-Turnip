#!/usr/bin/env python3
"""Experimental A6xx storage-image UBWC opt-in for reduced memory traffic.

The normal driver disables UBWC when an image has STORAGE usage on GPUs that
do not advertise UAV UBWC support. This opt-in keeps UBWC for A6xx only.
It is an experiment: storage-image read/write hazards may expose corruption.
Set TU_UAV_UBWC=0 to restore Mesa's conservative behavior.
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_image.cc")
MARKER = "/* DX29 A6xx storage-image UBWC experiment. */"

OLD = (
    "   if (((usage | stencil_usage) & VK_IMAGE_USAGE_STORAGE_BIT) &&\n"
    "       !info->props.supports_uav_ubwc) {\n"
    "      return false;\n"
    "   }"
)

NEW = (
    f"   {MARKER}\n"
    "   /* Keep the override A6xx-only; explicit TU_UAV_UBWC=0 restores the "
    "upstream guard. */\n"
    "   static const bool dx29_allow_a6xx_uav_ubwc = []() {\n"
    "      const char *env = getenv(\"TU_UAV_UBWC\");\n"
    "      return env ? atoi(env) != 0 : true;\n"
    "   }();\n"
    "   if (((usage | stencil_usage) & VK_IMAGE_USAGE_STORAGE_BIT) &&\n"
    "       !info->props.supports_uav_ubwc &&\n"
    "       !(info->chip == A6XX && dx29_allow_a6xx_uav_ubwc)) {\n"
    "      return false;\n"
    "   }"
)


def apply_to_source(source: str) -> str:
    marker_count = source.count(MARKER)
    old_count = source.count(OLD)

    if marker_count:
        if marker_count == 1 and old_count == 0 and source.count(NEW) == 1:
            return source
        raise SystemExit(
            "A6xx storage-image UBWC patch: partial/duplicated marker or "
            "unexpected already-patched source"
        )

    if old_count != 1:
        raise SystemExit(
            "A6xx storage-image UBWC patch: expected exactly one upstream "
            f"UAV-UBWC guard, found {old_count}; inspect/rebase instead of guessing"
        )

    patched = source.replace(OLD, NEW, 1)
    if patched.count(MARKER) != 1 or patched.count(NEW) != 1:
        raise SystemExit("A6xx storage-image UBWC patch: post-write check failed")
    return patched


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A6xx storage-image UBWC patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A6xx storage-image UBWC patch: idempotence check failed")

    print(
        "A6xx storage-image UBWC experiment: PASS "
        "(A6xx-only; default enabled; TU_UAV_UBWC=0 disables)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
