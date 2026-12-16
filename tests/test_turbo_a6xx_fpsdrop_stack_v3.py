import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v3"
V3_ADDITIONS = [
    "patches/ir3_array_to_ssa_phi_chain.py",
    "patches/tu_z_mutable_ubwc.patch",
    "patches/tu_z_mutable_ubwc_copy_format.patch",
]

class CortexA76NoPreemptFPSDropStackV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")
        cls.patch_docs = (ROOT / "patches" / "README.md").read_text(encoding="utf-8")

    def test_v3_patches_are_last_and_in_dependency_order(self):
        entries = [line.strip() for line in self.series.splitlines()
                   if line.strip() and not line.lstrip().startswith("#")]
        self.assertEqual(entries[-3:], V3_ADDITIONS)
        for path in V3_ADDITIONS:
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertGreater((ROOT / path).stat().st_size, 100, path)

    def test_pair_and_ir3_patch_contents_are_present(self):
        phi = (ROOT / V3_ADDITIONS[0]).read_text(encoding="utf-8")
        ubwc = (ROOT / V3_ADDITIONS[1]).read_text(encoding="utf-8")
        copy = (ROOT / V3_ADDITIONS[2]).read_text(encoding="utf-8")
        self.assertIn("while (reg && reg->instr->opc == OPC_META_PHI)", phi)
        self.assertIn("apply_to_source", phi)
        self.assertIn("already-resolved upstream implementation", phi)
        self.assertIn("TU_Z_MUTABLE", ubwc)
        self.assertIn("format_list_swap_differs", ubwc)
        self.assertIn("z_copy_state", copy)
        self.assertIn("copy_vk_format", copy)

    def test_branch_has_unique_zip_and_same_api29_no_preempt_profile(self):
        self.assertIn("refs/heads/" + BRANCH, self.package)
        self.assertIn("FPSDrop-Stack-v3-Experiment.zip", self.package)
        self.assertIn("refs/heads/" + BRANCH, self.workflow)
        self.assertIn("turbo-a6xx-thinlto-cortex-a76-no-preempt-api29", self.workflow)

    def test_docs_capture_risks_and_correctness_scope(self):
        self.assertIn("correctness/stability fix", self.patch_docs)
        self.assertIn("Z-Mutable UBWC copy-format tracking", self.patch_docs)
        self.assertIn("rendering or color corruption", self.patch_docs)

if __name__ == "__main__":
    unittest.main()
