import importlib.util
from pathlib import Path
import unittest

PATCH_PATH = Path(__file__).resolve().parents[1] / "patches" / "faux123_a6xx_small_loop_layout.py"
SPEC = importlib.util.spec_from_file_location("a6xx_loop_patch", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


class A6xxSmallLoopPatchTests(unittest.TestCase):
    def setUp(self):
        self.source = (
            "if (compiler->gen >= 6) {\n"
            "      compiler->nir_options.force_indirect_unrolling = nir_var_all,\n"
            "      compiler->nir_options.lower_device_index_to_zero = true;\n"
            "   }\n"
        )
        self.options = (
            "unsigned max_unroll_iterations;\n"
            "unsigned max_unroll_iterations_aggressive;\n"
        )

    def test_adds_guarded_aggressive_budget(self):
        result = PATCH.apply_to_source(self.source, self.options)
        self.assertIn("if (compiler->gen == 6)", result)
        self.assertIn(
            "compiler->nir_options.max_unroll_iterations_aggressive = 40;",
            result,
        )
        self.assertEqual(result.count(PATCH.MARKER), 1)

    def test_preserves_normal_loop_budget_and_existing_options(self):
        result = PATCH.apply_to_source(self.source, self.options)
        self.assertIn("compiler->nir_options.force_indirect_unrolling", result)
        self.assertIn("compiler->nir_options.lower_device_index_to_zero", result)
        self.assertNotIn("max_unroll_iterations = 40", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(self.source, self.options)
        twice = PATCH.apply_to_source(once, self.options)
        self.assertEqual(once, twice)

    def test_rejects_missing_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("if (compiler->gen >= 6) {}", self.options)

    def test_rejects_ambiguous_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source + self.source, self.options)

    def test_rejects_missing_nir_option(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source, "unsigned max_unroll_iterations;")

    def test_rejects_partial_marker_state(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(
                PATCH.MARKER + "\n" + self.source, self.options
            )


if __name__ == "__main__":
    unittest.main()
