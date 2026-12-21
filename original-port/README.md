# Granny Legacy v1.0.3 — original-code Android port

**The port is incomplete. A [verified PC-built Android diagnostic](https://github.com/bufferclick/captest/releases/tag/android-diagnostic-pc-20261220T210038Z-7dcda185) exists; its first handset test reported credits then black, not a playable menu.** This work is based on the [shipped PC player](https://github.com/bufferclick/captest/releases/tag/v1.0.3), not the Rust prototype. The release has Unity scene data and Windows IL2CPP binaries, but no original C# project. The methods below are restorations from those binaries; the many untouched exported method shells are not working game code.

## Build on your Windows PC

Use [**buffers mobile port builder**](../pc-builder/README.md) for a native Windows GUI, persistent local Unity cache, shareable linker diagnostics and automatic upload of a verified APK to a GitHub prerelease. It downloads a Windows-safe copy; no PAT or Electron is required.

The **1.0.3 Windows build** is the published diagnostic. The earlier [hosted player build](https://github.com/bufferclick/captest/actions/runs/50639009487/job/156254706119) stopped in the linker, not at the same failure as the latest PC run. See the [Windows build history](../pc-builder/README.md#what-failed-previously) for the intervening linker, Gradle and lock fixes.

The **1.1.1 Windows attempt** reused the project and passed the scene, logo and launcher checks, but stopped in TextMesh Pro's player preprocessor. [Four dynamic font textures were missing](https://github.com/bufferclick/captest/actions/runs/50825892556/job/156860228106); no updated APK was produced. [Builder 1.1.2 restores those atlases in the same workspace](../pc-builder/README.md#retry-using-the-existing-windows-workspace), keeping the source fonts and `Library/Bee`.

The [1.1.2 Unity test](https://github.com/bufferclick/captest/actions/runs/50826687282/job/156870876323) resolved all ten font atlases, rasterized from the four restored dynamic fonts and passed the actual TMP player preprocessor. It also exercised the original Play button through house activation: the player camera drew the bedroom, the bed camera and fade were off, the baked navigation loaded and the original mobile joystick received the hit. Its [two camera renders](https://github.com/bufferclick/captest/actions/runs/50826687282/artifacts/17452170637) are from the Editor, not an installed Android APK. The manual hosted player workflow below is separate and does not install the PC builder's startup update.

## Build the diagnostic APK on GitHub Actions (no local Editor needed)

**The earlier [Unity player build](https://github.com/bufferclick/captest/actions/runs/50624320664/job/156208754702) failed. No APK or Unity `Library` was saved from it.** Its Editor checks passed for Menu (1,425 objects), Scene (9,065) and EndScene (347), with zero missing scripts and all 55 drop children. The failure occurred later: Unity reported 11 compute shaders “not imported correctly.” The [archived log and input audit](https://github.com/bufferclick/captest/actions/runs/50637476055/job/156249892299) shows the first unsupported-platform assertion during compute shader stripping. These were serialized Windows shader objects, not importable source for Android.

The [shader repair check](https://github.com/bufferclick/captest/actions/runs/50638435882/job/156252865304) passed on the exact saved project, **without Unity, IL2CPP or Gradle**. It checked 11 shader GUIDs, 11 serialized references and 47 compute kernel names; DXC independently compiled all 47 entry points to Vulkan SPIR-V. This checks the replacement inputs, not Unity's Android player pipeline, rendering or gameplay.

**Builds are manual only.** Use **Build original-code Android APK**, not the Rust “Build & Release APK” workflow. Do not re-run the failed historical job; it uses the old commit. A new manual dispatch on this branch applies the path, shader, managed plug-in and Android settings repairs below before opening Unity. The default stops before Unity if there is no matching `Library` cache. Only enable **Allow a full Unity import/build** if you actually want to pay the cost of a cold build. On future completed Editor attempts the workflow tries to save `Library` even if `BuildPlayer` fails. Caches can expire or be evicted, and Unity can recompile changed inputs; a cache is not a resumable APK.

A repository administrator can configure [Actions secrets](https://github.com/bufferclick/captest/settings/secrets/actions) for an authorized Unity seat. With the [pinned GameCI CLI](https://github.com/game-ci/cli/blob/v0.1.83/dist/platforms/ubuntu/steps/activate.sh), a Personal account with an available entitlement can use `UNITY_EMAIL` and `UNITY_PASSWORD`; no `.ulf` upload is required for account activation. For serial activation, also set `UNITY_SERIAL`. A runner-valid `UNITY_LICENSE` file (contents) or a reachable floating `UNITY_LICENSING_SERVER` is also supported. Keep all values out of chat, Git and build logs.

On a successful build, open the run on your phone and tap **OriginalPort-Diagnostic.apk** under *Artifacts*. Upload requires the debug signature, diagnostic package ID, scene report and both Unity/IL2CPP/native library architectures to pass verification. A signed APK still isn't evidence of a playable game.

## Apply the repairs without Unity (optional local copy)

You do not need a PC for the GitHub fix. If working locally, keep the verified tar unchanged. Extract **onto a case-sensitive volume**: the [case audit](https://github.com/bufferclick/captest/actions/runs/50623909605) found three pairs of different assets that would overwrite one another (`Run/run.anim`, `Shoot/shoot.anim`, `BackYard/Backyard.asset`). Run these from this checkout using Python 3.10+ on a disposable, closed project copy:

```sh
# For a newly extracted copy only, before opening it or copying it to Windows:
python3 original-port/ci/portable_paths.py /path/to/PreparedProject
# If using an already case-repaired copy, start here. Do not delete Library.
python3 original-port/shaders/repair_compute.py /path/to/PreparedProject
python3 original-port/shaders/repair_compute.py --verify /path/to/PreparedProject
# Correct the ten hash-pinned IL-only plug-in headers; do not replace any caches:
python3 pc-builder/linker_inputs.py /path/to/PreparedProject
# Fix a nonpositive launcher versionCode and the exported default cursor importer:
python3 pc-builder/android_settings.py /path/to/PreparedProject
```

The second repair validates the original 11 `.asset` hashes, GUIDs, class/local file IDs and kernel sets before installing real `.compute` sources with `ComputeShaderImporter`. Serialized references keep each GUID and file ID `7200000`, using the imported-source reference type. The shader code and transitive HLSL headers come from [Unity Post Processing 3.4.0 at a fixed revision](https://github.com/Unity-Technologies/Graphics/tree/54427d2529ad1a9e8f31c693d751c6371f914e40/com.unity.postprocessing). The export has no fixed package version; 3.4.0 matches the kernel set, including the `_Float4` MSVO variants absent from 3.2.2. The [manifest](shaders/manifest.json) pins the inputs and upstream bytes; only package-absolute includes are relocated in the installed sources. The [upstream license](shaders/upstream/LICENSE.md) and in-file notices are retained. The repair adds no runtime assembly, leaves upstream renderer guards intact, and does not turn off post-processing or change the project-wide graphics tiers.

## Unity project for Android development

**[Download the prepared Unity project (1.68 GB Actions ZIP)](https://github.com/bufferclick/captest/actions/runs/50615273973/artifacts/17361846210).** It contains the three original scenes and their assets, the installed source overlay, and the CPU-checked native AAR. The [assembly run](https://github.com/bufferclick/captest/actions/runs/50615273973) excluded two Windows executable/native assets from the import tree and retained 11 CLR DLLs for dependency review. The original export was not modified.

After unzipping into a **new case-sensitive directory**:

```sh
sha256sum -c project.sha256
tar --zstd -xf original-android-development-project.tar.zst
```

The `.tar.zst` SHA-256 is `e1f0ed9b75ca7a7b47d0d10d731a0ae321dcded37d8861738af80082bcbcdf41`. The artifact is scheduled to expire **27 December 2026 10:49 UTC**; the assembly recipe is in Git. Apply [the repairs](#apply-the-repairs-without-unity-optional-local-copy) **before** following the older [`OPEN-PROJECT.md`](android/OPEN-PROJECT.md) in the package. The first check uses a licensed Unity **2022.3.62f2** Editor with Android Build Support to load the three scenes and check the actual house references. The optional build command targets a *development diagnostic*, not a release. Neither Editor step ran during packaging.

| Component download | What was checked |
|---|---|
| [Pristine Unity export](https://github.com/bufferclick/captest/actions/runs/50610106475/artifacts/17358654907) | Menu, Scene and EndScene; 355 exported C# files, 1,022 PNGs, 426 OGGs, 301 animation clips and 45 prefabs. [Manifest](reference/project/export-report.json). Exporting a shader does not establish that it renders correctly on Android. |
| [Source overlay](https://github.com/bufferclick/captest/actions/runs/50614752331/artifacts/17361915908) | **114 added/changed scripts**, reinstalled against the pristine script tree without replacing original `.meta` files. This includes 233 native import bindings, **not 233 implementations**. [Roslyn type check](reference/project/csharp-diagnostics.json): zero errors in pristine and patched scripts against retained API declarations with Android defines; not a Unity import. |
| [Android native library (AAR)](https://github.com/bufferclick/captest/actions/runs/50614752289/artifacts/17360908588) | **23 exports** for arm64-v8a and x86_64. Each architecture matched the Windows DLL on 1,836 base, 7,371 ray and 255 drop-spawn cases. These ran as static NDK CPU probes (ARM64 QEMU-user, x86_64 native), **not** under the Android dynamic loader. 213 more verified managed entry-point names have no implementation in this library. |

[Reproduce the assembly or look up a game method](RECOVERY.md). The complete [native decompilation](https://github.com/bufferclick/captest/actions/runs/50610752823/artifacts/17359788382) covers 2,326 mapped game/vendor entries (2,044 with decompiler warnings). The separate PC plug-in has 286 export names, including aliases. Pseudocode is not an executable port.

## What happens on touch-down

`OthersActionButton` (8226) and `DoorActionButton` (8469) both have the shipped **PushHand** sprite. The [scene link report](reference/project/scene-links.json) distinguishes the pickup **button** from `OthersHighlight`, the separate prompt image. All 23 gameplay buttons have assigned target graphics (17 images, six TMP labels), but **none has a persistent onClick listener** in the PC scene. Delivering an empty event earlier would not pick up an item.

- A primary DOWN feeds the correct ray's one-shot `InteractionPress`. The original 0.12 s buffer is an **expiry for the same, temporarily unready target**, not a delay before a valid pickup. `HandleButtonClick1` is drop, not pickup. Release does not invoke a second click.
- The compiled `PickRay.Update` subset shares one resolved hit per frame with `DoorRay`, checks obstruction and pickup bounds, reads the seed from the collider or owning body, displays the authored item label, replaces the held item and destroys the correct seed owner. This covers the seeded pickup path, **not** the whole puzzle/weapon switch or `DoorRay.Update`.
- `Inventory.DropLogic` uses the original inventory definition and its drop pose. `ItemSpawn.Update` uses the native slot selector, activates the referenced child of `Item.prefab`, applies the native impulse, detaches the child and destroys the wrapper. The [prefab audit](reference/project/drop-prefab.json) found all **55** originally inactive children, each with its Rigidbody. For example, `MasterKey` is slot 16 → `mas` → `ExitKey`; the safe key is slot 27 → `safe` → `SafeKey`. The safe-key resting physics and other downstream item scripts still need work.
- Movement and look feed the restored `MobileFPS`; the original crouch/stand animations and clearance gates run from the two authored buttons. The Android adapter exposes the required disabled/zero-scale parent groups and preserves the original graphics. It does not fill in unimplemented context actions.

[Compiled host tests](https://github.com/bufferclick/captest/actions/runs/50614752268) exercised the ray → hand → world-drop path on controlled physics results. The hand changed **before UP**; it did not equip, drop or play its pickup clip again during 20 held frames or on release. The controller fixture exercised concurrent movement/look and action-finger exclusion. Neither fixture booted the Unity house or measured handset latency.

## Art and remaining acceptance work

- [Original HUD catalog](reference/hud/Controls.md) · [download original UI images](https://github.com/bufferclick/captest/actions/runs/50611833885/artifacts/17359618697) · [search of 1,237 shipped image records](reference/hud/art-search.json). No generated or substitute control art.
- [Raw asset index](https://github.com/bufferclick/captest/actions/runs/50611833885/artifacts/17359284933): 42,447 serialized objects in 11 banks, plus hashes for nine external streams. [Index summary](reference/asset-index/summary.json).
- **Still blocking a complete game:** menu options and later-day progression, door and remaining item/puzzle logic, AI, missing native/platform code, shader/material compatibility on Android and a device playthrough. A first-day startup check does not cover these. The store of recovered declarations is not a completion metric.

Once a development build actually enters the house, aim at a real pickup and run `python3 original-port/device/capture_held.py --serial DEVICE X Y new-evidence-dir` over the authored hand control. It captures before, twice **during** the held contact, and after UP; `sequence.json` records their order. Review the world pickup, hand, audio and inventory; screenshots alone are not an automatic pass. Repeat with a changed/blocked target and physical multi-touch. No original-code device capture is claimed here.
