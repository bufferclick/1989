"""Write one byte-verified raw object to a NEW file. It is not a decoded PNG/mesh."""

import argparse
import gzip
import hashlib
import json
import zipfile
from pathlib import Path


def recover(archive, index, bank, path_id, output):
    summary = json.loads((index / "summary.json").read_text())
    rows = json.loads(gzip.decompress((index / "objects.json.gz").read_bytes()))
    _, offset, length, digest = rows[bank][str(path_id)]
    if (
        summary["input_zip_sha256"]
        != "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99"
    ):
        raise ValueError("Unexpected input manifest")
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != summary["input_zip_sha256"]:
            raise ValueError("Wrong release ZIP")
    with (
        zipfile.ZipFile(archive) as z,
        z.open("granny-legacy-rust-v1.0.3/Granny Legacy_Data/" + bank) as stream,
    ):
        stream.seek(offset)
        raw = stream.read(length)
    if len(raw) != length or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Raw object mismatch")
    with output.open("xb") as f:
        f.write(raw)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("index", type=Path)
    p.add_argument("bank")
    p.add_argument("path_id", type=int)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    recover(**vars(a))
