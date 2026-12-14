# Controlled Android build profiles

All profiles use the same pinned Mesa source commit, Android Bionic / AArch64 / KGSL target, NDK r29 revision, Android platform SDK 36, and AdrenoTools packaging path. The profile is recorded in the package name, metadata description, and external build-info file.

## Profiles

| Profile | Compiler target API | Extra compiler/linker flags | Purpose |
|---|---:|---|---|
| `baseline-api29` | 29 | None beyond the repository's existing release build | Preserve the original Dx29 baseline. |
| `banners-standard-api34` | 34 | None beyond the repository's existing release build | Isolate the compiler target API difference observed against Banners Standard. |
| `performance-thinlto` | 34 | `-O3 -fno-plt -flto=thin`; linker `-flto=thin` | Separate performance experiment based on Banners-Turnip's published performance build recipe. |
| `performance-api29-no-lto` | 29 | `-O3 -fno-plt`; no LTO | Keep the API29 target while isolating the compiler optimization flags. |
| `a6xx-d32s8-narrow-api29` | 29 | `-O3 -fno-plt`; no LTO; Mesa MR 46926 A6xx D32S8 workaround narrowing | Best-tested A6xx profile before render-mode A/B experiments. |
| `a6xx-profiled-autotune-api29` | 29 | `-O3 -fno-plt`; no LTO; D32S8 narrowing plus A6xx-only `profiled` GMEM/SYSMEM autotuning default | Test adaptive per-render-pass timing selection against the measured SYSMEM preference. |
| `a6xx-profiled-preempt-api29` | 29 | Same as above plus conditional `PREEMPT_OPTIMIZE` default for A6xx | Test Mesa's adaptive GPU preemption-latency mitigation on top of profiled GMEM/SYSMEM selection. |
| `a6xx-profiled-imm-preempt-api29` | 29 | Same as above, but uses `PROFILED_IMM` rather than `PROFILED` | Test whether early per-render-pass mode locking reduces random selection variance without harming scene transitions. |
| `turbo-a6xx-api29` | 29 | Same A6xx base profile plus vertex-stage uniform math kept out of the per-draw NIR preamble | Test the v1.3.1-style vertex uniform parallelization reimplementation. |
| `turbo-a6xx-api29` (small-loop experiment branch) | 29 | Turbo vertex change plus A6xx-only aggressive NIR loop-unroll cap of 40; normal cap remains 32 | Evaluate whether unrolling a few more analysis-approved small loops reduces branch overhead without harmful code-size or register-pressure regressions. |
| `turbo-a6xx-uav-ubwc-api29` | 29 | Same compiler flags as Turbo v0.1.1 (`baseline-api29`; no added flags) | Starts from the device-tested Turbo stack and enables experimental UBWC for storage images on A6xx; `TU_UAV_UBWC=0` opts out. |

The Android package metadata minimum API remains 29 for every profile. The compiler target API and package minimum API are different settings; raising the compiler target does not change the package's declared minimum API.

## A6xx patch experiment

Branch `experiment/a6xx-d32s8-narrow-api29` combines `performance-api29-no-lto` with Mesa MR 46926's A6xx D32S8 workaround narrowing. The patch retains the A630/A650 LATE_Z hang safeguard when stencil testing is enabled, but removes the unnecessary fallback when stencil testing is disabled.

This path only affects D32S8 depth draws where the fragment shader can discard. It is an experimental A6xx-wide code-path refinement, not a guaranteed FPS boost. Validate rendering correctness, stability, frame pacing, and input response on physical devices before considering it stable.

## A6xx profiled autotune experiment

Branch `experiment/a6xx-profiled-autotune-api29` starts from the tested D32S8-narrow API29 profile and changes only the A6xx default autotune algorithm to `profiled`. Turnip samples GMEM and SYSMEM render-pass timings and adjusts its selection probability based on measured timings. An explicit `TU_AUTOTUNE_ALGO` or drirc setting takes precedence; A7xx and newer remain unchanged. This mode can improve decisions where the bandwidth estimate is inaccurate, but Mesa documents that random sampling can increase FPS variance. Test for longer than a short scene and reject the profile if 1% low, slowmo, or input response regress.

