"""Offline diagnostics for the Android player platform assertion. No Editor or build."""

import argparse
import hashlib
import io
import re
import sys
import zipfile
from collections import Counter, deque
from pathlib import Path

from summarize import ANSI, SENSITIVE, TIMESTAMP, notice


def assert_context(lines):
    # Restrict the view to messages around these native assertions *inside BuildPlayer*.
    player = False
    recent = deque(maxlen=8)
    blocks = []
    follow = 0
    for line in lines:
        if "ORIGINAL_PORT_IMPORT_OK: three scenes" in line:
            player = True
        if not player:
            continue
        if "Error building Player:" in line or "Returning personal license" in line:
            break
        t = TIMESTAMP.sub("", ANSI.sub("", line)).strip()
        if (
            not t
            or len(t) > 1200
            or SENSITIVE.search(t)
            or " --" in t
            or t.startswith(("::", "##"))
        ):
            continue
        if (
            "kFirstValidStandaloneTarget" in t
            or "couldn't get group name for target" in t
        ):
            blocks.append([*recent, t])
            follow = 12
        elif follow:
            blocks[-1].append(t)
            follow -= 1
        recent.append(t)
    notice(
        "Unity assertion scan",
        f"Reached player marker: {player}; platform assertion occurrences in BuildPlayer: {len(blocks)}",
    )
    for block in blocks[:4]:
        notice(
            "Unity platform assertion context", "\n".join(t[:280] for t in block)[:3200]
        )


def settings(project):
    base = project / "ProjectSettings"
    gfx = base / "GraphicsSettings.asset"
    text = gfx.read_text()
    tier = re.search(
        r"^  m_TierSettings:.*?(?=^  [\w]+:|\Z)", text, re.MULTILINE | re.DOTALL
    )
    notice(
        "Serialized graphics tier records",
        f"SHA-256 {hashlib.sha256(gfx.read_bytes()).hexdigest()}\n"
        + (tier[0][:3200] if tier else "not present"),
    )
    manifest = project / "Packages/manifest.json"
    if manifest.is_file():
        import json

        deps = json.loads(manifest.read_bytes())["dependencies"]
        notice(
            "Post-processing package input",
            str(deps.get("com.unity.postprocessing", "not declared"))
            if re.fullmatch(r"[0-9.]+", str(deps.get("com.unity.postprocessing", "")))
            else "no fixed post-processing package version declared",
        )
    pps = sorted((project / "Assets/ComputeShader").glob("*.asset"))
    if pps:
        rows = []
        for p in pps:
            txt = p.read_bytes()
            kernels = sorted(
                {
                    t.decode()
                    for t in re.findall(rb"^      name: (\w+)\r?$", txt, re.MULTILINE)
                }
            )
            guid = re.search(
                r"^guid: ([0-9a-f]{32})$",
                p.with_suffix(".asset.meta").read_text(),
                re.MULTILINE,
            )[1]
            rows.append(
                f"{p.stem}: {guid} {hashlib.sha256(txt).hexdigest()} kernels={','.join(kernels)}"
            )
        notice("Original compute identities", "\n".join(rows)[:3900])
    ps = base / "ProjectSettings.asset"
    if ps.is_file():
        txt = ps.read_text()
        keys = (
            "m_BuildTargetGraphicsAPIs",
            "m_BuildTargetBatching",
            "m_BuildTargetShaderSettings",
            "m_BuildTargetGroupLightmapEncodingQuality",
            "m_BuildTargetGroupLightmapSettings",
            "m_BuildTargetGroupHDRCubemapEncodingQuality",
            "shaderChunkSizeInMB",
            "switchMaxWorkerMultiple",
            "m_BuildTargetIcons",
            "m_BuildTargetPlatformIcons",
        )
        items = []
        for key in keys:
            match = re.search(
                r"^  " + key + r":.*?(?=^  \w+:|\Z)", txt, re.MULTILINE | re.DOTALL
            )
            if match:
                items.append(match[0][:700])
        notice(
            "Per-platform player settings",
            "\n".join(items)[:3600] or "No matching fields",
        )
    counts = Counter()
    examples = {}
    for p in (*base.glob("*.asset"), *(project / "Assets").rglob("*.meta")):
        for ln in p.read_bytes().splitlines():
            m = re.fullmatch(
                rb"\s*(?:- )?(?P<key>(?:m_)?(?:buildTarget|buildTargetGroup|targetPlatform|platform|platforms)):\s*(?P<value>[\w .-]{0,40})",
                ln,
                re.IGNORECASE,
            )
            if m:
                key = tuple(x.decode().strip() for x in m.groups())
                counts[key] += 1
                examples[key] = p.relative_to(project).as_posix()
    notice(
        "Platform fields in input",
        "\n".join(
            f"{k}={v!r} ({counts[k, v]}, e.g. {examples[k, v]})"
            for k, v in sorted(counts)
        )[:3500],
    )
    shaders = list((project / "Assets" / "ComputeShader").glob("*.asset"))
    if shaders:
        p = min(shaders)
        lines = p.read_bytes().splitlines()[:45]
        items = []
        for ln in lines:
            if len(ln) < 180 and re.fullmatch(rb"[\sa-zA-Z0-9_:.,{}&%!-]*", ln):
                items.append(ln.decode())
        notice(
            "Exported compute shader format",
            f"{len(shaders)} files; {p.name}:\n" + "\n".join(items)[:1200],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempt", type=Path)
    parser.add_argument("--project", type=Path)
    args = parser.parse_args()
    if args.attempt:
        with zipfile.ZipFile(args.attempt) as z:
            choices = [n for n in z.namelist() if n.endswith(".txt")]
            name = next(
                (n for n in choices if "Import all three scenes" in n), None
            ) or next(n for n in choices if Path(n).name == "build.txt")
            with (
                z.open(name) as raw,
                io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace") as log,
            ):
                assert_context(log)
    if not args.attempt and not args.project:
        assert_context(sys.stdin)
    if args.project:
        settings(args.project)
