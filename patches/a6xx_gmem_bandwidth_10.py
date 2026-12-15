#!/usr/bin/env python3
"""Tune Turnip's GMEM bandwidth estimator from multiplier 11 to 10.

Adapted from Droid-Deck/Drivers patches/scripts/autotune_bandwidth.py.
This changes the estimator only; it does not force GMEM or SYSMEM. The
PROFILED_IMM autotuner remains enabled.
"""
import sys
from pathlib import Path

name = "a6xx_gmem_bandwidth_10.py"
target = Path("src/freedreno/vulkan/tu_autotune.cc")
try:
    source = target.read_text(encoding="utf-8")
except FileNotFoundError:
    sys.exit(f"{name}: {target} not found; run from the Mesa source root")

old = "gmem_bandwidth = (gmem_bandwidth * 11 + total_draw_call_bandwidth) / 10;"
new = "gmem_bandwidth = (gmem_bandwidth * 10 + total_draw_call_bandwidth) / 10;"
if source.count(new) == 1 and source.count(old) == 0:
    print(f"{name}: multiplier 10 already present; no-op")
elif source.count(old) == 1 and source.count(new) == 0:
    source = source.replace(old, new, 1)
    target.write_text(source, encoding="utf-8")
    check = target.read_text(encoding="utf-8")
    if check.count(new) != 1 or check.count(old) != 0:
        sys.exit(f"{name}: post-write verification failed")
    print(f"{name}: changed GMEM bandwidth multiplier 11 -> 10")
else:
    sys.exit(
        f"{name}: expected exactly one unmodified GMEM bandwidth anchor "
        f"(old={source.count(old)}, new={source.count(new)}); inspect Mesa source"
    )
