"""First-party, data-only sign-time visual adapter for the pinned Mobile 1.3.3.
Append a private low-poly Mesh, never replace the shared stock mesh. Only the living
renderer can be redirected to it. No downloaded script, component, URL or file offset.
"""
import argparse, copy, json, os, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE/'spawn-lab'), str(HERE/'intro-lab'), str(HERE/'spawn-build'), str(HERE/'host/unity-samples/Textures/Authoring')]
from selector import Bank, COMMON, Level, xy
from markers import empty, child, element, encode
from recipe import ASSET, STOCK, directory, stock_zip, select, read, b64, one, require
from scene import ref, apply_edits
from bundle import plan, header, pack_reservation
from positions import starts, param, bank_start
from mobile_rig import LIVE, inspect
from splices import compose, retained_interval

# This compact sign-time profile is deliberately smaller than the editable runtime.
VERTICES, INDICES = 4096, 24576
ATLAS_BYTES = 1024*1024*4
URI = 'roto1989://app.buffer.n1989.player/textures?profile=global&pad='.ljust(190, '0')


def button(level, data):
    bank = Bank(read(data), level)
    play = bank.named('UI/FirstPart/PlayB').read_typetree()
    parent = play['m_Father']['m_PathID']
    shop = bank.named('UI/FirstPart/ShopB').read()
    def component(go, kind):
        return one((o for p in bank.sf.objects[go].read_typetree()['m_Component']
                    for o in [bank.sf.objects[p['component']['m_PathID']]] if o.type.name == 'MonoBehaviour' and level.script(o)[1] == kind), kind)
    # Share Shop's top anchor and row. Keep the new control immediately to the
    # left of Shop rather than reflecting Play across the full canvas.
    source=bank.named('UI/FirstPart/ShopB').read_typetree();require(shop.m_Father.m_PathID==parent and source['m_AnchorMin']==source['m_AnchorMax']==xy(.5,1.),'Unexpected Shop anchor')
    at=source['m_AnchoredPosition'];width=abs(source['m_SizeDelta']['x']*source['m_LocalScale']['x']);height=abs(source['m_SizeDelta']['y']*source['m_LocalScale']['y']);layer=bank.sf.objects[shop.m_GameObject.m_PathID].read().m_Layer
    root,rect=bank.trans('1989 TEXTURES',parent,rect=True,layer=layer,m_AnchorMin=xy(.5,1.),m_AnchorMax=xy(.5,1.),m_Pivot=xy(.5,.5),m_AnchoredPosition=xy(at['x']-width-16,at['y']),m_SizeDelta=xy(width,height))
    im = component(shop.m_GameObject.m_PathID,'UnityEngine.UI.Image'); image=copy.deepcopy(level.typed(im))
    play_image = level.typed(component(play['m_GameObject']['m_PathID'],'UnityEngine.UI.Image'))
    require(image['m_Sprite']['m_PathID'] and image['m_Sprite'] != play_image['m_Sprite'], 'Expected a neutral frame, not the Play sprite')
    image.update(m_GameObject=ref(root), m_RaycastTarget=True)
    graphic = bank.insert(im,image); bank.component(root,bank.body('CanvasRenderer',m_GameObject=ref(root),m_CullTransparentMesh=True)); bank.component(root,graphic)
    btn = component(shop.m_GameObject.m_PathID,'UnityEngine.UI.Button'); value=copy.deepcopy(level.typed(btn)); value.update(m_GameObject=ref(root),m_TargetGraphic=ref(graphic),m_Interactable=True,m_Transition=1)
    nav=value['m_Navigation'];nav['m_Mode']=0
    for k in nav:
        if k.startswith('m_SelectOn'):nav[k]=ref(0)
    node=element(child(child(child(level.node(btn),'m_OnClick'),'m_PersistentCalls'),'m_Calls'))
    call=empty(node);call.update(m_TargetAssemblyTypeName='UnityEngine.Application, UnityEngine.CoreModule',m_MethodName='OpenURL',m_Mode=5,m_CallState=2);call['m_Arguments']['m_StringArgument']=URI
    value['m_OnClick']['m_PersistentCalls']['m_Calls']=[c for c in value['m_OnClick']['m_PersistentCalls']['m_Calls'] if c['m_MethodName'] in ('OnClickSound','set_volume')]+[call]; button_id=bank.insert(btn,value);bank.component(root,button_id)
    # Keep the stock frame's arrow clear; centre the text inside its caption area.
    label,_=bank.trans('Caption',rect,rect=True,layer=layer,m_AnchorMin=xy(.06,.08),m_AnchorMax=xy(.84,.92),m_Pivot=xy(.5,.5))
    font=component(bank.named('UI/FirstPart/ShopB/BuyText').read().m_GameObject.m_PathID,'TMPro.TextMeshProUGUI');text=copy.deepcopy(level.typed(font))
    require(text['m_text'].strip().upper()=='SHOP','Expected the title’s separate Shop lettering')
    text.update(m_GameObject=ref(label),m_text='TEXTURES',m_RaycastTarget=False,m_enableAutoSizing=True,m_fontSize=52.,m_fontSizeBase=52.,m_fontSizeMin=30.,m_fontSizeMax=52.,m_enableWordWrapping=False,m_HorizontalAlignment=2,m_VerticalAlignment=512,m_margin=dict.fromkeys('xyzw',0.))
    bank.component(label,bank.body('CanvasRenderer',m_GameObject=ref(label),m_CullTransparentMesh=True));bank.component(label,bank.insert(font,text))
    ops=bank.finish();written=read(bytes(apply_edits(data,ops)));o=written.objects[button_id];body=o.get_raw_data();require(body.count(URI.encode())==1,'Expected one local editor link');return ops,o.byte_start+body.index(URI.encode())


