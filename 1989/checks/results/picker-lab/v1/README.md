# Two tested APKs · one player-authored puzzle and subtitle

[**Download both tested APKs and Lantern-Shift.roto**](https://github.com/bufferclick/1989/actions/runs/51326856089/artifacts/17660172032) · [authored data and instructions](../../../../picker-lab/README.md) · [30 alternative routes](../../../mod-routes.md). Use the two separately named apps; **neither replaces Granny or the regular manager**. No game APK is included.

**Result: playable positive control, not a stock mod.** [First screen](off.png): the *Lantern Room* test game used **Hall → Cellar → Loft**, no subtitle. [After choosing the file](on.png): **Legacy: Granny** below its own title and a different working combination, **Loft → Hall → Cellar**. [After disabling](off-again.png): the prior URI couldn't be read; the built-in puzzle and unadorned title returned. The correct sequence actually opened the door in **all three** states, and the wrong first room kept it closed. The separate [stock test](../../mobile-1.3.3/file-desk/README.md) must be judged on its own game frames.

**How it was tested.** File Desk compiled the **same Kotlin pack validator and stack** as 1989. It imported the deterministic 729-byte ROTO 1 archive in Android Files, then offered just its winning `overlay/menu/lantern.json`, not its whole library. Lantern Room knows only its own JSON schema and Android's standard `ACTION_OPEN_DOCUMENT`; it does not call a 1989 API, request an overlay or hard-code “Legacy: Granny”. The [manager counter](offered.png) showed **3 read opens** after reading and cold reopening/invalid-card testing. This count includes any reads of that offer; it isn't a receipt that the game rendered anything. Independent UI assertions and foreground screenshots establish the control result.

**Negative and replacement tests:** a non-pack was refused; an invalid card did not overwrite the previous choice; the legitimate persistable grant worked across a cold start; after disabling, even a newly offered replacement could **not** be opened via the retired URI. Choosing that *different* pack explicitly produced **Midnight Bell** and **Cellar → Loft → Hall**. Forgetting the card restored the default. Data was supplied through actual Files, never embedded in either app. The test did not install stock Granny or the daily manager.

| File tested on API 34 | Bytes | SHA-256 |
|---|---:|---|
| `1989-File-Desk.apk` | 2,082,022 | `18e33de9fc532931bc1561e1f35db08eee6b0851232d46f9d89da2d83eb6a034` |
| `Lantern-Room.apk` | 25,157 | `f40e1dad18528ca004fb8ea6cf7989fcadded49f49e332bc8a3c1d78adad038c` |
| `Lantern-Shift.roto` | 729 | `cf6b38dc61914ea0b1914c6f82b3c2b9bb37773666fe97da2953b346adebe7e9` |

Packages: `app.buffer.n1989.fileslab` and `app.buffer.lanternroom`, each v1.0/code 1, min SDK 28. No requested Android permissions. Their one-build lab certificate is recorded in [device.json](device.json). Not a stable manager upgrade. [CI run](https://github.com/bufferclick/1989/actions/runs/51326856089) · [artifact provenance](provenance.json) · [tested source](https://github.com/bufferclick/1989/tree/d120c3f1e2ef39212c29636071f751533df0dbcd/1989/picker-lab).

The workspace kit `1989-Picker-Lab-Kit.zip` additionally includes [START-HERE.txt](START-HERE.txt), per-file hashes and the [two optional WAV controls](../../../chase-audio/README.md). Recreate it from the unpacked tested artifact using [build_picker_kit.py](../../../build_picker_kit.py). The kit does not include a stock audio verdict. Kit SHA-256: `1050416688f4525504df2d94275e9ab690b7c8658349390561b1a878aef07964`.

The [first build attempt](https://github.com/bufferclick/1989/actions/runs/51324575523) did not produce a tested kit. The [next device attempt](https://github.com/bufferclick/1989/actions/runs/51324930537) stopped at the foreground-capture guard, and [another](https://github.com/bufferclick/1989/actions/runs/51325814083) did not establish that the picker entered the intended root. Neither was counted as an on/off result. The successful run checked the active package around each capture and the visible Files location before picking a document.
