#!/usr/bin/env python3
"""Trim unused tail space from Turnip pipeline/shader BO suballocations.

Adapted from the independently maintained Droid-Deck Drivers PR #29
(pipeline/shader suballocation trim). The A6xx load-state reservation is
preserved; only the exact emitted CS tail is made reusable. This is a
memory-footprint / pipeline-allocation experiment, not an FPS patch.
"""
from pathlib import Path

FILES = {
    "header": Path("src/freedreno/vulkan/tu_suballoc.h"),
    "allocator": Path("src/freedreno/vulkan/tu_suballoc.cc"),
    "pipeline": Path("src/freedreno/vulkan/tu_pipeline.cc"),
    "shader": Path("src/freedreno/vulkan/tu_shader.cc"),
}

TRIM_DECL = """void
tu_suballoc_bo_trim(struct tu_suballocator *suballoc,
                    struct tu_suballoc_bo *suballoc_bo,
                    uint32_t used_size);

"""

TRIM_IMPL = """void
tu_suballoc_bo_trim(struct tu_suballocator *suballoc,
                    struct tu_suballoc_bo *suballoc_bo,
                    uint32_t used_size)
{
   assert(used_size <= suballoc_bo->size);
   if (!suballoc->bo || suballoc->bo != suballoc_bo->bo)
      return;

   uint64_t offset = suballoc_bo->iova - suballoc->bo->iova;
   if (offset + suballoc_bo->size == suballoc->next_offset) {
      suballoc_bo->size = used_size;
      suballoc->next_offset = offset + used_size;
   }
}

"""

PIPELINE_TRIM_HELPER = """static void
tu_pipeline_trim_cs(struct tu_device *dev, struct tu_pipeline *pipeline)
{
   if (unlikely(dev->vk.memory_trace_data.is_enabled) ||
       pipeline->cs.status != VK_SUCCESS || !pipeline->bo.bo)
      return;

   uint32_t *start = static_cast<uint32_t *>(tu_suballoc_bo_map(&pipeline->bo));
   uint32_t used = (pipeline->cs.cur - start) * sizeof(uint32_t);
   pipeline->cs.end = pipeline->cs.cur;

   mtx_lock(&dev->pipeline_mutex);
   tu_suballoc_bo_trim(&dev->pipeline_suballoc, &pipeline->bo, used);
   mtx_unlock(&dev->pipeline_mutex);
}

"""

SHADER_TRIM = """   if (likely(!dev->vk.memory_trace_data.is_enabled) &&
       shader->cs.status == VK_SUCCESS && shader->bo.bo) {
      uint32_t *start = static_cast<uint32_t *>(tu_suballoc_bo_map(&shader->bo));
      uint32_t used = (shader->cs.cur - start) * sizeof(uint32_t);
      shader->cs.end = shader->cs.cur;
      mtx_lock(&dev->pipeline_mutex);
      tu_suballoc_bo_trim(&dev->pipeline_suballoc, &shader->bo, used);
      mtx_unlock(&dev->pipeline_mutex);
   }

"""

ALLOC_OLD = """      if (set_combined_state(builder, pipeline,
                             VK_GRAPHICS_PIPELINE_LIBRARY_PRE_RASTERIZATION_SHADERS_BIT_EXT |
                             VK_GRAPHICS_PIPELINE_LIBRARY_FRAGMENT_SHADER_BIT_EXT)) {
         size += tu6_load_state_size(pipeline, layout);
      }
   } else {
      size += tu6_load_state_size(pipeline, layout);
   }"""

ALLOC_NEW = """      if (dev->physical_device->info->chip == A6XX &&
          set_combined_state(builder, pipeline,
                             VK_GRAPHICS_PIPELINE_LIBRARY_PRE_RASTERIZATION_SHADERS_BIT_EXT |
                             VK_GRAPHICS_PIPELINE_LIBRARY_FRAGMENT_SHADER_BIT_EXT)) {
         size += tu6_load_state_size(pipeline, layout);
      }
   } else if (dev->physical_device->info->chip == A6XX) {
      size += tu6_load_state_size(pipeline, layout);
   }"""

SHADER_END_OLD = """   if (v->type == MESA_SHADER_GEOMETRY) {
      tu_cs_begin_sub_stream(&shader->cs, vpc_size, &sub_cs);
      TU_CALLX(dev, tu6_emit_vpc)(&sub_cs, NULL, NULL, NULL, v, NULL);
      shader->binning_state = tu_cs_end_draw_state(&shader->cs, &sub_cs);

      if (safe_const) {
         tu_cs_begin_sub_stream(&shader->cs, vpc_size, &sub_cs);
         TU_CALLX(dev, tu6_emit_vpc)(&sub_cs, NULL, NULL, NULL, safe_const, NULL);
         shader->safe_const_binning_state =
            tu_cs_end_draw_state(&shader->cs, &sub_cs);
      }
   }

   return VK_SUCCESS;
}

static bool
tu_shader_serialize"""

SHADER_END_NEW = """   if (v->type == MESA_SHADER_GEOMETRY) {
      tu_cs_begin_sub_stream(&shader->cs, vpc_size, &sub_cs);
      TU_CALLX(dev, tu6_emit_vpc)(&sub_cs, NULL, NULL, NULL, v, NULL);
      shader->binning_state = tu_cs_end_draw_state(&shader->cs, &sub_cs);

      if (safe_const) {
         tu_cs_begin_sub_stream(&shader->cs, vpc_size, &sub_cs);
         TU_CALLX(dev, tu6_emit_vpc)(&sub_cs, NULL, NULL, NULL, safe_const, NULL);
         shader->safe_const_binning_state =
            tu_cs_end_draw_state(&shader->cs, &sub_cs);
      }
   }

""" + SHADER_TRIM + """   return VK_SUCCESS;
}

static bool
tu_shader_serialize"""

