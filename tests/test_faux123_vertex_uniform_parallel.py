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
            "static bool\n"
            "avoid_instr(const nir_instr *instr, const void *data)\n"
            "{\n"
            "   if (instr->type != nir_instr_type_intrinsic)\n"
            "      return false;\n"
            "   nir_intrinsic_instr *intrin = nir_instr_as_intrinsic(instr);\n"
            "   return intrin->intrinsic == nir_intrinsic_bindless_resource_ir3;\n"
            "}\n"
        )

    def test_excludes_only_vertex_alu_candidates(self):
        result = PATCH.apply_to_source(self.source)
        guard = "if (v->type == MESA_SHADER_VERTEX && instr->type == nir_instr_type_alu)"
        self.assertIn(guard, result)
        self.assertIn("return true;", result)
        self.assertIn("if (instr->type != nir_instr_type_intrinsic)", result)
        self.assertIn("nir_intrinsic_bindless_resource_ir3", result)
        self.assertEqual(result.count(PATCH.MARKER), 1)

    def test_only_inserts_guard_and_preserves_existing_callback(self):
        expected = self.source.replace(PATCH.ANCHOR, PATCH.REPLACEMENT, 1)
        result = PATCH.apply_to_source(self.source)
        self.assertEqual(result, expected)
        self.assertIn("nir_intrinsic_bindless_resource_ir3", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(self.source)
        twice = PATCH.apply_to_source(once)
        self.assertEqual(once, twice)

    def test_rejects_missing_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("static bool avoid_instr(void) {}")

    def test_rejects_ambiguous_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source + self.source)

    def test_rejects_partial_marker_state(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(PATCH.MARKER + "\n" + self.source)


if __name__ == "__main__":
    unittest.main()
