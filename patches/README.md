# Patch stack

Patches and narrowly scoped source transforms are kept outside the Mesa checkout and applied in the explicit order listed by series.txt.

Each entry must include:
- upstream issue/MR or original author/source;
- exact Mesa base commit tested;
- affected GPU generation(s);
- technical rationale and expected behavior;
- test evidence and known regressions;
- whether it is stable or experimental.

The apply script supports:
- `.patch`: requires a successful `git apply --check` before application;
- `.py`: an explicit, source-checked transform that must fail on unexpected source changes.

## A6xx D32S8 workaround narrowing

`mr46926_d32s8_narrow.py` mirrors Mesa MR 46926 by Danylo Piliaiev. It narrows the EARLY_Z_LATE_Z workaround to draws with stencil testing enabled, preserving the A630/A650 hang safeguard while avoiding unnecessary LATE_Z fallback otherwise. This is an experiment and only helps if the game uses the affected D32S8 + fragment-discard path.

## A6xx SYSMEM preference experiment

`a6xx_prefer_sysmem.patch` is a controlled A/B experiment inspired by the public Banners-Turnip `force_sysmem_no_autotuner.patch`. Unlike the upstream example's unconditional return, this patch checks `info->chip == A6XX`: A6xx devices are forced to SYSMEM rendering while A7xx and newer continue using the normal autotuner. The aim is to measure whether this game's render-pass pattern benefits from SYSMEM rather than the default GMEM/SYSMEM selection.

This can increase memory bandwidth or reduce throughput on some workloads. No performance gain is assumed; retain only if device testing improves 1% low/frame pacing without visual errors or instability.

Do not add speculative register values, GPU IDs, broad memory-policy overrides, or undocumented performance tweaks.
