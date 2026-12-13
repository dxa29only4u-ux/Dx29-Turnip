# Roadmap

## Phase 0 — Repository restructuring
- [x] Define project as Mesa Turnip driver build repository.
- [x] Remove unrelated Android launcher scaffold.
- [x] Document output scope and build architecture.
- [x] Defer compilation and release automation.

## Phase 1 — Baseline and targets
- [ ] Select Mesa upstream branch/commit policy.
- [ ] Choose initial Android ABI and packaging format.
- [ ] Define initial supported Adreno GPU families from upstream support.
- [ ] Record NDK, LLVM, Meson, Python, and build dependency versions.
- [ ] Review licensing and provenance for every external patch.

## Phase 2 — Reproducible build
- [ ] Implement pinned Mesa source checkout.
- [ ] Implement patch manifest and strict patch application.
- [ ] Implement Android Bionic cross-compilation.
- [ ] Validate required Vulkan driver libraries and metadata.
- [ ] Create AdrenoTools-compatible ZIP structure.

## Phase 3 — Validation
- [ ] Add static artifact checks.
- [ ] Test driver loading through a compatible driver loader.
- [ ] Run Vulkan conformance/smoke tests where practical.
- [ ] Record device, GPU, Android version, loader, and test result.
- [ ] Separate stable and experimental variants.

## Phase 4 — Automation and releases
- [ ] Add manually triggered GitHub Actions build.
- [ ] Add scheduled upstream tracking only after stable builds.
- [ ] Publish build metadata and checksums.
- [ ] Add release notes and rollback guidance.

No driver build is performed during Phase 0.
