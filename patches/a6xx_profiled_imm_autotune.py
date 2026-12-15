#!/usr/bin/env python3
"""Use Mesa's profiled-immediate GMEM/SYSMEM autotuner by default on A6xx.

PROFILED_IMM measures the first few instances of a render pass and then fixes
the chosen mode. Explicit app/drirc selections remain authoritative.
"""
import sys
from pathlib import Path

name = "a6xx_profiled_imm_autotune.py"
target = Path("src/freedreno/vulkan/tu_autotune.cc")
try:
    source = target.read_text(encoding="utf-8")
except FileNotFoundError:
    sys.exit(f"{name}: {target} not found; run from the Mesa source root")

marker = "/* DX29 A6xx profiled-immediate autotune experiment. */"
if marker in source:
    print(f"{name}: already applied; no-op")
    raise SystemExit(0)

required = (
    "algorithm::PROFILED_IMM",
    "get_env_config()",
    "/* Parse the flags from the environment variable. */",
)
missing = [token for token in required if token not in source]
if missing:
    sys.exit(f"{name}: expected Mesa profiled-immediate support missing: {', '.join(missing)}")

anchor = "      /* Parse the flags from the environment variable. */\n"
matches = source.count(anchor)
if matches != 1:
    sys.exit(f"{name}: expected one autotune config insertion point, found {matches}")

insertion = (
    f"      {marker}\n"
    "      /* Explicit app / drirc selections take precedence; change only the A6xx default. */\n"
    "      if (algo_strv.empty() && device->physical_device->info->chip == A6XX) {\n"
    "         algo = algorithm::PROFILED_IMM;\n"
    "         if (TU_DEBUG(STARTUP))\n"
    "            mesa_logi(\"DX29 A6xx autotune default: PROFILED_IMM\");\n"
    "      }\n\n"
)
source = source.replace(anchor, insertion + anchor, 1)
target.write_text(source, encoding="utf-8")
check = target.read_text(encoding="utf-8")
if check.count(marker) != 1 or "algo = algorithm::PROFILED_IMM;" not in check:
    sys.exit(f"{name}: post-write verification failed")
print(f"{name}: A6xx defaults to profiled-immediate autotuning; A7xx+ unchanged")
