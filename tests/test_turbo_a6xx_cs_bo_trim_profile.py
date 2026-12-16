import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29"
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim"
SERIALIZED_PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29"
SERIALIZED_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir"


class CortexA76DepthOnlyCSBOProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.build = (ROOT / "scripts" / "build_android.sh").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")
        cls.docs = (ROOT / "docs" / "BUILD-PROFILES.md").read_text(encoding="utf-8")

    def test_cs_bo_trim_is_applied_after_depthonly_strip(self):
        entries = [
            line.strip()
            for line in self.series.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertEqual(
            entries[-4:],
            [
                "patches/a6xx_depthonly_strip.py",
                "patches/a6xx_cs_bo_trim.py",
                "patches/tu_serialized_retained_nir.py",
                "patches/tu/0001-tu-keep-retained-lto-nir-serialized.patch",
            ],
        )

    def test_profile_keeps_api29_thinlto_and_cortex_a76_tuning(self):
        self.assertIn(PROFILE, self.build)
        self.assertIn(PROFILE, self.package)
        self.assertIn("-O3 -fno-plt -flto=thin -mtune=cortex-a76", self.build)
        self.assertIn("c_args = [", self.build)
        self.assertIn("cpp_args = [", self.build)
        self.assertIn("c_link_args = ['-fuse-ld=lld', '-flto=thin']", self.build)
        self.assertIn("cpp_link_args = ['-fuse-ld=lld', '-flto=thin']", self.build)
        self.assertIn("Verified Cortex-A76 tuning and ThinLTO on target compile commands.", self.build)

    def test_package_has_a_separate_experiment_name_and_scope(self):
        self.assertIn(PROFILE, self.package)
        self.assertIn("DepthOnly-Strip-CS-BO-Trim-Experiment.zip", self.package)
        self.assertIn("CS BO Trim", self.package)
        self.assertIn("four times that usage", self.package)
        self.assertIn(SERIALIZED_PROFILE, self.package)
        self.assertIn("Serialized-Retained-NIR-Experiment.zip", self.package)
        self.assertIn("Runtime validation pending", self.package)

    def test_workflow_maps_branch_and_manual_profile(self):
        self.assertIn(f"- {PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{BRANCH}", self.workflow)
        self.assertIn(PROFILE, self.workflow)
        self.assertIn('"turbo/**"', self.workflow)
        self.assertIn(f"- {SERIALIZED_PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{SERIALIZED_BRANCH}", self.workflow)

    def test_docs_explain_the_memory_retention_scope(self):
        self.assertIn(PROFILE, self.docs)
        self.assertIn(BRANCH, self.docs)
        self.assertIn("more than four times the safely measured usage", self.docs)
        self.assertIn("does not promise higher FPS", self.docs)


if __name__ == "__main__":
    unittest.main()
