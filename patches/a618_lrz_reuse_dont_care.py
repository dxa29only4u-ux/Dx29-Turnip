#!/usr/bin/env python3
"""A618 LRZ reuse for LOAD_OP_DONT_CARE in forced system-memory mode.

In system-memory rendering, LOAD_OP_DONT_CARE does not discard/overwrite the
stored depth image at renderpass begin. Where LRZ direction tracking is
supported, the prior LRZ state can be reused; the GPU's direction tracking
will disable it if the retained state is not valid.

This is narrowly gated to Adreno 618, TU_DEBUG=sysmem, and GPUs advertising
LRZ direction tracking. GMEM rendering and every other device retain upstream
behavior.

Runtime rollback:
  TU_A618_LRZ_REUSE_DONT_CARE=0  restore upstream invalidation.
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_lrz.cc")
MARKER = "/* DX29 A618 LRZ DONT_CARE reuse. */"

INCLUDE_OLD = '#include "tu_tracepoints.h"\n'
INCLUDE_NEW = (
    '#include "tu_tracepoints.h"\n'
    '#include "common/freedreno_dev_info.h"\n'
    '#include "util/u_debug.h"\n'
    '\n'
    'DEBUG_GET_ONCE_BOOL_OPTION(a618_lrz_reuse_dont_care, '
    '"TU_A618_LRZ_REUSE_DONT_CARE", true)\n'
)

FN_ANCHOR = (
    'static void\n'
    'tu_lrz_init_state(struct tu_cmd_buffer *cmd,\n'
    '                  const struct tu_render_pass_attachment *att,\n'
    '                  const struct tu_image_view *view)\n'
)

FN_NEW = (
    '/* DX29 A618 LRZ DONT_CARE reuse. */\n'
    'static bool\n'
    'tu_a618_lrz_reuse_dont_care(struct tu_cmd_buffer *cmd)\n'
    '{\n'
    '   return debug_get_option_a618_lrz_reuse_dont_care() &&\n'
    '          TU_DEBUG(SYSMEM) &&\n'
    '          fd_dev_gpu_id(&cmd->device->physical_device->dev_id) == 618 &&\n'
    '          cmd->device->physical_device->info->props.has_lrz_dir_tracking;\n'
    '}\n'
    '\n'
    + FN_ANCHOR
)

COND_OLD = (
    '   if (!clears_depth && !att->load) {\n'
    '      tu_lrz_invalidate(cmd, "Depth attachment isn\'t loaded or cleared");\n'
    '      return;\n'
    '   }'
)

COND_NEW = (
    '   if (!clears_depth && !att->load &&\n'
    '       !tu_a618_lrz_reuse_dont_care(cmd)) {\n'
    '      tu_lrz_invalidate(cmd, "Depth attachment isn\'t loaded or cleared");\n'
    '      return;\n'
    '   }'
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and FN_NEW in source and COND_NEW in source and INCLUDE_NEW in source:
            return source
        raise SystemExit("A618 LRZ patch: partial or duplicated application")

    if source.count(INCLUDE_OLD) != 1:
        raise SystemExit("A618 LRZ patch: include anchor mismatch")
    if source.count(FN_ANCHOR) != 1:
        raise SystemExit("A618 LRZ patch: LRZ init function anchor mismatch")
    if source.count(COND_OLD) != 1:
        raise SystemExit("A618 LRZ patch: DONT_CARE invalidation anchor mismatch")

    result = source.replace(INCLUDE_OLD, INCLUDE_NEW, 1)
    result = result.replace(FN_ANCHOR, FN_NEW, 1)
    result = result.replace(COND_OLD, COND_NEW, 1)

    if result.count(MARKER) != 1 or result.count(COND_NEW) != 1:
        raise SystemExit("A618 LRZ patch: post-write verification failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A618 LRZ patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 LRZ patch: idempotence check failed")

    print(
        "A618 LRZ DONT_CARE experiment: PASS "
        "(A618 + TU_DEBUG=sysmem + LRZ direction tracking only)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
