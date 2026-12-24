# Granny Spawn Selector — separate mod test

The **585-byte** `Granny-Spawn-Selector.roto` contains a manifest and one data file: a list of four room names. It does not contain a game, installer, scripts, observation cameras or signing key. It needs a player that implements the selector slot. **Stable 26.14 does not implement it.** It is not bundled with 26.14 and is not offered as a 26.14 mod on the site.

| Check | What was observed |
| --- | --- |
| [Room identification in the instrumented game trial](trial/README.md) | The slider below Item Preset selected **1 Basement, 2 Living room, 3 Bedroom, 4 Middle floor**. The fourth room is the stair landing. Images and two position readings per stop are available. |
| [First standalone import](https://github.com/bufferclick/1989/actions/runs/51663392755) · [receipt](first-import.json) | A clean Android 14 test host started empty. Android Files imported the separate pack. The player signed the game and Android installed it. All four stops moved independently of Item Preset; the game reached its HUD and Pause. Turning the mod off and re-signing updated the **same** installed game and removed the extra slider. |
| [Four playthroughs with the separate project-built pack](https://github.com/bufferclick/1989/actions/runs/51664204922) · [receipt](standalone.json) | After one sign, the test started the same uninstrumented game four times. It selected **3 → 1 → 4 → 2** independently of Item Preset, continued through Tips, reached the HUD and opened Pause each time. After disabling and re-signing it played again, this time with only the stock Item Preset. |
| Read-back from the installed game | With the mod on, all three edited scene/asset banks matched the observer-free build. With it off, the **entire** Unity bundle matched stock. These measurements came from Android’s installed APK, not a staged build. |

### Reproduce from source

From the repository root, using Python 3.11+ and a new output filename:

```sh
python 1989/spawn-build/test_pack.py
python 1989/spawn-build/build_pack.py 1989roto/Granny-Spawn-Selector.1989project rebuilt.roto
```

[Editable project](../../../../1989roto/Granny-Spawn-Selector.1989project) · [source folder](../../../../1989roto/mods-src/granny-spawn-selector) · [Android import/sign/disable test](../../../spawn-build/import_test.py). The test project compiler uses the ordinary `.roto` format and bundle UUID. The public 26.14 Windows editor correctly rejects the test-only slot. Do not distribute the test game or use a preview to replace an installed stable player.
