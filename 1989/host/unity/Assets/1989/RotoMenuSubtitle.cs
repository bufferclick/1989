using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace Buffer.Roto
{
    // Attach to a dedicated uGUI Text in the real menu scene, not the title or an overlay window.
    [DisallowMultipleComponent, RequireComponent(typeof(Text))]
    public sealed class RotoMenuSubtitle : MonoBehaviour
    {
        Text label;
        string authored;
        bool authoredRichText;

        void Awake()
        {
            label = GetComponent<Text>();
            authored = label.text;
            authoredRichText = label.supportRichText;
        }
        void OnEnable() { Refresh(); }
        void OnDisable() { Restore(); }
        void OnApplicationPause(bool paused)
        {
            if (!isActiveAndEnabled) return;
            if (paused) Restore(); else Refresh();
        }
        public void Refresh()
        {
            Restore();
#if UNITY_ANDROID && !UNITY_EDITOR
            if (isActiveAndEnabled) StartCoroutine(Apply());
#endif
        }
        void Restore()
        {
            StopAllCoroutines();
            if (label == null) return;
            label.text = authored;
            label.supportRichText = authoredRichText;
        }
#if UNITY_ANDROID && !UNITY_EDITOR
        // Never keep an Activity, launch token or resource after the menu is disabled.
        const string Bridge = "app.buffer.roto.RotoSubtitle";
        static bool TryRead(out string id, out string value)
        {
            id = value = null;
            try
            {
                using (var unity = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (var activity = unity.GetStatic<AndroidJavaObject>("currentActivity"))
                using (var reader = new AndroidJavaClass(Bridge))
                {
                    id = reader.CallStatic<string>("launchId", activity);
                    if (id != null) value = reader.CallStatic<string>("read", activity, id);
                }
            }
            catch (AndroidJavaException) { return false; }
            return !string.IsNullOrEmpty(value);
        }
        static void Confirm(string id)
        {
            try
            {
                using (var unity = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (var activity = unity.GetStatic<AndroidJavaObject>("currentActivity"))
                using (var reader = new AndroidJavaClass(Bridge))
                    reader.CallStatic<bool>("confirm", activity, id);
            }
            catch (AndroidJavaException) { /* Manager removed, or the launch expired. */ }
        }
        IEnumerator Apply()
        {
            yield return null; // allow a newly delivered launcher Intent to become current
            string id, value;
            if (!TryRead(out id, out value)) yield break;
            label.supportRichText = false;
            label.text = value;
            yield return new WaitForEndOfFrame();
            if (isActiveAndEnabled && label.isActiveAndEnabled && label.canvas != null && label.canvas.isActiveAndEnabled
                && label.text == value && !label.canvasRenderer.cull && label.canvasRenderer.GetInheritedAlpha() > 0
                && label.cachedTextGenerator.characterCountVisible > 0)
                Confirm(id); // a host acknowledgement is still not independent visual proof
        }
#endif
    }
}
