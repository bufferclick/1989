"""Extract only the pinned, unmodified v1.0.3 input. Never execute the PC player."""

import argparse
import hashlib
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

ZIP_SHA = "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99"
ROOT = "granny-legacy-rust-v1.0.3"
DATA = "Granny Legacy_Data"
METADATA = DATA + "/il2cpp_data/Metadata/global-metadata.dat"
PLUGIN = DATA + "/Plugins/x86_64/granny_seed_graph.dll"
CODE = {"GameAssembly.dll", METADATA, PLUGIN}


def extract(archive, dest, mode):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != ZIP_SHA:
            raise ValueError("Input is not the pinned v1.0.3 release")
    dest.mkdir(parents=True, exist_ok=False)
    seen = set()
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            p = PurePosixPath(entry.filename)
            if (
                not p.parts
                or p.parts[0] != ROOT
                or ".." in p.parts
                or "\\" in entry.filename
                or stat.S_ISLNK(entry.external_attr >> 16)
            ):
                raise ValueError(f"Unexpected archive member: {p}")
            if entry.is_dir():
                continue
            name = str(p.relative_to(ROOT))
            if mode == "code" and name not in CODE:
                continue
            if name in seen:
                raise ValueError(f"Duplicate archive member: {p}")
            seen.add(name)
            out = dest / name
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as src, out.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    if not CODE.issubset(seen):
        raise ValueError("Missing original code inputs")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("dest", type=Path)
    cli.add_argument("--mode", choices=["code", "project"], required=True)
    a = cli.parse_args()
    extract(a.archive, a.dest, a.mode)
