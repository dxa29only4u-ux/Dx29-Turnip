#!/usr/bin/env python3
"""Trim oversized dedicated Turnip CS BOs when a command stream is reset.

Adapted for the KGSL CS slab allocator: pooled slices remain cached/reusable;
only dedicated allocations (IB1 or requests larger than the 2 MiB slab) are
eligible for release. This keeps the tested slab-pool fast path unchanged.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TU_DIR = ROOT / "work" / "mesa" / "src" / "freedreno" / "vulkan"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    return text.replace(old, new, 1)


cc_path = TU_DIR / "tu_cs.cc"
h_path = TU_DIR / "tu_cs.h"
cc = cc_path.read_text()
header = h_path.read_text()

cc = replace_once(
    cc,
    '#include "tu_suballoc.h"\n',
    '#include "tu_suballoc.h"\n#include "util/u_math.h"\n',
    "tu_cs.cc include",
)

cc = replace_once(
    cc,
    "   cs->device = device;\n"
    "   cs->mode = mode;\n"
    "   cs->next_bo_size = tu_sanitize_ib_size(initial_size);\n"
    "   cs->name = name;\n",
    "   cs->device = device;\n"
    "   cs->mode = mode;\n"
    "   cs->initial_size = tu_sanitize_ib_size(initial_size);\n"
    "   cs->next_bo_size = cs->initial_size;\n"
    "   cs->name = name;\n",
    "tu_cs_init initial size",
)

reset_old = """   struct tu_cs_allocation_array *arrays[] = {
      &cs->read_only, &cs->read_write,
   };
   for (struct tu_cs_allocation_array *allocs : arrays) {
      for (uint32_t i = 0; i + 1 < allocs->count; ++i)
         tu_cs_pool_free(cs->device, &allocs->allocations[i]);
      if (allocs->count) {
         allocs->allocations[0] = allocs->allocations[allocs->count - 1];
         allocs->count = 1;
         allocs->start = tu_cs_allocation_start(&allocs->allocations[0]);
      } else {
         allocs->start = NULL;
      }
   }
"""
reset_new = """   /* Measure the last read-only allocation only when the cursor starts at
    * its slice origin and there are no writeable allocations. This mirrors
    * the conservative upstream CS accounting; otherwise leave capacity alone.
    */
   uint32_t used = UINT32_MAX;
   if (!cs->writeable && cs->read_only.count && !cs->read_write.count) {
      const struct tu_cs_allocation *last =
         &cs->read_only.allocations[cs->read_only.count - 1];
      if (cs->start == tu_cs_allocation_start(last)) {
         used = cs->cur - cs->start;
         for (uint32_t i = 0; i + 1 < cs->read_only.count; ++i)
            used += cs->read_only.allocations[i].size / sizeof(uint32_t);
      }
   }

   struct tu_cs_allocation_array *arrays[] = {
      &cs->read_only, &cs->read_write,
   };
   for (struct tu_cs_allocation_array *allocs : arrays) {
      for (uint32_t i = 0; i + 1 < allocs->count; ++i)
         tu_cs_pool_free(cs->device, &allocs->allocations[i]);

      if (allocs->count) {
         struct tu_cs_allocation *last =
            &allocs->allocations[allocs->count - 1];
         const uint32_t last_size =
            tu_sanitize_ib_size(last->size / sizeof(uint32_t));
         const bool release_oversized =
            allocs == &cs->read_only && used != UINT32_MAX &&
            !last->slab && last_size > cs->initial_size &&
            last_size / 4 > used;

         if (release_oversized) {
            /* Never discard a pooled slice: it is the allocation pool's
             * reusable capacity. Only dedicated BOs are trimmed here.
             */
            tu_cs_pool_free(cs->device, last);
            allocs->count = 0;
            allocs->start = NULL;
            cs->next_bo_size = tu_sanitize_ib_size(
               MAX2(cs->initial_size,
                    util_next_power_of_two(MAX2(used, 1) * 2)));
         } else {
            allocs->allocations[0] = *last;
            allocs->count = 1;
            allocs->start = tu_cs_allocation_start(&allocs->allocations[0]);
         }
      } else {
         allocs->start = NULL;
      }
   }
"""
cc = replace_once(cc, reset_old, reset_new, "tu_cs_reset allocation loop")

header = replace_once(
    header,
    "   uint32_t next_bo_size;\n",
    "   uint32_t initial_size;\n"
    "   uint32_t next_bo_size;\n",
    "tu_cs initial_size field",
)

cc_path.write_text(cc)
h_path.write_text(header)
print("Applied A618 dedicated-CS trimming; slab allocations remain untouched.")
