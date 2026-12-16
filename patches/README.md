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

## Adreno 618 GPU experiments (stacked after FS texture prefetch)

Branch: `experiment/a618-fs-prefetch-sampler-sched-api29`. Base: the successfully built and user-tested `experiment/a618-fs-prefetch-4-api29` commit `aa01e35d6125f4569bef5c5b3369d09dffe5fa0e`. The branch keeps all baseline patches and adds two independent experiments:

1. `a618_sampler_bandwidth.py`: on GPU ID 618 only, for normalized samplers without comparison or YCbCr conversion, disables anisotropic filtering and linear mip interpolation and adds a default +0.20 LOD bias. This trades some oblique/distant texture sharpness for lower sampling bandwidth. Runtime rollback: `TU_A618_TEXFAST=0`; adjust bias in hundredths with `TU_A618_LODBIAS` (0 disables the bias but keeps the sampler filter changes).

2. `a618_fs_live_pressure_sched.py`: on GPU ID 618 fragment shaders only, when the IR3 scheduler chooses among instructions with the same readiness rank, it prefers the candidate with the smaller net live-register effect before using the existing nearest-consumer tie-break. Readiness priority is unchanged. Runtime rollback: `TU_A618_FS_SCHED_LIVE=0`.

Both are experimental. The sampler patch intentionally changes texture filtering quality; the scheduler patch changes compiler instruction order but not shader semantics. Benchmark separately against the FS-prefetch baseline and inspect for visual regressions. If both reduce performance or stability, return to `experiment/a618-fs-prefetch-4-api29`.

## Additional Adreno 618 GPU experiments (stacked on Particle Stack)

Branch: `experiment/a618-fs-sam-hoist-lrz-api29`. Base: the user-tested and statically validated `experiment/a618-fs-prefetch-sampler-sched-api29` package, retaining its entire patch stack. Adds two guarded experiments:

1. `a618_fs_sampler_cluster.py`: on Adreno 618 fragment shaders only, when a texture/SFU latency window is already outstanding, schedule another independent ready texture/SFU producer before ordinary instructions. It preserves dependency, address-register, and defer checks, and caps outstanding SY producers at four. Runtime rollback: `TU_A618_FS_SAM_CLUSTER=0`. Expected benefit is better overlap of particle/effect texture fetches; it may not help shaders with few independent fetches.

2. `a618_lrz_reuse_dont_care.py`: retains prior LRZ state across `LOAD_OP_DONT_CARE` only when the GPU is Adreno 618, LRZ direction tracking is advertised, and `TU_DEBUG=sysmem` is active. GMEM and other GPUs retain upstream behavior. Runtime rollback: `TU_A618_LRZ_REUSE_DONT_CARE=0`. This is aimed at early-depth rejection when sysmem render passes reuse a depth image whose contents were not overwritten.

Both patches are experimental and runtime-device validation is pending. The LRZ change is intentionally inactive unless the renderer explicitly uses forced system-memory mode; do not set `TU_DEBUG=sysmem` globally solely to activate it without benchmarking. For rollback, use the prior `experiment/a618-fs-prefetch-sampler-sched-api29` branch.


## Adreno 618 Particle Stack v3 experiment

Branch: `experiment/a618-fs-particle-stack-v3-api29`. Base: the user-tested Particle Stack v2 commit. Adds `a618_fs_sampler_cluster_pressure.py` after the existing v2 stack. When multiple independent, ready SY producers are eligible for the existing A618 fragment sampler-cluster path, it selects the candidate with the smallest `live_effect()`, then the nearest consumer. Dependency, address-register, defer, and readiness checks are unchanged. This avoids the previous first-ready selection and aims to reduce live-register pressure while preserving texture/SFU overlap. It affects Adreno 618 fragment shaders only through the already gated cluster path. Runtime rollback: `TU_A618_FS_SAM_CLUSTER=0`. This is experimental; benchmark against v2 for average FPS, 1% low, stutter, and visual correctness.

## Adreno 618 Particle Stack v4 experiment

Branch: `experiment/a618-fs-particle-stack-v4-api29`. It is based on the user-tested v3 stack and preserves the v3 baseline branch unchanged. It adds two conservative scheduler experiments after the v3 patches:

1. `a618_fs_cluster_window.py`: reduces the A618 fragment sampler-cluster's maximum outstanding SY producer window from four to three. This trades some possible fetch overlap for lower in-flight pressure; it may improve frametime consistency but can reduce throughput. It is guarded by the existing `TU_A618_FS_SAM_CLUSTER=0` cluster rollback.
2. `a618_fs_cluster_live_guard.py`: accepts the v3-ranked cluster candidate only when its `live_effect()` is non-positive. If all ready candidates increase live-register pressure, the scheduler falls back to its existing selection path. It uses the same cluster rollback.

These are separate, source-checked patches, but both affect the sampler-cluster path and should be tested together against v3. They are hypotheses, not claimed performance gains. Compare frametime/1% low and average FPS in the same particle-heavy scene. If v4 regresses, return to `baseline/a618-fs-particle-stack-v3` or the v3 ZIP.

## Adreno 618 Particle Stack v5 experiment

Branch: `experiment/a618-fs-particle-stack-v5-api29`. It is branched from the user-tested and preserved v4 baseline. Adds two conservative A618 sampler-cluster refinements after all v4 patches:

1. `a618_fs_cluster_window2.py`: lowers the maximum tracked outstanding SY-producer window from three to two. The intent is to trade some peak texture/SFU overlap for reduced in-flight pressure and potentially steadier worst-case frametimes. It can also reduce throughput, so average FPS must be checked alongside 1% low.
2. `a618_fs_cluster_live_guard_strict.py`: changes the v4 cluster acceptance test from `live_effect() <= 0` to `live_effect() < 0`. The cluster path is used only when the candidate is expected to free live registers; zero-effect candidates fall back to the upstream scheduler path.

Both patches are A618-only because they modify the existing Adreno 618 fragment-cluster path. Existing runtime rollback remains `TU_A618_FS_SAM_CLUSTER=0`; full rollback is the unchanged `baseline/a618-fs-particle-stack-v4` branch and v4 package. This is a controlled A/B experiment, not a claim of guaranteed FPS uplift. Test the same particle-heavy scene and compare average FPS, 1% low, frametime consistency, input response, and visual correctness.
