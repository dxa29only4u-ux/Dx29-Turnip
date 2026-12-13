#!/usr/bin/env python3
"""A6xx-only render-mode A/B: force SYSMEM instead of normal autotuning."""

import re
import sys
from pathlib import Path

name = "a6xx_prefer_sysmem.py"
target = Path("src/freedreno/vulkan/tu_cmd_buffer.cc")

try:
    source = target.read_text(encoding="utf-8")
except FileNotFoundError:
    sys.exit(f"{name}: {target} not found; run from the Mesa source root")

signature = re.compile(
    r"(static\s+bool\s+use_sysmem_rendering\s*\(\s*"
    r"struct\s+tu_cmd_buffer\s*\*\s*cmd\s*,[\s\S]*?\)\s*\{\n)"
)
matches = list(signature.finditer(source))
if len(matches) != 1:
    sys.exit(
        f"{name}: expected exactly one use_sysmem_rendering() definition, "
        f"found {len(matches)}; inspect/rebase instead of guessing"
    )

match = matches[0]
body = source[match.end():match.end() + 700]
if "TU_DEBUG(SYSMEM)" not in body:
    sys.exit(f"{name}: expected SYSMEM debug guard not found near function entry")

marker = "/* DX29 A6xx SYSMEM A/B experiment. */"
if marker in body:
    print(f"{name}: A6xx SYSMEM preference already present; no-op")
else:
    insertion = (
        f"   {marker}\n"
        "   /* Keep the normal GMEM/SYSMEM autotuner on A7xx and newer. */\n"
        "   if (cmd->device->physical_device->info->chip == A6XX)\n"
        "      return true;\n\n"
    )
    updated = source[:match.end()] + insertion + source[match.end():]
    target.write_text(updated, encoding="utf-8")

    check = target.read_text(encoding="utf-8")
    if check.count(marker) != 1:
        sys.exit(f"{name}: post-write verification failed")
    print(f"{name}: A6xx now prefers SYSMEM; A7xx+ autotuning unchanged")
