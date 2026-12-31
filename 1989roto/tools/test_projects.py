"""Compiler, desktop project and export slot contract. No proprietary game files required."""
import hashlib,io,json,tempfile,unittest,zipfile
from pathlib import Path
from PIL import Image
import compiler,projects as p

ROOT=Path(__file__).resolve().parents[1];SPEED=ROOT/'mods-src/buffers-speedrun'
class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name);self.source=self.root/'mod';self.source.mkdir();self.out=self.root/'mod.roto'
        self.v=p.new()|{'modFolder':str(self.source),'appName':"Buffer's Speedrun mod",'bundleId':'app.buffer.n1989.mods.speedrun','addWake':True}
    def test_stable_bundle_identity_and_collision_resistant_defaults(self):
        a,b=p.new_editor(),p.new_editor();self.assertNotEqual(a['modId'],b['modId']);self.assertNotEqual(a['bundleUuid'],b['bundleUuid'])
        a['modFolder']=str(self.source);project=self.root/'A.1989project';p.save(a,project);p.build(p.load(project),self.out)
        with zipfile.ZipFile(self.out) as z:self.assertEqual(z.comment.decode(),compiler.BUNDLE_PREFIX+a['bundleUuid'])
        other=self.root/'update.roto';p.build(p.load(project)|{'version':'1.10'},other)
        with zipfile.ZipFile(other) as z:self.assertEqual(z.comment.decode(),compiler.BUNDLE_PREFIX+a['bundleUuid'])
    def test_pre_uuid_project_migrates_once_not_on_each_build(self):
        project=self.root/'Old.1989project';p.save(self.v,project);obj=json.loads(project.read_bytes());del obj['bundleUuid'];project.write_text(json.dumps(obj))
        first=p.load(project);second=p.load(project);self.assertEqual(first['bundleUuid'],second['bundleUuid']);self.assertEqual(json.loads(project.read_bytes())['bundleUuid'],first['bundleUuid'])

    def test_release_rows_bind_exact_bytes_identity_and_approved_community_listing(self):
        from catalogue import release,community_release
        official=ROOT.parent/'1989/mods';fixtures=ROOT.parent/'1989/mod-studio/ci/fixtures'
        expected=json.loads((ROOT/'web/src/mod-releases.json').read_bytes());actual=[]
        for name in ('Fast-Intro','Performance-Stats','No-Start-Credits','Granny-Spawn-Selector'):
            old=fixtures/(name+'-26.12.roto');published=fixtures/'public-26.17' if name=='No-Start-Credits' else official
            prior=[old] if old.exists() else []
            if name=='Fast-Intro':
                wake=ROOT.parent/'1989/mod-studio/app/src/main/assets/Buffers-Speedrun.roto'
                self.assertEqual(hashlib.sha256(wake.read_bytes()).hexdigest(),'76b5e64aa0e4bcafb3eca91bc70ddaf2dda972100522081bb261e41e4a8cc337')
                prior.append(wake)  # exact, pre-UUID compiler 26.9 release; not the new classic family
            row=release(published/(name+'.roto'),prior,'roto-compiler-26.15')
            if name!='Fast-Intro':row['requiresPlayer']='26.15' if name=='Granny-Spawn-Selector' else '26.14'
            actual.append(row)
        optimized=release(official/'GrannyOptimized.roto',[],'roto-mods-26.17');actual.append(optimized|{'requiresPlayer':'26.17'})
        by_id={r['id']:r for r in actual}
        previous_credits=by_id['buffer.no-start-credits']
        for name in ('Better-Controls','No-Start-Credits','TEXTURES'):
            issued=fixtures/'public-26.22' if name=='Better-Controls' else fixtures/'public-26.19' if name=='No-Start-Credits' else official
            row=release(issued/(name+'.roto'),[],'roto-mods-26.18')|{'requiresPlayer':'26.18'}
            by_id[row['id']]=row
        credits=by_id.pop('buffer.no-start-credits')
        self.assertEqual(previous_credits['bundleId'],credits['bundleId'])
        self.assertEqual((previous_credits['version'],credits['version']),('1.0','1.1'))
        self.assertEqual(list(by_id.values()),expected)
        old=json.loads((ROOT/'web/src/legacy-stats.json').read_bytes())
        self.assertEqual(old['bundleId'],actual[1]['bundleId']);self.assertEqual(old['version'],'1.1')
        self.assertEqual(old['sha256'],hashlib.sha256((fixtures/'Performance-Stats-26.13.roto').read_bytes()).hexdigest())
        # A valid .roto alone cannot claim an approved listing or specify an arbitrary update server.
        copy=self.root/'My-Menu.roto';p.build(self.v,copy);listing='a'*20;approved=dict(githubId='123',revision=2,download='https://karnlinks.pages.dev/example',publishedAt=10);url='https://github.com/bufferclick/1989/releases/download/roto-mods-26.13/'+copy.name
        reg=community_release(copy,[],listing,approved,url);self.assertEqual(reg['file'],url);self.assertEqual(reg['community']['githubId'],'123');self.assertEqual(reg['sha256'],hashlib.sha256(copy.read_bytes()).hexdigest())
        for a,u in [(approved,'https://example.org/roto-mods-26.13/'+copy.name),(approved|{'revision':False},url),(approved|{'download':'https://example.org/'},url)]:
            with self.assertRaises((ValueError,AssertionError)):community_release(copy,[],listing,a,u)
    def test_better_controls_is_a_separate_opt_in(self):
        source=ROOT/'mods-src/better-controls';meta,parts=p.source(source)
        self.assertEqual(meta['title'],'Better Controls');self.assertEqual(set(parts),{p.BETTER})
        with zipfile.ZipFile(ROOT.parent/'1989/mods/Better-Controls.roto') as z:
            self.assertEqual(z.read(p.BETTER),parts[p.BETTER]);self.assertEqual(z.comment.decode(),compiler.BUNDLE_PREFIX+meta['bundleUuid'])
        for bad in (b'{"editor":"other"}',b'{"editor":"better-controls","class":"alternate"}'):
            with self.assertRaises(ValueError):p.check_slots({p.BETTER:bad})

    def test_independent_touch_projects_reproduce_two_single_slot_packs(self):
        before=set()
        for name,setting in [('No-Annoying-Controls',{'mode':'button-owns-drag'}),('Dynamic-Joystick',{'mode':'relative-stick'})]:
            target=self.root/(name+'.roto');p.build(p.load(ROOT/(name+'.1989project')),target)
            self.assertEqual(target.read_bytes(),(ROOT.parent/'1989/mods'/target.name).read_bytes())
            with zipfile.ZipFile(target) as z:
                manifest,slot=z.namelist();self.assertEqual(manifest,'manifest.json');self.assertNotIn(slot,before);before.add(slot)
                self.assertEqual(json.loads(z.read(slot)),setting)
    def test_textures_selects_only_the_living_visual_adapter(self):
        p.build(p.load(ROOT/'TEXTURES.1989project'),self.out)
        with zipfile.ZipFile(self.out) as z, zipfile.ZipFile(ROOT.parent/'1989/mods/TEXTURES.roto') as checked:
            self.assertEqual(z.namelist(),['manifest.json',p.TEXTURES]);self.assertEqual(z.comment,checked.comment)
            self.assertEqual(json.loads(z.read(p.TEXTURES)),{'profile':'living-granny'})
            for n in z.namelist():self.assertEqual(z.read(n),checked.read(n))
        with self.assertRaises(ValueError):p.check_slots({p.TEXTURES:b'{"profile":"living-granny","file":"a.glb"}'})

    def test_composable_menu_and_runtime_colour_limits(self):
        good={'title':'Game tools','buttons':[{'label':'+25','action':'addGold','value':25},{'label':'Normal','action':'setSaturation','value':1},{'label':'Meter','action':'toggleStats'}]}
        p.check_slots({p.MENU:json.dumps(good).encode(),p.SATURATION:b'{"multiplier":2}'})
        for bad in ([{'label':'No','action':'call','value':'method'}],[{'label':'Bad','action':'addGold','value':True}],[],good['buttons']*3):
            with self.assertRaises(ValueError):p.check_slots({p.MENU:json.dumps(good|{'buttons':bad}).encode()})
        for v in (-1,4,True,'2'):
            with self.assertRaises(ValueError):p.check_slots({p.SATURATION:json.dumps({'multiplier':v}).encode()})
    def test_performance_slot_is_a_switch_not_executable_input(self):
        import projects
        projects.check_slots({projects.STATS:b'{"enabled":true}'})
        for value in (b'{"enabled":1}',b'{"enabled":false}',b'{"code":"anything"}'):
            with self.assertRaises(ValueError):projects.check_slots({projects.STATS:value})

    def test_no_start_credits_project_uses_only_the_boot_playlist_slot(self):
        p.build(p.load(ROOT/'No-Start-Credits.1989project'), self.out)
        with zipfile.ZipFile(ROOT.parent/'1989/mod-studio/ci/fixtures/public-26.19/No-Start-Credits.roto') as ref, zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.namelist(), ['manifest.json', p.START_CREDITS])
            self.assertEqual(z.comment, ref.comment)
            for name in z.namelist():
                self.assertEqual(z.read(name), ref.read(name))
            m=json.loads(z.read('manifest.json'));self.assertEqual((m['title'],m['version']),('No Start Credits','1.1'))
            self.assertEqual(json.loads(z.read(p.START_CREDITS)),{'skip':True,'presentation':'loading-until-title'})
            with zipfile.ZipFile(ROOT.parent/'1989/mod-studio/ci/fixtures/public-26.17/No-Start-Credits.roto') as old:
                self.assertEqual(old.comment,z.comment);self.assertEqual(json.loads(old.read('manifest.json'))['version'],'1.0');p.check_slots({p.START_CREDITS:old.read(p.START_CREDITS)})
        for value in (b'{"scale":20}', b'{"skip":1}', b'{"skip":"true"}', b'{"skip":false}', b'{"skip":true,"callback":"custom"}',b'{"skip":true,"presentation":"other"}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                p.check_slots({p.START_CREDITS:value})

    def test_legacy_bytes(self):
        compiler.make(ROOT/'mods-src/legacy-granny',self.out)
        # Deflate bitstreams can differ across bundled zlib implementations. Authors need
        # identical entries/metadata and reproducibility with the same toolchain.
        with zipfile.ZipFile(ROOT.parent/'1989/mods/Legacy-Subtitle.roto') as ref,zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.comment,ref.comment)
            self.assertEqual(z.namelist(),ref.namelist());self.assertEqual([(v,z.read(v)) for v in z.namelist()],[(v,ref.read(v)) for v in ref.namelist()])
        other=self.root/'again.roto';compiler.make(ROOT/'mods-src/legacy-granny',other);self.assertEqual(other.read_bytes(),self.out.read_bytes())
    def test_form_changes_real_payloads_only(self):
        ic=self.root/'icon.jpg';Image.new('RGB',(480,220),'red').save(ic);self.v.update(iconFile=str(ic),subtitle='Fast mornings');before=ic.read_bytes()
        proj=self.root/'Speed.1989project';p.save(self.v,proj);s=proj.read_text();self.assertNotIn(str(self.root),s);self.assertEqual(p.load(proj),self.v)
        self.assertEqual(p.build(p.load(proj),self.out),4);self.assertEqual(before,ic.read_bytes());self.assertEqual(list(self.source.iterdir()),[])
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(set(z.namelist()),{p.TITLE,p.WAKE,p.ICON,p.EXPORT,'manifest.json'});m=json.loads(z.read('manifest.json'));self.assertEqual(m.keys(),{'schema','title','creator','files','target','id','version'});self.assertEqual(m['title'],self.v['appName']);self.assertEqual(m['id'],self.v['modId'])
            self.assertEqual(json.loads(z.read(p.EXPORT)),dict(appName=self.v['appName'],apkName='MyCoolMod.apk',bundleId=self.v['bundleId']));self.assertEqual(json.loads(z.read(p.WAKE)),{'speed':10});self.assertEqual(z.read(p.TITLE),b'Fast mornings\n')
            im=Image.open(io.BytesIO(z.read(p.ICON)));self.assertEqual(im.size,(256,256));self.assertEqual(im.getpixel((0,0))[-1],0)
            for a in m['files']:b=z.read(a['path']);self.assertEqual((len(b),hashlib.sha256(b).hexdigest()),(a['bytes'],a['sha256']))
        second=self.root/'different.roto';p.build(self.v,second);self.assertEqual(second.read_bytes(),self.out.read_bytes())
        with self.assertRaisesRegex(ValueError,'new .roto'):p.build(self.v,self.out)
    def test_existing_source_round_trip_with_removal(self):
        v=p.new()|p.seed(SPEED);self.assertTrue(v['addWake']);self.assertEqual(v['appName'],"Buffer's Speedrun mod");v['addWake']=False;p.build(v,self.out)
        with zipfile.ZipFile(self.out) as z:self.assertNotIn(p.WAKE,z.namelist());self.assertNotIn(p.ICON,z.namelist())
    def test_no_brand_choices_use_stock(self):
        p.build(self.v|{'appName':'','iconFile':''},self.out)
        with zipfile.ZipFile(self.out) as z:
            self.assertNotIn(p.ICON,z.namelist());self.assertEqual(json.loads(z.read(p.EXPORT))['appName'],'Granny: Legacy')
    def test_editor_folder_is_the_source_of_effects(self):
        ov=self.source/'overlay/world';ov.mkdir(parents=True);(ov/'gravity.json').write_bytes(b'{"multiplier":0.5}')
        v=p.seed_editor(self.source);self.assertEqual(v['schema'],2);self.assertNotIn('subtitle',v)
        v['modTitle']='Moon room';f=self.root/'Moon.1989project';p.save(v,f);p.build(p.load(f),self.out)
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.namelist(),['manifest.json',p.GRAVITY]);self.assertEqual(json.loads(z.read('manifest.json'))['title'],'Moon room')
        for key,(prop,allowed) in p.WORLD.items():
            for x in allowed:p.check_slots({key:json.dumps({prop:x}).encode()})
            for x in (True,0,-1,100,'2',None):
                with self.assertRaises(ValueError):p.check_slots({key:json.dumps({prop:x}).encode()})
    def test_intro_is_not_a_startup_clock_or_a_camera_edit(self):
        project=p.load(ROOT/'Fast-Intro.1989project');p.build(project,self.out)
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(set(z.namelist()),{'manifest.json',p.INTRO,p.EXPORT,p.ICON});self.assertEqual(json.loads(z.read(p.INTRO)),{'scale':20})
            m=json.loads(z.read('manifest.json'));self.assertEqual((m['id'],m['version']),('buffer.speedrun','3.2'))
        for key,value in [(p.CLOCK,20),(p.INTRO,4),(p.INTRO,True),(p.INTRO,100)]:
            with self.assertRaises(ValueError):p.check_slots({key:json.dumps({'scale':value}).encode()})
    def test_schema2_preserves_authored_legacy_content_not_controls(self):
        v=p.seed_editor(ROOT/'mods-src/legacy-granny');p.build(v,self.out)
        with zipfile.ZipFile(self.out) as z:self.assertEqual(z.read(p.TITLE),(ROOT/'mods-src/legacy-granny'/p.TITLE).read_bytes())
    def test_refusals(self):
        for field,value in [('apkName','../mod.apk'),('apkName','con.apk'),('apkName','MyCoolMod.roto'),('modId','Bad'),('bundleId','com.OmegaMegaGigalIntel.GrannyLegacy'),('bundleId','app.buffer.n1989.titlebuilder'),('appName',' '),('subtitle','<tag>')]:
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):p.build(self.v|{field:value},self.out)
        self.assertFalse(self.out.exists());self.assertRaises(ValueError,p.build,self.v,self.source/'oops.roto');self.assertRaises(ValueError,p.save,self.v,self.source/'bad.1989project')
        self.assertRaises(ValueError,p.check_slots,{p.WAKE:b'{"speed":10.0}'});self.assertRaises(ValueError,p.check_slots,{'overlay/player/godmode.json':b'{}'})
    def test_bad_payload_does_not_create_file(self):
        ov=self.source/'overlay';ov.mkdir();(ov/'special.txt').write_text('unsupported');self.assertRaisesRegex(ValueError,'cannot apply',p.build,self.v,self.out);self.assertFalse(self.out.exists())
if __name__=='__main__':unittest.main()
