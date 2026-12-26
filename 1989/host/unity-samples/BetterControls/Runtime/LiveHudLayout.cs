using System;
using System.Collections.Generic;
using UnityEngine;

namespace Buffer.Roto.BetterControls {
    /// Bind the actual gameplay RectTransforms after the game's normal position loader has run.
    /// Nothing in this component signs an APK, sends a touch, or talks to the Android manager.
    [DisallowMultipleComponent]
    public sealed class LiveHudLayout : MonoBehaviour {
        public enum Control { Joystick, Settings, Crouch, Main, Drop, Use }
        [Serializable] public sealed class Family { public Control control; public RectTransform[] roots; }
        [Serializable] struct Pad { public bool placed; public float x, y; public int size, opacity; }
        [Serializable] sealed class Profile { public int schema; public Pad[] pads; }
        sealed class Target {
            public RectTransform rect; public Vector3 position, scale; public CanvasGroup group; public float alpha;
        }
        public RectTransform playArea;
        public Family[] families;
        public const string StorageKey = "1989.better-controls.layout/1";
        static readonly Pad Default = new Pad { size=100, opacity=100, x=.5f, y=.5f };
        List<Target>[] targets;
        Pad[] saved, draft;
        bool reflow;
        public bool Bound => targets != null;
        public bool Editing => draft != null;
        public event Action Changed;

