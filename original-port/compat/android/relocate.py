"""Relocate Winlator 11.3's guest files to this application's own Android UID.

Java package/JNI names stay com.winlator; only filesystem prefixes change.
The fixed-width replacement is intentional: even the Box64 ELF PT_INTERP and
Glibc loader cache contain these paths. No game files pass through here.
"""

import io
import struct
import tarfile
from pathlib import Path

import zstandard as zstd

PACKAGE = "org.grannypc"
OLD = "/data/data/com.winlator"
NEW = f"/data/data/{PACKAGE}"
BOX = "box64-0.4.4.tzst"


def interpreter(elf):
    if elf[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", elf, 18)[0] != 183:
        raise ValueError("Expected a little-endian AArch64 executable")
    phoff = struct.unpack_from("<Q", elf, 32)[0]
    stride, count = struct.unpack_from("<HH", elf, 54)
    for i in range(count):
        head = phoff + i * stride
        if struct.unpack_from("<I", elf, head)[0] == 3:  # ELF PT_INTERP
            offset = struct.unpack_from("<Q", elf, head + 8)[0]
            length = struct.unpack_from("<Q", elf, head + 32)[0]
            return elf[offset : offset + length].rstrip(b"\0").decode("ascii")
    raise ValueError("Missing ELF interpreter")


def relocate_file(path):
    if len(OLD) != len(NEW):
        raise ValueError("Package paths must be equal length")
    temp = path.with_suffix(".tmp")
    count = 0
    checked_box = False
    with (
        path.open("rb") as raw,
        zstd.ZstdDecompressor().stream_reader(raw) as src,
        tarfile.open(fileobj=src, mode="r|") as inp,
        temp.open("wb") as out,
        zstd.ZstdCompressor(level=5, threads=2).stream_writer(out) as compressed,
        tarfile.open(fileobj=compressed, mode="w|") as dest,
    ):
        for entry in inp:
            if OLD in entry.linkname:
                count += 1
                entry.linkname = entry.linkname.replace(OLD, NEW)
                if "linkpath" in entry.pax_headers:
                    entry.pax_headers["linkpath"] = entry.linkname
            if not entry.isfile():
                dest.addfile(entry)
                continue
            data = inp.extractfile(entry).read()
            for encoding in ("utf-8", "utf-16le"):
                orig = OLD.encode(encoding)
                count += data.count(orig)
                data = data.replace(orig, NEW.encode(encoding))
                if "com.winlator".encode(encoding) in data:
                    raise ValueError(
                        f"Unrecognized guest package reference: {entry.name}"
                    )
            if path.name == BOX and entry.name.endswith("/bin/box64"):
                if interpreter(data) != NEW + "/files/rootfs/lib/ld-linux-aarch64.so.1":
                    raise ValueError(
                        "Box64 interpreter does not point into this APK's private runtime"
                    )
                checked_box = True
            dest.addfile(entry, io.BytesIO(data))
    if path.name == BOX and not checked_box:
        raise ValueError("Box64 missing")
    if count:
        temp.replace(path)
    else:
        temp.unlink()  # retain upstream bytes when no rebasing was needed
    return count


def relocate(assets: Path):
    changed = {
        a.name: n for a in sorted(assets.rglob("*.tzst")) if (n := relocate_file(a))
    }
    if (
        not {
            BOX,
            "container_pattern.tzst",
            "rootfs.tzst",
            "rootfs_patches.tzst",
            "gladio-1.2.tzst",
            "vortek-3.0.tzst",
        }
        <= changed.keys()
    ):
        raise ValueError("Unexpected runtime path layout")
    print("Rebased guest path references:", changed)
