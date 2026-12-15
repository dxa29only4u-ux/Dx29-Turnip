#!/usr/bin/env python3
"""Raise the A6xx aggressive NIR unroll budget from the tested 40 to 48.

This is a deliberately isolated follow-up experiment. It does not alter the
regular unroll budget or other GPU generations.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_compiler.c")
MARKER = "/* DX29 Turbo: A6xx flattenable-loop layout experiment. */"
OLD = "compiler->nir_options.max_unroll_iterations_aggressive = 40;"
NEW = "compiler->nir_options.max_unroll_iterations_aggressive = 48;"


def apply_to_source(source: str) -> str:
    if MARKER not in source or source.count(MARKER) != 1:
        raise SystemExit("A6xx loop48 patch: expected exactly one prior A6xx loop marker")
    if NEW in source:
        if source.count(NEW) == 1 and OLD not in source:
            return source
        raise SystemExit("A6xx loop48 patch: inconsistent already-patched state")
    if source.count(OLD) != 1:
        raise SystemExit("A6xx loop48 patch: expected exactly one prior budget=40 assignment")
    pos = source.index(OLD)
    guard = source.rfind("if (compiler->gen == 6)", 0, pos)
    block_end = source.find("}", pos)
    if guard < 0 or block_end < pos:
        raise SystemExit("A6xx loop48 patch: missing A6xx generation guard")
    patched = source.replace(OLD, NEW, 1)
    if patched.count(NEW) != 1 or OLD in patched:
        raise SystemExit("A6xx loop48 patch post-write verification failed")
    return patched


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"A6xx loop48 patch: Mesa source missing: {exc.filename}")
    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")
    if TARGET.read_text(encoding="utf-8").count(NEW) != 1:
        raise SystemExit("A6xx loop48 patch persisted-state verification failed")
    print("A6xx loop48 patch: PASS (aggressive NIR unroll budget 48 on Adreno 6xx only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
