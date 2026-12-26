"""Route the signed title's TEXTURES control to Android Files. Re-sign for each change,
check the actual installed asset banks and observe the live renderer in the disposable
camera. Do not pass from the recipe, editor, hash or APK alone."""
import base64,hashlib,io,json,math,os,re,struct,sys,time,traceback,zipfile
from pathlib import Path
from PIL import Image,ImageChops
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/'mod-studio/ci'),str(HERE/'host/unity-samples/Textures/Authoring')]
import device_studio as r
from local_game import title,enter_hud
from recipe import ASSET,select,read
from mobile_rig import LIVE,inspect
from build_skin import rig,probe,encode
from viewports import CAMERAS,VIEWS,pixel_box


def actor(scene):
    objs=scene.objects;trs={v.m_GameObject.m_PathID:(o.path_id,v.m_Father.m_PathID) for o in objs.values() if o.type.name in ('Transform','RectTransform') for v in [o.read()]};ids={i:g for g,(i,_) in trs.items()}
    def names(g):
        p=[]
        while g is not None:
            p.append(objs[g].peek_name());g=ids.get(trs[g][1]);assert len(p)<80
        return '/'.join(p[::-1])
    return next(o for o in objs.values() if o.type.name=='SkinnedMeshRenderer' and names(o.read().m_GameObject.m_PathID)==LIVE)


def installed(src,geometry):
    f=r.installed_copy(r.COPY);ident=r.identity(f);assert ident['package']==r.COPY and ident['signerSha256']!=[r.CERT]
    with zipfile.ZipFile(f) as z: raw=z.read(ASSET)
    if geometry=='disabled':assert hashlib.sha256(raw).hexdigest()==src['bundle'];return ident
    data,_=select(raw,re.compile(r'level1|sharedassets0\.assets'));run=read(data['level1']);bank=read(data['sharedassets0.assets']);o=run.objects[src['actor']];visual=o.read_typetree();ptr=visual['m_Mesh'].copy();visual['m_Mesh']=src['ref']
    assert visual==src['renderer'] and bank.objects[588].get_raw_data()==src['stockMesh'];assert ptr['m_FileID']==3
    # Byte-compare ALL original run objects (including scripts, layers, bones,
    # physics and animations). Exactly two old objects may differ: the checked
    # renderer pointer above and its nav parent's two extra test-camera children below.
    assert all(hashlib.sha256(run.objects[i].get_raw_data()).digest()==digest for i,digest in src['unmodified'].items())
    parent=run.objects[src['holder']].read_typetree();extras=parent['m_Children'][-len(CAMERAS):];del parent['m_Children'][-len(CAMERAS):]
    assert parent==src['parent'];added=set()
    for ref,name in zip(extras,CAMERAS.values()):
        assert ref['m_FileID']==0;tid=ref['m_PathID'];child=run.objects[tid].read();go=run.objects[child.m_GameObject.m_PathID];assert go.peek_name()==name
        parts=[run.objects[c['component']['m_PathID']] for c in go.read_typetree()['m_Component']]
        assert [p.type.name for p in parts]==['Transform','Camera'];added.update([go.path_id,tid,parts[1].path_id])
    assert len(added)==6 and set(run.objects)==added|set(src['unmodified'])|{src['actor'],src['holder']}, 'Only two diagnostic cameras may be added to the run scene'

    if geometry is None:assert ptr==src['ref']
    else:
        assert ptr['m_PathID']!=588;m=bank.objects[ptr['m_PathID']].read_typetree();assert m['m_Name']=='1989 chosen visual' and m['m_BindPose']==src['bind'] and m['m_VertexData']['m_VertexCount']==1024
        verts=bytes(m['m_VertexData']['m_DataSize']);ix=bytes(m['m_IndexBuffer']);assert len(verts)==1024*72 and len(ix)==3072*2
        for i,v in enumerate(geometry['vertices']):
            x,y,z=v['position'];actual=struct.unpack_from('<3f',verts,24*i);assert math.dist(actual,(x,y,-z))<1e-4
            name,= [w[0] for w in v['weights']];assert struct.unpack_from('<4f4i',verts,40*1024+32*i)==(1.,0.,0.,0.,src['names'].index(name),0,0,0)
        ind=[i for a,b,c in geometry['triangles'] for i in (a,c,b)];assert struct.unpack('<3072H',ix)==tuple(ind+[0]*(3072-len(ind)))
    return ident


