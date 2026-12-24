"""The actual stable handoff. Previews and daily-manager tags are not predecessors."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent

def edition_code(version):
    if not re.fullmatch(r'\d{2}\.[1-9]\d{0,2}', version, re.ASCII):
        raise ValueError('Invalid player edition')
    year, minor = map(int, version.split('.'))
    return 1000 * year + minor


def pair():
    old = (HERE/'previous-stable.txt').read_text().strip()
    new = (HERE.parent/'version.txt').read_text().strip()
    if edition_code(old) >= edition_code(new):
        raise ValueError('The player must advance the previous stable edition')
    return old, new


def library_label(edition, title, creator, state):
    parts = [title, 'By ' + creator, state] if edition_code(edition) >= 26015 else [title, state]
    return ', '.join(parts)
