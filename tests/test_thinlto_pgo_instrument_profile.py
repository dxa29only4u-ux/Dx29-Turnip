import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = (ROOT / "scripts/build_android.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package_adrenotools.sh").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github/workflows/manual-android.yml").read_text(encoding="utf-8")
SERIES = (ROOT / "patches/series.txt").read_text(encoding="utf-8")

class ThinLTOPGOInstrumentProfileTests(unittest.TestCase):
    def test_instrumentation_keeps_thinlto_and_loop40_base(self):
        self.assertIn("turbo-a6xx-thinlto-pgo-generate-api29", BUILD)
        self.assertIn("-flto=thin -fprofile-generate=/storage/emulated/0/Android/data/com.naruto.storm4evo/files/dx29-pgo", BUILD)
        self.assertIn("-O3', '-fno-plt', '-flto=thin', '-fprofile-generate=/storage/emulated/0/Android/data/com.naruto.storm4evo/files/dx29-pgo', '-fprofile-continuous'", BUILD)
        self.assertIn("[built-in options]", BUILD)
        self.assertIn("c_link_args =", BUILD)
        self.assertIn("cpp_link_args =", BUILD)
        self.assertIn("NINJA_COMMANDS", BUILD)
        self.assertIn("PGO driver link command audit: passed", BUILD)
        self.assertIn("patches/faux123_a6xx_small_loop_layout.py", SERIES)
        self.assertIn("patches/a6xx_pipeline_suballoc_trim.py", SERIES)
        self.assertNotIn("patches/turbo_a6xx_loop_unroll_48.py", SERIES)

    def test_workflow_routes_experiment_branch_to_pgo_profile(self):
        self.assertIn("turbo/a6xx-thinlto-loop40-suballoc-pgo-instrument", WORKFLOW)
        self.assertIn("turbo-a6xx-thinlto-pgo-generate-api29", WORKFLOW)

    def test_package_is_marked_as_instrumentation_not_performance(self):
        self.assertIn("PGO Instrumentation", PACKAGE)
        self.assertIn("fprofile-generate", PACKAGE)
        self.assertIn("fprofile-continuous", PACKAGE)
        self.assertIn("-fprofile-continuous", (ROOT / "docs/PGO-COLLECTION.md").read_text(encoding="utf-8"))
        self.assertIn("not a performance build", PACKAGE)


if __name__ == "__main__":
    unittest.main()