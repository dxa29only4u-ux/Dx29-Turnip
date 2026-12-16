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

## Experimental A6xx storage-image UBWC opt-in

Branch: `experiment/a6xx-storage-uav-ubwc-api29`. This is stacked after the stable Profiled IMM + Preemption + Zero-Work Draw baseline.

The experiment allows UBWC compression to remain enabled for A6xx images carrying `VK_IMAGE_USAGE_STORAGE_BIT`, where Mesa conservatively disables it when `supports_uav_ubwc` is false. The intended gain is lower external-memory traffic on workloads that write render data through storage images. This is not a universal FPS tweak: workloads that read and write the same storage image in a way the hardware cannot safely compress may show corruption or flicker.

The experiment is A6xx-gated. It defaults on in this test build; set `TU_UAV_UBWC=0` to restore the upstream conservative behavior. Keep the prior baseline ZIP available for rollback. Test visual correctness before benchmarking and do not treat the experimental build as a daily-driver release until it passes the target games.
