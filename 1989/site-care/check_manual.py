"""Compile what the author can actually copy from the built, no-JavaScript tutorial."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
GUIDES = ROOT / '1989roto/web/dist/guide'


class CodeBlocks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []
        self.pre = False

    def handle_starttag(self, tag, attrs):
        if tag == 'pre':
            self.pre = True
            self.blocks.append('')

    def handle_endtag(self, tag):
        if tag == 'pre':
            self.pre = False

    def handle_data(self, text):
        if self.pre:
            self.blocks[-1] += text


def check():
    html = (GUIDES / 'authoring/index.html').read_text()
    manual = (GUIDES / 'authoring/offline-guide.txt').read_text()
    parser = CodeBlocks()
    parser.feed(html)
    identity, payload = (s for s in parser.blocks if s.lstrip().startswith('{'))
    path = 'overlay/world/gravity.json'
    assert identity in manual and payload in manual and path in manual
    assert (GUIDES / 'ai/author-prompt.txt').read_bytes() == (ROOT / '1989roto/Ai knowledge.readme').read_bytes()
    with tempfile.TemporaryDirectory() as t:
        project = Path(t) / 'Soft-Fall'
        (project / path).parent.mkdir(parents=True)
        (project / 'roto.json').write_text(identity, encoding='utf-8')
        (project / path).write_text(payload, encoding='utf-8')
        output = project.with_suffix('.roto')
        subprocess.run([sys.executable, ROOT / '1989roto/tools/compiler.py', project, output], check=True)
        with zipfile.ZipFile(output) as pack:
            assert pack.namelist() == ['manifest.json', path] and pack.testzip() is None
            data = pack.read(path)
            assert data == payload.encode('utf-8') and json.loads(data) == {'multiplier': 0.5}
            meta = json.loads(pack.read('manifest.json'))
            assert meta == dict(schema=1, **json.loads(identity), files=[
                dict(path=path, bytes=len(data), sha256=sha256(data).hexdigest())])
            assert meta['id'] == 'example.soft-fall' and meta['title'] == 'Soft Fall'
    print('The HTML tutorial and offline manual build the documented Soft Fall pack; the AI prompt matches its source.')


if __name__ == '__main__':
    check()
