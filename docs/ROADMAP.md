# Roadmap

## Phase 0 — Repository restructuring
- [x] Define the repository as a Mesa Turnip driver build project.
- [x] Remove the unrelated Android launcher scaffold.
- [x] Document target scope and architecture.

## Phase 1 — Baseline and toolchain
- [x] Pin Mesa baseline: 27.0.0-devel, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`.
- [x] Define Android Bionic / AArch64 / KGSL.
- [x] Pin NDK r29 revision and official archive checksum.
- [x] Set compiler target API and metadata minApi to 29.
- [ ] Pin exact resolved Python/Meson/Ninja dependency versions.

## Phase 2 — Build and packaging
- [x] Exact full-SHA Mesa checkout.
- [x] Strict ordered patch manifest with separately maintained experimental A6xx/Turbo patch stacks.
- [x] Android cross-build pipeline.
- [x] AdrenoTools packaging and SHA-256 output.
- [x] Diagnose and correct the SDK NDK alias mismatch (r27d was initially selected instead of r29).
- [x] Verify actual NDK revision 29.0.14206865.
- [x] Raise minimum Android API to 29 based on compiler diagnostics.
- [x] Upgrade GitHub Actions to Node.js 24-compatible action versions.
- [x] Complete ARM64 Turnip compilation with NDK r29.
- [x] Package AdrenoTools ZIP and pass current static artifact validation.
- [x] Upload CI artifact (run: https://github.com/dxa29only4u-ux/Dx29-Turnip/actions/runs/49149687320).

## Phase 3 — Runtime validation
- [ ] Load the package through a compatible AdrenoTools driver loader.
- [ ] Run Vulkan enumeration and graphics smoke tests.
- [ ] Test real workloads for stability, rendering correctness, crashes, and thermal behavior.
- [ ] Record GPU model, Android version, loader version, and results.
- [ ] Establish a tested compatibility matrix before marking variants stable.

## Phase 4 — Reproducibility and releases
- [ ] Pin exact resolved Python/Meson/Ninja dependency versions.
- [ ] Add a build manifest containing exact NDK revision and compiler details.
- [ ] Publish a release only after runtime validation.
- [ ] Publish source commit, tool versions, licenses, metadata, and checksums.
- [ ] Add release notes and rollback guidance.

**Current status:** the Normal and Turbo v0.1.1 packages have passed device testing in the reported Adreno 618 workload. The follow-up A6xx storage-image UBWC experiment built and passed static package validation, but was rejected after device testing: input response felt better while frame pacing became unstable. It is not part of the recommended variants; Turbo v0.1.1 remains the stable baseline.


## Phase 5 — Turbo ThinLTO experiment
- [x] Create a separate API29 experiment branch from the Turbo v0.1.1 source patch stack.
- [x] Keep the GPU-source patch series unchanged and isolate compiler/linker ThinLTO settings.
- [ ] Complete CI compilation and static package validation.
- [ ] Test on the same Adreno 618 workload as Turbo v0.1.1.
- [ ] Keep Turbo v0.1.1 as the default unless frame pacing, 1% low, correctness, and stability are at least equivalent.

**Experiment branch:** `turbo/a6xx-thinlto-api29-experiment`.  
**Expected package:** `Dx29-Turnip-Turbo-v0.1.1-ThinLTO-API29-Experiment.zip`.
