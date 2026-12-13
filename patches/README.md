# Patch stack

Keep custom patches separate from the Mesa checkout.

Each patch must include:
- upstream issue/MR or original author/source;
- exact Mesa base commit tested;
- affected GPU generation(s);
- technical rationale and expected behavior;
- test evidence and known regressions;
- whether it is stable or experimental.

Do not add speculative register values, GPU IDs, or performance tweaks. Empty patch directories are created as the structure is finalized.
