#!/usr/bin/env python3
"""Rank A618 fragment sampler-cluster candidates by live-register pressure.

The existing cluster path selects the first ready independent SY producer.
When several are ready, choose the candidate with the smallest live-register
effect, then the nearest consumer. This keeps dependency and safety checks
unchanged while avoiding an arbitrary first-ready choice.

Runtime rollback: disable TU_A618_FS_SAM_CLUSTER=0.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 FS sampler cluster pressure ranking. */"

OLD_DECL = "      struct ir3_sched_node *best_sy = NULL;\n"
NEW_DECL = (
    OLD_DECL
    + f"      {MARKER}\n"
    + "      int best_sy_live_effect = 0;\n"
    + "      unsigned best_sy_distance = 0;\n"
)

OLD_SELECT = (
    "         if (node_delay(ctx, n) == 0) {\n"
    "            best_sy = n;\n"
    "            break;\n"
    "         }"
)
NEW_SELECT = (
    "         if (node_delay(ctx, n) == 0) {\n"
    "            int candidate_live_effect = live_effect(n->instr);\n"
    "            unsigned candidate_distance = nearest_use(n->instr);\n"
    "            if (!best_sy || candidate_live_effect < best_sy_live_effect ||\n"
    "                (candidate_live_effect == best_sy_live_effect &&\n"
    "                 candidate_distance < best_sy_distance)) {\n"
    "               best_sy = n;\n"
    "               best_sy_live_effect = candidate_live_effect;\n"
    "               best_sy_distance = candidate_distance;\n"
    "            }\n"
    "         }"
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW_DECL in source and NEW_SELECT in source:
            return source
        raise SystemExit("A618 sampler-cluster pressure patch: partial or duplicated application")

    if source.count(OLD_DECL) != 1:
        raise SystemExit("A618 sampler-cluster pressure patch: best_sy declaration anchor mismatch")
    if source.count(OLD_SELECT) != 1:
        raise SystemExit("A618 sampler-cluster pressure patch: first-ready selection anchor mismatch")

    result = source.replace(OLD_DECL, NEW_DECL, 1)
    result = result.replace(OLD_SELECT, NEW_SELECT, 1)
    if result.count(MARKER) != 1 or result.count(NEW_SELECT) != 1:
        raise SystemExit("A618 sampler-cluster pressure patch: post-write verification failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"A618 sampler-cluster pressure patch: expected source missing: {exc.filename}")

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 sampler-cluster pressure patch: idempotence check failed")

    print("A618 FS sampler-cluster pressure ranking: PASS (minimum live effect, nearest-use tie-break)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
