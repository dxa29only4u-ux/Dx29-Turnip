#!/usr/bin/env python3
"""Tune Turnip's GMEM bandwidth estimator from multiplier 11 to 10.

Adapted from Droid-Deck/Drivers patches/scripts/autotune_bandwidth.py.
This changes the estimator only; it does not force GMEM or SYSMEM. The
PROFILED_IMM autotuner remains active and continues to measure render passes.
"""
from mesa_edit import replace

replace(
    "src/freedreno/vulkan/tu_autotune.cc",
    "gmem_bandwidth = (gmem_bandwidth * 11 + total_draw_call_bandwidth) / 10;",
    "gmem_bandwidth = (gmem_bandwidth * 10 + total_draw_call_bandwidth) / 10;",
    "GMEM bandwidth multiplier 11 -> 10",
)
