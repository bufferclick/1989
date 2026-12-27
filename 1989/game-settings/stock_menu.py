"""Inspect stock title/pause UI layout and audio clip bindings for the signed-copy settings.
Emits component names, authored rectangles and sound references, not source game media.
"""
import base64,json,re,sys,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'spawn-lab'),str(ROOT/'intro-lab')]
from selector import Bank
from survey import Level
from recipe import ASSET,select,stock_zip,read

def one_name(z,suffix):
    name,=[n for n in z.namelist() if n.endswith(suffix)];return name

def source_settings(bank, go, source, tree):
    """Static source controls, not proof of a playing clip in the bedroom."""
    tr=bank.tr[go].path_id;inactive=[]
    while tr:
        t=bank.sf.objects[tr].read();g=t.m_GameObject.m_PathID
        if not bank.sf.objects[g].read_typetree()['m_IsActive']:inactive.append(bank.names[g])
        tr=t.m_Father.m_PathID
    fields={k:tree[k] for k in ('m_Enabled','m_PlayOnAwake','m_Volume','m_Pitch','Loop','Mute','OutputAudioMixerGroup') if k in tree}
    return dict(path=bank.path(bank.tr[go].path_id),source=source.path_id,clip=tree.get('m_audioClip',tree.get('m_Resource')),inactive=inactive,fields=fields)

