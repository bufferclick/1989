# 26.22 · public Android release

[Download the public APK](https://github.com/bufferclick/1989/releases/download/1989-player-v26.22/1989.apk) · [Release notes](https://github.com/bufferclick/1989/releases/tag/1989-player-v26.22) · [Player guide](../../../../mod-studio/26.22.md)

The [publication job](https://github.com/bufferclick/1989/actions/runs/53012113100/job/164144242057) verified the retained Android signer, package `app.buffer.n1989.player`, version code `26022`, predecessor and original device record. It published the production APK from [this build](https://github.com/bufferclick/1989/actions/runs/52980607060/job/164038571718) without rebuilding or re-signing. It downloaded all three release files without credentials and compared the bytes.

- APK: **4,912,495 bytes**. SHA-256: `4447b6878ad101a839276c0a7a0f6a57b847c84630b7def3a5e03f7e19267b68`.
- [Verified release metadata and public URLs](delivery.json) · [update manifest](latest.json) · [original device record](https://github.com/bufferclick/1989/releases/download/1989-player-v26.22/tested-player.json).
- **[Public 26.21 → 26.22 update passed on Android](https://github.com/bufferclick/1989/actions/runs/53012113100/job/164144445637).** The installed 26.21 player announced and downloaded the update itself. After Android’s Update confirmation, the installed APK matched the public digest and opened as 26.22. [Observed update](public-update.json). This is a player update, not a public game-playthrough result.

**Qualification was not all green.** The [settings-file test](https://github.com/bufferclick/1989/actions/runs/52980606849/job/164038571631) and the [populated Stats game](https://github.com/bufferclick/1989/actions/runs/52980607060/job/164038571718#step:14:1) did not match Options after a later Play. The separate plain-game retention and ordinary production-player steps passed. The public issue disclosed this instead of changing the [automatic qualification result](https://github.com/bufferclick/1989/actions/runs/52980607349).

## Optional text-only startup snapshot (same version)

[Snapshot APK](https://github.com/bufferclick/1989/releases/download/1989-player-snapshot-26.22-d973b7d/1989.apk) · [Manual install instructions and test limits](https://github.com/bufferclick/1989/releases/tag/1989-player-snapshot-26.22-d973b7d) · [Download receipt](caption-snapshot.json). The [snapshot publisher](https://github.com/bufferclick/1989/actions/runs/53021767236/job/164176463036) verified the production signer and anonymously downloaded the exact APK from `d973b7d`. The stable tag, its three assets and the update feed above were not replaced.
