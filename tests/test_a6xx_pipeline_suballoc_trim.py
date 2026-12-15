import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = (
    Path(__file__).resolve().parents[1]
    / "patches"
    / "a6xx_pipeline_suballoc_trim.py"
)
SPEC = importlib.util.spec_from_file_location("a6xx_suballoc_trim", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


def fixtures():
    return {
        "header": (
            "void *\ntu_suballoc_bo_map(struct tu_suballoc_bo *bo);\n\n"
            "void\ntu_suballoc_bo_free(struct tu_suballocator *suballoc, "
            "struct tu_suballoc_bo *bo);\n"
        ),
        "allocator": (
            "void\ntu_suballoc_bo_free(struct tu_suballocator *suballoc, "
            "struct tu_suballoc_bo *bo)\n{\n   if (!bo->bo)\n      return;\n}\n"
        ),
        "pipeline": (
            "         if (!binding->array_size)\n            continue;\n"
            + PATCH.ALLOC_OLD
            + "\n\n"
            + "static void\ntu_append_executable(struct tu_pipeline *pipeline,\n"
            + "   tu_pipeline_builder_emit_state<CHIP>(builder, *pipeline);\n"
            + "   if (CHIP == A6XX) {\n"
            + "      tu6_emit_load_state(dev, &pipeline->base, layout);\n"
            + "   }\n\n"
            + "   tu_append_executable(&pipeline->base, v, nir_initial_disasm);\n"
        ),
        "shader": PATCH.SHADER_END_OLD + "\n",
    }


class A6xxPipelineSuballocTrimTests(unittest.TestCase):
    def test_applies_all_four_source_transforms(self):
        result = PATCH.apply_to_sources(fixtures())
        self.assertIn("tu_suballoc_bo_trim", result["header"])
        self.assertIn("tu_suballoc_bo_trim", result["allocator"])
        self.assertIn("tu_pipeline_trim_cs", result["pipeline"])
        self.assertIn("tu_suballoc_bo_trim(&dev->pipeline_suballoc, &shader->bo, used);",
                      result["shader"])
        self.assertIn("chip == A6XX", result["pipeline"])
        self.assertIn("set_layout->has_variable_descriptors", result["pipeline"])

    def test_preserves_a6xx_load_state_reservation(self):
        result = PATCH.apply_to_sources(fixtures())
        self.assertIn(
            "if (dev->physical_device->info->chip == A6XX &&\n"
            "          set_combined_state",
            result["pipeline"],
        )
        self.assertIn(
            "} else if (dev->physical_device->info->chip == A6XX) {",
            result["pipeline"],
        )

    def test_is_idempotent(self):
        once = PATCH.apply_to_sources(fixtures())
        self.assertEqual(once, PATCH.apply_to_sources(once))

    def test_rejects_missing_or_ambiguous_anchor(self):
        bad = fixtures()
        bad["header"] = "void unrelated(void);\n"
        with self.assertRaises(SystemExit):
            PATCH.apply_to_sources(bad)

        bad = fixtures()
        bad["pipeline"] += PATCH.ALLOC_OLD
        with self.assertRaises(SystemExit):
            PATCH.apply_to_sources(bad)


if __name__ == "__main__":
    unittest.main()
