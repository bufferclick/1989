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
        BuffersTmpBuildCheck.Run();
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
        var day = GameObject.Find("GameManager/Days").GetComponent("Days");
        object DayField(string name) => day.GetType().GetField(name).GetValue(day);
        var player = (GameObject)DayField("Player");
        var cam = ((GameObject)DayField("CamN")).GetComponent<Camera>();
        var bed = ((Animation)DayField("PlayerBedAnim")).GetComponent<Camera>();
        var fade = (Image)DayField("BlackScreen");
        var hud = (GameObject)DayField("UIElements");
        var pad = (Behaviour)GameObject.Find("UI_Elements/Mobile_Port/JoystickParent/JoystickRing").GetComponent("LegacyPlayerPad");
        // The bed camera object must still EXIST in the original scene. Its live
        // state and membership in the display camera list determine whether it draws.
        var screenCams = Camera.allCameras.Where(c => c.targetDisplay == 0 && !c.targetTexture).ToArray();
        string display = string.Join(",", screenCams.Select(c => c.name));
        Debug.Log("BUFFERS_PLAYCHECK display cameras="+display+" bedActive="+bed.gameObject.activeInHierarchy+" fadeActive="+fade.gameObject.activeInHierarchy+" hudActive="+hud.activeInHierarchy);
        Assert.IsTrue((bool)DayField("BeganDay") && (float)DayField("CurrentDay") == 1f, "Original Days did not enter day one");
        Assert.IsTrue(player.activeInHierarchy && player.GetComponent<CharacterController>().enabled, "Player controller not live");
        Assert.IsTrue(cam.isActiveAndEnabled && cam.transform.IsChildOf(player.transform), "Player camera not live");
        Assert.Greater(UnityEngine.AI.NavMesh.CalculateTriangulation().vertices.Length, 0, "Original house navigation data did not register");
        CheckCamera(cam, "bedroom");
        Assert.IsFalse(bed.gameObject.activeInHierarchy || bed.isActiveAndEnabled, "Bed camera still live after the handoff");
        CollectionAssert.AreEquivalent(new[]{cam}, screenCams, "Unexpected cameras rendering to display 0: "+display);
        Assert.IsFalse(fade.gameObject.activeInHierarchy, "Opaque first-day fade still active");
        Assert.IsTrue(hud.activeInHierarchy && pad && pad.isActiveAndEnabled, "House HUD or mobile stick not live");
        Canvas.ForceUpdateCanvases();
        var ring = pad.GetComponent<Image>();
        Assert.IsTrue(ring.isActiveAndEnabled && ring.sprite && ring.canvasRenderer.GetMesh().vertexCount >= 3, "Joystick ring has no drawable sprite");
        var canvas = ring.canvas.rootCanvas;
        xy = RectTransformUtility.WorldToScreenPoint(canvas.renderMode == RenderMode.ScreenSpaceOverlay ? null : canvas.worldCamera,
            ring.rectTransform.TransformPoint(ring.rectTransform.rect.center));
        Assert.IsTrue(Screen.safeArea.Contains(xy), "Joystick centre is off screen");
        pointer = new PointerEventData(EventSystem.current) { position = xy, button = PointerEventData.InputButton.Left };
        hits.Clear(); EventSystem.current.RaycastAll(pointer, hits);
        Assert.IsNotEmpty(hits, "No HUD hit at the original joystick");
        Assert.AreEqual(pad.gameObject, ExecuteEvents.GetEventHandler<IPointerDownHandler>(hits[0].gameObject), "Another object covers the joystick");
        Debug.Log("BUFFERS_PLAYCHECK original house display camera, day one, player, navigation, HUD and joystick hit passed");
    }
}
#endif
