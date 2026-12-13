# Patch stack

Patches are kept outside the Mesa checkout and applied in the explicit order listed by series.txt.

The current manifest is intentionally empty. The initial build should establish an upstream baseline before adding modifications.

Each patch must include:
- upstream issue/MR or original author/source;
- exact Mesa base commit tested;
- affected GPU generation(s);
- technical rationale and expected behavior;
- test evidence and known regressions;
- whether it is stable or experimental.

The apply script uses git apply --check and stops on missing or non-applicable patches. It does not ignore failures or silently skip already-applied patches.

Do not add speculative register values, GPU IDs, or performance tweaks.