def buffers(common, data, mesh_id):
    original=common.sf.objects[mesh_id];m=original.read_typetree();node=common.node(original)
    require(original.type.name=='Mesh' and len(m['m_BindPose'])==39 and m['m_VertexData']['m_VertexCount']==4036 and len(m['m_SubMeshes'])==1 and m['m_IndexFormat']==0 and m['m_MeshCompression']==0 and m['m_StreamData']['size']==0,'Unexpected stock visual format')
    chans=m['m_VertexData']['m_Channels'];require([(i,c['stream'],c['offset'],c['dimension'],c['format']) for i,c in enumerate(chans) if c['dimension']] == [(0,0,0,3,0),(1,0,12,3,0),(4,1,0,2,0),(5,1,8,2,0),(12,2,0,4,0),(13,2,16,4,10)], 'Unknown skin vertex streams')
    require(not any(m['m_Shapes'].values()) and not any(v.get('m_NumItems',0) for v in m['m_CompressedMesh'].values() if isinstance(v,dict)), 'Unexpected shape data')
    vv=m['m_VertexData'];alloc=VERTICES*72;m.update(m_Name='1989 chosen visual',m_IndexBuffer=bytes(INDICES*2));vv.update(m_VertexCount=VERTICES,m_DataSize=bytes(alloc)+b'\xff'*(VERTICES*4))
    # Particles/Standard Unlit multiplies the sampled atlas by vertex colour.
    # Don't depend on a driver's attribute fallback. Keep the three existing
    # stream offsets; append a neutral UNorm8 RGBA stream to the private mesh.
    chans[3].update(stream=3,offset=0,dimension=4,format=2)
    for k in ('m_BakedConvexCollisionMesh','m_BakedTriangleCollisionMesh'):
        if k in m:m[k]=b''
    if 'm_VariableBoneCountWeights' in m:require(not any(m['m_VariableBoneCountWeights'].values()),'Unexpected variable weights')
    m['m_SubMeshes'][0].update(firstByte=0,indexCount=INDICES,firstVertex=0,baseVertex=0,vertexCount=VERTICES)
    body=encode(node,m,common.sf)
    def offset(holder,key):
        # Locate the field by a one-byte differential through the type writer,
        # never a guessed offset, search for zeros, or copy of stock geometry.
        v=holder[key];holder[key]=b'\x5a'+v[1:];other=encode(node,m,common.sf);holder[key]=v
        require(len(body)==len(other),'Different mesh encoding');return one((i for i,(a,b) in enumerate(zip(body,other)) if a!=b),key)
    ii=offset(m,'m_IndexBuffer');vi=offset(vv,'m_DataSize');sub=m['m_SubMeshes'][0];sub['indexCount']+=1;probe=encode(node,m,common.sf);sub['indexCount']-=1
    count=one((i for i in range(0,len(body)-3,4) if body[i:i+4]!=probe[i:i+4]), 'Submesh draw range');idx=common.new();common.out.put(idx,original,body);
    # Private diffuse material + inline RGBA surface. The original asset, shader
    # and every other renderer remain untouched. Only foreign-material selections
    # get a different material pointer at sign time.
    mproto=common.sf.objects[67];mat=mproto.read_typetree();require(mat['m_Name']=='GrannyBakeLight12','Unexpected actor material')
    main=one((v for k,v in mat['m_SavedProperties']['m_TexEnvs'] if k=='_MainTex'),'Albedo map');require(main['m_Texture']==ref(187),'Unexpected actor albedo')
    tproto=common.sf.objects[187];tex=tproto.read_typetree();tex.update(m_Name='1989 chosen albedo',m_Width=1024,m_Height=1024,m_TextureFormat=4,m_MipCount=1,m_CompleteImageSize=ATLAS_BYTES,m_IsReadable=False);tex['m_StreamData'].update(path='',size=0,offset=0);tex['image data']=bytes(ATLAS_BYTES)
    if 'm_PlatformBlob' in tex:tex['m_PlatformBlob']=b''
    texid=common.insert(tproto,tex);mat['m_Name']='1989 chosen surface';main['m_Texture']=ref(texid);matid=common.insert(mproto,mat);require(matid==idx+2,'Noncontiguous private visual objects')
    # The stock shotgun is an opaque, depth-writing mesh using a compiled
    # colour-texture pass with configurable culling. Clone, never change it.
    # This additional material is selected only for opaque double-sided paint.
    surface=common.sf.objects[7];paint=surface.read_typetree();props=paint['m_SavedProperties']
    require(paint['m_Name']=='Shotgun_0' and paint['m_Shader']==ref(621) and common.sf.objects[621].read_typetree()['m_ParsedForm']['m_Name']=='Particles/Standard Unlit' and not paint['m_ValidKeywords'],'Unexpected opaque atlas pass')
    flags=dict(props['m_Floats']);require(all(flags[k]==v for k,v in {'_Mode':0,'_ZWrite':1,'_Cull':2,'_SrcBlend':1,'_DstBlend':0,'_LightingEnabled':0}.items()),'Not opaque depth-tested albedo')
    props['m_Floats']=[(k,0. if k=='_Cull' else v) for k,v in props['m_Floats']]
    one((v for k,v in props['m_Colors'] if k=='_Color'),'Atlas tint').update(r=1.,g=1.,b=1.,a=1.)
    sampler=one((v for k,v in props['m_TexEnvs'] if k=='_MainTex'),'Painted atlas');sampler.update(m_Texture=ref(texid),m_Scale=dict(x=1.,y=1.),m_Offset=dict(x=0.,y=0.))
    paint['m_Name']='1989 two-sided albedo';require(common.insert(surface,paint)==idx+3,'Missing private painted surface')
    ops=common.finish();out=read(bytes(apply_edits(data,ops)))
    require(out.objects[mesh_id].get_raw_data()==original.get_raw_data(),'Modified the shared original mesh');clone=out.objects[idx];require(clone.get_raw_data()==body and clone.peek_name()=='1989 chosen visual','Private mesh not appended')
    image=out.objects[texid];raw=image.get_raw_data();tex['image data']=b'\x5a'+bytes(ATLAS_BYTES-1);changed=encode(common.node(tproto),tex,common.sf);ta=next(i for i,(x,y) in enumerate(zip(raw,changed)) if x!=y);require(raw[:ta]+tex['image data']+raw[ta+ATLAS_BYTES:]==changed,'Albedo reservation not contiguous')
    return ops,idx,clone.byte_start+ii,clone.byte_start+vi,clone.byte_start+count,image.byte_start+ta


