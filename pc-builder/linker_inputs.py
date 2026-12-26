"""Correct a single PE module-kind bit in the ten audited, unsigned managed exports.

UnityLinker dispatches these roots on Mono.Cecil's MainModule.Kind, not the .dll
suffix. Executable-kind roots without a CLR entry point fail in ProcessExecutable.
Only these exact before/after byte identities are allowed. Never rewrite assembly
metadata, method bodies, public keys, signatures, Unity metas or Library/Bee.
"""

import argparse
import hashlib
import json
import os
import struct
import tempfile
from pathlib import Path

# Independent .NET PEReader results for the pinned ZIP (PC linker audit 50673574109).
# All ten are IL-only, entry point 0, COFF 0x0022 instead of 0x2022, no signature.
# Newtonsoft has a public key and a reserved, entirely empty signature slot. Neither
# is altered. The signed WebView2 file is already a DLL and is not in the repair set.
PINS = {
    "__Generated.dll": (
        "77c963f9543c1f4c7d24700e71a268b719565bfb56b3c540c8ebff0a399d53a3",
        "97e11a134ff7b8ebc3877c22b1cda4cb04101e73d88f7e3dc3e1dec055175e8d",
    ),
    "BakeryRuntimeAssembly.dll": (
        "a2322d9227a59bb146468cea0a3c0d0951d73a1926c77339f765d838d0b5e874",
        "902e8fdd752c768c805eb7fcec47158999eb3daa832f70b5109cd916951560ec",
    ),
    "GameJoltRuntime.dll": (
        "7b19e17107ebaf601b66c51ff22218af18e8758707c1d566a2a925b91befae3c",
        "ce9c123ce7683586e44f1e1d7787873a8e42ec47a9792826970a7a56e3656bf7",
    ),
    "Newtonsoft.Json.dll": (
        "ac30261ec74b57ece7528db53eb75a836a33b25a56a202d24638b7fbd72f3298",
        "63f7536b56994a8b659bb09310b378b5b2ab16500e0eb29dda2d8072b9b474aa",
    ),
    "ootii.dll": (
        "edc721754c50ce04ebb866cb4ef3125f0ff1e5d46197039c71445cdeec55e63b",
        "7cb066fe5eaf91b21103ee86ed70e4a9631b7440699eae129f4be2b6dd60fcdd",
    ),
    "System.Runtime.CompilerServices.Unsafe.dll": (
        "eac4d9bf423b035e2936b89fde48c51122afcad44bbc398c33f746550d430e7b",
        "9bf15969c70004b93cdf00c81551934749693e5b54cfa20ea1e2bad6b1b33365",
    ),
    "Unity.AI.Navigation.dll": (
        "a5581e71f7e43054f3cd04c5133235bc4a7241555d567f875f73d07072ffc2b6",
        "08cd8ac6dae1ca46661662754cb7b96dae0ea89384b315167e91666732479205",
    ),
    "Unity.Postprocessing.Runtime.dll": (
        "2a680ae9d6f4b26aecb5e475acd35670b35692d101652f50b5f120e969f56a45",
        "8a44598fed7cf2a3bd8d35f517668c229b1fc7f69d057f634d8deeb285c7f0cc",
    ),
    "Unity.TextMeshPro.dll": (
        "0352cc6d8cbc86fe01209531ba426290ac6929d6019f076b803021d73909bff7",
        "d4532bc558752ddc925a8292f4552ef883b273e587e8ebb1d4f5106bf6b4cbb1",
    ),
    "UnityEngine.UI.dll": (
        "ba9e81cb8604a42197441675af07256adc7d2c3175781cf2a6ef1cadb06811ed",
        "3f3dfc81141f130ba9a686c0bfdc83c3af60f089d60c1a2d4a66736809356a42",
    ),
}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _candidate(name, data, pin):
    original, library = pin
    actual = _sha(data)
    if actual == library:
        return None
    if actual != original:
        raise ValueError(
            f"Unexpected bytes in {name}. No repair applied; your local edits and cache have not been discarded."
        )
    # e_lfanew + PE signature + offset 18 in the COFF header. The original SHA above
    # is the authority; never heuristically patch arbitrary files by extension/flags.
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    field = pe + 4 + 18
    if (
        data[:2] != b"MZ"
        or data[pe : pe + 4] != b"PE\0\0"
        or field != 150
        or data[field : field + 2] != b"\x22\0"
    ):
        raise ValueError(f"Unexpected COFF module kind: {name}")
    result = data[: field + 1] + b"\x20" + data[field + 2 :]
    if _sha(result) != library:
        raise ValueError(f"Library hash mismatch: {name}")
    return result


def repair(project, *, pins=PINS):
    """Apply or confirm the repair on a closed project, including an already-imported one.

    Validate the entire set before writing. Atomic, same-volume file replacements;
    an interrupted set can be finished idempotently without editing or clearing caches.
    """
    project = project.resolve()
    lockfile = project / "Temp/UnityLockfile"
    if lockfile.exists():
        raise ValueError(
            "Close the Unity Editor using this project before the DLL repair. Keep Library and Bee."
        )
    manifest = json.loads((project / "PortPreparation.json").read_bytes())[
        "retained_clr_dlls_requiring_editor_review"
    ]
    plan = {}
    ready = []
    for name, pin in pins.items():
        rel = "Assets/Plugins/" + name
        p = project / rel
        if (
            manifest.get(rel) != pin[0]
            or p.resolve() != p
            or not p.is_file()
            or not p.with_suffix(".dll.meta").is_file()
        ):
            raise ValueError(f"Not the audited plug-in and .meta: {rel}")
        if p.stat().st_size > 1024**2:
            raise ValueError(f"Unexpected size in {name}; no repair applied.")
        new = _candidate(name, p.read_bytes(), pin)
        if new is None:
            ready.append(name)
        else:
            plan[p] = new
    if plan:
        with tempfile.TemporaryDirectory(
            prefix="buffers-linker-stage-", dir=project
        ) as td:
            stage = Path(td)
            for p, data in plan.items():
                (stage / p.name).write_bytes(data)
            for p in plan:
                if lockfile.exists() or _sha(p.read_bytes()) != pins[p.name][0]:
                    raise RuntimeError(
                        f"Project opened or {p.name} changed during repair. Stop and retry with the Editor closed."
                    )
                os.replace(stage / p.name, p)
    return {"corrected": [p.name for p in plan], "alreadyLibrary": ready}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    result = repair(parser.parse_args().project)
    print(
        f"Verified 10 pinned managed libraries ({len(result['corrected'])} header corrections). No Unity run or cache deletion."
    )
