import importlib.util
from pathlib import Path
import unittest

PATCH_PATH = Path(__file__).resolve().parents[1] / "patches" / "faux123_vertex_uniform_parallel.py"
SPEC = importlib.util.spec_from_file_location("turbo_uniform_patch", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


class VertexUniformPatchTests(unittest.TestCase):
    def setUp(self):
        self.source = (
            "void test(void)\n{\n"
            + PATCH.ANCHOR
            + "\n}\n"
        )

    def test_adds_vertex_stage_gate(self):
        result = PATCH.apply_to_source(self.source)
        self.assertIn("s->info.stage != MESA_SHADER_VERTEX", result)
        self.assertIn("ir3_nir_opt_preamble", result)
        self.assertEqual(result.count(PATCH.MARKER), 1)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(self.source)
        twice = PATCH.apply_to_source(once)
        self.assertEqual(once, twice)

    def test_rejects_missing_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("void test(void) {}")

    def test_rejects_ambiguous_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source + self.source)

    def test_rejects_partial_marker_state(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(PATCH.MARKER + "\n" + self.source)


if __name__ == "__main__":
    unittest.main()
