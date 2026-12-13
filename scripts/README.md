# Build scripts

The first-pass pipeline is implemented as separate scripts:

- fetch_mesa.sh — requires MESA_COMMIT to be a full 40-character SHA and checks out exactly that commit.
- apply_patches.sh — applies paths in patches/series.txt in order; missing or conflicting patches stop the build.
- prepare_mesa_android.py — applies and records narrow NDK r29 compatibility source adjustments used in the reference Android build recipe.
- build_android.sh — prepares Android NDK r29 if needed, creates a Meson Android/AArch64 cross file, and compiles Turnip for KGSL.
- package_adrenotools.sh — creates a ZIP containing libvulkan_freedreno.so and meta.json at the ZIP root, plus external build-info and SHA-256 files.
- validate_artifact.sh — checks ZIP integrity, metadata fields, ELF64/AArch64 architecture, and SHA-256.

The NDK r29 compatibility adjustments are not GPU tuning patches. Each applied edit is logged in the build metadata. The upstream patch manifest remains empty.

## Build profiles

The workflow supports three controlled profiles: `baseline-api29`, `banners-standard-api34`, and `performance-thinlto`. See [Build profiles](../docs/BUILD-PROFILES.md) for the differences. The experimental branches select their matching profiles automatically; the default branch retains the baseline.

## Manual CI

Run **Actions → Manual Android Turnip Build** and provide the Mesa commit SHA plus a build profile. The workflow uses Ubuntu 24.04 and uploads an artifact; it does not publish a release. It checks shell and Python syntax before starting the build.

## Local build outline

On a Linux x86_64 host with Git, curl, unzip, zip, binutils, Flex, Bison, glslang tools, Python 3, Meson, and Ninja installed:

Before running the scripts, export MESA_COMMIT as the full 40-character Mesa commit SHA. Then run:

    bash scripts/fetch_mesa.sh
    bash scripts/apply_patches.sh
    bash scripts/build_android.sh
    bash scripts/package_adrenotools.sh
    bash scripts/validate_artifact.sh

The build uses Android NDK r29, Android API 29, and platform SDK 36 by default. These are the initial settings and have not yet been validated by a completed CI build. Build outputs are written under ignored work/ and dist/ directories.
