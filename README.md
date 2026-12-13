# Dx29 Turnip Launcher

A standalone Android launcher project for **Naruto Shippuden: Ultimate Ninja Storm 4 PC native Android port**.

> **Repository setup phase — no APK build is being run.** Build automation is intentionally deferred until the project structure and runtime integration are agreed.

## Project goals
- Provide a dedicated launcher for the Android native port.
- Detect the installed game and device capabilities without assuming one SoC or GPU.
- Keep launcher-side profiles configurable and reversible.
- Expose only settings that the Android port and device actually support.
- Improve launch reliability and provide diagnostics before attempting performance tuning.

## Repository layout
- `app/` — Android application source.
- `config/profiles/` — versioned launcher profile definitions and documentation.
- `docs/` — architecture, integration notes, and roadmap.
- `scripts/` — maintenance and developer utilities (no build scripts enabled yet).

## Current status
- [x] Android project scaffold committed.
- [x] Initial launcher shell committed.
- [x] Repository documentation and layout established.
- [x] Automatic APK build workflow removed/deferred.
- [ ] Confirm target game's Android package name and launch mechanism.
- [ ] Design game detection and launch flow.
- [ ] Define supported launcher settings and capability checks.
- [ ] Add diagnostics and profile validation.
- [ ] Enable build workflow after setup is approved.

## Important boundaries
This is a **launcher**, not a system driver installer. It will not claim to replace GPU drivers, overclock hardware, force kernel scheduler changes, or apply unsupported system-wide tweaks. Any performance option must be validated against the actual port and exposed Android APIs.

## Development
No build is triggered by this repository at the setup stage. Build and CI configuration will be added only after the project structure and integration design are finalized.
