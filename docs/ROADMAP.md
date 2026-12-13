# Roadmap

## Phase 0 — Repository restructuring
- [x] Define the repository as a Mesa Turnip driver build project.
- [x] Remove the unrelated Android launcher scaffold.
- [x] Document target scope and architecture.

## Phase 1 — Baseline and toolchain
- [x] Pin Mesa baseline: 27.0.0-devel, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`.
- [x] Define Android Bionic / AArch64 / KGSL.
- [x] Pin NDK r29 revision and official archive checksum.
- [x] Align compiler target API and metadata minApi at 28.
- [ ] Pin exact resolved Python/Meson/Ninja dependency versions.

## Phase 2 — Build and packaging
- [x] Exact full-SHA Mesa checkout.
- [x] Strict ordered patch manifest (currently empty).
- [x] Android cross-build pipeline.
- [x] AdrenoTools packaging and SHA-256 output.
- [x] First complete build and artifact upload.
- [x] Diagnose NDK alias mismatch: first artifact used NDK 27.3.13750724 although workflow configuration said r29.
- [x] Add actual NDK revision validation and official r29 fallback download.
- [x] Upgrade GitHub Actions to Node.js 24-compatible action versions.
- [ ] Confirm corrected r29/API28 build through CI.

## Phase 3 — Runtime validation
- [ ] Load the package through a compatible AdrenoTools driver loader.
- [ ] Run Vulkan enumeration and graphics smoke tests.
- [ ] Test real workloads for stability, rendering correctness, crashes, and thermal behavior.
- [ ] Record GPU model, Android version, loader version, and results.
- [ ] Establish a tested compatibility matrix before marking variants stable.

## Phase 4 — Releases and maintenance
- [ ] Publish a release only after runtime validation.
- [ ] Publish source commit, NDK/tool versions, licenses, metadata, and checksums.
- [ ] Add release notes and rollback guidance.
- [ ] Add scheduled upstream tracking only after a stable baseline exists.

**Current status:** the first CI build produced a driver package, but audit found it silently used NDK r27d. The stricter r29/API28 build is being verified. Physical-device runtime validation remains outstanding.
