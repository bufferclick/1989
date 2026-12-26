using UnityEngine;
using UnityEngine.UI;
namespace Buffer.Roto.Textures {
    // Use a dedicated copy of the game's neutral menu button, labelled TEXTURES in
    // the editable menu. Do not duplicate Play's navigation or Shop listeners.
    [RequireComponent(typeof(Button))]
    public sealed class TexturesButton : MonoBehaviour {
        [SerializeField] Text status;
        Button button; GrannyTextures service;
        void OnEnable(){service=GrannyTextures.Instance;if(!service){service=new GameObject("1989 Textures").AddComponent<GrannyTextures>();}button=GetComponent<Button>();button.onClick.AddListener(service.Pick);service.Changed+=Show;Show(service.Status);}
        void OnDisable(){if(service){button.onClick.RemoveListener(service.Pick);service.Changed-=Show;}}
        void Show(string text){if(status)status.text=text;}
    }
}
