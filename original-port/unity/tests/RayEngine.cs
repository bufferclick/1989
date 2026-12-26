// Engine calls for the interaction contract. Test inputs are Physics API results,
// never an answer from TryInteractionHit, a synthesized Press.Read, or a call to EquipItem.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace UnityEngine {
    public partial class Object {
        public string name; public bool destroyed;
        public static void Destroy(Object o) { o.destroyed=true; }
        public static Object findResult;
        public static T FindObjectOfType<T>() where T : Object => findResult as T;
    }
    public partial class GameObject {
        public int layer; public string tag; public readonly Transform transform;
        public GameObject(){transform=new Transform{gameObject=this};}
        public T GetComponentInChildren<T>() where T:Component=>GetComponent<T>();
        public T[] GetComponentsInChildren<T>(bool inactive) where T:Component=>components.Values.OfType<T>().ToArray();
    }
    public partial class Component {
        public Transform transform=>gameObject.transform;
        public bool TryGetComponent<T>(out T result) where T:Component { result=GetComponent<T>();return result; }
        public T GetComponentInParent<T>(bool inactive=false) where T:Component=>GetComponent<T>();
        public void GetComponentsInChildren<T>(bool inactive,List<T> result) where T:Component {result.Clear();result.AddRange(gameObject.GetComponentsInChildren<T>(inactive));}
        public T[] GetComponentsInChildren<T>(bool inactive) where T:Component=>gameObject.GetComponentsInChildren<T>(inactive);
        public bool CompareTag(string s)=>gameObject.tag==s;
    }
    public partial class Transform { public Transform parent; public Vector3 forward=Vector3.forward, localPosition, localEulerAngles,localScale=Vector3.one;public Matrix4x4 worldToLocalMatrix=>default; public Transform Find(string name)=>null; }
    public class RectTransform:Transform{public Vector2 sizeDelta;}
    public struct Matrix4x4 { public static Matrix4x4 operator *(Matrix4x4 a,Matrix4x4 b)=>default; public Vector3 MultiplyPoint3x4(Vector3 p)=>p; public Vector3 MultiplyVector(Vector3 p)=>p; }
    public struct Vector2 { public float x,y;public Vector2(float x,float y){this.x=x;this.y=y;}public static Vector2 zero=>default;
        public static Vector2 operator *(Vector2 v,float n)=>new Vector2(v.x*n,v.y*n); }
    public partial struct Vector3 {
        public Vector3(float x,float y,float z){this.x=x;this.y=y;this.z=z;}
        public static Vector3 zero=>default; public static Vector3 one=>new Vector3(1,1,1); public static Vector3 down=>new Vector3(0,-1,0); public static Vector3 forward=>new Vector3(0,0,1);
        public float magnitude=>MathF.Sqrt(sqrMagnitude);public float sqrMagnitude=>Dot(this,this);
        public static float Dot(Vector3 a,Vector3 b)=>a.x*b.x+a.y*b.y+a.z*b.z;public static Vector3 Lerp(Vector3 a,Vector3 b,float t)=>a+(b-a)*t;
        public static Vector3 operator +(Vector3 a,Vector3 b)=>new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);public static Vector3 operator -(Vector3 a,Vector3 b)=>new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);
        public static Vector3 operator *(Vector3 a,float n)=>new Vector3(a.x*n,a.y*n,a.z*n);
        public static bool operator ==(Vector3 a,Vector3 b)=>a.Equals(b);public static bool operator !=(Vector3 a,Vector3 b)=>!a.Equals(b);
        public override bool Equals(object o)=>o is Vector3 v && v.x==x && v.y==y && v.z==z; public override int GetHashCode()=>HashCode.Combine(x,y,z);
    }
    public static class Mathf{ public static float Min(float a,float b)=>Math.Min(a,b);public static float Max(float a,float b)=>Math.Max(a,b); }
    public class ParticleSystem:Component{} public class Canvas:Behaviour{public Canvas rootCanvas=>this;public float scaleFactor=1;}
    public static class Screen{public static int width=1920,height=1080;}public static class PlayerPrefs{public static void Save(){}}
    public class Animation:Behaviour{ public bool Play(string name)=>true;public bool IsPlaying(string n)=>false;public AnimationState this[string n]=>new AnimationState(); }
    public class AnimationClip:Object{}public class AnimationState{public float normalizedTime;}
    public class Renderer:Behaviour{public Bounds localBounds;public Matrix4x4 localToWorldMatrix;}
    public class MeshRenderer:Renderer{}public class SkinnedMeshRenderer:Renderer{}
    public struct Bounds{public Vector3 center,min,max;public Bounds(Vector3 c,Vector3 size){center=min=max=c;}public void Encapsulate(Vector3 p){throw new NotSupportedException("This fixture uses the original key collider path");}public bool IntersectRay(Ray r,out float f){throw new NotSupportedException();}}
    public struct Ray{public Vector3 origin,direction;public Ray(Vector3 o,Vector3 d){origin=o;direction=d;}}
    public enum ForceMode{Impulse}public class Rigidbody:Component{
        public Vector3 lastForce; public int pushes; public void AddForce(Vector3 v,ForceMode mode){lastForce=v;++pushes;}
    }
    public partial class Collider{public bool isTrigger;public Rigidbody attachedRigidbody;public Bounds bounds;public bool boxHit=true;public int narrowCalls;
        public bool Raycast(Ray ray,out RaycastHit hit,float limit){++narrowCalls;hit=default;return boxHit;}}
    public class BoxCollider:Collider{}
    public struct RaycastHit{public Collider collider;public Rigidbody rigidbody=>collider.attachedRigidbody; public Vector3 point;public float distance;}
    public enum QueryTriggerInteraction{UseGlobal,Ignore,Collide}
    public struct LayerMask{public int value; public static int NameToLayer(string n)=>n=="Item"?6:0;public static implicit operator int(LayerMask m)=>m.value;public static implicit operator LayerMask(int i)=>new LayerMask{value=i};}
    public static class Physics{
        public static Func<float,int,QueryTriggerInteraction,RaycastHit> ray;
        public static Func<float,int,RaycastHit[]> sphere;
        public static bool Raycast(Vector3 o,Vector3 d,out RaycastHit hit,float limit,int mask=-5,QueryTriggerInteraction query=QueryTriggerInteraction.UseGlobal){hit=ray(limit,mask,query);return hit.collider;}
        public static int SphereCastNonAlloc(Vector3 o,float radius,Vector3 d,RaycastHit[] dst,float limit,int mask,QueryTriggerInteraction query){var hits=sphere(radius,mask);Array.Copy(hits,dst,hits.Length);return hits.Length;}
    }
    public class TooltipAttribute:Attribute{public TooltipAttribute(string t){}}
    public class DefaultExecutionOrder:Attribute{public DefaultExecutionOrder(int i){}}public enum RuntimeInitializeLoadType{BeforeSceneLoad}
    public class RuntimeInitializeOnLoadMethodAttribute:Attribute{public RuntimeInitializeOnLoadMethodAttribute(RuntimeInitializeLoadType type){}}
}
namespace UnityEngine.AI{public class NavMeshAgent:Component{}public class NavMeshObstacle:Component{}}
namespace UnityEngine.SceneManagement{
    public struct Scene{public string name;public GameObject[] GetRootGameObjects()=>Array.Empty<GameObject>();}
    public enum LoadSceneMode{Single,Additive}public static class SceneManager{public static Action<Scene,LoadSceneMode> sceneLoaded;}}
