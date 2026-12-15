# Faux123 v1.3.1 Turbo port — A6xx build candidate

## Scope

This experiment branch starts from the last device-tested Dx29 Turbo candidate
(commit `fde54f0e9904d829b2d1d45cb781964266ed0bbf`) and retains the tested
A6xx Profiled IMM + Preemption base plus the existing Turbo vertex-stage
optimization.

- Vertex-stage ALU instructions are kept out of the per-draw NIR preamble;
  eligible loads and non-vertex shader stages retain Mesa's existing cost model.
- An additional A6xx-only loop experiment raises NIR's *aggressive* loop
  unroll iteration cap from its normal default of 32 to 40.
- The normal loop-unroll cap remains 32.
- Adreno 7xx/8xx do not receive the new loop setting.
- The build profile, package metadata, and Normal release remain separate.

The Faux123 v1.3.1 public release note says small Adreno 6xx shader loops are
laid out with fewer branches, but does not publish the patch or algorithm. The
loop change here is therefore an independently reviewable experiment inspired
by that stated result, **not a byte-for-byte or verified exact port**.

## Why this loop experiment is narrow

Mesa's NIR loop-unroll pass only uses
`max_unroll_iterations_aggressive` for loops that its analysis identifies as
able to pipeline indirect loads or whose control flow becomes constant after
unrolling. This patch sets that aggressive cap to 40 only when
`compiler->gen == 6`; it does not raise the ordinary loop limit for every
shader or every Adreno generation.

The value 40 is a conservative experiment chosen by Dx29, not a value claimed
to come from Faux123. Unrolling more iterations can reduce loop branches but
can also enlarge generated shader code and increase register pressure. Device
testing must decide whether the tradeoff is beneficial.

## Cache audit

The Turnip source explicitly sets `ir3_compiler_options.disable_cache = true`
with the comment that the driver is responsible for caching. Turnip also
creates its Vulkan disk cache and registers serialized shader/pipeline cache
objects. Therefore this branch does not simply flip IR3's separate compiler
cache on as an extra toggle: doing so without changing cache ownership could
duplicate cache layers rather than reproduce a verified upstream fix.

## Validation gates

1. Python unit tests verify both source transforms, exact-one-anchor behavior,
   the vertex/ALU-only and Adreno-6xx-only guards, idempotence, duplicate
   rejection, NIR option availability, and fail-closed behavior.
2. The Mesa patcher verifies the expected source anchors and persisted markers.
3. CI compiles the complete Android ARM64 Turnip library from the pinned Mesa
   commit with the full Dx29 patch stack.
4. The package validator checks ZIP integrity, AdrenoTools metadata, ELF64
   AArch64 shared-library type, and the SHA-256 sidecar.

A successful compile and static package validation do not prove runtime
correctness or a performance gain. Physical-device testing must check Vulkan
loading, rendering correctness, stability, frame pacing, input latency, and
shader compilation/cache behavior. Compare against the immediately preceding
Turbo build using repeated runs of the same workload.

## Other v1.3.1 items intentionally excluded

A7xx/8xx-only items (instancing, high-word multiply, tighter loop layout,
cheaper sine/cosine, cached CPU-written buffers, and tiled/direct rendering
selection) are excluded from this A6xx profile.

The public v1.3.1 release also contains upstream bug fixes and cache behavior
changes; these are not represented as ported unless they are separately
audited and included in this repository's patch series.
