"""List the PC release resources without running the PC game."""
from collections import Counter
from pathlib import PurePosixPath
import sys
import zipfile


def note(title, lines):
    text = '\n'.join(map(str, lines))
    print('::notice title=' + title + '::' + text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A'))


with zipfile.ZipFile(sys.argv[1]) as archive:
    files = sorted(n.filename for n in archive.infolist() if not n.is_dir())
    note('File types', Counter(PurePosixPath(f).suffix.lower() for f in files).most_common(80))
    note('Top directories', Counter('/'.join(f.split('/')[:2]) for f in files).most_common(80))
    note('First files', files[:120])
    ui = [f for f in files if any(x in f.lower() for x in ['menu','ui/', 'shop','troph','achiev','lang','locale','font','setting','credit','config','difficulty','readme','license'])]
    note('UI count', [len(ui)])
    for i in range(0, min(2400, len(ui)), 120):
        note(f'UI resources {i}', ui[i:i+120])
