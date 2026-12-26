"""Read startup-only scene wiring in the pinned project ZIP, without launching Unity.

Report static game assets and state, not machine data, signing settings, persistent
string arguments, URLs, PlayerPrefs or arbitrary script contents.
"""

import hashlib
import re
import sys
import zipfile
from pathlib import PurePosixPath


def emit(title, values):
    msg = (
        " | ".join(str(x) for x in values)
        .replace("%", "%25")
        .replace("\r", "")
        .replace("\n", " ")
    )
    print("::notice title=" + title + "::" + msg[:3900])


def field(text, key):
    m = re.search(r"^  " + re.escape(key) + r": ([^\n]*)$", text, re.MULTILINE)
    return m[1] if m else ""


def ref(text, key):
    m = re.match(r"\{fileID: (-?\d+)", field(text, key))
    return int(m[1]) if m else 0


def scene(z, name, guids):
    data = z.read(f"Assets/1_Scenes/{name}.unity")
    docs = re.split(
        r"^--- !u!(\d+) &(-?\d+)\s*$",
        data.decode("utf-8-sig").replace("\r\n", "\n"),
        flags=re.MULTILINE,
    )
    records = {
        int(i): (int(c), b) for c, i, b in zip(docs[1::3], docs[2::3], docs[3::3])
    }
    owners, scripts, nodes, trans, comps = {}, {}, {}, {}, {}
    for i, (c, b) in records.items():
        go = ref(b, "m_GameObject")
        owners[i] = go or i
        if c == 1:
            nodes[i] = (field(b, "m_Name"), field(b, "m_IsActive"))
        if go:
            comps.setdefault(go, []).append(i)
        if c in (4, 224):
            trans[go] = (i, ref(b, "m_Father"), field(b, "m_LocalScale"))
        if c == 114:
            g = re.search(r"guid: (\w+)", field(b, "m_Script"))
            scripts[i] = guids.get(g[1], g[1]) if g else "?"

    def hier(i):
        ids = []
        go = owners.get(i, 0)
        while go in nodes and go not in ids:
            ids.append(go)
            go = owners.get(trans[go][1], 0)
        return "/".join(
            nodes[n][0]
            + ("[off]" if nodes[n][1] == "0" else "")
            + ("[scale0]" if trans[n][2] == "{x: 0, y: 0, z: 0}" else "")
            for n in reversed(ids)
        )

    emit(name + " source", [hashlib.sha256(data).hexdigest(), len(nodes)])
    focus = ["MainMenu"] if name == "Menu" else ["Days", "MobileFPS"]
    for sid, cls in scripts.items():
        if cls not in focus:
            continue
        keys = (
            "FirstP",
            "SecondP",
            "TipMenu",
            "CamHallway",
            "CamBasement",
            "CamBackyard",
            "Cam",
            "BlackFade",
            "GINPUT",
            "Trophy",
            "Player",
            "CamN",
            "BlackScreen",
            "UIElements",
            "Text_Day1",
            "PositionPlayerBack",
            "PlayerBedAnim",
            "BCam1",
            "BCam2",
            "BCam3",
            "ShakeCam",
            "playerCamera2",
            "PlayerStuff",
        )
        emit(
            name + " " + cls,
            [hier(sid)]
            + [
                f"{k}={ref(records[sid][1], k)}:{hier(ref(records[sid][1], k))}"
                for k in keys
                if ref(records[sid][1], k)
            ],
        )
    matches = re.compile(
        r"splash|logo|intro|credits|dvloper|black.?screen|black.?fade|^(?:UI|PlayB|FirstPart|LoadItUpPart|EventSystem|MenuCamera)$",
        re.IGNORECASE,
    )
    rows = []
    for i, (n, _) in nodes.items():
        if not matches.search(n):
            continue
        cs = []
        for comp in comps.get(i, []):
            c, b = records[comp]
            if c in (4, 224):
                continue
            s = scripts.get(comp, str(c)) + ":" + field(b, "m_Enabled")
            for k in [
                "m_Color",
                "m_RaycastTarget",
                "m_Alpha",
                "m_BlocksRaycasts",
                "m_RenderMode",
                "m_Camera",
                "m_PlayOnAwake",
                "m_SortingOrder",
                "m_SortingLayerID",
                "m_UiScaleMode",
            ]:
                if v := field(b, k):
                    s += " " + k + "=" + v
            calls = re.findall(r"^\s+m_MethodName: ([\w.]+)$", b, re.MULTILINE)
            if calls:
                s += " calls=" + ",".join(calls)
            cs.append(s)
        rows.append(" ".join(map(str, [i, hier(i), *cs])))
    emit(name + " matching nodes", rows)
    if name == "Menu":
        emit(
            "Menu UI children",
            [
                hier(i)
                for i in nodes
                if re.sub(r"\[(?:off|scale0)\]", "", hier(i)).startswith("UI/")
                and hier(i).count("/") == 1
            ],
        )
    cams = [
        (
            hier(i),
            field(b, "m_Enabled"),
            field(b, "m_Depth"),
            field(b, "m_TargetDisplay"),
            field(b, "m_TargetTexture"),
        )
        for i, (c, b) in records.items()
        if c == 20
    ]
    emit(name + " cameras", cams[:18])


