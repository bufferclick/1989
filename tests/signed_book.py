"""Signed APK room walks: the book-room key or the preset-four glove compartment.

Only inputs are taps, held move-pad contacts and look drags on a fresh API 34
16:9 emulator. The fixture follows an input walk, aiming inside each visible
face instead of grazing its edge at subpixel precision. It is not player
poses to install. Read presented-frame diagnostics to steer to each turn and
refuse to press Interact unless the real pick ray reaches the intended prop.
"""

import json
import math
import re
import sys
import time
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from handset_input import PKG, await_game_window, drag, finger, natural
from handset_log import LiveLog
from launch_timing import (
    APP_INTENT,
    HOME_INTENT,
    adb,
    awake,
    focus,
    park_on_launcher,
    resolve,
)
from walk_pad import follow

OUT = Path("device-ui")
OUT.mkdir(exist_ok=True)
STATE = r"LegacyLevel feet=([\d.-]+),([\d.-]+),([\d.-]+) yaw=([\d.-]+) pitch=([\d.-]+) crouch=(true|false) held=(\d+) target=(\d+) [^\n]*?phase=(\w+) day=(\d+) [^\n]*?hand_id=(\d+) [^\n]*?locks=(\d+) moving=(true|false)"


@dataclass
class State:
    x: float
    y: float
    z: float
    yaw: float
    pitch: float
    crouch: bool
    target: int
    phase: str
    day: int
    hand: int
    moving: bool
    held: int
    locks: int


def state(line):
    r = re.search(STATE, line)
    assert r, line
    return State(
        *map(float, r.groups()[:5]),
        r[6] == "true",
        int(r[8]),
        r[9],
        int(r[10]),
        int(r[11]),
        r[13] == "true",
        int(r[7]),
        int(r[12]),
    )


