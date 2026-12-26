// Editor-only entry point for the PC builder. Keep the original CI/scene/strict player gates.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class BuffersPcBuild
{
    [Serializable] private sealed class Step {
        public string name;
        public double seconds;
        public List<string> messages = new List<string>();
    }
    [Serializable] private sealed class Session {
        public string editor, target, result, exception;
        public int errors, warnings;
        public List<Step> steps = new List<Step>();
    }
    public static void Run()
    {
        if (!Application.isBatchMode || Application.unityVersion != "2022.3.62f2" ||
            EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            throw new BuildFailedException("Use Unity 2022.3.62f2 in Android batchmode.");
        var start = DateTime.UtcNow;
        var session = new Session { editor = Application.unityVersion, target = "Android", result = "Not completed" };
        Application.SetStackTraceLogType(LogType.Exception, StackTraceLogType.Full);
        Application.SetStackTraceLogType(LogType.Error, StackTraceLogType.Full);
        try {
            OriginalPortCIBuild.Run();
            session.result = "Succeeded";
        } catch (Exception e) {
            session.result = "Failed";
            session.exception = e.ToString();
            throw;
        } finally {
            // Never mask the original exception with an optional reporting error.
            try {
                var report = BuildReport.GetLatestReport();
                if (report && report.summary.platform == BuildTarget.Android &&
                    report.summary.buildStartedAt.ToUniversalTime() >= start.AddSeconds(-1)) {
                    session.errors = report.summary.totalErrors;
                    session.warnings = report.summary.totalWarnings;
                    foreach (var s in report.steps) {
                        var item = new Step { name = s.name, seconds = s.duration.TotalSeconds };
                        foreach (var m in s.messages) {
                            if (item.messages.Count >= 80) break;
                            if (m.type == LogType.Log) continue;
                            var text = m.content ?? "";
                            item.messages.Add(m.type + ": " + text.Substring(0, Math.Min(text.Length, 16000)));
                        }
                        session.steps.Add(item);
                    }
                }
                string dir = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Diagnostics");
                Directory.CreateDirectory(dir);
                File.WriteAllText(Path.Combine(dir, "pc-build-report.json"), JsonUtility.ToJson(session, true));
            } catch (Exception e) { Debug.LogWarning("PC diagnostic capture: " + e.Message); }
        }
    }
}
