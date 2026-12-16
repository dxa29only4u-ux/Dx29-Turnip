#!/usr/bin/env python3
"""Adjust Turnip's GMEM bandwidth-estimator weighting from 11 to 10.

This changes only the bandwidth estimator's GMEM weighting. It does not force
GMEM or SYSMEM, and leaves the PROFILED_IMM algorithm and its runtime sampling
logic intact. The estimator is shared across Turnip GPU generations.
"""

from pathlib import Path
import sys

TARGET = Path("src/freedreno/vulkan/tu_autotune.cc")
OLD = "gmem_bandwidth = (gmem_bandwidth * 11 + total_draw_call_bandwidth) / 10;"
NEW = "gmem_bandwidth = (gmem_bandwidth * 10 + total_draw_call_bandwidth) / 10;"
MARKER = "DX29 GMEM bandwidth estimator weighting 10."


def apply_to_source(source: str) -> str:
    old_count = source.count(OLD)
    new_count = source.count(NEW)
    marker_count = source.count(MARKER)

    if marker_count:
        if marker_count == 1 and new_count == 1 and old_count == 0:
            return source
        raise SystemExit("GMEM BW10: partial or corrupted marker state")

    if old_count != 1 or new_count != 0:
        raise SystemExit(
            "GMEM BW10: expected exactly one original estimator anchor "
            f"(old={old_count}, new={new_count}); inspect Mesa source"
        )

    result = source.replace(OLD, NEW, 1)
    result = result.replace(
        NEW,
        "/* " + MARKER + " */\n         " + NEW,
        1,
    )

    if (result.count(MARKER) != 1 or result.count(NEW) != 1 or
            result.count(OLD) != 0):
        raise SystemExit("GMEM BW10: post-write verification failed")
    return result


def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"GMEM BW10: Mesa source missing: {exc.filename}")

    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("GMEM BW10: persisted-state verification failed")

    print(
        "GMEM BW10: PASS "
        "(GMEM estimator multiplier 11 -> 10; no forced render mode)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
