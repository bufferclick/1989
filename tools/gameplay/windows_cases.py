"""Black-box checks of the original Win64 game's numeric gameplay decisions.
Only call exports whose integer ABI is declared by the recovered game wrappers.
No game launch, injection, patching or Windows binaries in the Android product.
"""

import ctypes
import hashlib
import itertools
import json
import sys
import zipfile
from pathlib import Path

from unpack import RELEASE_SHA, ROOT, SEED

FUNCTIONS = {
    "granny_inventory_pickup_v1": 2,
    "granny_inventory_drop_v1": 3,
    "granny_pick_ray_can_act_v1": 4,
    "granny_pick_ray_exit_v1": 2,
    "granny_door_ray_latch_noise_v1": 2,
    "granny_player_timer_action_v1": 3,
}


def cases(archive, out):
    with archive.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == RELEASE_SHA
    with zipfile.ZipFile(archive) as z:
        b = z.read(ROOT + SEED)
    dll = archive.parent / "granny_seed_graph.dll"
    dll.write_bytes(b)
    lib = ctypes.CDLL(str(dll.resolve()))
    results = {}
    for name, n in FUNCTIONS.items():
        fn = getattr(lib, name)
        fn.argtypes = [ctypes.c_int32] * n
        fn.restype = ctypes.c_int32
        results[name] = [fn(*args) for args in itertools.product((0, 1), repeat=n)]
    out.mkdir(exist_ok=True)
    (out / "pc-cases.json").write_text(
        json.dumps(
            {
                "dll_sha256": hashlib.sha256(b).hexdigest(),
                "order": "lexicographic (0,1) by parameter in original managed declaration",
                "outputs": results,
            },
            indent=2,
        )
        + "\n"
    )
    print(
        f"::notice title=PC gameplay truth tables::{sum(map(len, results.values()))} results from {len(results)} numeric exports on the original Windows DLL."
    )


if __name__ == "__main__":
    cases(*map(Path, sys.argv[1:3]))
