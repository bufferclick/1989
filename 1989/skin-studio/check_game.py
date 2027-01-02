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
import dense_probe
from reported_model import INPUT, fitted_parts
from picker_task import task_of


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
    data,_=select(raw,re.compile(r'level1|sharedassets0\.assets'));run=read(data['level1']);bank=read(data['sharedassets0.assets']);o=run.objects[src['actor']];visual=o.read_typetree();ptr=visual['m_Mesh'].copy();visual['m_Mesh']=src['ref']
    if isinstance(geometry,str) and geometry in ('grandpa','dio','hierophant'):
        painted=geometry in ('dio','hierophant');mp,=visual['m_Materials'];assert mp=={'m_FileID':3,'m_PathID':ptr['m_PathID']+(3 if painted else 2)};material=bank.objects[mp['m_PathID']].read_typetree()
        if painted:
            assert material['m_Name']=='1989 two-sided albedo' and material['m_Shader']=={'m_FileID':0,'m_PathID':621}
            flags=dict(material['m_SavedProperties']['m_Floats']);assert flags['_Cull']==0 and flags['_ZWrite']==1 and flags['_SrcBlend']==1 and flags['_DstBlend']==0
        else:assert material['m_Name']=='1989 chosen surface' and material['m_Shader']==bank.objects[67].read_typetree()['m_Shader']
        tex,=[v['m_Texture'] for k,v in material['m_SavedProperties']['m_TexEnvs'] if k=='_MainTex'];assert tex=={'m_FileID':0,'m_PathID':ptr['m_PathID']+1};atlas=bank.objects[tex['m_PathID']].read_typetree();assert atlas['m_Name']=='1989 chosen albedo' and len(atlas['image data'])==4*1024**2
        from PIL import ImageStat
        albedo=Image.frombytes('RGBA',(1024,1024),bytes(atlas['image data'])).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        if geometry=='grandpa':
            # The reported Santa hat must retain its own diffuse tile.
            hat=albedo.crop((684,2,1018,338)).resize((64,64)).convert('RGB');assert sum(r>g*1.3 and r>b*1.3 and r>65 for r,g,b in hat.getdata())>=300,ImageStat.Stat(hat).mean
        else:assert max(ImageStat.Stat(albedo.convert('RGB')).stddev)>22,'No painted character surface'
        visual['m_Materials']=src['renderer']['m_Materials']
    assert visual==src['renderer'] and bank.objects[588].get_raw_data()==src['stockMesh'];assert ptr['m_FileID']==3
    assert all(hashlib.sha256(bank.objects[i].get_raw_data()).digest()==h for i,h in src['stockSurface'].items()), 'Original material or texture changed'
    if geometry=='disabled':
        assert ptr==src['ref'] and run.objects[src['holder']].read_typetree()==src['parent'] and all(hashlib.sha256(run.objects[i].get_raw_data()).digest()==digest for i,digest in src['unmodified'].items());return ident
    # Byte-compare ALL original run objects (including scripts, layers, bones,
    # physics and animations). Exactly two old objects may differ: the checked
    # renderer pointer above and its nav parent's two extra test-camera children below.
    for i,digest in src['unmodified'].items():
        if i in src['parts'] and geometry is not None:
            actual=run.objects[i].read_typetree();assert actual['m_Mesh']=={'m_FileID':0,'m_PathID':0};actual['m_Mesh']=src['parts'][i]['m_Mesh'];assert actual==src['parts'][i], 'Non-visual component edit'
        else:assert hashlib.sha256(run.objects[i].get_raw_data()).digest()==digest, ('Unexpected original object edit',i)
    parent=run.objects[src['holder']].read_typetree();extras=parent['m_Children'][-len(CAMERAS):];del parent['m_Children'][-len(CAMERAS):]
    assert parent==src['parent'];added=set()
    for ref,name in zip(extras,CAMERAS.values()):
        assert ref['m_FileID']==0;tid=ref['m_PathID'];child=run.objects[tid].read();go=run.objects[child.m_GameObject.m_PathID];assert go.peek_name()==name
        parts=[run.objects[c['component']['m_PathID']] for c in go.read_typetree()['m_Component']]
        assert [p.type.name for p in parts]==['Transform','Camera'];added.update([go.path_id,tid,parts[1].path_id])
    assert len(added)==6 and set(run.objects)==added|set(src['unmodified'])|{src['actor'],src['holder']}, 'Only two diagnostic cameras may be added to the run scene'

    if geometry is None:assert ptr==src['ref']
    else:
        assert ptr['m_PathID']!=588;m=bank.objects[ptr['m_PathID']].read_typetree();assert m['m_Name']=='1989 chosen visual' and m['m_BindPose']==src['bind'] and m['m_VertexData']['m_VertexCount']==4096
        verts=bytes(m['m_VertexData']['m_DataSize']);ix=bytes(m['m_IndexBuffer']);assert len(verts)==4096*76 and verts[4096*72:]==b'\xff'*(4096*4) and len(ix)==24576*2
        if isinstance(geometry,str) and geometry in ('dio','hierophant'):
            expected={'dio':5186,'hierophant':2569}[geometry];drawn=m['m_SubMeshes'][0]['indexCount'];assert drawn==expected*3
            used=set(struct.unpack_from('<'+str(drawn)+'H',ix));names=set();blend=0
            for i in used:
                assert 0<=i<4096;values=struct.unpack_from('<4f4i',verts,40*4096+32*i);assert min(values[:4])>=0 and abs(sum(values[:4])-1)<.0001
                active=[b for w,b in zip(values[:4],values[4:]) if w>0];assert all(0<=b<39 for b in active);names.update(src['names'][b] for b in active);blend+=len(active)>1
            assert len(used)>1800 and blend==len(used) and {'Bip01 Head','Bip01 R Thigh','Bip01 L Thigh'}<=names and len(names)>=15
            from paint_readback import check as check_paint
            paint=check_paint(Path(os.environ['RUNNER_TEMP'])/(geometry+'.glb'),verts,ix,drawn,atlas['image data'])
            ident['meshTrial']=dict(triangles=expected,weightedVertices=blend,bones=len(names),atlas=True,twoSidedOpaque=True,paint=paint);return ident
        if geometry=='grandpa':
            ident['parts']=fitted_parts(verts,ix,m['m_SubMeshes'][0]['indexCount'],src['names'])
            return ident
        if len(geometry['vertices'])>65536:
            result=dense_probe.installed_mesh(m,geometry,src['names'])
            print('::notice title=Dense signed GLB::'+json.dumps(result),flush=True)
            return ident
        for i,v in enumerate(geometry['vertices']):
            x,y,z=v['position'];actual=struct.unpack_from('<3f',verts,24*i);assert math.dist(actual,(x,y,-z))<1e-4
            name,= [w[0] for w in v['weights']];assert struct.unpack_from('<4f4i',verts,40*4096+32*i)==(1.,0.,0.,0.,src['names'].index(name),0,0,0)
        ind=[i for a,b,c in geometry['triangles'] for i in (a,c,b)];assert m['m_SubMeshes'][0]['indexCount']==len(ind) and struct.unpack('<24576H',ix)==tuple(ind+[0]*(24576-len(ind)))
    return ident


