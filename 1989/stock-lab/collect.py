"""Collect the allowlisted evidence from a completed stock-lab run; never download the game.
Usage: python collect.py interaction|contract|layout RUN EXPECTED_FULL_HEAD_SHA NEW_DIRECTORY
Uses read-only `gh api` calls. The Git object IDs in the review job are also usable when the
Actions ZIP is unavailable. Require the selected source, run, job, artifact and file digests.
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
from pathlib import Path

REPO='bufferclick/1989'
BRANCH='arena/8537d727-captest'
MODES={
    'interaction': ('1989-stock-lab', 'test', 'stock-lab-frames', ('record.json','real-hud.png','chooser.png','stick-editor.png','music-art-held.png','music-caption-held.png','music-caption-released.png')),
    'layout': ('1989-stock-lab','test','stock-lab-frames',('record.json','01-original.png','02-profile-a.png','03-profile-b.png','04-restored.png','cold-between.png')),
    'title': ('1989-stock-lab','test','stock-lab-frames',('record.json','title-before.png','working-options.png','granny-after.png','legacy-held.png','legacy-after.png')),
    'contract': ('1989-ui-contract','inspect','stock-ui-contract',('contracts.json',)),
}

def get(endpoint):
    return json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/{endpoint}'],timeout=75))

def require(value,reason):
    if not value:raise ValueError(reason)

def collect(mode,rid,source,dest):
    require(rid>0 and re.fullmatch('[0-9a-f]{40}',source),'Specify run ID and full source commit')
    require(not dest.exists(),'Choose a new evidence directory')
    workflow,first,artifact,files=MODES[mode];prefix=f'actions/runs/{rid}'
    run=get(prefix);require((run['conclusion'],run['head_sha'],run['head_branch'],run['path'],run['head_repository']['full_name'])==('success',source,BRANCH,f'.github/workflows/{workflow}.yml',REPO),'Run/source mismatch or run not successful')
    jobs=get(prefix+'/jobs')['jobs'];require(len(jobs)==2 and {j['name'] for j in jobs}=={first,'review'} and all(j['conclusion']=='success' for j in jobs),'Unexpected jobs');review=next(j['id'] for j in jobs if j['name']=='review')
    art,=get(prefix+'/artifacts')['artifacts'];require(art['name']==artifact and not art['expired'],'Missing artifact provenance')
    chunks={};hashes={}
    for n in get(f'check-runs/{review}/annotations?per_page=100'):
        if n['title']!='Stock lab evidence':continue
        filename,oid,digest=n['message'].split()
        require(filename in files and filename not in chunks and re.fullmatch('[0-9a-f]{40}',oid) and re.fullmatch('[0-9a-f]{64}',digest),'Unexpected annotation')
        blob=get('git/blobs/'+oid);require(blob['encoding']=='base64' and 0<blob['size']<4194304,'Unrecognized blob')
        b=base64.b64decode(''.join(blob['content'].split()),validate=True)
        require(oid==blob['sha']==subprocess.check_output(['git','hash-object','--stdin'],input=b).decode().strip() and len(b)==blob['size'] and hashlib.sha256(b).hexdigest()==digest,'Blob integrity mismatch')
        chunks[filename]=b;hashes[filename]=digest
    record=json.loads(chunks[files[0]])
    if mode=='layout' and 'cold-between.png' not in record['sha256']:files=files[:-1]
    if mode=='title':
        files=tuple(f for f in files if f in files[:3] or f in record['sha256'])
    require(set(chunks)==set(files),'Incomplete evidence set')
    require(int(record['run'])==rid and record['source']==source,'Result/source mismatch')
    if mode!='contract':require(record['experiment']==mode and all(hashes[f]==record['sha256'][f] for f in files[1:]),'Frame/result mismatch')
    prov=dict(run=rid,source=source,jobs={j['name']:j['id'] for j in jobs},artifact=art['id'],sha256=hashes)
    dest.mkdir(parents=True,exist_ok=False)
    for f,b in chunks.items():(dest/f).write_bytes(b)
    (dest/'provenance.json').write_text(json.dumps(prov,indent=2)+'\n');print(f'{len(files)} verified evidence files from {rid}, artifact {art["id"]} -> {dest}')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=MODES);a.add_argument('run',type=int);a.add_argument('source');a.add_argument('dest',type=Path);v=a.parse_args();collect(v.mode,v.run,v.source,v.dest)
