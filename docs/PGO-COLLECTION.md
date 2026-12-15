# ThinLTO + PGO collection experiment

This branch is a profile-generation build, not the optimized PGO build.

## Build configuration
- Selected base: turbo/a6xx-thinlto-loop40-suballoc-base
- Android compile API 29; NDK r29
- -O3 -fno-plt -flto=thin
- LLVM IR instrumentation via `-fprofile-generate=<dir>`
- Output directory:
  `/storage/emulated/0/Android/data/com.naruto.storm4evo/files/dx29-pgo`
- Compile and link flags are injected through Meson's Android cross-file built-in options.
  CI audits the generated Ninja compile and final driver-link commands and fails if
  instrumentation flags are missing.
- Existing Turbo v0.1.1 source patch stack, A6xx Loop40 and Suballoc Trim remain active

Instrumentation adds runtime overhead. Do not use its FPS, latency, or frame pacing as a performance comparison.

## Collecting a representative profile
1. Install the instrumented ZIP using the same driver loader and game configuration used for the baseline.
2. Confirm the game process actually runs under package `com.naruto.storm4evo`. Android grants an app access to its own app-specific external files directory.
3. Run Storm 4 through representative scenes, gameplay, effects, and transitions.
4. The standard LLVM profile runtime writes its raw profile during process shutdown.
   Removing the game from Recent Apps may kill it before that write occurs, so this
   collection build alone does not guarantee a usable profile for this game.
5. Do not force-stop the process until a separate periodic profile-flush mechanism
   has been implemented and validated.
6. Copy the `.profraw` file out of that folder for conversion with the matching NDK `llvm-profdata`.

If no file appears, first confirm the CI command audit passed and that the game process runs under the stated package. A loader running the game under a different package/UID may not have permission to write there. The standard exit-time flush behavior and writable output path still need on-device confirmation. Do not assume collection succeeded until the file exists, is nonzero, and can be copied.

## Next stage
After receiving the raw profile, validate it with the same NDK `llvm-profdata`, inspect coverage, and merge it to `.profdata`. Then create a separate PGO-use build retaining ThinLTO and using `-fprofile-use=<profile.profdata>` for compilation and linking. Keep this collection branch and the selected base unchanged.

PGO data is workload-specific. A profile from Storm 4 on one Adreno 618 device does not establish that the resulting binary is faster or safer on other games or GPUs. Test the final build against the uninstrumented ThinLTO + Loop40 + Suballoc base for average FPS, 1% low, frame pacing, glitches, input response, and crashes.
