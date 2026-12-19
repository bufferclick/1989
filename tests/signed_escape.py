"""Optional long device check: escape on Day 1 of a fresh Normal/preset-4 run.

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


class Escape(Handset):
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

    def play(self, rows):
        assert rows[0]["tap"] == "skip" and rows[-1]["exit"] and rows[-1]["go"] == 4062
        assert self.stage["format"] == 6 and 1331 in self.by_go, (
            "Wrong APK for this walk"
        )
        self.start(preset=4, difficulty=1)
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
            if (
                go in (4420, 3907, 2070, 971, 1214, 516, 1588, 1331, 8172, 4311)
                or sight
                or row.get("exit")
            ):
                self.snapshot(f"escape-{j:02d}-{label}")
                print(
                    f"::notice title=Signed escape checkpoint::Step {j}: {label}, {self.cur}",
                    flush=True,
                )
            if row["tap"] == "skip":
                self.tap(*self.hud(1, 0, 108), FRAME)  # visible Timer button
            if row.get("wait") and not row.get("exit"):
                self.wait_until(clock + row["wait"])
        assert (self.cur.phase, self.cur.day, self.cur.hand, self.cur.locks) == (
            "Escaped",
            1,
            16,
            15,
        ), self.cur


if __name__ == "__main__":
    apk = sys.argv[1]
    with zipfile.ZipFile(apk) as f:
        stage = json.loads(f.read("assets/native/house/level.json"))
    rows = [
        json.loads(l)
        for l in Path(__file__)
        .with_name("preset_4_walk.ndjson")
        .read_text()
        .splitlines()
    ]
    fresh_install(apk)
    d = Escape(stage)
    try:
        d.play(rows)
    except Exception as exc:
        print(
            "::error title=Signed escape::"
            + getattr(d, "checkpoint", "launch")
            + ": "
            + str(exc).replace("\n", " ")[:1800],
            flush=True,
        )
        d.snapshot("escape-failed")
        raise
    finally:
        d.log.close()
        (OUT / "escape-walk.log").write_text("".join(d.log.lines))
    print(
        "::notice title=Signed escape::Day 1, Normal/preset 4, Extras and Granny off, four lock bits, master key in hand: left by the front door using the touchscreen.",
        flush=True,
    )
