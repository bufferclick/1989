"""Build the standalone Granny Spawn Selector project for the compatible test host.

Use the same project metadata, limits and deterministic .roto writer as the shipped
editor. Its stable slot allowlist stays unchanged: 26.14 cannot apply this effect.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '1989roto/tools'))
import compiler
import projects

SLOT = 'overlay/options/granny-spawn.json'
ROOMS = ['basement', 'living-room', 'bedroom', 'middle-floor']
PROJECT = ROOT / '1989roto/Granny-Spawn-Selector.1989project'


def build(project, output):
    p = projects.load(project)
    _, meta = projects.validate(p)
    if (p['schema'] != 2 or p['appName'] or p['iconFile'] or p['bundleId'] != projects.DEFAULT_ID
            or p['apkName'] != 'MyCoolMod.apk'):
        raise ValueError('The standalone selector does not change game branding.')
    source = Path(p['modFolder'])
    projects.regular(source)
    if compiler.read_meta(source) != meta:
        raise ValueError('The project and source must describe the same mod and bundle UUID.')
    parts = compiler.read_parts(source)
    if len(parts) != 1 or parts[0][0] != SLOT:
        raise ValueError('The selector must contain only its four-room control.')
    body = parts[0][1]
    if len(body) > 1024 or json.loads(body) != {'rooms': ROOMS}:
        raise ValueError('Use exactly the four supported rooms, in stop order.')
    return compiler.write_archive(compiler.checked_output(source.resolve(), output), meta, parts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.project, args.output)
