# Controlled Android build profiles

All profiles use the same pinned Mesa source commit, Android Bionic / AArch64 / KGSL target, NDK r29 revision, Android platform SDK 36, and AdrenoTools packaging path. The profile is recorded in the package name, metadata description, and external build-info file.

## Profiles

| Profile | Compiler target API | Extra compiler/linker flags | Purpose |
|---|---:|---|---|
| `baseline-api29` | 29 | None beyond the repository's existing release build | Preserve the original Dx29 baseline. |
| `banners-standard-api34` | 34 | None beyond the repository's existing release build | Isolate the compiler target API difference observed against Banners Standard. |
| `performance-thinlto` | 34 | `-O3 -fno-plt -flto=thin`; linker `-flto=thin` | Separate performance experiment based on Banners-Turnip's published performance build recipe. |
| `performance-api29-no-lto` | 29 | `-O3 -fno-plt`; no LTO | Keep the API29 target while isolating compiler optimization flags. |
| `a6xx-d32s8-narrow-api29` | 29 | `-O3 -fno-plt`; no LTO; Mesa MR 46926 D32S8 narrowing | Best-tested A6xx profile so far; preserves the normal render-mode autotuner. |
| `a6xx-prefer-sysmem-api29` | 29 | `-O3 -fno-plt`; no LTO; D32S8 narrowing plus A6xx-only SYSMEM preference | Test whether this title benefits from always using SYSMEM on A6xx instead of the normal GMEM/SYSMEM autotuner. |

The Android package metadata minimum API remains 29 for every profile. The compiler target API and package minimum API are different settings.

## A6xx render-mode experiment

Branch `experiment/a6xx-prefer-sysmem-api29` keeps the tested D32S8 narrowing patch and changes only render-mode selection: A6xx devices use SYSMEM for all compatible render passes; A7xx and newer keep the normal autotuner. This is based on the public Banners-Turnip force-SYSMEM experiment, but adds an A6xx generation check so it does not affect later GPU families.

Turnip normally chooses between SYSMEM and GMEM dynamically. Which mode is faster depends on the game's render-pass pattern and bandwidth use. Forced SYSMEM is therefore an A/B candidate, not a guaranteed optimization. Compare 1% low, slowmo, and responsiveness as well as average FPS; reject it if visual artifacts or worse frame pacing appear.

## Interpretation

- `performance-api29-no-lto` is the compiler-only control.
- `a6xx-d32s8-narrow-api29` is the current best-tested baseline.
- `a6xx-prefer-sysmem-api29` adds only the A6xx SYSMEM preference on top of that baseline.
- Keep every ZIP and SHA-256 sidecar as a separate test candidate; do not overwrite the baseline.

## CI

Pushes to `main` build the baseline profile. Experiment branches map to their named profiles. Physical-device loading, rendering correctness, performance, and stability must be tested before any profile is considered stable.
