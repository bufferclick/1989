# 1989 v26.8 — on-entry update, download and install

**The updater changed. The stock game's menu is a separate test.** On a clean Android 14 emulator the actual signed candidate (`app.buffer.n1989`) showed **“Installed v26.8 · latest published v26.7”** on its first entry. At build time the latest published *manager* was 26.7; the repository also publishes the game and the website. The app did not try to download an older version. [Unedited signed-manager screen](signed-manager.png) · [Live record](live.json).

[Download tested manager](https://github.com/bufferclick/1989/actions/runs/51200344625/artifacts/17608002532) · [APK build and Android tests](https://github.com/bufferclick/1989/actions/runs/51200344625) · [Source at build](https://github.com/bufferclick/1989/tree/d76306e10e7a16e8bd4eb8d8dda96354a8360016/1989/android) · [Build provenance](provenance.json)

This is an **installable test candidate** with a disposable signer. No `v26.8` stable tag was published by this run. It is **not** an automatic update for the released 26.7. For a lasting channel, follow [the owner's retained-key setup](../../../../ops/MANAGER-RELEASE.md) before replacing an installed manager.

| File in the build artifact | Version / code | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `1989.26.8.apk` | 26.8 / 26008 | 5,253,081 | `04766f6628ee07238787e2cba18426f60ee34f7ba84d3f837ecbec9839e7825d` |

## What happens to the released 26.7 on a phone?

The [original-APK replacement test](https://github.com/bufferclick/1989/actions/runs/51202178005) installed the actual released 26.7 on a clean API 34 emulator and attempted an ordinary in-place replacement with the exact candidate above. Android returned **`INSTALL_FAILED_UPDATE_INCOMPATIBLE` — signatures do not match**. The installed package was still 26.7/code 26007 and its public APK had the **same SHA-256 before and after**. No uninstall, game, or signature override was involved. [Both verified certificate fingerprints and the device result](migration-26.7.json).

## What happened when a newer release appeared

These are **original Android screenshots**, not UI mock-ups. For this comparison only, the two full test managers shared a signing key and used the **separate** package `app.buffer.n1989.updatecheck`. Both used the new updater; the lower build was numbered 26.7 to exercise the transition. Its release service was a runner-owned fixture. Neither test APK is distributed. This is **not** a recording of upgrading the previously released 26.7 APK.

| 1. No update | 2. Returned to 1989 | 3. Android asked | 4. Back in 1989 |
| --- | --- | --- | --- |
| [<img src="01-current.png" width="165" alt="Test manager 26.7 current, mod enabled">](01-current.png) | [<img src="02-downloaded.png" width="165" alt="Test manager has already downloaded and verified 26.8">](02-downloaded.png) | [<img src="03-android-confirmation.png" width="165" alt="Android system confirmation before updating">](03-android-confirmation.png) | [<img src="04-current-after-upgrade.png" width="165" alt="Updated 26.8, still paired, same mod enabled">](04-current-after-upgrade.png) |

1. **Already current:** no APK request. Using the normal UI, the test paired a host and imported `Legacy-Granny.roto` with Android Files.
2. **Newer stable version:** a return while an earlier check was in flight still picked up the newly published version. There was no “Check” or “Download” tap. The server counted **one** APK request (6,471,656 test-APK bytes). Another entry rechecked the release without fetching the APK again.
3. **Installation:** tapping **Install verified update** led through Android's source permission when needed and its **Update** confirmation. Android reported [App installed](03b-android-installed.png). No silent replacement or `adb install -r` of the higher edition.
4. **After installation:** observed Android version code **26008**, re-entry route: **Home launcher after installer closed**. The manager showed **Up to date · v26.8**, the same paired installation, the same enabled subtitle mod, and no install banner. [Device and request evidence](rehearsal.json). Its test APK digest is intentionally *different* from the delivered manager's digest.

## Separate checks

- The [same build run](https://github.com/bufferclick/1989/actions/runs/51200344625) ran the format and release-index unit tests, eight Android instrumentation tests (including a real GitHub APK transfer and rejection of a differently signed upgrade), then exercised the signed APK via Android Files. The [artifact](https://github.com/bufferclick/1989/actions/runs/51200344625/artifacts/17608002532) contains the signed manager, update record, sample `.roto`, recording and evidence (30-day CI retention).
- In the labelled **cooperating test host**, compare [mod enabled](1989-test-host.png) and [mod disabled](1989-test-host-disabled.png). The test checked that the added line was below the title, that the host acknowledged it, and that disabling the example removed it. This is not the stock game.
- The untouched stock game needs its own foreground frames, not these screens. [26.8 stock off/on/off frames and verdict](../../mobile-1.3.3/v26.8/README.md). The [Unity scene reader](../../../../host/unity/README.md) is for the game's maintainer; it is not installed by signing the manager.
