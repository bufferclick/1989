"""Describe stock material bindings, including secondary maps on the living actor.
Only names, numeric properties and references; no texture/shader or game bytes.
"""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'intro-lab'))
from recipe import ASSET,stock_zip,read,select


def survey(apk):
    with stock_zip(apk) as z:parts,_=select(z.read(ASSET),re.compile(r'sharedassets0\.assets|globalgamemanagers\.assets|resources\.assets'))
    for name,data in parts.items():
        bank=read(data);materials={};shaders=[]
        for obj in bank.objects.values():
            if obj.type.name=='Shader':
                s=obj.read_typetree();form=s.get('m_ParsedForm',{});shaders.append([obj.path_id,form.get('m_Name') or s.get('m_Name')]);continue
            if obj.type.name!='Material':continue
            mat=obj.read_typetree();props=mat['m_SavedProperties'];shader=tuple(mat['m_Shader'][k] for k in ('m_FileID','m_PathID'))
            if name=='sharedassets0.assets' and obj.path_id==67:
                print('::notice title=Actual Granny surface::'+json.dumps(dict(shader=shader,properties=props,keywords=mat.get('m_ValidKeywords',mat.get('m_ShaderKeywords')),externals=[e.path for e in bank.externals]),separators=(',',':')),flush=True)
            textures=[k for k,v in props['m_TexEnvs'] if v['m_Texture']['m_PathID']]
            group=materials.setdefault(shader,[])
            if len(group)<5 or 'unlit' in mat['m_Name'].lower():group.append([obj.path_id,mat['m_Name'],textures])
        print('::notice title=Stock material families '+name+'::'+json.dumps([[k,v[:12]] for k,v in materials.items()],separators=(',',':'))[:11500],flush=True)
        print('::notice title=Stock shader names '+name+'::'+json.dumps(shaders,separators=(',',':'))[:8000],flush=True)

if __name__=='__main__':survey(Path(sys.argv[1]))
