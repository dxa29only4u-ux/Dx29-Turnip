#!/usr/bin/env python3
"""Request KGSL's maximum GPU power level for Turnip queue contexts.

Adapted from GR2port's kgsl-power-constraint.patch. If the kernel refuses the
constraint, Turnip logs a warning and continues with normal KGSL policy.
"""
from pathlib import Path

TARGET = Path("src/freedreno/vulkan/tu_knl_kgsl.cc")
MARKER = "DX29 KGSL PWR_MAX queue constraint"

CTX_OLD = """   struct kgsl_drawctxt_create req = {
      .flags = KGSL_CONTEXT_SAVE_GMEM |
              KGSL_CONTEXT_NO_GMEM_ALLOC |
              KGSL_CONTEXT_PREAMBLE,
   };
"""
CTX_NEW = """   struct kgsl_drawctxt_create req = {
      .flags = KGSL_CONTEXT_SAVE_GMEM |
              KGSL_CONTEXT_NO_GMEM_ALLOC |
              KGSL_CONTEXT_PREAMBLE |
              KGSL_CONTEXT_PWR_CONSTRAINT,
   };
"""
QUEUE_OLD = "   queue->msm_queue_id = req.drawctxt_id;\n"
QUEUE_NEW = """   queue->msm_queue_id = req.drawctxt_id;

   /* DX29 KGSL PWR_MAX queue constraint.
    * Ask KGSL to keep this queue's GPU context at the highest power level.
    */
   struct kgsl_device_constraint_pwrlevel level = {
      .level = KGSL_CONSTRAINT_PWR_MAX,
   };
   struct kgsl_device_constraint constraint = {
      .type = KGSL_CONSTRAINT_PWRLEVEL,
      .context_id = req.drawctxt_id,
      .data = &level,
      .size = sizeof(level),
   };
   struct kgsl_device_getproperty property = {
      .type = KGSL_PROP_PWR_CONSTRAINT,
      .value = &constraint,
      .sizebytes = sizeof(constraint),
   };
   if (safe_ioctl(dev->physical_device->local_fd, IOCTL_KGSL_SETPROPERTY,
                  &property)) {
      mesa_logw("DX29 KGSL PWR_MAX: kernel refused queue context %u: %s",
                req.drawctxt_id, strerror(errno));
   } else {
      mesa_logi("DX29 KGSL PWR_MAX: requested highest GPU power level for queue context %u",
                req.drawctxt_id);
   }
"""

def apply_to_source(source: str) -> str:
    marker_count = source.count(MARKER)
    ctx_old_count = source.count(CTX_OLD)
    ctx_new_count = source.count(CTX_NEW)
    queue_old_count = source.count(QUEUE_OLD)
    queue_new_count = source.count(QUEUE_NEW)
    if marker_count or ctx_new_count or queue_new_count:
        if (marker_count == 1 and ctx_new_count == 1 and queue_new_count == 1
                and ctx_old_count == 0 and queue_old_count == 0):
            return source
        raise SystemExit("KGSL PWR_MAX: partial or corrupted marker state")
    if ctx_old_count != 1 or queue_old_count != 1:
        raise SystemExit(
            "KGSL PWR_MAX: expected exactly one queue-context flags block and "
            "queue->msm_queue_id anchor"
        )
    result = source.replace(CTX_OLD, CTX_NEW, 1)
    result = result.replace(QUEUE_OLD, QUEUE_NEW, 1)
    if (result.count(MARKER) != 1 or result.count(CTX_NEW) != 1
            or result.count(QUEUE_NEW) != 1):
        raise SystemExit("KGSL PWR_MAX: post-write verification failed")
    return result

def main() -> int:
    try:
        source = TARGET.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SystemExit(f"KGSL PWR_MAX: Mesa source missing: {exc.filename}")
    patched = apply_to_source(source)
    if patched != source:
        TARGET.write_text(patched, encoding="utf-8")
    persisted = TARGET.read_text(encoding="utf-8")
    if apply_to_source(persisted) != persisted:
        raise SystemExit("KGSL PWR_MAX: persisted-state verification failed")
    print("KGSL PWR_MAX: PASS (queue context requests the highest power level)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
