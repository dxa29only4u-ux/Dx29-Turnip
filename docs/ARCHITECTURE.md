# Architecture

## Product definition
Dx29 Turnip is an Android **game launcher** for the NUNS 4 PC native Android port. It is not a custom GPU driver, driver installer, or system optimizer.

## Planned launch flow
1. Start the launcher and load saved preferences.
2. Inspect Android/device capabilities using public Android APIs.
3. Check whether the target game package is installed.
4. Resolve the launch activity using PackageManager.
5. Show a clear state: ready, not installed, or integration not configured.
6. Launch the game through its supported Android activity intent.
7. Record launcher-side diagnostics without collecting private game data.

## Planned modules
- `app/ui/`: launcher screens and settings.
- `app/game/`: package detection and launch intent resolution.
- `app/device/`: device capability reporting.
- `app/profiles/`: profile model, validation, and persistence.
- `app/diagnostics/`: opt-in local diagnostic reports.

The current project may keep these responsibilities in a small number of files until implementation grows; this is the target separation, not a claim that all modules already exist.

## Game integration requirements
The exact Android package name, launch activity, and any external configuration interface must be verified from the actual game build or reliable documentation. Do not guess identifiers or inject unsupported launch arguments.

## Design rules
- Do not hardcode a particular SoC, GPU, or Android vendor.
- Detect device capabilities at runtime and treat unknown values safely.
- Only expose settings whose effects are supported by the target game.
- Keep launcher preferences reversible and local.
- Do not edit system driver files, kernel parameters, or game assets.
- Do not promise specific FPS improvements.
