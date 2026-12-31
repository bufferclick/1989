[**Download 1989.apk — text-only startup snapshot**](https://github.com/bufferclick/1989/releases/download/1989-player-snapshot-26.22-d973b7d/1989.apk)

The signed game starts with the centered `wait a sec :3` caption again. There's no loading bar. Tap anywhere to dismiss it, or wait for the scene to appear. The [Android cold-launch test](https://github.com/bufferclick/1989/actions/runs/53013986938/job/164150483805) read the caption and opened Options on the first Play tap, with and without Performance Stats.

**Manual download, not an automatic update.** This is the production-signed 1989 player from [d973b7d](https://github.com/bufferclick/1989/commit/d973b7dfca3626e8b2c7e1b708c07bc27d07ceda), Android 8 or later. Its package (`app.buffer.n1989.player`), version **26.22** and code **26022** are unchanged. It contains neither the game nor any mods. The [numbered stable release](https://github.com/bufferclick/1989/releases/tag/1989-player-v26.22) and its update feed are unchanged; they will not offer this snapshot.

1. Open the downloaded APK and confirm Android’s **Update** for your existing 1989 player. Do not uninstall either app or clear its data.
2. To change an already signed game, open 1989, keep **Global settings** on and check that the selected copy is the one you want. **Sign Granny**, then confirm Android’s **Update** for that game. Cancel an unexpected **Install**.
3. If 1989 shows **Play installed game**, the installed game has not been rebuilt. Because the edition is the same, make a package change first: for example, tap **Edit** next to *Signed game name and icon* and choose a different display name. With the same global copy selected, this changes the label, not its package ID. Then sign and update.

**Test limits:** the [production build](https://github.com/bufferclick/1989/actions/runs/53013986767/job/164150483866) passed its Stats upgrade and ordinary player tests. Its separate plain-game retention test did not reach the expected Shop screen after a partial settings import; that final purchase readback is unverified. The [hunt-music test](https://github.com/bufferclick/1989/actions/runs/53013986768/job/164150483448) also did not detect a continuous second of the selected chase cue. This snapshot is not a newly qualified stable edition.

APK SHA-256: `0e717dad0eb1843323d40de41ac342c7ffaae9a2c154f082d943c6e108ce6745`.
