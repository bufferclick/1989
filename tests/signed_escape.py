"""Long signed-device walks: preset-four escape and preset-five attic pliers.

The APK supplies the prop-index table. The fixture contains routes, points to
look at, button presses and expected results, not a save to restore. All game
observations are diagnostics from frames drawn by the installed NativeActivity.
"""

import json
import sys
import time
import zipfile
from pathlib import Path

from signed_book import OUT, STATE, Handset, fresh_install, state
from walk_geometry import BUTTONS

CLOCK = r" clock=(?P<clock>[\d.]+) loaded="
FRAME = STATE + CLOCK + r"(?:true|false)"


class CheckedWalk(Handset):
    def press_checked(self, row):
        phase = "Escaped" if row.get("exit") else "Playing"
        grip = self.by_go[row["grip"]] if row["grip"] else 0
        pose = str(row["crouch"]).lower()
        if row.get("sight"):
            loaded = "false"
        elif row.get("go") in (416, 174):
            loaded = "true"
        else:
            loaded = "(?:true|false)"
        rx = (
            rf"LegacyLevel [^\n]*?crouch={pose} held={grip} target=\d+ [^\n]*?phase={phase} day=1 [^\n]*?locks={row['locks']} moving=false"
            + CLOCK
            + loaded
        )
        m = self.tap(*self.hud(*BUTTONS[row["tap"]]), rx)
        self.cur = state(m[0])
        return float(m["clock"])

    def wait_until(self, end):
        # The on-screen timer repaints at least once per simulated second.
        # Seeing a fresh frame is not itself proof that a second has elapsed.
        # This matters for the book-room animation on the software GPU.
        until = time.monotonic() + 300
        while time.monotonic() < until:
            m = self.log.wait(FRAME, 12)
            self.cur = state(m[0])
            assert (self.cur.phase, self.cur.day) == ("Playing", 1), self.cur
            if float(m["clock"]) >= end:
                return
            self.log.mark()
        raise AssertionError(("clock stopped", end, self.cur))

    def play(self, rows, case):
        assert rows[0]["tap"] == "skip"
        if case == "attic":
            assert self.stage["format"] == 7 and 1328 in self.by_go
            assert rows[-1]["go"] == 942 and not rows[-1].get("exit")
            preset, expected = 5, ("Playing", 1, 2, 6)
            checkpoints = {144, 2070, 1287, 1328, 811, 4420, 942}
        else:
            assert case == "escape" and rows[-1]["exit"] and rows[-1]["go"] == 4062
            assert self.stage["format"] in (6, 7) and 1331 in self.by_go
            preset, expected = 4, ("Escaped", 1, 16, 15)
            checkpoints = {4420, 3907, 2070, 971, 1214, 516, 1588, 1331, 8172, 4311}
        self.start(preset=preset, difficulty=1)
        for j, row in enumerate(rows, 1):
            go, sight = row.get("go"), row.get("sight")
            label = sight or go or row["tap"]
            self.checkpoint = f"Step {j}/{len(rows)}: {row['tap']} {label}"
            print(self.checkpoint, flush=True)
            self.steer(row.get("via", []))
            if sight:
                # The projectile starts at SpawnDart and travels over time.
                # Aim the drag; do NOT require this to be a hand-reach pick.
                assert self.point_at(row["aim"]), ("sight", sight, row["aim"], self.cur)
            elif go:
                self.focus(go, row["aim"])
            clock = self.press_checked(row)
            if case == "attic" and go == 1328 and row["grip"] == go:
                assert self.cur.hand == 22 and self.cur.y > 26, self.cur
            if go in checkpoints or sight or row.get("exit"):
                self.snapshot(f"{case}-{j:02d}-{label}")
                # Actions limits annotations per step. Keep every screenshot
                # and log entry, but leave room to publish the final outcome.
                promote = (
                    case == "attic"
                    or go in {3907, 1214, 516, 8172, 4311}
                    or row.get("exit")
                )
                prefix = f"::notice title=Signed {case} checkpoint::" if promote else ""
                print(f"{prefix}{self.checkpoint}, {self.cur}", flush=True)
            if row["tap"] == "skip":
                self.tap(*self.hud(1, 0, 108), FRAME)  # visible Timer button
            if row.get("wait") and not row.get("exit"):
                self.wait_until(clock + row["wait"])
        assert (
            self.cur.phase,
            self.cur.day,
            self.cur.hand,
            self.cur.locks,
        ) == expected, self.cur


if __name__ == "__main__":
    apk, case = sys.argv[1:]
    fixture, success = {
        "escape": (
            "preset_4_walk.ndjson",
            "Day 1, Normal/preset 4, Extras and Granny off, four lock bits, master key in hand: left by the front door using the touchscreen.",
        ),
        "attic": (
            "preset_5_attic.ndjson",
            "Day 1, Normal/preset 5: raised the hammer, freed and carried an attic board, took the pliers from the drawer and cut both circuits by touch.",
        ),
    }[case]
    with zipfile.ZipFile(apk) as f:
        stage = json.loads(f.read("assets/native/house/level.json"))
    rows = [
        json.loads(l)
        for l in Path(__file__).with_name(fixture).read_text().splitlines()
    ]
    fresh_install(apk)
    d = CheckedWalk(stage)
    try:
        d.play(rows, case)
    except Exception as exc:
        print(
            f"::error title=Signed {case}::"
            + getattr(d, "checkpoint", "launch")
            + ": "
            + str(exc).replace("\n", " ")[:1800],
            flush=True,
        )
        d.snapshot(f"{case}-failed")
        raise
    finally:
        d.log.close()
        (OUT / f"{case}-walk.log").write_text("".join(d.log.lines))
    print(f"::notice title=Signed {case}::{success}", flush=True)
