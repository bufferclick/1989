"""Recover the read-only review index from the EXACT passed run. One notice, not one per file.
GitHub limits notices per step. The earlier review job already addressed these public items;
this script needs only read permissions. It never runs an artifact nor creates a new APK/key.
"""
import hashlib,json,os,subprocess,zipfile
from pathlib import Path
REPO='bufferclick/1989';BRANCH='arena/8537d727-captest'
def get(path):return json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/'+path]))
def main():
    p=json.loads(Path(__file__).with_name('release.json').read_text());r=get(f"actions/runs/{p['run']}");assert (r['head_sha'],r['path'],r['head_branch'],r['head_repository']['full_name'],r['conclusion'])==(p['source'],'.github/workflows/1989-mod-studio.yml',BRANCH,REPO,'success')
    art,=get(f"actions/runs/{p['run']}/artifacts")['artifacts'];assert art['id']==p['artifact'] and art['name']=='mod-studio-output' and art['digest']=='sha256:'+p['archiveSha256'] and not art['expired'] and art['size_in_bytes']<64*1024**2
    f=Path(os.environ['RUNNER_TEMP'])/'verified-studio-output.zip'
    with f.open('xb') as dst:subprocess.run(['gh','api',f"repos/{REPO}/actions/artifacts/{art['id']}/zip"],stdout=dst,check=True)
    assert hashlib.sha256(f.read_bytes()).hexdigest()==p['archiveSha256'];index={}
    with zipfile.ZipFile(f) as z:
        assert len(z.namelist())==len(set(z.namelist()));record=json.loads(z.read('record.json'));assert record['source']==p['source'] and record['run']==p['run'] and record['stockStillExact']
        for n in ('1989-Mod-Studio.apk','record.json','stock-wake.mp4','fast-wake.mp4',*(k+'.png' for k in 'empty loaded signed-two conflicts game-project game-two game-wake-only game-plain login-panel stock-hud fast-hud stock-pause fast-pause'.split())):
            assert z.getinfo(n).file_size<16*1024**2;b=z.read(n);sha=hashlib.sha256(b).hexdigest();assert n=='record.json' or record['sha256'][n]==sha
            index[n]=[subprocess.check_output(['git','hash-object','--stdin'],input=b).decode().strip(),sha]
    print('::notice title=Verified Studio release index::'+json.dumps(index,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
