"""Compare unchanged original DLL decisions to builds of their recovered C bodies."""

import argparse
import ctypes
import hashlib
import itertools
import json
from pathlib import Path

from emit import ABI, REF

VALUES = (-(1 << 31), -1, 0, 1, 2, (1 << 31) - 1)


def outputs(dll, values):
    lib = ctypes.CDLL(str(dll.resolve()))
    out = {}
    for name, (_, n) in ABI.items():
        fn = getattr(lib, name)
        fn.restype = ctypes.c_int32
        fn.argtypes = [ctypes.c_int32] * n
        out[name] = [fn(*args) for args in itertools.product(values, repeat=n)]
    return out


def record(dll, target):
    expected = json.loads((REF / "pc-cases.json").read_text())
    if hashlib.sha256(dll.read_bytes()).hexdigest() != expected["dll_sha256"]:
        raise ValueError("Not the original plug-in")
    if outputs(dll, [0, 1]) != expected["outputs"]:
        raise ValueError("Baseline original ABI mismatch")
    target.write_text(
        json.dumps(
            {
                "dll_sha256": expected["dll_sha256"],
                "values": VALUES,
                "outputs": outputs(dll, VALUES),
            },
            separators=(",", ":"),
        )
        + "\n"
    )


def driver(ref, target):
    cases = json.loads(ref.read_text())
    code = [
        '#include "original-decisions.h"',
        "#include <stdio.h>",
        "int main(void) {",
        "unsigned n=0;",
    ]
    for name, (_, arity) in ABI.items():
        for args, want in zip(
            itertools.product(cases["values"], repeat=arity),
            cases["outputs"][name],
            strict=True,
        ):
            call = name + "(" + ",".join(map(str, args)) + ")"
            code.append(
                f'if ({call} != {want}) {{fprintf(stderr,"PC mismatch: {call}\\n");return 1;}} ++n;'
            )
    code += ['printf("ORIGINAL_DECISIONS_MATCH=%u\\n",n);return 0;}']
    target.write_text("\n".join(code) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["record", "driver"])
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    a = p.parse_args()
    (record if a.mode == "record" else driver)(a.source, a.target)
