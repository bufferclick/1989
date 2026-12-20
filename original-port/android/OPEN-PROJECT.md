# Granny Legacy v1.0.3 — Android development project

**This is project input, not a playable game or an APK.** The `Assets` folder contains the exported original scenes, assets and partially restored game scripts. `Assets/Plugins/Android/partial-original-decisions.aar` contains the recovered subset of the native plug-in. Do not copy in the Windows version of the plug-in or install one of the Rust prototype APKs as a test of this project.

`PortPreparation.json` records the scene and drop-prefab hashes, the C# type-check results *before Editor import*, both native ELF hashes, CPU comparison counts, excluded Windows binaries and the verified managed imports that still lack an Android implementation. CLR DLLs retained from the export still need Android dependency review. The desktop shaders and stripped vendor/engine packages are not certified for mobile rendering.

## First real Editor check

Extract the entire `PreparedProject/` folder into a new location. Use **Unity 2022.3.62f2** with Android Build Support, SDK/NDK tools and OpenJDK installed, on a machine where the Editor is already licensed. Do not send anyone your license or credentials. Do not upgrade or re-export over the only copy.

```sh
project="/absolute/path/to/PreparedProject"
editor="/absolute/path/to/Unity"  # the Unity Editor executable (Unity.exe on Windows)
"$editor" -batchmode -nographics -quit -projectPath "$project" -buildTarget Android \
  -executeMethod OriginalPortDiagnostics.CheckImport -logFile "$project/editor-check.log"
```

The check opens **Menu, Scene, EndScene** without saving, inventories missing scripts (including inactive objects), and checks the gameplay ray, inventory, HUD and 55 drop-prefab references using Unity's serializer. Look for `Diagnostics/editor-import.json` and `ORIGINAL_PORT_IMPORT_OK` **and** a zero process exit. If compilation/package import fails before the method runs, use the first diagnostic in `editor-check.log`; a missing report is not a pass. A resolved MonoBehaviour can still contain unimplemented methods.

## Optional development build — not a release

On a **disposable copy**, use the same command with `OriginalPortDiagnostics.BuildDevelopment` instead of `CheckImport`. This first runs the import checks, then requests an IL2CPP ARM64/x86_64 development build (min API 24) under a separate application ID, with the shipped scene order and a local debug signer. Output on success: `Diagnostics/OriginalPort-Diagnostic.apk`. It does not add a substitute menu, spawn a fake item, or skip the remaining game logic. No APK is included, and neither Editor step has been verified by the packaging workflow.

Completion still requires restoration of the title/day/AI loops, remaining interaction and puzzle branches, the rest of the platform/native dependencies, and actual Android playtesting. In the real house, capture the screen before DOWN, while still holding the original hand button **after the world item disappears and its hand object equips**, and after UP. Check for duplicate sounds/drops/actions and repeat with movement and look fingers held. A successful import, successful APK assembly, or a host fixture does not prove that behavior on a device.
