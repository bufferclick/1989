#if UNITY_ANDROID
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

// Platform input only. The original MobileFPS does all movement, collision,
// speed changes, pitch clamping, head bob, moving-platform handling and gravity.
// The two images are the original JoystickRing/Joystick, not replacement art.
[DefaultExecutionOrder(-200)]
[DisallowMultipleComponent]
public sealed class LegacyPlayerPad : MonoBehaviour, IPointerDownHandler, IPointerUpHandler,
    IDragHandler, IInitializePotentialDragHandler
{
    private RectTransform ring, knob;
    private Vector2 rest;
    private int? stickFinger, lookFinger;
    private readonly List<RaycastResult> hits = new List<RaycastResult>();
    internal Vector2 Move { get; private set; }
    internal Vector2 Look { get; private set; }

    private void Awake()
    {
        ring = (RectTransform)transform;
        knob = (RectTransform)ring.Find("Joystick");
        rest = knob.anchoredPosition;
    }

    public void OnInitializePotentialDrag(PointerEventData data) { data.useDragThreshold = false; }

    public void OnPointerDown(PointerEventData data)
    {
        if (data.button != PointerEventData.InputButton.Left || stickFinger.HasValue || Paused.IsPaused) return;
        stickFinger = data.pointerId;
        PositionStick(data);
    }

    public void OnDrag(PointerEventData data) { if (stickFinger == data.pointerId) PositionStick(data); }

    private void PositionStick(PointerEventData data)
    {
        if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(ring, data.position, data.pressEventCamera, out Vector2 local)) return;
        float radius = Mathf.Min(ring.rect.width, ring.rect.height) * 0.5f;
        if (radius <= 0f) { ReleaseStick(); return; }
        Vector2 v = (local - ring.rect.center) / radius;
        float sq = v.x * v.x + v.y * v.y;
        Move = sq > 1f ? v / Mathf.Sqrt(sq) : v;
        knob.anchoredPosition = rest + Move * radius;
    }

    public void OnPointerUp(PointerEventData data) { if (stickFinger == data.pointerId) ReleaseStick(); }

    private void ReleaseStick()
    {
        stickFinger = null;
        Move = Vector2.zero;
        if (knob) knob.anchoredPosition = rest;
    }

    private void ClearContacts() { ReleaseStick(); lookFinger = null; Look = Vector2.zero; }
    private void OnDisable() { ClearContacts(); }
    private void OnApplicationFocus(bool focus) { if (!focus) ClearContacts(); }
    private void OnApplicationPause(bool paused) { if (paused) ClearContacts(); }

    private bool StartsOnControl(Touch touch)
    {
        var events = EventSystem.current;
        if (!events) return true;
        var query = new PointerEventData(events) { pointerId = touch.fingerId, position = touch.position };
        hits.Clear();
        events.RaycastAll(query, hits);
        foreach (var hit in hits)
        {
            // A decorative crosshair should not block the camera. Test the actual
            // control/drag handlers, including a TMP label whose parent is a Button.
            if (hit.module is GraphicRaycaster && (ExecuteEvents.GetEventHandler<IPointerDownHandler>(hit.gameObject)
                || ExecuteEvents.GetEventHandler<IDragHandler>(hit.gameObject))) return true;
        }
        return false;
    }

    private void Update()
    {
        Look = Vector2.zero;
        if (Paused.IsPaused) { ClearContacts(); return; }
        bool found = false;
        for (int i = 0; i < Input.touchCount; ++i)
        {
            Touch t = Input.GetTouch(i);
            if (t.phase == TouchPhase.Began && !lookFinger.HasValue && t.position.x >= Screen.width * 0.5f && !StartsOnControl(t))
                lookFinger = t.fingerId;
            if (t.fingerId != lookFinger) continue;
            if (t.phase == TouchPhase.Ended || t.phase == TouchPhase.Canceled) { lookFinger = null; continue; }
            found = true;
            if (t.phase == TouchPhase.Moved)
            {
                // Map a swipe to PC axis units at the original 1080-high reference
                // layout. Do not multiply the per-frame touch delta by deltaTime.
                Look = t.deltaPosition * (1080f / Mathf.Max(1, Screen.height)) * 0.1f;
            }
        }
        if (!found) lookFinger = null;
    }
}
#endif
