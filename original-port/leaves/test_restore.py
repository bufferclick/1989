import unittest

from restore import METHOD, lift

FIELDS = {32: ("bool", "active"), 36: ("int", "count"), 40: ("float", "speed")}


def body(decl, op, mov):
    return lift([(op, mov), ("ret", "")], METHOD.fullmatch(decl + " { }"), FIELDS)


class TypedLeaves(unittest.TestCase):
    def test_reads_and_writes(self):
        self.assertEqual(
            body("public int Count()", "mov", "eax, dword ptr [rcx + 0x24]"),
            "return this.count;",
        )
        self.assertEqual(
            body("private void Press()", "mov", "byte ptr [rcx + 0x20], 1"),
            "this.active = true;",
        )
        self.assertEqual(
            body(
                "private void Set(float speed)", "movss", "dword ptr [rcx + 0x28], xmm1"
            ),
            "this.speed = speed;",
        )
        self.assertEqual(
            body("public static int Get()", "mov", "eax, 0xffffffff"), "return -1;"
        )

    def test_reject_width_type_abi_and_unknown_code(self):
        for decl, op, operands in [
            ("public int Count()", "mov", "al, 1"),
            ("public static int Count()", "mov", "eax, dword ptr [rcx + 0x24]"),
            ("public bool Get()", "mov", "al, byte ptr [rcx + 0x24]"),
            ("private void Press()", "mov", "byte ptr [rcx + 0x20], 2"),
            ("private void Set(float x)", "movss", "dword ptr [rcx + 0x28], xmm0"),
            ("private void Set(int x)", "mov", "dword ptr [rcx + 0x28], edx"),
            ("public void Act()", "call", "0x100"),
        ]:
            self.assertIsNone(body(decl, op, operands))