def mesh_reference(level,o,body):
    v=o.read_typetree();require(v['m_Mesh']=={'m_FileID':3,'m_PathID':588} and len(v['m_Bones'])==39 and len(v['m_Materials'])==1,'Wrong live mesh reference')
    src=o.get_raw_data()
    from selector import normal
    node=normal(o);require(encode(node,v,level.sf)==src,'Renderer readback differs')
    v['m_Mesh']['m_PathID']=589;changed=encode(node,v,level.sf);old=struct.pack('<q',588);probe=struct.pack('<q',589)
    at=one((m.start() for m in re.finditer(re.escape(old),src) if src[:m.start()]+probe+src[m.end():]==changed),'Only mesh path may change')+o.byte_start
    require(body[at:at+8]==old,'Wrong renderer address');
    v['m_Mesh']['m_PathID']=588;require(v['m_Materials']==[{'m_FileID':3,'m_PathID':67}],'Unexpected material reference');v['m_Materials'][0]['m_PathID']=68;changed=encode(node,v,level.sf);before=struct.pack('<q',67);after=struct.pack('<q',68)
    ma=one((m.start() for m in re.finditer(re.escape(before),src) if src[:m.start()]+after+src[m.end():]==changed),'Material pointer')+o.byte_start
    return at,old,ma,before


