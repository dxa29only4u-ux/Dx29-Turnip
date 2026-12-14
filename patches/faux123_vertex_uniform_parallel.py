#!/usr/bin/env python3
"""Keep vertex-stage uniform math in the shader instead of the per-draw preamble.

This is a narrowly scoped downstream port of the v1.3.1 behavior described in
Faux123's release notes. It leaves the optimization enabled for every other
shader stage and retains the rest of Mesa's preamble lowering.
"""

from pathlib import Path
import sys

TARGET = Path("src/freedreno/ir3/ir3_nir.c")
MARKER = "/* DX29 Turbo: keep vertex uniform math in shader lanes. */"
ANCHOR = (
    "   if (so->compiler->has_preamble &&\n"
    "       !(ir3_shader_debug & IR3_DBG_NOPREAMBLE))\n"
    "      progress |= OPT(s, ir3_nir_opt_preamble, so);"
)
REPLACEMENT = (
    "   " + MARKER + "\n"
    "   /* Vertex uniform math is cheaper in the shader than in a single-thread\n"
    "    * preamble when a draw launches many vertex invocations. Preserve the\n"
    "    * existing preamble optimization for every non-vertex stage.\n"
    "    */\n"
    "   if (so->compiler->has_preamble &&\n"
    "       !(ir3_shader_debug & IR3_DBG_NOPREAMBLE) &&\n"
    "       s->info.stage != MESA_SHADER_VERTEX)\n"
    "      progress |= OPT(s, ir3_nir_opt_preamble, so);"
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and REPLACEMENT in source:
            return source
        raise SystemExit("Turbo vertex-uniform patch marker exists but its full patch is not intact")

    matches = source.count(ANCHOR)
    if matches != 1:
        raise SystemExit(
            "Turbo vertex-uniform patch: expected exactly one Mesa preamble "
            f"optimization anchor, found {matches}; refusing an approximate edit"
        )

    patched = source.replace(ANCHOR, REPLACEMENT, 1)
    if patched.count(MARKER) != 1 or patched.count(REPLACEMENT) != 1:
        raise SystemExit("Turbo vertex-uniform patch post-write verification failed")
    if ANCHOR in patched:
        raise SystemExit("Turbo vertex-uniform patch left the original unguarded block")
    return patched


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(
            f"Turbo vertex-uniform patch: {TARGET} not found; run from Mesa source root"
        )

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    # Verify the exact stage gate after the file has been persisted.
    check = TARGET.read_text(encoding="utf-8")
    if check.count(MARKER) != 1 or check.count(REPLACEMENT) != 1:
        raise SystemExit("Turbo vertex-uniform patch persisted-state verification failed")

    print("Turbo vertex-uniform patch: PASS (vertex-only gate, non-vertex preamble retained)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
