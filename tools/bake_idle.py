"""Fit time-continuous source motion, then bake it into GPU-native ETC1 pages.

Software-rendered PC captures sometimes repeat a pose for several samples. Do
not play those repeats at 60 Hz: reconstruct the intermediate displacement in
both directions first. Endpoints are traversed with an eased reversal by Rust;
there's no hard cut from a nonmatching last pose back to the first.
"""

from pathlib import Path
import json, struct, sys
import cv2
import etcpak
import numpy as np
from PIL import Image
from texture import write as write_texture


def bake(src, out):
    out.mkdir(exist_ok=True, parents=True)
    meta = json.loads((src / "idle.json").read_text())
    n = meta["frames"]
    cols = meta["cols"]
    per = meta["per_page"]
    tw, th = meta["tile"]
    l, t, r, b = meta["crop"]
    w, h = r - l, b - t
    keys = []
    times = []
    for i in range(n):
        k = i % per
        if k == 0:
            sheet = Image.open(src / f"pose-{i // per}.png").convert("RGB")
        x = k % cols * tw + 2
        y = k // cols * th + 2
        frame = np.array(sheet.crop((x, y, x + w, y + h)))
        if not keys or not np.array_equal(keys[-1], frame):
            keys.append(frame)
            times.append(i)
    assert len(keys) > 40, "Not enough distinct source poses"
    grid = np.stack(
        np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)),
        axis=-1,
    )

    def flow(a, b):
        return cv2.calcOpticalFlowFarneback(
            cv2.cvtColor(a, cv2.COLOR_RGB2GRAY),
            cv2.cvtColor(b, cv2.COLOR_RGB2GRAY),
            None,
            0.5,
            3,
            15,
            3,
            5,
            1.2,
            0,
        )

    def warp(a, uv):
        return cv2.remap(a, uv, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    frames = []
    for i, (a, b) in enumerate(zip(keys, keys[1:])):
        count = times[i + 1] - times[i]
        fwd, back = flow(a, b), flow(b, a)
        for j in range(count):
            f = j / count
            frames.append(
                a
                if j == 0
                else cv2.addWeighted(
                    warp(a, grid - f * fwd), 1 - f, warp(b, grid - (1 - f) * back), f, 0
                )
            )
    frames.append(keys[-1])
    n = meta["frames"] = len(frames)
    meta["source_keys"] = len(keys)
    for off in range(0, n, per):
        cells = frames[off : off + per]
        width = cols * tw
        height = ((len(cells) + cols - 1) // cols) * th
        sheet = Image.new("RGBA", (width, height))
        for i, cell in enumerate(cells):
            sheet.paste(Image.fromarray(cell), (i % cols * tw + 2, i // cols * th + 2))
        data = etcpak.compress_etc1_rgb(sheet.tobytes(), width, height)
        (out / f"pose-{off // per}.pkm").write_bytes(
            b"PKM 10" + struct.pack(">5H", 0, width, height, width, height) + data
        )
    write_texture(out / "hall.rtex", Image.open(src / "hall.jpg").convert("RGB"))
    for extra in out.glob("pose-*.pkm"):
        if int(extra.stem.split("-")[1]) >= (n + per - 1) // per:
            extra.unlink()
    (out / "idle.json").write_text(json.dumps(meta))
    print(
        f"::notice title=Native idle::{len(keys)} distinct PC poses, {n} motion-compensated samples, {meta['rate']} Hz base"
    )


if __name__ == "__main__":
    bake(*map(Path, sys.argv[1:]))
