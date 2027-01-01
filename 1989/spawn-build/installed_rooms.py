"""Whole logical UnityFS readback for the development game's standalone room mod.
Enabling/disabling one mod must not remove the built-in settings pages or quiet boot.
Recreate the observer-free scenes from the pinned stock game, not from the manager's
recipes. Block compression can differ without altering a single logical payload byte.
"""
import hashlib
import re
from pathlib import Path
import sys


def logical_digest(raw, rows, banks, replacements):
    """Hash the unpacked payload with only the named banks replaced, including gaps.
    Return its expected directory as well: identical bytes at a wrong offset must fail.
    """
    from recipe import expand
    assert replacements.keys() <= banks.keys()
    total = rows[-1][0] + rows[-1][2]
    def update(lo, hi):
        assert 0 <= lo <= hi <= total
        for pos, at, length, packed, flags in rows:
            if pos >= hi: break
            if pos + length <= lo: continue
            block = expand(raw[at:at+packed], flags & 63, length)
            h.update(block[max(0,lo-pos):min(length,hi-pos)])
    h = hashlib.sha256()
    changed = {}; shift = end = 0
    for name, (at, length) in sorted(banks.items(), key=lambda b: b[1][0]):
        assert end <= at <= at + length <= total
        size = length
        if name in replacements:
            update(end, at); h.update(replacements[name]); size = len(replacements[name]); end = at + length
        changed[name] = (at + shift, size)
        shift += size - length
    update(end, total)
    return changed, h.hexdigest()


def verify(stock, original, installed, enabled):
    from recipe import directory, read, select
    from selector import COMMON, author_banks, apply_edits
    from survey import Level
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root/'game-settings'), str(root/'world-settings')]
    from menu_scene import author as menu_page
    from signed_defaults import quiet_bank
    data, _ = select(original, re.compile(r'level0|sharedassets0\.assets|globalgamemanagers'))
    level = Level(stock, original); level.title_common = read(data[COMMON])
    changes = {}
    if enabled:
        ops, _ = author_banks(level, data['level0'], level.sf, data[COMMON], witness=False)
        for name, edits in ops.items():
            base = level.sf.reader.bytes if name == 'level1' else data[name]
            changes[name] = bytes(apply_edits(base, edits))
    installed_title=select(installed,re.compile('level0'))[0]['level0']
    for marker in (b'roto1989-game://settings/gss',b'1989 GSS receivers',b'1989 Grandpa room 3'):
        assert (marker in installed_title)==enabled, 'Wrong GSS control in installed title'
    title = changes.get('level0', data['level0'])
    changes['level0'] = bytes(apply_edits(title, menu_page(level, title)))
    changes['globalgamemanagers'] = quiet_bank(data['globalgamemanagers'])
    expected = logical_digest(original, *directory(original)[2:], changes)
    actual = logical_digest(installed, *directory(installed)[2:], {})
    assert actual[0] == expected[0], 'Installed UnityFS bank directory differs from the composed game'
    assert actual[1] == expected[1], 'Installed UnityFS contents differ from the composed game'
    return {'banks':len(actual[0]), 'logicalSha256':actual[1]}
