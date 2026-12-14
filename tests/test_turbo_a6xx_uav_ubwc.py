import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = Path(__file__).resolve().parents[1] / "patches" / "turbo_a6xx_uav_ubwc.py"
SPEC = importlib.util.spec_from_file_location("turbo_a6xx_uav_ubwc", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


class A6xxStorageUbwcTests(unittest.TestCase):
    def setUp(self):
        self.source = (
            "   if (((usage | stencil_usage) & VK_IMAGE_USAGE_STORAGE_BIT) &&\n"
            "       !info->props.supports_uav_ubwc) {\n"
            "      return false;\n"
            "   }\n"
        )

    def test_enables_override_only_for_a6xx(self):
        result = PATCH.apply_to_source(self.source)
        self.assertIn("device->physical_device->info->chip == A6XX", result)
        self.assertIn("dx29_a6xx_uav_ubwc_enabled", result)
        self.assertIn("!info->props.supports_uav_ubwc && !dx29_allow_a6xx_uav_ubwc", result)

    def test_default_is_enabled_and_zero_disables(self):
        result = PATCH.apply_to_source(self.source)
        self.assertIn('getenv("TU_UAV_UBWC")', result)
        self.assertIn("return !env || atoi(env) != 0;", result)

    def test_preserves_standard_storage_image_guard(self):
        result = PATCH.apply_to_source(self.source)
        self.assertIn("VK_IMAGE_USAGE_STORAGE_BIT", result)
        self.assertIn("!info->props.supports_uav_ubwc", result)
        self.assertIn("return false;", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(self.source)
        twice = PATCH.apply_to_source(once)
        self.assertEqual(once, twice)

    def test_rejects_missing_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("bool ubwc_possible() { return true; }")

    def test_rejects_ambiguous_anchor(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(self.source + self.source)

    def test_rejects_partial_marker_state(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(PATCH.MARKER + "\n" + self.source)


if __name__ == "__main__":
    unittest.main()
