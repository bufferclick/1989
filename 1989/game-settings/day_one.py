"""Use the stock Options and Tips screens. Never write prefs to create a play condition."""
import io
import time

from PIL import Image

from opponent import GRANNY, MUSIC, checked

OPTIONS = ((1170, 628, 1393, 687), (626, 25, 827, 67))


def start_from_options(r, p, intro, label, *, granny, hud_boxes=None):
    options = r.base.REFS / 'after-play-8s.png'
    intro.frame(p, label + '-options', options, OPTIONS)
    with Image.open(options) as src:
        ref = src.convert('L')

    def wait_checks(suffix, wanted):
        # Wait for the visible result of one tap. A transient grey checkbox
        # is neither a state nor a reason to tap again.
        deadline = time.monotonic() + 15
        last = 'No matching Options page'
        while time.monotonic() < deadline:
            raw = r.base.snap(p)
            assert raw, 'Game left the foreground during Options'
            if r.base.labels_match(raw, ref, OPTIONS):
                try:
                    with Image.open(io.BytesIO(raw)) as im:
                        state = {xy: checked(im, xy) for xy in (MUSIC, GRANNY)}
                    if all(state[k] == v for k, v in wanted.items()):
                        (r.OUT / (label + suffix + '.png')).write_bytes(raw)
                        return state
                    last = str(state)
                except ValueError as exc:
                    last = str(exc)
            time.sleep(.35)
        (r.OUT / (label + suffix + '-unmatched.png')).write_bytes(raw)
        raise ValueError(label + ' Options: ' + last)

    state = wait_checks('-before', {})
    wanted = {}
    for xy, on in ((MUSIC, True), (GRANNY, granny)):
        wanted[xy] = on
        if state[xy] != on:
            intro.tap(p, *xy)
            state = wait_checks('-ready', wanted)
    assert state == wanted
    intro.tap(p, 1280, 657)
    ref, regions, point = intro.SPECS['tips']
    intro.frame(p, label + '-tips', ref, regions)
    time.sleep(1)
    intro.tap(p, *point)
    intro.frame(p, label + '-hud', intro.HUD, hud_boxes or intro.STICK)
    return {'music': state[MUSIC], 'granny': state[GRANNY]}
