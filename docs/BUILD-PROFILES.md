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
| `turbo-a6xx-thinlto-api29` | 29 | Turbo v0.1.1 source patch stack plus `-O3 -fno-plt -flto=thin`; linker `-flto=thin` | Isolate ThinLTO's effect on the already-tested Turbo source stack without changing the Android API target. |
| `turbo/a6xx-thinlto-loop48-experiment` | 29 | ThinLTO Turbo stack plus A6xx-only aggressive NIR loop-unroll budget 48 (previously 40); normal budget remains 32 | Test whether a slightly higher eligible-loop unroll budget improves GPU shader execution without frame-pacing or code-size regressions. |
| `turbo/a6xx-thinlto-loop48-suballoc-experiment` | 29 | User-selected ThinLTO + Loop48 baseline plus pipeline/shader command-stream suballocation trimming | Test whether trimming unused pipeline/shader BO tails reduces memory waste without affecting frame pacing or rendering correctness; no FPS gain is assumed. |
| `turbo/a6xx-thinlto-loop40-suballoc-base` | 29 | ThinLTO Turbo stack + A6xx aggressive NIR unroll budget 40 + pipeline/shader command-stream suballocation trim | Selected working base for subsequent isolated A6xx Turbo experiments. |
| `turbo-a6xx-thinlto-cortex-a76-api29` | 29 | Loop40 + Suballoc base with `-O3 -fno-plt -flto=thin -mtune=cortex-a76`; linker `-flto=thin` | Isolate Cortex-A76 instruction-scheduling tuning without changing the AArch64 target ISA. |
| `turbo-a6xx-thinlto-cortex-a76-no-preempt-api29` | 29 | Same Cortex-A76 compiler flags and Loop40 + Suballoc stack, but excludes the Dx29 `PREEMPT_OPTIMIZE` default patch | Compare render-pass throughput and frame pacing without Dx29's preemption-latency mitigation. |
| `turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29` | 29 | Same No-Preempt profile plus A6xx-only depth-only pre-raster output stripping | Test removing unconsumed varying stores and their dead shader calculations without changing normal fragment-shader pipelines. |
| `turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29` | 29 | Same No-Preempt + DepthOnly Strip profile plus command-stream BO retention trimming | Test releasing retained read-only command-stream BOs that are much larger than the last safely measured usage, to reduce memory held by recycled command buffers. |
| `turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-gmem-bw10-api29` | 29 | Same stack plus GMEM bandwidth-estimator weighting changed from 11 to 10 | Test the effect of a slightly lower heuristic GMEM cost estimate on fallback render-mode decisions; it does not force GMEM/SYSMEM and PROFILED_IMM remains enabled. |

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

## Interpretation

- `banners-standard-api34` is a controlled target-API comparison, not a byte-for-byte reproduction of Banners Standard.
- `performance-thinlto` keeps the API 34 target and adds ThinLTO / `-fno-plt` performance flags.
- `turbo-a6xx-thinlto-api29` keeps API 29 and applies the same ThinLTO linker recipe on top of the tested Turbo v0.1.1 source stack.
- `performance-api29-no-lto` preserves API29 while adding `-O3 -fno-plt`.
- Keep every ZIP and SHA-256 sidecar as a separate test candidate. Do not overwrite the baseline package.

## CI

Pushes to `main` build the baseline profile. The experiment branches select their named profiles automatically; `experiment/a6xx-d32s8-narrow-api29` selects `performance-api29-no-lto` and includes the A6xx patch above.

## Turbo A6xx source experiment

Branch `turbo/faux123-v1.3.1-a6xx-build` starts from the tested A6xx Profiled IMM + Preemption profile. It applies a fail-closed change to `ir3_nir_opt_preamble.c`: only movable vertex-stage ALU instructions receive zero preamble-hoisting cost, while loads and non-vertex stage costs retain Mesa's existing model. It is a source reimplementation of the v1.3.1 vertex behavior, not a byte-for-byte copy of Faux123's private patch.

