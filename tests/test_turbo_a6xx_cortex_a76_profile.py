import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_android.sh"


class CortexA76BuildProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")

    def test_profile_uses_android_api_29(self):
        self.assertIn(
            "turbo-a6xx-thinlto-cortex-a76-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29|turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29) PROFILE_COMPILE_API=29",
            self.source,
        )

    def test_profile_keeps_thinlto_and_adds_only_mtune(self):
        self.assertIn(
            'if [[ "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-api29" || "$DX29_BUILD_PROFILE" == "turbo-a6xx-thinlto-cortex-a76-no-preempt-depthonly-strip-cs-bo-trim-serialized-nir-api29" ]]; then',
            self.source,
        )
        self.assertIn('export CFLAGS="$CFLAGS -mtune=cortex-a76"', self.source)
        self.assertIn('export CXXFLAGS="$CXXFLAGS -mtune=cortex-a76"', self.source)
        self.assertIn("-O3 -fno-plt -flto=thin -mtune=cortex-a76", self.source)
        self.assertIn("LDFLAGS additions: -flto=thin", self.source)

    def test_build_audits_meson_actual_compile_commands(self):
        self.assertIn('ninja -C "$BUILD_DIR" -t commands', self.source)
        self.assertIn(
            "Verified Cortex-A76 tuning and ThinLTO on target compile commands.",
            self.source,
        )

    def test_profile_does_not_raise_the_instruction_set_target(self):
        self.assertNotIn("-mcpu=cortex-a76", self.source)
        self.assertNotIn("-march=armv8.2-a", self.source)


if __name__ == "__main__":
    unittest.main()