# The authored Shop frame is at x≈274 in the 1440×720 reference. Its left
# neighbour has its own lettering and click route, independent of the subtitle.
BUTTON=(116,65)
CONTROL=(22,32,193,99)

def caption(pkg,label,present,region=CONTROL):
    raw=r.base.snap(pkg);assert raw,'Game left title';(r.OUT/('skin-'+label+'-title.png')).write_bytes(raw)
    with Image.open(io.BytesIO(raw)) as im:
        assert im.size==(1440,720);mask=im.crop(region).convert('L').point(lambda p:255 if p>=178 else 0,'1')
    box=mask.getbbox()
    if present:
        assert box and mask.histogram()[-1]>=170 and box[2]-box[0]>=85 and box[3]-box[1]>=16, ('Missing left-of-Shop frame',box)
        if label=='original':
            f=io.BytesIO();mask.save(f,'PNG');print('::notice title=Signed TEXTURES control::'+base64.b64encode(f.getvalue()).decode(),flush=True)
    else:
        assert mask.histogram()[-1]<130,('Unexpected caption left of Shop',box)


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
    shapes['wide']=dense_probe.subdivide(shapes['wide']) # exercises uint32 indices and the on-device reducer
    shapes['empty']=dict(vertices=shapes['narrow']['vertices'],triangles=[[0,0,0]])
    documents={k+'.glb':encode(bones,geo) for k,geo in shapes.items()}
    documents['invalid.glb']=b'glTF'+bytes(40)
    with zipfile.ZipFile(r.APK) as z:stock=z.read(ASSET)
    data,_=select(stock,re.compile(r'level1|sharedassets0\.assets'));scene=read(data['level1']);common=read(data['sharedassets0.assets']);mesh=common.objects[588];a=actor(scene);v=a.read_typetree()
    agent,=[o for o in scene.objects.values() if o.type.name=='NavMeshAgent' and scene.objects[o.read().m_GameObject.m_PathID].peek_name()=='GrannyParent']
    tr,=[o for o in scene.objects.values() if o.type.name=='Transform' and o.read().m_GameObject.m_PathID==agent.read().m_GameObject.m_PathID]
    behaviours=sum(o.type.name.endswith('Collider') or o.type.name in ('Animation','Animator','NavMeshAgent','Rigidbody','CharacterController') for o in scene.objects.values());assert behaviours>10
    src=dict(actor=a.path_id,ref=v['m_Mesh'],renderer=v,stockSurface={i:hashlib.sha256(common.objects[i].get_raw_data()).digest() for i in (7,67,187,621)},stockMesh=mesh.get_raw_data(),bind=mesh.read_typetree()['m_BindPose'],names=[b['name'] for b in bones],bundle=hashlib.sha256(stock).hexdigest(),holder=tr.path_id,parent=tr.read_typetree(),unmodified={o.path_id:hashlib.sha256(o.get_raw_data()).digest() for o in scene.objects.values() if o.path_id not in (a.path_id,tr.path_id)})
    from skin_recipe import costume_parts
    from survey import Level
    with zipfile.ZipFile(r.APK) as z:parts=costume_parts(Level(z,stock))
    src['parts']={i:scene.objects[i].read_typetree() for i,_,_ in parts}
    del stock,data,scene,mesh,common,a
    # First verify the disposable API-34 device, unlock its Android user and
    # finish stock installation. Downloads is not guaranteed to exist at boot.
    r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    r.shell('mkdir','-p','/sdcard/Download')
    for name,data in documents.items():
        f=d/name;f.write_bytes(data);r.ui.push(f,name)
        assert r.shell('sha256sum','/sdcard/Download/'+name).split()[0]==hashlib.sha256(data).hexdigest(), 'Incomplete fixture '+name
    print('::notice title=Skin documents staged::Verified narrow, wide, empty and invalid picker inputs in Downloads on the unlocked test device.',flush=True)
    model=Path(os.environ['RUNNER_TEMP'])/'christmas-grandpa.glb';digest=hashlib.sha256(model.read_bytes()).hexdigest();assert digest==INPUT;r.ui.push(model,model.name)
    pack=r.OUT/'TEXTURES.roto';r.ui.push(pack,pack.name);r.add(pack.name);r.own(r.count(1));pkg=r.COPY;intro=r.intro_tools()
    r.shell('dumpsys','SurfaceFlinger','--timestats','-enable')
    def resumed(app):return task_of(r.shell('dumpsys','activity','activities'),app)
    route={'playerTask':resumed(r.M)};signs={};views={};overview={}
    def observe(key):
        both=silhouette(key,blank=key=='empty');views[key]=both['upperBody'];overview[key]=both['overview']
        print('::notice title=Paired installed actor views::'+json.dumps({'choice':key,**both}),flush=True)
    def sign(n,op,key,geo):
        r.ui.tap(r.tap_sign(n,op));r.opened_game(pkg)
        try:title(pkg)
        except RuntimeError:
            # Keep a foreground-but-stopped title as a failure. Read the current
            # windows and live surface without waking, restarting or tapping it.
            sys.path.insert(0,str(HERE/'spawn-build'))
            from title_observation import record
            record(r,pkg,'skin-'+key,False);raise
        caption(pkg,key,key!='disabled');signs[key]=installed(src,geo)
        print('Installed skin asset readback: '+json.dumps({'choice':key,'apk':signs[key]['sha256'],'scope':'Installed bytes and title, not a moving silhouette'}),flush=True)
    def next_title(label):
        # The preceding actor view must already have passed. Background that
        # functioning game before the intentional process stop; verify the
        # texture button itself on the new title, not merely Play and Quit.
        from local_game import leave_for_cold
        before=r.shell('pidof',pkg);leave_for_cold(r,pkg);r.base.start(pkg,r.STATS_ACTIVITY);title(pkg)
        assert re.fullmatch(r'\d+',before) and r.shell('pidof',pkg)!=before
        caption(pkg,'before-'+label,True)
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
    route.update(gameTask=resumed(pkg),originalPid=int(r.shell('pidof',pkg)))
    intro.tap(pkg,*BUTTON);r.own('Original Granny visual');r.click('Close');r.opened_game(pkg);title(pkg)
    files();choose('narrow.glb',True);r.screen('skin-files-selection.png')
    # Neither a cancelled choice nor a rejected document may replace that mesh.
    # The following sign checks the narrow vertex/index streams and animated shape.
    open_picker();r.shell('input','keyevent','KEYCODE_BACK');r.own('Cancelled.',how='prefix')
    open_picker();choose('invalid.glb',False);r.click('Return to 1989');r.own(r.count(1))
    route['returnedTask']=resumed(r.M)
    assert route['returnedTask']==route['playerTask']!=route['gameTask'],('Player Home nested inside the signed game',route)
    sign(1,'Update','narrow',shapes['narrow']);route['updatedPid']=int(r.shell('pidof',pkg))
    assert route['originalPid']!=route['updatedPid'],('Game process did not restart after package replacement',route)
    for k in ('narrow','wide'):
        if k=='wide':
            next_title('wide');files();choose('wide.glb',True);r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','wide',shapes[k])
        enter_hud(pkg,intro,'skin-'+k);observe(k)
    next_title('grandpa');files();choose(model.name,True);r.own('Selected 5338 vertices, 4606 triangles',how='prefix');r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','grandpa','grandpa');enter_hud(pkg,intro,'grandpa');grandpa=silhouette('grandpa')
    user=signs.pop('grandpa');assert user['signerSha256']==signs['original']['signerSha256']
    user_case=dict(input=digest,installed=user['sha256'],parts=user['parts'],views=grandpa,stockShader=True,embeddedSantaHat=True)
    print('::notice title=Installed diagnostic model::'+json.dumps(user_case),flush=True)
    jojo={}
    for key in ('dio','hierophant'):
        model=Path(os.environ['RUNNER_TEMP'])/(key+'.glb');r.ui.push(model,model.name);next_title(key);files();choose(model.name,True)
        r.click('Return to 1989');r.own(r.count(1));sign(1,'Update',key,key);enter_hud(pkg,intro,key);trial=signs.pop(key)
        jojo[key]=dict(input=hashlib.sha256(model.read_bytes()).hexdigest(),installed=trial['sha256'],mesh=trial['meshTrial'],views=silhouette(key))
        print('::notice title=Actor trial '+key+'::'+json.dumps(jojo[key]),flush=True)
    # Blank is selected through the same Files route and installed through the
    # same confirmation as the real models. Do not change the GameObject's layer.
    next_title('empty');files();choose('empty.glb',True);r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','empty',shapes['empty']);enter_hud(pkg,intro,'skin-empty');observe('empty')
    from statistics import median
    for v in (views,overview):assert median(v['wide']['foregroundAreas'])>1.30*median(v['narrow']['foregroundAreas']),v
    assert max(overview['empty']['foregroundAreas']) < .65*min(median(overview[k]['foregroundAreas']) for k in ('narrow','wide')), 'Blank body did not separate in the overview'
    next_title('restore');intro.tap(pkg,*BUTTON);r.click('Restore original');r.pos('Restore');r.own('Original selected.',how='prefix');r.click('Return to 1989');r.own(r.count(1));sign(1,'Update','restored',None);enter_hud(pkg,intro,'skin-restored');observe('restored')
    r.home();r.click('TEXTURES, By bufferclick, In use');r.click('Turn off');sign(0,'Update','disabled','disabled');assert len({tuple(s['signerSha256']) for s in signs.values()})==1
    report=dict(jojo=jojo,pickerHandoff=route,reportedModel=user_case,edition=r.EDITION,scope='Android 14 side-by-side, private camera tracks living renderer; sign/install for each change, not hot reload. Original colliders and animation components byte-identical, not a physical reach trial.',source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),views=views,isolatedView='upperBody',overview=overview,physicsAndAnimationObjects=behaviours,otherOriginalObjectsChecked=len(src['unmodified']),apks={n:s['sha256'] for n,s in signs.items()});(r.OUT/'skin-game.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    try:check()
    except Exception:
        print('::error title=Installed skin check::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2000:],flush=True);r.screen('skin-failure.png');raise
