# Driver Build Architecture

## Target

- Runtime: Android Bionic.
- ABI: AArch64 (arm64-v8a).
- Kernel interface: KGSL.
- Compiler target API and metadata minApi: 28.
- Mesa platform SDK: 36.
- Android NDK: r29, exact revision 29.0.14206865.
- Driver: Mesa Freedreno / Turnip Vulkan.
- Package: AdrenoTools ZIP with driver and metadata at archive root.

The Mesa baseline is pinned by full Git SHA. The custom patch manifest is intentionally empty.

## Pipeline

1. Require a full 40-character Mesa Git commit SHA.
2. Fetch and verify exactly that Mesa commit.
3. Apply only patches listed in `patches/series.txt`; missing or conflicting patches stop the build.
4. Apply and record narrowly scoped Android source compatibility preparation.
5. Check the selected NDK's actual `Pkg.Revision`; do not trust SDK path labels.
6. If the SDK NDK is not the pinned r29 revision, download the official archive and verify its SHA-1.
7. Cross-compile for Android Bionic / AArch64 / KGSL with Meson and Ninja.
8. Package `libvulkan_freedreno.so` and `meta.json`.
9. Validate ZIP integrity, metadata, ELF class/type/architecture, SONAME, Android HAL `HMI` symbol, basic Bionic linkage, and SHA-256.
10. Upload a CI artifact. Release publication waits for physical-device runtime tests.

## Source-of-truth rules

- Mesa upstream is the base; every build records the exact source SHA.
- NDK selection is validated from `source.properties`, not a directory name or environment variable.
- Build info records actual NDK revision, compiler API, Mesa commit, patch manifest checksum, tool versions, and driver checksum.
- Patches remain separate and require provenance, rationale, and clean application against the pinned Mesa commit.
- A successful compile is not proof of runtime compatibility.

## Compatibility policy

- Do not hardcode one phone model, SoC, or GPU ID as the only target.
- Do not claim every Adreno GPU is supported; support depends on Mesa's GPU-generation coverage and hardware testing.
- The initial variant is Android ARM64/KGSL only.
- No overclocking, proprietary firmware replacement, or system/vendor partition modification.
- No performance gain is claimed without repeatable benchmark evidence.
