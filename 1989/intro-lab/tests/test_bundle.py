"""Synthetic UnityFS and serialized clip fixtures; no game files or Android device required."""
import base64,re,struct,sys,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bundle import plan,header
from markers import pulse_clip
from recipe import directory,select,expand,sha
from scene import apply_edits
import lz4.block
from UnityPy.helpers.UnityVersion import UnityVersion
from UnityPy.helpers.Tpk import get_typetree_node
from UnityPy.helpers.TypeTreeHelper import read_typetree
from UnityPy.streams import EndianBinaryReader


def fixture():
    # Bank begins mid-block and ends at a block boundary in this fixture.
    banks={'level0':b'abcd','level1':b'0123456789abcdef0123','level2':b'ABCDEFGH'};joined=b''.join(banks.values());rows=[];packed=[]
    for i in range(0,len(joined),8):
        data=joined[i:i+8];c=lz4.block.compress(data,store_size=False);rows.append((len(data),len(c),3));packed.append(c)
    tab=bytes(16)+struct.pack('>I',len(rows))+b''.join(struct.pack('>IIH',*r) for r in rows)+struct.pack('>I',len(banks));at=0
    for name,b in banks.items():tab+=struct.pack('>QQI',at,len(b),0)+name.encode()+b'\0';at+=len(b)
    prefix=b'UnityFS\0'+struct.pack('>I',8)+b'5.x.x\0'+b'2022.3.62f2\0';n=len(prefix);h=bytearray(prefix+bytes(20));c=lz4.block.compress(tab,store_size=False);h+=bytes(-len(h)%16)+c;h+=bytes(-len(h)%16);struct.pack_into('>QIII',h,n,len(h)+sum(map(len,packed)),len(c),len(tab),0x243);return bytes(h)+b''.join(packed),banks


class Tests(unittest.TestCase):
    def test_edits_spanning_block_and_boundary(self):
        raw,banks=fixture();ops={'level1':[(3,3,b'XYZW'),(20,0,b'tail')]};rows,growth=plan(raw,ops);by={r['sourceAt']:r for r in rows};out=bytearray(header(raw,rows,growth));self.assertEqual(growth,{'level1':5})
        for _,at,n,c,bits in directory(raw)[2]:
            block=raw[at:at+c];r=by.get(at)
            if r:
                block=apply_edits(expand(block,bits&63,n),[(p,k,base64.b64decode(v)) for p,k,v in r['edits']]);self.assertEqual(sha(block),r['after'])
            out.extend(block)
        got,_=select(bytes(out),re.compile('level[012]'));self.assertEqual(got,banks|{'level1':b'012XYZW6789abcdef0123tail'})

    def test_only_public_pulses_on_a_stationary_child(self):
        version=UnityVersion.from_str('2022.3.62f2');sf=SimpleNamespace(version=version);schedule=[(.001,0.),(.008,1.)]
        data=pulse_clip(sf,schedule,'1989 intro edge');t=read_typetree(get_typetree_node(74,version),EndianBinaryReader(data,endian='<'),as_dict=True,assetsfile=None,byte_size=len(data),check_read=True)
        self.assertTrue(t['m_Legacy']);self.assertEqual(t['m_WrapMode'],1);self.assertEqual(t['m_PositionCurves'][0]['path'],'');self.assertFalse(t['m_FloatCurves'] or t['m_PPtrCurves']);self.assertEqual([(e['functionName'],e['floatParameter']) for e in t['m_Events']],[('set_value',0.),('set_value',1.)])

if __name__=='__main__':unittest.main()
