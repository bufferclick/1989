"""Inventory exact serialized PPtrs to the two reference-only UI plug-ins."""

import collections
import json
import re
import sys
import zipfile

PLUGINS = ("UnityEngine.UI", "Unity.TextMeshPro")


def inventory(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        guids = [
            re.search(rb"(?m)^guid: (\w+)", z.read(f"Assets/Plugins/{n}.dll.meta"))[1]
            for n in PLUGINS
        ]
        refs = {g: collections.Counter() for g in guids}
        pat = re.compile(
            rb"\{fileID: (-?\d+), guid: (" + b"|".join(guids) + rb"), type: (\d+)\}"
        )
        for n in names:
            if not n.startswith(("Assets/", "ProjectSettings/")) or n.endswith(
                (".meta", "/")
            ):
                continue
            with z.open(n) as f:
                head = f.read(10)
                if b"%YAML" not in head:
                    continue
                data = head + f.read()
            for match in pat.finditer(data):
                refs[match[2]][match[1].decode()] += 1
        for n, g in zip(PLUGINS, guids):
            print("::notice title=UI PPtrs::", n, g.decode(), json.dumps(refs[g]))
        for needle in (
            "TMP Settings",
            "TMP_Settings",
            "resources",
            "meshpro",
            "Default Style Sheet",
            "LiberationSans SDF",
        ):
            paths = [
                n
                for n in names
                if needle.lower() in n.lower() and not n.endswith((".meta", "/"))
            ]
            print(
                "::notice title=UI resource locations::", needle, len(paths), paths[:6]
            )
        for k in (
            "Assets/Texture2D/GrannyText.png",
            "Assets/Texture2D/PlayButton1.png",
        ):
            data = z.read(k + ".meta")
            print(
                "::notice title=Menu texture metadata::",
                k,
                re.findall(
                    rb"(?m)^  (?:textureShape|textureType|spriteMode): (\d+)", data
                ),
            )


if __name__ == "__main__":
    inventory(sys.argv[1])
