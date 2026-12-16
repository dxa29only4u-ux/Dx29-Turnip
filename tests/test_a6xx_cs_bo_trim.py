import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = (
    Path(__file__).resolve().parents[1]
    / "patches"
    / "a6xx_cs_bo_trim.py"
)
SPEC = importlib.util.spec_from_file_location("a6xx_cs_bo_trim", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


def fixtures():
    source = (
        '#include "tu_cs.h"\n'
        '#include "tu_device.h"\n'
        '#include "tu_rmv.h"\n'
        '#include "tu_suballoc.h"\n'
        "\n"
        "void tu_cs_init(struct tu_cs *cs, struct tu_device *device, "
        "enum tu_cs_mode mode, uint32_t initial_size)\n"
        "{\n"
        "   cs->device = device;\n"
        "   cs->mode = mode;\n"
        "   cs->next_bo_size = initial_size;\n"
        "}\n"
        "\n"
        "void tu_cs_reset(struct tu_cs *cs)\n"
        "{\n"
        "   if (cs->mode == TU_CS_MODE_EXTERNAL) {\n"
        "      return;\n"
        "   }\n"
        + PATCH.RESET_LOOP_ANCHOR
        + "   for (uint32_t i = 0; i + 1 < cs->read_write.bo_count; ++i) {\n"
        "      TU_RMV(resource_destroy, cs->device, cs->read_write.bos[i]);\n"
        "      tu_bo_finish(cs->device, cs->read_write.bos[i]);\n"
        "   }\n"
        "   assert(!cs->writeable);\n"
        + PATCH.RESET_OLD
        + "   if (cs->read_write.bo_count) {\n"
        "      cs->read_write.bos[0] = cs->read_write.bos[cs->read_write.bo_count - 1];\n"
        "   }\n"
        "}\n"
    )
    header = (
        "struct tu_cs {\n"
        "   bool writeable;\n"
        "   uint32_t next_bo_size;\n"
        "};\n"
    )
    return {"source": source, "header": header}


class A6xxCommandStreamBOTrimTests(unittest.TestCase):
    def test_adds_initial_size_tracking_to_header_and_init(self):
        result = PATCH.apply_to_sources(fixtures())
        self.assertIn(PATCH.HEADER_NEW, result["header"])
        self.assertIn(PATCH.INIT_NEW, result["source"])
        self.assertIn(PATCH.INCLUDE, result["source"])

    def test_measures_usage_only_when_safe(self):
        result = PATCH.apply_to_sources(fixtures())
        source = result["source"]
        self.assertIn("cs->read_only.bo_count && !cs->read_write.bo_count", source)
        self.assertIn(
            "cs->start == cs->read_only.bos[cs->read_only.bo_count - 1]->map",
            source,
        )
        self.assertIn("used = cs->cur - cs->start;", source)
        self.assertIn("used = UINT32_MAX;", source)

    def test_releases_only_oversized_retained_bos(self):
        result = PATCH.apply_to_sources(fixtures())
        source = result["source"]
        self.assertIn("last_size > cs->initial_size", source)
        self.assertIn("last_size / 4 > used", source)
        self.assertIn("tu_bo_finish(cs->device, last);", source)
        self.assertIn("cs->read_only.bo_count = 0;", source)
        self.assertIn("cs->end = NULL;", source)

    def test_resets_next_bo_size_from_recent_usage(self):
        result = PATCH.apply_to_sources(fixtures())
        self.assertIn(
            "MAX2(cs->initial_size, util_next_power_of_two(MAX2(used, 1) * 2))",
            result["source"],
        )
        self.assertIn("cs->read_only.bos[0] = last;", result["source"])
        self.assertIn("cs->read_only.bo_count = 1;", result["source"])

    def test_is_idempotent(self):
        once = PATCH.apply_to_sources(fixtures())
        self.assertEqual(once, PATCH.apply_to_sources(once))

    def test_rejects_missing_or_ambiguous_anchors(self):
        bad = fixtures()
        bad["header"] = "struct tu_cs { uint32_t unrelated; };\n"
        with self.assertRaises(SystemExit):
            PATCH.apply_to_sources(bad)

        bad = fixtures()
        bad["source"] += PATCH.INIT_OLD
        with self.assertRaises(SystemExit):
            PATCH.apply_to_sources(bad)

    def test_rejects_partial_marker_state(self):
        bad = fixtures()
        bad["source"] = bad["source"].replace(
            PATCH.INIT_OLD, PATCH.INIT_NEW, 1
        )
        with self.assertRaises(SystemExit):
            PATCH.apply_to_sources(bad)


if __name__ == "__main__":
    unittest.main()
