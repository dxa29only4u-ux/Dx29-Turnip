#!/usr/bin/env python3
"""Reduce the A618 fragment sampler-cluster in-flight window from 3 to 2.

This is a conservative throughput/frametime experiment stacked on Particle
Stack v4. It limits the number of concurrently tracked SY producers selected
by the A618-only sampler-cluster path. The upstream scheduling path remains
unchanged when the cluster is disabled.

Rollback: use baseline/a618-fs-particle-stack-v4 or disable
TU_A618_FS_SAM_CLUSTER=0.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 sampler cluster: two-entry in-flight window. */"
OLD = "       (ctx->sy_index - ctx->first_outstanding_sy_index) < 3) {"
NEW = (
    f"       {MARKER}\n"
    "       (ctx->sy_index - ctx->first_outstanding_sy_index) < 2) {"
)

def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW in source:
            return source
        raise SystemExit("A618 cluster-window-v5 patch: partial or duplicated application")
    if source.count(OLD) != 1:
        raise SystemExit("A618 cluster-window-v5 patch: expected exactly one v4 three-entry window")
    result = source.replace(OLD, NEW, 1)
    if result.count(MARKER) != 1 or result.count(NEW) != 1:
        raise SystemExit("A618 cluster-window-v5 patch: post-write verification failed")
    return result

def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"A618 cluster-window-v5 patch: source missing: {exc.filename}")
    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")
    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 cluster-window-v5 patch: idempotence check failed")
    print("A618 sampler cluster window v5: PASS (maximum two outstanding SY producers)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
