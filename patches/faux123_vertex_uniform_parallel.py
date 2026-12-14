#!/usr/bin/env python3
"""Keep vertex-stage uniform ALU math out of the per-draw NIR preamble.

This is a narrow, source-checked reimplementation of the Faux123 v1.3.1
behavior described in its release notes. It changes the NIR preamble cost
model only for vertex-stage ALU instructions; loads and non-vertex stages
retain Mesa's existing cost model.
"""

from pathlib import Path
import sys

TARGET = Path("src/freedreno/ir3/ir3_nir_opt_preamble.c")
MARKER = "/* DX29 Turbo: keep vertex uniform ALU math in shader lanes. */"
ANCHOR = (
    "static float\n"
    "instr_cost(nir_instr *instr, const void *data)\n"
    "{\n"
    "   /* We'll assume wave64 here for simplicity and assume normal cat1-cat3 ops"
)
REPLACEMENT = (
    "static float\n"
    "instr_cost(nir_instr *instr, const void *data)\n"
    "{\n"
    "   const struct ir3_shader_variant *v = data;\n"
    "   " + MARKER + "\n"
    "   /* Keep movable vertex ALU expressions in the shader body instead of\n"
    "    * executing their uniform arithmetic once in the per-draw preamble.\n"
    "    * Loads and other instruction classes keep the normal Mesa cost model.\n"
    "    */\n"
    "   if (v->type == MESA_SHADER_VERTEX && instr->type == nir_instr_type_alu)\n"
    "      return 0;\n"
    "\n"
    "   /* We'll assume wave64 here for simplicity and assume normal cat1-cat3 ops"
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and REPLACEMENT in source:
            return source
        raise SystemExit("Turbo vertex-ALU patch marker exists but its full patch is not intact")

    matches = source.count(ANCHOR)
    if matches != 1:
        raise SystemExit(
            "Turbo vertex-ALU patch: expected exactly one IR3 preamble cost "
            f"callback anchor, found {matches}; refusing an approximate edit"
        )

    patched = source.replace(ANCHOR, REPLACEMENT, 1)
    if patched.count(MARKER) != 1 or patched.count(REPLACEMENT) != 1:
        raise SystemExit("Turbo vertex-ALU patch post-write verification failed")
    if patched.count("if (v->type == MESA_SHADER_VERTEX && instr->type == nir_instr_type_alu)") != 1:
        raise SystemExit("Turbo vertex-ALU patch did not install the exact vertex/ALU guard")
    return patched


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(
            f"Turbo vertex-ALU patch: {TARGET} not found; run from Mesa source root"
        )

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    check = TARGET.read_text(encoding="utf-8")
    if check.count(MARKER) != 1 or check.count(REPLACEMENT) != 1:
        raise SystemExit("Turbo vertex-ALU patch persisted-state verification failed")

    print("Turbo vertex-ALU patch: PASS (vertex ALU cost gated; remaining preamble model retained)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
