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

## Pipeline/shader suballocation trim experiment

Branch turbo/a6xx-thinlto-loop48-suballoc-experiment is based on the user-selected ThinLTO + Loop48 build and adds only a6xx_pipeline_suballoc_trim.py. The transform is adapted from [Droid-Deck Drivers PR #29](https://github.com/Droid-Deck/Drivers/pull/29), which addresses oversized Turnip pipeline/shader command-stream suballocations.

The transform makes the emitted command-stream tail reusable only when its allocation is still the suballocator's current tail, and skips variable-count descriptor bindings in the command-size estimate. It preserves A6xx load-state space because A6xx emits that state; the reservation is omitted on later generations that do not emit it. It is source-checked and unit-tested. This targets memory allocation behavior and pipeline construction, not direct shader throughput. The reference PR's in-device validation was on Adreno 830 / Detroit: Become Human; no Adreno 618 result is claimed. Keep it experimental until it passes CI and physical-device tests.

## ThinLTO + Loop40 + suballocation trim comparison

Branch turbo/a6xx-thinlto-loop40-suballoc-experiment retains the user-tested ThinLTO API29 Turbo stack, the A6xx Loop40 patch `faux123_a6xx_small_loop_layout.py`, and pipeline/shader suballocation trimming. It deliberately omits `turbo_a6xx_loop_unroll_48.py` from `series.txt`, so the aggressive A6xx NIR unroll budget stays at 40. The regular budget remains 32.

This branch exists to compare Loop40 against the prior Loop48 + Suballoc build while keeping the suballocation patch constant. The Loop48 branch is retained unchanged. No runtime result is assumed before device testing.

## Cortex-A76 No-Preempt FPS/drop stack

The branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack` applies three transforms after the existing No-Preempt series. The depth-only output strip is A6xx-only and skips fragment, transform-feedback and pipeline-library cases. The CS BO trim (adapted from [Droid-Deck Drivers PR #29](https://github.com/Droid-Deck/Drivers/pull/29)) releases an oversized retained command-stream BO only when its recent use can be measured safely. The KGSL PWR_MAX queue constraint is adapted from [GR2port's Turnip KGSL power-constraint patch](https://github.com/junminlee2004/GR2port/blob/main/android/turnip/kgsl-power-constraint.patch); it requests the top GPU power level while a queue works and falls back to normal behaviour if the kernel refuses it. PWR_MAX may increase heat and power use. These changes are experimental; build success is not a device-performance result.


## Cortex-A76 No-Preempt FPS/drop stack v2

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v2` adds three source patches after the v1 FPSDrop Stack:
- `ir3_assume_speculatable_loads.patch`: adapted from Armada's `0019-tu-ir3-assume-speculatable-loads.patch`; relaxes descriptor-load speculation to recover early preamble scheduling. It assumes valid descriptor indices; set `TU_DEBUG=strictspec` to restore strict checks if a title crashes or renders incorrectly.
- `tu_skip_host_coherent_cache_sync.patch`: adapted from Armada's `0025-tu-skip-flush-invalidate-of-host-coherent-memory.patch`; skips cache maintenance for HOST_COHERENT allocations that do not need it. Benefit is limited to apps that call flush/invalidate on those allocations.
- `tu_serialized_retained_nir.py` + `tu/0001-tu-keep-retained-lto-nir-serialized.patch`: adapted from Droid-Deck Drivers; serializes retained post-link NIR for graphics pipeline libraries and deserializes it only when a later link needs it. This targets retained pipeline memory and pipeline-link overhead, and may help shader-pipeline hitching where retained LTO info is used.

Sources:
- https://github.com/armada-os/armada/blob/b6d66f8d8924e1089a8465f0818d2c872966c3a4/packages/armada-turnip/patches/0019-tu-ir3-assume-speculatable-loads.patch
- https://github.com/armada-os/armada/blob/b6d66f8d8924e1089a8465f0818d2c872966c3a4/packages/armada-turnip/patches/0025-tu-skip-flush-invalidate-of-host-coherent-memory.patch
- https://github.com/armada-os/armada/blob/b6d66f8d8924e1089a8465f0818d2c872966c3a4/packages/mesa/patches/0015-ir3-array-to-ssa-resolve-trivial-phi-chains.patch

These are experimental workload-dependent changes. In particular, speculatable loads trade stricter descriptor bounds validation for earlier scheduling, so correctness and stability testing is mandatory.


## Phi-chain correctness fix already present in pinned Mesa

The v3 FPS/drop experiment requested IR3 trivial phi-chain resolution. The pinned Mesa commit `cad5ef5553b83009f6e5c805011b653bd72a46db` already contains the upstream logic in `ir3_array_to_ssa.c`: `lookup_value()` follows a chain of removed `OPC_META_PHI` definitions until it reaches a kept definition. Applying another copy of this patch fails because the fix is already in the source. The v3 branch therefore verifies the source implementation and leaves the duplicate patch out of `series.txt`. This is a correctness fix, not an FPS claim.
