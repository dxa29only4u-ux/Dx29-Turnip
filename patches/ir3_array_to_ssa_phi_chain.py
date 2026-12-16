#!/usr/bin/env python3
"""Resolve full chains of trivial IR3 array-to-SSA phi nodes.

Adapted from Armada patch 0015 / Mesa work item 16676. The pinned Mesa source
has the same lookup_value() logic but the upstream patch hunk does not match
its surrounding context, so this transform replaces only that function.
"""

from pathlib import Path
import re

TARGET = Path("src/freedreno/ir3/ir3_array_to_ssa.c")
MARKER = "DX29 resolve full trivial IR3 phi chains"

OLD_RE = re.compile(
    r"static struct ir3_register \\*\\s*"
    r"lookup_value\\(struct ir3_register \\*reg\\)\\s*\\{"
    r"\\s*(?:if \\(!reg\\)\\s*return NULL;)?"
    r"\\s*if \\(reg->instr->opc == OPC_META_PHI\\)\\s*"
    r"return reg->instr->data;\\s*return reg;\\s*\\}",
    re.MULTILINE,
)

NEW = """/* DX29 resolve full trivial IR3 phi chains. */
static struct ir3_register *
lookup_value(struct ir3_register *reg)
{
   /* A trivial phi's data can be another phi that is removed later, so
    * follow the chain to the final definition.
    */
   while (reg && reg->instr->opc == OPC_META_PHI) {
      struct ir3_register *next = reg->instr->data;
      if (next == reg)
         break;
      reg = next;
   }
   return reg;
}
"""

def apply_to_source(source: str) -> str:
    marker_count = source.count(MARKER)
    new_count = source.count(NEW)
    matches = list(OLD_RE.finditer(source))
    if marker_count or new_count:
        if marker_count == 1 and new_count == 1 and not matches:
            return source
        raise SystemExit("IR3 phi-chain: partial or corrupted marker state")
    if len(matches) != 1:
        raise SystemExit(
            "IR3 phi-chain: expected exactly one upstream lookup_value() "
            f"function, found {len(matches)}"
        )
    result = source[:matches[0].start()] + NEW.rstrip() + source[matches[0].end():]
    if result.count(MARKER) != 1 or result.count(NEW.rstrip()) != 1:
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
    print("IR3 phi-chain: PASS (full trivial-phi chain resolution enabled)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
