import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29"
DEPTHONLY_PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29"
CS_BO_PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29"
CS_BO_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim"
SERIALIZED_PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29"
SERIALIZED_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir"
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip"


class CortexA76DepthOnlyProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.build = (ROOT / "scripts" / "build_android.sh").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")

    def test_depthonly_patch_is_last_and_isolated_in_series(self):
        entries = [
            line.strip()
            for line in self.series.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertEqual(entries[-4:], [
            "patches/a6xx_depthonly_strip.py",
            "patches/a6xx_cs_bo_trim.py",
            "patches/tu_serialized_retained_nir.py",
            "patches/tu/0001-tu-keep-retained-lto-nir-serialized.patch",
        ])
        self.assertEqual(entries[:-4], [
            "patches/mr46926_d32s8_narrow.py",
            "patches/a6xx_profiled_imm_autotune.py",
            "patches/faux123_vertex_uniform_parallel.py",
            "patches/faux123_a6xx_small_loop_layout.py",
            "patches/a6xx_pipeline_suballoc_trim.py",
        ])

    def test_profile_uses_api29_and_retains_cortex_a76_thinlto(self):
        self.assertIn(f"{PROFILE}|{DEPTHONLY_PROFILE}|{CS_BO_PROFILE}|{SERIALIZED_PROFILE}) PROFILE_COMPILE_API=29", self.build)
        self.assertGreaterEqual(self.build.count(DEPTHONLY_PROFILE), 6)
        self.assertIn("-mtune=cortex-a76", self.build)
        self.assertIn("-flto=thin", self.build)
        self.assertIn("[built-in options]", self.build)

    def test_package_has_a_distinct_depthonly_artifact(self):
        self.assertIn(DEPTHONLY_PROFILE, self.package)
        self.assertIn("No-Preempt-DepthOnly-Strip-Experiment.zip", self.package)
        self.assertIn("A6xx Depth-Only Strip", self.package)
        self.assertIn("runtime validation pending", self.package)
        self.assertIn(CS_BO_PROFILE, self.package)
        self.assertIn("DepthOnly-Strip-CS-BO-Trim-Experiment.zip", self.package)
        self.assertIn(SERIALIZED_PROFILE, self.package)
        self.assertIn("DepthOnly-Strip-CS-BO-Trim-Serialized-Retained-NIR-Experiment.zip", self.package)

    def test_workflow_maps_the_branch_to_the_new_profile(self):
        self.assertIn(f"- {DEPTHONLY_PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{BRANCH}", self.workflow)
        self.assertIn(DEPTHONLY_PROFILE, self.workflow)
        self.assertIn(f"- {CS_BO_PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{CS_BO_BRANCH}", self.workflow)
        self.assertIn(f"- {SERIALIZED_PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{SERIALIZED_BRANCH}", self.workflow)


if __name__ == "__main__":
    unittest.main()
