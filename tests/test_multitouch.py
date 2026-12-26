import unittest

from multitouch import Fingers


class MultiTouch(unittest.TestCase):
    def test_slots_use_digitizer_ranges_and_release_only_their_own_id(self):
        caps = """add device 1: /dev/input/event2
        ABS_MT_SLOT : value 0, min 0, max 9
        ABS_MT_TRACKING_ID : value 82, min 0, max 65535
        ABS_MT_POSITION_X : value 18, min 200, max 739
        ABS_MT_POSITION_Y : value 10, min 30, max 989
        ABS_MT_PRESSURE : value 0, min 0, max 255"""
        calls = []

        def adb(*args):
            calls.append(args)
            return caps if args[0] == "shell" else "OK"

        fingers = Fingers(adb, 960, 540, 1)
        fingers.event(1, (55, 39), start=True)
        self.assertEqual(
            calls[-1][3:],
            ("3:47:1", "3:57:91", "3:53:700", "3:54:85", "3:58:127", "0:0:0"),
        )
        fingers.event(0, (18, 29))
        self.assertNotIn("3:57:90", calls[-1])
        fingers.event(1)
        self.assertEqual(calls[-1][3:], ("3:47:1", "3:57:-1", "0:0:0"))
