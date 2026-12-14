# Faux123 v1.3.1 Turbo port — A6xx build candidate

## Scope

This branch starts from the tested Dx29 **A6xx Profiled IMM + Preemption API29**
source profile and keeps its existing Dx29 patch series intact. The Turbo
vertex optimization now targets the compiler cost model rather than skipping
the entire vertex preamble pass.

- Only movable vertex-stage ALU instructions receive zero preamble-hoisting
  cost, keeping their uniform arithmetic in the vertex shader body.
- UBO/SSBO and other intrinsic costs retain Mesa's existing model; this keeps
  eligible loads and other preamble work available.
- Fragment, compute, and other non-vertex stages retain the original cost model.
- Preamble construction, UBO lowering, push constants, and later preamble
  lowering remain enabled.

This is a narrower source reimplementation of the v1.3.1 release-note behavior:
uniform vertex arithmetic is moved from one per-draw preamble execution into
vertex shader invocations. The private Faux123 patch series is not available
in its public repository, so this is not represented as a byte-for-byte port.

## Cache audit

The Turnip source explicitly sets `ir3_compiler_options.disable_cache = true`
with the comment that the driver is responsible for caching. Turnip also
creates its Vulkan disk cache and registers serialized shader/pipeline cache
objects. Therefore this branch does not simply flip IR3's separate compiler
cache on as an extra toggle: doing so without changing cache ownership could
duplicate cache layers rather than reproduce a verified upstream fix.

## Validation gates

1. Python unit tests verify the source transform, exact-one-anchor behavior,
   vertex/ALU-only gate, idempotence, duplicate rejection, and fail-closed behavior.
2. The Mesa source patcher verifies the expected callback anchor and persisted
   marker.
3. CI compiles the complete Android ARM64 Turnip library from the pinned Mesa
   commit with the whole Dx29 patch stack.
4. The package validator checks ZIP integrity, AdrenoTools metadata, ELF64
   AArch64 shared-library type, and SHA-256 sidecar.

A successful compile and static package validation do not prove runtime
correctness or a performance gain. Physical-device testing must check Vulkan
loading, rendering correctness, stability, frame pacing, and input latency.

## Intentionally not included

The v1.3.1 release also mentions a separate Adreno 6xx small-loop branch-layout
optimization. The public release notes describe its effect but do not publish
the implementation. This branch does **not** fake that change by enabling
generic loop unrolling or making an unverified compiler edit. It remains
excluded until an exact, reviewable implementation and suitable regression
tests are available.

Adreno 7xx/8xx-only items (instancing, high-word multiply, sin/cos, cached CPU
buffers, tiled/direct rendering selection) are excluded from this A6xx profile.
