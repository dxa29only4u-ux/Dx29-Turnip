# Build environment

## Verified CI settings

| Component | Setting |
|---|---|
| CI host | Ubuntu 24.04, x86_64 |
| Android NDK | r29, revision 29.0.14206865 |
| Android compiler target API | 29 |
| Android metadata minApi | 29 |
| Android platform SDK | 36 |
| Target ABI | AArch64 / arm64-v8a |
| Kernel interface | KGSL |
| Build system | Meson + Ninja |
| Target runtime | Android Bionic |

The build script checks the actual NDK `Pkg.Revision`; it does not trust an SDK folder name. If the selected SDK NDK is not the pinned revision, it downloads the official NDK archive and verifies its SHA-1 before use.

Meson, Ninja, Mako, PyYAML, ply, Jinja2, and packaging are installed from `build/requirements.txt`. The dependency file currently uses bounded version ranges, not a fully locked dependency set. Pin exact resolved versions before claiming byte-for-byte reproducibility.

The NDK r29 preparation step applies narrowly scoped source compatibility adjustments in `scripts/prepare_mesa_android.py`. They are not GPU tuning changes and are recorded in the build workspace log.

## Important distinctions

- The compiler target API is the API used by the Android NDK target compiler.
- `ANDROID_PLATFORM_SDK_VERSION` is passed to Mesa's `platform-sdk-version` option.
- AdrenoTools metadata `minApi` is set to 29 for this build.
- Android Bionic output is not interchangeable with a glibc Linux Vulkan ICD.
- The initial target is AArch64 only; no 32-bit Android libraries are packaged.

The first CI build using the pinned NDK r29 and API 29 completed, passed the current static artifact validator, and uploaded an artifact. Physical-device runtime validation remains outstanding.
