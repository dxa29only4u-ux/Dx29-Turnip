#!/usr/bin/env python3
"""A618 fragment-shader instruction scheduling tie-break for register pressure.

When the IR3 pre-RA scheduler already prefers instructions with the same
readiness rank, this breaks ties in favor of the candidate with the smaller
net live-register increase. Readiness rank remains first priority and nearest
consumer remains the final tie-break. This changes scheduling only, not shader
semantics, and is gated to Adreno 618 fragment shaders.

Runtime control:
  TU_A618_FS_SCHED_LIVE=0  restore upstream scheduling tie-breaks
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 fragment live-pressure scheduling tie-break. */"

INCLUDE_OLD = '#include "util/u_math.h"\n'
INCLUDE_NEW = (
    '#include "util/u_math.h"\n'
    '#include "common/freedreno_dev_info.h"\n'
    '#include "util/u_debug.h"\n'
    '\n'
    'DEBUG_GET_ONCE_BOOL_OPTION(a618_fs_sched_live, "TU_A618_FS_SCHED_LIVE", true)\n'
)

OLD = (
    '   unsigned chosen_distance = 0;\n'
    '\n'
    '   /* Pick the max delay of the remaining ready set. */\n'
    '   foreach_sched_node (n, &ctx->dag->heads) {\n'
    '      if (avoid_output && n->output)\n'
    '         continue;\n'
    '\n'
    '      if (defer && should_defer(ctx, n->instr))\n'
    '         continue;\n'
    '\n'
    '      if (!check_instr(ctx, notes, n->instr))\n'
    '         continue;\n'
    '\n'
    '      unsigned d = node_delay(ctx, n);\n'
    '\n'
    '      enum choose_instr_inc_rank rank;\n'
    '      if (d == 0)\n'
    '         rank = INC_DISTANCE_READY;\n'
    '      else\n'
    '         rank = INC_DISTANCE;\n'
    '\n'
    '      unsigned distance = nearest_use(n->instr);\n'
    '\n'
    '      if (!chosen || rank > chosen_rank ||\n'
    '          (rank == chosen_rank && distance < chosen_distance)) {\n'
    '         chosen = n;\n'
    '         chosen_distance = distance;\n'
    '         chosen_rank = rank;\n'
    '      }\n'
    '   }'
)

NEW = (
    '   unsigned chosen_distance = 0;\n'
    f'   {MARKER}\n'
    '   bool a618_fs_pressure = ctx->ir &&\n'
    '      ctx->ir->type == MESA_SHADER_FRAGMENT &&\n'
    '      fd_dev_gpu_id(ctx->compiler->dev_id) == 618 &&\n'
    '      debug_get_option_a618_fs_sched_live();\n'
    '   int chosen_live_effect = 0;\n'
    '\n'
    '   /* Pick the max delay of the remaining ready set. */\n'
    '   foreach_sched_node (n, &ctx->dag->heads) {\n'
    '      if (avoid_output && n->output)\n'
    '         continue;\n'
    '\n'
    '      if (defer && should_defer(ctx, n->instr))\n'
    '         continue;\n'
    '\n'
    '      if (!check_instr(ctx, notes, n->instr))\n'
    '         continue;\n'
    '\n'
    '      unsigned d = node_delay(ctx, n);\n'
    '\n'
    '      enum choose_instr_inc_rank rank;\n'
    '      if (d == 0)\n'
    '         rank = INC_DISTANCE_READY;\n'
    '      else\n'
    '         rank = INC_DISTANCE;\n'
    '\n'
    '      unsigned distance = nearest_use(n->instr);\n'
    '      int current_live_effect = a618_fs_pressure ? live_effect(n->instr) : 0;\n'
    '\n'
    '      if (!chosen || rank > chosen_rank ||\n'
    '          (rank == chosen_rank && a618_fs_pressure &&\n'
    '           current_live_effect < chosen_live_effect) ||\n'
    '          (rank == chosen_rank &&\n'
    '           (!a618_fs_pressure || current_live_effect == chosen_live_effect) &&\n'
    '           distance < chosen_distance)) {\n'
    '         chosen = n;\n'
    '         chosen_distance = distance;\n'
    '         chosen_rank = rank;\n'
    '         chosen_live_effect = current_live_effect;\n'
    '      }\n'
    '   }'
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW in source and INCLUDE_NEW in source:
            return source
        raise SystemExit("A618 scheduler patch: partial or duplicated application")

    if source.count(INCLUDE_OLD) != 1:
        raise SystemExit("A618 scheduler patch: util math include anchor mismatch")
    if source.count(OLD) != 1:
        raise SystemExit(
            "A618 scheduler patch: choose_instr_inc anchor mismatch; inspect/rebase"
        )

    result = source.replace(INCLUDE_OLD, INCLUDE_NEW, 1)
    result = result.replace(OLD, NEW, 1)
    if result.count(MARKER) != 1 or result.count(NEW) != 1:
        raise SystemExit("A618 scheduler patch: post-write verification failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A618 scheduler patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 scheduler patch: idempotence check failed")

    print(
        "A618 FS register-pressure scheduler experiment: PASS "
        "(A618 fragment shaders only; readiness rank preserved)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
