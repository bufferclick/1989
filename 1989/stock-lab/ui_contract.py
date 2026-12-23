"""Find player-facing music/asset input wording in ordinary serialized stock menu labels.
Not a decompiler. No game-defined behaviour fields, code, audio, saved values or purchase state.
"""
import collections
import json
import os
from pathlib import Path
import re
import sys
from plain_scenes import banks, need, Unsupported
from public_assets import STOCK

AUDIO=re.compile(r'chas.{0,18}(?:music|theme|song|sound)|(?:music|theme|song).{0,18}chas|custom.?music',re.I)
FILE_HINT=re.compile(r'\.(?:wav|ogg|mp3|roto)\b|\b(?:import|load|browse|select|choose|pick|put|place|copy)\b.{0,52}\b(?:file|folder|directory|music track|mod pack|layout code)s?\b',re.I)
SENSITIVE=re.compile(r'passwor|token|secret|api.?key|authentic|login|leaderboard|https?://|gamejolt|account',re.I)
UI={'Text','TextMeshProUGUI','Button','Slider','Dropdown','TMP_Dropdown','Toggle','InputField','TMP_InputField','Image'}
ANCHORS={'play','quit','shop','game tips','visuals','controls management','custom chase music option','achievements'}

def clean(s):return ' '.join(re.sub(r'<[^<>]{1,40}>','',s).split()).strip('* ').strip()

def readable(s):return isinstance(s,str) and 0<len(s)<=512 and all(c.isprintable() or c in '\t\r\n' for c in s) and not SENSITIVE.search(s)

def final_ugui_text(data):
    """In legacy UnityEngine.UI.Text, m_Text is the final serialized aligned string.
    Only accept one exact UTF-8 length + zero-padded end, never arbitrary 'strings' output.
    """
    found=[]
    for off in range(max(0,len(data)-528+3)//4*4,len(data)-3,4):
        n=int.from_bytes(data[off:off+4],'little');end=off+4+n
        if not 0<n<=512 or (end+3)//4*4!=len(data) or any(data[end:]):continue
        try:s=data[off+4:end].decode('utf8','strict')
        except UnicodeError:continue
        if readable(s) and clean(s):found.append(clean(s))
    return found[0] if len(found)==1 else None

def inspect_labels(apk):
    from UnityPy import Environment
    from UnityPy.streams import EndianBinaryReader
    from UnityPy.files.SerializedFile import SerializedFile
    data,archive=banks(apk);env=Environment();files={}
    while data:
        name,b=data.popitem();need(len(b)>48 and int.from_bytes(b[8:12],'big') in range(17,25),'Unrecognized serialized file');files[name]=SerializedFile(EndianBinaryReader(b),parent=env,name=name)
    def resolve(sf,ptr):
        idx=ptr.m_FileID
        if idx==0:other=sf
        elif 1<=idx<=len(sf.externals):other=files.get(sf.externals[idx-1].path.rsplit('/',1)[-1])
        else:return None
        return other.objects.get(ptr.m_PathID) if other is not None else None
    refs={};scenes={};evidence=[]
    for name,sf in sorted(files.items()):
        if not name.startswith('level'):continue
        nodes={};transforms={};rects=set();parents={};counts=collections.Counter();anchors=set()
        for o in sf.objects.values():
            if o.type.name=='GameObject':nodes[o.path_id]=o.read().m_Name
            elif o.type.name in ('Transform','RectTransform'):
                tr=o.read();go=tr.m_GameObject.m_PathID;transforms[o.path_id]=(go,tr.m_Father.m_PathID)
                if o.type.name=='RectTransform':rects.add(go)
        for go,father in transforms.values():parents[go]=transforms.get(father,(None,None))[0]
        def ancestry(go):
            path=[];seen=set()
            while go is not None and go not in seen and len(path)<40:
                seen.add(go);path.append(nodes.get(go,'?'));go=parents.get(go)
            return path[::-1]
        rows=[]
        for o in sf.objects.values():
            if o.type.name!='MonoBehaviour':continue
            head=o.parse_monobehaviour_head();go=head.m_GameObject.m_PathID
            if go not in rects:continue
            counts['rectBehaviourHeaders']+=1
            script=resolve(sf,head.m_Script)
            if not script or script.type.name!='MonoScript' or script.byte_size>4096:
                counts['unresolvedDescriptor']+=1;continue
            key=(script.assets_file.name,script.path_id)
            if key not in refs:
                d=script.read();refs[key]=d.m_ClassName if d.m_Namespace in ('UnityEngine.UI','TMPro') and d.m_ClassName in UI else None
            kind=refs[key]
            if not kind:continue
            counts[kind]+=1;path=ancestry(go);value=None;method=None;opts=None
            if kind in ('Text','TextMeshProUGUI','Dropdown','TMP_Dropdown') and o.byte_size<=64*1024:
                if o.serialized_type.node:
                    props=o.read_typetree(nodes=o.serialized_type.node)
                    for field in ('m_Text','m_text'):
                        if readable(props.get(field)):value=clean(props[field]);method='typed '+field;break
                    opt=props.get('m_Options');opt=opt.get('m_Options') if isinstance(opt,dict) else None
                    if isinstance(opt,list) and 0<len(opt)<=64 and all(isinstance(e,dict) and readable(e.get('m_Text')) for e in opt):opts=[clean(e['m_Text']) for e in opt]
                elif kind=='Text' and sf.header.endian=='<':
                    value=final_ugui_text(o.get_raw_data());method='standard Text final field'
                if value:counts['decodedLabels']+=1
            if value and value.lower() in ANCHORS:anchors.add(value.lower())
            rows.append((path,kind,value,method,opts))
        # If a group has a music caption, inspect only its immediate siblings/children in the UI.
        caption_groups={tuple(path[:-1]) for path,kind,value,_,_ in rows if value and AUDIO.search(value) and len(path)>2}
        for path,kind,value,method,opts in rows:
            if any(SENSITIVE.search(s) for s in path) or kind=='Image':continue
            group=bool(AUDIO.search('/'.join(path)) or (len(path)>2 and tuple(path[:-1]) in caption_groups) or value and AUDIO.search(value))
            wording=bool(value and FILE_HINT.search(value))
            if not group and not wording:continue
            def display(seg):return seg[:56] if re.fullmatch(r'[\w .,():+\[\]/-]{1,80}',seg) and not re.search(r'[0-9a-f]{20,}',seg,re.I) else '(UI group)'
            row={'scene':name,'uiGroup':[display(s) for s in path[-5:]],'component':kind,'match':'music group' if group else 'input wording'}
            if value:row.update(label=value[:280],labelSource=method)
            if opts:row['authoredOptions']=opts
            if row not in evidence and len(evidence)<120:evidence.append(row)
        scenes[name]={'rectTransforms':len(rects),'counts':dict(counts),'knownScreenLabelMatches':sorted(anchors)}
    return {'archive':archive,'scenes':scenes,'rows':evidence}

def main(apk,out):
    report={'stockSha256':STOCK,'tool':'UI contract reader','source':os.environ.get('GITHUB_SHA'),'run':os.environ.get('GITHUB_RUN_ID'),
            'scope':'Read-only serialized player UI, not a live menu or proof of file import. No game-defined method or field inspection. Stripped or dynamically generated text may be absent.'}
    try:report.update(status='inspected',**inspect_labels(apk))
    except Unsupported as exc:report.update(status='unsupported',reason=str(exc))
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
