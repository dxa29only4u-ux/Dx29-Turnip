#!/usr/bin/env python3
"""Source-checked Turnip MemAvailable cache experiment.

Caches /proc/meminfo MemAvailable for 100 ms on the Vulkan heap-budget
query path. The cache is process-global because MemAvailable is system-wide.
If the read fails, Turnip's original helper remains the fallback.
"""

from pathlib import Path

path = Path("src/freedreno/vulkan/tu_device.cc")
source = path.read_text(encoding="utf-8")

include_anchor = (
    '#include "util/os_misc.h"\n'
    '#include "util/u_atomic.h"'
)
include_replacement = (
    '#include "util/os_misc.h"\n'
    '#include "util/os_time.h"\n'
    '#include "util/u_atomic.h"'
)
if source.count(include_anchor) != 1:
    raise SystemExit("ERROR: tu_device.cc include anchor missing or ambiguous")
source = source.replace(include_anchor, include_replacement, 1)

function_anchor = (
    "static inline VkDeviceSize\n"
    "tu_get_budget_memory(struct tu_physical_device *physical_device, uint64_t heap_used)"
)
helper = '''static uint64_t tu_mem_available;
static uint64_t tu_mem_available_at;

static bool
tu_get_available_system_memory(uint64_t *available)
{
   const uint64_t now = os_time_get_nano();
   const uint64_t at = p_atomic_read(&tu_mem_available_at);
   if (at && now - at < 100000000ull) {
      *available = p_atomic_read(&tu_mem_available);
      return true;
   }

   if (!os_get_available_system_memory(available))
      return false;

   p_atomic_set(&tu_mem_available, *available);
   p_atomic_set(&tu_mem_available_at, now);
   return true;
}

'''
if source.count(function_anchor) != 1:
    raise SystemExit("ERROR: tu_get_budget_memory anchor missing or ambiguous")
source = source.replace(function_anchor, helper + function_anchor, 1)

old_call = '''   return vk_physical_device_heap_budget_from_system(&physical_device->vk,
                                                     percent, heap_size,
                                                     heap_used);'''
new_call = '''   uint64_t available;
   if (!tu_get_available_system_memory(&available))
      return vk_physical_device_heap_budget_from_system(&physical_device->vk,
                                                        percent, heap_size,
                                                        heap_used);

   return vk_physical_device_heap_budget(available, percent, heap_size,
                                         heap_used);'''
if source.count(old_call) != 1:
    raise SystemExit("ERROR: original heap-budget call missing or ambiguous")
source = source.replace(old_call, new_call, 1)

path.write_text(source, encoding="utf-8")
print("KGSL MemAvailable cache: PASS (100 ms process-wide atomic cache; original fallback preserved)")
