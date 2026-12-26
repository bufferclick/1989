import gzip
import tempfile
import unittest
from pathlib import Path

from coverage_report import verify
from plan import declarations


class RecoveryTests(unittest.TestCase):
    def test_scope_generics_aliases_and_missing(self):
        text = """// Image 0: UnityEngine.CoreModule.dll - 0
// Image 1: Assembly-CSharp.dll - 1
// Image 2: Assembly-CSharp-firstpass.dll - 3
// Namespace: Engine
public class Engine // TypeDefIndex: 0
{
}
// Namespace: Test
public class Game // TypeDefIndex: 1
{
\t// RVA: 0x100 Offset: 0x100 VA: 0x180000100
\tpublic void Foo() { }
\t// RVA: -1 Offset: -1
\tpublic void Generic<T>() { }
\t/* GenericInstMethod :
\t|
\t|-RVA: 0x102 Offset: 0x102 VA: 0x180000102
\t|-Game.Generic<Int32>
\t|-Game.Generic<Boolean>
\t*/
}
// Namespace: Test
private class Game.<Foo>d__1 : IEnumerator // TypeDefIndex: 2
{
\t// RVA: -1 Offset: -1 Slot: 0
\tpublic abstract bool Absent();
}
// Namespace: Lib
internal class Water // TypeDefIndex: 3
{
\t// RVA: 0x100 Offset: 0x100 VA: 0x180000100
\tpublic void Folded() { }
}
"""
        _, types, methods, _ = declarations(text)
        self.assertEqual([t["id"] for t in types], [1, 2, 3])
        self.assertEqual([m["rva"] for m in methods], [256, -1, -1, 256])
        self.assertEqual(
            methods[1]["instantiations"],
            [{"rva": 258, "names": ["Game.Generic<Int32>", "Game.Generic<Boolean>"]}],
        )

    def test_ledger_checks_body_content_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "entries.tsv").write_text(
                "10\tpseudocode-warning\t\n20\terror\ttimeout\n"
            )
            (d / "bodies.c.gz").write_bytes(
                gzip.compress(b"\n/* PC RVA 0x10 | method | analysis window: 16 */\n")
            )
            self.assertEqual(set(verify([16, 32], [d])), {16, 32})
            for expected, dirs in [([16], [d]), ([16, 32], [d, d])]:
                with self.assertRaises(ValueError):
                    verify(expected, dirs)
            (d / "bodies.c.gz").write_bytes(gzip.compress(b""))
            with self.assertRaises(ValueError):
                verify([16, 32], [d])