# The new button mirrors stock Play, whose centre is (340,390) on the
# reviewed 1440×720 AVD. Check the real title *and* a separate caption region
# before tapping. The old second PLAY, above this row, must not pass.
BUTTON=(1440-340,390)
CONTROL=(940,317,1332,458)

def caption(pkg, label, present, region=CONTROL):
    raw=r.base.snap(pkg);assert raw, 'Game left title before the TEXTURES observation'
    with Image.open(io.BytesIO(raw)) as im:
        assert im.size==(1440,720)
        mask=im.crop(region).convert('L').point(lambda p:255 if p>=178 else 0,'1')
    box=mask.getbbox();pixels=mask.histogram()[-1]
    (r.OUT/('skin-'+label+'-title.png')).write_bytes(raw)
    if present:
        assert box, ('No control on the signed title',label)
        x,y,right,bottom=box;w=right-x;h=bottom-y
        assert x>0 and y>0 and right<mask.width and bottom<mask.height and w>=160 and h>=40, ('Title control clipped or undersized',box)
        # Don't count the stock border or arrow as lettering. Keep the entire
        # frame in the review image: the first fixed-width crop cut off the suffix.
        ink=mask.crop((x+round(.06*w),y+round(.14*h),right-round(.16*w),bottom-round(.14*h)))
        text=ink.getbbox();assert text and text[2]-text[0]>88 and text[3]-text[1]>=14 and ink.histogram()[-1]>=360, ('Missing distinct title caption',label,box)
        if label=='original':
            f=io.BytesIO();mask.crop(box).save(f,'PNG',optimize=True);assert len(f.getvalue())<=3000
            print('::notice title=Signed TEXTURES control::'+base64.b64encode(f.getvalue()).decode(),flush=True)
    else:
        with Image.open(r.base.REFS/'before-play.png') as stock:
            expected=stock.crop(region).convert('L').point(lambda p:255 if p>=178 else 0,'1')
        assert expected.histogram()[-1]<100 and pixels<100, ('Title did not restore',pixels)