        static bool Unit(float v) => v>=0f && v<=1f;
        static Pad[] Load() {
            var p = PlayerPrefs.GetString(StorageKey, "");
            if (p.Length>0 && p.Length<=2048) try {
                var doc=JsonUtility.FromJson<Profile>(p);
                if(doc!=null && doc.schema==1 && doc.pads!=null && doc.pads.Length==6 &&
                    Array.TrueForAll(doc.pads,v=>Unit(v.x)&&Unit(v.y)&&v.size>=50&&v.size<=200&&v.opacity>=0&&v.opacity<=100)) return doc.pads;
            } catch (ArgumentException) { /* Recover from a partial or incompatible local preference. */ }
            var defaults=new Pad[6]; for(int i=0;i<6;++i) defaults[i]=Default; return defaults;
        }
        public void BindAfterStockLayout() {
            if (Bound) throw new InvalidOperationException("RestoreStockLayout before rebinding after a stock HUD change.");
            if (!isActiveAndEnabled || !playArea || playArea.rect.width<=0 || playArea.rect.height<=0 || families==null || families.Length!=6)
                throw new InvalidOperationException("Bind the six live control families and their laid-out play area first.");
            var unique = new HashSet<RectTransform>(); var keys=new HashSet<Control>();
            foreach(var f in families) {
                if(f==null || (uint)f.control>=6 || !keys.Add(f.control) || f.roots==null || f.roots.Length==0) throw new ArgumentException("Missing or duplicate control family.");
                foreach(var r in f.roots) if(!r || r==playArea || !r.IsChildOf(playArea) || !unique.Add(r)) throw new ArgumentException("Expected distinct gameplay control roots inside the play area.");
            }
            foreach(var r in unique) for(var p=r.parent;p && p!=playArea;p=p.parent)
                if(p is RectTransform ancestor && unique.Contains(ancestor)) throw new ArgumentException("Bind the joystick ring, not its handle as another root.");
            targets=new List<Target>[6];
            foreach(var f in families) {
                var group=targets[(int)f.control]=new List<Target>();
                foreach(var r in f.roots) {
                    var canvas=r.GetComponent<CanvasGroup>();
                    if(!canvas) canvas=r.gameObject.AddComponent<CanvasGroup>();
                    group.Add(new Target { rect=r, position=r.anchoredPosition3D, scale=r.localScale, group=canvas, alpha=canvas.alpha });
                }
            }
            saved=Load(); Apply();
        }
        public void BeginEdit() { if(!Bound) throw new InvalidOperationException("The live HUD has not been bound."); if(!Editing) draft=(Pad[])saved.Clone(); }
        Pad[] Current => draft ?? saved;
        public int Size(Control c) => Current[(int)c].size;
        public int Opacity(Control c) => Current[(int)c].opacity;
        public Rect Bounds(Control c) {
            var group=targets[(int)c]; var r=group.Find(t=>t.rect.gameObject.activeInHierarchy) ?? group[0];
            return InArea(r.rect);
        }
        Rect InArea(RectTransform r) {
            var corners=new Vector3[4]; r.GetWorldCorners(corners);
            Vector2 lo=playArea.InverseTransformPoint(corners[0]),hi=lo;
            for(int i=1;i<4;++i) { Vector2 p=playArea.InverseTransformPoint(corners[i]); lo=Vector2.Min(lo,p);hi=Vector2.Max(hi,p); }
            return Rect.MinMaxRect(lo.x,lo.y,hi.x,hi.y);
        }
        // Normalize within THIS play area's rect. Rect origins, pivots, scaled parents, screen
        // camera, safe-area offsets and variant-specific bounds need not be the same.
        public void MoveCenter(Control c, Vector2 pointInPlayArea) {
            NeedDraft(); var uv=Rect.PointToNormalized(playArea.rect,pointInPlayArea);
            if(!Unit(uv.x) || !Unit(uv.y)) throw new ArgumentException("Invalid play-area position.");
            ref var v=ref draft[(int)c];v.x=uv.x;v.y=uv.y;v.placed=true;Apply();
        }
        public void SetAppearance(Control c,bool opacity,int percent,bool all) {
            NeedDraft();if(percent<(opacity?0:50)||percent>(opacity?100:200))throw new ArgumentOutOfRangeException(nameof(percent));
            for(int i=0;i<6;i++) if(all||i==(int)c){if(opacity)draft[i].opacity=percent;else draft[i].size=percent;}Apply();
        }
        public void Reset(Control c,bool all) { NeedDraft();for(int i=0;i<6;i++)if(all||i==(int)c)draft[i]=Default;Apply(); }
        public void Cancel() { if(!Editing)return;draft=null;Apply(); }
        public void Save() {
            NeedDraft();var json=JsonUtility.ToJson(new Profile{schema=1,pads=draft});
            PlayerPrefs.SetString(StorageKey,json);PlayerPrefs.Save();saved=draft;draft=null;Apply();
        }
        void NeedDraft(){if(!Editing)throw new InvalidOperationException("Open the live editor first.");}
        static float ClampCenter(float x,float low,float high,float half) => high-low<=2f*half ? (low+high)*.5f : Mathf.Clamp(x,low+half,high-half);
        void Apply() {
            for(int i=0;i<6;i++)foreach(var t in targets[i]) {
                var p=Current[i];var r=t.rect;var s=p.size*.01f;
                r.localScale=new Vector3(t.scale.x*s,t.scale.y*s,t.scale.z); t.group.alpha=t.alpha*p.opacity*.01f;
                r.anchoredPosition3D=t.position;
                if(!p.placed && p.size==100)continue;
                var b=InArea(r);var screen=playArea.rect;var center=p.placed?Rect.NormalizedToPoint(screen,new Vector2(p.x,p.y)):b.center;
                center.x=ClampCenter(center.x,screen.xMin,screen.xMax,b.width/2);center.y=ClampCenter(center.y,screen.yMin,screen.yMax,b.height/2);
                r.position+=playArea.TransformVector((Vector3)(center-b.center));
            }
            Changed?.Invoke();
        }
        void OnRectTransformDimensionsChange(){ if(!Bound || reflow)return; reflow=true;Canvas.willRenderCanvases+=Reflow; }
        void Reflow(){Canvas.willRenderCanvases-=Reflow;reflow=false;if(Bound)Apply();}
        public void RestoreStockLayout() {
            Canvas.willRenderCanvases-=Reflow;reflow=false;if(!Bound)return;
            var old=targets;targets=null;draft=null;saved=null;
            foreach(var group in old)foreach(var t in group)if(t.rect){t.rect.localScale=t.scale;t.rect.anchoredPosition3D=t.position;if(t.group)t.group.alpha=t.alpha;}
            // A group we introduced has default alpha 1, interactability and raycast settings;
            // keep the neutral group across rebinds so Destroy's end-of-frame delay can't remove a rebound component.
            Changed?.Invoke();
        }
        void OnDisable()=>RestoreStockLayout();
    }
}
