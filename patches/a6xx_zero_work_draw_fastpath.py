#!/usr/bin/env python3
"""Skip A6xx draw commands that are guaranteed to produce no work.

This is a narrow command-submission fast path. It does not change non-empty
draws or alter render mode, GMEM, shader compilation, or draw-state contents.
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_cmd_buffer.cc")
MARKER_PREFIX = "/* DX29 A6xx zero-work draw fast path: "

FUNCTIONS = (
    ("tu_CmdDraw", "tu_CmdDraw(VkCommandBuffer", "!vertexCount || !instanceCount"),
    ("tu_CmdDrawIndexed", "tu_CmdDrawIndexed(VkCommandBuffer", "!indexCount || !instanceCount"),
    ("tu_CmdDrawMultiEXT", "tu_CmdDrawMultiEXT(VkCommandBuffer", "!drawCount || !instanceCount"),
    ("tu_CmdDrawMultiIndexedEXT", "tu_CmdDrawMultiIndexedEXT(VkCommandBuffer", "!drawCount || !instanceCount"),
    ("tu_CmdDrawIndirect", "tu_CmdDrawIndirect(VkCommandBuffer", "!drawCount"),
    ("tu_CmdDrawIndexedIndirect", "tu_CmdDrawIndexedIndirect(VkCommandBuffer", "!drawCount"),
    ("tu_CmdDrawIndirectCount", "tu_CmdDrawIndirectCount(VkCommandBuffer", "!drawCount"),
    ("tu_CmdDrawIndexedIndirectCount", "tu_CmdDrawIndexedIndirectCount(VkCommandBuffer", "!drawCount"),
)


def apply_to_source(source: str) -> str:
    result = source

    for name, signature, condition in FUNCTIONS:
        marker = f"{MARKER_PREFIX}{name}. */"
        marker_count = result.count(marker)
        guard = f"if (CHIP == A6XX && ({condition}))"
        if marker_count:
            if marker_count == 1 and result.count(guard) == 1:
                continue
            raise SystemExit(
                f"A6xx zero-work draw patch: partial or duplicated marker for {name}"
            )

        signature_count = result.count(signature)
        if signature_count != 1:
            raise SystemExit(
                f"A6xx zero-work draw patch: expected one {signature!r} signature, "
                f"found {signature_count}; refusing approximate edit"
            )

        function_start = result.find(signature)
        body_start = result.find("{", function_start)
        if body_start < 0:
            raise SystemExit(
                f"A6xx zero-work draw patch: opening brace missing for {name}"
            )

        line_end = result.find("\\n", body_start)
        if line_end < 0:
            raise SystemExit(
                f"A6xx zero-work draw patch: function body line missing for {name}"
            )

        insertion = (
            f"   {marker}\\n"
            f"   {guard}\\n"
            "      return;\\n\\n"
        )
        result = result[: line_end + 1] + insertion + result[line_end + 1 :]

    for name, _signature, condition in FUNCTIONS:
        marker = f"{MARKER_PREFIX}{name}. */"
        guard = f"if (CHIP == A6XX && ({condition}))"
        if result.count(marker) != 1 or result.count(guard) != 1:
            raise SystemExit(
                f"A6xx zero-work draw patch: persisted-state check failed for {name}"
            )

    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A6xx zero-work draw patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A6xx zero-work draw patch: idempotence check failed")

    print(
        "A6xx zero-work draw fast path: PASS "
        "(8 A6xx-only direct, multi, and indirect command entry points)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
