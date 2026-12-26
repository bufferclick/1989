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
from player_guides import audit
from widget_map import widget_details
from text_labels import ANCHORS, SENSITIVE, calibrate, clean, readable, tmp_field

AUDIO=re.compile(r'chas.{0,24}(?:music|theme|song|sound|track)|(?:music|theme|song|sound|track).{0,24}chas|custom.{0,16}(?:music|audio|track|song)|soundtrack', re.I)
FILE_HINT=re.compile(r'\.(?:wav|ogg|mp3|roto|json|txt)\b|\b(?:import|export|browse|subtitle|modding|mods|translation pack|file picker|custom folder)\b|\b(?:load|select|choose|pick|put|place|copy|paste|enter)\b.{0,52}\b(?:file|folder|directory|music track|mod pack|layout code|your own|seed)s?\b', re.I)
TITLE=re.compile(r'^_?(?:(?:main|menu|game)[ _-]?)?(?:logo|title|sub[ _-]?title)(?:[ _-]?(?:image|text|granny|legacy))?\d*$',re.I)
UI={'Text','TextMeshProUGUI','Button','Slider','Dropdown','TMP_Dropdown','Toggle','InputField','TMP_InputField','Image','RawImage'}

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
    refs={};scenes={};evidence=[];widgets={}
    for name,sf in sorted(files.items()):
        if not name.startswith('level'):continue
        nodes={};transforms={};rects=set();parents={};counts=collections.Counter();anchors=set()
        active={};bounds={}
        for o in sf.objects.values():
            if o.type.name=='GameObject':
                d=o.read();nodes[o.path_id]=d.m_Name;active[o.path_id]=bool(d.m_IsActive)
            elif o.type.name in ('Transform','RectTransform'):
                tr=o.read();go=tr.m_GameObject.m_PathID;transforms[o.path_id]=(go,tr.m_Father.m_PathID)
                if o.type.name=='RectTransform':
                    rects.add(go)
                    bounds[go]={key:[round(v.x,2),round(v.y,2)] for key,v in [('anchorMin',tr.m_AnchorMin),('anchorMax',tr.m_AnchorMax),('pivot',tr.m_Pivot),('position',tr.m_AnchoredPosition),('sizeDelta',tr.m_SizeDelta),('scale',tr.m_LocalScale)]}
        for go,father in transforms.values():parents[go]=transforms.get(father,(None,None))[0]
        def ancestry(go):
            path=[];seen=set()
            while go is not None and go not in seen and len(path)<40:
                seen.add(go);path.append(nodes.get(go,'?'));go=parents.get(go)
            return path[::-1]
        rows=[];identities=[];stripped={}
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
            if any(SENSITIVE.search(s) for s in path):continue
            if kind in ('Text','TextMeshProUGUI','Dropdown','TMP_Dropdown') and o.byte_size<=64*1024:
                if o.serialized_type.node:
                    props=o.read_typetree(nodes=o.serialized_type.node)
                    for field in ('m_Text','m_text'):
                        if readable(props.get(field)):value=clean(props[field]);method='typed '+field;break
                    opt=props.get('m_Options');opt=opt.get('m_Options') if isinstance(opt,dict) else None
                    if isinstance(opt,list) and 0<len(opt)<=64 and all(isinstance(e,dict) and readable(e.get('m_Text')) for e in opt):opts=[clean(e['m_Text']) for e in opt]
                elif kind=='Text' and sf.header.endian=='<':
                    value=final_ugui_text(o.get_raw_data());method='standard Text final field'
                elif kind=='TextMeshProUGUI' and sf.header.endian=='<':
                    stripped[len(rows)]=o.get_raw_data()
            rows.append((path,kind,value,method,opts));identities.append((go,o))
        offset, witnesses = calibrate(stripped.values())
        if offset is not None:
            for i, raw in stripped.items():
                path,kind,_,_,opts=rows[i];value=tmp_field(raw,offset)
                rows[i]=(path,kind,value,'calibrated TMP label',opts)
        if name=='level0':widgets[name]=widget_details(sf,files,rows,identities,parents,transforms,nodes,bounds,active,offset)
        anchors={value.casefold() for _,_,value,_,_ in rows if value and value.casefold() in ANCHORS}
        counts['decodedLabels']=sum(bool(value) for _,_,value,_,_ in rows)
        # Include bounded immediate UI neighbours (e.g., toggle + caption/description).
        # Do not count an entire shop or options screen as part of an input.
        populations=collections.Counter(tuple(path[:i]) for path,*_ in rows for i in range(1,len(path)+1))
        groups=set()
        for path,kind,value,_,_ in rows:
            if not (value and AUDIO.search(value) or any(AUDIO.search(seg) for seg in path[-2:])):continue
            for i in (len(path)-1,len(path)-2):
                if i>=3 and 1<populations[tuple(path[:i])]<=16:groups.add(tuple(path[:i]))
        for path,kind,value,method,opts in rows:
            group=bool(any(tuple(path[:i]) in groups for i in range(3,len(path)+1)) or AUDIO.search('/'.join(path)) or value and AUDIO.search(value))
            wording=bool(value and FILE_HINT.search(value))
            title=any(TITLE.fullmatch(seg) for seg in path[-2:])
            edit=kind in ('InputField','TMP_InputField')
            if not (title or edit or (group or wording) and kind not in ('Image','RawImage')):continue
            def display(seg):return seg[:56] if re.fullmatch(r'[\w .,():+\[\]/-]{1,80}',seg) and not re.search(r'[0-9a-f]{20,}',seg,re.I) else '(UI group)'
            row={'scene':name,'uiGroup':[display(s) for s in path[-5:]],'component':kind,'match':'input wording' if wording else 'editable UI' if edit else 'title UI name' if title else 'music group'}
            if value and not edit:row.update(label=value[:600],labelSource=method)
            if opts:row['authoredOptions']=opts
            if row not in evidence and len(evidence)<180:evidence.append(row)
        scenes[name]={'rectTransforms':len(rects),'counts':dict(counts),'knownScreenLabelMatches':sorted(anchors),'tmpCalibration':{'offset':offset,'anchorLabels':witnesses,'eligible':len(stripped)}}
    return {'archive':archive,'scenes':scenes,'rows':evidence,'widgetMap':widgets}

def main(apk,out):
    report={'stockSha256':STOCK,'tool':'UI contract reader','source':os.environ.get('GITHUB_SHA'),'run':os.environ.get('GITHUB_RUN_ID'),
            'scope':'Read-only serialized player UI, not a live menu or proof of file import. No game-defined method or field inspection. Only known renderers, fields and matched UI groups. Stripped, dynamically generated, long and sensitive labels may be absent.'}
    try:report.update(status='inspected',**inspect_labels(apk),packagedGuides=audit(apk))
    except Unsupported as exc:report.update(status='unsupported',reason=str(exc))
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
