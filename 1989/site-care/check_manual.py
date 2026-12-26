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

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section':
            chapter = attrs.get('data-chapter')
            self.sections.append(chapter)
            if chapter: self.chapters.append(chapter)
        if tag == 'pre' and 'authoring' in self.sections:
            self.pre = True
            self.blocks.append('')

    def handle_endtag(self, tag):
        if tag == 'section': self.sections.pop()
        if tag == 'pre':
            self.pre = False

    def handle_data(self, text):
        if self.pre:
            self.blocks[-1] += text


def check():
    html = (GUIDES / 'index.html').read_text()
    manual = (GUIDES / '1989-guide.txt').read_text()
    for alias in ('authoring/offline-guide.txt','ai/author-prompt.txt'):
        assert (GUIDES/alias).read_bytes()==manual.encode()
    volume=json.loads((ROOT/'1989roto/web/handbook/source-volume.json').read_bytes());data=(GUIDES/'1989-guide.txt').read_bytes()
    at=data.index(('\nSOURCE VOLUME — '+volume['revision']+'\n').encode());count=0
    for group in volume['groups']:
        for f in group['files']:
            path=f['path'];header=f"BEGIN SOURCE: {path} ({f['bytes']} UTF-8 bytes; sha256 {f['sha256']})\n".encode();start=data.index(header,at)+len(header);end=start+f['bytes']
            assert data[start:end]==f['body'].encode() and sha256(data[start:end]).hexdigest()==f['sha256'];tail=f'\nEND SOURCE: {path}\n'.encode();assert data.startswith(tail,end);at=end+len(tail);count+=1
    assert count>=100 and data[at:].strip()==b'';print(f'Read back {count} pinned source files from the downloadable TXT.')
    for page in (html,manual):
        assert '/ops/SUBMISSIONS.md' not in page
        assert 'Custom Theme Songs' in page and 'Unity maintainer integration sample' in page
    parser = CodeBlocks();parser.feed(html)
    assert len(parser.chapters)==len(set(parser.chapters))>=35 and html.index('Download entire guide as .txt')<html.index('data-chapter=')
    identity, payload = (s for s in parser.blocks if s.lstrip().startswith('{'))
    path = 'overlay/world/gravity.json'
    assert identity in manual and payload in manual and path in manual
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
    check_copied_guide(GUIDES/'1989-guide.txt')
    print('The HTML tutorial and offline manual build the documented Soft Fall pack; the same complete download builds Practice without the checkout.')


if __name__ == '__main__':
    check()
