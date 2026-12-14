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


## ThinLTO A6xx loop48 experiment

The follow-up branch `turbo/a6xx-thinlto-loop48-experiment` starts from the user-tested ThinLTO API29 Turbo stack. It changes only the existing A6xx aggressive NIR loop-unroll cap from 40 to 48, retaining the `compiler->gen == 6` guard. The regular unroll limit stays 32. This may increase shader code size or register pressure; no performance gain is assumed. The patch is source-checked and covered by unit tests. Keep it experimental until physically tested.
