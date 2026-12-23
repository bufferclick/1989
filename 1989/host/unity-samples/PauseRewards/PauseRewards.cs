// Source integration for an OWNED Unity project's offline development scene. Not a .roto.
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using UnityEngine.Events;

namespace Roto.Samples {
    [System.Serializable] public sealed class SandboxGrant : UnityEvent<int> { }

    // Place on the drag handle. Use a rounded-square sprite on its Image. Bind the same
    // project's real pause/menu events; Time.timeScale == 0 is not a general pause API.
    public sealed class PauseRewards : MonoBehaviour, IPointerClickHandler, IBeginDragHandler, IDragHandler, IEndDragHandler {
        [SerializeField] RectTransform safeArea, handle;
        [SerializeField] CanvasGroup handleGroup;
        [SerializeField] GameObject panel;
        [SerializeField] Button grant;
        [SerializeField] SandboxGrant awardOfflineTestCoins;
        bool menu, dragged; Vector2 offset;
        void Awake() {
            grant.onClick.AddListener(Grant);
            SetMenuOpen(false);
        }
        void OnDestroy() { grant.onClick.RemoveListener(Grant); }
        public void SetMenuOpen(bool open) {
            menu = (Application.isEditor || Debug.isDebugBuild) && open;
            handleGroup.alpha = menu ? 1 : 0; handleGroup.interactable = handleGroup.blocksRaycasts = menu;
            panel.SetActive(false); dragged = false;
        }
        void Grant() { if (menu && panel.activeInHierarchy) awardOfflineTestCoins?.Invoke(1000); }
        public void OnPointerClick(PointerEventData e) { if (menu && !dragged) panel.SetActive(!panel.activeSelf); dragged = false; }
        public void OnBeginDrag(PointerEventData e) {
            e.eligibleForClick = false; dragged = menu;
            if (menu && RectTransformUtility.ScreenPointToLocalPointInRectangle(safeArea,e.position,e.pressEventCamera,out var point))
                offset=(Vector2)handle.localPosition-point;
        }
        public void OnDrag(PointerEventData e) {
            if(!menu || !RectTransformUtility.ScreenPointToLocalPointInRectangle(safeArea,e.position,e.pressEventCamera,out var point)) return;
            var r=safeArea.rect; var bounds=handle.rect; point+=offset;
            handle.localPosition=new Vector3(Mathf.Clamp(point.x,r.xMin-bounds.xMin,r.xMax-bounds.xMax),Mathf.Clamp(point.y,r.yMin-bounds.yMin,r.yMax-bounds.yMax),handle.localPosition.z);
        }
        public void OnEndDrag(PointerEventData e) { e.eligibleForClick=false; dragged=false; }
    }
}
