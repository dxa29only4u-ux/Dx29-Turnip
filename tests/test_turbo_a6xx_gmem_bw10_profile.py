import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-gmem-bw10-api29"
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-gmem-bw10"


class CortexA76GmemBW10ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.build = (ROOT / "scripts" / "build_android.sh").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")
        cls.docs = (ROOT / "docs" / "BUILD-PROFILES.md").read_text(encoding="utf-8")

    def test_gmem_bw10_is_last_patch_on_top_of_selected_base(self):
        entries = [
            line.strip()
            for line in self.series.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertEqual(entries[-3:], [
            "patches/a6xx_depthonly_strip.py",
            "patches/a6xx_cs_bo_trim.py",
            "patches/a6xx_gmem_bandwidth_10.py",
        ])
        self.assertEqual(entries[:-3], [
            "patches/mr46926_d32s8_narrow.py",
            "patches/a6xx_profiled_imm_autotune.py",
            "patches/faux123_vertex_uniform_parallel.py",
            "patches/faux123_a6xx_small_loop_layout.py",
            "patches/a6xx_pipeline_suballoc_trim.py",
        ])

    def test_profile_keeps_api29_thinlto_and_cortex_a76(self):
        self.assertIn(PROFILE, self.build)
        self.assertIn("-O3 -fno-plt -flto=thin -mtune=cortex-a76", self.build)
        self.assertIn("c_args = [", self.build)
        self.assertIn("cpp_args = [", self.build)
        self.assertIn("c_link_args = ['-fuse-ld=lld', '-flto=thin']", self.build)
        self.assertIn("cpp_link_args = ['-fuse-ld=lld', '-flto=thin']", self.build)
        self.assertIn("Verified Cortex-A76 tuning and ThinLTO on target compile commands.", self.build)

    def test_package_labels_only_the_gmem_bw10_candidate(self):
        self.assertIn(PROFILE, self.package)
        self.assertIn("DepthOnly-Strip-CS-BO-Trim-GMEM-BW10-Experiment.zip", self.package)
        self.assertIn("gmem_bandwidth * 11", self.package)
        self.assertIn("gmem_bandwidth * 10", self.package)
        self.assertIn("does not force GMEM or SYSMEM", self.package)
        self.assertIn("Runtime validation pending", self.package)

    def test_workflow_supports_push_and_manual_builds(self):
        self.assertIn(f"- {PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{BRANCH}", self.workflow)
        self.assertIn('"turbo/**"', self.workflow)

    def test_docs_explain_estimator_scope_and_uncertainty(self):
        self.assertIn(PROFILE, self.docs)
        self.assertIn(BRANCH, self.docs)
        self.assertIn("shared by Turnip GPU generations", self.docs)
        self.assertIn("does not force GMEM or SYSMEM", self.docs)
        self.assertIn("A/B experiment", self.docs)


if __name__ == "__main__":
    unittest.main()
