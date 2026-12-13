# Dx29 Turnip — Game Launcher

An Android game launcher for **Naruto Shippuden: Ultimate Ninja Storm 4 — PC native Android port**.

> **Setup only:** this repository is being structured first. No APK build, release build, or CI build is being run yet.

## Purpose
Dx29 Turnip is a game launcher, not a GPU driver package or system driver installer. It will provide:
- Game installation detection and launch entry point.
- Device capability information (Android version, ABI, memory, and graphics capabilities where queryable).
- User-selectable launcher profiles.
- Game-specific settings only after the port's supported configuration interface is verified.
- Diagnostics to help investigate launch failures and performance inconsistencies.

## Compatibility approach
- Keep the launcher generic across Android devices; do not hardcode one SoC or GPU.
- Detect capabilities at runtime and show unsupported options as unavailable.
- Do not claim to overclock the CPU/GPU, change kernel scheduling, replace system drivers, or guarantee FPS gains.
- Do not modify game assets or private game data.

## Repository layout
- `app/` — Android launcher application.
- `config/profiles/` — profile definitions and schema notes.
- `docs/` — architecture, target-port integration, and roadmap.
- `scripts/` — developer utilities (build automation intentionally deferred).

## Current status
- [x] Android Gradle project scaffold.
- [x] Launcher UI shell and local profile storage.
- [x] Scope, architecture, and roadmap documented.
- [x] Build workflow deferred/absent.
- [ ] Confirm target game's exact Android package name.
- [ ] Confirm launch activity and launch requirements.
- [ ] Implement real installed-game detection and launch.
- [ ] Verify which game configuration options the port actually supports.
- [ ] Add diagnostics and cross-device testing.
- [ ] Add reproducible build workflow after setup approval.

## Important
The game package name and launch contract have not yet been verified. Until then, the launch control remains a placeholder and no package name is guessed.

## Build policy
Do not trigger or add automated builds during repository setup. Build configuration and APK generation will be introduced only when explicitly requested.