def silhouette(label,blank=False):
    end=time.monotonic()+38;last=None
    areas={k:[] for k in VIEWS};samples={k:[] for k in VIEWS};masks={k:[] for k in VIEWS};changed={k:0 for k in VIEWS}
    def shape(m):return m.crop(m.getbbox()).resize((80,80)).point(lambda x:255 if x>128 else 0)
    while time.monotonic()<end:
        b=r.base.snap(r.COPY)
        if not b:continue
        last=b
        with Image.open(io.BytesIO(b)) as src:
            assert src.size==(1440,720);frame=src.convert('RGB')
        for view in VIEWS:
            crop=frame.crop(pixel_box(view,*frame.size)).resize((160,144));mask=Image.new('L',crop.size)
            mask.putdata([0 if g>140 and g>max(rr,bb)+70 else 255 for rr,g,bb in crop.getdata()]);area=mask.histogram()[255];samples[view].append(area)
            if blank or not 100<area<160*144*.76:continue
            seen=masks[view]
            if seen and ImageChops.difference(seen[-1],mask).histogram()[255]<8:continue
            if not seen:(r.OUT/(label+'-'+view+'-actor.png')).write_bytes(b)
            seen.append(mask);areas[view].append(area);changed[view]=max(changed[view],ImageChops.difference(shape(seen[0]),shape(mask)).histogram()[255])
        if blank:
            # Entire inset each time, no post-hoc image masks/subtraction. The
            # paired overview may still contain stock accessory geometry. Its
            # foreground must independently fall vs BOTH installed models below.
            if samples['upperBody'][-1]<=65:
                for k in VIEWS:areas[k].append(samples[k][-1])
                if len(areas['upperBody'])>=6:
                    (r.OUT/'empty-actor.png').write_bytes(b)
                    return {k:dict(foregroundAreas=a,frames=len(a),samplePixels=160*144) for k,a in areas.items()}
            else:
                for a in areas.values():a.clear()
        elif all(len(areas[k])>=6 and changed[k]>60 for k in VIEWS):break
        time.sleep(.35)
    if last:(r.OUT/(label+'-motion.png')).write_bytes(last)
    if blank or not all(len(areas[k])>=4 and changed[k]>60 for k in VIEWS):
        if last:
            for k in VIEWS:
                view=frame.crop(pixel_box(k,*frame.size));view.thumbnail((150,126));f=io.BytesIO();view.save(f,'JPEG',quality=45)
                if len(f.getvalue())<=3600:print('::notice title=Unmatched actor view::'+label+'-'+k+' '+base64.b64encode(f.getvalue()).decode(),flush=True)
        raise AssertionError((label,{k:dict(frames=len(areas[k]),change=changed[k],sampleRange=[min(samples[k],default=None),max(samples[k],default=None)]) for k in VIEWS}))
    return {k:dict(foregroundAreas=a,frames=len(a),changedShapePixels=changed[k]) for k,a in areas.items()}


