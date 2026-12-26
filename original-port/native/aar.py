"""Package only the verified Android ELF ABIs as a Unity-importable native AAR."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path


def build(root):
    info = json.loads((root / "methods.json").read_text())
    payload = {}
    digests = {}
    for abi, machine in [("arm64-v8a", 183), ("x86_64", 62)]:
        elf = (root / abi / "libgranny_seed_graph.so").read_bytes()
        if (
            elf[:6] != b"\x7fELF\x02\x01"
            or int.from_bytes(elf[16:18], "little") != 3
            or int.from_bytes(elf[18:20], "little") != machine
        ):
            raise ValueError("Wrong Android library architecture")
        if set((root / abi / "exports.txt").read_text().splitlines()) != info.keys():
            raise ValueError("Unverified export set")
        name = f"jni/{abi}/libgranny_seed_graph.so"
        payload[name] = elf
        digests[name] = hashlib.sha256(elf).hexdigest()
    payload["AndroidManifest.xml"] = (
        b'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.grannylegacy.originaldecisions"><uses-sdk android:minSdkVersion="24"/></manifest>\n'
    )
    path = root / "partial-original-decisions.aar"
    with zipfile.ZipFile(path, "w") as z:
        for k, v in sorted(payload.items()):
            item = zipfile.ZipInfo(k, (1980, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(item, v)
    (root / "aar-manifest.json").write_text(
        json.dumps(
            {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "files": digests,
                "exports": len(info),
                "scope": "Partial native dependency, not an application or complete plug-in",
            },
            indent=2,
        )
        + "\n"
    )
    print(
        f"::notice title=Unity Android native archive::{len(info)} original exported functions, two Android ABIs, no player or game APK."
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
