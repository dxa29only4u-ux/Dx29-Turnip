# Faux123 v1.3.1 Turbo port — A6xx build candidate

## Scope

This branch starts from the tested Dx29 **A6xx Profiled IMM + Preemption API29**
source profile and keeps its existing patch series intact. It adds one source
change with a narrowly verifiable effect:

- Vertex-shader uniform calculations are no longer hoisted by
  `ir3_nir_opt_preamble` into the per-draw preamble.
- The compiler still runs that optimization for non-vertex stages.
- Other preamble construction/lowering, UBO handling, push constants, and
  driver parameters are not disabled by this patch.

The intent matches the v1.3.1 release note describing movement of per-draw
vertex uniform math from a single-thread preamble into the vertex shader, where
the work can be performed by shader invocations in parallel. It is a source
reimplementation; the private Faux123 patch series is not available in the
public repository, so this is not represented as a byte-for-byte upstream port.

## Validation gates

1. Python unit tests verify the patch transform, exact-one-anchor behavior,
   idempotence, duplicate rejection, and fail-closed behavior.
2. The Mesa source patcher verifies the expected anchor is present exactly
   once and confirms the final source contains one stage gate.
3. CI compiles the complete Android ARM64 Turnip library from the pinned Mesa
   commit and applies the entire original Dx29 patch series plus this patch.
4. The package validator checks ZIP integrity, AdrenoTools metadata, ELF64
   AArch64 shared-library type, and SHA-256 sidecar.

A successful compile and static package validation still do not prove runtime
correctness or a performance gain. Physical-device testing must check Vulkan
loading, visual correctness, stability, frame pacing, and input latency.

## Intentionally not included

The v1.3.1 release also mentions a separate Adreno 6xx small-loop branch-layout
optimization. The public release notes describe its behavior but do not publish
the actual patch or algorithm. This branch does **not** fake that change by
turning on generic loop unrolling or making a guessed compiler edit. It remains
excluded until an exact, reviewable implementation and regression tests are
available.

Adreno 7xx/8xx-only items (instancing, high-word multiply, sin/cos, cached CPU
buffers, tiled/direct rendering selection) are also excluded from this A6xx
profile.