Branch `turbo/a6xx-small-loop-layout-experiment` is based on the successful Turbo build and adds an isolated generation-gated loop experiment. It raises NIR's aggressive unroll iteration budget from 32 to 40 on Adreno 6xx only. Mesa only applies this aggressive budget when loop analysis says indirect loads can be pipelined or loop control flow will become constant after unrolling. The value 40 is Dx29's experimental setting and is not asserted to be Faux123's unpublished value. See `docs/TURBO-A6XX-PORT.md` for scope and validation policy.


## Turbo v0.1.1 ThinLTO experiment

Branch `turbo/a6xx-thinlto-api29-experiment` starts from the source stack used for the tested Turbo v0.1.1 candidate. It does not add or remove any GPU-source patch. The only intended change is the compiler/linker recipe: Android API 29 with `-O3 -fno-plt -flto=thin` and linker `-flto=thin`. User testing found FPS and frame pacing effectively identical to Turbo v0.1.1, but input response improved.

Branch `turbo/a6xx-thinlto-loop48-experiment` uses that tested ThinLTO profile as its baseline and adds one isolated patch: it changes `max_unroll_iterations_aggressive` from 40 to 48 under the existing `compiler->gen == 6` guard. The regular unroll limit remains 32, and A7xx+ is untouched. The intent is to test whether a few more eligible small loops can be optimized without excessive shader code growth or register pressure. This is experimental; reject it if 1% low, frame pacing, glitches, input response or stability regress.

## ThinLTO + Loop48 suballocation experiment

