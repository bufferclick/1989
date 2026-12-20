using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

// Input adapter on the shipped Buttons, not new graphics or a replacement inventory.
[DisallowMultipleComponent]
[RequireComponent(typeof(Button))]
public sealed class LegacyGameplayTouch : MonoBehaviour, IPointerDownHandler, IPointerUpHandler
{
    private Button original;
    private Action direct;
    private readonly HashSet<int> contacts = new HashSet<int>();

    private void Awake() { original = GetComponent<Button>(); }

    public void OnPointerDown(PointerEventData data)
    {
        if (data.button != PointerEventData.InputButton.Left) return;
        // StandaloneInputModule sets this before DOWN and checks it again on UP.
        // Clear it now, even if the callback hides the button or opens a new UI.
        data.eligibleForClick = false;
        if (!isActiveAndEnabled || !original.isActiveAndEnabled || !original.IsInteractable() ||
            !contacts.Add(data.pointerId)) return;
        if (direct != null) direct();
        else original.onClick.Invoke(); // Preserve any listeners registered by restored scripts.
    }

    public void OnPointerUp(PointerEventData data) { contacts.Remove(data.pointerId); }
    private void OnDisable() { contacts.Clear(); }
    private void OnApplicationFocus(bool focus) { if (!focus) contacts.Clear(); }

    internal static LegacyGameplayTouch Bind(Button button, Action action)
    {
        LegacyGameplayTouch hook = button.GetComponent<LegacyGameplayTouch>();
        if (!hook) hook = button.gameObject.AddComponent<LegacyGameplayTouch>();
        hook.direct = action;
        return hook;
    }

#if UNITY_ANDROID
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    private static void Register()
    {
        SceneManager.sceneLoaded -= Attach;
        SceneManager.sceneLoaded += Attach;
    }

    private static void Attach(Scene scene, LoadSceneMode mode)
    {
        if (scene.name != "Scene") return;
        GameObject[] roots = scene.GetRootGameObjects();
        GameObject ui = Array.Find(roots, o => o.name == "UI_Elements");
        if (!ui) throw new InvalidOperationException("Original Scene.unity has no UI_Elements root.");

        foreach (string name in new[]{"Mobile_Port", "MainUIElements", "CarControls", "BedButtonsParent"})
        {
            Transform group = ui.transform.Find(name);
            foreach (Button button in group.GetComponentsInChildren<Button>(true)) Bind(button, null);
        }
        // The original context logic still controls which individual actions are shown.
        // Do not force-show hidden items or replace the target graphics / TMP labels.
        ui.transform.Find("Mobile_Port").gameObject.SetActive(true);
        // Scene.unity ships both parents disabled for the PC build. The rays
        // manage their individual action buttons; never force every child on.
        ui.transform.Find("MainUIElements").gameObject.SetActive(true);
        Transform padParent = ui.transform.Find("Mobile_Port/JoystickParent");
        // The PC scene stores a zero root scale. Keep the original ring/knob child transforms.
        if (padParent.localScale == Vector3.zero) padParent.localScale = Vector3.one;
        Transform posture = ui.transform.Find("Mobile_Port/CrouchButtonParent");
        if (posture.localScale == Vector3.zero) posture.localScale = Vector3.one;
        Button crouch = posture.Find("ButtonActionCrouch").GetComponent<Button>();
        Button stand = posture.Find("ButtonActionStand").GetComponent<Button>();
        Transform ring = padParent.Find("JoystickRing");
        LegacyPlayerPad pad = ring.GetComponent<LegacyPlayerPad>();
        if (!pad) pad = ring.gameObject.AddComponent<LegacyPlayerPad>();
        foreach (GameObject root in roots)
        {
            foreach (CrouchHolder holder in root.GetComponentsInChildren<CrouchHolder>(true))
            {
                holder.mobileCrouch = crouch.gameObject;
                holder.mobileStand = stand.gameObject;
                Bind(crouch, () => holder.MobilePostureDown(true));
                Bind(stand, () => holder.MobilePostureDown(false));
            }
            foreach (MobileFPS fps in root.GetComponentsInChildren<MobileFPS>(true)) fps.mobilePad = pad;
            foreach (PickRay ray in root.GetComponentsInChildren<PickRay>(true))
            {
                Bind(ray.Button.GetComponent<Button>(), ray.MobilePrimaryDown);
                Bind(ray.Drop1.GetComponent<Button>(), ray.MobileDropDown);
            }
            foreach (DoorRay ray in root.GetComponentsInChildren<DoorRay>(true))
                Bind(ui.transform.Find("MainUIElements/DoorActionButton").GetComponent<Button>(), ray.MobilePrimaryDown);
        }
    }
#endif
}
