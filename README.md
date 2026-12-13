# Dx29-Turnip

Custom **Mesa Turnip Vulkan driver build project** for Qualcomm Adreno GPUs.

This repository uses pinned upstream Mesa source, a separate patch stack, Android Bionic cross-compilation, AdrenoTools packaging, and static artifact validation.

## Current state

- Mesa baseline: `cad5ef5553b83009f6e5c805011b653bd72a46db` (Mesa 27.0.0-devel).
- First CI build produced an ARM64 Turnip shared library and AdrenoTools ZIP.
- Audit found the first runner selected an SDK directory named `ndk/r29` that actually contained NDK 27.3.13750724 (r27d).
- Build script correction now verifies the actual `Pkg.Revision`, rejects mismatched SDK aliases, and downloads official NDK r29 if needed.
- The r29 build was verified, then the compile exposed that Android API 28 is too old for an AHardwareBuffer API used by this Mesa revision; the target is now API 29 and is being rebuilt.
- Device loading, Vulkan functionality, stability, and performance have not been tested on physical GPUs.

## Initial target

- Android Bionic, AArch64 / arm64-v8a, KGSL.
- NDK r29, exact revision `29.0.14206865`.
- Compiler target API 29; Mesa platform SDK 36.
- AdrenoTools ZIP with `libvulkan_freedreno.so` and `meta.json` at archive root.
- Mesa upstream defaults and an intentionally empty custom patch series.
- No phone-specific IDs, overclocking, register edits, or universal-GPU claims.

## Layout

- `patches/`: ordered patch manifest and future patches.
- `scripts/`: source checkout, compatibility preparation, build, packaging, and validation.
- `build/`: host build requirements.
- `variants/`: target policy and tested compatibility evidence.
- `.github/workflows/manual-android.yml`: manual build and path-filtered CI.
- `docs/`: architecture, build state, and validation policy.

## Build

Open **Actions → Manual Android Turnip Build → Run workflow** and provide a full 40-character Mesa commit SHA. Build-related changes pushed to `main` also trigger CI. CI uploads a temporary artifact and does not publish a GitHub Release.

## Release policy

A successful compile and static ELF check do not establish runtime compatibility. A stable public release requires successful loading through a compatible AdrenoTools loader, Vulkan smoke tests, stability checks on physical Adreno devices, and documented hardware/test results. Include source commit, tool versions, licenses, and checksums with every release.

Do not treat a CI artifact as a stable daily-use driver before those tests.

## Upstream

- [Mesa Android build documentation](https://docs.mesa3d.org/android)
- [Mesa license information](https://docs.mesa3d.org/license.html)
- [Mesa Freedreno / Turnip documentation](https://docs.mesa3d.org/drivers/freedreno.html)
- [Mesa source](https://gitlab.freedesktop.org/mesa/mesa)
- [AdrenoTools](https://github.com/bylaws/AdrenoToolsDrivers)
- [Reference build layout](https://github.com/The412Banner/Banners-Turnip)
