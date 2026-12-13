# Dx29-Turnip

Custom **Mesa Turnip Vulkan driver** build project for Qualcomm Adreno GPUs.

This repository is being restructured around the driver-build model used by projects such as [Banners-Turnip](https://github.com/The412Banner/Banners-Turnip): upstream Mesa source, a controlled patch stack, reproducible Android/AdrenoTools packaging, and eventually automated releases.

> **Repository setup only. No driver compilation or APK build is being run at this stage.**

## Project goals
- Build Android **Bionic** Turnip Vulkan driver libraries for supported Qualcomm Adreno GPUs.
- Package output in a format compatible with AdrenoTools-based driver loaders.
- Keep upstream Mesa as the source of truth and track the exact Mesa commit used for every build.
- Maintain custom patches separately, with source references and compatibility notes.
- Make builds reproducible and publish artifacts only after validation.

## Scope
- Target: Qualcomm Adreno GPU family; actual support depends on upstream Mesa and validated patches.
- Initial output target: Android / AdrenoTools ZIP.
- No system-wide driver replacement, kernel modification, root-only installation, or device-specific overclocking.
- No claim that every Adreno generation or Android device is supported.

## Repository layout
- `patches/` — reviewed patch stack, grouped by purpose/generation.
- `scripts/` — source checkout, patch application, build, validation, and packaging scripts.
- `build/` — build configuration and environment notes.
- `variants/` — supported driver variants and GPU compatibility matrix.
- `.github/workflows/` — CI/release automation, to be added after the build recipe is validated.
- `docs/` — architecture, build process, compatibility, and release policy.

## Current status
- [x] Repository re-scoped from Android launcher scaffold to Mesa Turnip driver project.
- [x] Android application/Gradle scaffold removed.
- [x] Driver repository structure and development policy documented.
- [ ] Select and pin an upstream Mesa baseline.
- [ ] Define initial target GPU families and build variant.
- [ ] Implement Android cross-build environment and build scripts.
- [ ] Add patch validation and reproducible packaging.
- [ ] Add manual CI build after local build recipe is reviewed.
- [ ] Validate ZIP loading and Vulkan functionality on supported devices.

## Build policy
No workflow currently compiles the driver. Do not treat this setup commit as a driver release. A release must include the Mesa commit, applied patch list, build environment, target ABI, and test status.

## Upstream
- [Mesa / Turnip documentation](https://docs.mesa3d.org/drivers/freedreno.html)
- [Mesa source](https://gitlab.freedesktop.org/mesa/mesa)
- [AdrenoTools](https://github.com/bylaws/AdrenoToolsDrivers)
- [Reference build layout](https://github.com/The412Banner/Banners-Turnip)

## Licensing
Mesa/Turnip is distributed under its upstream license terms. Any copied or modified source/patches must retain their original copyright and license notices. Review upstream and third-party licenses before redistributing binaries.
