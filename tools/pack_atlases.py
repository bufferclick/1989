"""Pack resolution-appropriate PC artwork and offline glyphs for the Rust batch renderer.
Pass the upstream NotoSerifSC-Regular.otf for Chinese glyphs. No font is parsed,
shaped, downloaded or rasterized while opening a menu on the phone.
"""

from pathlib import Path
import json, sys
from PIL import Image, ImageDraw, ImageFont
from texture import write as write_texture

BASE = Path(__file__).resolve().parents[1]
ART = BASE / "art/pc"
DATA = BASE / "native/data"
DEST = BASE / "app/src/main/assets/native/pages"
DEST.mkdir(exist_ok=True, parents=True)
LIMIT = 1024
pages = {}
sprites = {}
fonts = {}


def pack(prefix, entries, mode):
    sheet = None
    index = -1
    x = y = line = extent = 0
    result = {}

    def flush():
        if sheet is None:
            return
        name = f"{prefix}-{index}"
        cropped = sheet.crop((0, 0, extent, y + line + 2))
        if prefix in ("home", "bold", "regular"):
            write_texture(DEST / (name + ".rtex"), cropped)
        elif mode == "L":
            cropped.save(DEST / (name + ".png"), optimize=True)
        else:
            cropped.save(DEST / (name + ".webp"), quality=93, method=6)
        pages[name] = list(cropped.size)

    for key, img in sorted(entries, key=lambda k: (-k[1].height, k[0])):
        if (
            sheet is None
            or (x + img.width + 2 > LIMIT and y + line + 4 + img.height > LIMIT)
            or y + img.height + 2 > LIMIT
        ):
            flush()
            index += 1
            sheet = Image.new(mode, (LIMIT, LIMIT))
            x = y = 2
            line = extent = 0
        if x + img.width + 2 > LIMIT:
            y += line + 4
            x = 2
            line = 0
        sheet.paste(img, (x, y))
        result[key] = [f"{prefix}-{index}", x, y, img.width, img.height]
        x += img.width + 4
        line = max(line, img.height)
        extent = max(extent, min(LIMIT, x))
    flush()
    return result


groups = {}
for p in sorted(ART.glob("*.webp")):
    n = p.stem
    group = (
        "trophies"
        if n.startswith("Ach_")
        else "products"
        if n.startswith("ShopProduct")
        else "inventory"
        if n.startswith("Colored")
        else "visuals"
        if n.startswith("OutlineExample")
        else "home"
        if n
        in {
            "GrannyText",
            "ContinueBuy",
            "PlayButton1",
            "QuitText",
            "SpeedrunLeaderboardIcon",
            "GJAPIDefaultAvatar",
            "united-kingdom",
            "spain",
            "brazil",
            "russia",
            "china",
        }
        else "common"
    )
    size = {
        "trophies": 224,
        "products": 368,
        "inventory": 256,
        "visuals": 280,
        "common": 384,
        "home": 384,
    }[group]
    if n == "GrannyText":
        size = 720
    im = Image.open(p).convert("RGBA")
    im.thumbnail((size, size), Image.Resampling.LANCZOS)
    groups.setdefault(group, []).append((n, im))
for group, items in groups.items():
    sprites.update(pack(group, items, "RGBA"))
text = "".join(p.read_text() for p in sorted((DATA / "locales").glob("*.txt")))
chars = set(
    "".join(chr(i) for i in range(32, 383))
    + "".join(chr(i) for i in range(0x400, 0x460))
    + text
    + "‹›×•—…·✓★"
) - set("\r\n\t\ufeff")
# Partition the atlas, so a fresh English install never loads the CJK glyph sheets.
for label, file, alphabet, em in [
    ("regular", ART / "MTCORSVA.ttf", sorted(c for c in chars if ord(c) < 0x3000), 64),
    (
        "bold",
        ART / "Monotype-Corsiva-Bold.ttf",
        sorted(c for c in chars if ord(c) < 0x3000),
        64,
    ),
    (
        "oswald",
        ART / "Oswald-Bold.ttf",
        sorted(c for c in chars if ord(c) < 0x3000),
        48,
    ),
    ("cjk", Path(sys.argv[1]), sorted(c for c in chars if ord(c) >= 0x3000), 48),
]:
    face = ImageFont.truetype(str(file), em)
    images = []
    glyphs = {}
    # The PC Oswald subset has no Cyrillic. Omit its .notdef glyphs so
    # Art::glyph can actually select the regular face for those letters.
    missing = bytes(face.getmask("\U0010ffff")) if label == "oswald" else None
    for ch in alphabet:
        if missing is not None and bytes(face.getmask(ch)) == missing:
            continue
        l, t, r, b = face.getbbox(ch, anchor="ls")
        im = Image.new("L", (max(1, r - l), max(1, b - t)))
        ImageDraw.Draw(im).text((-l, -t), ch, fill=255, font=face, anchor="ls")
        images.append((ch, im))
        glyphs[ch] = [l, t, round(face.getlength(ch), 3)]
    atlas = pack(label, images, "L")
    fonts[label] = {"em": em, "glyphs": {k: atlas[k] + v for k, v in glyphs.items()}}
(DATA / "atlas.json").write_text(
    json.dumps({"pages": pages, "sprites": sprites}, separators=(",", ":"))
)
(DATA / "fonts.json").write_text(
    json.dumps(fonts, ensure_ascii=False, separators=(",", ":"))
)
print(
    "Baked",
    len(sprites),
    "PC sprites and",
    sum(len(f["glyphs"]) for f in fonts.values()),
    "glyphs",
)
