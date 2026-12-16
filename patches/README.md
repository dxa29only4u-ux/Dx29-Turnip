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

## Adreno 618 fragment texture-prefetch experiment

Branch: `experiment/a618-fs-prefetch-4-api29`. This branch starts from the stable Profiled IMM + Preemption + Zero-Work Draw baseline; it does not include the UBWC experiment.

Mesa's IR3 compiler already enables fragment texture prefetch when the device feature flag allows it. The compiler selects up to four eligible texture samples for pre-dispatch, but applies a conservative instruction-count heuristic: two slots for shaders below 50 NIR instructions, three below 70, and four otherwise. This experiment raises the cap to the hardware maximum of four on GPU ID 618 only. It does not loosen eligibility: only the existing pass's supported simple 2D samples with pixel-interpolated coordinates remain candidates.

Expected benefit: hide some texture-fetch latency on small/medium fragment shaders that contain at least three or four eligible samples, which may occur in particle/effect rendering. It will do nothing for shaders whose UVs are transformed, have dynamic LOD/derivatives, are not in the entry block, or do not have enough eligible samples. More prefetch can also increase start-up/register pressure, so FPS gains are not guaranteed.

Rollback: use the stable branch `experiment/a6xx-profiled-imm-preempt-zero-work-draw-api29`; no changes are made to that branch. This is an isolated experimental build, not a universal A6xx default.
