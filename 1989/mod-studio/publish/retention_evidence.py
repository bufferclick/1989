"""Verify an issued predecessor’s populated-device readback, distinct from public OTA."""
import json,re
from upgrade_pair import POPULATED_FROM


def retention(get,job,artifact,source,run,previous,manager):
    pair=(previous['versionName'],manager['versionName'])
    if POPULATED_FROM.get(pair[1])!=pair[0]:raise ValueError('Unknown retention control')
    repair=pair[0]=='26.20'
    renderers=('Vulkan','Auto') if repair else ('OpenGL ES 3','OpenGL ES 3')
    rows=[json.loads(a['message']) for a in get(f'check-runs/{job}/annotations?per_page=100') if a['title']==f'Populated {pair[0]} repair upgrade' and a['annotation_level']=='notice']
    if len(rows)!=1:raise ValueError('No unique populated save check on selected build')
    receipt=rows[0];keys=('beforeOwned','publicExportWithoutUnity','oldHostUnchanged','staleInstallerRejected','afterOwned','coldPlayable','resetKeptExport','partialKeptOwnership')
    if not (all(receipt.get(k) is True for k in keys) and receipt['source']==source and receipt['run']==run and
            (receipt['oldPlayer'],receipt['devPlayer'])==(previous['sha256'],manager['sha256']) and
            (receipt['fromEdition'],receipt['toEdition'])==pair and receipt.get('oldHostExportOnly') is repair and
            receipt['matchingExportedEntries']>0 and (receipt['beforeBalance'],receipt['afterBalance'],receipt['partialBalance'])==(937,937,852) and
            (receipt['oldSavedRenderer'],receipt['newSelectedRenderer'],receipt['resetFrom'],receipt['resetTo'])==renderers+('OpenGL ES 3','Auto') and
            receipt['gamePackage']=='app.buffer.n1989.grannylegacy.modded' and len(receipt['gameSigner'])==1 and receipt['gameSigner']!=manager['signerSha256'] and
            len({receipt[k] for k in ('oldGame','newGame')})==2 and all(re.fullmatch('[0-9a-f]{64}',h) for h in (receipt['oldGame'],receipt['newGame'],*receipt['gameSigner'])) and
            artifact['name']=='populated-save-retention' and not artifact['expired'] and artifact['size_in_bytes']>0 and re.fullmatch('sha256:[0-9a-f]{64}',artifact['digest'])):
        raise ValueError('Incomplete populated predecessor readback')
    return dict(job=job,artifact=artifact['id'],digest=artifact['digest'],observation=receipt)
