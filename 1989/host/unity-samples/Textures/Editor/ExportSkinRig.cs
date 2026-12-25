using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Buffer.Roto.Textures.EditorTools {
    public static class ExportSkinRig {
        [Serializable] class Bone { public string name; public int parent; public float[] inverseBind, local; }
        [Serializable] class Rig { public string format="1989.skin-rig/1"; public Bone[] bones; }
        // Column-major glTF coordinates; H = diag(1,1,-1,1). H^-1 = H.
        static float[] RightHanded(Matrix4x4 m){var a=new float[16];for(int c=0;c<4;c++)for(int r=0;r<4;r++)a[4*c+r]=m[r,c]*((r==2)^(c==2)?-1:1);return a;}
        [MenuItem("Tools/1989/Export selected visual's rest rig…")]
        static void Export(){
            var go=Selection.activeGameObject;var visual=go?go.GetComponent<SkinnedMeshRenderer>():null;
            if(!visual||!visual.sharedMesh)throw new InvalidOperationException("Select the live visual's SkinnedMeshRenderer, not the enemy root");
            Transform[] bones=visual.bones;Matrix4x4[] bind=visual.sharedMesh.bindposes;
            if(bones.Length<1||bones.Length>256||bind.Length!=bones.Length)throw new InvalidDataException("Unsupported rig");
            var indices=new Dictionary<Transform,int>();var names=new HashSet<string>(StringComparer.Ordinal);
            for(int i=0;i<bones.Length;i++){if(!bones[i]||!names.Add(bones[i].name))throw new InvalidDataException("Missing or ambiguous bone");indices.Add(bones[i],i);}
            var rig=new Rig{bones=new Bone[bones.Length]};
            for(int i=0;i<bones.Length;i++){
                int parent=-1;for(var p=bones[i].parent;p!=null;p=p.parent){if(indices.ContainsKey(p)){parent=indices[p];break;}}
                // Recover the rest transform from the mesh's inverse bind, NOT the
                // current animation pose. Omitted non-deforming ancestors are folded in.
                var rest=bind[i].inverse;var local=parent<0?rest:bind[parent]*rest;
                rig.bones[i]=new Bone{name=bones[i].name,parent=parent,inverseBind=RightHanded(bind[i]),local=RightHanded(local)};
            }
            string dst=EditorUtility.SaveFilePanel("Rest rig only (no game model or textures)","","skin-rig","json");if(!string.IsNullOrEmpty(dst))File.WriteAllText(dst,JsonUtility.ToJson(rig,true));
        }
    }
}
