// Method-contract fixture only. Not copied into Unity. No ray resolver, inventory
// rules, touch state machine, or native decision is implemented here.
using System;
using System.Collections.Generic;
using System.Reflection;

namespace UnityEngine
{
    public partial class Object
    {
        public static implicit operator bool(Object o) => o != null;
        public static GameObject Instantiate(GameObject prefab, Vector3 p, Quaternion q)
        {
            var go = new GameObject(); go.AddComponent<ItemSpawn>(); go.pose = (p,q);
            GameObject.drops.Add(go); return go;
        }
    }
    public partial class Component : Object
    {
        public GameObject gameObject; public T GetComponent<T>() where T : Component => gameObject.GetComponent<T>();
    }
    public class Behaviour : Component { public bool enabled=true; public bool isActiveAndEnabled = true; }
    public class MonoBehaviour : Behaviour { }
    public partial class GameObject : Object
    {
        public bool activeSelf; public (Vector3,Quaternion) pose;
        public static List<GameObject> drops = new List<GameObject>();
        private readonly Dictionary<Type,Component> components = new Dictionary<Type,Component>();
        public void SetActive(bool value) { activeSelf = value; }
        public T GetComponent<T>() where T : Component => components.TryGetValue(typeof(T),out var c) ? (T)c : null;
        public T BeforeAwake<T>() where T : Component,new()
        {
            var c = new T { gameObject = this }; components.Add(typeof(T),c); return c;
        }
        public T AddComponent<T>() where T : Component,new()
        {
            var c = BeforeAwake<T>();
            typeof(T).GetMethod("Awake", BindingFlags.Instance|BindingFlags.NonPublic)?.Invoke(c,null); return c;
        }
    }
    public partial struct Vector3 { public float x,y,z; }
    public struct Quaternion { public float w; }
    public partial class Transform : Component { public Vector3 position; public Quaternion rotation; }
    public partial class Collider : Component { }
    public class AudioClip : Object { }
    public class AudioSource : Component { public int sounds; public void PlayOneShot(AudioClip clip) { ++sounds; } }
    public enum KeyCode { E }
    public static class Input { public static bool keyDown; public static bool GetKeyDown(KeyCode key) => keyDown; }
    public static class Time { public static int frameCount; public static float unscaledTime; }
    public class DisallowMultipleComponent : Attribute { }
    public class RequireComponent : Attribute { public RequireComponent(Type t) { } }
}
namespace UnityEngine.UI
{
    public class Button : MonoBehaviour
    {
        public bool interactable=true; public bool IsInteractable() => interactable;
        public class Click { public int count; public void Invoke() { ++count; } }
        public Click onClick = new Click();
    }
}
namespace UnityEngine.EventSystems
{
    public class PointerEventData { public enum InputButton { Left, Right } public InputButton button; public bool eligibleForClick=true; public int pointerId; }
    public interface IPointerDownHandler { void OnPointerDown(PointerEventData data); }
    public interface IPointerUpHandler { void OnPointerUp(PointerEventData data); }
}
namespace UnityEngine.SceneManagement { }
// Exact fields accessed by Inventory, based on the shipped type descriptions.
public class ItemDefs { public string itemName, textHighlighted; public UnityEngine.GameObject handObject; public UnityEngine.Transform dropPoint; public int itemInt; public UnityEngine.AudioClip pickAudioClip; }
#if !RAY_CONTRACT
public class ItemSpawn : UnityEngine.Component { public float CountItem; }
#endif
