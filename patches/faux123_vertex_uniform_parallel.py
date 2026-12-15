#!/usr/bin/env python3
"""Keep vertex-stage uniform ALU math out of the per-draw NIR preamble.

This is a narrow, source-checked reimplementation of the Faux123 v1.3.1
behavior described in its release notes. It prevents movable vertex ALU
instructions from becoming preamble candidates while preserving the existing
cost model for loads, other instruction classes, and non-vertex stages.
"""

from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_nir_opt_preamble.c")
MARKER = "/* DX29 Turbo: keep vertex uniform ALU math in shader lanes. */"
ANCHOR = (
    "static bool\n"
    "avoid_instr(const nir_instr *instr, const void *data)\n"
    "{\n"
    "   if (instr->type != nir_instr_type_intrinsic)\n"
    "      return false;"
)
REPLACEMENT = (
    "static bool\n"
    "avoid_instr(const nir_instr *instr, const void *data)\n"
    "{\n"
    "   const struct ir3_shader_variant *v = data;\n"
    "   " + MARKER + "\n"
    "   /* Do not let uniform vertex ALU expressions become per-draw preamble\n"
    "    * candidates. Their source loads may still be hoisted normally.\n"
    "    */\n"
    "   if (v->type == MESA_SHADER_VERTEX && instr->type == nir_instr_type_alu)\n"
    "      return true;\n"
    "\n"
    "   if (instr->type != nir_instr_type_intrinsic)\n"
    "      return false;"
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and REPLACEMENT in source:
            return source
        raise SystemExit("Turbo vertex-ALU patch marker exists but its full patch is not intact")

    matches = source.count(ANCHOR)
    if matches != 1:
        raise SystemExit(
            "Turbo vertex-ALU patch: expected exactly one IR3 avoid_instr "
            f"callback anchor, found {matches}; refusing an approximate edit"
        )

    patched = source.replace(ANCHOR, REPLACEMENT, 1)
    if patched.count(MARKER) != 1 or patched.count(REPLACEMENT) != 1:
        raise SystemExit("Turbo vertex-ALU patch post-write verification failed")
    guard = "if (v->type == MESA_SHADER_VERTEX && instr->type == nir_instr_type_alu)"
    if patched.count(guard) != 1:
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

    print("Turbo vertex-ALU patch: PASS (vertex ALU excluded from preamble candidates)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
