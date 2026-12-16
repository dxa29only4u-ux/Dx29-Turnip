#!/usr/bin/env python3
"""Conservative A618 sampler-cluster in-flight window.

The v3 cluster permits up to four outstanding SY producers. This experiment
reduces that cluster window to three on the existing A618-only path, aiming
to avoid over-issuing texture/SFU work in effect-heavy fragment shaders.
The global cluster disable remains TU_A618_FS_SAM_CLUSTER=0.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618 sampler cluster: conservative three-entry window. */"
OLD = "       (ctx->sy_index - ctx->first_outstanding_sy_index) < 4) {"
NEW = (
    f"       {MARKER}\n"
    "       (ctx->sy_index - ctx->first_outstanding_sy_index) < 3) {"
)

def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW in source:
            return source
        raise SystemExit("A618 cluster-window patch: partial or duplicate application")
    if source.count(OLD) != 1:
        raise SystemExit("A618 cluster-window patch: expected one four-entry window anchor")
    result = source.replace(OLD, NEW, 1)
    if result.count(MARKER) != 1 or result.count(NEW) != 1:
        raise SystemExit("A618 cluster-window patch: post-write verification failed")
    return result

def main() -> int:
    original = TARGET.read_text(encoding="utf-8")
    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")
    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 cluster-window patch: idempotence check failed")
    print("A618 sampler cluster window: PASS (max three outstanding SY producers)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
