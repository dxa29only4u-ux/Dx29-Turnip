import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = (
    Path(__file__).resolve().parents[1]
    / "patches"
    / "a6xx_depthonly_strip.py"
)
SPEC = importlib.util.spec_from_file_location("a6xx_depthonly_strip", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


def fixture():
    return (
        "VkResult\ntu_compile_shaders(struct tu_device *device)\n{\n"
        "   tu_link_shaders(device, nir, MESA_SHADER_STAGES);\n"
        "}\n"
    )


class A6xxDepthOnlyStripTests(unittest.TestCase):
    def test_inserts_helper_and_call_once(self):
        result = PATCH.apply_to_source(fixture())
        self.assertEqual(result.count(PATCH.MARKER), 1)
        self.assertEqual(result.count(PATCH.CALL_INSERTION.strip()), 1)
        self.assertLess(result.index(PATCH.HELPER), result.index(PATCH.FUNCTION_ANCHOR))
        self.assertLess(result.index(PATCH.CALL_INSERTION), result.index(PATCH.LINK_ANCHOR))

    def test_is_a6xx_only_and_skips_unsafe_pipeline_types(self):
        helper = PATCH.HELPER
        self.assertIn("device->physical_device->info->chip != A6XX", helper)
        self.assertIn("VK_PIPELINE_CREATE_2_LIBRARY_BIT_KHR", helper)
        self.assertIn("nir[MESA_SHADER_FRAGMENT]", helper)
        self.assertIn("last->xfb_info", helper)

    def test_preserves_fixed_function_and_system_outputs(self):
        helper = PATCH.HELPER
        for slot in (
            "VARYING_SLOT_POS",
            "VARYING_SLOT_PSIZ",
            "VARYING_SLOT_CLIP_DIST0",
            "VARYING_SLOT_CLIP_DIST1",
            "VARYING_SLOT_CULL_DIST0",
            "VARYING_SLOT_CULL_DIST1",
            "VARYING_SLOT_LAYER",
            "VARYING_SLOT_VIEWPORT",
            "VARYING_SLOT_PRIMITIVE_SHADING_RATE",
            "VARYING_SLOT_CLIP_VERTEX",
            "VARYING_SLOT_VIEW_INDEX",
        ):
            with self.subTest(slot=slot):
                self.assertIn(slot, helper)

    def test_runs_dce_and_dead_control_flow_after_removal(self):
        helper = PATCH.HELPER
        self.assertIn("nir_shader_intrinsics_pass", helper)
        self.assertIn("nir_opt_dce", helper)
        self.assertIn("nir_opt_dead_cf", helper)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(fixture())
        self.assertEqual(once, PATCH.apply_to_source(once))

    def test_rejects_missing_or_ambiguous_anchors(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("void unrelated(void);\n")

        ambiguous = fixture() + "   tu_link_shaders(device, nir, MESA_SHADER_STAGES);\n"
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(ambiguous)

    def test_rejects_partial_marker_state(self):
        partial = "/* " + PATCH.MARKER + " */\n" + fixture()
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(partial)


if __name__ == "__main__":
    unittest.main()
