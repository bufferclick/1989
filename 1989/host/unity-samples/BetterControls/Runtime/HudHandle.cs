using UnityEngine;
using UnityEngine.EventSystems;

namespace Buffer.Roto.BetterControls {
    /// Exists only on temporary editor widgets, never on a gameplay raycast surface.
    public sealed class HudHandle : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler, IInitializePotentialDragHandler, ICancelHandler {
        internal LiveHudPanel owner; internal LiveHudLayout.Control control;
        int? pointer; Vector2 grab;
        public void OnInitializePotentialDrag(PointerEventData e){e.useDragThreshold=false;}
        public void OnPointerDown(PointerEventData e){
            if(pointer.HasValue || !owner.layout.Editing || !owner.Point(e,out var p))return;
            owner.Select(control);grab=owner.layout.Bounds(control).center-p;pointer=e.pointerId;
        }
        public void OnDrag(PointerEventData e){if(pointer==e.pointerId && owner.layout.Editing && owner.Point(e,out var p))owner.layout.MoveCenter(control,p+grab);}
        public void OnPointerUp(PointerEventData e){if(pointer!=e.pointerId)return;if(e.dragging)OnDrag(e);pointer=null;}
        public void OnCancel(BaseEventData e){pointer=null;}
        void OnDisable(){pointer=null;}
    }
}
