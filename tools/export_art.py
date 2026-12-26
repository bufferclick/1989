"""Export UI art, menu sounds and translations only, from the v1.0.3 PC ZIP."""

import io
import shutil
import subprocess

import UnityPy
from PIL import Image

PREFIX = "granny-legacy-rust-v1.0.3/Granny Legacy_Data/"
BANKS = ("sharedassets0", "resources", "globalgamemanagers")
SOUNDS = {
    "MainMenu",
    "ButtonClick",
    "Purchase",
    "InsertCoin1",
    "LandBall",
    "BackgroundNoice1",
    "OutsideBGsound",
    "Halloween_MenuMusic",
    "Menu_Christmas",
}
FONTS = {"MTCORSVA", "Monotype-Corsiva-Bold", "Oswald-Bold"}
FLAGS = {"united-kingdom", "russia", "spain", "brazil", "china"}


def export(archive, out, temp, sprites):
    sprites = (
        sprites
        | {"GJAPILogo"}
        | {"OutlineExample_" + str(i) for i in [0, *range(2, 12)]}
    )
    out.mkdir(parents=True, exist_ok=True)
    for inf in archive.infolist():
        short = inf.filename.removeprefix(PREFIX)
        if short in (
            "Resources/unity_builtin_extra",
            "Resources/unity default resources",
        ):
            short = short.split("/")[-1]
        elif short.split(".")[0] not in BANKS or "/" in short:
            continue
        with archive.open(inf) as src, (temp / short).open("wb") as dst:
            shutil.copyfileobj(src, dst)
    env = UnityPy.load(str(temp))
    env.path = str(temp)
    import imageio_ffmpeg

    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    for obj in list(env.objects):
        typ = obj.type.name
        if typ not in ("Sprite", "Font", "TextAsset", "AudioClip"):
            continue
        name = obj.peek_name()
        if not name or not all(c.isalnum() or c in " _-" for c in name):
            continue
        try:
            if (
                typ == "Sprite"
                and obj.assets_file.name == "sharedassets0.assets"
                and name in sprites
            ):
                im = obj.read().image
                im.thumbnail((1100, 700), Image.Resampling.LANCZOS)
                im.save(out / (name + ".webp"), method=5, quality=90)
            elif typ == "AudioClip" and name in SOUNDS:
                sample = next(iter(obj.read().samples.values()))
                subprocess.run(
                    [
                        ffmpeg,
                        "-loglevel",
                        "error",
                        "-y",
                        "-i",
                        "pipe:0",
                        "-codec:a",
                        "libmp3lame",
                        "-q:a",
                        "5",
                        str(out / (name + ".mp3")),
                    ],
                    input=sample,
                    check=True,
                )
            elif typ == "Font" and name in FONTS:
                font = bytes(obj.read().m_FontData)
                if font:
                    (out / (name + ".ttf")).write_bytes(font)
            elif typ == "TextAsset" and name in ("ES", "PT", "ZH", "RU"):
                raw = obj.read().m_Script
                (out / (name + ".txt")).write_bytes(
                    raw.encode("utf-8", "surrogateescape")
                    if isinstance(raw, str)
                    else raw
                )
            elif typ == "TextAsset" and name in FLAGS:
                raw = obj.read().m_Script
                raw = (
                    raw.encode("utf-8", "surrogateescape")
                    if isinstance(raw, str)
                    else raw
                )
                try:
                    im = Image.open(io.BytesIO(raw))
                    im.thumbnail((120, 80))
                    im.save(out / (name + ".webp"))
                except OSError:
                    pass
        except Exception as err:
            raise RuntimeError(f"Could not export {typ} {name}") from err
