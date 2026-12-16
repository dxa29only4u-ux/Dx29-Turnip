#!/usr/bin/env python3
"""Resolve chains of trivial IR3 array-to-SSA phi definitions.

Adapted from Armada/Mesa patch 0015. This transform is idempotent: it accepts
an already-resolved upstream implementation and rewrites only the known
legacy one-step lookup_value() function.
"""

from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_array_to_ssa.c")
MARKER = "DX29 trivial IR3 phi-chain resolution"
SIGNATURE = "lookup_value(struct ir3_register *reg)"
NEW_FUNCTION = """static struct ir3_register *
lookup_value(struct ir3_register *reg)
{
   /* DX29 trivial IR3 phi-chain resolution */
   /* A trivial phi may point to another phi that is deleted later. */
   while (reg && reg->instr->opc == OPC_META_PHI) {
      struct ir3_register *next = reg->instr->data;
      if (next == reg)
         break;
      reg = next;
   }
   return reg;
}"""


def apply_to_source(source: str) -> str:
    pos = source.find(SIGNATURE)
    if pos < 0 or source.find(SIGNATURE, pos + len(SIGNATURE)) >= 0:
        raise SystemExit("IR3 phi-chain: expected exactly one lookup_value() function")

    start = source.rfind("static struct ir3_register *", 0, pos)
    opening = source.find("{", pos)
    closing = source.find("\n}", opening)
    if start < 0 or opening < 0 or closing < 0:
        raise SystemExit("IR3 phi-chain: lookup_value() boundaries not found")

    old_function = source[start:closing + 2]
    if MARKER in old_function:
        return source

    # The pinned Mesa commit already has the upstream resolution loop, with
    # an explicit self-reference guard for cyclic phi definitions.
    if (
        "while (reg && reg->instr->opc == OPC_META_PHI" in old_function
        and "reg->instr->data != reg" in old_function
        and "reg = reg->instr->data;" in old_function
    ):
        return source

    if "if (!reg)" not in old_function or "return reg->instr->data;" not in old_function:
        raise SystemExit(
            "IR3 phi-chain: lookup_value() is neither the known legacy "
            "one-step implementation nor the already-resolved implementation. "
            "Current function:\\n" + old_function
        )

    result = source[:start] + NEW_FUNCTION + source[closing + 2:]
    if result.count(MARKER) != 1:
        raise SystemExit("IR3 phi-chain: post-write verification failed")
    return result


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"IR3 phi-chain: Mesa source missing: {exc.filename}")

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("IR3 phi-chain: persisted-state verification failed")

    print("IR3 phi-chain: PASS (trivial phi chains resolve to their final definition)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