namespace TMPro{public class TMP_Text:Behaviour{public string text;}}
namespace UnityEngine.UI{public class Image:Behaviour{public RectTransform rectTransform=new RectTransform();}}
public static class Paused{public static bool IsPaused;}
public class SafeKeyResting:Component{}
public class HandlePuzzles:Component{public bool RotatingWinch,FillingTank;}
public class WindowJumping:Component{public bool IsJumping;} public class PlayerStatus:Component{public bool IsJumpscared;}
public class FallingHolder:Component{public bool isFalling,isLanding;}public class TextManager:Component{public void Stop(){}}
public class ChargingAnimHold:Component{} public class CrouchHolder:Component{public GameObject mobileCrouch,mobileStand;public void MobilePostureDown(bool b){}} public class CrowManage:Component{} public class AtticSpider:Component{}
public class WeightController:Component{public ItemSeedData removed; public void RemoveItem(ItemSeedData seed){removed=seed;}} public class Escapes:Component{} public class ObjectsManager:Component{} public class ScreenEffects:Component{}
public class Elevator:Component{} public class GuillotineAnim:Component{} public class Sauna:Component{} public class PrisonCaptureTrigger:Component{}
public class FlashLightManager:Component{} public class EnemyController:Component{}public class LittleFucker:Component{}public class Present:Component{}
public class MonitorSubBasement:Component{} public class PlayHouseDoor:Component{}public class FanCollider:Component{}
public class LegacyPlayerPad:Component{}public class MobileFPS:Component{public LegacyPlayerPad mobilePad;}
