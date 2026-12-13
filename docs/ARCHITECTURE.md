# Architecture

## Intended flow
1. Launcher starts and reads its own saved preferences.
2. Capability layer collects Android version, ABI, supported graphics APIs where safely queryable, memory class, and device identifiers needed for diagnostics.
3. Game integration layer checks whether the target package is installed and resolves its launch activity.
4. Profile layer selects a user-approved configuration based on capabilities.
5. Launch coordinator starts the game using supported Android intents and records launch diagnostics.

## Modules (planned)
- `device/`: capability detection; informational only.
- `game/`: package detection and launch intent resolution.
- `profiles/`: profile model, validation, persistence.
- `diagnostics/`: logs and environment report.
- `ui/`: launcher screens and settings.

## Design rules
- Do not assume a specific SoC, GPU vendor, Android skin, or game package name.
- Do not modify game data or system driver files.
- Do not advertise a setting unless its effect is supported and testable.
- Prefer reversible per-launcher preferences.
- Keep device detection separate from game-specific behavior.
