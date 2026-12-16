#!/usr/bin/env python3
"""A618-only IR3 outstanding SY/SS producer cap: 8 -> 6.

Inspired by the A618-OPT scheduler change in
SuperBrowserProject/mesa_turnip_a618_optimized. Keep upstream's limit for
all other GPUs. The smaller in-flight window may reduce register pressure
in fragment shaders with heavy texture/SFU activity; it is experimental.
"""
from pathlib import Path

TARGET = Path("src/freedreno/ir3/ir3_sched.c")
MARKER = "/* DX29 A618-only outstanding SY/SS cap: six producers. */"
OLD = (
    "   if (ctx->sy_index - ctx->first_outstanding_sy_index >= 8 && is_sy_producer(instr))\n"
    "      return true;\n"
    "\\n"
    "   if (ctx->ss_index - ctx->first_outstanding_ss_index >= 8 && is_ss_producer(instr))\n"
    "      return true;"
)
NEW = (
    f"   {MARKER}\n"
    "   if (fd_dev_gpu_id(ctx->compiler->dev_id) == 618 &&\n"
    "       ctx->sy_index - ctx->first_outstanding_sy_index >= 6 && is_sy_producer(instr))\n"
    "      return true;\n"
    "   if (fd_dev_gpu_id(ctx->compiler->dev_id) == 618 &&\n"
    "       ctx->ss_index - ctx->first_outstanding_ss_index >= 6 && is_ss_producer(instr))\n"
    "      return true;\n"
    "   if (ctx->sy_index - ctx->first_outstanding_sy_index >= 8 && is_sy_producer(instr))\n"
    "      return true;\n"
    "   if (ctx->ss_index - ctx->first_outstanding_ss_index >= 8 && is_ss_producer(instr))\n"
    "      return true;"
)

def apply_to_source(source: str) -> str:
    if MARKER in source:
        if source.count(MARKER) == 1 and NEW in source:
            return source
        raise SystemExit("A618 SY/SS cap patch: partial or duplicate application")
    if source.count(OLD) != 1:
        lines = source.splitlines()
        hits = [i for i, line in enumerate(lines)
                if "first_outstanding_sy_index" in line or "first_outstanding_ss_index" in line]
        context = []
        for i in hits:
            context.extend(f"{n + 1}: {lines[n]}" for n in range(max(0, i - 1), min(len(lines), i + 2)))
        raise SystemExit("A618 SY/SS cap patch: expected exactly one upstream 8-entry cap; scheduler context:\\n" + "\\n".join(context))
    result = source.replace(OLD, NEW, 1)
    if result.count(MARKER) != 1 or result.count(NEW) != 1:
        raise SystemExit("A618 SY/SS cap patch: post-write verification failed")
    return result

def main() -> int:
    original = TARGET.read_text(encoding="utf-8")
    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")
    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 SY/SS cap patch: idempotence check failed")
    print("A618-only IR3 SY/SS outstanding cap 8 -> 6: PASS")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
