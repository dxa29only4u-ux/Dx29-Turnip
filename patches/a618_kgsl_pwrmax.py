#!/usr/bin/env python3
"""A618-only KGSL PWR_MAX request, adapted from WinNative's p variant.

This is a power/clock experiment, not a shader or GMEM tuning patch.
It requests KGSL_CONSTRAINT_PWR_MAX on Adreno 618 contexts and refreshes
once per 1000 submissions. It deliberately does NOT change GMEM autotune,
PWRCTRL governor state, or any non-A618 GPU.
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_knl_kgsl.cc")
MARKERS = (
    "/* DX29 A618 KGSL PWR_MAX helper. */",
    "/* DX29 A618 KGSL PWR_MAX context request. */",
    "/* DX29 A618 KGSL PWR_MAX submit flag. */",
    "/* DX29 A618 KGSL PWR_MAX periodic refresh. */",
)

HELPER_ANCHOR = "static int\nkgsl_submitqueue_new(struct tu_device *dev, struct tu_queue *queue)\n{"
HELPER = """/* DX29 A618 KGSL PWR_MAX helper. */
static int
dx29_a618_set_pwr_max_constraint(int fd, uint32_t context_id)
{
   struct kgsl_device_constraint_pwrlevel pwrlevel = {
      .level = KGSL_CONSTRAINT_PWR_MAX,
   };
   struct kgsl_device_constraint constraint = {
      .type = KGSL_CONSTRAINT_PWRLEVEL,
      .context_id = context_id,
      .data = (void *)&pwrlevel,
      .size = sizeof(pwrlevel),
   };
   struct kgsl_device_getproperty prop = {
      .type = KGSL_PROP_PWR_CONSTRAINT,
      .value = (void *)&constraint,
      .sizebytes = sizeof(constraint),
   };

   return safe_ioctl(fd, IOCTL_KGSL_SETPROPERTY, &prop);
}

"""

OLD_CONTEXT = """   struct kgsl_drawctxt_create req = {
      .flags = KGSL_CONTEXT_SAVE_GMEM |
              KGSL_CONTEXT_NO_GMEM_ALLOC |
              KGSL_CONTEXT_PREAMBLE,
   };"""
NEW_CONTEXT = """   struct kgsl_drawctxt_create req = {
      .flags = KGSL_CONTEXT_SAVE_GMEM |
              KGSL_CONTEXT_NO_GMEM_ALLOC |
              KGSL_CONTEXT_PREAMBLE |
              /* DX29 A618 KGSL PWR_MAX context request. */
              (fd_dev_gpu_id(&dev->physical_device->dev_id) == 618 ?
               KGSL_CONTEXT_PWR_CONSTRAINT : 0),
   };"""

OLD_QUEUE_ID = """   queue->msm_queue_id = req.drawctxt_id;

   return 0;
}"""
NEW_QUEUE_ID = """   queue->msm_queue_id = req.drawctxt_id;

   if (fd_dev_gpu_id(&dev->physical_device->dev_id) == 618) {
      int pwr_ret = dx29_a618_set_pwr_max_constraint(
            dev->physical_device->local_fd, req.drawctxt_id);
      if (pwr_ret)
         mesa_logw("DX29 A618: initial PWR_MAX request failed: %s", strerror(errno));
   }

   return 0;
}"""

OLD_SUBMIT_FLAGS = ".flags = KGSL_CMDBATCH_SUBMIT_IB_LIST,"
NEW_SUBMIT_FLAGS = """/* DX29 A618 KGSL PWR_MAX submit flag. */
      .flags = KGSL_CMDBATCH_SUBMIT_IB_LIST |
               (fd_dev_gpu_id(&queue->device->physical_device->dev_id) == 618 ?
                KGSL_CMDBATCH_PWR_CONSTRAINT : 0),"""

OLD_REFRESH = "      timestamp = req.timestamp;\n   } else {"
NEW_REFRESH = """      /* DX29 A618 KGSL PWR_MAX periodic refresh. */
      if (fd_dev_gpu_id(&queue->device->physical_device->dev_id) == 618) {
         static uint32_t pwr_refresh_counter = 0;
         uint32_t count = p_atomic_inc_return(&pwr_refresh_counter);
         if (count % 1000 == 0) {
            int pwr_ret = dx29_a618_set_pwr_max_constraint(
                  queue->device->physical_device->local_fd,
                  queue->msm_queue_id);
            if (pwr_ret)
               mesa_logw("DX29 A618: PWR_MAX refresh failed at submission %u: %s",
                         count, strerror(errno));
         }
      }

      timestamp = req.timestamp;
   } else {"""


def replace_exact(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"A618 PWR_MAX: expected exactly one {label} anchor, found {count}")
    return source.replace(old, new, 1)


def apply_to_source(source: str) -> str:
    present = [m in source for m in MARKERS]
    if any(present):
        if all(present) and HELPER in source and NEW_CONTEXT in source and \
           NEW_QUEUE_ID in source and NEW_SUBMIT_FLAGS in source and NEW_REFRESH in source:
            return source
        raise SystemExit("A618 PWR_MAX: partial or duplicated application detected")

    result = replace_exact(source, HELPER_ANCHOR, HELPER + HELPER_ANCHOR,
                           "helper insertion")
    result = replace_exact(result, OLD_CONTEXT, NEW_CONTEXT, "context flags")
    result = replace_exact(result, OLD_QUEUE_ID, NEW_QUEUE_ID, "queue initialization")
    result = replace_exact(result, OLD_SUBMIT_FLAGS, NEW_SUBMIT_FLAGS, "submit flags")
    result = replace_exact(result, OLD_REFRESH, NEW_REFRESH, "periodic refresh")

    if not all(m in result for m in MARKERS):
        raise SystemExit("A618 PWR_MAX: post-write marker validation failed")
    return result


def main() -> int:
    try:
        original = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"A618 PWR_MAX: Mesa source missing: {exc.filename}")

    patched = apply_to_source(original)
    if patched != original:
        TARGET.write_text(patched, encoding="utf-8")

    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("A618 PWR_MAX: idempotence check failed")

    print("A618 KGSL PWR_MAX experiment: PASS (A618 only; no PWRCTRL or GMEM changes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
