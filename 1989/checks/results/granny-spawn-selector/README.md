# Granny Spawn Selector — separate mod test

The first **585-byte, v1.0** `Granny-Spawn-Selector.roto` contains a manifest and one data file: a list of four room names. It does not contain a game, installer, scripts, observation cameras or signing key. It needs a player that implements the selector slot. **Stable 26.14 does not implement it.** It is not bundled with 26.14 and is not offered as a 26.14 mod on the site.

| Check | What was observed |
| --- | --- |
| [Room identification in the instrumented game trial](trial/README.md) | The slider below Item Preset selected **1 Basement, 2 Living room, 3 Bedroom, 4 Middle floor**. The fourth room is the stair landing. Images and two position readings per stop are available. |
| [First standalone import](https://github.com/bufferclick/1989/actions/runs/51663392755) · [receipt](first-import.json) | A clean Android 14 test host started empty. Android Files imported the separate pack. The player signed the game and Android installed it. All four stops moved independently of Item Preset; the game reached its HUD and Pause. Turning the mod off and re-signing updated the **same** installed game and removed the extra slider. |
| [Four playthroughs with the separate project-built pack](https://github.com/bufferclick/1989/actions/runs/51664204922) · [receipt](standalone.json) | After one sign, the test started the same uninstrumented game four times. It selected **3 → 1 → 4 → 2** independently of Item Preset, continued through Tips, reached the HUD and opened Pause each time. After disabling and re-signing it played again, this time with only the stock Item Preset. |
| Read-back from the installed game | With the mod on, all three edited scene/asset banks matched the observer-free build. With it off, the **entire** Unity bundle matched stock. These measurements came from Android’s installed APK, not a staged build. |

### Public 26.15 player and selector 1.1

The public 26.15 player includes the tested recipe; there is no special selector host or separate test-only build flag. The new standalone v1.1 mod keeps its original bundle UUID and adds the **1-4** library badge. This artwork does not change the game icon. Existing public 26.14 installations still cannot apply either version. The table above describes v1.0, not a production release of v1.1.

**[Download selector 1.1](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.15/Granny-Spawn-Selector.roto)** or visit the [live mod page](https://1989.ro.to/mods/granny-spawn-selector/). **Verified on the ordinary player:** [actual APK, separate mod, and instructions](../mod-studio/v26.15/README.md). [Android run](https://github.com/bufferclick/1989/actions/runs/51676194470): one sign, four plays in the order **3 → 1 → 4 → 2**, then off → sign → update → stock slider and stock bundle. [On/off receipts](../mod-studio/v26.15/selector.json). This is not an update for 26.14 itself.

### Development player with the built-in Mod Menu

The [ordinary candidate at `72596b2`](https://github.com/bufferclick/1989/actions/runs/52125382501/job/161190294162) matched the unmodified title on its first attempt, imported the separate pack, and played **3 → 1 → 4 → 2** through to Pause. All four captions matched their reviewed labels (overlap .991–.996). Disabling the selector, signing and accepting Android’s update removed its rail and the game still played. The full contents and offsets of all **16** logical bundle members matched expectations derived from stock in both installs. The disabled baseline retains the built-in menus and quiet startup; unlike the historical player, it is not byte-identical to the stock game.

An [earlier run](https://github.com/bufferclick/1989/actions/runs/52123930350/job/161185001145) reached Pause at stop 3, then stalled at a dim title on the next cold launch. That was a failure, not a successful title match. The four-stop run completed without a focus-recovery return; one pass does not rule out an intermittent startup stall. Neither run issued an APK.

### Reproduce v1.1 from source

From the repository root, using Python 3.11+ and a new output filename:

```sh
python 1989/spawn-build/test_pack.py
python 1989/spawn-build/build_pack.py 1989roto/Granny-Spawn-Selector.1989project rebuilt.roto
```

[Editable project](../../../../1989roto/Granny-Spawn-Selector.1989project) · [source folder](../../../../1989roto/mods-src/granny-spawn-selector) · [Android import/sign/disable test](../../../spawn-build/import_test.py). The current project compiler and its ordinary `--project` command both build this file. The public 26.14 Windows editor predates this slot. Do not distribute the test game or use a preview to replace an installed stable player.
