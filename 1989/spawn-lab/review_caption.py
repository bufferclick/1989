"""Reject neighboring words or the wrong room even if all four PNG hashes differ."""
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter

REF=Path(__file__).resolve().parents[1]/'checks/results/mobile-1.3.3/room-captions'

def match(actual,stop):
    with Image.open(REF/f'room-{stop}.png') as ref:
        w,h=ref.size
        if actual.mode!='1' or actual.width!=w or not h<=actual.height<=h+32:
            raise ValueError('Unexpected caption mask dimensions')
        # Both producers anchor the bottom of the retained line to track-13. Earlier
        # player checks include a few more rows on top. Keep the full horizontal band.
        actual=actual.crop((0,actual.height-h,w,actual.height));scores=[]
        margin=ref.convert('L').filter(ImageFilter.MaxFilter(7)).convert('1')
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                a=ImageChops.offset(actual,dx,dy);outside=ImageChops.subtract(a.convert('L'),margin.convert('L')).histogram()[-1]
                inter=ImageChops.logical_and(ref,a).histogram()[-1];union=ImageChops.logical_or(ref,a).histogram()[-1]
                if outside<=5 and union:scores.append(inter/union)
    if not scores or max(scores)<.78:raise ValueError(f'Room {stop}: unreadable/wrong title or adjacent words in the caption line')
    return round(max(scores),3)
