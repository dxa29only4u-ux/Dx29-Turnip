# Build environment

## Initial settings

| Component | Setting |
|---|---|
| CI host | Ubuntu 24.04, x86_64 |
| Android NDK | r29 |
| Android target API | 28 |
| Android platform SDK | 36 |
| Target ABI | AArch64 / arm64-v8a |
| Kernel interface | KGSL |
| Build system | Meson + Ninja |
| Target runtime | Android Bionic |

The Android NDK is downloaded from Google's official NDK repository by scripts/build_android.sh when no ANDROID_NDK_ROOT or ANDROID_SDK_ROOT/ndk/r29 is configured.

Meson, Ninja, Mako, PyYAML, ply, Jinja2, and packaging are installed from build/requirements.txt. The first-pass file uses bounded version ranges; after a successful CI build, the resolved versions should be pinned and recorded for stronger reproducibility.

The NDK r29 preparation step applies a small set of source compatibility adjustments derived from the current Banners-Turnip build recipe. They are not GPU tuning changes, are isolated in scripts/prepare_mesa_android.py, and are recorded in each build's metadata. Review the resulting log before treating a build as a release candidate.

## Important distinctions

- ANDROID_API controls the minimum Android API used by the NDK compiler.
- ANDROID_PLATFORM_SDK_VERSION is passed to Mesa's platform-sdk-version option.
- Android Bionic output is not interchangeable with a glibc Linux Vulkan ICD.
- The initial target is AArch64 only; no 32-bit Android libraries are packaged.

These settings are a build scaffold, not a completed validation result. No driver compilation has been run yet.
