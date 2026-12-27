"""Summarise the pinned Mobile player's graphics build and live HUD display components.
Never export the game's textures, fonts or shader bytecode.
"""
from collections import Counter
import json


def inspect(level, globals_file, title_assets):
    from selector import Bank
    from recipe import read
    sf=level.sf; b=Bank(sf,level); ctrl=level.typed(sf.objects[26978]); out={}
    for name in ('main','use','drop','settings','crouch','joystick'):
        refs=ctrl[name+'UsageUI']; roots=set()
        for ref in refs if isinstance(refs,list) else [refs]:
            obj=sf.objects[ref['m_PathID']];g=obj.path_id if obj.type.name=='GameObject' else obj.read().m_GameObject.m_PathID
            roots.add(level.path(g))
        rows=[]
        for go in b.tr:
            path=level.path(go)
            if not any(path==r or path.startswith(r+'/') for r in roots):continue
            for ref in sf.objects[go].read_typetree()['m_Component']:
                o=sf.objects[ref['component']['m_PathID']]
                if o.type.name!='MonoBehaviour':continue
                kind=level.script(o)[1]
                if kind not in ('UnityEngine.UI.Image','UnityEngine.UI.Text','TMPro.TextMeshProUGUI'):continue
                v=level.typed(o);rows.append([path,kind,v.get('m_Sprite'),v.get('m_text',v.get('m_Text',''))])
        out[name]=rows
    print('::notice title=Gameplay HUD graphics::'+json.dumps(out,separators=(',',':')),flush=True)
    g=read(globals_file)
    for o in g.objects.values():
        if o.type.name not in ('BuildSettings','PlayerSettings','GraphicsSettings'):continue
        v=o.read_typetree();keys={k:v[k] for k in v if 'graphicsapi' in k.lower() or 'vulkan' in k.lower() or 'gles' in k.lower()}
        print('::notice title=Player graphics inputs::'+o.type.name+' '+str(keys)[:3200],flush=True)
    for sf in (read(title_assets),level.shared):
        choices=Counter(tuple(o.read_typetree().get('platforms',[])) for o in sf.objects.values() if o.type.name=='Shader')
        print('::notice title=Compiled shader platforms::'+str(choices)[:1500],flush=True)


def skin_material(level,common):
    go=next(o for o in level.sf.objects.values() if o.type.name=='SkinnedMeshRenderer' and level.path(o.read().m_GameObject.m_PathID).endswith('/GrannyTest6/Granny'));m,=go.read_typetree()['m_Materials'];print('::notice title=Live actor material::'+str((m,level.sf.externals[m['m_FileID']-1].path if m['m_FileID'] else 'level1')),flush=True)
    bank={'sharedassets0.assets':common,'sharedassets1.assets':level.shared}.get(level.sf.externals[m['m_FileID']-1].path) if m['m_FileID'] else level.sf
    if bank:
        v=bank.objects[m['m_PathID']].read_typetree();print('::notice title=Live material inputs::'+str((v['m_Name'],v['m_Shader'],v['m_SavedProperties']['m_TexEnvs'],[e.path for e in bank.externals]))[:3400],flush=True)


def faces(level,title,common):
    # Identify a usable stock TMP font for the in-game settings sheet. Return only
    # field names, ranges and formats; the manager must not ship the original art.
    from selector import Bank
    b=Bank(title,level);r=b.named('UI/PartVisuals/Back/BackT');g=r.read().m_GameObject.m_PathID
    part=next(o for row in title.objects[g].read_typetree()['m_Component'] for o in [title.objects[row['component']['m_PathID']]] if o.type.name=='MonoBehaviour' and level.script(o)[1]=='TMPro.TextMeshProUGUI')
    t=level.typed(part);print('::notice title=Stock button TMP::'+str({k:t.get(k) for k in ('m_fontAsset','m_sharedMaterial','m_fontSize','m_fontStyle','m_fontColor','m_characterSpacing')}),flush=True)
    a=t['m_fontAsset'];bank=common if a['m_FileID']==2 else title
    font=bank.objects.get(a['m_PathID']);print('::notice title=Font asset type::'+str((a,bank.name,font.type.name if font else None)),flush=True)
    if font and font.type.name=='MonoBehaviour':
        data=level.typed(font);print('::notice title=Font source::'+str({k:data[k] for k in data if k in ('m_Name','m_SourceFontFile','m_FaceInfo','m_AtlasWidth','m_AtlasHeight','m_AtlasTextures')})[:2000],flush=True)

        for v in data.get('m_AtlasTextures',[]):
            obj=bank.objects[v['m_PathID']];tex=obj.read_typetree();print('::notice title=Font atlas source::'+str((obj.path_id,tex['m_Name'],tex['m_Width'],tex['m_Height'],tex['m_TextureFormat'],tex['m_StreamData'],len(tex['image data']),list(data['m_GlyphTable'][0]),list(data['m_CharacterTable'][0]))),flush=True)


def display_sprites(level,title):
    rows=[]
    for sf,ids in ((level.shared,[2124,2101,2119,2127,2120]),(title,[791,734])):
        for idx in ids:
            o=sf.objects[idx];s=o.read_typetree();d=s['m_RD'];t=sf.objects[d['texture']['m_PathID']].read_typetree();rows.append([s['m_Name'],d['textureRect'],d['settingsRaw'],t['m_Width'],t['m_Height'],t['m_TextureFormat'],t['m_MipCount'],t['m_StreamData'],len(t['image data'])])
    print('::notice title=Button sprite sources::'+json.dumps(rows,separators=(',',':')),flush=True)
