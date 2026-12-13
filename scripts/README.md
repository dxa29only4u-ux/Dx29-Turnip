# Build scripts

Planned scripts:
- `fetch_mesa.sh` — clone/fetch Mesa and checkout a pinned commit.
- `apply_patches.sh` — apply the declared patch manifest; fail on missing or already-applied patches.
- `build_android.sh` — configure and compile the Android Bionic Turnip target.
- `package_adrenotools.sh` — assemble the AdrenoTools-compatible ZIP.
- `validate_artifact.sh` — verify ABI, shared libraries, metadata, ZIP layout, and checksums.

Scripts will be added only after the toolchain and initial target are pinned. Do not use a floating upstream branch for release builds. Build outputs belong in ignored `dist/` and must not be committed.
