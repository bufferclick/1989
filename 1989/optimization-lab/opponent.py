"""Read stock Music/Granny checkboxes on the already matched 1440 × 720 Options screen."""
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

STOCK = Path(__file__).resolve().parents[1]/'checks/results/mobile-1.3.3/play-menu/after-play-8s.png'
GRANNY = (331, 159)
MUSIC = (217, 159)


def tile(im, x, y):
    # Inside the square: keep the light fill and the dark check, not the moving backdrop.
    return im.crop((x-10, y-10, x+11, y+11)).convert('L')


def checked(frame, position):
    if frame.size != (1440, 720) or position not in (GRANNY,MUSIC):
        raise ValueError('Unexpected Options layout')
    with Image.open(STOCK) as ref:
        blank = tile(ref, 476, 159)  # unchecked Arachnophobia in the stock capture
        mark = tile(ref, *position)  # both default to checked
    x, y = position
    def error(ref):
        return min(ImageStat.Stat(ImageChops.difference(tile(frame, x+dx, y+dy), ref)).mean[0]
                   for dx in range(-2, 3) for dy in range(-2, 3))
    empty, marked = error(blank), error(mark)
    if min(empty, marked) > 18 or abs(empty - marked) < 10:
        raise ValueError(f'Unreadable checkbox at {position}: empty {empty:.1f}, checked {marked:.1f}')
    return marked < empty


def granny_on(frame):
    return checked(frame, GRANNY)