def costume_parts(level):
    """Suppress the old visible pieces, not their GameObjects. Some seasonal
    scripts toggle renderers later, so clear just the paired MeshFilter's PPtr.
    No collider, bone, particle system, weapon logic or ragdoll is edited."""
    from selector import normal
    root=LIVE.rsplit('/',1)[0]+'/SlendrinaMom/'
    result=[];names=set()
    for obj in level.sf.objects.values():
        if obj.type.name!='MeshFilter':continue
        row=obj.read_typetree();go=row['m_GameObject']['m_PathID'];path=level.path(go)
        if not path.startswith(root) or not any(level.sf.objects[c['component']['m_PathID']].type.name=='MeshRenderer' for c in level.sf.objects[go].read_typetree()['m_Component']):continue
        mesh=row['m_Mesh'];old=struct.pack('<iq',mesh['m_FileID'],mesh['m_PathID'])
        if not mesh['m_PathID']:continue
        row['m_Mesh']=ref(0);before=obj.get_raw_data();after=encode(normal(obj),row,level.sf)
        at=one((m.start() for m in re.finditer(re.escape(old),before) if before[:m.start()]+bytes(12)+before[m.end():]==after),'Cosmetic mesh field')
        result.append((obj.path_id,obj.byte_start+at,old));names.add(path.rsplit('/',1)[-1])
    require({'Hair','Tand','Eyes','EyesLock','BatBloody','GrannyLleg2','GrannyRleg2'}<=names,'Different living costume');return result


def skin_parameter(row,field,at,expected):
    if field=='stockParts':row.setdefault(field,[]).append([at,*struct.unpack('<iq',expected)])
    else:row[field]=at


class ComposedSkin:
    """Append to the *result* of the other scene authors. Re-resolve each ID and
    relocate retained parameters; never merge independently serialized headers.
    Cache the upstream title/common layouts shared by multiple combinations.
    Diagnostic cameras are exclusive to the standalone observer recipe.
    """
    def __init__(self,level,data):
        self.level,self.data,self.titles,self.meshes=level,data,{},{}
        obj=one((o for o in level.sf.objects.values() if o.type.name=='SkinnedMeshRenderer' and level.path(o.read().m_GameObject.m_PathID)==LIVE),'Living renderer')
        self.costume=costume_parts(level)
        self.ref,self.old,self.material,self.matold=mesh_reference(level,obj,data['level1'])

    def append(self,previous):
        from recipe import sha
        title=bytes(apply_edits(self.data['level0'],previous['level0']));key=sha(title)
        if key not in self.titles:self.titles[key]=button(self.level,title)
        add_title,link=self.titles[key]
        common=bytes(apply_edits(self.data[COMMON],previous[COMMON]));key=sha(common)
        if key not in self.meshes:self.meshes[key]=buffers(Bank(read(common),self.level,scene=False),common,588)
        add_mesh,new,ix,verts,count,atlas=self.meshes[key]
        at=retained_interval(self.ref,len(self.old),previous['level1'])
        ma=retained_interval(self.material,8,previous['level1'])
        parts=[(retained_interval(off,len(v),previous['level1']),len(v),v) for _,off,v in self.costume]
        extra={'level0':add_title,COMMON:add_mesh,'level1':sorted([(at,len(self.old),self.old),(ma,8,self.matold),*parts])}
        ops={n:compose(len(self.data[n]),previous[n],extra[n]) for n in previous}
        params=[('albedoAt',COMMON,atlas,bytes(ATLAS_BYTES)),('materialAt','level1',ma,self.matold),('skinUri','level0',link,URI.encode()),('meshAt','level1',at,self.old),('drawCountAt',COMMON,count,struct.pack('<I',INDICES)),('indicesAt',COMMON,ix,bytes(INDICES*2)),('verticesAt',COMMON,verts,bytes(VERTICES*72))]
        params.extend(('stockParts','level1',off,v) for off,_,v in parts)
        return ops,extra,new,params


