#!/usr/bin/env python3
"""Resolve chains of trivial IR3 array-to-SSA phi definitions.

Adapted from Armada/Mesa patch 0015. The pinned Mesa source may already
contain the upstream fix, so this transform is idempotent: it accepts the
resolved loop and only rewrites the exact legacy one-step lookup function.
"""

from pathlib import Path
import re

TARGET = Path("src/freedreno/ir3/ir3_array_to_ssa.c")
MARKER = "DX29 trivial IR3 phi-chain resolution"
FUNCTION_RE = re.compile(
    r"static struct ir3_register \\*\\s*"
    r"lookup_value\\(struct ir3_register \\*reg\\)\\s*"
    r"\\{(?P<body>.*?)\\n\\}",
    re.DOTALL,
)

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
    matches = list(FUNCTION_RE.finditer(source))
    if len(matches) != 1:
        raise SystemExit(
            "IR3 phi-chain: expected one lookup_value() function, "
            f"found {len(matches)}"
        )

    match = matches[0]
    body = match.group("body")
    if MARKER in body or "while (reg && reg->instr->opc == OPC_META_PHI)" in body:
        return source

    if "if (!reg)" not in body or "return reg->instr->data;" not in body:
        raise SystemExit(
            "IR3 phi-chain: lookup_value() is neither the known legacy "
            "implementation nor the already-resolved upstream implementation"
        )

    result = source[:match.start()] + NEW_FUNCTION + source[match.end():]
    if result.count(MARKER) != 1 or result.count(
        "while (reg && reg->instr->opc == OPC_META_PHI)"
    ) != 1:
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
