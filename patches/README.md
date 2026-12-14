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

The current experimental A6xx entry is Mesa MR 46926 by Danylo Piliaiev. It narrows the D32S8 EARLY_Z_LATE_Z workaround to draws with stencil testing enabled, preserving the A630/A650 hang safeguard while avoiding an unnecessary LATE_Z fallback otherwise. It may only help workloads that exercise this exact D32S8 + fragment-discard path; a measurable game uplift is not guaranteed.

Do not add speculative register values, GPU IDs, broad memory-policy overrides, or undocumented performance tweaks.

## Turbo A6xx storage-image UBWC experiment

`patches/turbo_a6xx_uav_ubwc.py` modifies the storage-image UBWC eligibility check in `src/freedreno/vulkan/tu_image.cc`. Based on the public experimental approach in `seph1709/turnip-a6xx-ubwc`, it allows storage-image UBWC when the GPU generation is A6xx. It is enabled by default in this branch; `TU_UAV_UBWC=0` restores Mesa's conservative behavior if the environment variable is passed to the driver process.

This override does not prove that every A6xx storage-image access pattern is safe. Incorrect rendering is possible. It is a separate test branch based on the Turbo v0.1.1 stack and must not be merged into the public release without physical-device rendering validation.
