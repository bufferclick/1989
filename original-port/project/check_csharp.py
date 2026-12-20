"""Type-check the exported game's C# sources with UNITY_ANDROID, using the
original player's retained API declarations (not executable dummy DLLs).
Produce diagnostics even for the pristine export. This is NOT an Editor import,
IL2CPP compilation or scene test. Stripped PC APIs can be absent on this path.
"""

import argparse
import json
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

DIAGNOSTIC = re.compile(r"^(?:(.+?\.cs)\((\d+),\d+\): )?error (CS\d+): (.+)$")


def check(original, patched, dummy, report):
    sdk = subprocess.check_output(["dotnet", "--version"], text=True).strip()
    roots = subprocess.check_output(["dotnet", "--list-sdks"], text=True).splitlines()
    sdkroot = next(
        Path(line.partition("[")[2].removesuffix("]")) / sdk
        for line in roots
        if line.startswith(sdk + " ")
    )
    compiler = sdkroot / "Roslyn/bincore/csc.dll"
    if not compiler.is_file() or not (dummy / "Assembly-CSharp.dll").is_file():
        raise ValueError(
            "Missing C# compiler or matching original declaration assemblies"
        )
    data = {}
    assemblies = ["Assembly-CSharp-firstpass", "Assembly-CSharp"]
    notes = []
    for label, project in [("pristine", original), ("patched", patched)]:
        results = {}
        data[label] = results
        with tempfile.TemporaryDirectory() as tmp:
            built = {}
            sources = sorted(project.joinpath("Assets").rglob("*.cs"))
            for image in assemblies:
                selected = [
                    p for p in sources if image in p.relative_to(project).parts[:-1]
                ]
                if not selected:
                    results[image] = {
                        "scripts": 0,
                        "compiled": False,
                        "reason": "no exported source directory for this image",
                    }
                    continue
                refs = [
                    built.get(p.stem, p)
                    for p in sorted(dummy.glob("*.dll"))
                    if p.stem != image
                ]
                target = Path(tmp) / (image + ".dll")
                args = [
                    "dotnet",
                    str(compiler),
                    "-noconfig",
                    "-nologo",
                    "-nostdlib+",
                    "-unsafe+",
                    "-langversion:9",
                    "-target:library",
                    "-define:UNITY_ANDROID;UNITY_2022_3;ENABLE_IL2CPP;ENABLE_LEGACY_INPUT_MANAGER",
                    "-out:" + str(target),
                ]
                proc = subprocess.run(
                    args
                    + ["-r:" + str(p.resolve()) for p in refs]
                    + [str(p.relative_to(project)) for p in selected],
                    cwd=project,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                errors = []
                for line in (proc.stdout + "\n" + proc.stderr).splitlines():
                    m = DIAGNOSTIC.match(line)
                    if m:
                        errors.append(
                            {
                                "file": m[1],
                                "line": int(m[2]) if m[2] else None,
                                "code": m[3],
                                "message": m[4],
                            }
                        )
                if proc.returncode and not errors:
                    raise RuntimeError(
                        "Compiler invocation failed: "
                        + (proc.stdout + proc.stderr)[-1000:]
                    )
                ok = proc.returncode == 0
                if ok:
                    built[image] = target
                results[image] = {
                    "scripts": len(selected),
                    "compiled": ok,
                    "errors": errors,
                    "codes": dict(Counter(e["code"] for e in errors)),
                }
                notes.append(
                    f"{label} {image}: {len(selected)} scripts, {len(errors)} errors"
                )
    report.write_text(
        json.dumps(
            {
                "check": "Roslyn / Android defines / stripped v1.0.3 declarations, not Unity Editor",
                "sdk": sdk,
                "results": data,
            },
            indent=1,
        )
        + "\n"
    )
    print("::notice title=Original C# type diagnostics::" + "; ".join(notes))
    if not any(a["scripts"] for a in data["patched"].values()):
        raise ValueError("No exported game scripts were checked")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("original", "patched", "dummy", "report"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    check(**vars(a))
