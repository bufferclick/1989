#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Reflection;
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
        // The test runner has already created its controller scene here. Opening
        // Menu/Scene with OpenSceneMode.Single destroys that controller and the
        // framework never runs a test. Configure only player settings in this hook.
        Type.GetType("BuffersAndroidPresentation, Assembly-CSharp-Editor", true)
            .GetMethod("ConfigurePlayer", BindingFlags.Static | BindingFlags.NonPublic).Invoke(null, null);
        string[] paths = { "Assets/1_Scenes/Menu.unity", "Assets/1_Scenes/Scene.unity", "Assets/1_Scenes/EndScene.unity" };
        EditorBuildSettings.scenes = paths.Select(p => new EditorBuildSettingsScene(p, true)).ToArray();
    }

    private static void CheckCamera(Camera cam, string label)
    {
        var old = cam.targetTexture; var active = RenderTexture.active;
        var rt = RenderTexture.GetTemporary(256, 144, 24, RenderTextureFormat.ARGB32);
        var pixels = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
        try {
            cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
            pixels.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); pixels.Apply();
            string dir = Path.Combine(Directory.GetParent(Application.dataPath).FullName,"Diagnostics","startup-views");
            Directory.CreateDirectory(dir); File.WriteAllBytes(Path.Combine(dir,label+".png"),pixels.EncodeToPNG());
            int bright = 0, pink = 0, min = 255, max = 0;
            foreach (var pixel in pixels.GetPixels32()) {
                int l = (3*pixel.r + 6*pixel.g + pixel.b)/10;
                min=Math.Min(min,l); max=Math.Max(max,l); if (l>12) ++bright;
                if (pixel.r>190 && pixel.b>190 && pixel.g<50) ++pink;
            }
            Debug.Log("BUFFERS_PLAYCHECK "+label+" camera range="+(max-min)+" lit="+bright+" pink="+pink);
            Assert.Greater(max-min, 6, label+" camera output is flat");
            Assert.Greater(bright, 50, label+" camera output is black");
            Assert.Less(pink, rt.width*rt.height/2, label+" camera output is mostly shader errors");
        } finally {
            cam.targetTexture=old; RenderTexture.active=active; RenderTexture.ReleaseTemporary(rt);
            UnityEngine.Object.DestroyImmediate(pixels);
        }
    }

    [UnityTest, Timeout(420000)]
    public IEnumerator OriginalPlayOpensHouse()
    {
        Debug.Log("BUFFERS_PLAYCHECK test started");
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
        Debug.Log("BUFFERS_PLAYCHECK original title and Play sprite have geometry; Play receives the centre hit");
        CheckCamera(GameObject.Find("CamerasSwitching/CamHallway").GetComponent<Camera>(), "hallway");
        var menu = GameObject.Find("GameManager").GetComponent("MainMenu");
        var field = menu.GetType().GetField("loadingGame", BindingFlags.Instance | BindingFlags.NonPublic);
        ExecuteEvents.Execute(target, pointer, ExecuteEvents.pointerClickHandler);
        var operation = (AsyncOperation)field.GetValue(menu);
        Assert.IsNotNull(operation, "Play did not start the house load");
        double deadline=Time.realtimeSinceStartupAsDouble+300; int lastBucket=-1;
        while (!operation.isDone) {
            int bucket=Mathf.FloorToInt(10*operation.progress);
            if (lastBucket!=bucket) Debug.Log("BUFFERS_PLAYCHECK loading bucket="+bucket);
            lastBucket=bucket;
            Assert.Less(Time.realtimeSinceStartupAsDouble, deadline, "House load stalled at progress="+operation.progress);
            yield return null;
        }
        Assert.AreEqual("Assets/1_Scenes/Scene.unity", SceneManager.GetActiveScene().path);
        yield return null; yield return null;
        Assert.IsTrue(GameObject.Find("PlayerStuff/Player").GetComponent<CharacterController>().enabled);
        var cam = GameObject.Find("PlayerStuff/Player/CameraShakeAnim/CameraPivot/Main Camera").GetComponent<Camera>();
        Assert.IsTrue(cam.isActiveAndEnabled && !cam.targetTexture);
        Assert.Greater(UnityEngine.AI.NavMesh.CalculateTriangulation().vertices.Length, 0, "Original house navigation data did not register");
        CheckCamera(cam, "bedroom");
        Assert.IsNull(GameObject.Find("PlayerStuff/PlayerInBed/PlayerCamInBed"));
        Assert.IsNotNull(GameObject.Find("UI_Elements/MainUIElements"));
        Assert.IsNotNull(GameObject.Find("UI_Elements/Mobile_Port/JoystickParent/JoystickRing").GetComponent("LegacyPlayerPad"));
    }
}
#endif
