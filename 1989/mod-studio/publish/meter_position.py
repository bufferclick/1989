"""Measure a small translation of the *same* FPS glyphs in two game captures.

The renderer is monospace and left aligned. Choose the crop using a verified
26.14 gameplay reference; count digits from each frame's actual OCR reading.
Compare captures only at the same density and with the same number of FPS digits
so a changing counter cannot masquerade as a margin change.
"""
from PIL import Image, ImageChops, ImageFilter


def mask(frame):
    with Image.open(frame) as image:
        assert image.size == (1440, 720), 'Expected the pinned landscape device'
        # Small area around the bottom-left meter. Keep a margin for the min filter.
        gray = image.convert('L').crop((0, 666, 165, 720))
    ink = ImageChops.subtract(gray, gray.filter(ImageFilter.MinFilter(5)))
    return ink.point(lambda value: 255 if value >= 48 else 0, mode='1')


def displacement(before, after, old_fps, new_fps):
    digits = len(str(int(old_fps)))
    assert old_fps > 0 and new_fps > 0 and digits == len(str(int(new_fps))) <= 3, 'Compare equal-width positive FPS readings'
    # 10sp on this AVD: additional digits advance about 11 px. Include a small
    # horizontal gutter on both sides; match the stencil, not a numeric value.
    left = 37 + 11 * (digits - 1)
    box = (left, 22, left + 35, 39)
    old = mask(before).crop(box)
    assert old.histogram()[-1] > 70, 'No reference letters'
    new = mask(after)
    choices = []
    for dy in range(-3, 4):
        for dx in range(-10, 11):
            area = new.crop((box[0]+dx, box[1]+dy, box[2]+dx, box[3]+dy))
            both = ImageChops.logical_and(old, area).histogram()[-1]
            either = ImageChops.logical_or(old, area).histogram()[-1]
            choices.append((both / either, dx, dy))
    (score, dx, dy), (second, _, _) = sorted(choices, reverse=True)[:2]
    assert score > .84 and score > second + .08, 'No unambiguous match for the displayed letters'
    return dict(dxPixels=dx, dyPixels=dy, glyphMaskIoU=round(score, 4),
                referenceBox=[box[0], box[1]+666, box[2], box[3]+666])
