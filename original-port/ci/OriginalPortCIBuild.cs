// Editor only, added to the disposable CI copy. Validate GUID resolution in Unity,
// run the original import/build without weakening its gates, and keep structured
// player errors so a failed build doesn't report only "N errors".
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.Rendering;
using UnityEngine;

public static class OriginalPortCIBuild
{
    [Serializable] private class Entry { public string guid, path; }
    [Serializable] private class Entries { public Entry[] assets; }
    [Serializable] private class Issue { public string step, message; }
    [Serializable] private class Issues { public List<Issue> errors = new List<Issue>(); }

    // Importer and local ID checks don't require a GPU on the headless runner.
    private static void CheckComputeImports()
    {
        var guids = AssetDatabase.FindAssets("t:ComputeShader", new[] { "Assets/OriginalPostFXShaders" });
        if (guids.Length != 11)
            throw new BuildFailedException("Expected all 11 restored post-processing compute shader imports.");
        foreach (string guid in guids) {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            var shader = AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
            if (!shader || !(AssetImporter.GetAtPath(path) is ComputeShaderImporter) ||
                !AssetDatabase.TryGetGUIDAndLocalFileIdentifier(shader, out string actualGuid, out long localID) ||
                actualGuid != guid || localID != 7200000L)
                throw new BuildFailedException("Invalid compute shader importer or object ID: " + path);
            foreach (var message in ShaderUtil.GetComputeShaderMessages(shader))
                if (message.severity == ShaderCompilerMessageSeverity.Error)
                    throw new BuildFailedException(path + ": " + message.message);
        }
    }

    public static void Run()
    {
        if (!Application.isBatchMode) throw new BuildFailedException("Use only a disposable batchmode project.");
        string dir = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Diagnostics");
        var items = JsonUtility.FromJson<Entries>(File.ReadAllText(Path.Combine(dir,"case-paths.json")));
        if (items.assets == null || items.assets.Length != 6) throw new BuildFailedException("Expected six verified original asset references");
        foreach (var a in items.assets) {
            var obj = AssetDatabase.LoadMainAssetAtPath(a.path);
            if (AssetDatabase.GUIDToAssetPath(a.guid) != a.path || !(obj is AnimationClip || obj is Mesh))
                throw new BuildFailedException("Original asset did not resolve after path relocation: " + a.path);
        }
        CheckComputeImports();
        try { OriginalPortDiagnostics.BuildDevelopment(); }
        catch {
            // Only build-step errors, not Editor/activation logs or account information.
            var report = BuildReport.GetLatestReport();
            if (report && report.summary.platform == BuildTarget.Android) {
                var data = new Issues();
                foreach (var step in report.steps) foreach (var m in step.messages) {
                    if (m.type != LogType.Error && m.type != LogType.Exception && m.type != LogType.Assert) continue;
                    if (data.errors.Count < 25) data.errors.Add(new Issue {step = step.name, message = m.content});
                }
                File.WriteAllText(Path.Combine(dir,"ci-player-errors.json"),JsonUtility.ToJson(data));
            }
            throw;
        }
    }
}
