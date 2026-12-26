"""Send independent contacts to the CI emulator's type-B virtual touchscreen.
Use its reported absolute axes, not the app's coordinates, tracking IDs or state.
"""

import re

from input_route import natural


def axes(capabilities):
    for device in capabilities.split("add device "):
        if "ABS_MT_SLOT" not in device or "ABS_MT_TRACKING_ID" not in device:
            continue
        limits = {
            axis: (int(lo), int(hi))
            for axis, lo, hi in re.findall(
                r"ABS_MT_(POSITION_X|POSITION_Y|PRESSURE|TOUCH_MAJOR)\s*:\s*value\s+\d+,\s*min\s+(-?\d+),\s*max\s+(\d+)",
                device,
            )
        }
        if "POSITION_X" in limits and "POSITION_Y" in limits:
            return limits
    raise AssertionError(
        "Missing type-B emulator digitizer axes: " + capabilities[:800]
    )


class Fingers:
    def __init__(self, adb, w, h, turn):
        self.adb, self.w, self.h, self.turn = adb, w, h, turn
        self.limits = axes(adb("shell", "getevent", "-lp"))

    def event(self, slot, point=None, start=False):
        # Linux ABS_MT_SLOT / TRACKING_ID / POSITION_X / POSITION_Y, SYN_REPORT.
        ev = [f"3:47:{slot}"]
        if point is None:
            ev.append("3:57:-1")
        else:
            if start:
                ev.append(f"3:57:{90 + slot}")
            x, y = natural(*map(round, point), self.w, self.h, self.turn)
            for code, axis, value, n in [
                (53, "POSITION_X", x, self.h),
                (54, "POSITION_Y", y, self.w),
            ]:
                lo, hi = self.limits[axis]
                ev.append(f"3:{code}:{round(lo + value * (hi - lo) / (n - 1))}")
            if start:
                for code, axis in [(58, "PRESSURE"), (48, "TOUCH_MAJOR")]:
                    if axis in self.limits:
                        lo, hi = self.limits[axis]
                        ev.append(f"3:{code}:{max(1, (lo + hi) // 2)}")
        result = self.adb("emu", "event", "send", *ev, "0:0:0")
        assert "OK" in result, result
