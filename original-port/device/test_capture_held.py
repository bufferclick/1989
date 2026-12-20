import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from capture_held import capture


class HeldSequenceTest(unittest.TestCase):
    def run_capture(self, tmp, *, fail=False, focus=True):
        events = []

        def device(serial, *args):
            if "dumpsys" in args:
                return (
                    b" mCurrentFocus=Window{x u0 game.test/UnityActivity}"
                    if focus
                    else b" mCurrentFocus=null"
                )
            if "pidof" in args:
                return b"25"
            if "motionevent" in args:
                events.append(args[-3])
                return b""
            if events == ["frame", "DOWN"] and fail:
                raise OSError("lost screenshot")
            events.append("frame")
            return (
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                + struct.pack(">II", 400, 300)
                + bytes(12)
            )

        with patch("capture_held.time.sleep"):
            capture(
                "device", "game.test", 270, 125, Path(tmp) / "recording", run=device
            )
        return events

    def test_two_frames_while_down(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                self.run_capture(tmp),
                ["frame", "DOWN", "frame", "frame", "UP", "frame"],
            )

    def test_release_on_capture_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(OSError):
                self.run_capture(tmp, fail=True)
            j = json.loads((Path(tmp) / "recording/sequence.json").read_text())
            self.assertEqual(j["events"][-1]["event"], "adb returned from UP")
            self.assertEqual(j["status"], "incomplete")

    def test_refuse_unfocused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                self.run_capture(tmp, focus=False)
            self.assertFalse((Path(tmp) / "recording").exists())