def collect(apk):
    with stock_zip(apk) as z:
        external=[(m.filename,m.file_size) for m in z.infolist() if m.filename.endswith(('.resource','.resS'))];
        raw=z.read(ASSET);level=Level(z,raw);banks,_=select(raw,re.compile(r'level0|sharedassets0\.assets|globalgamemanagers'))
    from stock_controls import display_sprites,faces
    common=read(banks['sharedassets0.assets']);font=level.typed(common.objects[845]);atlas=common.objects[font['m_AtlasTextures'][0]['m_PathID']].read_typetree();button=common.objects[751].read_typetree();art=common.objects[button['m_RD']['texture']['m_PathID']].read_typetree()
    print('::notice title=Gameplay text and menu edge::'+str([font['m_Name'],font['m_FaceInfo'],[atlas[k] for k in ('m_TextureFormat','m_Width','m_Height','m_StreamData')],button['m_Name'],button['m_Rect'],button['m_RD']['textureRect'],[art[k] for k in ('m_TextureFormat','m_Width','m_Height','m_StreamData')]]),flush=True)
    from stock_controls import preset_inputs
    preset_inputs(apk,level,raw)
    display_sprites(level,read(banks['sharedassets0.assets']))
    faces(level,read(banks['level0']),read(banks['sharedassets0.assets']))
    from stock_controls import inspect
    inspect(level,banks['globalgamemanagers'],banks['sharedassets0.assets'])
    from stock_controls import skin_material
    skin_material(level,read(banks['sharedassets0.assets']))
    result={};basic={'UnityEngine.UI.Button','UnityEngine.UI.Slider','UnityEngine.UI.Toggle','UnityEngine.EventSystems.EventTrigger'}
    for scene,sf in [('title',read(banks['level0'])),('house',level.sf)]:
        b=Bank(sf,level);rows=[];sounds=[]
        for g,tr in b.tr.items():
            name=b.names[g];path=b.path(tr.path_id)
            match= (scene=='title' and (path.startswith('UI/FirstPart/') and path.count('/')<=3 or ('visual' in path.lower() and path.count('/')<=5))) or (scene=='house' and ('ControlsManagement' in path or 'Pause' in path or re.search('Joystick|CrouchStand|Crouching|MoveStick',path,re.I)) and path.count('/')<=5)
            parts=[]
            if scene=='title' and re.search(r'Inventory|ItemSkins|InvB$|SkinInv|/WPKey|/CarKey',path,re.I) and not re.search('TextMesh|/Label|Background|Checkmark',path,re.I):match=True
            for part in sf.objects[g].read_typetree()['m_Component']:
                o=sf.objects[part['component']['m_PathID']];kind=o.type.name if o.type.name!='MonoBehaviour' else level.script(o)[1]
                if scene=='title' and kind=='ToggleOn_CertainColor' and '/InventorySkins/' in path:
                    t=level.typed(o);result.setdefault('inventoryOptions',[]).append([path,t['ItemColoredPref'],t['PrefIntSpecific'],t['SpecificNameForColorPref']])
                if scene=='title' and path in ('UI/FirstPart/PlayB','UI/FirstPart/QuitB','UI/FirstPart/ShopB') and kind=='UnityEngine.UI.Button':
                    calls=level.typed(o)['m_OnClick']['m_PersistentCalls']['m_Calls']
                    result.setdefault('titleFeedback',{})[name]=[[c['m_MethodName'],c['m_Target']['m_PathID'],c['m_Mode'],c['m_Arguments']['m_FloatArgument']] for c in calls if c['m_MethodName'] in ('OnClickSound','set_volume')]
                if scene=='title' and path.startswith('UI/Shop/') and kind=='UnityEngine.UI.Button':
                    for c in level.typed(o)['m_OnClick']['m_PersistentCalls']['m_Calls']:
                        if 'Buy' in c['m_MethodName']:result.setdefault('coinOptions',[]).append([path,c['m_MethodName']])
                if kind=='ColorToyCapsule':
                    t=level.typed(o);result['capsuleTargets']={k:[v,(b.path(b.tr[g2].path_id) if g2 in b.tr else '') if not v['m_FileID'] else target.peek_name(),target.type.name] for k in ('InvB','WPKey_Rainbow','CarKey_Pink','Pliers','Screwdriver','InsertCoin') for v in [t[k]] for target in [(sf if v['m_FileID']==0 else read(banks['sharedassets0.assets'])).objects[v['m_PathID']]] for g2 in [target.path_id if v['m_FileID'] or target.type.name=='GameObject' else (target.parse_monobehaviour_head() if target.type.name=='MonoBehaviour' else target.read()).m_GameObject.m_PathID]}
                if kind=='AudioSource' and re.search(r'music|chase|theme|ambient|ambien|spider|button|click',path,re.I):
                    t=o.read_typetree();sounds.append([path,o.path_id,t['m_audioClip'] if 'm_audioClip' in t else t.get('m_Resource'),t.get('m_PlayOnAwake')])
                    if path.endswith(('/BG_Musik','/BG_Musik_SpiderCellar','/GrannyHuntMusic','/MomSpiderHuntSound')) or scene=='title' and o.path_id==2098:
                        result.setdefault('musicSources',[]).append(source_settings(b,g,o,t))
                if not match:continue
                info=None
                if kind in basic:
                    t=level.typed(o);info=[(k,[(c['m_MethodName'],c['m_Target']) for c in v['m_PersistentCalls']['m_Calls']]) for k,v in t.items() if isinstance(v,dict) and 'm_PersistentCalls' in v]
                elif kind=='UnityEngine.UI.Image':info=level.typed(o).get('m_Sprite')
                elif kind=='TMPro.TextMeshProUGUI':info=level.typed(o)['m_text'][:55]
                if kind not in ('RectTransform','Transform','CanvasRenderer'):parts.append([kind,o.path_id,info])
            if match and tr.type.name=='RectTransform':
                t=tr.read_typetree();rows.append([path,[t[k] for k in ('m_AnchorMin','m_AnchorMax','m_AnchoredPosition','m_SizeDelta','m_LocalScale','m_Pivot')],parts]);
        extra={}
        for o in sf.objects.values():
            if o.type.name!='MonoBehaviour':continue
            kind=level.script(o)[1];g=o.parse_monobehaviour_head().m_GameObject.m_PathID
            if kind in ('ColorToyCapsule','ControlsAndShit','MainMenu') or re.search('skin|capsule|toy|colou?r|joystick|crouch',kind,re.I) or re.search(r'^((Item)?Colou?r|ChaseMusic|Inventory|MusicManager)',kind,re.I):
                d=level.typed(o);extra[kind]=[b.path(b.tr[g].path_id),{k:v for k,v in d.items() if re.search('clip|music|sound|chase|skin|colou?r|purchas|usageUI|customized|stick|pref|itemName',k,re.I) and len(str(v))<550},list(d)]
        result[scene]=dict(ui=rows,sounds=sounds,fields=extra)
    result['audioClips']={name:[[o.path_id,o.peek_name()] for o in sf.objects.values() if o.type.name=='AudioClip' and re.search('spider|music|chase|theme|ambient|ambien|button|click|grannymenu',o.peek_name() or '',re.I)] for name,sf in [('sharedassets0',read(banks['sharedassets0.assets'])),('sharedassets1',level.shared)]}
    sys.path.insert(0,str(ROOT/'local-game'));from portable_keys import stock_names
    result['localChoices']=sorted(k for k in stock_names(apk) if re.search('BOUGHT|rainbow|pink|brown|purple|gray|WPKey|CarKey_|Pliers_|ChainCutter_|Screwdriver_',k,re.I))
    # Only adjacent stock, offline inventory wording. Colour keys may be composed, not literals.
    import struct
    with stock_zip(apk) as z:
        md=z.read(one_name(z,'/global-metadata.dat'));table,n,chars,size=struct.unpack_from('<4I',md,8);literals=[md[chars+o:chars+o+k].decode('utf8','replace') for k,o in struct.iter_unpack('<II',md[table:table+n])]
    result['colourWords']=[s for s in literals if len(s)<90 and re.search('unlock|skin|owned|weaponkey|_color|color_|capsule|cutter_|_obtained|inventory',s,re.I)]
    result['colourNeighbors']=[literals[max(i-4,0):i+5] for i,s in enumerate(literals) if s in ('WPKey','Rainbow','CarKey','Pliers','ChainCutter','Brown')]
    result['musicStorage']={'external':external,'clips':{}}
    for bank,sf,ids in [('title',read(banks['sharedassets0.assets']),(696,701,707,699)),('house',level.shared,(1731,1782,1927,1977,1993,1998,2045,1665,1764,2016,1827,1817))]:
        for i in ids:
            clip=sf.objects[i].read_typetree();result['musicStorage']['clips'][clip['m_Name']]=[bank,i,clip.get('m_Resource'),clip['m_LoadType'],clip['m_CompressionFormat'],clip['m_Frequency'],clip['m_Channels'],clip['m_Length']]
    common=read(banks['sharedassets0.assets']);click=common.objects[699].read_typetree();clip=click['m_Resource']
    with stock_zip(apk) as source:
        with source.open('assets/bin/Data/'+clip['m_Source']) as inp:
            inp.seek(clip['m_Offset']);sample=inp.read(clip['m_Size']);result['clickFormat']=[sample[:4].decode(),*struct.unpack_from('<6I',sample,4)]
    from feedback_recipe import inspect_cue
    result['stockCue']=inspect_cue(sample,clip['m_Source'],699,click,result['title'])
    result['postureClips']={}
    for o in level.shared.objects.values():
        if o.type.name=='AnimationClip' and re.search('Hukar|ReserSig|Player.*(Crouch|Stand)',o.peek_name() or '',re.I):
            t=o.read_typetree();result['postureClips'][o.peek_name()]={k:[{a:c.get(a) for a in ('path','attribute','classID','script') if a in c} for c in t.get(k,[])][:48] for k in ('m_FloatCurves','m_PositionCurves','m_ScaleCurves')}
    result['titleFonts']=[o.peek_name() for bank in (read(banks['level0']),common,level.scripts) for o in bank.objects.values() if o.type.name=='Font']
    result['titleArt']={}
    for idx in (791,734):
        sprite=common.objects[idx].read_typetree();rd=sprite['m_RD'];result['titleArt'][idx]=[sprite['m_Name'],sprite['m_Rect'],rd.get('textureRect'),rd.get('texture'),rd.get('settingsRaw')]
    from check_inventory import verify
    result["offlineInventory"]=verify(result)
    return result
if __name__=='__main__':
    r=collect(Path(sys.argv[1]));b=base64.b64encode(zlib.compress(json.dumps(r,sort_keys=True,separators=(',',':')).encode())).decode();assert len(b)<84000
    print('::notice title=Stock title click bindings::'+json.dumps(r['titleFeedback'],separators=(',',':')))
    for row in r['musicSources']:print('::notice title=Authored music source::'+json.dumps(row,separators=(',',':')))
    for i in range(0,len(b),3000):print('::notice title=Stock menu layout::'+str(i)+' '+b[i:i+3000])
