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

## Cortex-A76 No-Preempt FPS/drop stack v3

Branch `turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v3` is based on the successful v2 build. It retains every v2 patch, including IR3 speculatable descriptor loads, HOST_COHERENT cache-sync skip, and Serialized Retained NIR. Three further patches are appended:

1. **IR3 trivial phi-chain resolution** (source-checked adaptation of Armada/Mesa patch 0015): follows chained trivial SSA phi definitions during IR3 array-to-SSA lowering. The transform accepts an already-resolved upstream implementation, or replaces only the known legacy one-step lookup. This addresses compiler IR correctness when one trivial phi points to another phi that is removed later. Treat it as a correctness/stability fix, not a direct FPS optimization.
2. **Z-Mutable UBWC** (Armada Turnip patch 0011): keeps selected mutable-format images tiled and allows UBWC where format/view compatibility checks consider it safe. This may reduce memory traffic when a workload creates compatible mutable images; the game may not exercise that path.
3. **Z-Mutable UBWC copy-format tracking** (Armada Turnip patch 0012): the companion change tracks the format actually used to write mutable UBWC images and uses it during copies, avoiding image/view format mismatches during UBWC decode.

The phi-chain source transform is idempotent and checks the exact lookup function before editing it. The two Z-Mutable patches must be applied together and in this order. They are distinct from the previously rejected TU_UAV_UBWC experiment. They remain experimental and may cause rendering or color corruption on unsupported image/view combinations. Check image correctness, crashes, frame pacing, 1% low and input response. CI build success is not proof of a performance gain or device stability.

Sources:
- https://github.com/armada-os/armada/blob/b6d66f8d8924e1089a8465f0818d2c872966c3a4/packages/mesa/patches/0015-ir3-array-to-ssa-resolve-trivial-phi-chains.patch
- https://github.com/armada-os/armada/blob/b6d66f8d8924e1089a8465f0818d2c872966c3a4/packages/armada-turnip/patches/0011-tu-z-mutable-ubwc.patch
- https://github.com/armada-os/armada/blob/b6d66f8d8924e1089a8465f0818d2c872966c3a4/packages/armada-turnip/patches/0012-tu-z-mutable-ubwc-copy-format.patch
