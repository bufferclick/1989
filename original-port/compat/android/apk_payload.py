"""Insert the pinned ZIP without recompressing; check the *final signed* APK."""

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "recovery"))
from extract import ZIP_SHA

ASSET = "assets/legacy/player.zip"


def embed(apk, archive, extras):
    with zipfile.ZipFile(apk, "a", allowZip64=False) as z:
        for key in [
            ASSET,
            *[
                f"assets/legacy/{p}"
                for p in ("original.tsv", "presentation.tsv", "presentation.bin")
            ],
        ]:
            if key in z.namelist():
                raise ValueError(f"Refusing to replace {key}")
            src = archive if key == ASSET else extras / Path(key).name
            z.write(
                src,
                key,
                compress_type=zipfile.ZIP_STORED
                if key == ASSET
                else zipfile.ZIP_DEFLATED,
            )


def verify(apk):
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        if len(set(names)) != len(names):
            raise ValueError("Duplicate APK member")
        libs = {
            k.split("/")[1] for k in names if k.startswith("lib/") and k.endswith(".so")
        }
        if libs != {"arm64-v8a"}:
            raise ValueError(f"Wrong runtime ABIs: {libs}")
        required = {
            "classes.dex",
            "assets/rootfs.tzst",
            "assets/container_pattern.tzst",
            "assets/box64/box64-0.4.4.tzst",
            "assets/graphics_driver/vortek-3.0.tzst",
            "assets/dxwrapper/dxvk-2.4.1.tzst",
            "assets/inputcontrols/profiles/controls-56.icp",
            "assets/legacy/Winlator-LICENSE.txt",
            "assets/legacy/original.tsv",
            "assets/legacy/presentation.tsv",
            "assets/legacy/presentation.bin",
        }
        required |= {
            f"lib/arm64-v8a/lib{n}.so"
            for n in ("winlator", "vortekrenderer", "gladiorenderer")
        }
        required |= {
            f"assets/legacy/shortcuts/A56 - {preset}.desktop"
            for preset in ("Cooler 30", "Balanced 60", "Clearer 60", "Test 120")
        }
        if required.difference(names) or not any(
            n.startswith("lib/arm64-v8a/libzstd-jni") for n in names
        ):
            raise ValueError(
                f"Missing runtime inputs: {required.difference(names)} or Zstd JNI"
            )
        if z.getinfo(ASSET).compress_type != zipfile.ZIP_STORED:
            raise ValueError("Game archive must be streamable in-place")
        with z.open(ASSET) as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != ZIP_SHA:
                raise ValueError(
                    "Final APK does not contain the original release archive"
                )
        print(
            f"::notice title=Signed package contents::ARM64 runtime and unmodified player ZIP confirmed ({ZIP_SHA})"
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="command", required=True)
    add = cmds.add_parser("embed")
    for arg in ("apk", "archive", "extras"):
        add.add_argument(arg, type=Path)
    cmds.add_parser("verify").add_argument("apk", type=Path)
    args = p.parse_args()
    if args.command == "embed":
        embed(args.apk, args.archive, args.extras)
    else:
        verify(args.apk)
