"""Non-shipping timing trial: retime only the resolved Days.FadeSpeedText and three known bed clips.
No executable, control state, level selection, game clock or account behaviour change. The input game stays intact.
"""
import base64,copy,io,json,os,re,shutil,struct,subprocess,sys,tempfile,zipfile
from pathlib import Path
from recipe import ASSET,stock_zip,directory,patched_header,select,expand,read,require,sha
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
from UnityPy.helpers.TypeTreeNode import TypeTreeNode

HERE=Path(__file__).resolve().parents[1];unpack=base64.b64decode

def changed_scene(z,raw,wake):
    _,_,rows,banks=directory(raw);chunks,_=select(raw,re.compile(r'level1|globalgamemanagers\.assets'));sf=read(chunks['level1'])
    d=sf.objects[26563];m=d.parse_monobehaviour_head();require(sf.objects[m.m_GameObject.m_PathID].peek_name()=='Days','Wrong scene node')
    lib=sf.externals[m.m_Script.m_FileID-1].path.split('/')[-1];desc=read(chunks[lib]).objects[m.m_Script.m_PathID].read();require((desc.m_AssemblyName,desc.m_ClassName)==('Assembly-CSharp','Days'),'Wrong component schema')
    tt=TypeTreeGenerator('2022.3.62f2');md,=[n for n in z.namelist() if n.endswith('/global-metadata.dat')];tt.load_il2cpp(z.read('lib/arm64-v8a/libil2cpp.so'),z.read(md));tt.set_add_mono_behaviour_root_nodes(True)
    node=TypeTreeNode.from_list([TypeTreeNode(v.m_Level,v.m_Type,v.m_Name,0,0,m_MetaFlag=v.m_MetaFlag) for v in tt.get_nodes('Assembly-CSharp','Days')]);fields=d.read_typetree(nodes=node,check_read=True);before=d.get_raw_data();require(d.save_typetree(copy.deepcopy(fields),nodes=node)==before and fields['FadeSpeedText']==2.5,'Schema round-trip failed');fields['FadeSpeedText']=25.;after=d.save_typetree(fields,nodes=node)
    diffs=[i for i in range(0,len(before),4) if before[i:i+4]!=after[i:i+4]];require(len(diffs)==1 and before[diffs[0]:diffs[0]+4]==struct.pack('<f',2.5) and after[diffs[0]:diffs[0]+4]==struct.pack('<f',25),'Expected a single authored timing field');at=banks['level1'][0]+d.byte_start+diffs[0]
    segments={x['sourceAt']:x for x in wake['blocks']};headers=[];out=io.BytesIO();changed=False
    for pos,phys,u,c,bits in rows:
        packed=raw[phys:phys+c];day=pos<=at<pos+u
        if not day and phys not in segments:out.write(packed);continue
        headers.append(dict(pos=pos,layout=[u,c,bits]));data=bytearray(expand(packed,bits&63,u));clip=segments.get(phys)
        if clip:
            require(sha(data)==clip['before'],'Wrong clip block')
            for op in ('time','slope'):
                for (idx,) in struct.iter_unpack('<H',unpack(clip[op])):
                    i=idx*4;f,=struct.unpack_from('<f',data,i);struct.pack_into('<f',data,i,f/10 if op=='time' else f*10)
            require(sha(data)==clip['after'],'Wrong clip edits')
        if day:
            i=at-pos;require(data[i:i+4]==struct.pack('<f',2.5),'Wrong source field');data[i:i+4]=struct.pack('<f',25);changed=True
        out.write(data)
    require(changed,'No Days timing field');return unpack(patched_header(raw,headers))+out.getvalue()

def make(apk,dest,edit=changed_scene):
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0';wake=json.loads((HERE/'mod-studio/app/src/main/recipes/wake.json').read_text());renames=json.loads((HERE/'title-build/app/src/main/assets/profile.json').read_text())['renames']
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp,stock_zip(apk) as z:
        temp=Path(temp);unsigned=temp/'unsigned.apk';aligned=temp/'aligned.apk';key=temp/'trial.p12'
        with zipfile.ZipFile(unsigned,'x') as w:
            for e in z.infolist():
                if re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|EC|DSA)|SIG-[^/]+)',e.filename,re.I):continue
                fresh=zipfile.ZipInfo(e.filename,e.date_time);fresh.compress_type=e.compress_type
                if e.filename==ASSET:w.writestr(fresh,edit(z,z.read(e),wake))
                elif e.filename in renames:
                    b=bytearray(z.read(e));
                    for i,a,v in renames[e.filename]:
                        a,v=unpack(a),unpack(v);require(len(a)==len(v) and b[i:i+len(a)]==a,'Package rename mismatch');b[i:i+len(a)]=v
                    w.writestr(fresh,b)
                else:
                    with z.open(e) as r,w.open(fresh,'w') as f:shutil.copyfileobj(r,f,1024*1024)
        subprocess.run([tools/'zipalign','-P','16','4',unsigned,aligned],check=True);env={**os.environ,'TRIAL_PW':os.urandom(18).hex()}
        subprocess.run(['keytool','-genkeypair','-noprompt','-keystore',key,'-storetype','PKCS12','-storepass:env','TRIAL_PW','-alias','trial','-keyalg','RSA','-keysize','2048','-validity','2','-dname','CN=Timing test only'],env=env,check=True)
        subprocess.run([tools/'apksigner','sign','--ks',key,'--ks-pass','env:TRIAL_PW','--out',dest,aligned],env=env,check=True);subprocess.run([tools/'apksigner','verify',dest],check=True)

if __name__=='__main__':make(Path(sys.argv[1]),Path(sys.argv[2]))
