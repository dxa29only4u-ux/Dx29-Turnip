# Driver Build Architecture

## Initial build target
- Runtime: Android Bionic.
- ABI: AArch64 (arm64-v8a).
- Kernel interface: KGSL.
- Android minimum API: 28.
- Platform SDK level: 36.
- NDK: r29.
- Driver: Mesa Freedreno/Turnip Vulkan driver.
- Package: AdrenoTools ZIP containing libvulkan_freedreno.so and meta.json at the ZIP root.

These are the first pipeline settings, not a claim of tested device compatibility. The build starts with upstream Mesa and an empty patch series. A separate NDK r29 compatibility preparation step records any required source adjustments.

## Build pipeline
1. Require a full 40-character Mesa Git commit SHA from the manual workflow.
2. Fetch exactly that commit from the Mesa upstream repository.
3. Apply only patches listed in patches/series.txt; fail if any patch is missing or does not apply cleanly.
4. Apply and record the narrowly scoped NDK r29 compatibility adjustments.
5. Cross-compile with Android NDK/LLVM and Meson for Android Bionic / AArch64 / KGSL.
6. Install and check for libvulkan_freedreno.so.
7. Generate AdrenoTools meta.json and package the driver at the ZIP root.
8. Validate ZIP integrity, metadata, ELF64/AArch64 architecture, and SHA-256.
9. Upload a CI artifact. Release publication is intentionally not automated yet.

## Source-of-truth rules
- Mesa upstream is the base; release builds must never use an unrecorded moving checkout.
- Every build records Mesa commit SHA, tool versions, target ABI, Android API, and patch manifest checksum.
- Patches remain separate from the Mesa checkout and include provenance and rationale.
- The patch script is strict: missing, already-applied, or conflicting patches stop the build.
- NDK compatibility changes are maintained separately from GPU-specific patches.
- Never silently apply experimental GPU register/configuration changes to a stable variant.

## Build files
- patches/series.txt: ordered patch manifest; currently empty.
- scripts/fetch_mesa.sh: exact commit checkout.
- scripts/apply_patches.sh: strict patch application.
- scripts/prepare_mesa_android.py: recorded NDK r29 source compatibility preparation.
- scripts/build_android.sh: NDK cross-file generation, Meson configuration, compilation, and install.
- scripts/package_adrenotools.sh: ZIP and metadata generation.
- scripts/validate_artifact.sh: package, metadata, ELF, and checksum checks.
- .github/workflows/manual-android.yml: manual workflow requiring the Mesa commit SHA.
- dist/: generated ZIPs and build metadata; ignored by Git.

## Android packaging distinction
The initial deliverable is a Bionic Android Vulkan driver package for compatible AdrenoTools loaders. This is distinct from:
- a glibc Linux ICD (different C library/runtime),
- a Wayland-specific driver package (different WSI and loader integration),
- a system/vendor driver replacement.

Do not mix these outputs in one ZIP. Add separate targets only when there is a concrete user and tested runtime.

## Compatibility policy
- Never hardcode one phone model or SoC as the only target.
- GPU generation support must be verified, not inferred from a Snapdragon marketing name alone.
- The initial build does not add GPU-specific IDs, magic registers, or overclocking.
- Do not advertise performance gains without repeatable benchmarks.
- A successful compile does not prove the driver works; runtime Vulkan tests are required.
