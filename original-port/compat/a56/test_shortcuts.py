"""Check names, Wine path escaping, per-game-only settings and fair A/B pairs."""

import configparser
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class A56Shortcuts(unittest.TestCase):
    def test_profiles_launch_only_the_pinned_release_layout(self):
        expected = {
            "A56 - Cooler 30": (960, 540, 30),
            "A56 - Balanced 60": (960, 540, 60),
            "A56 - Clearer 60": (1280, 720, 60),
            "A56 - Test 120": (960, 540, 120),
        }
        for path in (HERE / "shortcuts").glob("*.desktop"):
            w, h, cap = expected.pop(path.stem)
            c = configparser.ConfigParser(interpolation=None)
            c.optionxform = str
            c.read(path, encoding="ascii")
            self.assertEqual(set(c.sections()), {"Desktop Entry", "Extra Data"})
            self.assertEqual(c["Desktop Entry"]["Name"], path.stem)
            exe = c["Desktop Entry"]["Exec"]
            self.assertTrue(exe.startswith("wine "))
            exe = exe.removeprefix("wine ")
            # Wine .desktop escaping as read by Winlator 11.3 StringUtils.unescapeDOSPath.
            for _ in range(2):
                exe = re.sub(r"\\([^\\]+)", r"\1", exe)
            self.assertEqual(
                exe.replace("\\\\", "\\"),
                r"D:\granny-legacy-rust-v1.0.3\Granny Legacy.exe",
            )
            self.assertEqual(
                dict(c["Extra Data"]),
                {
                    "screenSize": f"{w}x{h}",
                    "dxwrapper": "dxvk",
                    "graphicsDriver": "vortek,gladio",
                    "graphicsDriverConfig": "",
                    "dxwrapperConfig": f"framerate={cap}",
                    "execArgs": f"-force-d3d11 -screen-width {w} -screen-height {h} -screen-fullscreen 1",
                },
            )
        self.assertFalse(expected, "Missing shortcuts")
