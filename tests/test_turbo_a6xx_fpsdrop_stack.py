import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt"
V1_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack"
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v2"
V3_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v3-phi-chain"
V4_BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt-fpsdrop-stack-v4-zmutable-memavailable"
MEM_PATCH = "patches/tu_kgsl_memavailable_cache.patch"
Z_PATCH = "patches/tu_z_mutable_ubwc.patch"
BASE_SERIES = [
    "patches/mr46926_d32s8_narrow.py",
    "patches/a6xx_profiled_imm_autotune.py",
    "patches/faux123_vertex_uniform_parallel.py",
    "patches/faux123_a6xx_small_loop_layout.py",
    "patches/a6xx_pipeline_suballoc_trim.py",
]
V1_SERIES = [
    "patches/a6xx_depthonly_strip.py",
    "patches/a6xx_cs_bo_trim.py",
    "patches/dx29_kgsl_pwr_max.py",
]
V2_SERIES = [
    "patches/ir3_assume_speculatable_loads.patch",
    "patches/tu_skip_host_coherent_cache_sync.patch",
    "patches/tu_serialized_retained_nir.py",
    "patches/tu/0001-tu-keep-retained-lto-nir-serialized.patch",
]

class CortexA76NoPreemptFPSDropStackV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")
        cls.docs = (ROOT / "docs" / "BUILD-PROFILES.md").read_text(encoding="utf-8")
        cls.patch_docs = (ROOT / "patches" / "README.md").read_text(encoding="utf-8")
        cls.apply_script = (ROOT / "scripts" / "apply_patches.sh").read_text(encoding="utf-8")

    def test_v3_keeps_v2_stack_and_does_not_duplicate_mesa_phi_chain_fix(self):
        entries = [line.strip() for line in self.series.splitlines()
                   if line.strip() and not line.lstrip().startswith("#")]
        expected = BASE_SERIES + V1_SERIES + V2_SERIES
        self.assertEqual(entries[:len(expected)], expected)
        self.assertEqual(entries[len(expected):], [MEM_PATCH, Z_PATCH])
        self.assertNotIn("patches/ir3_array_to_ssa_resolve_trivial_phi_chains.patch", entries)
        self.assertIn("lookup_value()", self.patch_docs)
        self.assertIn("IR3 trivial phi-chain fix is already present", self.apply_script)

    def test_v2_uses_same_no_preempt_api29_profile_and_unique_artifact(self):
        self.assertIn(BASE_BRANCH, self.docs)
        self.assertIn(V1_BRANCH, self.docs)
        self.assertIn("refs/heads/" + BRANCH, self.package)
        self.assertIn("FPSDrop-Stack-v2-Experiment.zip", self.package)
        self.assertIn("refs/heads/" + BRANCH, self.workflow)
        self.assertIn("turbo-a6xx-thinlto-cortex-a76-no-preempt-api29", self.workflow)
        self.assertIn("refs/heads/" + V3_BRANCH, self.package)
        self.assertIn("FPSDrop-Stack-v3-Phi-Chain-Experiment.zip", self.package)
        self.assertIn("refs/heads/" + V3_BRANCH, self.workflow)

    def test_v4_keeps_z_mutable_and_memavailable_but_excludes_threaded_submit(self):
        entries = [line.strip() for line in self.series.splitlines()
                   if line.strip() and not line.lstrip().startswith("#")]
        expected = BASE_SERIES + V1_SERIES + V2_SERIES + [MEM_PATCH, Z_PATCH]
        self.assertEqual(entries, expected)
        self.assertNotIn("patches/tu_kgsl_threaded_submit.patch", entries)
        self.assertIn("refs/heads/" + V4_BRANCH, self.package)
        self.assertIn("FPSDrop-Stack-v4-ZMutable-MemAvailable-Experiment.zip", self.package)
        self.assertIn("refs/heads/" + V4_BRANCH, self.workflow)
        self.assertIn("IR3 trivial phi-chain fix is already present", self.apply_script)
        mem = (ROOT / MEM_PATCH).read_text(encoding="utf-8")
        zmutable = (ROOT / Z_PATCH).read_text(encoding="utf-8")
        self.assertIn("mem_available_at", mem)
        self.assertIn("100000000ull", mem)
        self.assertIn("TU_Z_MUTABLE", zmutable)

    def test_patch_rationales_and_safety_notes_are_documented(self):
        self.assertIn("TU_DEBUG=strictspec", self.docs)
        self.assertIn("HOST_COHERENT", self.docs)
        self.assertIn("Serialized Retained NIR", self.docs)
        self.assertIn("correctness and stability testing is mandatory", self.patch_docs)
        self.assertIn("pipeline-link overhead", self.patch_docs)
        self.assertIn("already present in the pinned Mesa commit", self.docs)

    def test_all_three_upstream_patch_files_are_present_and_nonempty(self):
        for path in V2_SERIES:
            file_path = ROOT / path
            self.assertTrue(file_path.is_file(), path)
            self.assertGreater(file_path.stat().st_size, 100, path)
        spec = (ROOT / V2_SERIES[0]).read_text(encoding="utf-8")
        coherent = (ROOT / V2_SERIES[1]).read_text(encoding="utf-8")
        nir_script = (ROOT / V2_SERIES[2]).read_text(encoding="utf-8")
        nir_patch = (ROOT / V2_SERIES[3]).read_text(encoding="utf-8")
        self.assertIn("assume_speculatable", spec)
        self.assertIn("cached_non_coherent", coherent)
        self.assertIn("struct tu_serialized_nir", nir_script)
        self.assertIn("DX29 retained NIR serialized storage", nir_script)
        self.assertIn("tu_serialized_nir", nir_patch)

if __name__ == "__main__":
    unittest.main()
