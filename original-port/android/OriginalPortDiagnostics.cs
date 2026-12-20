// Editor-only, installed in Assets/Editor in the disposable project, never the player.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class OriginalPortDiagnostics
{
    private static readonly string[] Scenes = {"Assets/1_Scenes/Menu.unity", "Assets/1_Scenes/Scene.unity", "Assets/1_Scenes/EndScene.unity"};
    private static string Root => Directory.GetParent(Application.dataPath).FullName;

    [Serializable] private sealed class SceneResult
    {
        public string path;
        public int gameObjects, missingBehaviours;
        public List<string> missingExamples = new List<string>();
    }
    [Serializable] private sealed class ImportResult
    {
        public string editor;
        public List<SceneResult> scenes = new List<SceneResult>();
        public List<string> issues = new List<string>();
        public int resolvedDropChildren;
    }

    private static void CheckHouse(List<MonoBehaviour> scripts, ImportResult result)
    {
        MonoBehaviour One(string name) {
            var found = scripts.Where(b => b && b.GetType().Name == name).ToArray();
            if (found.Length == 1) return found[0];
            result.issues.Add("Expected one scene component: " + name + ", found " + found.Length); return null;
        }
        UnityEngine.Object Reference(MonoBehaviour host, string field) {
            if (!host) return null;
            var prop = new SerializedObject(host).FindProperty(field);
            var value = prop != null && prop.propertyType == SerializedPropertyType.ObjectReference ? prop.objectReferenceValue : null;
            if (!value) result.issues.Add(host.GetType().Name + "." + field + " did not resolve");
            return value;
        }
        var pick = One("PickRay"); var door = One("DoorRay"); var inventory = One("Inventory");
        One("MobileFPS"); One("CrouchHolder");
        foreach (string f in new[]{"Button","Drop1","Ring","EButton_Pick","EButton_Door","T_HighlightItem"}) Reference(pick, f);
        if (Reference(pick,"Inventory") != inventory || Reference(door,"PickRay") != pick)
            result.issues.Add("The house rays are not wired to the expected inventory/controller");
        var prefab = Reference(inventory,"ItemsPrefab") as GameObject;
        var spawn = prefab ? prefab.GetComponents<MonoBehaviour>().FirstOrDefault(b => b && b.GetType().Name == "ItemSpawn") : null;
        if (!spawn) { result.issues.Add("Missing ItemSpawn on the inventory drop prefab"); return; }
        var it = new SerializedObject(spawn).GetIterator();
        if (it.NextVisible(true)) do {
            if (it.propertyType != SerializedPropertyType.ObjectReference || it.name == "m_Script") continue;
            var child = it.objectReferenceValue as GameObject;
            if (!child || !child.GetComponent<Rigidbody>() || !child.transform.IsChildOf(prefab.transform))
                result.issues.Add("Unresolved drop-prefab child/body: " + it.name);
            else ++result.resolvedDropChildren;
        } while (it.NextVisible(false));
        if (result.resolvedDropChildren != 55) result.issues.Add("Expected 55 resolved drop children");
    }

    // Run in a separate batchmode Editor process, never replace a working scene in a user's GUI session.
    public static void CheckImport()
    {
        if (!Application.isBatchMode || Application.unityVersion != "2022.3.62f2" || !File.Exists(Path.Combine(Root,"PortPreparation.json")))
            throw new BuildFailedException("Use batchmode, Unity 2022.3.62f2 and the prepared development project.");
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android || !BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android,BuildTarget.Android))
            throw new BuildFailedException("Install Android Build Support and pass -buildTarget Android.");
        var result = new ImportResult { editor = Application.unityVersion };
        foreach (string path in Scenes) {
            var row = new SceneResult { path = path }; result.scenes.Add(row);
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var scripts = new List<MonoBehaviour>();
            foreach (var root in scene.GetRootGameObjects()) {
                foreach (var t in root.GetComponentsInChildren<Transform>(true)) {
                    ++row.gameObjects;
                    int missing = GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject);
                    row.missingBehaviours += missing;
                    if (missing > 0 && row.missingExamples.Count < 12) row.missingExamples.Add(t.name);
                }
                if (path == Scenes[1]) scripts.AddRange(root.GetComponentsInChildren<MonoBehaviour>(true));
            }
            if (row.gameObjects == 0 || row.missingBehaviours != 0) result.issues.Add(path + ": empty scene or missing MonoBehaviours");
            if (path == Scenes[1]) CheckHouse(scripts, result);
        }
        string dir = Path.Combine(Root, "Diagnostics"); Directory.CreateDirectory(dir);
        File.WriteAllText(Path.Combine(dir,"editor-import.json"), JsonUtility.ToJson(result,true));
        if (result.issues.Count != 0) throw new BuildFailedException(string.Join("; ",result.issues));
        Debug.Log("ORIGINAL_PORT_IMPORT_OK: three scenes and original house references loaded. Not a gameplay test.");
    }

    // Opt-in diagnostic only. No scene substitution, release signing or change to the title's game flow.
    public static void BuildDevelopment()
    {
        CheckImport();
        string apk = Path.Combine(Root,"Diagnostics","OriginalPort-Diagnostic.apk");
        if (File.Exists(apk)) throw new BuildFailedException("Move the old diagnostic APK before building again.");
        PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"org.grannylegacy.portdiagnostic");
        PlayerSettings.productName = "Legacy port diagnostic";
        PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel24;
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64 | AndroidArchitecture.X86_64;
        PlayerSettings.Android.useCustomKeystore = false;
        EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
        EditorUserBuildSettings.buildAppBundle = false;
        BuildReport build = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
            scenes = Scenes, locationPathName = apk, target = BuildTarget.Android,
            options = BuildOptions.Development | BuildOptions.StrictMode
        });
        if (build.summary.result != BuildResult.Succeeded || !File.Exists(apk)) throw new BuildFailedException("Diagnostic Android build: " + build.summary.result);
        Debug.Log("ORIGINAL_PORT_DIAGNOSTIC_BUILT: " + apk + ". Incomplete game; device verification still required.");
    }
}
