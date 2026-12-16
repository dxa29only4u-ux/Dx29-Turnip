import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt"
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack"
BASE_SERIES = [
    "patches/mr46926_d32s8_narrow.py",
    "patches/a6xx_profiled_imm_autotune.py",
    "patches/faux123_vertex_uniform_parallel.py",
    "patches/faux123_a6xx_small_loop_layout.py",
    "patches/a6xx_pipeline_suballoc_trim.py",
]
EXTRA_SERIES = [
    "patches/a6xx_depthonly_strip.py",
    "patches/a6xx_cs_bo_trim.py",
    "patches/dx29_kgsl_pwr_max.py",
]

spec = importlib.util.spec_from_file_location(
    "dx29_kgsl_pwr_max", ROOT / "patches" / "dx29_kgsl_pwr_max.py"
)
pwr_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pwr_module)

class CortexA76NoPreemptFPSDropStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")
        cls.docs = (ROOT / "docs" / "BUILD-PROFILES.md").read_text(encoding="utf-8")
        cls.patch_docs = (ROOT / "patches" / "README.md").read_text(encoding="utf-8")

    def test_three_experiments_are_applied_after_the_no_preempt_base(self):
        entries = [line.strip() for line in self.series.splitlines()
                   if line.strip() and not line.lstrip().startswith("#")]
        self.assertEqual(entries, BASE_SERIES + EXTRA_SERIES)

    def test_branch_keeps_the_existing_no_preempt_api29_profile(self):
        self.assertIn(BASE_BRANCH, self.docs)
        self.assertIn("refs/heads/" + BRANCH, self.package)
        self.assertIn("refs/heads/" + BRANCH, self.workflow)
        self.assertIn("turbo-a6xx-thinlto-cortex-a76-no-preempt-api29", self.workflow)

    def test_experiment_has_distinct_package_and_caveats(self):
        self.assertIn("FPSDrop-Stack-Experiment.zip", self.package)
        self.assertIn("PWR_MAX", self.package)
        self.assertIn("Runtime FPS/frame-pacing validation pending", self.package)
        self.assertIn("PWR_MAX may increase heat", self.patch_docs)
        self.assertIn("not a device-performance result", self.patch_docs)

    def test_pwr_max_transform_is_idempotent_and_source_checked(self):
        source = (
            "static int safe_ioctl(int fd, unsigned long request, void *arg) { return 0; }\n"
            "static int kgsl_submitqueue_new(struct tu_device *dev, struct tu_queue *queue)\n"
            "{\n"
            "   struct kgsl_drawctxt_create req = {\n"
            "      .flags = KGSL_CONTEXT_SAVE_GMEM |\n"
            "              KGSL_CONTEXT_NO_GMEM_ALLOC |\n"
            "              KGSL_CONTEXT_PREAMBLE,\n"
            "   };\n"
            "   queue->msm_queue_id = req.drawctxt_id;\n"
            "}\n"
        )
        patched = pwr_module.apply_to_source(source)
        self.assertIn("KGSL_CONTEXT_PWR_CONSTRAINT", patched)
        self.assertIn("KGSL_CONSTRAINT_PWR_MAX", patched)
        self.assertEqual(pwr_module.apply_to_source(patched), patched)

    def test_pwr_max_transform_fails_closed_on_missing_or_partial_source(self):
        with self.assertRaises(SystemExit):
            pwr_module.apply_to_source("no recognised KGSL queue creation anchors here")
        with self.assertRaises(SystemExit):
            pwr_module.apply_to_source("DX29 KGSL PWR_MAX queue constraint\n")

if __name__ == "__main__":
    unittest.main()
