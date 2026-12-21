# Recovery handoff for v1.0.3

## Start with the right binary

The sole [release input](https://github.com/bufferclick/captest/releases/tag/v1.0.3) is `granny-legacy-rust-v1.0.3.zip`, SHA-256 `b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99`. This is a Unity **2022.3.62f2 Windows x86-64 IL2CPP player**, not a Unity 4/5 Mono game. The [completed ZIP inventory](https://github.com/bufferclick/captest/actions/runs/50556882145) contains 41 files, no buildable Unity project and no shipped managed `Assembly-CSharp.dll`. Do not import scripts from a different Granny release, substitute a recreation, or pass `GameAssembly.dll` to a C# decompiler as though it contained IL.

## Preserve the unchanged player

From the repository root (Python 3.11+), using a **new** report path and output directory:

```sh
python tools/inspect_pc_archive.py granny-legacy-rust-v1.0.3.zip inventory.json --preserve-player original-pc
```

The scanner verifies the published archive digest before copying. It preserves all files — not just recognized DLLs — then reads back each file and compares its SHA-256 to the ZIP member. The JSON lists original relative paths, sizes, hashes and the formats of the game DLL, native plug-in and metadata. No game is run. No script, material, frame cap, menu listener or scene is changed. Leave out `--preserve-player` for a filename inventory only. The existing `recovery/extract.py --mode code` is for just the three game-code analysis inputs; those alone are **not** a runnable player.

[Verified against the real release](https://github.com/bufferclick/captest/actions/runs/50852016862/job/156951276754): all 41 files matched. The [per-file JSON manifest](https://github.com/bufferclick/captest/actions/runs/50852016862/artifacts/17459748947) is the output, not another APK. `GameAssembly.dll` is a 35,265,024-byte Windows x86-64 PE (`0f71e5b138dd1592d8bf0006a064842d765f0327f46fcb8fbf6f26a90f4dc7de`); the game plug-in is also a Windows x86-64 PE.

What the bytes establish:

- `GameAssembly.dll` holds compiled gameplay; `Granny Legacy_Data/Plugins/x86_64/granny_seed_graph.dll` holds the Windows native plug-in. `global-metadata.dat` describes IL2CPP types and methods; it isn't their editable source. Preserve `UnityPlayer.dll`, the executable and the entire matching data tree with them.
- The [Git tree at the release tag](https://github.com/bufferclick/captest/tree/v1.0.3) contains only `README.md` and `hi.txt`. GitHub's automatic **Source code (zip)** download for that tag isn't the missing developer project either.
- For a **native Android build without recreating gameplay**, obtain the matching authored `Assets/` (including scripts, shaders and `.meta` files), `Packages/`, `ProjectSettings/`, and the plug-in's source or matching Android library. A different source archive can be inspected, but the AssetRipper export and decompiler output below must not be mistaken for those originals.
- If only the Windows release is available, a separate option is to test that **unchanged executable** under a Windows compatibility runtime on Android, with touch mapped outside the game. This is not a native rebuild. Device support, frame times and whether the requested splash changes are possible without editing the player would need to be tested; the [A56 launch profiles and timing procedure](compat/a56/README.md) are available for this experiment. No native build or handset FPS result is claimed here.

## Reproduce the historical recovery work

The `original-*.yml` workflows operate on the original release. They do not call the Rust game's build, tests or release workflow. Linux examples below use a **new** working directory and `repo` pointing to the checkout. Use Python 3.11+ for the digest check.

```sh
gh release download v1.0.3 -R bufferclick/captest -p 'granny-legacy-rust-v1.0.3.zip' -O original.zip
python3 "$repo/original-port/recovery/extract.py" original.zip pc --mode project
# Linux x64 upstream AssetRipper 2.0.0 from its release, not an arbitrary `arc` fork:
gh release download 2.0.0 -R AssetRipper/AssetRipper -p 'AssetRipper_linux_x64.tar.xz' -O ripper.tar.xz
echo '6f5d4352d36795b944243eb3ec790ec37dbca6d6756e52605bc8616e042d384e  ripper.tar.xz' | sha256sum -c -
mkdir ripper && tar -xJf ripper.tar.xz -C ripper
"$repo/original-port/project/export.sh" "$(find ripper -name AssetRipper.GUI.Free -type f -print -quit)" pc fresh-export
```

1. **Scenes and assets:** the script launches the upstream loopback-only UI with `--headless`, posts `Path` to `/LoadFolder` then `/Export/UnityProject`, and verifies the written scenes and version. Keep original `.meta` files and the companion `.resource` / `.resS` streams. `export-report.json` counts what was actually written. The [upstream routes](https://github.com/AssetRipper/AssetRipper/blob/2.0.0/Source/AssetRipper.GUI.Web/WebApplicationLauncher.cs) and [command handlers](https://github.com/AssetRipper/AssetRipper/blob/2.0.0/Source/AssetRipper.GUI.Web/Pages/Commands.cs) are the interface used here. The default [IL2CPP script level](https://github.com/AssetRipper/AssetRipper/blob/2.0.0/Source/AssetRipper.Import/Configuration/ScriptContentLevel.cs) produces empty methods. Default [shader export mode is Dummy](https://github.com/AssetRipper/AssetRipper/blob/2.0.0/Source/AssetRipper.Export/Configuration/ExportSettings.cs); a `.shader` extension is not proof of a recovered mobile shader.
2. **Type and method map:** use [Il2CppDumper v6.7.46](https://github.com/Perfare/Il2CppDumper/tree/v6.7.46) on `pc/GameAssembly.dll` and `pc/Granny Legacy_Data/il2cpp_data/Metadata/global-metadata.dat`. `dump.cs` carries types, offsets and declarations. `script.json` carries native address labels. `DummyDll/` is useful for field schemas, **not gameplay**. Exact config, Ghidra binary digest and invocations: [original-code.yml](../.github/workflows/original-code.yml).
3. **Actual native instructions:** `recovery/plan.py` joins types to assemblies by `TypeDefIndex`, includes nested coroutine classes and generic instantiations, and groups shared RVAs without losing their declarations. It does not choose five functions per class. `pefile` supplies executable sections, plug-in export names and unwind entries; Capstone supplies direct call labels. A window ending at the next registered address is an **analysis bound**, not proof of an exact C# method length. `RecoverAssembly.java` disassembles and decompiles each distinct entry with [Ghidra](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_11.4.2_build). `coverage_report.py` cross-checks every emitted body against a per-RVA ledger. `input_operands.py` resolves the actual time/input APIs, float constant and generic method references for the inventory work.
4. **Original controls:** `hud/export_hud.py` loads `level1` with [UnityPy](https://github.com/K0lb3/UnityPy), using type trees generated from *this binary's* dummy assemblies. Follow `Button.m_TargetGraphic` → `Image.m_Sprite` or the actual TMP child, including file ID **and** path ID. Export the sprite subrect, not an entire atlas chosen by name. `audit.py` checks assigned graphics, PNG dimensions and hashes. `banks.py` separately searches all shipped serialized image banks. `[null]`, a text target and a failed reference are three different outcomes. [Visual catalog](reference/hud/Controls.md).
5. **Runnable restoration:** the editable scripts go back into the AssetRipper project with their existing GUIDs. `unity/apply.py` refuses a different export or hand-modified input. `leaves/restore.py` lifts only fully recognized typed machine bodies through `ret`; unknown instructions, widths, arguments or field offsets are **not** guessed. Separate byte evidence and unapplied candidates are recorded. `native/emit.py` takes actual C bodies from the original plug-in decompilation and supplies the managed-call ABI at the boundary. It doesn't generate behavior from test tables. `native/cases.py` compares with the original Windows DLL. See the main [status and downloads](README.md) for limits.

### Lossless fallback for any original serialized object

Do not infer completeness from the count of PNG/OGG files. The [object index](https://github.com/bufferclick/captest/actions/runs/50611833885/artifacts/17359284933) records each original byte range. For example, after extracting that index ZIP into `index/`:

```sh
python3 "$repo/original-port/assets/raw_object.py" original.zip index sharedassets1.assets 2190 PushHand.sprite
```

This verifies the ZIP and recovers the original serialized **Sprite object**. It is not a PNG: its texture pointer still needs the texture bank and any external stream. The workflow tested this command on the actual `PushHand` record. Use the HUD pack when you want the decoded sprite pixels.

### Inspect a method or put the pieces together

```sh
python3 "$repo/original-port/recovery/method.py" PickRay.ResolveInteraction
python3 "$repo/original-port/recovery/method.py" 0x393960 --json    # ItemSpawn.Update
```

The lookup returns all known declarations sharing the address, the recovered C and any resolved operands. `reference/native/player-operands.json.gz` annotates 2,321 distinct method windows. That is **not** a count of translated or tested methods.

To reproduce the combined project locally, use the three successful runs below in an empty directory. Downloading requires access to the repository. If an artifact has expired, reproduce its source workflow first; don't substitute an overlay or DLL from a different game version.

```sh
gh run download 50610106475 -R bufferclick/captest -n original-project-data-not-a-game-build -D original
gh run download 50614752331 -R bufferclick/captest -n partial-original-unity-source-overlay -D overlay
gh run download 50614752289 -R bufferclick/captest -n partial-original-plugin-cpu-checked -D native
tar --zstd -xf original/original-project-data.tar.zst -C original
python3 "$repo/original-port/android/prepare.py" original/ExportedProject overlay native PreparedProject
```

`prepare.py` won't overwrite a project. It verifies the source overlay, original scene and drop prefab, the two ELF architectures, AAR members, export manifests, and matching CPU comparison reports. It copies the original export, omitting native Windows DLLs and EXEs from `Assets`. It never installs an Editor or handles license credentials. The next steps, on a machine with the licensed matching Editor, are in [`OPEN-PROJECT.md`](android/OPEN-PROJECT.md).

For source-only checks without Unity, `python3 original-port/unity/tests/run.py` requires Python 3.11+, a .NET 8 SDK and a C compiler. It uses the restored component code and native library with controlled engine calls. The original-vs-Android CPU comparisons run separately in [`original-native-android.yml`](../.github/workflows/original-native-android.yml); their oracle is the original Windows DLL, not the Linux fixture. Neither job validates Android rendering, a playable menu, or a digitizer.

## Other tools: when they help and when they don't

| Question or failure | Tool / method | Useful result, and limit |
|---|---|---|
| Does a *different input* actually contain managed method bodies? | [dnSpyEx](https://github.com/dnSpyEx/dnSpy), [ILSpy / ilspycmd](https://github.com/icsharpcode/ILSpy) | Inspect IL bodies first; `ilspycmd -p -o output Managed/Assembly-CSharp.dll` only makes sense for a real managed input. dnSpyEx uses the ILSpy decompiler engine; it isn't an independent native decompiler. Viewing a generated dummy DLL in either tool cannot recover the missing code. |
| Need a second reading of an IL2CPP method's control flow? | [Cpp2IL pre-release.21](https://github.com/SamboyCoding/Cpp2IL/tree/2022.1.0-pre-release.21), [ISIL output](https://github.com/SamboyCoding/Cpp2IL/blob/2022.1.0-pre-release.21/Cpp2IL.Core/OutputFormats/IsilDumpOutputFormat.cs) | Check `--list-processors` and `--list-output-formats` for that version; `--game-path=pc --output-as=isil --output-to=isil-out` requests a diagnostic representation, not a rebuilt game. In that release even the format named [`dll_il_recovery`](https://github.com/SamboyCoding/Cpp2IL/blob/2022.1.0-pre-release.21/Cpp2IL.Core/OutputFormats/AsmResolverDllOutputFormatIlRecovery.cs) emits `ldnull; throw` for managed bodies. Don't count that as recovery. |
| Need to check types without a decompiler UI? | [Mono.Cecil](https://github.com/jbevain/cecil), [dnfile](https://github.com/malwarefrank/dnfile) | Inspect metadata, P/Invoke signatures and real IL in a managed DLL. No IL magically appears in Windows native code. |
| Sprite/audio/mesh looks missing from a bulk export | [AssetStudioMod CLI](https://github.com/aelurum/AssetStudioMod/tree/AssetStudioMod/AssetStudioCLI), [UABEA](https://github.com/nesrak1/UABEA), [AssetsTools.NET](https://github.com/nesrak1/AssetsTools.NET) | Batch-export one original object as a cross-check, or inspect its serialized fields and external-file map. Keep its source ID and stream range. A successful bulk command alone isn't an asset completeness check. |
| Audio bank or video fails to play on Android | [vgmstream](https://github.com/vgmstream/vgmstream), [FFmpeg / ffprobe](https://github.com/FFmpeg/FFmpeg) | Inspect the actual referenced stream/codec; decode a correctly bounded audio bank or transcode a supported video in a separate staging area. Preserve the original assets, rates, channels, clip lengths and scene references. Do not treat every `.resS` as one sound file. |
| Native values or plug-in ABI look suspicious | Ghidra listing + numeric operand cross-check; Windows DLL oracle; Android NDK `llvm-readelf` / `llvm-nm`; Android emulator | Verify `int32`/float widths, by-value structs, exported symbol names and data constants. Cross-compile real recovered logic to ELF and execute it; renaming a PE `.dll` to `.so` does not work. Passing a decision test is not passing a scene. |
| Is Unity firing on release? | [uGUI input module source](https://github.com/Unity-Technologies/uGUI/blob/main/com.unity.ugui/Runtime/UGUI/EventSystem/InputModules/StandaloneInputModule.cs), serialized EventSystem, on-device runtime observation | Check the actual `IPointerDownHandler` path, original target/ready checks and post-release inventory state. Count a hand changing while the contact is held, not a highlight or click sound. |

The archive has ordinary readable metadata and assets. There's no benefit to blind binary carving, using a legacy Unity 4 extractor first, or trying every tool in succession. For engine/online dependencies, use the correct supported Android packages and normal integration; the recovery target here is the game's authored logic and data, not modified service authentication or a reimplementation of Unity.
