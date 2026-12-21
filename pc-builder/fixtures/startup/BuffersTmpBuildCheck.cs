#if UNITY_EDITOR
using System;
using System.Linq;
using NUnit.Framework;
using TMPro;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;

// Only installed on the disposable hosted test copy. Exercise the actual package
// callback that failed on Windows; never build a player or edit the user's TTFs.
internal static class BuffersTmpBuildCheck
{
    private const string Dir = "Assets/Resources/fonts & materials";
    private static readonly string[] Names = { "Anton SDF", "Bangers SDF", "Electronic Highway Sign SDF", "Roboto-Bold SDF" };

    internal static void Run()
    {
        var fonts = AssetDatabase.FindAssets("t:TMP_FontAsset", new[] { Dir })
            .Select(id => AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(AssetDatabase.GUIDToAssetPath(id))).ToArray();
        Assert.AreEqual(10, fonts.Length, "Expected all original TMP font assets");
        foreach (var font in fonts)
            Assert.IsTrue(font.atlasTexture, "Unresolved primary TMP atlas: " + font.name);
        var fixedFonts = Names.Select(name => fonts.Single(f => f.name == name)).ToArray();
        var staticFonts = fonts.Where(f => f.atlasPopulationMode == AtlasPopulationMode.Static)
            .ToDictionary(f => f, f => new[]{f.glyphTable.Count, f.atlasTexture.width});
        Assert.AreEqual(4, staticFonts.Count);
        var materials = AssetDatabase.FindAssets("t:Material", new[] { Dir }).Select(AssetDatabase.GUIDToAssetPath).ToArray();
        int consumers = 0;
        foreach (var font in fixedFonts) {
            var atlas = font.atlasTexture;
            string path = AssetDatabase.GetAssetPath(atlas);
            Assert.AreEqual("Assets/BuffersAndroid/FontAtlases/" + font.name + " Atlas.asset", path);
            Assert.IsTrue(atlas.isReadable && atlas.format == TextureFormat.Alpha8, "Expected writable Alpha8 atlas: " + font.name);
            Assert.IsTrue(font.atlasPopulationMode == AtlasPopulationMode.Dynamic && font.sourceFontFile, "Lost dynamic font source: " + font.name);
            Assert.IsTrue(new SerializedObject(font).FindProperty("m_ClearDynamicDataOnBuild").boolValue, "TMP clearing was disabled: " + font.name);
            var consumersOfFont = materials.Where(mat => AssetDatabase.GetDependencies(mat, false).Contains(path)).ToArray();
            CollectionAssert.Contains(consumersOfFont, AssetDatabase.GetAssetPath(font.material));
            consumers += consumersOfFont.Length;
            // Prove this isn't a dummy reference that only makes width readable.
            Assert.IsTrue(font.TryAddCharacters("A") && font.characterLookupTable.ContainsKey('A') && atlas.width > 0, "Could not rasterize from original TTF: " + font.name);
        }
        Assert.AreEqual(13, consumers, "Expected all original primary and preset materials to reference the restored atlases");
        var processor = (IPreprocessBuildWithReport)Activator.CreateInstance(Type.GetType("TMPro.TMP_PreBuildProcessor, Unity.TextMeshPro.Editor", true));
        processor.OnPreprocessBuild(null); // v3.0.9 scans all project fonts and doesn't use BuildReport.
        foreach (var f in fixedFonts) {
            Assert.IsTrue(f.atlasTexture && f.atlasTexture.width == 0 && f.characterTable.Count == 0, "TMP didn't clear " + f.name);
        }
        foreach (var pair in staticFonts)
            CollectionAssert.AreEqual(pair.Value, new[]{pair.Key.glyphTable.Count, pair.Key.atlasTexture.width});
        Debug.Log("BUFFERS_TMP_PREBUILD_OK: 10 resolved fonts; four original TTFs rasterized, 13 material references, real TMP 3.0.9 preprocessing cleared the dynamic data and preserved the static fonts.");
    }
}
#endif