def check():
    assert r.M=='app.buffer.n1989.player.rehearsal';d=r.D;doc,_=inspect(r.APK);bones,world=rig(doc)
    shapes={n:probe(bones,world,n) for n in ('narrow','wide')}
    shapes['empty']=dict(vertices=shapes['narrow']['vertices'],triangles=[[0,0,0]])
    documents={k+'.glb':encode(bones,geo) for k,geo in shapes.items()}
    documents['invalid.glb']=b'glTF'+bytes(40)
    with zipfile.ZipFile(r.APK) as z:stock=z.read(ASSET)
    data,_=select(stock,re.compile(r'level1|sharedassets0\.assets'));scene=read(data['level1']);mesh=read(data['sharedassets0.assets']).objects[588];a=actor(scene);v=a.read_typetree()
    agent,=[o for o in scene.objects.values() if o.type.name=='NavMeshAgent' and scene.objects[o.read().m_GameObject.m_PathID].peek_name()=='GrannyParent']
    tr,=[o for o in scene.objects.values() if o.type.name=='Transform' and o.read().m_GameObject.m_PathID==agent.read().m_GameObject.m_PathID]
    behaviours=sum(o.type.name.endswith('Collider') or o.type.name in ('Animation','Animator','NavMeshAgent','Rigidbody','CharacterController') for o in scene.objects.values());assert behaviours>10
    src=dict(actor=a.path_id,ref=v['m_Mesh'],renderer=v,stockMesh=mesh.get_raw_data(),bind=mesh.read_typetree()['m_BindPose'],names=[b['name'] for b in bones],bundle=hashlib.sha256(stock).hexdigest(),holder=tr.path_id,parent=tr.read_typetree(),unmodified={o.path_id:hashlib.sha256(o.get_raw_data()).digest() for o in scene.objects.values() if o.path_id not in (a.path_id,tr.path_id)})
    del stock,data,scene,mesh,a
    # First verify the disposable API-34 device, unlock its Android user and
    # finish stock installation. Downloads is not guaranteed to exist at boot.
    r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    r.shell('mkdir','-p','/sdcard/Download')
    for name,data in documents.items():
        f=d/name;f.write_bytes(data);r.ui.push(f,name)
        assert r.shell('sha256sum','/sdcard/Download/'+name).split()[0]==hashlib.sha256(data).hexdigest(), 'Incomplete fixture '+name
    print('::notice title=Skin documents staged::Verified narrow, wide, empty and invalid picker inputs in Downloads on the unlocked test device.',flush=True)
    pack=r.OUT/'TEXTURES.roto';r.ui.push(pack,pack.name);r.add(pack.name);r.own(r.count(1));pkg=r.COPY;intro=r.intro_tools()
    signs={};views={};overview={}
    def observe(key):
        both=silhouette(key,blank=key=='empty');views[key]=both['upperBody'];overview[key]=both['overview']
        print('::notice title=Paired installed actor views::'+json.dumps({'choice':key,**both}),flush=True)
    def sign(n,op,key,geo):
        r.ui.tap(r.tap_sign(n,op));r.opened_game(pkg);title(pkg);caption(pkg,key,key!='disabled');signs[key]=installed(src,geo)
        print('Installed skin asset readback: '+json.dumps({'choice':key,'apk':signs[key]['sha256'],'scope':'Installed bytes and title, not a moving silhouette'}),flush=True)
    def open_picker():
        r.click('Choose GLB in Files')
        # The manager has dispatched the intent, but Back sent before DocumentsUI
        # owns the window can be lost in the activity transition. Never send it
        # to Unity, the editor, a chooser prompt, or an Android permission screen.
        toolbar=r.ui.wait(lambda n:r.ui.files(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations'))
        assert r.base.foreground()==toolbar.get('package')
    def files():intro.tap(pkg,*BUTTON);r.own('Choose GLB in Files');open_picker()
    def choose(name,ok):r.ui.file_row(name);r.own(('Selected ' if ok else 'File not accepted.'),how='prefix')
    sign(1,'Install','original',None)
    files();r.shell('input','keyevent','KEYCODE_BACK');r.own('Cancelled.',how='prefix')
    open_picker();choose('narrow.glb',True);r.screen('skin-files-selection.png');r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','narrow',shapes['narrow'])
    for k in ('narrow','wide'):
        if k=='wide':
            r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);files();choose('invalid.glb',False);open_picker();choose('wide.glb',True);r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','wide',shapes[k])
        enter_hud(pkg,intro,'skin-'+k);observe(k)
    # Blank is selected through the same Files route and installed through the
    # same confirmation as the real models. Do not change the GameObject's layer.
    r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);files();choose('empty.glb',True);r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','empty',shapes['empty']);enter_hud(pkg,intro,'skin-empty');observe('empty')
    from statistics import median
    for v in (views,overview):assert median(v['wide']['foregroundAreas'])>1.30*median(v['narrow']['foregroundAreas']),v
    assert max(overview['empty']['foregroundAreas']) < .65*min(median(overview[k]['foregroundAreas']) for k in ('narrow','wide')), 'Blank body did not separate in the overview'
    r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);intro.tap(pkg,*BUTTON);r.click('Restore original');r.pos('Restore');r.own('Original selected.',how='prefix');r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','restored',None);enter_hud(pkg,intro,'skin-restored');observe('restored')
    r.home();r.click('TEXTURES, By bufferclick, In use');r.click('Turn off');sign(0,'Update','disabled','disabled');assert len({tuple(s['signerSha256']) for s in signs.values()})==1
    report=dict(edition=r.EDITION,scope='Android 14 side-by-side, private camera tracks living renderer; sign/install for each change, not hot reload. Original colliders and animation components byte-identical, not a physical reach trial.',source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),views=views,isolatedView='upperBody',overview=overview,physicsAndAnimationObjects=behaviours,otherOriginalObjectsChecked=len(src['unmodified']),apks={n:s['sha256'] for n,s in signs.items()});(r.OUT/'skin-game.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    try:check()
    except Exception:
        print('::error title=Installed skin check::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2000:],flush=True);r.screen('skin-failure.png');raise
