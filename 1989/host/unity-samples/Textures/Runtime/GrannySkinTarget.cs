using UnityEngine;
namespace Buffer.Roto.Textures {
    // Put this on the live visual in the run prefab, not the ragdoll or enemy root.
    [RequireComponent(typeof(SkinnedMeshRenderer))]
    public sealed class GrannySkinTarget : MonoBehaviour {
        void OnEnable(){if(GrannyTextures.Instance)GrannyTextures.Instance.Bind(GetComponent<SkinnedMeshRenderer>());}
        void OnDisable(){if(GrannyTextures.Instance)GrannyTextures.Instance.Unbind(GetComponent<SkinnedMeshRenderer>());}
    }
}
