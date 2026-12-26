import unittest

from bindings import descriptor, link


class PInvoke(unittest.TestCase):
    def test_exact_managed_decl(self):
        text = "\t[PreserveSig]\n\tprivate unsafe static extern Mode Plan(char* n, UIntPtr length);\n"
        decl = "private static extern Game.Mode Plan(char* n, UIntPtr length) { }"
        result = link(text, decl, "Game", "granny_example_v1")
        self.assertIn('EntryPoint = "granny_example_v1"', result)
        self.assertIn("char* n, UIntPtr length", result)
        self.assertIsNone(
            link(text, decl.replace("UIntPtr", "int"), "Game", "granny_example_v1")
        )
        self.assertIsNone(link(text * 2, decl, "Game", "granny_example_v1"))

    def test_length_delimited_descriptor(self):
        body = "puStack_38 = &UNK_180001000; uStack_30 = 0x11; puStack_28 = &UNK_180001050; uStack_20 = 0x10; FUN_1801f6bd0(&puStack_38);"
        data = {
            0x1000: "granny_seed_graph".encode("utf-16-le"),
            0x1050: b"granny_sample_v1longer",
        }

        def check(body, refs):
            return descriptor(
                body, lambda a, n: data[a][:n], refs, 0x180000000, {b"granny_sample_v1"}
            )

        self.assertEqual(check(body, set(data)), ("granny_sample_v1", 0x1000, 0x1050))
        self.assertIsNone(check(body.replace("0x10;", "0x11;"), set(data)))
        self.assertIsNone(check(body, {0x1000}))
