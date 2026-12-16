#!/usr/bin/env python3
"""Require an actual live-register reduction before using the A618 cluster.

Particle Stack v4 accepts a sampler-cluster candidate when live_effect <= 0.
This stricter follow-up accepts it only when live_effect < 0, i.e. scheduling
the candidate is expected to free live registers. A zero-effect candidate
falls back to the upstream scheduler path instead of taking the cluster path.

Rollback: use baseline/a618-fs-particle-stack-v4 or disable
TU_A618_FS_SAM_CLUSTER=0.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 sampler cluster: require negative live effect. */"
OLD = "      if (best_sy && live_effect(best_sy->instr) <= 0)\n         return best_sy->instr;"
NEW = (
    f"      {MARKER}\n"
    "      if (best_sy && live_effect(best_sy->instr) < 0)\n"
    "         return best_sy->instr;"
)

def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW in source:
            return source
        raise SystemExit("A618 cluster-live-v5 patch: partial or duplicated application")
    if source.count(OLD) != 1:
        raise SystemExit("A618 cluster-live-v5 patch: expected exactly one v4 non-positive guard")
    result = source.replace(OLD, NEW, 1)
    if result.count(MARKER) != 1 or result.count(NEW) != 1:
        raise SystemExit("A618 cluster-live-v5 patch: post-write verification failed")
    return result

def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"A618 cluster-live-v5 patch: source missing: {exc.filename}")
    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")
    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 cluster-live-v5 patch: idempotence check failed")
    print("A618 sampler cluster live guard v5: PASS (requires negative live effect)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