def build(apk, world, dest, observe=False):
    require(world['stock']==STOCK,'Wrong world settings')
    rig,_=inspect(apk)
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);data,_=select(raw,re.compile(r'level0|sharedassets0\.assets'));level1=level.sf.reader.bytes
        title,link=button(level,data['level0']);sys.path.insert(0,str(HERE/'game-settings'));from menu_scene import author as menu_page
        level.title_common=read(data[COMMON]);menus=menu_page(level,bytes(apply_edits(data['level0'],title)));title=compose(len(data['level0']),title,menus);link=retained_interval(link,len(URI),menus)
        o=one((o for o in level.sf.objects.values() if o.type.name=='SkinnedMeshRenderer' and level.path(o.read().m_GameObject.m_PathID)==LIVE),'Live Granny renderer')
        at,old,ma,matold=mesh_reference(level,o,level1)
        common=Bank(read(data[COMMON]),level,scene=False);edits,new,i_at,v_at,count,atlas=buffers(common,data[COMMON],588);run=[]
        if observe:
            require(os.environ.get('SKIN_DEVICE')=='non-shipping-observer','Test-only camera is not available to a normal build')
            from observe import add_camera
            run=add_camera(level,o)
        parts=[(retained_interval(off,len(v),run),len(v),v) for _,off,v in costume_parts(level)]
        mapped=retained_interval(at,8,run);ma=retained_interval(ma,8,run);ops={'level0':title,COMMON:edits,'level1':compose(len(level1),run,sorted([(mapped,8,old),(ma,8,matold),*parts]))};blocks,growth=plan(raw,ops,presentation=True);_,_,rows,banks=directory(raw);pos=starts(rows,blocks)
        for name,bank,off,n in [('albedoAt',COMMON,atlas,ATLAS_BYTES),('materialAt','level1',ma,8),('skinUri','level0',link,len(URI)),('meshAt','level1',mapped,8),('drawCountAt',COMMON,count,4),('indicesAt',COMMON,i_at,2*INDICES),('verticesAt',COMMON,v_at,72*VERTICES)]:
            row,a=param(blocks,pos,bank_start(banks,bank,growth)+off,n);row[name]=a
        for off,n,expected in parts:
            row,a=param(blocks,pos,bank_start(banks,'level1',growth)+off,n);skin_parameter(row,'stockParts',a,expected)
        wake=json.loads((HERE/'mod-studio/app/src/main/recipes/wake.json').read_bytes());headers={}
        for w,g in ((False,False),(True,False),(False,True),(True,True)):
            other=[dict(r,size=r['layout'][0]) for r in ((wake['blocks'] if w else [])+(world['blocks'] if g else []))];full=blocks+other
            require(len(full)==len({b['sourceAt'] for b in full}),'Cannot compose skin with world or wake');headers[('w' if w else '-')+('g' if g else '-')]=b64(header(raw,full,growth))
        from actor_pose import actor_pose
        poses=actor_pose(Bank(level.sf,level),o.read_typetree())
        out=dict(schema=1,stock=STOCK,observer=observe,meshId=new,bones=[dict(name=b['name'],inverseBind=b['inverseBind'],actorPose=poses[b['name']]) for b in rig['bones']],blocks=blocks,headers=headers)
        pack_reservation(blocks)
        dest.write_text(json.dumps(out,separators=(',',':'),allow_nan=False)+'\n')
        print('::notice title=Stock skin slot::'+json.dumps(dict(mesh=new,vertices=VERTICES,indices=INDICES,changedBlocks=len(blocks),originalMeshUntouched=True,observer=observe,selectableReferences='living Granny, mesh and (for a custom atlas) material only',scope='Asset layout, not a device observation')))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',type=Path);p.add_argument('world',type=Path);p.add_argument('out',type=Path);p.add_argument('--test-camera',action='store_true');a=p.parse_args();build(a.stock,json.loads(a.world.read_bytes()),a.out,a.test_camera)
