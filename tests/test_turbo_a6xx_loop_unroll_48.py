import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = Path(__file__).resolve().parents[1] / "patches" / "turbo_a6xx_loop_unroll_48.py"
SPEC = importlib.util.spec_from_file_location("a6xx_loop48_patch", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


class A6xxLoop48Tests(unittest.TestCase):
    def setUp(self):
        self.source = (
            "if (compiler->gen >= 6) {\n"
            "      /* DX29 Turbo: A6xx flattenable-loop layout experiment. */\n"
            "      if (compiler->gen == 6)\n"
            "         compiler->nir_options.max_unroll_iterations_aggressive = 40;\n"
            "      compiler->nir_options.force_indirect_unrolling = nir_var_all,\n"
            "   }\n"
        )

    def test_changes_only_aggressive_budget(self):
        result = PATCH.apply_to_source(self.source)
        self.assertIn("max_unroll_iterations_aggressive = 48;", result)
        self.assertIn("compiler->nir_options.force_indirect_unrolling", result)
        self.assertNotIn("max_unroll_iterations_aggressive = 40;", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(self.source)
        self.assertEqual(once, PATCH.apply_to_source(once))

    def test_rejects_missing_marker(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("int main(void) { return 0; }")

    def test_rejects_ambiguous_old_assignment(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source + self.source)


if __name__ == "__main__":
    unittest.main()
