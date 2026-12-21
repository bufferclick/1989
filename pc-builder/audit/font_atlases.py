"""Inspect the exporter’s actual font/atlas/material references, not just script GUIDs."""

import hashlib
import re
import sys
import zipfile
from pathlib import PurePosixPath


REF = re.compile(r"\{fileID: (-?\d+)(?:, guid: ([a-f0-9]{32}), type: \d+)?\}")


def audit(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        guids = {}
        for p in names:
            if p.startswith("Assets/") and p.endswith(".meta"):
                guid = re.search(rb"(?m)^guid: (\w{32})", z.read(p))
                if guid:
                    guids[guid[1].decode()] = p[:-5]
        fonts = sorted(n for n in names if n.startswith("Assets/Resources/fonts & materials/") and n.endswith(".asset"))
        for p in fonts:
            data = z.read(p)
            text = data.decode("utf-8-sig").replace("\r", "")
            def value(key, text=text):
                m = re.search(r"(?m)^  " + key + r": *([^\n]*)", text)
                return m[1] if m else "absent"
            def target(raw, owner=p):
                ref = REF.fullmatch(raw)
                if not ref: return raw
                resolved = guids.get(ref[2],"missing:"+str(ref[2])) if ref[2] else owner if ref[1]!='0' else 'null'
                return ref[1]+":"+resolved
            atlas = re.search(r"(?m)^  m_AtlasTextures:[^\n]*\n((?:  - [^\n]+\n)*)",text)
            refs = [] if not atlas else [target(a[4:]) for a in atlas[1].splitlines()]
            mat = target(value('m_Material'))
            mp = mat.partition(':')[2]
            mt = z.read(mp).decode('utf-8-sig').replace('\r','') if mp in names else text
            tex = re.search(r'- _MainTex:\n +m_Texture: (\{[^}]+\})', mt)
            print('::notice title=Font inputs::',PurePosixPath(p).name, hashlib.sha256(data).hexdigest(), 'population',value('m_AtlasPopulationMode'),'clear',value('m_ClearDynamicDataOnBuild'),'size',value('m_AtlasWidth'),value('m_AtlasHeight'),'glyphs',text.count('  - m_Index:'),'chars',text.count('  - m_ElementType:'),'atlas',refs,'material',mat,'mainTex',target(tex[1],mp) if tex else 'absent','source',target(value('m_SourceFontFile')),'sourceEditor',target(value('m_SourceFontFile_EditorRef')))
        print('::notice title=Related atlas or source files::',sorted(n for n in names if not n.endswith('.meta') and n.startswith('Assets/') and ('atlas' in n.lower() and 'sdf' in n.lower() or n.lower().endswith(('.ttf','.otf')))))


if __name__ == '__main__':
    audit(sys.argv[1])
