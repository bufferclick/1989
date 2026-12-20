#if UNITY_ANDROID
using System;
using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering.PostProcessing;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

// Android handoff on the shipped objects. No extra boot scene, timer, second player,
// fake loading screen, replacement touch UI, or writes to the original save/preferences.
public static class BuffersAndroidStartup
{
    public const string House = "Assets/1_Scenes/Scene.unity";

    private static void EnableCamera(Camera cam)
    {
        // This export's PostProcessLayer.OnRenderImage returns without blitting to
        // destination. Disable that broken pass on the two presentation cameras only.
        var effect = cam.GetComponent<PostProcessLayer>();
        if (effect) effect.enabled = false;
        cam.gameObject.SetActive(true);
        cam.enabled = true;
    }

    public static void ShowMenu(MainMenu menu)
    {
        Time.timeScale = 1f;
        Cursor.lockState = CursorLockMode.None;
        menu.CamBasement.SetActive(false);
        menu.CamBackyard.SetActive(false);
        EnableCamera(menu.CamHallway.GetComponent<Camera>());
        menu.BlackFade.raycastTarget = false;
        menu.BlackFade.gameObject.SetActive(false);
        menu.SecondP.SetActive(false);
        menu.TipMenu.SetActive(false);
        menu.FirstP.SetActive(true);

        var canvas = menu.FirstP.GetComponentInParent<Canvas>();
        if (canvas.transform.localScale == Vector3.zero) canvas.transform.localScale = Vector3.one;
        canvas.GetComponent<CanvasScaler>().screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
        var play = menu.FirstP.transform.Find("PlayB").GetComponent<Button>();
        // Only the first-page Play skips the PC setup/credit sequence. Replacing this
        // instance's event also prevents serialized SetActive listeners hiding the
        // first page while Scene loads. Other original menus/listeners are untouched.
        play.onClick = new Button.ButtonClickedEvent();
        play.onClick.AddListener(() => {
            menu.PlayLoad();
            play.interactable = false;
            // Feedback on the EXISTING title during real loading, never a timed intro.
            menu.FirstP.transform.Find("LegacyText").GetComponent<TMP_Text>().text = "Opening house…";
        });
        menu.StartCoroutine(ObservePlay(play));
    }

    private static IEnumerator ObservePlay(Button play)
    {
        // Use the actual drawable sprite and UI hit test, not just the name of the
        // active scene. Device smoke uses the measured centre, never a fixed pixel.
        for (int frame = 0; frame < 90; ++frame) {
            yield return new WaitForEndOfFrame();
            var events = EventSystem.current;
            var image = play.targetGraphic as Image;
            if (!events || !image || !image.sprite || !play.IsInteractable() ||
                !image.canvasRenderer.GetMesh() || image.canvasRenderer.GetMesh().vertexCount < 3) continue;
            var rect = image.rectTransform;
            Vector2 xy = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
            if (!Screen.safeArea.Contains(xy)) continue;
            var hits = new List<RaycastResult>();
            events.RaycastAll(new PointerEventData(events) { position = xy }, hits);
            if (hits.Count == 0 || ExecuteEvents.GetEventHandler<IPointerClickHandler>(hits[0].gameObject) != play.gameObject) continue;
            Debug.Log("BUFFERS_STARTUP MENU " + Mathf.RoundToInt(xy.x) + " " + (Screen.height-1-Mathf.RoundToInt(xy.y))
                      + " " + Screen.width + " " + Screen.height);
            yield break;
        }
        Debug.LogWarning("BUFFERS_STARTUP MENU_NOT_HITTABLE");
    }

    public static AsyncOperation LoadHouse()
    {
        int index = SceneUtility.GetBuildIndexByScenePath(House);
        if (index < 0) throw new InvalidOperationException("Original house missing from build scenes");
        var previous = Application.backgroundLoadingPriority;
        // A 9,000-object house shouldn't integrate at the default background trickle
        // behind a still-rendering hallway. Restore the normal budget for gameplay.
        Application.backgroundLoadingPriority = ThreadPriority.High;
        try {
            var operation = SceneManager.LoadSceneAsync(index, LoadSceneMode.Single);
            if (operation == null) throw new InvalidOperationException("Original house load did not start");
            operation.completed += _ => {
                Application.backgroundLoadingPriority = previous;
                Debug.Log("BUFFERS_STARTUP LOAD_COMPLETE");
            };
            Debug.Log("BUFFERS_STARTUP PLAY");
            return operation;
        } catch {
            Application.backgroundLoadingPriority = previous;
            throw;
        }
    }

    public static void EnterHouse(Days days)
    {
        // The exported Days.Start/StartDays never complete the bed sequence. Use
        // its serialized spawn, player, camera and HUD for the first-day handoff.
        Time.timeScale = 1f;
        days.PlayerBedAnim.gameObject.SetActive(false);
        days.BlackScreen.raycastTarget = false;
        days.BlackScreen.gameObject.SetActive(false);
        days.Player.transform.SetPositionAndRotation(days.PositionPlayerBack.position, days.PositionPlayerBack.rotation);
        days.CurrentDay = 1f;
        days.BeganDay = true;
        days.Player.SetActive(true);
        var cam = days.CamN.GetComponent<Camera>();
        EnableCamera(cam);
        days.UIElements.SetActive(true);
        days.StartCoroutine(ObserveHouse(days, cam));
    }

    private static IEnumerator ObserveHouse(Days days, Camera cam)
    {
        yield return new WaitForEndOfFrame();
        var fps = days.Player.GetComponent<MobileFPS>();
        bool ready = cam.isActiveAndEnabled && !cam.targetTexture && cam.targetDisplay == 0 &&
                     fps && fps.isActiveAndEnabled && fps.characterController.enabled &&
                     fps.mobilePad && fps.mobilePad.isActiveAndEnabled && days.UIElements.activeInHierarchy &&
                     !days.BlackScreen.gameObject.activeInHierarchy && !days.PlayerBedAnim.gameObject.activeInHierarchy;
        Debug.Log(ready ? "BUFFERS_STARTUP HOUSE" : "BUFFERS_STARTUP HOUSE_NOT_READY");
    }
}
#endif
