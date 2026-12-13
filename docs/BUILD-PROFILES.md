# Controlled Android build profiles

All profiles use the same pinned Mesa source commit, Android Bionic / AArch64 / KGSL target, NDK r29 revision, Android platform SDK 36, and AdrenoTools packaging path. The profile is recorded in the package name, metadata description, and external build-info file.

## Profiles

| Profile | Compiler target API | Extra compiler/linker flags | Purpose |
|---|---:|---|---|
| `baseline-api29` | 29 | None beyond the repository's existing release build | Preserve the original Dx29 baseline. |
| `banners-standard-api34` | 34 | None beyond the repository's existing release build | Isolate the compiler target API difference observed against Banners Standard. |
| `performance-thinlto` | 34 | `-O3 -fno-plt -flto=thin`; linker `-flto=thin` | Separate performance experiment based on Banners-Turnip's published performance build recipe. |
| `performance-api29-no-lto` | 29 | `-O3 -fno-plt`; no LTO | Isolate compiler optimization flags at the original API29 target after API34/ThinLTO showed worse frame pacing. |

The Android package metadata minimum API remains 29 for every profile. The compiler target API and package minimum API are different settings; raising the compiler target does not change the package's declared minimum API.

## Interpretation

- `banners-standard-api34` is a controlled target-API comparison, not a byte-for-byte reproduction of Banners Standard. It does not import Banners' GPU-specific patch stack.
- `performance-thinlto` keeps the same API 34 target as the comparison profile and adds only the ThinLTO / `-fno-plt` performance flags.
- Neither profile is declared faster or stable until it is tested on physical hardware.
- Do not overwrite the baseline package. Keep each ZIP and its SHA-256 sidecar as a separate test candidate.

## CI

The workflow supports all three profiles via **Actions → Manual Android Turnip Build → Run workflow**. Pushes to `main` build the baseline profile; the two `experiment/*` branches select their named profile automatically.
## CI result

- Workflow: [successful CI run](https://github.com/dxa29only4u-ux/Dx29-Turnip/actions/runs/49154263232).
- Artifact: `dx29-turnip-banners-standard-api34-cad5ef5553b83009f6e5c805011b653bd72a46db`.
- Driver ZIP: `Dx29-Turnip-banners-standard-api34.zip`.
- ZIP SHA-256: `b8961b1ca7766ad47b9d8c0b854e150e9883ec8ee05430141ffc1653b260906e`.
- CI completed compilation, AdrenoTools packaging, static ZIP/metadata/ELF validation, and artifact upload.
- Physical-device loading, Vulkan runtime checks, game performance, stability, and rendering correctness remain unverified. Do not label this profile stable until those tests pass.
