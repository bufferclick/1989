"""Synthetic frames only. No phone or game is used by these harness tests."""

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import check_startup as boot
    from PIL import Image, ImageDraw
except ModuleNotFoundError as e:
    if e.name != "PIL":
        raise
    boot = None


@unittest.skipUnless(boot, "Install Pillow for the AVD screenshot harness tests")
class FrameTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "frames"
        self.taps = []
        self.window = True
        self.flat = False

    def device(self, *args):
        if args[:2] == ("shell", "getprop"):
            return b"1"
        if args[:2] == ("shell", "cmd"):
            return (boot.PKG + "/com.unity3d.player.UnityPlayerActivity\n").encode()
        if args[:2] == ("shell", "am"):
            return b"Started"
        if args[:2] == ("shell", "dumpsys"):
            return (
                "mCurrentFocus=Window{aaa u0 "
                + (boot.PKG if self.window else "another.app")
                + "/Activity}"
            ).encode()
        if args[:2] == ("shell", "pidof"):
            return b"123"
        if args[:1] == ("logcat",):
            self.assertIn("--pid=123", args)
            return b"BUFFERS_STARTUP MENU 50 35 160 90\n" + (
                b"BUFFERS_STARTUP PLAY\nBUFFERS_STARTUP HOUSE\n" if self.taps else b""
            )
        if args[:3] == ("shell", "input", "tap"):
            self.taps.append(args[3:])
            return b""
        if args[:1] == ("exec-out",):
            image = Image.new("RGB", (320, 180))
            draw = ImageDraw.Draw(image)
            if not self.flat:
                draw.rectangle(
                    (160 if self.taps else 30, 20, 230 if self.taps else 100, 120),
                    fill="white",
                )
            draw.rectangle(
                (0, 171, 60, 179), fill="white"
            )  # not evidence of a drawn game
            b = io.BytesIO()
            image.save(b, format="PNG")
            return b.getvalue()
        raise AssertionError(args)

    def test_tap_uses_live_coordinates_and_requires_changed_frame(self):
        with (
            patch.object(boot, "adb", self.device),
            patch.dict(boot.os.environ, GITHUB_ACTIONS="true"),
        ):
            boot.check(self.out)
        self.assertEqual(self.taps, [("100", "70")])
        self.assertEqual(
            sorted(p.name for p in self.out.iterdir()), ["house.png", "menu.png"]
        )

    def test_watermark_alone_is_not_a_pass(self):
        self.flat = True
        with (
            patch.object(boot, "adb", self.device),
            patch.dict(boot.os.environ, GITHUB_ACTIONS="true"),
            self.assertRaisesRegex(ValueError, "Blank"),
        ):
            boot.check(self.out)
        self.assertFalse(self.taps)

    def test_do_not_capture_unrelated_window(self):
        self.window = False
        with (
            patch.object(boot, "adb", self.device),
            self.assertRaisesRegex(RuntimeError, "lost focus"),
        ):
            boot.frame(b"123", self.out)
        self.assertFalse(self.out.exists())
