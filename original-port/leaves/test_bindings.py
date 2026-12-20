import unittest

from bindings import link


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
