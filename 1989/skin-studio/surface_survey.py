"""Describe stock material bindings, including secondary maps on the living actor.
Only names, numeric properties and references; no texture/shader or game bytes.
"""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'wake-lab'))
from recipe import ASSET,stock_zip,read,select


def survey(apk):
    with stock_zip(apk) as z:parts,_=select(z.read(ASSET),re.compile(r'sharedassets0\.assets|globalgamemanagers\.assets|resources\.assets'))
    for name,data in parts.items():
        bank=read(data);materials={};shaders=[]
        for obj in bank.objects.values():
            if obj.type.name=='Shader':
                s=obj.read_typetree();form=s.get('m_ParsedForm',{});shaders.append([obj.path_id,form.get('m_Name') or s.get('m_Name')]);
                if name=='sharedassets0.assets' and obj.path_id in (621,628):
                    passes=[(p.get('m_Name'),{k:v for k,v in p.get('m_State',{}).items() if k in ('culling','zWrite','zTest','name','tags')}) for sub in form['m_SubShaders'] for p in sub['m_Passes']]
                    print('::notice title=Compiled albedo passes::'+json.dumps([obj.path_id,passes,[p['m_Name'] for p in form['m_PropInfo']['m_Props']]],separators=(',',':')),flush=True)
                continue
            if obj.type.name!='Material':continue
            mat=obj.read_typetree();props=mat['m_SavedProperties'];shader=tuple(mat['m_Shader'][k] for k in ('m_FileID','m_PathID'))
            if name=='sharedassets0.assets' and obj.path_id==67:
                print('::notice title=Actual Granny surface::'+json.dumps(dict(shader=shader,properties=props,keywords=mat.get('m_ValidKeywords',mat.get('m_ShaderKeywords')),externals=[e.path for e in bank.externals]),separators=(',',':')),flush=True)
            if name=='sharedassets0.assets' and obj.path_id in (7,60):
                print('::notice title=Local atlas surface candidate::'+json.dumps([obj.path_id,mat['m_Name'],mat['m_CustomRenderQueue'],mat['m_ValidKeywords'],mat['disabledShaderPasses'],props],separators=(',',':'))[:6000],flush=True)
            textures=[k for k,v in props['m_TexEnvs'] if v['m_Texture']['m_PathID']]
            group=materials.setdefault(shader,[])
            if len(group)<5 or 'unlit' in mat['m_Name'].lower():group.append([obj.path_id,mat['m_Name'],textures])
        print('::notice title=Stock material families '+name+'::'+json.dumps([[k,v[:12]] for k,v in materials.items()],separators=(',',':'))[:11500],flush=True)
        print('::notice title=Stock shader names '+name+'::'+json.dumps(shaders,separators=(',',':'))[:8000],flush=True)

if __name__=='__main__':survey(Path(sys.argv[1]))
