using System;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using static Buffer.Roto.BetterControls.LiveHudLayout;

namespace Buffer.Roto.BetterControls {
    /// Temporary editor widgets in the game's own Canvas. No frame capture, fake gameplay
    /// view, accessibility service, pointer replay or replacement gameplay buttons.
    [DisallowMultipleComponent] public sealed class LiveHudPanel : MonoBehaviour {
        public LiveHudLayout layout;
        public UnityEvent closed=new UnityEvent(); // owner restores the pause panel or resumes play
        RectTransform field, toolbar; readonly RectTransform[] handles=new RectTransform[6];
        Text heading,property,allLabel,status; Slider slider; Control selected;bool opacity,all,bottom;
        static readonly string[] Names={"Move","Pause","Crouch","Interact","Drop","Use"};
        static readonly Color Dark=new Color(.08f,.09f,.10f,.98f), Ink=new Color(.18f,.22f,.25f), Accent=new Color(.23f,.67f,.52f);
        static RectTransform RectNode(string name,Transform parent) {
            var r=(RectTransform)new GameObject(name,typeof(RectTransform)).transform;r.SetParent(parent,false);return r;
        }
        static void Stretch(RectTransform r){r.anchorMin=Vector2.zero;r.anchorMax=Vector2.one;r.offsetMin=r.offsetMax=Vector2.zero;}
        static Image Paint(RectTransform r,Color c,bool hit=true){var i=r.gameObject.AddComponent<Image>();i.color=c;i.raycastTarget=hit;return i;}
        static Text Label(RectTransform parent,string s,int size=18){var r=RectNode("Label",parent);Stretch(r);var t=r.gameObject.AddComponent<Text>();t.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");t.fontSize=size;t.color=Color.white;t.alignment=TextAnchor.MiddleCenter;t.resizeTextForBestFit=true;t.resizeTextMinSize=9;t.resizeTextMaxSize=size;t.raycastTarget=false;t.text=s;return t;}
        static Text ButtonRow(Transform parent,string text,UnityAction action) {
            var r=RectNode(text,parent); var image=Paint(r,Ink);var button=r.gameObject.AddComponent<Button>();button.targetGraphic=image;button.onClick.AddListener(action);return Label(r,text);
        }
        static RectTransform Row(RectTransform parent,float y,float h){var r=RectNode("Actions",parent);r.anchorMin=new Vector2(0,1);r.anchorMax=Vector2.one;r.pivot=new Vector2(.5f,1);r.sizeDelta=new Vector2(-12,h);r.anchoredPosition=new Vector2(0,-y);var hgroup=r.gameObject.AddComponent<HorizontalLayoutGroup>();hgroup.spacing=4;hgroup.childControlWidth=hgroup.childControlHeight=hgroup.childForceExpandWidth=hgroup.childForceExpandHeight=true;return r;}
        public void OpenEditor(){
            if(field)return;
            if(!layout || !layout.Bound)throw new InvalidOperationException("BindAfterStockLayout from the scene's HUD-ready callback first.");
            if(!EventSystem.current || !layout.playArea.GetComponentInParent<GraphicRaycaster>())throw new InvalidOperationException("The gameplay Canvas needs a GraphicRaycaster and an EventSystem.");
            layout.BeginEdit();field=RectNode("1989 live HUD editor",layout.playArea);Stretch(field);Paint(field,new Color(0,0,0,.24f));
            for(int i=0;i<6;i++){
                Control id=(Control)i;var r=handles[i]=RectNode(Names[i],field);Paint(r,new Color(.1f,.16f,.20f,.45f));var outline=r.gameObject.AddComponent<Outline>();outline.effectColor=Color.white;outline.effectDistance=new Vector2(2,-2);Label(r,Names[i]);
                var drag=r.gameObject.AddComponent<HudHandle>();drag.owner=this;drag.control=id;
            }
            toolbar=RectNode("Edit settings",field);Paint(toolbar,Dark);var row=Row(toolbar,5,36);
            heading=ButtonRow(row,"Next control",()=>Select((Control)(((int)selected+1)%6)));ButtonRow(row,"Move panel",()=>{bottom=!bottom;Refresh();});
            var knobs=Row(toolbar,46,34);property=ButtonRow(knobs,"Scale / opacity",()=>{opacity=!opacity;Refresh();});
            allLabel=ButtonRow(knobs,"Apply to all",()=>{all=!all;if(all)Amount(slider.value);Refresh();});
            slider=Range(Row(toolbar,85,30));slider.onValueChanged.AddListener(Amount);
            var resets=Row(toolbar,120,32);ButtonRow(resets,"Reset this",()=>layout.Reset(selected,false));ButtonRow(resets,"Reset all",()=>layout.Reset(selected,true));
            var done=Row(toolbar,157,37);ButtonRow(done,"Cancel",Cancel);ButtonRow(done,"Save",Save);status=Label(Row(toolbar,196,20),"Drag a control. Save applies in this game.",14);
            layout.Changed+=Refresh;Refresh();
        }
        static Slider Range(RectTransform row){
            var r=RectNode("Amount",row);var bg=Paint(r,Ink);var slide=r.gameObject.AddComponent<Slider>();slide.wholeNumbers=true;
            var track=RectNode("Track",r);track.anchorMin=new Vector2(0,.5f);track.anchorMax=new Vector2(1,.5f);track.sizeDelta=new Vector2(-22,4);Paint(track,Color.gray,false);
            var container=RectNode("Handle area",r);Stretch(container);container.offsetMin=new Vector2(12,0);container.offsetMax=new Vector2(-12,0);
            var thumb=RectNode("Thumb",container);thumb.anchorMin=Vector2.zero;thumb.anchorMax=Vector2.up;thumb.sizeDelta=new Vector2(22,0);var img=Paint(thumb,Accent,false);slide.targetGraphic=img;slide.handleRect=thumb;bg.raycastTarget=true;return slide;
        }
        void Amount(float value){if(layout.Editing)layout.SetAppearance(selected,opacity,Mathf.RoundToInt(value),all);}
        public void Select(Control id){selected=id;Refresh();}
        internal bool Point(PointerEventData e,out Vector2 local)=>RectTransformUtility.ScreenPointToLocalPointInRectangle(layout.playArea,e.position,e.pressEventCamera,out local);
        void Refresh(){
            if(!field)return;if(!layout || !layout.Editing){Dismiss();return;}
            // Handle geometry mirrors the ACTUAL mutated controls, including context variants.
            // An alpha-zero graphic is still selectable; no handle survives the edit session.
            var area=layout.playArea.rect;
            for(int i=0;i<handles.Length;i++){var b=layout.Bounds((Control)i);var r=handles[i];r.anchorMin=r.anchorMax=Rect.PointToNormalized(area,b.center);r.anchoredPosition=Vector2.zero;r.sizeDelta=b.size;
                r.GetComponent<Image>().color=(int)selected==i?new Color(.1f,.44f,.31f,.65f):new Color(.1f,.16f,.20f,.45f);}
            var dock=bottom?0f:1f;toolbar.pivot=toolbar.anchorMin=toolbar.anchorMax=new Vector2(.5f,dock);
            float zoom=Mathf.Min(1f,(area.width-8)/408f,(area.height-6)/220f);toolbar.localScale=new Vector3(zoom,zoom,1);toolbar.sizeDelta=new Vector2(408,220);toolbar.anchoredPosition=new Vector2(0,bottom?3:-3);
            var value=opacity?layout.Opacity(selected):layout.Size(selected);heading.text=Names[(int)selected]+"  ›";property.text=(opacity?"Opacity: ":"Scale: ")+value+"%";allLabel.text="Apply to all: "+(all?"on":"off");
            // Slider limits fire valueChanged when clamping an old mode. Never write a
            // temporary value to the selected control while refreshing the toolbar.
            slider.onValueChanged.RemoveListener(Amount);slider.minValue=opacity?0:50;slider.maxValue=opacity?100:200;slider.SetValueWithoutNotify(value);slider.onValueChanged.AddListener(Amount);
        }
        public void Save(){if(!layout.Editing)return;try{layout.Save();}catch(PlayerPrefsException){status.text="Couldn't save. The editor is still open.";return;}closed.Invoke();}
        public void Cancel(){if(!layout.Editing)return;layout.Cancel();closed.Invoke();}
        void Dismiss(){if(layout)layout.Changed-=Refresh;if(field){field.gameObject.SetActive(false);Destroy(field.gameObject);field=null;}}
        void OnDisable(){if(field && layout && layout.Editing)layout.Cancel();Dismiss();}
    }
}
