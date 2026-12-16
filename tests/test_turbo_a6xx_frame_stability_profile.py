import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29"
BRANCH = "turbo/a6xx-cortex-a76-no-preempt-frame-stability"


class CortexA76FrameStabilityProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.build = (ROOT / "scripts" / "build_android.sh").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")

    def test_depth_only_patch_is_appended_to_no_preempt_base(self):
        entries = [
            line.strip()
            for line in self.series.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertEqual(entries, [
            "patches/mr46926_d32s8_narrow.py",
            "patches/a6xx_profiled_imm_autotune.py",
            "patches/faux123_vertex_uniform_parallel.py",
            "patches/faux123_a6xx_small_loop_layout.py",
            "patches/a6xx_pipeline_suballoc_trim.py",
            "patches/a6xx_depthonly_strip.py",
        ])
        self.assertNotIn("patches/a6xx_preempt_optimize.py", self.series)

    def test_same_api29_thinlto_and_cortex_a76_profile_is_kept(self):
        self.assertIn(f"|{PROFILE}) PROFILE_COMPILE_API=29", self.build)
        self.assertIn(f'"{PROFILE}"', self.build)
        self.assertIn("-mtune=cortex-a76", self.build)
        self.assertIn("-flto=thin", self.build)
        self.assertIn("[built-in options]", self.build)
        self.assertIn('ninja -C "$BUILD_DIR" -t commands', self.build)
        self.assertGreaterEqual(self.build.count(f'"{PROFILE}"'), 5)

    def test_package_has_clear_separate_artifact_and_patch_metadata(self):
        self.assertIn(PROFILE, self.package)
        self.assertIn("Dx29-Turnip-Cortex-A76-No-Preempt-Frame-Stability.zip", self.package)
        self.assertIn("A6xx Depth-Only Strip", self.package)
        self.assertIn("No GMEM bandwidth overrides", self.package)
        self.assertIn("Runtime validation pending", self.package)

    def test_workflow_maps_new_branch_and_supports_manual_profile(self):
        self.assertIn(f"- {PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{BRANCH}", self.workflow)
        self.assertIn(PROFILE, self.workflow)
        self.assertIn('"turbo/**"', self.workflow)


if __name__ == "__main__":
    unittest.main()
