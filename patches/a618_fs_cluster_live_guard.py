#!/usr/bin/env python3
"""Avoid starting an A618 sampler cluster when its best candidate raises liveness.

v3 already ranks eligible producers by the smallest live_effect(). This follow-up
only accepts the selected producer when its live effect is non-positive. If all
eligible producers increase live-register pressure, the upstream scheduler
continues instead. The existing TU_A618_FS_SAM_CLUSTER=0 rollback disables it.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 sampler cluster: reject positive live-pressure candidates. */"
OLD = "      if (best_sy)\n         return best_sy->instr;"
NEW = (
    f"      {MARKER}\n"
    "      if (best_sy && live_effect(best_sy->instr) <= 0)\n"
    "         return best_sy->instr;"
)

def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW in source:
            return source
        raise SystemExit("A618 cluster live-guard patch: partial or duplicate application")
    if source.count(OLD) != 1:
        raise SystemExit("A618 cluster live-guard patch: expected one best_sy return anchor")
    result = source.replace(OLD, NEW, 1)
    if result.count(MARKER) != 1 or result.count(NEW) != 1:
        raise SystemExit("A618 cluster live-guard patch: post-write verification failed")
    return result

def main() -> int:
    original = TARGET.read_text(encoding="utf-8")
    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")
    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 cluster live-guard patch: idempotence check failed")
    print("A618 sampler cluster live guard: PASS (rejects positive live-effect candidates)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
