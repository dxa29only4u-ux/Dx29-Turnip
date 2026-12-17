#!/usr/bin/env python3
"""Skip dynamic descriptor-set allocation for binds with zero dynamic offsets.

Upstream Mesa change a1715ff760 / MR 47374. dynamic_offset_offset includes
layouts before firstSet, so it may be nonzero even when this bind consumes no
dynamic offsets. dyn_idx is the count actually consumed by this bind.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "work" / "mesa" / "src" / "freedreno" / "vulkan" / "tu_cmd_buffer.cc"
text = source.read_text()

anchor = """   assert(dyn_idx == info->dynamicOffsetCount);

   if (dynamic_offset_offset) {
"""
replacement = """   assert(dyn_idx == info->dynamicOffsetCount);

   /* Sets below firstSet contribute to dynamic_offset_offset, but this bind
    * may still contain no dynamic descriptors. Only allocate/copy the
    * reserved dynamic descriptor set when this bind consumed dynamic offsets.
    */
   if (dyn_idx) {
"""

count = text.count(anchor)
if count != 1:
    raise SystemExit(
        "static-bind descriptor fastpath: expected exactly one target block, "
        f"found {count}; source revision/layout differs"
    )

source.write_text(text.replace(anchor, replacement, 1))
print("Applied static-bind dynamic descriptor fastpath (dyn_idx guard).")
