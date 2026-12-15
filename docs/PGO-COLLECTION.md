# ThinLTO + PGO collection experiment

This branch is a profile-generation build, not the optimized PGO build.

## Build configuration
- Selected base: turbo/a6xx-thinlto-loop40-suballoc-base
- Android compile API 29; NDK r29
- -O3 -fno-plt -flto=thin
- LLVM instrumentation via -fprofile-generate, with its output directory embedded in the driver:
  `/storage/emulated/0/Android/data/com.naruto.storm4evo/files/dx29-pgo`
- Existing Turbo v0.1.1 source patch stack, A6xx Loop40 and Suballoc Trim remain active

Instrumentation adds runtime overhead. Do not use its FPS, latency, or frame pacing as a performance comparison.

## Collecting a representative profile
1. Install the instrumented ZIP using the same driver loader and game configuration used for the baseline.
2. Confirm the game process actually runs under package `com.naruto.storm4evo`. Android grants an app access to its own app-specific external files directory.
3. Run Storm 4 through representative scenes, gameplay, effects, and transitions.
4. Exit the game cleanly so the LLVM profile runtime can flush its counters.
5. Look in `Android/data/com.naruto.storm4evo/files/dx29-pgo/`. LLVM chooses the exact `.profraw` filename.
6. Copy the `.profraw` file out of that folder for conversion with the matching NDK `llvm-profdata`.

If the folder or file does not appear, confirm the game is running under the stated package and fully exit it. A loader running the game under a different package/UID may not have permission to write there. Do not assume collection succeeded until the file exists and can be copied.

## Next stage
After receiving the raw profile, validate it with the same NDK `llvm-profdata`, inspect coverage, and merge it to `.profdata`. Then create a separate PGO-use build retaining ThinLTO and using `-fprofile-use=<profile.profdata>` for compilation and linking. Keep this collection branch and the selected base unchanged.

PGO data is workload-specific. A profile from Storm 4 on one Adreno 618 device does not establish that the resulting binary is faster or safer on other games or GPUs. Test the final build against the uninstrumented ThinLTO + Loop40 + Suballoc base for average FPS, 1% low, frame pacing, glitches, input response, and crashes.
