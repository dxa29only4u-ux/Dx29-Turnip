#!/usr/bin/env python3
"""Release oversized Turnip command-stream BOs when a CS is reset.

Adapted from Droid-Deck/Drivers' tu: Release oversized command stream BOs on
reset change. It bounds retained BO memory after a command stream is reused
for smaller work; it does not change command emission or render-mode choice.
"""

from pathlib import Path
import sys

CC = Path("src/freedreno/vulkan/tu_cs.cc")
HEADER = Path("src/freedreno/vulkan/tu_cs.h")

INCLUDE = '#include "util/u_math.h"\n'
INCLUDE_ANCHOR = '#include "tu_suballoc.h"\n'
INIT_OLD = "   cs->mode = mode;\n   cs->next_bo_size = initial_size;\n"
INIT_NEW = (
    "   cs->mode = mode;\n"
    "   /* DX29 initial command-stream BO size tracking. */\n"
    "   cs->initial_size = initial_size;\n"
    "   cs->next_bo_size = initial_size;\n"
)
HEADER_OLD = "   uint32_t next_bo_size;\n"
HEADER_NEW = (
    "   /* DX29 initial command-stream BO size tracking. */\n"
    "   uint32_t initial_size;\n"
    "   uint32_t next_bo_size;\n"
)
RESET_LOOP_ANCHOR = (
    "   for (uint32_t i = 0; i + 1 < cs->read_only.bo_count; ++i) {\n"
    "      TU_RMV(resource_destroy, cs->device, cs->read_only.bos[i]);\n"
    "      tu_bo_finish(cs->device, cs->read_only.bos[i]);\n"
    "   }\n"
)
USED_BLOCK = """   /* DX29 tracks the amount recorded since the last reset when safe. */
   uint32_t used = UINT32_MAX;
   if (cs->read_only.bo_count && !cs->read_write.bo_count &&
       cs->start == cs->read_only.bos[cs->read_only.bo_count - 1]->map) {
      used = cs->cur - cs->start;
      for (uint32_t i = 0; i + 1 < cs->read_only.bo_count; ++i)
         used += cs->read_only.bos[i]->size / sizeof(uint32_t);
   }

"""
RESET_OLD = """   if (cs->read_only.bo_count) {
      cs->read_only.bos[0] = cs->read_only.bos[cs->read_only.bo_count - 1];
      cs->read_only.bo_count = 1;

      cs->start = cs->cur = cs->reserved_end = static_cast<uint32_t *>(cs->read_only.bos[0]->map);
      cs->end = cs->start + tu_sanitize_ib_size(cs->read_only.bos[0]->size /
                                                sizeof(uint32_t));
   }
"""
RESET_NEW = """   if (cs->read_only.bo_count) {
      struct tu_bo *last = cs->read_only.bos[cs->read_only.bo_count - 1];
      uint32_t last_size = tu_sanitize_ib_size(last->size / sizeof(uint32_t));

      /* Release a retained BO only when it is far larger than recent use. */
      if (used != UINT32_MAX && last_size > cs->initial_size &&
          last_size / 4 > used) {
         TU_RMV(resource_destroy, cs->device, last);
         tu_bo_finish(cs->device, last);
         cs->read_only.bo_count = 0;
         cs->start = cs->cur = cs->reserved_end = cs->end = NULL;
         cs->next_bo_size = tu_sanitize_ib_size(
            MAX2(cs->initial_size, util_next_power_of_two(MAX2(used, 1) * 2)));
      } else {
         cs->read_only.bos[0] = last;
         cs->read_only.bo_count = 1;

         cs->start = cs->cur = cs->reserved_end = static_cast<uint32_t *>(last->map);
         cs->end = cs->start + last_size;
      }
   }
"""
CC_MARKER = "DX29 tracks the amount recorded since the last reset when safe."
HEADER_MARKER = "DX29 initial command-stream BO size tracking."


def _replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"CS BO trim: expected exactly one {label} anchor, found {count}"
        )
    return source.replace(old, new, 1)


def apply_header(source: str) -> str:
    marker_count = source.count(HEADER_MARKER)
    declaration_count = source.count("   uint32_t initial_size;")
    if marker_count or declaration_count:
        if (marker_count == 1 and declaration_count == 1 and
                source.count(HEADER_NEW) == 1):
            return source
        raise SystemExit("CS BO trim: partial or corrupted tu_cs.h marker state")
    return _replace_once(source, HEADER_OLD, HEADER_NEW, "initial_size member")


def apply_source(source: str) -> str:
    marker_count = source.count(CC_MARKER)
    init_marker_count = source.count("DX29 initial command-stream BO size tracking.")
    include_count = source.count(INCLUDE)

    if marker_count or init_marker_count:
        if (marker_count == 1 and init_marker_count == 1 and
                include_count == 1 and INIT_NEW in source and
                USED_BLOCK in source and RESET_NEW in source):
            return source
        raise SystemExit("CS BO trim: partial or corrupted tu_cs.cc marker state")

    if include_count == 0:
        source = _replace_once(source, INCLUDE_ANCHOR, INCLUDE_ANCHOR + INCLUDE,
                               "util/u_math include")
    elif include_count != 1:
        raise SystemExit("CS BO trim: ambiguous util/u_math.h include state")

    source = _replace_once(source, INIT_OLD, INIT_NEW, "tu_cs_init assignment")
    source = _replace_once(source, RESET_LOOP_ANCHOR,
                           USED_BLOCK + RESET_LOOP_ANCHOR,
                           "tu_cs_reset read-only BO cleanup loop")
    source = _replace_once(source, RESET_OLD, RESET_NEW,
                           "tu_cs_reset retained BO block")

    if (source.count(CC_MARKER) != 1 or
            source.count("DX29 initial command-stream BO size tracking.") != 1 or
            source.count(INCLUDE) != 1 or
            source.count("cs->initial_size = initial_size;") != 1):
        raise SystemExit("CS BO trim: post-write verification failed")
    return source


def apply_to_sources(sources: dict[str, str]) -> dict[str, str]:
    if set(sources) != {"source", "header"}:
        raise SystemExit("CS BO trim: expected source and header inputs")
    return {
        "source": apply_source(sources["source"]),
        "header": apply_header(sources["header"]),
    }


def main() -> int:
    try:
        source = CC.read_text(encoding="utf-8")
        header = HEADER.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"CS BO trim: Mesa source missing: {exc.filename}")

    patched = apply_to_sources({"source": source, "header": header})
    if patched["source"] != source:
        CC.write_text(patched["source"], encoding="utf-8")
    if patched["header"] != header:
        HEADER.write_text(patched["header"], encoding="utf-8")

    persisted = {
        "source": CC.read_text(encoding="utf-8"),
        "header": HEADER.read_text(encoding="utf-8"),
    }
    if apply_to_sources(persisted) != persisted:
        raise SystemExit("CS BO trim: persisted-state verification failed")

    print(
        "CS BO trim: PASS "
        "(oversized retained read-only BOs released only when recent usage "
        "can be measured safely)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
