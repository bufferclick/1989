# 1989 Title Builder — independent game copy

This is a build type of the Android **1989 manager**. It reads an enabled `.roto` at **build time**, adds `RotoSubtitle` as a sibling of the existing title widgets in Unity's `level0`, and signs a **separate application**. It is not a stock importer, a screenshot overlay, an update to Granny, or a general-purpose APK patcher.

| Installed app | Package ID |
| --- | --- |
| Original Mobile 1.3.3 | `com.OmegaMegaGigalIntel.GrannyLegacy` |
| 1989 Title Builder | `app.buffer.n1989.titlebuilder` |
| Exported game, **1989: Subtitle** | `app.buffer.n1989.grannylegacy.custom` |

[Download the tested builder and compare the actual game frames](../checks/results/title-builder/v1/README.md).

## On your phone

1. Install **1989 Title Builder** (not the 26.8 daily-manager candidate). **Do not uninstall the game or the regular manager.** Have at least 1.4 GB free internally for build staging, plus room for the exported file and installed copy.
2. Open **Setup → Build signed game copy**. If the exact original is installed, the builder uses its public APK; otherwise **Choose original APK** in Android Files. The supported input is the [single Mobile 1.3.3 release APK](https://github.com/bufferclick/1989/releases/tag/v1.3.3), SHA-256 `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c`. Split installs, other versions and already modified APKs are not inputs.
3. Tap **Use Legacy-Granny.roto** (the original example is included), or **Choose subtitle .roto**. Check the **Subtitle** line. The first enabled `overlay/menu/subtitle.txt` in the builder's own Library wins. A pack can supply one plain line of 1–32 printable ASCII characters, no `<` or `>`; one final line ending is allowed. No mod-provided code, keys, offsets, arbitrary file replacements or network addresses are accepted.
4. Tap **Build signed APK**, wait for verification, then **Save signed APK** to a new document in Downloads. Open that APK in Android Files and use Android's normal installation confirmation. Launch **1989: Subtitle**, **not** the original game. The copy has its **own** app data and saves.
5. For another line, import a second pack, or change the stack in Library. For no extra line, choose **Use original title**. **Build, save and install again** to update only the copy. Toggling a pack alone does not alter an installed APK. Keeping or removing the exported game never requires uninstalling stock.

Every build produced by the **same installation** of the builder uses its own non-exportable Android Keystore key. The builder verifies the exported package and signature before making it available to save. Clearing the builder's app data, uninstalling it, or moving to another device can lose that key. A different key will **not** update that installed customized copy. Keep the builder if you want to update the copy without losing that copy's data. Never send anyone a signing key.

## What changes

- The exact input file is privately snapshotted, size/SHA-256 and Android package/signer checked. Build outputs are new files. Android still verifies signatures normally. The new application ID and label distinguish it from the original in the launcher and installer.
- `tools/profile.py` and `tools/scene.py` compile an **input-relative** layout recipe from the plain UnityFS directory and the specific menu scene. `Scene.kt` copies the caller's unchanged compressed blocks, reconstructs just the scene's block window, and fills the new label's serialized text field. Original `GrannyText` and `LegacyText` are retained; no code is added to the game. The blank build copies the original scene file verbatim.
- `BuildCopy.kt` packages the updated menu asset and identity resources, preserving stored-entry alignment, and uses Google's `apksig` with a per-installation Android Keystore key. The builder includes the recipe and example pack, **not** the game, its executable code, a publisher certificate's private key or anyone else's saves. The standard manager build does not contain this builder.

## Rebuild from source

JDK 17, Gradle 8.9, Android SDK platform 35 / build-tools 35.0.0, Python 3.11. From the repository root, with your own original Mobile 1.3.3 APK:

```sh
python -m pip install UnityPy==1.25.4 lz4==4.4.5
python 1989/title-build/tools/profile.py /path/to/granny-legacy-v1.3.3.apk \
    1989/title-build/app/src/main/assets/profile.json
gradle -p 1989/android :app:assembleTitlebuilder
```

Sign the resulting **manager** variant with your own ordinary Android development or release key. The phone generates a **different** key for its game copies. The [dedicated workflow](../../.github/workflows/1989-title-builder.yml) uses a disposable manager key, builds the game on Android itself, exports through Files, independently verifies game APKs with the SDK tools, and tests the foreground menus. No stable release tag or website deployment is part of this edition.
