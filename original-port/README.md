# Granny Legacy v1.0.3 — original-code Android port

**The port is incomplete. There is no playable original-code APK.** This work is based on the [shipped PC player](https://github.com/bufferclick/captest/releases/tag/v1.0.3), not the Rust prototype. The release has Unity scene data and Windows IL2CPP binaries, but no original C# project. The methods below are restorations from those binaries; the many untouched exported method shells are not working game code.

## Build the diagnostic APK on GitHub Actions (no local Editor needed)

Use **Build original-code Android APK**, not the Rust “Build & Release APK” workflow. It downloads the verified project on the hosted runner, activates Unity 2022.3.62f2 using GameCI, and calls `OriginalPortDiagnostics.BuildDevelopment`. Only a debug-signed APK with the diagnostic application ID, a passing Editor scene check, and both Unity/IL2CPP/native library architectures is uploaded. A successful build still does not mean the game is playable.

A repository administrator can configure [Actions secrets](https://github.com/bufferclick/captest/settings/secrets/actions) for an authorized Unity seat. With the [pinned GameCI CLI](https://github.com/game-ci/cli/blob/v0.1.83/dist/platforms/ubuntu/steps/activate.sh), a Personal account with an available entitlement can use `UNITY_EMAIL` and `UNITY_PASSWORD`; no `.ulf` upload is required for account activation. For serial activation, also set `UNITY_SERIAL`. A runner-valid `UNITY_LICENSE` file (contents) or a reachable floating `UNITY_LICENSING_SERVER` is also supported. Keep all values out of chat, Git and build logs.

[Run 50616776605, attempt 2](https://github.com/bufferclick/captest/actions/runs/50616776605/attempts/2) got past Unity activation. The [real Editor report](https://github.com/bufferclick/captest/actions/runs/50616776605/artifacts/17365016707) found no missing scripts in Menu (1,425 objects), Scene (9,065) or EndScene (347), resolved 55/55 drop children and reported zero import-check issues. `BuildPlayer` then failed; **no APK from that attempt**. The [case audit](https://github.com/bufferclick/captest/actions/runs/50623909605) found three distinct content/GUID pairs whose paths collided: `Run/run.anim`, `Shoot/shoot.anim` and `BackYard/Backyard.asset`.

The APK workflow now separates those pairs **in its disposable copy, before import**. It rejects unexpected asset hashes, GUIDs, case collisions or literal path uses; it keeps the asset filenames, payloads and `.meta` files, and verifies the six GUIDs in the Editor. Do not extract the older project tar directly onto a case-insensitive filesystem, where one member of each pair can be lost. To prepare a local build copy, extract on a case-sensitive volume and run `python3 original-port/ci/portable_paths.py /path/to/PreparedProject` before opening or copying it. The archived input itself is unchanged.

On mobile, open the APK build run in your signed-in GitHub browser. On success, tap **OriginalPort-Diagnostic.apk** under *Artifacts*; no project download is needed. If the prepared input expires, reassemble it first and use its new run ID and tar SHA-256.

## Unity project for Android development

**[Download the prepared Unity project (1.68 GB Actions ZIP)](https://github.com/bufferclick/captest/actions/runs/50615273973/artifacts/17361846210).** It contains the three original scenes and their assets, the installed source overlay, and the CPU-checked native AAR. The [assembly run](https://github.com/bufferclick/captest/actions/runs/50615273973) excluded two Windows executable/native assets from the import tree and retained 11 CLR DLLs for dependency review. The original export was not modified.

After unzipping into a new directory:

```sh
sha256sum -c project.sha256
tar --zstd -xf original-android-development-project.tar.zst
```

The `.tar.zst` SHA-256 is `e1f0ed9b75ca7a7b47d0d10d731a0ae321dcded37d8861738af80082bcbcdf41`. The artifact is scheduled to expire **27 December 2026 10:49 UTC**; the assembly recipe is in Git. Follow [`OPEN-PROJECT.md`](android/OPEN-PROJECT.md) in the package. The first check uses a licensed Unity **2022.3.62f2** Editor with Android Build Support to load the three scenes and check the actual house references. The optional build command targets a *development diagnostic*, not a release. Neither Editor step ran during packaging.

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
- **Still blocking a playable game:** menu/day progression, door and remaining item/puzzle dispatch, AI, missing native/platform code, shader/material compatibility and real Editor/IL2CPP/device validation. The store of recovered declarations is not a completion metric.

Once a development build actually enters the house, aim at a real pickup and run `python3 original-port/device/capture_held.py --serial DEVICE X Y new-evidence-dir` over the authored hand control. It captures before, twice **during** the held contact, and after UP; `sequence.json` records their order. Review the world pickup, hand, audio and inventory; screenshots alone are not an automatic pass. Repeat with a changed/blocked target and physical multi-touch. No original-code device capture is claimed here.
