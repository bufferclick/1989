"""Resolve Unity's Android application metadata switch in the pinned stock manifest.
Only the ordinary unity.splash-enable boolean is eligible. Don't remove a launch screen,
rewrite the Unity engine or guess at unrelated resource entries if that switch is absent.
"""
import hashlib
import struct

KEY = 'unity.splash-enable'
NS = 'http://schemas.android.com/apk/res/android'


def setting(src):
    u32 = lambda at: struct.unpack_from('<I', src, at)[0]
    u16 = lambda at: struct.unpack_from('<H', src, at)[0]
    def need(ok, why):
        if not ok: raise ValueError(why)
    pool = 8
    need(u32(0) == 0x80003 and u32(4) == len(src) and u32(pool) == 0x1c0001, 'Unexpected manifest header')
    count, styles, flags, start, _ = struct.unpack_from('<5I', src, pool + 8)
    end = pool + u32(pool+4)
    need(count <= 8192 and not styles and not flags & 256 and start == 28+4*count and end <= len(src), 'Unexpected stock UTF-16 pool')
    def text(index):
        need(index < count, 'Invalid string index')
        pos = pool+start+u32(pool+28+4*index);size = u16(pos)
        need(size < 32768 and pos+4+size*2 <= end, 'Invalid stock manifest string')
        return src[pos+2:pos+2+size*2].decode('utf-16-le')
    pos=end; stack=[]; hits=[]
    while pos < len(src):
        kind, header, size=struct.unpack_from('<HHI',src,pos)
        need(8<=header<=size<=len(src)-pos,'Invalid manifest chunk')
        if kind==0x102:
            need(header==16 and size>=36,'Invalid start element'); ext=pos+16
            tag=text(u32(ext+4)); first,stride,n=struct.unpack_from('<3H',src,ext+8)
            need(first>=20 and stride==20 and ext+first+n*stride<=pos+size,'Invalid element attributes')
            if stack==['manifest','application'] and tag=='meta-data':
                attrs={text(u32(a+4)): a for a in range(ext+first,ext+first+n*stride,stride) if u32(a)!=0xffffffff and text(u32(a))==NS}
                name,value=attrs.get('name'),attrs.get('value')
                if name is not None and u32(name+12)==0x03000008 and text(u32(name+16))==KEY:
                    need(value is not None and u32(value+12)==0x12000008 and u32(value+8)==0xffffffff and u32(value+16) in (0,1,0xffffffff),'Expected a typed Android splash boolean')
                    hits.append((value+16,u32(value+16)))
            stack.append(tag)
        elif kind==0x103:
            need(header==16 and size>=24 and stack and stack.pop()==text(u32(pos+20)),'Unbalanced manifest tags')
        pos+=size
    need(not stack and len(hits)==1,'No unique Android application metadata boolean named '+KEY)
    return hits[0]


def recipe(src):
    at,value=setting(src)
    if not value:raise ValueError('The original Android splash is already off')
    edited=src[:at]+bytes(4)+src[at+4:]
    if setting(edited)!=(at,0):raise ValueError('Android splash setting failed read-back')
    return dict(key=KEY,manifest=hashlib.sha256(src).hexdigest(),at=at,stock=value if value==1 else -1)
