# Roadmap

## Phase 0 — Repository setup
- [x] Establish Android Gradle project.
- [x] Define game-launcher scope.
- [x] Document architecture and integration boundaries.
- [x] Defer build automation and APK generation.

## Phase 1 — Target game discovery
- [ ] Inspect the exact NUNS 4 Android port build.
- [ ] Verify Android package/application ID.
- [ ] Verify launch activity and required launch intent.
- [ ] Determine whether the game supports external configuration files or arguments.
- [ ] Record known Android/API and graphics backend requirements.

## Phase 2 — Launcher foundation
- [ ] Implement package installation detection.
- [ ] Implement launch and not-installed states.
- [ ] Add runtime device capability report.
- [ ] Add profile model, validation, and persistence.
- [ ] Add safe error handling for missing/disabled launch activities.

## Phase 3 — Verified game options
- [ ] Identify settings actually read by the game port.
- [ ] Add only verified options to the launcher.
- [ ] Add opt-in diagnostics and exportable logs.
- [ ] Test on multiple Android versions and GPU families where available.

## Phase 4 — Build and release
- [ ] Add reproducible Gradle build workflow after approval.
- [ ] Verify debug and release builds.
- [ ] Document signing without committing private keys.
- [ ] Publish release artifacts only after functional testing.

## Non-goals
- System-wide driver replacement.
- Kernel or root-only tuning.
- CPU/GPU overclocking.
- Unsupported Vulkan/OpenGL forcing.
- Guaranteed FPS claims.
