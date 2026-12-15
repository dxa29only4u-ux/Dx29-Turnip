#!/usr/bin/env python3
"""Enable Mesa's adaptive preemption-latency mitigation by default on A6xx.

This is stacked on the A6xx PROFILED autotune experiment. An explicit
TU_AUTOTUNE_FLAGS value always takes precedence. Mesa masks the flag when
the GPU/driver cannot provide the required performance-counter support.
"""
import sys
from pathlib import Path

name = "a6xx_preempt_optimize.py"
target = Path("src/freedreno/vulkan/tu_autotune.cc")

try:
    source = target.read_text(encoding="utf-8")
except FileNotFoundError:
    sys.exit(f"{name}: {target} not found; run from the Mesa source root")

marker = "/* DX29 A6xx preemption-latency experiment. */"
if marker in source:
    print(f"{name}: already applied; no-op")
    raise SystemExit(0)

required = (
    "mod_flag::PREEMPT_OPTIMIZE",
    "get_supported_mod_flags",
    "const char *flags_env_str = os_get_option(\"TU_AUTOTUNE_FLAGS\");",
)
missing = [token for token in required if token not in source]
if missing:
    sys.exit(f"{name}: expected Mesa preemption support missing: {', '.join(missing)}")

anchor = "      if ((mod_flags & ~supported_mod_flags) != 0) {"
matches = source.count(anchor)
if matches != 1:
    sys.exit(f"{name}: expected one supported-flags validation point, found {matches}")

insertion = (
    f"      {marker}\n"
    "      /* Respect an explicit app/loader flags value; otherwise enable the A6xx experiment. */\n"
    "      if (!flags_env_str && device->physical_device->info->chip == A6XX) {\n"
    "         mod_flags |= (uint32_t) mod_flag::PREEMPT_OPTIMIZE;\n"
    "         if (TU_DEBUG(STARTUP))\n"
    "            mesa_logi(\"DX29 A6xx autotune default flag: PREEMPT_OPTIMIZE\");\n"
    "      }\n\n"
)
source = source.replace(anchor, insertion + anchor, 1)
target.write_text(source, encoding="utf-8")

check = target.read_text(encoding="utf-8")
if check.count(marker) != 1 or "mod_flags |= (uint32_t) mod_flag::PREEMPT_OPTIMIZE;" not in check:
    sys.exit(f"{name}: post-write verification failed")
print(f"{name}: enabled adaptive preemption mitigation by default on A6xx")
