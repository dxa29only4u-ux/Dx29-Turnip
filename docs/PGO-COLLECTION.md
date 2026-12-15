# ThinLTO + PGO collection experiment

This branch is a profile-generation build, not the optimized PGO build.

## Build configuration
- Selected base: turbo/a6xx-thinlto-loop40-suballoc-base
- Android compile API 29; NDK r29
- -O3 -fno-plt -flto=thin
- -fprofile-generate on compile and link
- Existing Turbo v0.1.1 source patch stack, A6xx Loop40 and Suballoc Trim remain active

Instrumentation adds runtime overhead. Do not use its FPS, latency, or frame pacing as a performance comparison.

## Collecting a representative profile
1. Install the instrumented ZIP with the same loader and game configuration used for the baseline.
2. Run Storm 4 through representative scenes, gameplay, effects, and transitions. Repeat enough to cover normal behavior.
3. Exit the game cleanly so the LLVM profile runtime can flush its counters.
4. Locate the generated .profraw file. Android's LLVM runtime commonly defaults to /data/local/tmp/default_<module-id>_0.profraw; the exact name may vary. If the app or loader sets LLVM_PROFILE_FILE, that runtime setting takes precedence.
5. Copy the raw profile off the device and provide it for conversion with the matching NDK llvm-profdata.

Example if the file is readable to adb shell:
```sh
adb shell ls -l /data/local/tmp/*.profraw
adb pull /data/local/tmp/default_<module-id>_0.profraw .
```

If no profile appears, do not assume data was collected. The process may not have exited cleanly, or the output directory may not be writable/readable. Do not delete profiles before copying them.

## Next stage
After receiving the raw profile, validate it with the same NDK llvm-profdata, inspect coverage, and merge it to .profdata. Then create a separate PGO-use build retaining ThinLTO and using -fprofile-use=<profile.profdata> for compilation and linking. Keep this collection branch and the selected base unchanged.

PGO data is workload-specific. A profile from Storm 4 on one Adreno 618 device does not establish that the resulting binary is faster or safer on other games or GPUs. Test the final build against the uninstrumented ThinLTO + Loop40 + Suballoc base for average FPS, 1% low, frame pacing, glitches, input response, and crashes.