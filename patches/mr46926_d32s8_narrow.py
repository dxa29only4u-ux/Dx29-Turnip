#!/usr/bin/env python3
"""Apply Mesa MR 46926's narrowly scoped A6xx D32S8 workaround fix.

Source: The412Banner/Banners-Turnip, patches/mr46926_d32s8_narrow.py
Upstream: Mesa MR 46926 by Danylo Piliaiev (opened 2026-11-30).
Target: A6xx only. Keeps the A630/A650 safety workaround when stencil testing
is enabled, but avoids forcing LATE_Z when stencil testing is disabled.
"""

import sys
from pathlib import Path

name = "mr46926_d32s8_narrow.py"
target = Path("src/freedreno/vulkan/tu_cmd_buffer.cc")

try:
    source = target.read_text()
except FileNotFoundError:
    sys.exit(f"{name}: {target} not found; run from the Mesa source root")

old = (
    "   /* A630/A650 hangs with this combination of states. */\n"
    "   if (CHIP == A6XX && zmode == A6XX_EARLY_Z_LATE_Z && depth_format == VK_FORMAT_D32_SFLOAT_S8_UINT &&\n"
    "       fs_kill_fragments)\n"
    "      zmode = A6XX_LATE_Z;\n"
)
new = (
    "   /* A630/A650 hangs with this combination of states. From fuzz testing only draws with stencil test enabled\n"
    "    * need LATE_Z.\n"
    "    */\n"
    "   if (CHIP == A6XX && zmode == A6XX_EARLY_Z_LATE_Z && depth_format == VK_FORMAT_D32_SFLOAT_S8_UINT &&\n"
    "       fs_kill_fragments && stencil_test_enable)\n"
    "      zmode = A6XX_LATE_Z;\n"
)
already_applied = "fs_kill_fragments && stencil_test_enable)\n      zmode = A6XX_LATE_Z;"

matches = source.count(old)
if matches == 1:
    source = source.replace(old, new, 1)
    target.write_text(source)
    if source.count(new) != 1:
        sys.exit(f"{name}: post-write verification failed")
    print(f"{name}: applied A6xx D32S8 narrowing (MR 46926)")
elif matches == 0 and already_applied in source:
    print(f"{name}: equivalent MR 46926 change already exists; no-op")
elif matches == 0 and (
    "A630/A650 hangs" not in source
    and "depth_format == VK_FORMAT_D32_SFLOAT_S8_UINT &&\n       fs_kill_fragments" not in source
):
    print(f"{name}: Mesa no longer has the old workaround; no-op")
else:
    sys.exit(
        f"{name}: expected D32S8 workaround did not match exactly "
        f"(matches={matches}); inspect/rebase instead of guessing"
    )
