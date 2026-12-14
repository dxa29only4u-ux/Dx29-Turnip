# Dx29-Turnip

Custom **Mesa Turnip Vulkan driver build project** for Qualcomm Adreno GPUs.

Dx29-Turnip maintains a reproducible Android ARM64/KGSL build pipeline and experimental Turnip profiles. The repository separates the clean upstream build on `main` from device/profile-specific experimental builds and their test evidence.

## Current status

| Track | Status | Details |
|---|---|---|
| Main build pipeline | CI build and static package validation | Mesa `27.0.0-devel`, pinned source commit, Android Bionic / ARM64 / KGSL |
| Normal v0.1.0 | Existing release; unchanged | Dx29 A6xx Profiled IMM + preemption; this remains the reference build |
| Turbo A6xx port | Research branch; not built yet | Port plan based on documented Faux123 v1.3.1 changes; see [Turbo port analysis](docs/FAUX123-TURBO-A6XX-PORT.md) |
| Universal compatibility | Not claimed | Experimental profile is not a universal Adreno configuration |

## A6xx experimental profile

**Profile:** Dx29 Turnip — A6xx Profiled IMM + Preemption API29  
**Tested source:** Mesa `27.0.0-devel`, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`  
**Tested build commit:** `79f881c67d1760f1cdcfc2cf681574555070ee25`  
**Profile branch:** `experiment/a6xx-profiled-imm-preempt-api29`

### Included changes

- A6xx D32S8 format narrowing.
- Profiled immediate-mode (IMM) tuning.
- Preemption optimization for the Android API 29 target.
- Android ARM64 / KGSL Turnip driver packaging for AdrenoTools.

### Reported in-game results

Results below are from the reported test session, not a synthetic benchmark:

| Metric | Result |
|---|---:|
| Average FPS | 30–31 |
| 1% low | 25 FPS |
| Stutter | Not noticeable |
| Rendering glitches | None observed |
| Input latency | Consistently felt lower than the preceding A6xx profile |

These results describe one tested device/game configuration. They do not guarantee the same performance on other devices, games, Android versions, or driver loaders. The observed frame rate is around 30 FPS; this profile should not be described as an FPS-unlock or guaranteed higher-FPS build.

## Main CI build

The default `main` workflow builds Mesa Turnip for:

- Android Bionic / `arm64-v8a` / KGSL.
- Android NDK r29, pinned revision `29.0.14206865`.
- Android compile API 29 and AdrenoTools metadata minimum API 29.
- Mesa platform SDK 36.
- Mesa baseline `27.0.0-devel`, commit `cad5ef5553b83009f6e5c805011b653bd72a46db`.

The main branch's `patches/series.txt` is intentionally empty. The Normal v0.1.0 release remains unchanged. Turbo work is isolated on `turbo/faux123-v1.3.1-a6xx-port`; no Turbo driver binary or release is available until its source patch stack is implemented and validated.

## Package format

The build produces an AdrenoTools ZIP containing:

- `libvulkan_freedreno.so`
- `meta.json`
- SHA-256 checksum and build information sidecars.

## Validation and limitations

CI validates ZIP integrity, required package files, AdrenoTools metadata, ELF64/AArch64 architecture, and the checksum sidecar. Static validation confirms package structure only; it does not prove that a driver loads correctly or behaves correctly at runtime.

The A6xx profile has reported in-game testing as described above. Broader device coverage, long-duration stability, Vulkan conformance, and rendering correctness across different games/devices have not been established. No universal Adreno compatibility claim is made.

## Build

1. Open **Actions → Manual Android Turnip Build → Run workflow**.
2. Enter a full 40-character Mesa Git commit SHA.
3. Start the workflow and download the generated artifact after CI succeeds.

Changes to build scripts, build requirements, the workflow, or patch manifest on `main` also trigger CI. CI uploads a temporary artifact retained for 14 days; this workflow does not publish a GitHub Release.

## Repository layout

- `patches/`: ordered Mesa patch manifest and patch files.
- `scripts/`: source checkout, preparation, build, packaging, and validation.
- `build/`: host build requirements.
- `variants/`: target profiles and compatibility evidence.
- `.github/workflows/`: GitHub Actions build and release workflows.
- `docs/`: project architecture, build state, validation policy, and the Faux123 Turbo A6xx port analysis.

## Release policy

A successful compile and static package check are not sufficient for a stable public release. Release notes should identify the exact source/build commit, profile, toolchain, target API, known limitations, device/game test results, and checksums. Experimental builds must remain clearly labeled as experimental.

## Upstream references

- [Mesa Android build documentation](https://docs.mesa3d.org/android)
- [Mesa license information](https://docs.mesa3d.org/license.html)
- [Mesa Freedreno / Turnip documentation](https://docs.mesa3d.org/drivers/freedreno.html)
- [Mesa source](https://gitlab.freedesktop.org/mesa/mesa)
- [AdrenoTools](https://github.com/bylaws/AdrenoToolsDrivers)
- [Reference build layout](https://github.com/The412Banner/Banners-Turnip)
