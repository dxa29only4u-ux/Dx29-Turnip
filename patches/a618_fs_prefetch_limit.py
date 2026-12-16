#!/usr/bin/env python3
"""Use all four hardware fragment texture-prefetch slots on Adreno 618 only.

Mesa currently caps pre-dispatched texture samples at 2/3/4 based on NIR
instruction count. This experiment raises that cap to the A6xx hardware limit
of four on GPU 618 only. Candidate selection is unchanged: only the existing
IR3 prefetch pass's supported 2D, pixel-interpolated texture samples qualify.
Other GPUs and all shader semantics remain unchanged.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_context.c")
MARKER = "/* DX29 Adreno 618: use all four FS texture prefetch slots. */"

OLD = (
    "      if (instruction_count < 50) {\n"
    "         ctx->prefetch_limit = 2;\n"
    "      } else if (instruction_count < 70) {\n"
    "         ctx->prefetch_limit = 3;\n"
    "      } else {\n"
    "         ctx->prefetch_limit = IR3_MAX_SAMPLER_PREFETCH;\n"
    "      }"
)

NEW = (
    "      if (fd_dev_gpu_id(compiler->dev_id) == 618) {\n"
    f"         {MARKER}\n"
    "         /* Hardware supports four slots; keep the existing candidate "
    "eligibility checks. */\n"
    "         ctx->prefetch_limit = IR3_MAX_SAMPLER_PREFETCH;\n"
    "      } else if (instruction_count < 50) {\n"
    "         ctx->prefetch_limit = 2;\n"
    "      } else if (instruction_count < 70) {\n"
    "         ctx->prefetch_limit = 3;\n"
    "      } else {\n"
    "         ctx->prefetch_limit = IR3_MAX_SAMPLER_PREFETCH;\n"
    "      }"
)


def apply_to_source(source: str) -> str:
    marker_count = source.count(MARKER)
    old_count = source.count(OLD)

    if marker_count:
        if marker_count == 1 and old_count == 0 and source.count(NEW) == 1:
            return source
        raise SystemExit(
            "A618 texture-prefetch patch: partial/duplicated marker or "
            "unexpected already-patched source"
        )

    if old_count != 1:
        raise SystemExit(
            "A618 texture-prefetch patch: expected exactly one upstream "
            f"prefetch-limit heuristic, found {old_count}; inspect/rebase "
            "instead of guessing"
        )

    if "fd_dev_gpu_id(compiler->dev_id)" in source:
        raise SystemExit(
            "A618 texture-prefetch patch: device-specific override already exists"
        )

    patched = source.replace(OLD, NEW, 1)
    if patched.count(MARKER) != 1 or patched.count(NEW) != 1:
        raise SystemExit("A618 texture-prefetch patch: post-write check failed")
    return patched


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A618 texture-prefetch patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 texture-prefetch patch: idempotence check failed")

    print(
        "A618 FS texture-prefetch experiment: PASS "
        "(GPU 618 only; prefetch limit = hardware maximum 4)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
