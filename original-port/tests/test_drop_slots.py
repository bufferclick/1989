"""The C# port's switch must agree with the original load at every native arm."""

import re
import sys
import unittest
from pathlib import Path

PORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORT / "project"))
from drop_prefab import slot_fields


class DropSlotsTest(unittest.TestCase):
    def test_all_native_field_loads(self):
        fields = slot_fields()
        source = (PORT / "unity/source/ItemSpawn.update.cs.inc").read_text()
        actual = [
            (int(k), name)
            for k, name in re.findall(
                r"^        (\d+) => (\w+),$", source, re.MULTILINE
            )
        ]
        self.assertEqual(actual, [(i, name) for i, (_, name) in sorted(fields.items())])
        self.assertEqual(fields[27], (0xF8, "safe"))  # special component attachment
        self.assertEqual(fields[30], (0x128, "shotgun2"))  # not the next declaration
        self.assertEqual(fields[53][1], "ornamentfreeze")
