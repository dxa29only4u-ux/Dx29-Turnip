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
            "static float\n"
            "instr_cost(nir_instr *instr, const void *data)\n"
            "{\n"
            "   /* We'll assume wave64 here for simplicity and assume normal cat1-cat3 ops\n"
            "    * take 1 (normalized) cycle.\n"
            "    */\n"
            "   switch (instr->type) {\n"
            "   case nir_instr_type_alu:\n"
            "      return 1;\n"
            "   default:\n"
            "      return 0;\n"
            "   }\n"
            "}\n"
        )

    def test_adds_vertex_alu_only_gate(self):
        result = PATCH.apply_to_source(self.source)
        self.assertIn(
            "if (v->type == MESA_SHADER_VERTEX && instr->type == nir_instr_type_alu)",
            result,
        )
        self.assertIn("return 0;", result)
        self.assertIn("switch (instr->type)", result)
        self.assertIn("case nir_instr_type_alu:", result)
        self.assertEqual(result.count(PATCH.MARKER), 1)

    def test_only_inserts_gate_and_preserves_existing_cost_model(self):
        expected = self.source.replace(PATCH.ANCHOR, PATCH.REPLACEMENT, 1)
        result = PATCH.apply_to_source(self.source)
        self.assertEqual(result, expected)
        self.assertIn("/* We'll assume wave64", result)
        self.assertIn("default:", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(self.source)
        twice = PATCH.apply_to_source(once)
        self.assertEqual(once, twice)

    def test_rejects_missing_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("static float instr_cost(void) {}")

    def test_rejects_ambiguous_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source + self.source)

    def test_rejects_partial_marker_state(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(PATCH.MARKER + "\n" + self.source)


if __name__ == "__main__":
    unittest.main()