def audit(path):
    with zipfile.ZipFile(path) as z:
        import json

        manifest = "Packages/manifest.json"
        deps = (
            json.loads(z.read(manifest)).get("dependencies", {})
            if manifest in z.namelist()
            else {}
        )
        emit(
            "UI package and presentation inputs",
            [
                k + "=" + str(deps.get(k, "not declared"))
                for k in (
                    "com.unity.ugui",
                    "com.unity.textmeshpro",
                    "com.unity.modules.imgui",
                )
            ]
            + [
                p
                for p in z.namelist()
                if p.endswith(("/PlayButton1.png", "/GrannyText.png", "/QuitText.png"))
            ],
        )
        src = (
            z.read("ProjectSettings/ProjectSettings.asset")
            .decode("utf-8-sig")
            .replace("\r\n", "\n")
        )
        keys = [
            "m_ShowUnitySplashScreen",
            "m_ShowUnitySplashLogo",
            "m_SplashScreenLogos",
            "m_SplashScreenBackgroundLandscape",
            "m_SplashScreenBackgroundPortrait",
            "androidSplashScreen",
            "AndroidSplashScreenScale",
            "defaultScreenOrientation",
            "useOSAutorotation",
            "allowedAutorotateToPortrait",
            "allowedAutorotateToLandscapeRight",
            "allowedAutorotateToLandscapeLeft",
            "androidRenderOutsideSafeArea",
            "m_BuildTargetIcons",
            "m_BuildTargetPlatformIcons",
            "androidBlitType",
            "androidDefaultWindowWidth",
            "androidDefaultWindowHeight",
        ]
        emit(
            "Launch settings",
            [
                f"{k}={field(src, k)}"
                for k in keys
                if re.search("^  " + k + ":", src, re.MULTILINE)
            ],
        )
        splashes = re.search(
            r"^  m_SplashScreenLogos:[^\n]*\n((?:  - [^\n]+\n|    [^\n]+\n)*)",
            src,
            re.MULTILINE,
        )
        if splashes:
            emit("Custom logos", [splashes[1]])
        guids = {}
        for p in z.namelist():
            if p.endswith(".cs.meta"):
                g = re.search(rb"^guid: ([a-f0-9]{32})", z.read(p), re.MULTILINE)
                if g:
                    guids[g[1].decode()] = PurePosixPath(p).name[:-8]

        for p in [
            "Assets/Scripts/Assembly-CSharp/MainMenu.cs",
            "Assets/Scripts/Assembly-CSharp/Days.cs",
        ]:
            b = z.read(p)
            t = b.decode("utf-8-sig").replace("\r\n", "\n")
            emit(
                "Startup input",
                [
                    p,
                    hashlib.sha256(t.encode()).hexdigest(),
                    "empty methods: "
                    + ",".join(
                        re.findall(
                            r"\bvoid (Start|Awake|Update|PlayLoad|OnClickPlay|LoadGame|StartNew)\(\)\s*\{\s*\}",
                            t,
                        )
                    ),
                ],
            )

        for n in ["Menu", "Scene"]:
            scene(z, n, guids)


if __name__ == "__main__":
    audit(sys.argv[1])
