"""Read only known members of the exact PC release. Never run the Windows player.
Usage: python unpack.py original-release.zip temp_directory [--meshes]
"""

import hashlib
import shutil
import struct
import sys
import zipfile
from pathlib import Path

RELEASE_SHA = "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99"
ROOT = "granny-legacy-rust-v1.0.3/"
DATA = "Granny Legacy_Data"
META = DATA + "/il2cpp_data/Metadata/global-metadata.dat"
SEED = DATA + "/Plugins/x86_64/granny_seed_graph.dll"


def unpack(archive, dest, meshes=False):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != RELEASE_SHA:
            raise ValueError("Expected the unmodified Rust Edition v1.0.3 release")
    members = ["GameAssembly.dll", META, SEED]
    members += [
        DATA + "/" + name
        for name in [
            "level1",
            "level2",
            "globalgamemanagers.assets",
            "sharedassets0.assets",
            "sharedassets1.assets",
            "sharedassets2.assets",
            "resources.assets",
            "Resources/unity default resources",
            "Resources/unity_builtin_extra",
        ]
    ]
    if meshes:
        members += [
            DATA + "/" + name + ".resS"
            for name in [
                "level1",
                "sharedassets0.assets",
                "sharedassets1.assets",
                "resources.assets",
            ]
        ]
    with zipfile.ZipFile(archive) as z:
        for name in members:
            p = dest / name
            p.parent.mkdir(exist_ok=True, parents=True)
            with z.open(ROOT + name) as src, p.open("wb") as dst:
                shutil.copyfileobj(src, dst)
    with (dest / META).open("rb") as f:
        magic, version = struct.unpack("<II", f.read(8))
    if magic != 0xFAB11BAF:
        raise ValueError("Expected ordinary, readable IL2CPP metadata")
    print("Release SHA-256 verified. IL2CPP metadata version:", version, flush=True)


if __name__ == "__main__":
    unpack(Path(sys.argv[1]), Path(sys.argv[2]), "--meshes" in sys.argv)
