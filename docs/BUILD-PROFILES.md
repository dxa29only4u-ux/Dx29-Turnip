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


## Cortex-A76 No-Preempt FPS/drop stack experiment

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack` starts directly from `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt` and preserves its Android API 29, ThinLTO and `-mtune=cortex-a76` build configuration. It adds three source-checked transforms in one batch:

1. `a6xx_depthonly_strip.py` removes unused user-varying outputs from A6xx depth-only pipelines when no fragment shader, transform feedback or pipeline-library condition makes the transform unsafe. This can reduce vertex work for matching depth passes; scenes that do not use those passes will not benefit.
2. `a6xx_cs_bo_trim.py` releases a retained read-only command-stream BO only when recent usage is safely measurable and the allocation is more than four times that use. This limits oversized retained command-stream memory; it is not a direct shader-throughput optimization.
3. `dx29_kgsl_pwr_max.py` requests `KGSL_CONSTRAINT_PWR_MAX` for each Turnip queue context. This aims to prevent GPU DVFS downshifts while the queue is active, which may reduce frequency-related drops if the kernel accepts the constraint. It can raise power draw, battery use and temperature, and is kernel-dependent.

The PWR_MAX approach is adapted from the GR2port Turnip KGSL power-constraint patch. The two A6xx transforms are source-checked; the command-stream trim has an upstream reference in Droid-Deck Drivers PR #29. CI proves the pinned Mesa source accepts the transforms and builds; it does not prove a higher FPS or better 1% low on Adreno 618. Compare average FPS, 1% low, drops/slowmo, stutter, artifacts, crashes, input response and device temperature against the unmodified No-Preempt package. Keep the experiment separate until device testing confirms the result.


## Cortex-A76 No-Preempt FPS/drop stack v2

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v2` layers three additional Mesa patches on top of the successfully built FPSDrop Stack v1. It preserves the same API29 + ThinLTO + `-mtune=cortex-a76` profile and all v1 patches.

1. **IR3 assume speculatable loads** (Armada patch 0019; derived from the Mesa MR 42159 performance regression): allows descriptor loads to be moved into the shader preamble even when runtime indices cannot be proven safe. Armada documents up to 10% performance loss in some DX12 workloads when this optimization is not used. This assumes descriptor indices are valid; an out-of-bounds descriptor may fault earlier in the preamble. `TU_DEBUG=strictspec` restores strict upstream checks. This is the highest-risk item in this batch.
2. **Skip flush/invalidate for HOST_COHERENT memory** (Armada patch 0025): avoids walking cache lines for memory that is already host coherent. It can reduce CPU-side stalls only in workloads that call flush/invalidate on coherent allocations; it is not a general GPU throughput change.
3. **Serialized Retained NIR** (Droid-Deck Drivers): stores retained post-link NIR as a compact serialized blob and deserializes it when a later pipeline link needs it. This targets host-memory use and pipeline-library retention overhead; it may reduce pipeline creation hitching in workloads using retained LTO info, but it is not a direct shader-throughput optimization.

All three patches are applied together after the v1 stack. CI must verify clean application and compilation against the pinned Mesa commit. No FPS uplift is assumed before device testing. Reject the candidate if it causes rendering errors, crashes, worse input response, 1% low regressions or less stable frame pacing. The v1 build remains a separate fallback.


## Cortex-A76 No-Preempt FPS/drop stack v3 — Phi-Chain

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v3-phi-chain` keeps the v2 patch stack and the same Android API 29 + ThinLTO + `-mtune=cortex-a76` profile. The requested IR3 trivial phi-chain correctness fix is already present in the pinned Mesa commit `cad5ef5553b83009f6e5c805011b653bd72a46db`: `lookup_value()` follows `OPC_META_PHI` definitions until it reaches a definition that is kept. The v3 build checks for that exact source logic before applying the patch manifest, and does not apply a duplicate standalone patch. This is a compiler correctness safeguard, not a direct FPS optimization. The v3 artifact is separate from v2; device validation remains pending.



## Cortex-A76 No-Preempt FPS/drop stack v4 — KGSL + Z-Mutable

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v4-kgl-submit-membudget-zmutable` is based on the user-tested v3 Phi-Chain branch and retains its full patch series and API29 + ThinLTO + `-mtune=cortex-a76` profile. It adds:

1. **KGSL threaded submit** (ARMSX2 commit `a2569bef6659cb6fe98f643a28d75970279ab022`): selects `VK_QUEUE_SUBMIT_MODE_THREADED` on KGSL so the runtime queue thread, rather than the application's submission thread, waits for a GPU wake-up after inter-frame power collapse. The source measurements were on Adreno 722; benefit on Adreno 618 is unverified.

2. **MemAvailable cache** (ARMSX2 commit `8c968a1915896a3aef019b181e025471d945ea8a`): caches the `/proc/meminfo` available-memory query for 100 ms to reduce repeated open/read/close overhead during Vulkan heap-budget queries. This reduces CPU overhead only when the app queries budgets frequently.

3. **Z-Mutable UBWC** (Armada Turnip patch `0011-tu-z-mutable-ubwc.patch`): allows eligible mutable-format images on A6xx to retain tiled/UBWC layouts. It can reduce memory bandwidth, but is the highest-risk addition because image-format reinterpretation and copy paths may be workload-sensitive. The companion copy-format patch is documented for A740 and is intentionally omitted on this Adreno 618 target.

These patches are experiments, not guaranteed FPS improvements. Reject v4 if it causes color swaps, corrupted textures, flicker, missing surfaces, crashes, worse input latency, or less stable frame pacing. Compare average FPS, 1% low, frame drops/slowmo, input response, glitches and temperature against v3. V3 remains the fallback.
