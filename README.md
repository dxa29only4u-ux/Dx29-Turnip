# Dx29-Turnip

Custom **Mesa Turnip Vulkan driver build project** for Qualcomm Adreno GPUs.

This repository builds Mesa Turnip for Android Bionic / AArch64 / KGSL, packages it for AdrenoTools, and performs static artifact checks.

## Verified CI build

- CI: [successful build on commit 859be11](https://github.com/dxa29only4u-ux/Dx29-Turnip/actions/runs/49149687320).
- Mesa baseline: `27.0.0-devel`, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`.
- Android NDK: r29, exact revision `29.0.14206865`.
- Android compiler target API and AdrenoTools metadata minApi: 29.
- Mesa platform SDK: 36.
- Target: Android Bionic / arm64-v8a / KGSL.
- Output: `libvulkan_freedreno.so` + `meta.json` in an AdrenoTools ZIP.
- CI package validation passed; artifact uploaded successfully.
- Artifact ZIP SHA-256: `bcce0dde6f52f8ffe2bb0e90cdb86ddc9c4e12db822cbb8a3382484210900b08`.

The first build was audited and found to have selected NDK r27d through a misleading SDK directory alias. The build now checks the actual `Pkg.Revision` and uses the pinned r29 release. Android API was raised to 29 after the compiler reported an API 29 requirement.

## What CI validation means

The current validator checks ZIP integrity, required package files, required AdrenoTools metadata fields, ELF64/AArch64 architecture, and the ZIP SHA-256 sidecar. It does **not** load the driver on Android or prove Vulkan runtime compatibility.

## Initial target and limits

- Android Bionic, AArch64 / arm64-v8a, KGSL.
- Mesa upstream defaults and an intentionally empty custom patch series.
- No phone-specific IDs, overclocking, register edits, or universal-GPU claims.
- No physical-device runtime, stability, rendering-correctness, or performance tests have been completed yet.

## Layout

- `patches/`: ordered patch manifest and future patches.
- `scripts/`: source checkout, compatibility preparation, build, packaging, and validation.
- `build/`: host build requirements.
- `variants/`: target policy and tested compatibility evidence.
- `.github/workflows/manual-android.yml`: manual build and path-filtered CI.
- `docs/`: architecture, build state, and validation policy.

## Build

Open **Actions → Manual Android Turnip Build → Run workflow** and provide a full 40-character Mesa commit SHA. Build-related changes pushed to `main` also trigger CI. CI uploads a temporary artifact and does not publish a GitHub Release. Workflow artifacts are retained for 14 days.

## Release policy

A successful compile and static package check do not establish runtime compatibility. A stable public release requires successful loading through a compatible AdrenoTools loader, Vulkan smoke tests, stability checks on physical Adreno devices, and documented hardware/test results. Include source commit, tool versions, licenses, metadata, and checksums with every release.

## Upstream

- [Mesa Android build documentation](https://docs.mesa3d.org/android)
- [Mesa license information](https://docs.mesa3d.org/license.html)
- [Mesa Freedreno / Turnip documentation](https://docs.mesa3d.org/drivers/freedreno.html)
- [Mesa source](https://gitlab.freedesktop.org/mesa/mesa)
- [AdrenoTools](https://github.com/bylaws/AdrenoToolsDrivers)
- [Reference build layout](https://github.com/The412Banner/Banners-Turnip)
