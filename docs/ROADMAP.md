# Roadmap

## Phase 0 — Repository restructuring
- [x] Define project as Mesa Turnip driver build repository.
- [x] Remove unrelated Android launcher scaffold.
- [x] Document output scope and build architecture.

## Phase 1 — Initial target and toolchain
- [x] Choose Android Bionic / AArch64 / KGSL as the first build target.
- [x] Choose AdrenoTools ZIP layout and metadata format.
- [x] Set initial NDK, Android API, and platform SDK values.
- [ ] Select the exact Mesa commit for the first validated build.
- [ ] Pin resolved Meson/Ninja/Python dependency versions after the first successful CI run.
- [ ] Confirm all GPU support claims against upstream and real-device tests.

## Phase 2 — Build pipeline
- [x] Implement full-SHA Mesa source checkout.
- [x] Implement ordered patch manifest and strict patch application.
- [x] Implement first-pass Android Bionic cross-compilation script.
- [x] Implement AdrenoTools packaging and static artifact validation.
- [x] Add manual GitHub Actions build workflow.
- [ ] Validate the complete build by running the manual CI workflow and fixing any compile issues.

## Phase 3 — Runtime validation
- [ ] Test driver loading through a compatible driver loader.
- [ ] Run Vulkan smoke/conformance tests where practical.
- [ ] Record device, GPU, Android version, loader, and test result.
- [ ] Establish stable and experimental variants only when test evidence supports them.

## Phase 4 — Releases and maintenance
- [ ] Publish a release only after runtime validation.
- [ ] Publish build metadata and checksums with every release.
- [ ] Add scheduled upstream tracking only after stable builds.
- [ ] Add release notes and rollback guidance.

**Current status:** scripts and a manual workflow have been committed, but no build has run yet. The first workflow run is expected to reveal any missing dependencies or Mesa configuration changes.
