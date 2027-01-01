"""Inventory the fixed Unity UI components usable by the local editor (metadata only)."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'spawn-lab'),str(ROOT/'intro-lab')]
from selector import Bank
from survey import Level
from recipe import ASSET,select,stock_zip,read


def trial(level, title):
    from scene import apply_edits
    from runtime_layout import KEYS
    from hud_recipe import author
    level.title_ui=title
    ops,_=author(level,level.sf.reader.bytes);built=read(bytes(apply_edits(level.sf.reader.bytes,ops)));sprites=Bank(built,level)
    for key in KEYS:
        for d in 'xyasz':
            tr=sprites.named('UI_Elements/1989 layout signals/1989 '+key+' '+d);g=tr.read().m_GameObject.m_PathID
            o,=[built.objects[p['component']['m_PathID']] for p in built.objects[g].read_typetree()['m_Component'] if built.objects[p['component']['m_PathID']].type.name=='MonoBehaviour']
            assert o.parse_monobehaviour_head().m_Script.m_PathID==title.objects[4542].parse_monobehaviour_head().m_Script.m_PathID
            v=level.typed(o);assert level.script(o)[1]=='UnityEngine.UI.InputField'
            for c in v.get('m_OnValueChanged',v.get('m_OnValueChange'))['m_PersistentCalls']['m_Calls']:
                assert c['m_MethodName']=='CrossFade' and built.objects[c['m_Target']['m_PathID']].type.name=='Animation'
    print('::notice title=HUD host asset::Verified six families in the serialized house; game interaction still needs a device.',flush=True)

def survey(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);data,_=select(raw,re.compile('level0|globalgamemanagers|sharedassets0.assets'))
    # Inspect the mobile player actually being launched before changing any
    # pacing or title input behavior. These are config fields, not an FPS or
    # focus measurement. No engine code or device settings are changed here.
    master=read(data['globalgamemanagers']);obj,=[o for o in master.objects.values() if o.type.name=='PlayerSettings']
    timing={k:v for k,v in obj.read_typetree().items() if re.search(r'pacing|swappy|sustained|inbackground|inputhandler|touch|renderingjobs|multithreadedrender',k,re.I) and isinstance(v,(int,float,bool,str))}
    title=read(data['level0']);bank=Bank(title,level);modules=[]
    for o in title.objects.values():
        if o.type.name!='MonoBehaviour':continue
        cls=level.script(o)[1]
        if cls not in ('UnityEngine.EventSystems.StandaloneInputModule','UnityEngine.EventSystems.TouchInputModule','UnityEngine.EventSystems.EventSystem'):continue
        t=level.typed(o);go=t['m_GameObject']['m_PathID'];modules.append([bank.path(bank.tr[go].path_id),cls,{k:v for k,v in t.items() if k in ('m_Enabled','m_ForceModuleActive','m_FirstSelected','m_SendNavigationEvents','m_AllowActivationOnStandalone')}])
    print('::notice title=Mobile frame and input settings::'+json.dumps(dict(player=timing,titleInput=modules),separators=(',',':')),flush=True)
    for name,sf in [('title',read(data['level0'])),('house',level.sf)]:
        bank=Bank(sf,level);scripts={};types=set()
        for o in sf.objects.values():
            types.add(o.type.name)
            if o.type.name!='MonoBehaviour':continue
            cls=level.script(o)[1]
            if cls in scripts or not re.search(r'InputField|EventTrigger|Constraint|ContentSizeFitter|ScrollRect|Slider|Button|Relay',cls):continue
            scripts[cls]=[o.path_id,bank.path(bank.tr[o.parse_monobehaviour_head().m_GameObject.m_PathID].path_id)]
        print('::notice title=Scene control components::'+json.dumps([name,scripts,sorted(t for t in types if 'Constraint' in t or t in ('Animator','Animation','CanvasGroup','AnimationClip'))]))
    from title_fade_survey import inspect as inspect_fade
    inspect_fade(level,read(data['level0']),read(data['sharedassets0.assets']))
    from stock_controls import inspect
    inspect(level,data['globalgamemanagers'],data['sharedassets0.assets'])
    if '--trial' in sys.argv:
        sys.path.insert(0,str(ROOT/'control-studio'));trial(level,read(data['level0']))
        from menu_scene import author
        from scene import apply_edits
        level.title_common=read(data['sharedassets0.assets']);title=read(bytes(apply_edits(data['level0'],author(level,data['level0']))));host=Bank(title,level)
        original=read(data['level0']);old=level.typed(original.objects[4817]);new=level.typed(title.objects[4817]);manager=title.objects[4240]
        assert level.script(manager)[1]=='MainMenu' and level.typed(manager)['BlackFade']=={'m_FileID':0,'m_PathID':4817} and level.typed(manager)['m_Enabled']
        assert old['m_Enabled'] and old['m_Color']['a']==1. and new==(old|{'m_Color':old['m_Color']|{'a':0.}})
        print('::notice title=Signed title entry::Only the initial alpha on the bound BlackFade Image changed (1 to 0). The live controller and Image remain enabled.',flush=True)
        assert '1989 title input' not in host.names.values(), 'An activation must not attest to readiness'
        listener=host.named('UI/FirstPart/PlayB/1989 title listener').read().m_GameObject.m_PathID
        parts=[title.objects[p['component']['m_PathID']] for p in title.objects[listener].read_typetree()['m_Component']]
        a,=[p.read_typetree() for p in parts if p.type.name=='Animation'];assert a['m_PlayAutomatically'] and a['m_Enabled'] and a['m_Animations']==[a['m_Animation']]
        clip=title.objects[a['m_Animation']['m_PathID']].read_typetree();ev=clip['m_Events'];assert clip['m_Name']=='listen' and clip['m_WrapMode']==1 and a['m_WrapMode']==1
        assert [round(e['time'],2) for e in ev]==[.1,.6,1.5,3.,6.] and [e['data'] for e in ev]==list('ststs') and all(e['functionName']=='set_text' for e in ev)
        receiver,=[p for p in parts if p.type.name=='MonoBehaviour'];v=level.typed(receiver);assert level.script(receiver)[1]=='UnityEngine.UI.InputField' and v['m_Enabled'] and v['m_ReadOnly'] and not v['m_Interactable']
        call,=v.get('m_OnValueChanged',v.get('m_OnValueChange'))['m_PersistentCalls']['m_Calls'];assert call['m_MethodName']=='OpenURL' and call['m_Arguments']['m_StringArgument']=='roto1989-game://runtime/title-listening'
        replies={'1989 title output':'title-output','1989 native title locate':'native-title-located','1989 native title confirm':'native-title-confirmed'}
        for path in [*('UI/FirstPart/PlayB/'+n for n in replies),'UI/FirstPart/1989 audition off','UI/FirstPart/1989 audition on']:
            tr=host.named(path);obj=title.objects[tr.read().m_GameObject.m_PathID];name=path.rsplit('/',1)[1]
            components=[title.objects[row['component']['m_PathID']] for row in obj.read_typetree()['m_Component']]
            comp,=[c for c in components if c.type.name=='MonoBehaviour']
            assert level.script(comp)[1]=='UnityEngine.UI.InputField' and obj.read_typetree()['m_IsActive']
            if name in replies:
                v=level.typed(comp);assert v['m_ReadOnly'] and v['m_Enabled'] and not v['m_Interactable'] and v['m_CharacterLimit']==1
                arm,=v.get('m_OnValueChanged',v.get('m_OnValueChange'))['m_PersistentCalls']['m_Calls']
                assert arm['m_MethodName']=='CrossFade' and arm['m_Mode']==0
                anim=title.objects[arm['m_Target']['m_PathID']];a=anim.read_typetree()
                child=host.named(path+'/'+name+' reply').read().m_GameObject.m_PathID
                assert anim.type.name=='Animation' and a['m_Enabled'] and a['m_GameObject']=={'m_FileID':0,'m_PathID':child} and not a['m_PlayAutomatically'] and a['m_Animation']['m_PathID']==0
                assert len(a['m_Animations'])==2
                for pulse,ptr in zip('ab',a['m_Animations']):
                    clip=title.objects[ptr['m_PathID']].read_typetree();evt,=clip['m_Events']
                    assert clip['m_Legacy'] and clip['m_Name']==pulse and evt['time']>0 and evt['functionName']=='set_text' and evt['data']==pulse
                comp,=[title.objects[p['component']['m_PathID']] for p in title.objects[child].read_typetree()['m_Component'] if title.objects[p['component']['m_PathID']].type.name=='MonoBehaviour']
                v=level.typed(comp);assert level.script(comp)[1]=='UnityEngine.UI.InputField' and v['m_ReadOnly'] and v['m_Enabled'] and not v['m_Interactable']
                calls=v.get('m_OnValueChanged',v.get('m_OnValueChange'))['m_PersistentCalls']['m_Calls']
                if replies[name]=='native-title-located':
                    stop,ack=calls;assert stop['m_MethodName']=='SetActive' and stop['m_Mode']==6 and not stop['m_Arguments']['m_BoolArgument'] and stop['m_Target']=={'m_FileID':0,'m_PathID':listener}
                else:ack,=calls
                assert ack['m_MethodName']=='OpenURL' and ack['m_Arguments']['m_StringArgument']=='roto1989-game://runtime/'+replies[name]
            if 'audition' in path:
                v=level.typed(comp);on=path.endswith(' on');field=next(k for k in ('m_OnValueChanged','m_OnValueChange') if k in v)
                one,two,three,ack=v[field]['m_PersistentCalls']['m_Calls']
                assert [(c['m_Target']['m_PathID'],c['m_MethodName'],bool(c['m_Arguments']['m_BoolArgument'])) for c in (one,two,three)]==[(i,'set_mute',on) for i in (2095,2098,2105)]
                assert ack['m_MethodName']=='OpenURL' and ack['m_Arguments']['m_StringArgument']=='roto1989-game://runtime/audition-'+('muted' if on else 'restored')
        print('::notice title=Title host asset::Read back the listener announcement, two native and one routed Play-branch replies, both audition receivers and three deferred, non-autoplaying answer paths.',flush=True)
if __name__=='__main__':
    try:survey(Path(sys.argv[1]))
    except Exception:
        import traceback;print('::error title=HUD scene trial::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1700:]);raise
