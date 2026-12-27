"""Check the visible ink between Play and Quit, not just a tap in an empty rectangle."""
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter

# Gap between the independently matched stock Play and Quit art on the API 34 fixture.
GAP = (218, 447, 463, 541)
INK = Path(__file__).with_name('title-ink.png')


def title_ink(frame):
    if frame.size != (1440, 720):
        raise ValueError('Expected the title fixture viewport')
    gap = frame.convert('L').crop(GAP)

    def shape(mask, box):
        # Compare the strokes, including the gap between the words. A small dilation
        # accommodates the different antialiasing of the GPU and the source raster.
        return mask.crop(box).resize((212, 56), Image.Resampling.BILINEAR).point(
            lambda p: 255 if p >= 110 else 0).filter(ImageFilter.MaxFilter(3)).convert('1')

    with Image.open(INK) as ink:
        ink = ink.point(lambda p: 255 if p >= 128 else 0)
        template = shape(ink, ink.getbbox())
    best = 0.
    for threshold in (130, 161, 193):
        mask = gap.point(lambda p: 255 if p >= threshold else 0)
        box = mask.getbbox()
        if not box or not (145 <= box[2]-box[0] <= 230 and 28 <= box[3]-box[1] <= 73):
            continue
        seen = shape(mask, box)
        score = ImageChops.logical_and(seen, template).histogram()[-1] / ImageChops.logical_or(seen, template).histogram()[-1]
        best = max(best, score)
    if best < .57:
        raise ValueError(f'MOD MENU lettering not matched between Play and Quit (overlap {best:.3f})')
    return round(best, 3)
