"""Non-shipping controls for a signed game's stalled first frame. No release selection.

Keep the AVD, player, game signer/package and boot settings unchanged. Compare plain
and selector installations on clean devices, then alternate ordinary cold launcher starts
with Unity's direct rendering command-line option. Neither a flag nor a dim frame passes.
"""
import argparse,base64,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; TMP=Path(os.environ['RUNNER_TEMP']); PROOF=json.loads((ROOT/'checks/results/mod-studio/v26.16/focused-startup.json').read_bytes()); KIND=os.environ['ROOM_PROFILE']; OUT=TMP/'studio/out'
assert KIND in ('plain','selector') and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'

def prepare():
    def api(path):return json.loads(subprocess.check_output(['gh','api','repos/bufferclick/1989/'+path]))
    run=api('actions/runs/'+str(PROOF['run']));assert run['head_sha']==PROOF['source'] and run['path']=='.github/workflows/1989-mod-studio.yml' and run['head_repository']['full_name']=='bufferclick/1989' and run['conclusion']=='failure'
    job=api('actions/jobs/'+str(PROOF['reviewJob']));assert job['name']=='review' and job['conclusion']=='success' and job['run_id']==run['id']
    index,=[json.loads(n['message']) for n in api(f"check-runs/{job['id']}/annotations?per_page=100") if n['title']=='1989 Android index']
    oid,digest=index['1989.apk'];m=PROOF['player'];assert oid==PROOF['reviewedApkBlob'] and digest==m['sha256'] and m['package']=='app.buffer.n1989.player'
    b=api('git/blobs/'+oid);data=base64.b64decode(b['content']);assert b['sha']==oid and len(data)==m['bytes']==b['size'] and hashlib.sha256(data).hexdigest()==digest
    OUT.mkdir(parents=True);(OUT/'1989.apk').write_bytes(data);(OUT.parent/'manager-package').write_text(m['package']+'\n')

def run():
    sys.path.insert(0,str(ROOT/'spawn-build'));import import_test as t
    from title_observation import observe
    from PIL import Image
    import io
    r=t.r;assert r.identity(r.MANAGER)==PROOF['player'];r.install_stock(r.APK)
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    r.shell('dumpsys','SurfaceFlinger','--timestats','-enable');out=[]
    def watch(pkg,stage):
        with Image.open(r.base.REFS/'before-play.png') as f:ref=f.convert('L')
        ts=time.monotonic();raw=None;matched=False
        while time.monotonic()-ts<65:
            raw=r.base.snap(pkg)
            if raw and Image.open(io.BytesIO(raw)).size==(1440,720) and r.base.labels_match(raw,ref,r.base.TITLE):matched=True;break
            time.sleep(1.5)
        obs=observe(r,pkg,stage,matched);obs.update(seconds=round(time.monotonic()-ts,1),options=False)
        if raw:(OUT/(stage+'.png')).write_bytes(raw)
        pid=obs['pid']
        if re.fullmatch('[0-9]+',pid):
            # Only short categorical signatures from the test game's own log/threads.
            log=r.adb('logcat','--pid',pid,'-d','-v','brief',timeout=20)
            markers={'vulkan':r'\bvulkan\b','gles':r'OpenGL ES|OpenGLES','eglFailure':r'EGL_BAD|eglSwapBuffers.*fail','deviceLost':r'VK_ERROR_DEVICE_LOST|context lost', 'bufferWait':r'dequeueBuffer.*(?:timeout|timed out)|fence.*timeout', 'fatal':r'FATAL EXCEPTION|Fatal signal', 'nativeBridge':r'native.?bridge|ndk_translation', 'mainThreadHang':r'Application Not Responding|Input dispatching timed out', 'directFlag':r'force-gfx-direct','unityException':r'(NullReference|MissingReference|IndexOutOfRange|Argument)Exception', 'assetFailure':r'(unable|failed) to (?:load|read) (?:asset|serialized)|serialization layout', 'lowMemory':r'out of memory|onTrimMemory'}
            obs['logCounts']={key:len(re.findall(value,log,re.I)) for key,value in markers.items()}
            ps=r.shell('ps','-AT','-o','PID,TID,NAME,STAT,WCHAN');threads=[]
            for line in ps.splitlines():
                parts=line.split()
                if len(parts)==5 and parts[0]==pid and (parts[1]==pid or re.search(r'Unity|GfxDevice|RenderThread|Job.Worker',parts[2],re.I)):
                    threads.append([('main' if parts[1]==pid else parts[2])[:24],parts[3][:8],parts[4][:32]])
            obs['threadStates']=threads[:24]
        if matched and pkg==r.COPY:
            t.options(r.intro_tools(),stage,KIND=='selector');obs['options']=True
        out.append(obs);print('::notice title=Render control stage::'+json.dumps(obs,separators=(',',':')),flush=True)
    r.base.start(r.GAME,r.LAUNCH);watch(r.GAME,'stock');r.shell('input','keyevent','KEYCODE_HOME');r.shell('am','force-stop',r.GAME)
    assert 'Success' in r.adb('install',r.MANAGER);r.home();r.own('0 mods loaded');sel=KIND=='selector'
    if sel:r.ui.push(ROOT/'mods'/t.slug,t.slug);r.add(t.slug);r.own(t.row+', In use')
    r.ui.tap(r.tap_sign(int(sel),'Install'));r.opened_game(r.COPY);watch(r.COPY,'installer');installed=t.read_installed(sel,builtins=False)
    for i,direct in enumerate((False,True,False,True),1):
        r.shell('input','keyevent','KEYCODE_HOME');r.shell('am','force-stop',r.COPY)
        extra=['--es','unity','-force-gfx-direct'] if direct else []
        assert 'Status: ok' in r.adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000',*extra,'-n',r.COPY+'/'+r.STATS_ACTIVITY,timeout=100)
        watch(r.COPY,('direct-' if direct else 'default-')+str(i))
    result=dict(player=PROOF['player']['sha256'],profile=KIND,installed=installed,stages=out,scope='Diagnostic only. Renderer option supplied on alternating cold starts; no altered APK, release, relaxed title matcher, or repeated install.')
    (OUT/'render-control.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Render comparison::'+json.dumps({s['stage']:[s['visibleTitle'],s['options']] for s in out}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=('prepare','run'));{'prepare':prepare,'run':run}[p.parse_args().stage]()
