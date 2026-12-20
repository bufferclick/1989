"""Inventory exact serialized PPtrs to the two reference-only UI plug-ins."""

import collections
import json
import re
import sys
import zipfile

PLUGINS = ("UnityEngine.UI", "Unity.TextMeshPro", "Unity.AI.Navigation")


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
        files = []
        surfaces = []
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
            if guids[2] in data:
                surfaces.append(n)
            if any(g in data for g in guids[:2]):
                files.append(n)
            for match in pat.finditer(data):
                refs[match[2]][match[1].decode()] += 1
        print(
            "::notice title=Assets with navigation script references::"
            + json.dumps(surfaces)
        )
        print("::notice title=Assets with UI script references::" + json.dumps(files))
        for name in ("Menu", "Scene"):
            data = (
                z.read(f"Assets/1_Scenes/{name}.unity")
                .decode("utf-8-sig")
                .replace("\r", "")
            )
            docs = re.split(r"^--- !u!(\d+) &(-?\d+)\s*$", data, flags=re.MULTILINE)
            r = {int(i): b for i, b in zip(docs[2::3], docs[3::3])}

            def name_of(i, r=r):
                owner = re.search(
                    r"^  m_GameObject: \{fileID: (\d+)", r[i], re.MULTILINE
                )
                b = r[int(owner[1])] if owner else r[i]
                return re.search(r"^  m_Name: ([^\n]+)", b, re.MULTILINE)[1]

            if name == "Scene":
                print(
                    "::notice title=House bed camera and fade::",
                    [(i, name_of(i)) for i in (24227, 17951, 17961, 29007)],
                )
            else:
                print(
                    "::notice title=Menu button and camera components::",
                    [
                        (
                            i,
                            name_of(i),
                            re.findall(
                                r"^  m_(?:Script|Sprite|Material|CullingMask|Bits|Color|Interactable|TargetGraphic|ReferenceResolution|ScreenMatchMode|MatchWidthOrHeight): ([^\n]*)",
                                b,
                                re.MULTILINE,
                            ),
                        )
                        for i, b in r.items()
                        if re.search(
                            r"^  m_GameObject: \{fileID: (113|931|160)\}",
                            b,
                            re.MULTILINE,
                        )
                    ],
                )
        print(
            "::notice title=Custom intro sprite assets::"
            + str(
                [
                    n[:-5]
                    for n in names
                    if n.endswith(".meta")
                    and any(
                        g in z.read(n)[:160]
                        for g in (
                            b"263622d8ffa332b40a4349833330ac16",
                            b"36bc7040cca59a148814d2e11fdd32b1",
                        )
                    )
                ]
            )
        )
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
