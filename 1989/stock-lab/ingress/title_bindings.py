"""Inspect standard component ownership, not game-defined script fields or methods."""
from collections import Counter
import re
from plain_scenes import banks

LOCAL = {
    'UnityEngine.Localization.Components.LocalizeStringEvent',
    'UnityEngine.Localization.Components.LocalizeSpriteEvent',
    'UnityEngine.Localization.PropertyVariants.GameObjectLocalizer',
    'UnityEngine.Localization.Settings.LocalizationSettings',
    'UnityEngine.Localization.Tables.StringTable', 'UnityEngine.Localization.Tables.AssetTable',
    'UnityEngine.Localization.Tables.SharedTableData','UnityEngine.Localization.Locale',
    'I2.Loc.Localize','I2.Loc.LanguageSource','I2.Loc.LanguageSourceAsset',
}
UI = {'TMPro.TextMeshProUGUI', 'UnityEngine.UI.Image', 'UnityEngine.UI.Button',
      'UnityEngine.UI.Text','UnityEngine.UI.RawImage','UnityEngine.UI.InputField',
      'TMPro.TMP_InputField','UnityEngine.UI.CanvasScaler','UnityEngine.UI.GraphicRaycaster'}
NODES = ('UI/FirstPart/GrannyText','UI/FirstPart/LegacyText','UI/FirstPart/PlayB','UI/FirstPart/QuitB','UI/FirstPart','UI')


def inspect(apk):
    from UnityPy import Environment
    from UnityPy.streams import EndianBinaryReader
    from UnityPy.files.SerializedFile import SerializedFile
    data, scope = banks(apk, re.compile(r'(?:globalgamemanagers|resources|sharedassets[0-7])\.assets|level[0-7]'))
    env = Environment(); files = {}; tags = {}; assigned = Counter(); unresolved = 0
    while data:
        name, raw = data.popitem(); files[name] = SerializedFile(EndianBinaryReader(raw), parent=env, name=name)
    for bank,sf in files.items():
        for obj in sf.objects.values():
            if obj.type.name != 'MonoScript' or obj.byte_size > 4096: continue
            desc = obj.read(); label = f'{desc.m_Namespace}.{desc.m_ClassName}'
            tags[bank,obj.path_id] = label if label in LOCAL|UI else 'other script'

    def descriptor(bank, sf, ptr):
        n=ptr.m_FileID
        if n and not 1 <= n <= len(sf.externals): return 'unresolved'
        target = bank if n==0 else sf.externals[n-1].path.rsplit('/',1)[-1]
        return tags.get((target,ptr.m_PathID),'unresolved')

    sf=files['level0']; nodes={}; transforms={}
    for obj in sf.objects.values():
        if obj.type.name=='GameObject': nodes[obj.path_id]=obj.read()
        elif obj.type.name in ('Transform','RectTransform'):
            tr=obj.read(); transforms[obj.path_id]=(tr.m_GameObject.m_PathID,tr.m_Father.m_PathID)
    parents={go:transforms.get(parent,(None,None))[0] for go,parent in transforms.values()}
    selected={k:[] for k in NODES}
    for ident,obj in nodes.items():
        segments=[]; cur=ident; visited=set()
        while cur in nodes and cur not in visited and len(segments)<50:
            visited.add(cur); segments.append(nodes[cur].m_Name); cur=parents.get(cur)
        name='/'.join(reversed(segments))
        if name in selected: selected[name].append(obj)
    summary={}
    for path, found in selected.items():
        if len(found)!=1: raise ValueError('Expected unique reviewed title-page node: '+path)
        components=Counter()
        for pair in found[0].m_Component:
            ptr=pair.component
            if ptr.m_FileID or ptr.m_PathID not in sf.objects:components['unresolved']+=1;continue
            obj=sf.objects[ptr.m_PathID];kind=obj.type.name
            if kind=='MonoBehaviour':kind=descriptor('level0',sf,obj.parse_monobehaviour_head().m_Script)
            components[kind]+=1
        summary[path]=dict(sorted(components.items()))
    if not (summary[NODES[0]].get('UnityEngine.UI.Image') and summary[NODES[1]].get('TMPro.TextMeshProUGUI')
            and all(summary[k].get('UnityEngine.UI.Button') for k in NODES[2:4])):
        raise ValueError('Previously reviewed title/Play/Quit witnesses not found')
    for bank,sf in files.items():
        for obj in sf.objects.values():
            if obj.type.name!='MonoBehaviour':continue
            label=descriptor(bank,sf,obj.parse_monobehaviour_head().m_Script)
            if label in LOCAL:assigned[label]+=1
            elif label=='unresolved':unresolved+=1
    return {'banks':scope,'nodes':summary,'standardLocalizationTypes':sorted(set(tags.values())&LOCAL),
            'standardLocalizationInstances':dict(sorted(assigned.items())), 'unresolvedBehaviourDescriptors':unresolved,
            'limit':'Allowlisted Unity Localization and I2 descriptors. Not a search of arbitrary code or dynamic bindings.'}
