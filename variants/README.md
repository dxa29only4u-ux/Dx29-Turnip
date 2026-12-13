# Driver variants

## Initial variant: android-arm64-kgsl

- Runtime: Android Bionic.
- ABI: AArch64 / arm64-v8a.
- Kernel interface: KGSL.
- Patch stack: upstream only; patches/series.txt is empty.
- Packaging: AdrenoTools ZIP.
- Status: build pipeline scaffold only; compile and device compatibility are not yet verified.

The build does not hardcode one phone model, Snapdragon SoC, GPU ID, or vendor-specific register configuration. Hardware support must be established from upstream Mesa support and real-device testing.

Do not advertise an all-Adreno package or split GPU-specific variants until each claimed GPU family has evidence. Every future variant record must state:
- supported GPU IDs/generations;
- Mesa commit;
- patch set;
- Android ABI and KGSL/DRM target;
- package type;
- test status and known limitations.
