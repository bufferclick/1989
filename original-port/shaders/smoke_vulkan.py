"""Compile just the installed PostFX kernels as HLSL for Vulkan. Never invoke Unity.

This independent DXC smoke check does not exercise Unity's importer, stripping,
IL2CPP, GLES fallbacks, or any device. The temporary SPIR-V is not a game asset.
"""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from repair_compute import HERE, ROOT


def smoke(project, dxc):
    manifest = json.loads((HERE / "manifest.json").read_bytes())
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "kernel.spv"
        for name, spec in manifest["inputs"].items():
            p = project / ROOT / spec["source"]
            seen = []
            for line in p.read_text().splitlines():
                m = re.fullmatch(
                    r"\s*#pragma\s+kernel\s+(\w+)(.*)", line.split("//")[0]
                )
                if not m:
                    continue
                kernel, defines = m.groups()
                args = [
                    str(dxc),
                    "-spirv",
                    "-fspv-target-env=vulkan1.0",
                    "-T",
                    "cs_6_0",
                    "-HV",
                    "2016",
                    "-E",
                    kernel,
                    "-DSHADER_API_VULKAN=1",
                    "-DSHADER_TARGET=50",
                ]
                args += ["-D" + d for d in defines.split()]
                proc = subprocess.run(
                    [*args, "-Fo", str(out), str(p)],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                if proc.returncode:
                    raise RuntimeError(f"{name}/{kernel}: {proc.stderr[:2800]}")
                if out.read_bytes()[:4] != b"\x03\x02\x23\x07":
                    raise ValueError(f"No SPIR-V for {kernel}")
                out.unlink()
                seen.append(kernel)
            if sorted(seen) != spec["kernels"]:
                raise ValueError(
                    f"Did not compile exactly the expected kernels of {name}"
                )
            count += len(seen)
    print(
        f"::notice title=Independent Vulkan shader check::Compiled {count} kernel entry points to SPIR-V. No Unity Editor or APK was built."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("dxc", type=Path)
    args = parser.parse_args()
    smoke(args.project, args.dxc)
