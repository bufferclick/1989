// View/sensitivity subset only; frame pacing and model quality remain to be recovered.
using System;
using UnityEngine;
using UnityEngine.SceneManagement;

internal static class PlayerViewSettings
{
	public const float DefaultSensitivity = 1f;

	public const float MaximumSetting = 8f;

	public const int MinimumFov = 60;

	public const int MaximumFov = 95;

	private const float MinimumModelQuality = 0.5f;

	private const float MaximumModelQuality = 2f;

	private const string ModelQualityKey = "ModelQualityScale";

	private static int modelQualityLevel;

	private static float qualityLevelLodBias;

	private const string SensitivityKey = "sensitivity";

	private static float ModelQuality => 0f;

	// 0x3e3e60: degrees override the older 0..7 preset.
	public static int FieldOfView => Mathf.Clamp(PlayerPrefs.GetInt("FOVDegrees",
		MinimumFov + 5 * Mathf.Clamp(PlayerPrefs.GetInt("FOV", 1), 0, 7)), MinimumFov, MaximumFov);

	public static float Sensitivity => NormalizeSensitivity(PlayerPrefs.GetFloat(SensitivityKey, DefaultSensitivity)); // 0x3e4260

	// 0x3e3f80 / 0x3e40f0: original multicast add/remove.
	internal static event Action<float> SensitivityChanged;

	private static float NormalizeModelQuality(float value)
	{
		return 0f;
	}

	internal static void SetTextureQualityLevel(int level)
	{
	}

	private static void ApplyModelQuality()
	{
	}

	internal static void SetSensitivity(float value) // 0x3e4380
	{
		value = NormalizeSensitivity(value);
		PlayerPrefs.SetFloat(SensitivityKey, value);
		SensitivityChanged?.Invoke(value);
	}

	internal static float NormalizeSensitivity(float value) // 0x3e4470
	{
		if (float.IsNaN(value)) return DefaultSensitivity;
		return Mathf.Round(Mathf.Clamp(value, 0f, MaximumSetting) * 1000f) / 1000f;
	}

	[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
	private static void RegisterFramePacing()
	{
	}

	public static void ApplyFramePacing(bool vSync)
	{
	}

	private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
	{
	}
}
