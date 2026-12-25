"""Reconstitute the owner integration using ONLY allowlisted file blocks in the TXT.
Generate two different visual probes, inspect their actual GLB tables and reject a
bad rig. Unity animation and Android gameplay have separate tests, never implied here.
"""
import hashlib,json,re,struct,subprocess,sys,tempfile
from pathlib import Path

EXPECTED={'Android/SkinDocuments.java','Runtime/Buffer.Roto.Textures.asmdef','Runtime/GrannyTextures.cs','Runtime/GrannySkinTarget.cs','Runtime/RiggedSkin.cs','Runtime/TexturesButton.cs','Editor/ExportSkinRig.cs','Authoring/build_skin.py','Authoring/mobile_rig.py','Tests/VisualContract.cs','Tests/make_skin.py','Tests/Buffer.Roto.Textures.Tests.asmdef'}


def unpack(data):
    magic,ver,n,j,typ=struct.unpack_from('<4sIIII',data);assert (magic,ver,n,typ)==(b'glTF',2,len(data),0x4e4f534a)
    doc=json.loads(data[20:20+j]);k,t=struct.unpack_from('<II',data,20+j);body=data[j+28:];assert t==0x004e4942 and k==len(body);return doc,body


def check(text):
    files=re.findall(r'^BEGIN OWNER FILE: ([^\n]+)\n(.*?)^END OWNER FILE$',text,re.S|re.M)
    assert {n for n,_ in files}==EXPECTED and len(files)==len(EXPECTED)
    with tempfile.TemporaryDirectory() as d:
        home=Path(d)
        for n,b in files:
            (home/n).parent.mkdir(parents=True,exist_ok=True);(home/n).write_bytes(b.encode());assert hashlib.sha256(b.encode()).hexdigest() in text
        ident=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];bind=ident.copy();local=ident.copy();bind[13]=-1;local[13]=1
        bones=[dict(name='Root',parent=-1,local=ident,inverseBind=ident),dict(name='Tip',parent=0,local=local,inverseBind=bind)]
        def save(): (home/'rig.json').write_text(json.dumps(dict(format='1989.skin-rig/1',bones=bones)))
        save()
        def run(program,*args,ok=True):
            p=subprocess.run([sys.executable,'-I','-S',program,*args],cwd=home,capture_output=True,text=True,timeout=8);assert (p.returncode==0)==ok,p.stderr
        def points(style):
            f=style+'.glb';run('Authoring/build_skin.py','rig.json',f,'--probe',style);doc,b=unpack((home/f).read_bytes());assert doc['skins'][0]['joints']==[0,1]
            prim,=doc['meshes'][0]['primitives'];assert prim['mode']==4 and set(prim['attributes'])=={'POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0'}
            def col(i,typ):
                a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];rows=list(struct.iter_unpack(typ,b[v['byteOffset']:v['byteOffset']+v['byteLength']]));assert len(rows)==a['count'];return rows
            joints=col(prim['attributes']['JOINTS_0'],'<4B');assert {row[0] for row in joints}=={0,1};assert col(doc['skins'][0]['inverseBindMatrices'],'<16f')==[tuple(ident),tuple(bind)]
            pos=col(prim['attributes']['POSITION'],'<3f');assert len(pos)==len(joints) and len(pos)>6;return pos
        narrow,wide=points('narrow'),points('wide');assert len(narrow)==len(wide) and max(abs(x) for x,_,_ in wide)>2*max(abs(x) for x,_,_ in narrow)
        run('Tests/make_skin.py','fixture.bytes');d,_=unpack((home/'fixture.bytes').read_bytes());assert d['skins'][0]['joints']==[1,0]
        bones[1]['parent']=1;save();run('Authoring/build_skin.py','rig.json','bad.glb','--probe','wide',ok=False);assert not (home/'bad.glb').exists()
    print('Complete TXT recreated 12 owner source files and two distinguishable GLBs, with real joint tables and inverse binds. Not an Android gameplay result.')

if __name__=='__main__':check(Path(sys.argv[1]).read_text())
