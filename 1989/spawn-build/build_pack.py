"""Build the first-party selector using the normal project compiler (26.15+).
Keep the independently authored project metadata, library icon and gameplay slot
in sync. In particular, artwork must not become a game launcher override.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '1989roto/tools'))
import compiler
import projects

SLOT, ROOMS = projects.ROOM_SELECTOR, projects.ROOMS
PROJECT = ROOT / '1989roto/Granny-Spawn-Selector.1989project'


def build(project, output):
    p = projects.load(project)
    _, meta = projects.validate(p)
    if (p['schema'] != 2 or p['appName'] or p['iconFile'] or p['bundleId'] != projects.DEFAULT_ID
            or p['apkName'] != 'MyCoolMod.apk'):
        raise ValueError('The standalone selector does not change game branding.')
    original, parts = projects.source(p['modFolder'])
    if original != meta:
        raise ValueError('The project and source must describe the same mod and bundle UUID.')
    if set(parts) != {SLOT, projects.LIBRARY_ICON}:
        raise ValueError('Expected only the room selector and library artwork.')
    return projects.build(p, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.project, args.output)
