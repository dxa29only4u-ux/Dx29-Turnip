import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = (
    Path(__file__).resolve().parents[1]
    / "patches"
    / "a6xx_gmem_bandwidth_10.py"
)
SPEC = importlib.util.spec_from_file_location("a6xx_gmem_bandwidth_10", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


def fixture():
    return (
        "void choose_render_mode()\n"
        "{\n"
        "         gmem_bandwidth = (gmem_bandwidth * 11 + total_draw_call_bandwidth) / 10;\n"
        "}\n"
    )


class A6xxGmemBandwidth10Tests(unittest.TestCase):
    def test_changes_only_the_gmem_estimator_multiplier(self):
        result = PATCH.apply_to_source(fixture())
        self.assertEqual(result.count(PATCH.NEW), 1)
        self.assertEqual(result.count(PATCH.OLD), 0)
        self.assertEqual(result.count(PATCH.MARKER), 1)
        self.assertIn("sysmem_bandwidth", fixture())
        self.assertIn("total_draw_call_bandwidth", result)

    def test_does_not_force_a_render_mode_or_change_profiled_imm(self):
        result = PATCH.apply_to_source(fixture())
        self.assertNotIn("PREFER_GMEM", result)
        self.assertNotIn("PREFER_SYSMEM", result)
        self.assertNotIn("PROFILED_IMM", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(fixture())
        self.assertEqual(once, PATCH.apply_to_source(once))

    def test_rejects_missing_or_ambiguous_anchors(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("void unrelated(void);\n")

        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(fixture() + fixture())

    def test_rejects_partial_marker_state(self):
        partial = "/* " + PATCH.MARKER + " */\n" + fixture()
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(partial)


if __name__ == "__main__":
    unittest.main()
