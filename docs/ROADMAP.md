# Roadmap

## Phase 0 — Repository setup
- [x] Establish Android project scaffold.
- [x] Define scope and safety boundaries.
- [x] Document planned module layout.
- [x] Defer build automation.

## Phase 1 — Target-port discovery
- [ ] Identify exact Android package name.
- [ ] Identify launch activity / supported launch intent.
- [ ] Determine whether the port reads external config files or command-line arguments.
- [ ] Record Android versions and graphics backends supported by the port.

## Phase 2 — Launcher foundation
- [ ] Implement package detection.
- [ ] Implement launch / not-installed states.
- [ ] Add capability report.
- [ ] Add local profile storage and validation.

## Phase 3 — Tested configuration
- [ ] Add only settings with confirmed support in the port.
- [ ] Add diagnostics and exportable logs.
- [ ] Test profile behavior across different Android devices.

## Phase 4 — Build and release
- [ ] Add reproducible Gradle build workflow.
- [ ] Verify debug build.
- [ ] Add release signing instructions (no private signing keys in the repository).
