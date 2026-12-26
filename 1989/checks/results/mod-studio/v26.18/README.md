# Android player 26.18 and the three separate mods

[**Update 1989 (APK)**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.18/1989.apk) · [Better Controls 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/Better-Controls.roto) · [TEXTURES 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/TEXTURES.roto) · [No Start Credits 1.1](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/No-Start-Credits.roto).

**Keep the player that holds your library.** Public 26.17 lacks the two new slots and the Credits 1.1 startup presentation. Update the existing stable player, not a side-by-side preview. Keep Credits 1.0; its 1.1 replacement keeps the same mod and bundle IDs. The APK contains no mods. [Phone instructions and sign-time compatibility](../../../../mods/README.md).

| Check | What happened on Android 14 |
| --- | --- |
| [Public player update](public-update.json) | The installed 26.17 player discovered 26.18 online, downloaded it and prompted for Android’s confirmation. The installed APK matched the public release byte for byte. A previous fresh emulator discovered it but couldn't reach the service to download it. No files were replaced between checks. |
| [Library and game handoff](handoff.json) | A separate offline install-over test retained Performance Stats **In use**, Fast Intro **Off** and Legacy: Granny **In use**, in that order. Updating the player left the existing game unchanged until signing and confirming Android’s game **Update**. Its signer stayed the same. |
| [Android Files multi-select](https://github.com/bufferclick/1989/actions/runs/51953310809/job/160654059589) | With public Credits 1.0 already imported and turned off, selecting all three `.roto` files resulted in exactly three library rows. Mod details identified the expected family and version for each; Credits was still off. |
| [Public catalogue and downloads](https://github.com/bufferclick/1989/actions/runs/51953310809/job/160655495646) | The publisher fetched each separate public URL without a login and compared it to the tested bytes. Both release tags point at `351c411`. [URLs, sizes, digests and job IDs](delivery.json). |
| [Online mod update](https://github.com/bufferclick/1989/actions/runs/51962317844/job/160658149872) | The public 26.18 app found the off Credits 1.0, offered 1.1 and updated it in place. **Download published mods** listed all three. Importing the other two files gave the same three revisions and Credits stayed off. The original check stopped at Android’s uppercase **CLOSE** button. Only the test driver changed for this read-only repeat; the APK, packs and catalogue did not. |

Importing all three is not signing with all three enabled. Sign with **Better Controls or TEXTURES**. For TEXTURES turn off the menu subtitle, scoped intro and room selector as well. Signing again and accepting Android’s game **Update** applies your choices; downloading or importing a mod by itself does not.

[Selected APK record](record.json) · [Device runs and source](provenance.json) · [Same-source controls, skins, settings and startup observations](new-features.json) · [Four room stops and return to stock](release-selector.json) · [Clock comparison](clocks.json) · [Four-take render budget check](benchmark.json). These are emulator checks, not a report from a user's phone.
