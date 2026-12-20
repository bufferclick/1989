#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UI;

public sealed class BuffersStartupTests : IPrebuildSetup
{
    public void Setup()
    {
        Assert.AreEqual(BuildTarget.Android, EditorUserBuildSettings.activeBuildTarget);
        Type.GetType("BuffersAndroidPresentation, Assembly-CSharp-Editor", true).GetMethod("Configure").Invoke(null, null);
    }

    [UnityTest, Timeout(120000)]
    public IEnumerator OriginalPlayOpensHouse()
    {
        string[] paths = { "Assets/1_Scenes/Menu.unity", "Assets/1_Scenes/Scene.unity", "Assets/1_Scenes/EndScene.unity" };
        EditorBuildSettings.scenes = paths.Select(p => new EditorBuildSettingsScene(p, true)).ToArray();
        yield return SceneManager.LoadSceneAsync("Menu");
        yield return null;
        Canvas.ForceUpdateCanvases();
        Assert.IsNull(GameObject.Find("UI/BlackFade"));
        var title = GameObject.Find("UI/FirstPart/GrannyText").GetComponent<Image>();
        var play = GameObject.Find("UI/FirstPart/PlayB").GetComponent<Button>();
        Assert.IsTrue(title.sprite && title.canvasRenderer.GetMesh().vertexCount >= 3);
        Assert.IsTrue(play.IsInteractable() && play.targetGraphic.canvasRenderer.GetMesh().vertexCount >= 3);
        var rect = (RectTransform)play.transform;
        var xy = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
        var pointer = new PointerEventData(EventSystem.current) { position = xy, button = PointerEventData.InputButton.Left };
        var hits = new List<RaycastResult>(); EventSystem.current.RaycastAll(pointer, hits);
        Assert.IsNotEmpty(hits);
        var target = ExecuteEvents.GetEventHandler<IPointerClickHandler>(hits[0].gameObject);
        Assert.AreEqual(play.gameObject, target, "Play is covered by another object");
        ExecuteEvents.Execute(target, pointer, ExecuteEvents.pointerClickHandler);
        while (SceneManager.GetActiveScene().name != "Scene") yield return null;
        yield return null; yield return null;
        Assert.IsTrue(GameObject.Find("PlayerStuff/Player").GetComponent<CharacterController>().enabled);
        var cam = GameObject.Find("PlayerStuff/Player/CameraShakeAnim/CameraPivot/Main Camera").GetComponent<Camera>();
        Assert.IsTrue(cam.isActiveAndEnabled && !cam.targetTexture);
        Assert.IsNull(GameObject.Find("PlayerStuff/PlayerInBed/PlayerCamInBed"));
        Assert.IsNotNull(GameObject.Find("UI_Elements/MainUIElements"));
        Assert.IsNotNull(GameObject.Find("UI_Elements/Mobile_Port/JoystickParent/JoystickRing").GetComponent("LegacyPlayerPad"));
    }
}
#endif
