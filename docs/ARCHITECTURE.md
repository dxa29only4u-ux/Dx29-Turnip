# Driver Build Architecture

## Build pipeline (planned)
1. Resolve an explicitly pinned Mesa Git commit.
2. Prepare the Android NDK/LLVM and Meson build environment.
3. Configure Mesa for the Freedreno/Turnip Vulkan driver and Android Bionic.
4. Apply only patches listed in the repository's patch manifest.
5. Compile the driver for the selected Android ABI/target.
6. Validate expected shared libraries and Vulkan driver metadata.
7. Package the Android driver files into an AdrenoTools-compatible ZIP.
8. Publish artifacts with build metadata and test notes.

## Source-of-truth rules
- Mesa upstream is the base; never build from an unrecorded moving checkout in a release.
- Every build records Mesa commit SHA, toolchain versions, patch IDs, target ABI, and build options.
- Patches are isolated from upstream source and must include provenance and rationale.
- Never silently apply experimental GPU register/configuration changes to stable variants.

## Planned directories
- `patches/common/`: fixes applicable across supported targets.
- `patches/adreno6xx/`, `patches/adreno7xx/`, `patches/adreno8xx/`: generation-specific patches, only when justified.
- `scripts/`: source, patch, build, package, and validation scripts.
- `build/`: pinned toolchain versions and build configuration.
- `variants/`: target matrix and variant policy.
- `dist/`: generated ZIPs; build outputs should not be committed.

## Android packaging
The initial deliverable is a Bionic Android Vulkan driver package for compatible AdrenoTools loaders. This is distinct from:
- a glibc Linux ICD (different C library/runtime),
- a Wayland-specific driver package (different WSI and loader integration),
- a system/vendor driver replacement.

Do not mix these outputs in one ZIP. Add separate targets only when there is a concrete user and tested runtime.

## Safety and compatibility
- Never hardcode one phone model or SoC as the only target.
- GPU generation support must be verified, not inferred from a Snapdragon marketing name alone.
- Keep experimental patches in clearly marked experimental variants.
- Do not advertise performance gains without repeatable benchmarks.
- A successful compile does not prove the driver works; runtime Vulkan tests are required.
