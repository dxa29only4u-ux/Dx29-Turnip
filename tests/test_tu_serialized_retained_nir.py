import importlib.util
import unittest
from pathlib import Path

PATCH_PATH = (
    Path(__file__).resolve().parents[1]
    / "patches"
    / "tu_serialized_retained_nir.py"
)
SPEC = importlib.util.spec_from_file_location("tu_serialized_retained_nir", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PATCH)


def fixture():
    return (
        "struct tu_nir_shaders\n"
        "{\n"
        "   struct vk_pipeline_cache_object base;\n"
        "\n"
        "   /* This is optional, and is only filled out when a library pipeline is\n"
        "    * compiled with RETAIN_LINK_TIME_OPTIMIZATION_INFO.\n"
        "    */\n"
        "   nir_shader *nir[MESA_SHADER_STAGES];\n"
        "};\n"
        "\n"
        "struct tu_graphics_lib_shader {\n"
        "   struct {\n"
        "      nir_shader *nir;\n"
        "      struct tu_shader_key key;\n"
        "   } shader;\n"
        "};\n"
    )


class SerializedRetainedNirTests(unittest.TestCase):
    def test_adds_compact_serialized_nir_type_and_array(self):
        result = PATCH.apply_to_source(fixture())
        self.assertIn("struct tu_serialized_nir", result)
        self.assertIn("struct tu_serialized_nir nir[MESA_SHADER_STAGES];", result)
        self.assertIn("void *data;", result)
        self.assertIn("size_t size;", result)

    def test_converts_graphics_library_member(self):
        result = PATCH.apply_to_source(fixture())
        self.assertIn("struct tu_serialized_nir nir;", result)
        self.assertNotIn("nir_shader *nir;", result)
        self.assertNotIn("nir_shader *nir[", result)

    def test_is_idempotent(self):
        once = PATCH.apply_to_source(fixture())
        self.assertEqual(once, PATCH.apply_to_source(once))

    def test_rejects_missing_or_ambiguous_anchors(self):
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source("struct unrelated { int value; };\n")

        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(fixture() + fixture())

    def test_rejects_partial_marker_state(self):
        partial = fixture().replace(
            "nir_shader *nir[MESA_SHADER_STAGES];",
            "struct tu_serialized_nir nir[MESA_SHADER_STAGES];",
        )
        with self.assertRaises(SystemExit):
            PATCH.apply_to_source(partial)


if __name__ == "__main__":
    unittest.main()
