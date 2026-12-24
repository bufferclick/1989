"""The Android launch flag belongs to application/meta-data, not an arbitrary
string-pool hit, an activity, the launch theme, or a resource reference."""
import struct
import unittest
from android_splash import KEY, NS, recipe, setting


def manifest(values=(0xffffffff,), kind=18):
    strings=['manifest','application','activity','meta-data',NS,'name','value',KEY,'other-setting'];pool=bytearray();offsets=[]
    for s in strings:offsets.append(len(pool));pool+=struct.pack('<H',len(s))+s.encode('utf-16-le')+bytes(2)
    pool+=bytes(-len(pool)%4);start=28+4*len(strings);body=bytearray(struct.pack('<7I',0x1c0001,start+len(pool),len(strings),0,0,start,0)+struct.pack('<9I',*offsets)+pool)
    def tag(n,attrs=(),end=False):
        i=strings.index(n);ext=struct.pack('<2I',0xffffffff,i)
        if not end:ext+=struct.pack('<6H',20,20,len(attrs),0,0,0)+b''.join(struct.pack('<3IHBBI',4,k,0xffffffff,8,0,t,v) for k,t,v in attrs)
        body.extend(struct.pack('<HHIII',0x103 if end else 0x102,16,len(ext)+16,1,0xffffffff)+ext)
    def meta(key,t,value):tag('meta-data',[(5,3,key),(6,t,value)]);tag('meta-data',end=True)
    tag('manifest');tag('application');tag('activity');meta(7,18,0xffffffff);tag('activity',end=True);meta(8,18,0xffffffff)
    for value in values: meta(7,kind,value)
    tag('application',end=True);tag('manifest',end=True);return struct.pack('<2I',0x80003,len(body)+8)+body


class SplashFlag(unittest.TestCase):
    def test_only_exact_application_flag(self):
        src=manifest();r=recipe(src);at=r['at'];self.assertEqual(r['stock'],-1)
        changed=src[:at]+bytes(4)+src[at+4:];self.assertEqual(setting(changed),(at,0));self.assertEqual(changed,manifest(values=(0,)))
    def test_refuses_missing_duplicate_off_and_nonboolean(self):
        for f in [manifest(()),manifest((1,1)),manifest((0,)),manifest((7,),kind=3),manifest()[:-1]]:
            with self.subTest(),self.assertRaises(ValueError):recipe(f)


if __name__=='__main__':unittest.main()
