import unittest

from patches.a6xx_zero_work_draw_fastpath import FUNCTIONS, apply_to_source


def make_source():
    chunks = []
    for name, signature, _condition in FUNCTIONS:
        chunks.append(
            f"template <chip CHIP>\n"
            f"void {signature} commandBuffer)\n"
            f"{{\n"
            f"   existing_draw_work();\n"
            f"}}\n"
            f"TU_GENX({name});\n"
        )
    return "\n".join(chunks)


class A6xxZeroWorkDrawFastPathTests(unittest.TestCase):
    def test_adds_all_a6xx_guards_before_existing_work(self):
        patched = apply_to_source(make_source())
        self.assertEqual(patched.count("DX29 A6xx zero-work draw fast path:"), 8)
        for name, signature, condition in FUNCTIONS:
            marker = f"/* DX29 A6xx zero-work draw fast path: {name}. */"
            guard = f"if (CHIP == A6XX && ({condition}))"
            start = patched.index(signature)
            end = patched.index("\nTU_GENX(", start)
            region = patched[start:end]
            self.assertEqual(region.count(marker), 1)
            self.assertEqual(region.count(guard), 1)
            self.assertLess(
                region.index(marker),
                region.index("existing_draw_work();"),
            )

    def test_is_idempotent(self):
        patched = apply_to_source(make_source())
        self.assertEqual(apply_to_source(patched), patched)

    def test_fails_closed_when_function_signature_is_missing(self):
        source = make_source().replace(
            "tu_CmdDrawIndexed(VkCommandBuffer", "missing_indexed_draw("
        )
        with self.assertRaises(SystemExit):
            apply_to_source(source)

    def test_fails_closed_on_duplicate_signature(self):
        source = make_source() + "\nvoid tu_CmdDraw(VkCommandBuffer duplicate) {}\n"
        with self.assertRaises(SystemExit):
            apply_to_source(source)


if __name__ == "__main__":
    unittest.main()
