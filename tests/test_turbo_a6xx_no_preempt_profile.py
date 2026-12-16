import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29"
BRANCH = "turbo/a6xx-thinlto-loop40-suballoc-cortex-a76-no-preempt"


class CortexA76NoPreemptProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = (ROOT / "patches" / "series.txt").read_text(encoding="utf-8")
        cls.build = (ROOT / "scripts" / "build_android.sh").read_text(encoding="utf-8")
        cls.package = (ROOT / "scripts" / "package_adrenotools.sh").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "manual-android.yml").read_text(encoding="utf-8")

    def test_preempt_default_patch_is_excluded_but_profiled_imm_remains(self):
        self.assertIn("patches/a6xx_profiled_imm_autotune.py", self.series)
        self.assertNotIn("patches/a6xx_preempt_optimize.py", self.series)

    def test_profile_uses_api29_and_cortex_a76_thinlto(self):
        self.assertIn(f"{PROFILE}|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29) PROFILE_COMPILE_API=29", self.build)
        self.assertIn(PROFILE, self.build)
        self.assertIn("turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29", self.build)
        self.assertIn("turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29", self.build)
        self.assertIn("-mtune=cortex-a76", self.build)
        self.assertIn("-flto=thin", self.build)
        self.assertIn("[built-in options]", self.build)
        self.assertIn('ninja -C "$BUILD_DIR" -t commands', self.build)
        self.assertIn("Verified Cortex-A76 tuning and ThinLTO on target compile commands.", self.build)

    def test_meson_cortex_a76_flags_and_compile_audit_apply_to_this_profile(self):
        profile_gate = (
            'if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" '
            '|| "$DX29_BUILD_PROFILE" == "' + PROFILE + '" '
            '|| "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then'
        )
        self.assertEqual(self.build.count(profile_gate), 4)
        self.assertIn("c_args = [", self.build)
        self.assertIn("cpp_args = [", self.build)
        self.assertIn("c_link_args = ['-fuse-ld=lld', '-flto=thin']", self.build)
        self.assertIn("cpp_link_args = ['-fuse-ld=lld', '-flto=thin']", self.build)

    def test_package_has_distinct_no_preempt_artifact(self):
        self.assertIn(PROFILE, self.package)
        self.assertIn("Cortex-A76-No-Preempt-Experiment.zip", self.package)
        self.assertIn("(No Preempt)", self.package)
        self.assertIn("omits Dx29's default PREEMPT_OPTIMIZE patch", self.package)
        self.assertIn("-mtune=cortex-a76", self.package)

    def test_workflow_supports_manual_and_push_builds(self):
        self.assertIn(f"- {PROFILE}", self.workflow)
        self.assertIn(f"refs/heads/{BRANCH}", self.workflow)
        self.assertIn(PROFILE, self.workflow)
        self.assertIn('"turbo/**"', self.workflow)


if __name__ == "__main__":
    unittest.main()