class Handset:
    def __init__(self, stage):
        self.stage = stage
        self.by_go = {p["go"]: i for i, p in enumerate(stage["props"])}
        self.log = LiveLog()
        self.cur = None

    def snapshot(self, name):
        import subprocess

        (OUT / (name + ".png")).write_bytes(
            subprocess.check_output(["adb", "exec-out", "screencap", "-p"], timeout=15)
        )

    def tap(self, x, y, rx, held=False):
        px, py = round(x), round(y)
        turn = await_game_window(
            (px, py, self.w, self.h), settle=0.65 if held else 0.12
        )
        self.log.mark()
        finger(
            px,
            py,
            self.w,
            self.h,
            turn,
            while_down=(lambda: self.log.wait(rx, 25)) if held else None,
        )
        return self.log.wait(rx, 25)

    def start(self, preset=3, difficulty=0):
        self.log.mark()
        start = adb(
            "shell",
            "am",
            "start",
            "-W",
            *APP_INTENT,
            "-n",
            PKG + "/android.app.NativeActivity",
        )
        print(
            "::notice title=Android launch::"
            + start.strip().replace("\n", " ")
            + "; "
            + focus(),
            flush=True,
        )
        assert "Status: ok" in start, start
        r = self.log.wait(
            r"LegacyScene FirstPart \| surface=(\d+)x(\d+) cutout=\[(.*?)\] footer_lift=([\d.]+)",
            35,
        )
        self.w, self.h = int(r[1]), int(r[2])
        assert (self.w, self.h) == (960, 540) and not any(
            map(float, r[3].split(","))
        ), r[0]
        self.s = min(self.w / 1920, self.h / 1080)
        self.lx = self.ly = 24 * self.s
        self.lw = self.w - 48 * self.s
        self.lh = self.h - 24 * self.s - max(24 * self.s, float(r[4]) + 14 * self.s)

        # This room route is not a launch benchmark. Use the same presented
        # title/held Play sequence as the independent 16:9 test; a missing
        # DOWN still fails (no retry or second contact).
        self.log.wait(r"LegacyIdle intervals=120", 35)

        def menu(x, y, panel, state="", bottom=False, held=False):
            self.tap(
                x * self.s,
                y * self.s - (float(r[4]) if bottom else 0.0),
                r"LegacyScene " + panel + r" \|[^\n]*" + state,
                held=held,
            )
            time.sleep(0.25)

        menu(391, 530, "SecondPart", held=True)
        menu(1402 if difficulty == 0 else 1508, 155, "SecondPart", f"diff={difficulty}")
        menu(377, 239, "SecondPart")
        menu(1421.4 + (preset + 1) * 291.21 / 6, 651, "SecondPart", f"preset={preset}")
        menu(1683, 987, "LoadItUpPart", bottom=True)
        menu(963, 987, "House", bottom=True)
        self.cur = state(
            self.log.wait(r"LegacyLevel [^\n]*phase=Dawn[^\n]*moving=false", 35)[0]
        )
        self.turn = await_game_window((self.w // 2, self.h // 2, self.w, self.h))

    def hud(self, rx, ry, size):
        side = size * self.s
        return (
            round(self.lx + rx * (self.lw - side) + side / 2),
            round(self.ly + ry * (self.lh - side) + side / 2),
        )

    def action(self, name, hand):
        buttons = {
            "interact": (0.965, 0.63, 152),
            "crouch": (0.965, 0.98, 152),
            "skip": (0.836, 0, 108),
        }
        rx = r"LegacyLevel [^\n]*phase=Playing day=1 [^\n]*hand_id=" + str(hand) + " "
        if name == "crouch":
            rx = rx.replace("phase=", r"crouch=true [^\n]*phase=")
        self.tap(*self.hud(*buttons[name]), rx)
        time.sleep(0.3)
        self.cur = state(self.log.wait(STATE, 5)[0])
        assert self.cur.phase == "Playing" and self.cur.day == 1, self.cur

    @contextmanager
    def pad(self):
        # Board::button uses a fractional centre even on an integer digitizer.
        # Round the final event coordinates only, not the pad origin.
        side = 292 * self.s
        cx = self.lx + 0.055 * (self.lw - side) + side / 2
        cy = self.ly + 0.93 * (self.lh - side) + side / 2
        radius = 292 * self.s * 0.36
        x, y = cx, cy

        def touch(down):
            px, py = natural(round(x), round(y), self.w, self.h, self.turn)
            assert "OK" in adb("emu", "event", "mouse", px, py, 0, down)

        self.log.mark()
        touch(1)

        def push(dx, dz):
            nonlocal x, y
            c, s = math.cos(self.cur.yaw), math.sin(self.cur.yaw)
            x, y = cx + radius * (dx * c - dz * s), cy - radius * (dx * s + dz * c)
            self.log.mark()
            touch(1)
            self.cur = state(self.log.wait(STATE, 7)[0])
            assert self.cur.phase == "Playing" and self.cur.day == 1, self.cur

        try:
            yield push
        finally:
            self.log.mark()
            touch(0)
        self.cur = state(self.log.wait(r"LegacyLevel [^\n]*moving=false", 8)[0])

    def steer(self, path):
        if path:
            with self.pad() as push:
                follow(path, lambda: self.cur, push)
            assert abs(self.cur.y - path[-1][1]) < 0.75, (
                "wrong floor",
                self.cur,
                path[-1],
            )

    def point_at(self, point, offset=(0.0, 0.0), go=None):
        """Turn by real drags until the visible ray hits, or the angular
        error is below one display pixel. Ranged use has no hand-reach target.
        """
        for _ in range(15):
            q = self.cur
            if go is not None and q.target == self.by_go[go]:
                return True
            dx, dy, dz = (
                point[0] - q.x,
                point[1]
                - q.y
                - self.stage["player"]["crouch_eye" if q.crouch else "eye"],
                point[2] - q.z,
            )
            yaw = math.remainder(math.atan2(dx, dz) + offset[0] - q.yaw, math.tau)
            pitch = math.atan2(dy, math.hypot(dx, dz)) + offset[1] - q.pitch
            x, y = round(self.w * 0.52), round(self.h * 0.43)
            end = (
                x + round(max(-self.w * 0.38, min(self.w * 0.38, yaw * self.lh / 2.5))),
                y
                - round(max(-self.h * 0.32, min(self.h * 0.32, pitch * self.lh / 2.5))),
            )
            if end == (x, y):
                return go is None
            self.log.mark()
            drag((x, y), end, self.w, self.h, self.turn)
            time.sleep(0.15)
            self.cur = state(self.log.wait(STATE, 8)[0])
        return go is not None and self.cur.target == self.by_go[go]

    def focus(self, go, point):
        # A single-pixel change at a narrow handle matters. Search only the
        # immediate patch by looking, never tap until the actual pick matches.
        for dx, dy in (
            (0, 0),
            (0, -1),
            (0, 1),
            (-1, 0),
            (1, 0),
            (-1, -1),
            (1, -1),
            (-1, 1),
            (1, 1),
            (0, -2),
            (0, 2),
            (-2, 0),
            (2, 0),
        ):
            if self.point_at(point, (0.014 * dx, 0.014 * dy), go):
                return
        raise AssertionError(("pick ray missed", go, point, self.cur))

    def run(self, route, *, garage=False):
        self.start(*((4, 1) if garage else (3, 0)))
        for row in route:
            self.steer(row.get("via", []))
            go = row.get("go")
            if go:
                self.focus(go, row["aim"])
                print(f"Focused {go} at {self.cur}", flush=True)
                if go in (640, 1132):
                    self.snapshot(f"room-{go}-closed")
            self.action(row["tap"], row.get("hand", 0))
            if go:
                assert self.cur.hand == row["hand"], (go, self.cur)
                time.sleep(2.4)
                print(
                    f"::notice title=Signed room interaction::GO {go}: held item {self.cur.hand}, feet {self.cur.x},{self.cur.y},{self.cur.z}",
                    flush=True,
                )
                self.snapshot("room-" + str(go))
                if go == 640:
                    # Outside the action column, focus label and central reticle.
                    # The camera has not walked or turned between these frames.
                    from PIL import Image, ImageChops

                    with (
                        Image.open(OUT / "room-640-closed.png") as before,
                        Image.open(OUT / "room-640.png") as after,
                    ):
                        diff = ImageChops.difference(
                            before.convert("RGB"), after.convert("RGB")
                        ).convert("L")
                        hist = diff.crop(
                            (
                                int(self.w * 0.25),
                                int(self.h * 0.2),
                                int(self.w * 0.47),
                                int(self.h * 0.62),
                            )
                        ).histogram()
                    changed = sum(hist[10:]) / sum(hist)
                    assert changed > 0.01, (
                        "no visible passenger door movement",
                        changed,
                    )
                    print(
                        f"::notice title=Signed passenger door::{100 * changed:.1f}% region changed after release",
                        flush=True,
                    )
            if go == 4062:
                # Follow simulated seconds via the normal on-screen timer's
                # one-second HUD repaint. Substep capping on a software GPU
                # can make a real 49.3 s animation longer than 49.3 s of wall
                # time. Nothing in the test sets the clock or the key state.
                self.tap(*self.hud(1, 0, 108), STATE)
                for _ in range(72):
                    self.log.mark()
                    self.log.wait(STATE, 12)


def fresh_install(apk):
    awake()
    adb("shell", "setprop", "debug.rustlegacy.input", "1")
    assert "Success" in (status := adb("install", "-r", apk)), status
    assert "Success" in (status := adb("shell", "pm", "clear", PKG)), status
    assert resolve(*APP_INTENT, PKG).startswith(PKG + "/")
    # A fresh AVD may still be changing launcher windows after package install.
    # Establish OS ownership first, then launch once. Never retry an app crash.
    park_on_launcher(PKG, resolve(*HOME_INTENT).split("/", 1)[0])


if __name__ == "__main__":
    apk = sys.argv[1]
    with zipfile.ZipFile(apk) as f:
        stage = json.loads(f.read("assets/native/house/level.json"))
    fresh_install(apk)
    d = Handset(stage)
    case = sys.argv[2]
    assert case in ("book", "garage")
    try:
        d.run(
            json.loads(Path(__file__).with_name(case + "_walk.json").read_text()),
            garage=case == "garage",
        )
    except Exception as exc:
        print(
            f"::error title=Signed {case}-room check::"
            + str(exc).replace("\n", " ")[:2500],
            flush=True,
        )
        print(
            "::notice title=Room input trace::"
            + " | ".join(
                line.strip()
                for line in d.log.lines
                if "LegacyPointer" in line
                or "LegacyScene" in line
                or "LegacyLevel" in line
            )[-1800:],
            flush=True,
        )
        d.snapshot(case + "-failed")
        raise
    finally:
        d.log.close()
        (OUT / (case + "-walk.log")).write_text("".join(d.log.lines))
    print(
        (
            "::notice title=Signed garage::Opened the passenger door and glove compartment, then took the cabinet key by touch."
            if case == "garage"
            else "::notice title=Signed book room::Took the book, opened the shelf, placed the book, collected the released key and unlocked the hatch by touch."
        ),
        flush=True,
    )
