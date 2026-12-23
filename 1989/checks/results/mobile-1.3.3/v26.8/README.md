# 1989 v26.8 candidate × Granny: Legacy Mobile 1.3.3

**The stock subtitle did not change.** I compared the three foreground game menus below. All showed `GRANNY` with the existing script *legacy*. None showed the additional **Legacy: Granny** line. The movement of the character and effects is not a change in the title. The [manager update comparison](../../manager/v26.8/README.md) does show a change; it answers a different question.

| Only mod disabled | Same mod enabled | Disabled again |
| --- | --- | --- |
| [<img src="01-control-108.png" width="258" alt="Disabled, stock title without the additional line">](01-control-108.png) | [<img src="02-enabled-108.png" width="258" alt="Enabled, still the stock title without the additional line">](02-enabled-108.png) | [<img src="03-disabled-108.png" width="258" alt="Disabled again, original stock title">](03-disabled-108.png) |
| Local subtitle winner: none | Local winner: `buffer.legacy-granny` | Local winner: none |

[12-second off → on → off video](comparison.mp4?raw=1) · [Manager after the enabled launch](02-enabled-receipt.png) · [Raw session, input identities, frame hashes and three in-app reports](session.json) · [All original captures](https://github.com/bufferclick/1989/actions/runs/51202656384/artifacts/17608754214) (14-day retention).

## What was actually tested

The [capture run](https://github.com/bufferclick/1989/actions/runs/51202656384) checked the producing build's branch, commit, conclusion and the exact candidate digest before installation. On a clean Android 14/API 34 emulator (`x86_64,arm64-v8a` advertised), it installed only the manager and the user-supplied game from [release v1.3.3](https://github.com/bufferclick/1989/releases/tag/v1.3.3). No proof host, external loader, floating subtitle window, modified game or new game signature was used. An [earlier interrupted attempt](https://github.com/bufferclick/1989/actions/runs/51201775998) had a first-boot launcher dialog and recorded **zero** conditions; it was not used for the result.

The test paired the installed launcher and imported the actual `.roto` through Android Files. Its bytes matched an independent compilation from mod source. Each cold launch used **Open game**. The stock package was in the foreground at ~8, 30, 65 and 108 seconds in every condition. The table uses the unedited 108-second PNGs; the enabled-run 30- and 65-second frames also showed no additional line. The video uses four seconds from 40 seconds into each screen recording, at normal speed, with condition labels outside the game image.

The enabled receipt read **“Launch requested. The game has not declared ROTO support; no mod application confirmed.”** The paired report identified the expected winning file in 1989, but this game's inspected manifest declares neither ROTO API 1 nor the menu subtitle capability. In both controls the report identified no winner. These are observations about this specific pairing; the visual verdict comes from the game frames, not from the receipt, CI status or file hashes.

| Input | Identity | SHA-256 |
| --- | --- | --- |
| [Signed manager candidate](https://github.com/bufferclick/1989/actions/runs/51200344625/artifacts/17608002532) | `app.buffer.n1989` 26.8/code 26008; 5,253,081 B | `04766f6628ee07238787e2cba18426f60ee34f7ba84d3f837ecbec9839e7825d` |
| Stock mobile APK | `com.OmegaMegaGigalIntel.GrannyLegacy` 1.3.3/code 1; 301,250,979 B | `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c` |
| [Custom subtitle mod](../../../../mods/Legacy-Granny.roto) | `buffer.legacy-granny` v1.0; 468 B, including the 14-byte subtitle resource | `828f4d82e60c96d6617f10b2dbce904761fc91791812db885967b256d62c5c1f` |

The original game bytes and mod match the [26.7 baseline](../v26.7/README.md); the manager APK and the captures are new. The game filename and size match the [mobile listing documented here](../../../README.md). Its signer was verified on the provided APK, not independently authenticated as the publisher's certificate.

## Does the mobile game create a public mod folder?

In a [separate first-launch check](https://github.com/bufferclick/1989/actions/runs/51285050833), only the pinned stock game was installed on a fresh Android 14 emulator. The test listed visible **directories only** at the top two levels of shared storage, including `Documents` and `Download`. It excluded hidden entries and the entire `Android` tree. The 12 baseline folders were unchanged after installation, and again with the stock game in the foreground at 35 and 108 seconds. **Zero public folders were added or removed** in that scope. [Recorded names and sample times](../public-folders.json) · [CI artifact](https://github.com/bufferclick/1989/actions/runs/51285050833/artifacts/17642971726).

This answers whether a player-facing directory *appeared*, not whether a particular manually created path might be documented elsewhere. No mod files were planted, no private folders were examined, and no loader was installed. A folder created by 1989 would not establish that the game reads it. One publisher-supported example that changes mobile menu text would be a useful next input; the player does **not** need to obtain the whole Unity project.

## Where the subtitle did change

With the **same 26.8 manager**, the labelled cooperating host had no extra line [when disabled](../../manager/v26.8/1989-test-host-disabled.png) and displayed **Legacy: Granny** under its title [when enabled](../../manager/v26.8/1989-test-host.png). That verifies the resource and reader, not the stock game's menu.

A different APK signature cannot create the missing menu reader. To test a positive result in the **real mobile menu**, use the maintainer's Unity project to [wire the reader into the menu label](../../../../host/unity/README.md), or supply a maintainer-built development APK with that integration. Then repeat off/on/off in that build and report its identity separately. This repository does not contain the Mobile 1.3.3 Unity project.
