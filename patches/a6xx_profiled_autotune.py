#!/usr/bin/env python3
"""Use Mesa's profiled GMEM/SYSMEM autotuner by default on A6xx only.

Explicit TU_AUTOTUNE_ALGO or drirc configuration takes precedence.
This keeps the experiment isolated to A6xx and preserves normal behavior
for A7xx and newer GPUs.
"""
import sys
from pathlib import Path

name = "a6xx_profiled_autotune.py"
target = Path("src/freedreno/vulkan/tu_autotune.cc")
try:
    source = target.read_text(encoding="utf-8")
except FileNotFoundError:
    sys.exit(f"{name}: {target} not found; run from the Mesa source root")

if "algorithm::PROFILED" not in source or "get_env_config()" not in source:
    sys.exit(f"{name}: profiled autotune implementation not found; inspect/rebase instead of guessing")

marker = "/* DX29 A6xx profiled-autotune experiment. */"
if marker in source:
    print(f"{name}: already applied; no-op")
else:
    anchor = "      /* Parse the flags from the environment variable. */\n"
    matches = source.count(anchor)
    if matches != 1:
        sys.exit(f"{name}: expected one autotune config insertion point, found {matches}")
    insertion = (
        f"      {marker}\n"
        "      /* Explicit app / drirc selections take precedence; change only the A6xx default. */\n"
        "      if (algo_strv.empty() && device->physical_device->info->chip == A6XX) {\n"
        "         algo = algorithm::PROFILED;\n"
        "         if (TU_DEBUG(STARTUP))\n"
        "            mesa_logi(\"DX29 A6xx autotune default: PROFILED\");\n"
        "      }\n\n"
    )
    source = source.replace(anchor, insertion + anchor, 1)
    target.write_text(source, encoding="utf-8")
    check = target.read_text(encoding="utf-8")
    if check.count(marker) != 1 or "algo = algorithm::PROFILED;" not in check:
        sys.exit(f"{name}: post-write verification failed")
    print(f"{name}: A6xx defaults to profiled GMEM/SYSMEM autotuning; A7xx+ unchanged")
