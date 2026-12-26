using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.TestTools;
using UnityEngine.UI;
using static Buffer.Roto.BetterControls.LiveHudLayout;

namespace Buffer.Roto.BetterControls.Tests {
    // Run in a disposable owner project. Exercise uGUI raycasting, not just saved field values.
    public class LiveHudTests {
        GameObject scene; RectTransform area; LiveHudLayout layout; GraphicRaycaster ray; EventSystem events;
        bool had; string before;
        [SetUp] public void SetUp(){
            had=PlayerPrefs.HasKey(LiveHudLayout.StorageKey);before=PlayerPrefs.GetString(LiveHudLayout.StorageKey);PlayerPrefs.DeleteKey(LiveHudLayout.StorageKey);
            scene=new GameObject("Layout test");events=new GameObject("UI events",typeof(EventSystem)).GetComponent<EventSystem>();events.transform.SetParent(scene.transform);
            var hud=new GameObject("Canvas",typeof(RectTransform),typeof(Canvas),typeof(GraphicRaycaster));hud.transform.SetParent(scene.transform);area=(RectTransform)hud.transform;
            hud.GetComponent<Canvas>().renderMode=RenderMode.ScreenSpaceOverlay;ray=hud.GetComponent<GraphicRaycaster>();layout=hud.AddComponent<LiveHudLayout>();layout.playArea=area;layout.families=new Family[6];
            for(int i=0;i<6;i++){
                var r=(RectTransform)new GameObject(((Control)i).ToString(),typeof(RectTransform),typeof(Image),typeof(Button)).transform;r.SetParent(area,false);
                r.anchorMin=r.anchorMax=new Vector2(.06f+.08f*i,.82f);r.pivot=new Vector2(.3f,.7f);r.sizeDelta=new Vector2(28,28);
                layout.families[i]=new Family{control=(Control)i,roots=new[]{r}};
            }
            Canvas.ForceUpdateCanvases();layout.BindAfterStockLayout();
        }
        [TearDown] public void TearDown(){Object.DestroyImmediate(scene);if(had)PlayerPrefs.SetString(LiveHudLayout.StorageKey,before);else PlayerPrefs.DeleteKey(LiveHudLayout.StorageKey);PlayerPrefs.Save();}
        bool Hit(Vector2 local,Control key){
            Canvas.ForceUpdateCanvases();var hits=new List<RaycastResult>();var pixel=RectTransformUtility.WorldToScreenPoint(null,area.TransformPoint(local));
            ray.Raycast(new PointerEventData(events){position=pixel},hits);return hits.Count>0 && hits[0].gameObject==layout.families[(int)key].roots[0].gameObject;
        }
        [UnityTest] public IEnumerator SaveChangesRealButtonAndReloadsFromGamePreferences(){
            yield return null;var key=Control.Settings;var stock=layout.Bounds(key);var stockOther=layout.Bounds(Control.Crouch);Assert.IsTrue(Hit(stock.center,key));
            var dest=Rect.NormalizedToPoint(area.rect,new Vector2(.75f,.30f));layout.BeginEdit();layout.SetAppearance(key,false,180,false);layout.SetAppearance(key,true,70,false);layout.MoveCenter(key,dest);
            var root=layout.families[(int)key].roots[0];var group=root.GetComponent<CanvasGroup>();Assert.AreEqual(.7f,group.alpha,.001f);layout.Save();
            var newEdge=dest+Vector2.right*(stock.width*.75f);Assert.IsFalse(Hit(stock.center,key));Assert.IsTrue(Hit(newEdge,key));Assert.AreEqual(stockOther,layout.Bounds(Control.Crouch));
            // No rebuilt assets and no retained object profile: destroy the adapter and create a new one.
            var refs=layout.families;layout.RestoreStockLayout();Object.DestroyImmediate(layout);Assert.IsTrue(HitStock(root,stock.center));
            layout=area.gameObject.AddComponent<LiveHudLayout>();layout.playArea=area;layout.families=refs;layout.BindAfterStockLayout();
            Assert.IsTrue(Hit(newEdge,key));Assert.IsFalse(Hit(stock.center,key));Assert.AreEqual(180,layout.Size(key));Assert.AreEqual(70,layout.Opacity(key));
            layout.BeginEdit();layout.Reset(key,true);layout.Cancel();Assert.IsTrue(Hit(newEdge,key));
            layout.BeginEdit();layout.Reset(key,true);layout.Save();Assert.IsTrue(Hit(stock.center,key));Assert.IsFalse(Hit(newEdge,key));
        }
        bool HitStock(RectTransform root,Vector2 point){Canvas.ForceUpdateCanvases();var results=new List<RaycastResult>();ray.Raycast(new PointerEventData(events){position=RectTransformUtility.WorldToScreenPoint(null,area.TransformPoint(point))},results);return results.Count>0 && results[0].gameObject==root.gameObject;}
        [Test] public void ApplyAllNeverCopiesPositionAndDisableRestoresBaselines(){
            var stock=layout.Bounds(Control.Crouch);layout.BeginEdit();layout.MoveCenter(Control.Settings,area.rect.center);layout.SetAppearance(Control.Settings,true,0,true);
            foreach(var f in layout.families){Assert.AreEqual(0,layout.Opacity(f.control));Assert.AreEqual(100,layout.Size(f.control));}
            Assert.AreEqual(stock,layout.Bounds(Control.Crouch));Assert.IsTrue(Hit(stock.center,Control.Crouch));layout.enabled=false;
            foreach(var f in layout.families)Assert.AreEqual(1,f.roots[0].GetComponent<CanvasGroup>().alpha);
            Assert.IsFalse(PlayerPrefs.HasKey(LiveHudLayout.StorageKey));
        }
        [Test] public void EditorClosesWithoutLeavingARaycastLayer(){
            var panel=area.gameObject.AddComponent<LiveHudPanel>();panel.layout=layout;panel.OpenEditor();Assert.AreEqual(6,area.GetComponentsInChildren<HudHandle>().Length);
            layout.SetAppearance(Control.Settings,true,50,false);panel.Cancel();Assert.IsFalse(layout.Editing);Assert.AreEqual(100,layout.Opacity(Control.Settings));Assert.AreEqual(0,area.GetComponentsInChildren<HudHandle>().Length);
        }
    }
}
