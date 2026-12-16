#!/usr/bin/env python3
"""Force Turnip SYSMEM mode in the isolated Adreno 618 v4 experiment build.

This is intentionally a separate build variant: TU_DEBUG(SYSMEM) is set from
inside the driver, independent of whether the custom-driver loader propagates
environment variables. GMEM is masked from TU_DEBUG and TU_DEBUG_FILE so it
cannot override the forced SYSMEM selection.

Rollback: switch back to the unmodified v4 driver ZIP.
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_util.cc")
MARKER = "/* DX29 A618 forced SYSMEM build. */"

FILE_OLD = (
    "static uint64_t\n"
    "tu_env_get_file_flags(const char *path)\n"
    "{\n"
    "   char *str = os_read_file(path, NULL);\n"
    "   if (str) {\n"
    "      uint64_t flags = parse_debug_string(str, tu_debug_options);\n"
    "      free(str);\n"
    "      return flags;\n"
    "   }\n"
    "   return 0;\n"
    "}\n"
)

FILE_NEW = (
    "static uint64_t\n"
    "tu_env_get_file_flags(const char *path)\n"
    "{\n"
    "   char *str = os_read_file(path, NULL);\n"
    "   if (str) {\n"
    "      uint64_t flags = parse_debug_string(str, tu_debug_options);\n"
    "      free(str);\n"
    "      /* DX29 A618 forced SYSMEM build. */\n"
    "      return (flags & ~TU_DEBUG_GMEM) | TU_DEBUG_SYSMEM;\n"
    "   }\n"
    "   return 0;\n"
    "}\n"
)

INIT_OLD = (
    '   tu_env.start_debug = tu_env.debug = parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options);\n'
)

INIT_NEW = (
    INIT_OLD
    + "   /* DX29 A618 forced SYSMEM build. */\n"
    + "   tu_env.start_debug = (tu_env.start_debug & ~TU_DEBUG_GMEM) | TU_DEBUG_SYSMEM;\n"
    + "   tu_env.debug.store(tu_env.start_debug, std::memory_order_release);\n"
)


def apply_to_source(source: str) -> str:
    if MARKER in source:
        if (
            source.count(MARKER) == 2
            and FILE_NEW in source
            and INIT_NEW in source
        ):
            return source
        raise SystemExit("A618 force SYSMEM patch: partial or duplicated application")

    if source.count(FILE_OLD) != 1:
        raise SystemExit("A618 force SYSMEM patch: TU_DEBUG_FILE parser anchor mismatch")
    if source.count(INIT_OLD) != 1:
        raise SystemExit("A618 force SYSMEM patch: TU_DEBUG initialization anchor mismatch")

    result = source.replace(FILE_OLD, FILE_NEW, 1)
    result = result.replace(INIT_OLD, INIT_NEW, 1)

    if result.count(MARKER) != 2 or FILE_NEW not in result or INIT_NEW not in result:
        raise SystemExit("A618 force SYSMEM patch: post-write verification failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(
            f"A618 force SYSMEM patch: expected Mesa source missing: {exc.filename}"
        )

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 force SYSMEM patch: idempotence check failed")

    print(
        "A618 force SYSMEM experiment: PASS "
        "(TU_DEBUG(SYSMEM) forced; TU_DEBUG(GMEM) masked)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
