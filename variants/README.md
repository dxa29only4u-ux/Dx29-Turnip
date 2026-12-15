# Driver variants

## android-arm64-kgsl

- Runtime: Android Bionic.
- ABI: AArch64 / arm64-v8a.
- Kernel interface: KGSL.
- Mesa baseline: 27.0.0-devel, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`.
- NDK: r29, exact revision 29.0.14206865.
- Compiler target API / metadata minApi: 29.
- Custom patch stack: `patches/series.txt` is empty; Android compatibility preparation is recorded separately.
- Package: AdrenoTools ZIP.
- CI status: build, package, static validation, and artifact upload succeeded.
- Runtime status: not tested on physical devices; no GPU compatibility claims are made yet.

The project is not hardcoded to one device, SoC, or GPU ID. That does not mean every Adreno GPU is supported. Only generations supported by the selected Mesa revision and confirmed by hardware testing may be listed as compatible.

Every future variant must record supported GPU generations, Mesa commit, patches, NDK revision, Android API, loader version, and test status.