def replace_exact(source: str, old: str, new: str, description: str) -> str:
    if source.count(new) == 1 and source.count(old) == 0:
        return source
    if source.count(old) != 1 or new in source:
        raise SystemExit(
            f"A6xx suballoc trim: expected one clean anchor for {description}"
        )
    result = source.replace(old, new, 1)
    if result.count(new) != 1 or result.count(old) != 0:
        raise SystemExit(
            f"A6xx suballoc trim: post-write verification failed for {description}"
        )
    return result


def insert_before(source: str, anchor: str, addition: str,
                  marker: str, description: str) -> str:
    if source.count(marker) == 1 and source.count(anchor) == 1:
        return source
    if source.count(anchor) != 1 or marker in source:
        raise SystemExit(
            f"A6xx suballoc trim: expected one clean anchor for {description}"
        )
    result = source.replace(anchor, addition + anchor, 1)
    if result.count(marker) != 1:
        raise SystemExit(
            f"A6xx suballoc trim: post-write verification failed for {description}"
        )
    return result


def insert_after(source: str, anchor: str, addition: str,
                 marker: str, description: str) -> str:
    if source.count(marker) == 1 and source.count(anchor) == 1:
        return source
    if source.count(anchor) != 1 or marker in source:
        raise SystemExit(
            f"A6xx suballoc trim: expected one clean anchor for {description}"
        )
    result = source.replace(anchor, anchor + addition, 1)
    if result.count(marker) != 1:
        raise SystemExit(
            f"A6xx suballoc trim: post-write verification failed for {description}"
        )
    return result


def apply_to_sources(sources: dict[str, str]) -> dict[str, str]:
    missing = set(FILES) - set(sources)
    if missing:
        raise SystemExit(f"A6xx suballoc trim: missing source inputs: {sorted(missing)}")

    result = dict(sources)

    result["header"] = insert_before(
        result["header"],
        "void\ntu_suballoc_bo_free(struct tu_suballocator *suballoc, struct tu_suballoc_bo *bo);",
        TRIM_DECL,
        "tu_suballoc_bo_trim(struct tu_suballocator *suballoc,",
        "suballocator declaration",
    )

    result["allocator"] = insert_before(
        result["allocator"],
        "void\ntu_suballoc_bo_free(struct tu_suballocator *suballoc, struct tu_suballoc_bo *bo)",
        TRIM_IMPL,
        "tu_suballoc_bo_trim(struct tu_suballocator *suballoc,",
        "suballocator implementation",
    )

    pipeline = result["pipeline"]
    pipeline = replace_exact(
        pipeline,
        """         if (!binding->array_size)
            continue;""",
        """         if (!binding->array_size ||
             (j == set_layout->binding_count - 1 &&
              set_layout->has_variable_descriptors))
            continue;""",
        "variable descriptor count accounting",
    )
    pipeline = replace_exact(
        pipeline, ALLOC_OLD, ALLOC_NEW,
        "A6xx-only load-state CS reservation",
    )
    pipeline = insert_before(
        pipeline,
        """static void
tu_append_executable(struct tu_pipeline *pipeline,""",
        PIPELINE_TRIM_HELPER,
        "tu_pipeline_trim_cs(struct tu_device *dev,",
        "pipeline trim helper",
    )
    pipeline = insert_after(
        pipeline,
        "   tu_pipeline_builder_emit_state<CHIP>(builder, *pipeline);\n",
        "   tu_pipeline_trim_cs(builder->device, *pipeline);\n",
        "tu_pipeline_trim_cs(builder->device, *pipeline);",
        "graphics pipeline trim call",
    )
    pipeline = replace_exact(
        pipeline,
        """   if (CHIP == A6XX) {
      tu6_emit_load_state(dev, &pipeline->base, layout);
   }

   tu_append_executable(&pipeline->base, v, nir_initial_disasm);""",
        """   if (CHIP == A6XX) {
      tu6_emit_load_state(dev, &pipeline->base, layout);
   }
   tu_pipeline_trim_cs(dev, &pipeline->base);

   tu_append_executable(&pipeline->base, v, nir_initial_disasm);""",
        "compute pipeline trim call",
    )
    result["pipeline"] = pipeline

    result["shader"] = replace_exact(
        result["shader"],
        SHADER_END_OLD,
        SHADER_END_NEW,
        "shader upload trim call",
    )

    return result


def main() -> int:
    sources = {}
    for key, path in FILES.items():
        try:
            sources[key] = path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise SystemExit(
                f"A6xx suballoc trim: Mesa source missing: {exc.filename}"
            )

    patched = apply_to_sources(sources)
    for key, path in FILES.items():
        if patched[key] != sources[key]:
            path.write_text(patched[key], encoding="utf-8")

    persisted = {key: path.read_text(encoding="utf-8") for key, path in FILES.items()}
    if apply_to_sources(persisted) != persisted:
        raise SystemExit("A6xx suballoc trim: persisted-state verification failed")

    print(
        "A6xx suballoc trim: PASS "
        "(unused CS tail reusable; A6xx load-state reservation preserved)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
