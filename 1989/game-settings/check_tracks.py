"""Installed Mod Menu → Files → sign → real Unity AudioClip readback.
Only fixture tones, no stock or user audio leaves the test device/runner.
"""
import math, struct, sys, wave, zipfile, re, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'mod-studio/ci'), str(ROOT/'world-settings')]
import device_studio as r
from local_game import title,shop
from recipe import ASSET,select,read
from music_clips import CLIPS


def tone(path,rate,ch,hz):
    pcm=b''.join(struct.pack('<'+'h'*ch,*[round(5000*math.sin(2*math.pi*(hz+i*64)*n/rate)) for i in range(ch)]) for n in range(rate*2))
    with wave.open(str(path),'wb') as w:w.setparams((ch,2,rate,0,'NONE','not compressed'));w.writeframes(pcm)
    return pcm


def clips(filename):
    with zipfile.ZipFile(filename) as z:banks,_=select(z.read(ASSET),re.compile(r'sharedassets[01]\.assets'))
    return {i:{o.peek_name():o.read_typetree() for o in read(banks[f'sharedassets{i}.assets']).objects.values() if o.type.name=='AudioClip'} for i in CLIPS}


def verify(filename,baseline,chosen,spider):
    from fmod_toolkit import raw_to_wav
    import io
    got=clips(filename);assert got.keys()==baseline.keys()
    with zipfile.ZipFile(filename) as signed,zipfile.ZipFile(r.APK) as stock:
        for i,groups in CLIPS.items():
            member=f'assets/bin/Data/sharedassets{i}.resource';before=stock.read(member);data=signed.read(member);assert data.startswith(before)
            assert got[i].keys()==baseline[i].keys();wanted={n:('chase' if spider and k=='spider' else k) for k,ns in groups.items() for n in ns};locations={};end=len(before)
            for n,c in got[i].items():
                k=wanted.get(n)
                if k not in chosen:assert c==baseline[i][n],n;continue
                hz,ch,pcm=chosen[k];rs=c['m_Resource'];assert rs['m_Source']==member.split('/')[-1] and c['m_Frequency']==hz and c['m_Channels']==ch and c['m_BitsPerSample']==16 and c['m_LoadType']==2 and c['m_CompressionFormat']==0 and abs(c['m_Length']-2)<1e-6,n
                off,size=rs['m_Offset'],rs['m_Size'];assert len(before)<=off and off%32==0 and off+size<=len(data);end=max(end,off+size)
                if k in locations:assert locations[k]==(off,size);continue
                locations[k]=(off,size);wav,=raw_to_wav(data[off:off+size],'test',ch,hz).values()
                with wave.open(io.BytesIO(wav)) as w:assert w.getframerate()==hz and w.getnchannels()==ch and w.readframes(w.getnframes())==pcm
            assert end==len(data),'Unexpected second copy or unbound audio'


def run():
    manager,p=r.M,r.COPY;assert manager.endswith('.rehearsal');r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    for k in ['Custom-Music','Unlock-All']:
        f=r.OUT/(k+'.roto');r.ui.push(f,f.name);r.add(f.name)
    def sign(op):r.ui.tap(r.tap_sign(2,op));r.opened_game(p);title(p)
    def node(text,app=p):return r.ui.wait(lambda n:n.get('package')==app and text in (n.get('text'),n.get('content-desc')),timeout=25)
    def click(text,app=p):r.ui.tap(node(text,app))
    def open_mod(label):r.shell('input','tap','340','490');click(label+'  ·  1.0')
    def music():open_mod('Custom Music');click('Tracks and spider chase');node('Custom Music')
    def control(text):
        for _ in range(4):
            for n in r.ui.tree():
                if n.get('package')==p and text in (n.get('text'),n.get('content-desc')):return n
            r.shell('input','swipe','720','526','720','220','270')
        raise AssertionError('Music control not reachable: '+text)
    def back_from_music():click('Back');click('Close');title(p)
    chosen={}
    for k,rate,ch,hz in [('title',32000,2,680),('background',44100,1,330),('chase',24000,2,990)]:
        f=r.D/(k+'.wav');chosen[k]=(rate,ch,tone(f,rate,ch,hz));r.ui.push(f,f.name)
    sign('Install');base=clips(r.APK)
    open_mod('Unlock All');click('Coin-shop purchases');click('Unlock missing items');node('Unlocked 50 missing items. Reopen the Shop or Inventory to see them.')
    click('Coin-shop purchases');click('Unlock missing items');node('Unlocked 12 missing items. Reopen the Shop or Inventory to see them.');click('Unlock missing items');node('Already owned. Nothing changed.');click('Back');click('Close');shop(p,'all-owned-zero-coins',0,unlocked=True)
    print('::notice title=Local unlock readback::Mod Menu added 50 missing colours, then 12 missing local purchases. Repeat added none. Shop showed the Grandpa prerequisite unlocked and still zero coins.',flush=True)
    music()
    for k in chosen:
        r.ui.tap(control('Choose '+k+' track'));r.ui.file_row(k+'.wav');node('Custom Music');assert control({'title':'Title menu','background':'Ordinary gameplay','chase':'Chase'}[k]).get('checked')=='true'
    spider='replace current chase music with the spider chase music?';r.ui.tap(control(spider));node('Custom Music');back_from_music();r.home();sign('Update');verify(r.installed_copy(p),base,chosen,True)
    print('::notice title=Installed music readback::Title, ordinary gameplay, normal/alternate Granny hunt clips and opted-in spider hunt resolved to the selected PCM through FMOD. All unrelated clips and original sample data matched stock.',flush=True)
    music();r.ui.tap(control('Ordinary gameplay'));node('Custom Music');r.ui.tap(control(spider));node('Custom Music');back_from_music();r.home();sign('Update');verify(r.installed_copy(p),base,{k:v for k,v in chosen.items() if k!='background'},False)
    print('::notice title=Independent restore::Turning off ordinary gameplay and spider coverage restored their stock clip metadata and audio while leaving title and regular chase custom.',flush=True)

if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Music and inventory::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2100:],flush=True);r.screen('tracks-failure.png');raise
