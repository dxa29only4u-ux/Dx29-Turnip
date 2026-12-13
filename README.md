# Dx29-Turnip

Custom **Mesa Turnip Vulkan driver** build project for Qualcomm Adreno GPUs.

This repository follows the driver-build model used by projects such as [Banners-Turnip](https://github.com/The412Banner/Banners-Turnip): upstream Mesa source, a controlled patch stack, reproducible Android/AdrenoTools packaging, and validation before releases.

> **Build pipeline scaffold is in place. No driver compilation, device test, or release has been performed yet.**

## Project goals
- Build Android **Bionic** Turnip Vulkan driver libraries for supported Qualcomm Adreno GPUs.
- Package output in a format compatible with AdrenoTools-based driver loaders.
- Keep upstream Mesa as the source of truth and record the exact Mesa commit used for every build.
- Maintain custom patches separately, with source references and compatibility notes.
- Make builds reproducible and publish artifacts only after validation.

## Initial target
- Android Bionic, arm64-v8a, KGSL.
- Android minimum API configured as 28; platform SDK configured as 36.
- Android NDK r29, with Meson/Ninja host build tools.
- AdrenoTools ZIP contains libvulkan_freedreno.so and meta.json at the ZIP root.
- The initial build uses upstream Mesa defaults. No device-specific GPU IDs, register tweaks, or performance patches are included.
- Actual GPU compatibility remains unverified until the driver is loaded and tested on hardware.

## Repository layout
- patches/ — patch stack and ordered series.txt manifest.
- scripts/ — pinned source checkout, strict patch application, Android build, packaging, and validation.
- build/ — host build-tool requirements and environment notes.
- variants/ — driver target and GPU compatibility policy.
- .github/workflows/manual-android.yml — manually triggered build workflow; it does not publish a release.
- docs/ — architecture, build process, compatibility, and release policy.

## Current status
- [x] Re-scope repository from Android launcher scaffold to Mesa Turnip driver project.
- [x] Add pinned Mesa source checkout script (requires a full 40-character commit SHA).
- [x] Add strict patch-series application; patch list is intentionally empty.
- [x] Add first-pass Android Bionic ARM64/KGSL cross-build script.
- [x] Add AdrenoTools ZIP packaging, metadata generation, ELF and checksum validation.
- [x] Add manual-only GitHub Actions workflow.
- [ ] Run the first manual build and fix issues found by actual CI compilation.
- [ ] Test driver loading and Vulkan functionality on supported hardware.
- [ ] Establish a tested GPU compatibility matrix before publishing releases.

## Running a build
Open **Actions → Manual Android Turnip Build → Run workflow** and provide a full 40-character Mesa Git commit SHA. The workflow only creates a downloadable CI artifact; it does not create a GitHub Release or track upstream automatically.

Build requirements and scripts are documented in build/README.md and scripts/README.md.

## Build policy
A successful compile is not proof of runtime compatibility. Do not treat a CI artifact as a stable driver release until it has been tested through a compatible driver loader on real hardware. Every future release must include the Mesa commit, patch list, toolchain versions, target ABI, checksums, and test status.

## Upstream
- [Mesa Android build documentation](https://docs.mesa3d.org/android)
- [Mesa Freedreno / Turnip documentation](https://docs.mesa3d.org/drivers/freedreno.html)
- [Mesa source](https://gitlab.freedesktop.org/mesa/mesa)
- [AdrenoTools](https://github.com/bylaws/AdrenoToolsDrivers)
- [Reference build layout](https://github.com/The412Banner/Banners-Turnip)

## Licensing
Mesa/Turnip is distributed under its upstream license terms. Any copied or modified source/patches must retain their original copyright and license notices. Review upstream and third-party licenses before redistributing binaries.
