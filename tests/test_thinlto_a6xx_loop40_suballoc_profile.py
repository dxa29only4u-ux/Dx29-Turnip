import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERIES = ROOT / "patches" / "series.txt"
LOOP40_PATCH = ROOT / "patches" / "faux123_a6xx_small_loop_layout.py"
LOOP48_PATCH = "patches/turbo_a6xx_loop_unroll_48.py"
SUBALLOC_PATCH = "patches/a6xx_pipeline_suballoc_trim.py"


class ThinLTOA6xxLoop40SuballocProfileTests(unittest.TestCase):
    def test_active_series_uses_loop40_and_suballoc_without_loop48(self):
        active = {
            line.strip()
            for line in SERIES.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertIn("patches/faux123_a6xx_small_loop_layout.py", active)
        self.assertIn(SUBALLOC_PATCH, active)
        self.assertNotIn(LOOP48_PATCH, active)

    def test_loop40_transform_sets_only_a6xx_aggressive_budget_40(self):
        source = LOOP40_PATCH.read_text(encoding="utf-8")
        self.assertIn(
            "compiler->nir_options.max_unroll_iterations_aggressive = 40;",
            source,
        )
        self.assertIn("if (compiler->gen == 6)", source)
        self.assertNotIn(
            "compiler->nir_options.max_unroll_iterations_aggressive = 48;",
            source,
        )


if __name__ == "__main__":
    unittest.main()
