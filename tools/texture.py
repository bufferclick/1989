"""Offline unfiltered pixels for first-frame textures (APK ZIP handles deflate).
LA stores white luminance + coverage explicitly; GL_ALPHA alone samples black
on GLES drivers. No per-glyph rasterization or image codec on the title path.
"""

import struct
from PIL import Image


def write(path, image):
    if image.mode == "L":
        image = Image.merge("LA", (Image.new("L", image.size, 255), image))
    path.write_bytes(
        struct.pack("<4sHHB", b"RTX1", *image.size, len(image.getbands()))
        + image.tobytes()
    )
