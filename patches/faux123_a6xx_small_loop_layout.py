#!/usr/bin/env python3
"""Raise the aggressive NIR loop-unroll budget only for Adreno 6xx.

This is an isolated experiment inspired by Faux123 v1.3.1's public note that
small A6xx shader loops use fewer branches. It is not claimed to reproduce
the private upstream patch.
"""

from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_compiler.c")
OPTIONS = Path("src/compiler/nir/nir_shader_compiler_options.h")
MARKER = "/* DX29 Turbo: A6xx flattenable-loop layout experiment. */"
ANCHOR = (
    "if (compiler->gen >= 6) {\n"
    "      compiler->nir_options.force_indirect_unrolling = nir_var_all,"
)
INSERTION = (
    "if (compiler->gen >= 6) {\n"
    "      " + MARKER + "\n"
    "      /* The normal IR3 limit remains 32. Raise only NIR's aggressive\n"
    "       * path, which is reserved for loops that can pipeline loads or\n"
    "       * whose control flow becomes constant after unrolling.\n"
    "       */\n"
    "      if (compiler->gen == 6)\n"
    "         compiler->nir_options.max_unroll_iterations_aggressive = 40;\n"
    "      compiler->nir_options.force_indirect_unrolling = nir_var_all,"
)


def apply_to_source(source: str, options_header: str) -> str:
    if "unsigned max_unroll_iterations_aggressive;" not in options_header:
        raise SystemExit(
            "A6xx loop patch: NIR aggressive unroll option is missing; refusing edit"
        )

    if MARKER in source:
        if source.count(MARKER) == 1 and INSERTION in source:
            return source
        raise SystemExit(
            "A6xx loop patch marker exists but its full guarded patch is not intact"
        )

    matches = source.count(ANCHOR)
    if matches != 1:
        raise SystemExit(
            "A6xx loop patch: expected exactly one IR3 gen>=6 option anchor, "
            f"found {matches}; refusing an approximate edit"
        )

    patched = source.replace(ANCHOR, INSERTION, 1)
    if patched.count(MARKER) != 1 or patched.count(INSERTION) != 1:
        raise SystemExit("A6xx loop patch post-write verification failed")
    guard = "if (compiler->gen == 6)"
    assignment = (
        "compiler->nir_options.max_unroll_iterations_aggressive = 40;"
    )
    if patched.count(guard) != 1 or patched.count(assignment) != 1:
        raise SystemExit("A6xx loop patch failed its Adreno 6xx-only guard check")
    return patched


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
        options_header = OPTIONS.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A6xx loop patch: expected Mesa source file missing: {exc.filename}"
        )

    patched = apply_to_source(source, options_header)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    check = TARGET.read_text(encoding="utf-8")
    if check.count(MARKER) != 1 or check.count(INSERTION) != 1:
        raise SystemExit("A6xx loop patch persisted-state verification failed")

    print(
        "A6xx loop patch: PASS "
        "(aggressive NIR loop budget 40 on Adreno 6xx only)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
