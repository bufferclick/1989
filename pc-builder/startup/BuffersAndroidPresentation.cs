// Editor-only, called on the PC immediately before the existing strict build.
using System;
using System.Linq;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using TMPro;

public static class BuffersAndroidPresentation
{
    private const string Art = "Assets/BuffersAndroid/";
    private static Texture2D Icon(string name) {
        var icon = AssetDatabase.LoadAssetAtPath<Texture2D>(Art + name + ".png");
        if (!icon) throw new BuildFailedException("Missing Android launcher art: " + name);
        return icon;
    }

    [Serializable] private sealed class Check {
        public int schema = 1, customLogos, flatIconSlots, adaptiveIconSlots;
        public string firstScene = "Menu", playScene = "Scene";
    }

    private static void ConfigurePlayer()
    {
        // Remove custom credit sprites, not licensing constraints or the OS splash.
        PlayerSettings.SplashScreen.logos = Array.Empty<PlayerSettings.SplashScreenLogo>();
        PlayerSettings.SplashScreen.drawMode = PlayerSettings.SplashScreen.DrawMode.UnityLogoBelow;
        PlayerSettings.SplashScreen.background = null;
        PlayerSettings.SplashScreen.backgroundPortrait = null;
        if (Application.HasProLicense()) PlayerSettings.SplashScreen.show = false;
        var icon = Icon("GrannyIcon"); var fg = Icon("GrannyForeground"); var bg = Icon("GrannyBackground");
        int flat = 0, adaptive = 0;
        foreach (var kind in PlayerSettings.GetSupportedIconKinds(NamedBuildTarget.Android)) {
            var slots = PlayerSettings.GetPlatformIcons(NamedBuildTarget.Android, kind);
            foreach (var slot in slots) {
                if (slot.minLayerCount == 2) { slot.SetTextures(bg, fg); ++adaptive; }
                else if (slot.minLayerCount == 1) { slot.SetTexture(icon); ++flat; }
                else throw new BuildFailedException("Unrecognized Android icon layer count");
            }
            PlayerSettings.SetPlatformIcons(NamedBuildTarget.Android, kind, slots);
            foreach (var slot in PlayerSettings.GetPlatformIcons(NamedBuildTarget.Android, kind))
                if (slot.minLayerCount == 2 ? slot.GetTexture(0) != bg || slot.GetTexture(1) != fg : slot.GetTexture(0) != icon)
                    throw new BuildFailedException("Launcher icon slot did not persist: " + kind);
        }
        if (flat == 0 || adaptive == 0 || PlayerSettings.SplashScreen.logos.Length != 0)
            throw new BuildFailedException("Android launcher art or custom splash configuration incomplete");
        AssetDatabase.SaveAssets();
        var report = new Check { customLogos = PlayerSettings.SplashScreen.logos.Length, flatIconSlots = flat, adaptiveIconSlots = adaptive };
        File.WriteAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Diagnostics", "android-startup.json"), JsonUtility.ToJson(report, true));
        Debug.Log("BUFFERS_PRESENTATION: custom logos=0; icon slots flat=" + flat + " adaptive=" + adaptive);
    }

    public static void Configure()
    {
        if (!Application.isBatchMode || EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            throw new BuildFailedException("Android batch build required");
        // An imported DLL script with a ret-only body used to pass a 'no missing
        // MonoBehaviours' check. Check resolved package types and original art too.
        var scene = EditorSceneManager.OpenScene("Assets/1_Scenes/Menu.unity", OpenSceneMode.Single);
        var menu = scene.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<MainMenu>(true)).Single();
        var play = menu.FirstP.transform.Find("PlayB").GetComponent<Button>();
        var title = menu.FirstP.transform.Find("GrannyText").GetComponent<Image>();
        var canvas = menu.FirstP.GetComponentInParent<Canvas>();
        if (!play || !(play.targetGraphic is Image image) || !image.sprite || !title || !title.sprite ||
            !menu.BlackFade || !menu.CamHallway.GetComponent<Camera>() || !canvas || !canvas.GetComponent<GraphicRaycaster>() ||
            !canvas.GetComponent<CanvasScaler>() || !menu.GINPUT.GetComponent<StandaloneInputModule>() ||
            !AssetDatabase.GetAssetPath(MonoScript.FromMonoBehaviour(play)).StartsWith("Packages/com.unity.ugui/", StringComparison.Ordinal) ||
            !AssetDatabase.GetAssetPath(MonoScript.FromMonoBehaviour(menu.FirstP.GetComponentInChildren<TMP_Text>(true))).StartsWith("Packages/com.unity.textmeshpro/", StringComparison.Ordinal) ||
            !Resources.Load<TMP_Settings>("TMP Settings"))
            throw new BuildFailedException("Original title graphics, touch controls or font scripts did not resolve to the live Unity packages");
        scene = EditorSceneManager.OpenScene("Assets/1_Scenes/Scene.unity", OpenSceneMode.Single);
        var day = scene.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<Days>(true)).Single();
        if (!day.Player || !day.Player.GetComponent<MobileFPS>() || !day.Player.GetComponent<CharacterController>() ||
            !day.CamN.GetComponent<Camera>() || !day.CamN.transform.IsChildOf(day.Player.transform) ||
            !day.PlayerBedAnim || !day.PositionPlayerBack || !day.UIElements || !day.BlackScreen)
            throw new BuildFailedException("Original house camera, player, bed, HUD or fade did not resolve");
        ConfigurePlayer();
    }
}
