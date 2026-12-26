// Narrow engine fixture for the compiled player methods. No movement speeds,
// readiness rules, gesture ownership or camera clamps are implemented here.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Numerics;
using UnityEngine.EventSystems;

namespace UnityEngine
{
    public class Object { public static implicit operator bool(Object o) => o != null; }
    public class GameObject : Object { public bool activeSelf;public void SetActive(bool b){activeSelf=b;} public Transform transform; }
    public class Component : Object {
        public Transform transform;
        public T GetComponentInChildren<T>(bool inactive) where T:class => MotionEngine.Trap as T;
    }
    public class MonoBehaviour : Component { public bool isActiveAndEnabled=true; public IEnumerator routine;public void StartCoroutine(IEnumerator c) { routine=c;c.MoveNext(); } }
    public class Camera : Component { }
    public class Transform : Component {
        public Vector3 position, localEulerAngles; public Quaternion rotation=Quaternion.Identity, localRotation=Quaternion.Identity;
        public Transform child; public Transform Find(string name) => child;
        public Vector3 TransformDirection(Vector3 v) { var x=System.Numerics.Vector3.Transform(new System.Numerics.Vector3(v.x,v.y,v.z),rotation.q);return new Vector3(x.X,x.Y,x.Z); }
    }
    public struct Vector2 {
        public float x,y; public Vector2(float x,float y){this.x=x;this.y=y;}
        public static Vector2 zero => default; public static Vector2 operator +(Vector2 a, Vector2 b)=>new Vector2(a.x+b.x,a.y+b.y);
        public static Vector2 operator -(Vector2 a, Vector2 b)=>new Vector2(a.x-b.x,a.y-b.y);
        public static Vector2 operator *(Vector2 a,float b)=>new Vector2(a.x*b,a.y*b);
        public static Vector2 operator /(Vector2 a,float b)=>new Vector2(a.x/b,a.y/b);
        public static Vector2 ClampMagnitude(Vector2 v,float limit){float n=MathF.Sqrt(v.x*v.x+v.y*v.y);return n>limit ? v*(limit/n) : v;}
    }
    public struct Vector3 {
        public float x,y,z; public Vector3(float x,float y,float z){this.x=x;this.y=y;this.z=z;}
        public float sqrMagnitude=>x*x+y*y+z*z; public void Normalize(){float n=MathF.Sqrt(sqrMagnitude); x/=n;y/=n;z/=n;}
        public static Vector3 up=>new Vector3(0,1,0);public static Vector3 operator +(Vector3 a,Vector3 b)=>new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);
        public static Vector3 down=>new Vector3(0,-1,0); public static Vector3 operator *(Vector3 v,float f)=>new Vector3(v.x*f,v.y*f,v.z*f);
        public static Vector3 operator -(Vector3 a,Vector3 b)=>new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);
    }
    public struct Quaternion {
        internal System.Numerics.Quaternion q;
        public static Quaternion Identity=>new Quaternion{q=System.Numerics.Quaternion.Identity};
        public static Quaternion Euler(float x,float y,float z) => new Quaternion{q=System.Numerics.Quaternion.CreateFromYawPitchRoll(y*MathF.PI/180f,x*MathF.PI/180f,z*MathF.PI/180f)};
        public static Quaternion operator *(Quaternion a,Quaternion b)=>new Quaternion{q=a.q*b.q};
    }
    public static class Mathf { public static float Sqrt(float x)=>MathF.Sqrt(x); public static float Min(float a,float b)=>Math.Min(a,b); public static int Max(int a,int b)=>Math.Max(a,b);
        public static float Clamp(float x,float a,float b)=>Math.Clamp(x,a,b); public static int Clamp(int x,int a,int b)=>Math.Clamp(x,a,b);
        public static float Lerp(float a,float b,float t)=>a+(b-a)*Math.Clamp(t,0,1); public static float Round(float x)=>MathF.Round(x); }
    public struct Rect {public float width,height; public Vector2 center;}
    public class RectTransform : Transform { public Rect rect; public Vector2 anchoredPosition; }
    public static class RectTransformUtility { public static bool ScreenPointToLocalPointInRectangle(RectTransform _, Vector2 screen, Camera cam, out Vector2 local){local=screen;return true;} }
    public class CharacterController : Component { public bool isGrounded; public float radius=0.3f,height=1.8f;public Vector3 center; public List<Vector3> steps=new List<Vector3>(); public void Move(Vector3 d){steps.Add(d);} }
    public struct LayerMask { public static int NameToLayer(string s)=>s=="Default"?0:s=="Noisy"?8:-1; }
    public static class Physics {public static bool ground,blocked;public static int capsuleCalls,sphereCalls;
        public static bool CheckCapsule(Vector3 a,Vector3 b,float radius,LayerMask mask,QueryTriggerInteraction query){++capsuleCalls;return blocked;}
        public static bool SphereCast(Vector3 o,float r,Vector3 d,out RaycastHit hit,float limit){++sphereCalls;hit=default;return blocked;}
        public static bool Raycast(Vector3 o,Vector3 d,out RaycastHit hit,float limit){hit=default;return false;} public static bool CheckSphere(Vector3 p,float radius,int mask)=>ground;}
    public struct RaycastHit{public Collider collider;}public enum QueryTriggerInteraction{Ignore}
    public struct Color{public static Color yellow=>default;}public static class Debug{public static void DrawRay(Vector3 o,Vector3 d,Color color){}}
    public class AudioClip:Object{}public class AudioSource:Component{public int sounds;public void PlayOneShot(AudioClip clip){++sounds;}}
    public class AnimationClip:Object{public float length;} public class AnimationState : Object {public float speed;}
    public class Animation : MonoBehaviour {readonly Dictionary<string,AnimationState> states=new Dictionary<string,AnimationState>();public bool enabled; public string last;public AnimationClip GetClip(string n)=>new AnimationClip{length=0.5f};public void RemoveClip(string n){}public void AddClip(AnimationClip c,string n){}public bool Play(string n){last=n;return true;}
        public AnimationState this[string n] {get{if(!states.ContainsKey(n)) states[n]=new AnimationState();return states[n];}} public void CrossFade(string n){last=n;}}
    public class Rigidbody : Component {public bool isKinematic;public Vector3 velocity;}
    public class Collider : Component {public bool CompareTag(string s)=>false;public Rigidbody attachedRigidbody;}
    public class ControllerColliderHit {public Collider collider; public Vector3 moveDirection;}
    public class WaitForSeconds {public WaitForSeconds(float s){}}
    public enum TouchPhase {Began,Moved,Stationary,Ended,Canceled}
    public struct Touch {public int fingerId;public Vector2 position,deltaPosition;public TouchPhase phase;}
    public enum KeyCode{C}
    public static class Input {public static bool GetKeyDown(KeyCode k)=>false;public static Touch[] samples=Array.Empty<Touch>();public static int touchCount=>samples.Length;public static Touch GetTouch(int i)=>samples[i];}
    public static class PlayerPrefs {public static Dictionary<string,float> floats=new Dictionary<string,float>();public static Dictionary<string,int> ints=new Dictionary<string,int>();
        public static int GetInt(string k,int d)=>ints.GetValueOrDefault(k,d);public static float GetFloat(string k,float d)=>floats.GetValueOrDefault(k,d);public static void SetFloat(string k,float v)=>floats[k]=v;}
    public static class Screen {public static int width=1920,height=1080;} public static class Time {public static float deltaTime;}
    public class DisallowMultipleComponent:Attribute {} public class DefaultExecutionOrder:Attribute {public DefaultExecutionOrder(int order){}}
    public enum RuntimeInitializeLoadType {BeforeSceneLoad} public class RuntimeInitializeOnLoadMethodAttribute:Attribute {public RuntimeInitializeOnLoadMethodAttribute(RuntimeInitializeLoadType t){}}
}
namespace UnityEngine.SceneManagement {public struct Scene{} public enum LoadSceneMode{Single,Additive}}
namespace UnityEngine.UI {public class GraphicRaycaster:UnityEngine.Object{}}
namespace UnityEngine.EventSystems {
    public class PointerEventData {public enum InputButton{Left,Right};public InputButton button;public int pointerId;public bool useDragThreshold=true;
        public UnityEngine.Vector2 position;public UnityEngine.Camera pressEventCamera;public PointerEventData(EventSystem events){}}
    public struct RaycastResult {public UnityEngine.Object module;public UnityEngine.GameObject gameObject;}
    public class EventSystem : UnityEngine.Object {public static EventSystem current=new EventSystem();public void RaycastAll(PointerEventData p,List<RaycastResult> results){if (p.position.x>1700) results.Add(new RaycastResult{module=new UnityEngine.UI.GraphicRaycaster(), gameObject=new UnityEngine.GameObject()});}}
    public static class ExecuteEvents {public static UnityEngine.GameObject GetEventHandler<T>(UnityEngine.GameObject o)=>o;}
    public interface IPointerDownHandler {void OnPointerDown(PointerEventData e);} public interface IPointerUpHandler {void OnPointerUp(PointerEventData e);}
    public interface IDragHandler{void OnDrag(PointerEventData e);} public interface IInitializePotentialDragHandler{void OnInitializePotentialDrag(PointerEventData e);}
}
public class PlayerStatus:UnityEngine.Component{} public class Days:UnityEngine.Component{public float CurrentDay;}
public class AtticSpider:UnityEngine.Component{} public class FallingHolder:UnityEngine.Component{public bool isFalling,isLanding;}
public class RayRemoveTraps:UnityEngine.Component{public bool Trapped;}
public static class Paused{public static bool IsPaused;}
public static class MotionEngine{public static RayRemoveTraps Trap=new RayRemoveTraps();}

public class FootStep:UnityEngine.Component{public bool Outside,House,Water;}
