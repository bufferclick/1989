# 1989 on Android: the release screen

[**Download 1989.apk**](https://github.com/bufferclick/1989/releases/download/1989-android-v3/1989.apk) · [Release page](https://github.com/bufferclick/1989/releases/tag/1989-android-v3) · [Phone instructions](../../../../mod-studio/README.md)

| Two mods loaded | Same screen after signing |
| --- | --- |
| [<img src="loaded.png" width="225" alt="Two mods in use, Add mod, and Sign Granny with 2 mods">](loaded.png) | [<img src="signed-two.png" width="225" alt="Signed game ready, with a single Save signed APK action">](signed-two.png) |

On first use, you can [add an included example or choose `.roto` files](add.png). The original game is [detected if installed](empty.png); if not, [the main button asks for its APK](no-game.png). Game-file settings and help are in **⋯**; priority and per-mod details are on the mod row.

## What was tested

The [Android 14 emulator run](https://github.com/bufferclick/1989/actions/runs/51386970401) installed this exact app, used Android Files to import and save, and verified the resulting APKs. With [three loaded mods](conflicts.png), only one contributed a setting, so the button said **Sign Granny with 1 mod**. The game showed the added title with two contributing mods and the original title after that mod was turned off. Both the fast and original wake-up games reached the HUD.

A separately signed fixture was installed to stand in for a game owned by an earlier manager. The [conflict prompt](keep-game.png) was cancelled, then **Make separate copy** was chosen. Android installed the new game under its own ID and both the fixture and the original Mobile 1.3.3 APK remained byte-identical. This does not move game saves between apps. [Device record](record.json) · [Artifact and file digests](provenance.json).

**Release APK:** `app.buffer.n1989.signed` · version `26.8-signed.3` · Android 9+ · 6,035,878 bytes. Tested source `751bffde16586e3209143d55589b220aebd83b16`. SHA-256 `36693f95bbee08d1cad25558e7248fd9f1f9fca424e5d9199f6f5770029c6400`. Only the manager is distributed, not an exported game or signing key.