Branch turbo/a6xx-thinlto-loop48-suballoc-experiment is based on the user-reported more-stable turbo/a6xx-thinlto-loop48-experiment candidate. Its single additional transform is adapted from [Droid-Deck Drivers PR #29](https://github.com/Droid-Deck/Drivers/pull/29): trim unused tail space from pipeline and shader command-stream BO suballocations, skip variable-count descriptor bindings in the allocation estimate, and avoid reserving A6xx load-state space on generations that do not emit it. A6xx retains its required load-state reservation.

The expected effect is lower or more reusable allocation footprint during pipeline/shader creation. It is not an FPS optimization claim. The reference PR reported memory savings on Adreno 830 with a pipeline-heavy game; this does not establish a performance or stability result on Adreno 618. Compare against the unmodified Loop48 artifact and reject the candidate on any rendering, crash, 1% low, stutter, or input regression.

## ThinLTO + Loop40 + suballocation trim comparison

Branch `turbo/a6xx-thinlto-loop40-suballoc-experiment` contains the selected Loop40 + Suballoc patch stack. It keeps the A6xx generation-gated Loop40 transform and Suballoc Trim transform, while omitting the Loop48 override from the active patch manifest. The resulting aggressive unroll budget is 40 on A6xx; the regular unroll budget remains 32. ThinLTO flags and all other Turbo patches are unchanged.

The user tested this combination and reported better stability, so `turbo/a6xx-thinlto-loop40-suballoc-base` is now the working base for subsequent isolated experiments. The base branch is an alias of the tested Loop40 + Suballoc source state with its baseline designation documented. Keep Loop48 variants as comparison candidates and preserve the public releases unchanged.

## Cortex-A76 CPU tuning experiment

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76` starts from the user-selected Loop40 + Suballoc base. It changes only the target compiler tuning by adding `-mtune=cortex-a76` to C and C++ compilation while retaining API 29, ThinLTO, and the existing source patch series. It does not use `-mcpu` or raise `-march`, so the generated driver remains within the repository's generic AArch64 instruction-set target. The tuning may improve scheduling on the Snapdragon 720G's A76-class performance cores, but could be neutral or worse when work runs on its efficiency cores. Reject the candidate if compilation flags are missing, or if device testing shows regressions in 1% low, stutter, input response, correctness, or stability. No FPS gain is assumed before testing.


## Cortex-A76 no-preempt comparison

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt` is created from the Cortex-A76 candidate. Its only GPU-source change is removing `patches/a6xx_preempt_optimize.py` from the active patch manifest; it retains `PROFILED_IMM`, D32S8 narrowing, vertex-uniform NIR handling, Loop40, and Suballoc Trim. The compiler configuration is unchanged: Android API 29, ThinLTO, and `-mtune=cortex-a76`. Mesa documents that preemption optimization can reduce render-pass performance while improving system/compositor responsiveness, so this A/B test checks whether removing that mitigation improves throughput or 1% low. Reject it if compositor responsiveness, slowmo, frame pacing, input, or stability regresses. Runtime validation pending.


## Cortex-A76 No-Preempt — device test record

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt` passed CI build, AdrenoTools packaging, and static ZIP validation in [run #112](https://github.com/dxa29only4u-ux/Dx29-Turnip/actions/runs/49634318689). The user then tested the package in-game and reported average 30–32 FPS, 1% low 27 FPS, no noticeable stutter, less frequent FPS drops, and excellent input response. This is currently the strongest reported result for this device/game combination. It remains an experimental candidate pending repeatability checks; it does not replace the selected Loop40 + Suballoc baseline or public releases.


## A6xx depth-only shader output stripping experiment

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip` starts from the device-tested Cortex-A76 No-Preempt profile. It adds one source transform in `tu_shader.cc`: only on A6xx, when a pipeline has no fragment shader, it removes stores to user varying outputs from the last pre-raster shader stage, then runs NIR dead-code elimination and dead-control-flow cleanup.

The transform retains position, point size, clip/cull distances, layer, viewport, primitive shading rate, clip vertex and view index. It skips pipeline-library compilations and shaders with transform-feedback outputs. It does not alter fragment-shader pipelines, the GMEM/SYSMEM estimator, preemption, cache flushes, synchronization, or the compiler/linker recipe.

The expected benefit is less shader work on depth-only pipelines such as shadow/depth passes. This is a source-level optimization hypothesis; no FPS, frame-time, or input benefit is assumed before device testing. Compare average FPS, 1% low, stutter, drops/slowmo, image correctness, crashes and input response against the parent No-Preempt build. Reject it on any regression.

## Command-stream BO retention trim experiment

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim` starts from the Cortex-A76 No-Preempt + DepthOnly Strip candidate. It adapts Droid-Deck's command-stream BO reset change: the patch records the initial BO size and measures used dwords only when the stream has read-only BOs, no read-write BOs, and the start pointer matches the last BO. At reset, it releases the retained final BO only when its capacity is more than four times the safely measured usage, then sizes the next BO from roughly twice that usage. Otherwise it preserves the existing BO reuse path. This targets excessive retained command-stream memory in apps that recycle command buffers; it does not promise higher FPS and needs device testing for frame pacing, memory behavior, rendering correctness and stability.

## GMEM bandwidth estimator weighting experiment

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-gmem-bw10` starts from the combined No-Preempt + DepthOnly Strip + CS BO Trim candidate. It changes one expression in `tu_autotune.cc`: `(gmem_bandwidth * 11 + total_draw_call_bandwidth) / 10` becomes `(gmem_bandwidth * 10 + total_draw_call_bandwidth) / 10`. This reduces the heuristic GMEM cost estimate by removing the extra 10% weighting on the base GMEM estimate. It can make GMEM more likely when the bandwidth estimator is used as the initial/fallback decision, but does not force GMEM or SYSMEM and leaves PROFILED_IMM sampling unchanged. The estimator is shared by Turnip GPU generations, so this source change is not A6xx-gated even though this build profile is based on the A6xx test stack. The upstream comment describes the original 11/10 constants as arbitrary; this is an A/B experiment, not an upstream-validated performance improvement. Compare average FPS, 1% low, render-mode stability, stutter, drops/slowmo, glitches, input response and crashes. Reject it on any regression.
