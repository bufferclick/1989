import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
import pack

class PublicZip(unittest.TestCase):
    def test_exact_runtime_tree_only(self):
        source = pack.ROOT
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); site = root/'web/dist'; out=root/'zips'
            shutil.copytree(source/'web/dist',site)
            shutil.copy2(source/'web/package.json',root/'web/package.json'); edition=json.loads((root/'web/package.json').read_text())['version']
            # Never publish this fixture. Its bytes only exercise the packer's shipping boundaries.
            feed = json.loads((site/'updates/latest.json').read_text()); name = feed['apk']; payload = b'test bytes only'; (site/name).write_bytes(payload)
            (site/'updates').mkdir(exist_ok=True); (site/'updates/latest.json').write_text(json.dumps(dict(feed,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())))
            pack.ROOT=root
            try:
                with contextlib.redirect_stdout(io.StringIO()):pack.pack(out)
                with zipfile.ZipFile(out/f"1989roto-{edition}.zip") as z:
                    self.assertEqual(z.read(name),payload);self.assertIn('mods/index.html',z.namelist());self.assertNotIn('publisher.html',z.namelist())
                (site/'publisher.html').write_text('must not ship')
                with self.assertRaisesRegex(ValueError,'Unexpected or missing file'):pack.pack(out)
                (site/'publisher.html').unlink();(site/name).write_bytes(b'wrong')
                with self.assertRaisesRegex(ValueError,'Wrong APK bytes'):pack.pack(out)
            finally:pack.ROOT=source

if __name__=='__main__':unittest.main()