## A6xx profiled-immediate + preemption experiment

Branch `experiment/a6xx-profiled-imm-preempt-api29` changes only the A6xx default algorithm from `PROFILED` to `PROFILED_IMM` relative to the Profiled + Preemption candidate. Mesa documents that this mode profiles the first few instances of each render pass and then keeps the selected mode; its primary intended use is repeated single-frame traces in CI, so dynamic game scenes may expose a weakness if the initial samples are not representative. Test scene changes as well as the same repeated scene, and compare FPS, 1% low, drop frequency, slowmo, glitches, and input response.

## A6xx profiled autotune + preemption experiment

Branch `experiment/a6xx-profiled-preempt-api29` stacks Mesa's `PREEMPT_OPTIMIZE` modifier on the profiled-autotune branch. It enables the flag by default only on A6xx when `TU_AUTOTUNE_FLAGS` is not explicitly set. Mesa masks the flag if the device does not expose the required draw-state and performance-counter support; initialization also verifies the required CP counters and disables the feature if they are unavailable. When a render pass is identified as latency-sensitive, Mesa can prefer GMEM and adjust tile sizing to reduce long non-preemptible GPU work. This is a latency-focused experiment, not an FPS guarantee; counter tracking and GMEM use may reduce throughput. Compare average FPS, 1% low, frequency of drops, slowmo, glitches, and input response against the Profiled-only build.


## A6xx storage-image UBWC experiment

Branch `turbo/a6xx-uav-ubwc-experiment` starts from the tested Turbo v0.1.1 source stack and changes only the A6xx storage-image UBWC eligibility check. It allows UBWC on A6xx images with `VK_IMAGE_USAGE_STORAGE_BIT` even when Mesa reports `supports_uav_ubwc` as false. The override is limited to A6xx; A7xx+ behavior is unchanged. It is enabled by default in this experiment, and `TU_UAV_UBWC=0` restores Mesa's conservative path when that environment variable is available to the driver process.

This is a risky compatibility experiment, not a validated hardware capability change. Storage-image shaders may use access patterns that are incompatible with this override and can produce incorrect rendering. Revert to the Turbo v0.1.1 ZIP at the first sign of artifacts, flicker, missing effects, or crashes. Keep compiler flags identical to the Turbo v0.1.1 build so the A/B test isolates UBWC behavior. The public reference implementation reports gains in some Switch workloads, but those results are not evidence of a gain in Naruto Storm 4.

## Interpretation

- `banners-standard-api34` is a controlled target-API comparison, not a byte-for-byte reproduction of Banners Standard.
- `performance-thinlto` keeps the API 34 target and adds ThinLTO / `-fno-plt` performance flags.
- `performance-api29-no-lto` preserves API29 while adding `-O3 -fno-plt`.
- Keep every ZIP and SHA-256 sidecar as a separate test candidate. Do not overwrite the baseline package.

## CI

Pushes to `main` build the baseline profile. The experiment branches select their named profiles automatically; `experiment/a6xx-d32s8-narrow-api29` selects `performance-api29-no-lto`, and `turbo/a6xx-uav-ubwc-experiment` selects `turbo-a6xx-uav-ubwc-api29`.

## Turbo A6xx source experiment

Branch `turbo/faux123-v1.3.1-a6xx-build` starts from the tested A6xx Profiled IMM + Preemption profile. It applies a fail-closed change to `ir3_nir_opt_preamble.c`: only movable vertex-stage ALU instructions receive zero preamble-hoisting cost, while loads and non-vertex stage costs retain Mesa's existing model. It is a source reimplementation of the v1.3.1 vertex behavior, not a byte-for-byte copy of Faux123's private patch.

Branch `turbo/a6xx-small-loop-layout-experiment` is based on the successful Turbo build and adds an isolated generation-gated loop experiment. It raises NIR's aggressive unroll iteration budget from 32 to 40 on Adreno 6xx only. Mesa only applies this aggressive budget when loop analysis says indirect loads can be pipelined or loop control flow will become constant after unrolling. The value 40 is Dx29's experimental setting and is not asserted to be Faux123's unpublished value. See `docs/TURBO-A6XX-PORT.md` for scope and validation policy.
