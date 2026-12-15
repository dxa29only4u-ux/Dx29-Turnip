# Dx29-Turnip

Custom **Mesa Turnip Vulkan driver build project** for Qualcomm Adreno GPUs.

Dx29-Turnip maintains a reproducible Android ARM64/KGSL build pipeline and experimental Turnip profiles. The repository separates the clean upstream build on `main` from device/profile-specific experimental builds and their test evidence.

## Current status

| Track | Status | Details |
|---|---|---|
| Main build pipeline | CI build and static package validation | Mesa `27.0.0-devel`, pinned source commit, Android Bionic / ARM64 / KGSL |
| A6xx experimental profile | Built and tested in-game | Profiled IMM + preemption optimization; see [A6xx test record](#a6xx-experimental-profile) |
| Universal compatibility | Not claimed | Experimental profile is not a universal Adreno configuration |

## Latest experimental release

**Release:** [Dx29-Turnip-Experimental](https://github.com/dxa29only4u-ux/Dx29-Turnip/releases/tag/v0.1.0-a6xx-profiled-imm-preempt-api29)

The release contains only the two installable driver packages. Build-info and checksum sidecar files are intentionally not attached to the release.

| Variant | Download | Profile |
|---|---|---|
| Normal | [Dx29-Turnip.v0.1.0.zip](https://github.com/dxa29only4u-ux/Dx29-Turnip/releases/download/v0.1.0-a6xx-profiled-imm-preempt-api29/Dx29-Turnip.v0.1.0.zip) | A6xx D32S8 narrowing + Profiled IMM + preemption optimization |
| Turbo | [Dx29-Turnip-Turbo-v0.1.1.zip](https://github.com/dxa29only4u-ux/Dx29-Turnip/releases/download/v0.1.0-a6xx-profiled-imm-preempt-api29/Dx29-Turnip-Turbo-v0.1.1.zip) | Normal patches + vertex uniform-work reimplementation + A6xx small-loop experiment |

### Turbo-specific changes

Turbo is based on the Normal A6xx profile and adds two independently maintained experiments:

- **Vertex-stage uniform work:** keeps movable vertex-stage ALU instructions out of the per-draw NIR preamble while preserving the remaining eligibility checks. This is a Dx29 reimplementation inspired by the public Faux123 v1.3.1 release notes; it is not claimed to reproduce unpublished upstream patch code.
- **A6xx small-loop tuning:** raises NIR's aggressive loop-unroll limit from 32 to 40 for A6xx only. The regular loop-unroll limit remains 32; other Adreno generations are not targeted by this change.

**Reported Turbo test:** Average 30–31 FPS, 1% low 26 FPS, smoother and consistent frame pacing, no observed rendering glitches or crashes, and input response unchanged. These are user-reported results from one device/game configuration, not a cross-device benchmark.

Both packages are experimental. Keep a known-good driver available before switching, and do not assume either profile is suitable for every Adreno GPU or game.

## A6xx experimental profile

**Normal variant:** Dx29 Turnip — A6xx Profiled IMM + Preemption API29  
**Tested source:** Mesa `27.0.0-devel`, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`  
**Tested build commit:** `79f881c67d1760f1cdcfc2cf681574555070ee25`  
**Profile branch:** `experiment/a6xx-profiled-imm-preempt-api29`

### Included changes

- A6xx D32S8 format narrowing.
- Profiled immediate-mode (IMM) tuning.
- Preemption optimization for the Android API 29 target.
- Android ARM64 / KGSL Turnip driver packaging for AdrenoTools.

### Reported in-game results

Results below are from the reported test session, not a synthetic benchmark:

| Metric | Result |
|---|---:|
| Average FPS | 30–31 |
| 1% low | 25 FPS |
| Stutter | Not noticeable |
| Rendering glitches | None observed |
| Input latency | Consistently felt lower than the preceding A6xx profile |

These results describe one tested device/game configuration. They do not guarantee the same performance on other devices, games, Android versions, or driver loaders. The observed frame rate is around 30 FPS; this profile should not be described as an FPS-unlock or guaranteed higher-FPS build.

## Skipped experiment — A6xx UAV UBWC

**Branch:** [`turbo/a6xx-uav-ubwc-experiment`](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-uav-ubwc-experiment)

This experiment was built successfully, then tested on-device and **not selected**. The reported input response felt better, but frame pacing was unstable. Stable frame delivery takes priority, so this patch is excluded from the recommended driver and must not replace the known-good Turbo v0.1.1.

The branch and package naming are retained only as an experiment record. Do not use this build as the daily driver. Roll back to [`Dx29-Turnip-Turbo-v0.1.1.zip`](https://github.com/dxa29only4u-ux/Dx29-Turnip/releases/download/v0.1.0-a6xx-profiled-imm-preempt-api29/Dx29-Turnip-Turbo-v0.1.1.zip).

## Previous A6xx comparison candidate — ThinLTO + Loop48

**Branch:** [turbo/a6xx-thinlto-loop48-experiment](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop48-experiment)

This earlier candidate combines the tested Turbo v0.1.1 source patch stack with Android compile API 29, -O3 -fno-plt -flto=thin, linker -flto=thin, and an A6xx-only aggressive NIR loop-unroll budget of 48. The regular unroll budget remains 32. It remains available as a comparison branch, but it is no longer the selected working base.

The earlier [ThinLTO API29 candidate](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-api29-experiment) showed similar FPS and frame pacing to Turbo v0.1.1 with better input response.

## Previous experiment — pipeline/shader suballocation trim

**Branch:** [turbo/a6xx-thinlto-loop48-suballoc-experiment](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop48-suballoc-experiment)

This comparison branch was created from the earlier Loop48 candidate and adds one separate memory-footprint experiment adapted from [Droid-Deck Drivers PR #29](https://github.com/Droid-Deck/Drivers/pull/29). It trims the unused tail of pipeline and shader command-stream suballocations when the allocation is still at the suballocator's current tail, and aligns descriptor-size accounting with variable-count descriptor bindings. A6xx load-state reservations are preserved; the non-A6xx path avoids reserving load-state command space that it does not emit.

The expected benefit is less wasted pipeline/shader BO space and more reusable suballocator capacity, not a guaranteed FPS increase. The strongest published device evidence for the reference change is a memory-use fix on Adreno 830 during a large pipeline-compilation workload, not an Adreno 618 game benchmark. Runtime behavior on the target device remains to be tested. The rejected UAV UBWC experiment is not included.

Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop48-Suballoc-Experiment.zip is a separate CI artifact. Keep the Loop48 build and Turbo v0.1.1 available for rollback.


## Current experimental base — ThinLTO + NIR Loop40 + Suballoc Trim

**Base branch:** [turbo/a6xx-thinlto-loop40-suballoc-base](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-base)  
**Build/test branch:** [turbo/a6xx-thinlto-loop40-suballoc-experiment](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-experiment)

This is the selected working baseline for the next A6xx Turbo experiments. It keeps the tested Turbo v0.1.1 source patch stack, ThinLTO API29 with `-O3 -fno-plt -flto=thin` and linker `-flto=thin`, the A6xx aggressive NIR loop-unroll budget at 40, regular loop-unroll budget at 32, and the pipeline/shader Suballoc Trim patch. The Loop48 override is not active.

The user tested this Loop40 + Suballoc combination and reported that it is more stable. No new numeric FPS or 1% low figures were supplied, so the baseline selection is based on the reported stability result rather than a claimed FPS gain. Future isolated patches should branch from `turbo/a6xx-thinlto-loop40-suballoc-base`; keep the Loop48 branches unchanged for comparison.

The original experiment branch completed CI successfully, including Android ARM64 compilation, AdrenoTools ZIP packaging, and static package validation. The CI artifact is associated with [run #84](https://github.com/dxa29only4u-ux/Dx29-Turnip/actions/runs/49269980578). This experimental baseline does not replace the public Normal or Turbo releases.
 
## Main CI build

The default `main` workflow builds Mesa Turnip for:

- Android Bionic / `arm64-v8a` / KGSL.
- Android NDK r29, pinned revision `29.0.14206865`.
- Android compile API 29 and AdrenoTools metadata minimum API 29.
- Mesa platform SDK 36.
- Mesa baseline `27.0.0-devel`, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`.

The main branch's `patches/series.txt` is intentionally empty. The A6xx experimental profile is maintained separately; do not assume its optimizations are included in a clean `main` build.

## Package format

The build produces an AdrenoTools ZIP containing:

- `libvulkan_freedreno.so`
- `meta.json`
- Build outputs may include SHA-256 checksum and build-information sidecars for validation. These sidecars are not attached to the public experimental release; the release contains only the two driver ZIPs.

## Validation and limitations

CI validates ZIP integrity, required package files, AdrenoTools metadata, ELF64/AArch64 architecture, and the checksum sidecar. Static validation confirms package structure only; it does not prove that a driver loads correctly or behaves correctly at runtime.

The A6xx profile has reported in-game testing as described above. Broader device coverage, long-duration stability, Vulkan conformance, and rendering correctness across different games/devices have not been established. No universal Adreno compatibility claim is made.

## Build

1. Open **Actions → Manual Android Turnip Build → Run workflow**.
2. Enter a full 40-character Mesa Git commit SHA.
3. Start the workflow and download the generated artifact after CI succeeds.

Changes to build scripts, build requirements, the workflow, or patch manifest on `main` also trigger CI. CI uploads a temporary artifact retained for 14 days; this workflow does not publish a GitHub Release.

## Repository layout

- `patches/`: ordered Mesa patch manifest and patch files.
- `scripts/`: source checkout, preparation, build, packaging, and validation.
- `build/`: host build requirements.
- `variants/`: target profiles and compatibility evidence.
- `.github/workflows/`: GitHub Actions build and release workflows.
- `docs/`: project architecture, build state, and validation policy.

## Release policy

A successful compile and static package check are not sufficient for a stable public release. Release notes should identify the exact source/build commit, profile, toolchain, target API, known limitations, device/game test results, and checksums. Experimental builds must remain clearly labeled as experimental.

## Upstream references

- [Mesa Android build documentation](https://docs.mesa3d.org/android)
- [Mesa license information](https://docs.mesa3d.org/license.html)
- [Mesa Freedreno / Turnip documentation](https://docs.mesa3d.org/drivers/freedreno.html)
- [Mesa source](https://gitlab.freedesktop.org/mesa/mesa)
- [AdrenoTools](https://github.com/bylaws/AdrenoToolsDrivers)
- [Reference build layout](https://github.com/The412Banner/Banners-Turnip)


## CPU tuning experiment — Cortex-A76

**Branch:** [turbo/a6xx-thinlto-loop40-suballoc-cortex-a76](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76)

This separate candidate starts from the selected Loop40 + ThinLTO + Suballoc base and adds only `-mtune=cortex-a76` for C/C++ compilation. The build checks that Meson propagated the flag to target compile commands. It keeps the generic AArch64 instruction-set target (no `-mcpu` or raised `-march`). This is a CPU code-generation experiment, not a proven FPS improvement; runtime results are pending.


## Cortex-A76 no-preempt comparison

**Branch:** [turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt)

This candidate is based on the Cortex-A76 Loop40 + Suballoc build and removes only Dx29's default `PREEMPT_OPTIMIZE` patch. ThinLTO, `-mtune=cortex-a76`, PROFILED_IMM autotuning, vertex-uniform handling, Loop40 and Suballoc Trim remain unchanged. The goal is to compare render throughput and 1% low against the Cortex-A76 build while watching for worse system/compositor responsiveness or frame pacing. Runtime validation pending; keep the selected baseline and stable releases unchanged.


## Cortex-A76 No-Preempt — device test record

**Branch:** [`turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt`](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt)  
**Build:** [GitHub Actions run #112](https://github.com/dxa29only4u-ux/Dx29-Turnip/actions/runs/49634318689) — passed Android ARM64 build, AdrenoTools packaging, and static package validation.  
**Package:** `Dx29-Turnip-Turbo-v0.1.1-ThinLTO-A6xx-Loop40-Suballoc-Cortex-A76-No-Preempt-Experiment.zip`

User-reported in-game results on the target device:

| Metric | Result |
|---|---:|
| Average FPS | 30–32 |
| 1% low | 27 |
| Stutter | None noticed |
| FPS drops | Less frequent |
| Input response | Excellent |

This is the strongest reported result among the recent Loop40 experiments. It remains a device-specific experimental candidate, not a universal performance claim. Keep the selected Loop40 + Suballoc base branch and public releases unchanged until repeat testing confirms the result.


## Current experimental base — Cortex-A76 No-Preempt

**Base branch:** [turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt)

The user selected this as the new working base after reporting 30–32 FPS, 1% low 27, no noticeable stutter, fewer FPS drops, and excellent input response. It retains ThinLTO, `-mtune=cortex-a76`, A6xx Loop40, Suballoc Trim, D32S8 narrowing, vertex-uniform handling, and PROFILED_IMM, with Dx29's PREEMPT_OPTIMIZE default excluded.

**Next isolated test:** [Cortex-A76 No-Preempt + GMEM BW10](https://github.com/dxa29only4u-ux/Dx29-Turnip/tree/turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-gmem-bw10) changes only the GMEM bandwidth estimator weighting from 11 to 10, adapted from Droid-Deck Drivers. It does not force GMEM/SYSMEM. This is an untested experiment; keep the No-Preempt parent as the selected base unless the new build passes CI and device testing.
