#!/usr/bin/env python3
"""A618 fragment sampler clustering to overlap texture-fetch latency.

When a fragment shader already has an outstanding texture/SFU delay, issue
another independent, ready texture/SFU instruction before scheduling ordinary
ALU work. This aims to overlap multiple fetches and share a later SY wait.
The pass keeps all original dependency, address-register and defer checks,
and caps outstanding SY producers at four. A618 fragment shaders only.

Runtime rollback:
  TU_A618_FS_SAM_CLUSTER=0  disable this scheduling preference.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 fragment sampler clustering. */"
OPTION = (
    'DEBUG_GET_ONCE_BOOL_OPTION(a618_fs_sam_cluster, '
    '"TU_A618_FS_SAM_CLUSTER", true)'
)

DEFINE_OLD = (
    'DEBUG_GET_ONCE_BOOL_OPTION(a618_fs_sched_live, '
    '"TU_A618_FS_SCHED_LIVE", true)\n'
)
DEFINE_NEW = DEFINE_OLD + OPTION + '\n'

ANCHOR = (
    '   chosen = choose_instr_prio(ctx, notes);\n'
    '   if (chosen)\n'
    '      return chosen->instr;\n'
    '\n'
    '   chosen = choose_instr_dec(ctx, notes, true);'
)

REPLACEMENT = (
    '   chosen = choose_instr_prio(ctx, notes);\n'
    '   if (chosen)\n'
    '      return chosen->instr;\n'
    '\n'
    f'   {MARKER}\n'
    '   /* Only cluster fetches when there is already a fetch latency window;\n'
    '    * choose only a ready independent producer and retain upstream safety checks. */\n'
    '   if (ctx->ir && ctx->ir->type == MESA_SHADER_FRAGMENT &&\n'
    '       fd_dev_gpu_id(ctx->compiler->dev_id) == 618 &&\n'
    '       debug_get_option_a618_fs_sam_cluster() &&\n'
    '       ctx->sy_delay > 0 && ctx->remaining_tex > 0 &&\n'
    '       (ctx->sy_index - ctx->first_outstanding_sy_index) < 4) {\n'
    '      struct ir3_sched_node *best_sy = NULL;\n'
    '      foreach_sched_node (n, &ctx->dag->heads) {\n'
    '         if (!is_sy_producer(n->instr) ||\n'
    '             writes_addr0(n->instr) || writes_addr1(n->instr) ||\n'
    '             should_defer(ctx, n->instr) ||\n'
    '             !check_instr(ctx, notes, n->instr))\n'
    '            continue;\n'
    '         if (node_delay(ctx, n) == 0) {\n'
    '            best_sy = n;\n'
    '            break;\n'
    '         }\n'
    '      }\n'
    '      if (best_sy)\n'
    '         return best_sy->instr;\n'
    '   }\n'
    '\n'
    '   chosen = choose_instr_dec(ctx, notes, true);'
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and REPLACEMENT in source and DEFINE_NEW in source:
            return source
        raise SystemExit("A618 sampler-cluster patch: partial or duplicated application")

    if source.count(DEFINE_OLD) != 1:
        raise SystemExit("A618 sampler-cluster patch: scheduler option anchor mismatch")
    if source.count(ANCHOR) != 1:
        raise SystemExit("A618 sampler-cluster patch: choose_instr anchor mismatch")

    result = source.replace(DEFINE_OLD, DEFINE_NEW, 1)
    result = result.replace(ANCHOR, REPLACEMENT, 1)

    if result.count(MARKER) != 1 or result.count(OPTION) != 1:
        raise SystemExit("A618 sampler-cluster patch: post-write verification failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A618 sampler-cluster patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 sampler-cluster patch: idempotence check failed")

    print(
        "A618 FS sampler-cluster experiment: PASS "
        "(fragment shaders only; up to four outstanding SY producers; runtime disable available)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
