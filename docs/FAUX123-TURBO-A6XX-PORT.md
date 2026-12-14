# Faux123 v1.3.1 Turbo — A6xx port research

Status: research/port branch only. No Turbo driver binary has been built or runtime-tested yet.

## Reference

- Project: https://github.com/faux123/turnip-faux123-driver
- Release: https://github.com/faux123/turnip-faux123-driver/releases/tag/v1.3.1
- Tag: `v1.3.1`
- Release driver SHA-256: `c82ca60b1f4e112bde8a0f933fbcc606fe9e028b3cd45df152b480d5781600e2`
- Faux123 reports the v1.3.1 build was compared with v1.3.0 on six devices, with no Vulkan Samples speed scene measured slower beyond run-to-run variation.

## Dx29 base that Turbo must preserve

Normal release asset:

- Name: `Dx29-Turnip.v0.1.0.zip`
- Release: https://github.com/dxa29only4u-ux/Dx29-Turnip/releases/tag/v0.1.0-a6xx-profiled-imm-preempt-api29
- ZIP SHA-256: `f02629d270253113f11e615499f13f1a5e7eca10dd434f9615ed1c7a7be381f6`
- Mesa baseline: `27.0.0-devel`, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`
- Dx29 build commit: `79f881c67d1760f1cdcfc2cf681574555070ee25`
- Existing Dx29 profile: A6xx D32S8 narrowing + Profiled IMM + preemption optimization, Android API 29.

Turbo must keep those Dx29 changes. The intended process is to validate and unpack this exact base package, rebuild its Mesa source with the Turbo patch stack, then replace only the driver library and update metadata/build provenance. Do not publish a renamed copy of the Normal ZIP as Turbo.

## Faux123 changes relevant to A6xx

### Priority 1 — all-Adreno draw setup optimization

Faux123 describes moving vertex-shader uniform calculations that previously ran serially on one thread before each draw into the vertex shader so the work can execute across shader threads. The biggest benefit is expected in workloads with many small draw calls. The release reports nearly 2x results in the Vulkan Samples `dynamic_uniform_buffers` test on some other devices; those numbers are not a prediction for Dx29's target game or device.

This is the primary Turbo feature to port and validate. The release notes do not expose the implementation diff, so the exact transformation must be obtained from source or independently reconstructed from Mesa's draw/vertex-input path with tests.

### Priority 2 — Adreno 6xx shader-loop lowering

The release describes laying out small shader loops with fewer branches on Adreno 6xx. This is directly relevant to the A6xx target. It needs a source-level compiler change and shader correctness checks; do not apply a speculative regex or hand-edit generated binaries.

### Priority 3 — shared correctness and cache changes

The v1.3.0 changes carried into v1.3.1 include:
- shader disk cache enabled by default;
- geometry-shader provoking-vertex correction for split triangle strips;
- descriptor-set fixes for pool resets, empty shader stages, and descriptor-set creation crashes in pipeline-library paths;
- shader compiler correctness fixes involving large constant offsets, 16-bit math, texture setup, and a compile crash;
- occlusion-query reliability fixes;
- fixes for hangs with large instanced draws and cubic filtering on Adreno 640/650/660.

Each upstream Mesa fix must be checked against the exact Dx29 base commit before being backported. The base is a later `27.0.0-devel` snapshot than some of the upstream fixes described in the release; cherry-picking a fix already present can create duplicate or conflicting changes.

## Features intentionally excluded from this A6xx profile

These v1.3.1 release items target other generations and should not be blindly carried into the A6xx Turbo build:

- Adreno 730/740 instancing tuning.
- Adreno 7xx/8xx compiler-specific native high-word multiply, loop layout, sine/cosine changes.
- Cached large CPU-written buffers for 7xx/8xx.
- Adreno 7xx tile-versus-direct render-pass selection.

## Source availability and provenance blocker

The public Faux123 driver repository currently contains its README, support matrix, license, and issue templates; it does not contain the companion build scripts or patch series. Its README says the build container, cross file, patch scripts, and recreate guide live in a companion repository and invites users to ask for access. Therefore the original v1.3.1 patch files cannot be copied from the public repository at this time.

This port must distinguish:
1. an exact upstream patch whose source commit is public and verifiably absent from the Dx29 base;
2. a documented Faux123 behavior whose original patch is unavailable and must be independently reimplemented;
3. an optimization that is generation-specific and excluded from A6xx.

Do not label independently reconstructed code as Faux123's original patch.

## Turbo acceptance tests

Before creating a Turbo release:
1. Confirm the source patch set applies cleanly to the exact Dx29 Mesa base.
2. Build the Turbo library with the same pinned NDK/API/KGSL configuration as Normal.
3. Validate package structure, ELF64/AArch64, metadata, checksums, and driver load.
4. Run a Vulkan smoke/correctness pass and repeat the same real-game test used for Normal.
5. Record average FPS, 1% low, frame pacing/stutter, visual glitches, input latency, temperature, and crash/logcat results.
6. Keep Normal and Turbo as separate release assets. Do not replace or modify the existing Normal artifact.

No performance gain is claimed until the target-device comparison is measured.
