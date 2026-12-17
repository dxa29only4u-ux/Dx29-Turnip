#!/usr/bin/env python3
"""Enable cached-coherent host-visible allocations for the Winlator/x86 test.

Turnip only selects the cached-coherent memory type when KGSL reports
KGSL_MEMFLAGS_IOCOHERENT + WRITEBACK support. If unsupported, Mesa leaves the
normal uncached allocation path unchanged. This is an opt-in experiment for
x86 emulation; it does not alter GPU-local images or shader execution.
"""

from pathlib import Path

source = (
    Path(__file__).resolve().parents[1]
    / "work" / "mesa" / "src" / "freedreno" / "vulkan" / "tu_device.cc"
)
text = source.read_text()

old = "DRI_CONF_TU_OVERRIDE_UNCACHED_AS_CACHE_COHERENT(false)"
new = "DRI_CONF_TU_OVERRIDE_UNCACHED_AS_CACHE_COHERENT(true)"

if text.count(old) == 1:
    text = text.replace(old, new, 1)
elif text.count(new) == 1:
    print("Cached-coherent host-memory option is already enabled.")
else:
    raise SystemExit(
        "Expected exactly one uncached-as-cache-coherent DRI default anchor; "
        "Mesa source layout changed or the option is missing."
    )

source.write_text(text)
print(
    "Enabled tu_override_uncached_as_cache_coherent by default. "
    "KGSL capability detection still gates whether cached-coherent memory "
    "is actually used."
)
