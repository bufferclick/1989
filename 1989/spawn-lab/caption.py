"""Mask just the room title line in a matched 1440x720 Options frame. Track row measured,
not assumed. Keep adjacent words in the comparison; never crop tightly to a target word."""
from PIL import Image


def band(image, track):
    if image.size!=(1440,720) or not 65<=track-434<=110:raise ValueError('The separate rail overlaps the preset or moved outside Options')
    im=image.convert('L').crop((975,track-58,1420,track-13)).point(lambda p:255 if p>=199 else 0,mode='1')
    if im.histogram()[-1]<150:raise ValueError('No visible room caption')
    return im
