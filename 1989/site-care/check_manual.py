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
        self.sections = []
        self.chapters = []
        self.ai_text = []
        self.ai = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section':
            chapter = attrs.get('data-chapter')
            self.sections.append(chapter)
            if chapter: self.chapters.append(chapter)
        if tag == 'code' and attrs.get('id') == 'complete-ai-text':
            self.ai = True
        if tag == 'pre' and 'authoring' in self.sections:
            self.pre = True
            self.blocks.append('')

    def handle_endtag(self, tag):
        if tag == 'section': self.sections.pop()
        if tag == 'code': self.ai = False
        if tag == 'pre':
            self.pre = False

    def handle_data(self, text):
        if self.ai: self.ai_text.append(text)
        if self.pre:
            self.blocks[-1] += text


def check():
    html = (GUIDES / 'authoring/index.html').read_text()
    manual = (GUIDES / 'authoring/offline-guide.txt').read_text()
    for page in [html, manual, (GUIDES / 'index.html').read_text(), (GUIDES / 'publishing/index.html').read_text()]:
        assert 'Signed in but can’t submit?' not in page and '/ops/SUBMISSIONS.md' not in page
    parser = CodeBlocks()
    parser.feed(html)
    chapters = ['authoring','format','install','testing','publishing']
    assert parser.chapters == chapters
    expected_ai = (ROOT / '1989roto/Ai knowledge.readme').read_bytes()
    for page in ('ai/index.html', 'index.html'):
        book = CodeBlocks(); book.feed((GUIDES / page).read_text())
        assert ''.join(book.ai_text).encode('utf-8') == expected_ai, page
        if page == 'index.html': assert book.chapters == chapters + ['mobile-signing','ai']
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
        packer=ROOT/'1989roto/tools/compiler.py'
        assert 'compiler.py --init-id' in manual
        subprocess.run([sys.executable,packer,'--init-id',project],check=True)
        bundle=json.loads((project/'roto.json').read_text())['bundleUuid']
        subprocess.run([sys.executable, packer, project, output], check=True)
        with zipfile.ZipFile(output) as pack:
            assert pack.comment.decode()=='1989.bundle/1:'+bundle
            assert pack.namelist() == ['manifest.json', path] and pack.testzip() is None
            data = pack.read(path)
            assert data == payload.encode('utf-8') and json.loads(data) == {'multiplier': 0.5}
            meta = json.loads(pack.read('manifest.json'))
            assert meta == dict(schema=1, **json.loads(identity), files=[
                dict(path=path, bytes=len(data), sha256=sha256(data).hexdigest())])
            assert meta['id'] == 'example.soft-fall' and meta['title'] == 'Soft Fall'
    from check_guide_only import check as check_copied_guide
    check_copied_guide(GUIDES/'ai/author-prompt.txt')
    print('The HTML tutorial and offline manual build the documented Soft Fall pack; the AI prompt matches its source.')


if __name__ == '__main__':
    check()
