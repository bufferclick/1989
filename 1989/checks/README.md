# Stock-game compatibility test

**Status: listing identified; game APK not obtained; stock menu untested.** OmGi's [game page](https://gamejolt.com/games/grannylegacy/1011593) lists a distinct third package, **Granny: Legacy Mobile**. Its [public release metadata](https://gamejolt.com/site-api/web/discover/games/overview/1011593) maps package 1100558 → release 1529546 (1.3.3) → build 2039902 → `granny-legacy-v1.3.3.apk` (301,250,979 bytes). Use the [official download screen](https://gamejolt.com/get/build?game=1011593&build=2039902). This is not the PC or Granny Plus ZIP. These are **listing facts**, not a computed checksum, Android package ID, signer, engine report or evidence that it supports ROTO.

For a quick phone check use **1989 → Setup → Inspect an APK → Save .txt**. This does not change the pairing. To test: pair the installation in Setup, import `Legacy-Granny.roto`, and keep other mods off. Compare the actual game menu after a fresh launch with the mod disabled, then enabled, then disabled again. An existing title that looks similar is not the extra subtitle. Lack of a receipt is not proof of what appeared on screen. No patching, root, injected code or APK redistribution is needed.

For a reproducible recording on a disposable **ABI-compatible** device, install Android build tools (`aapt`, `apksigner`) and platform tools (`adb`) and run:

```sh
python3 1989/checks/stock-menu.py --game /path/to/original.apk --manager /path/to/1989.apk --serial DEVICE_SERIAL --output /new/local/report-folder
```

The interactive recorder fingerprints the inputs, refuses the manager/test host as the game, checks the actual foreground package, and saves control/enabled/disabled library and menu PNGs, MP4s and a local JSON record. No private game files or APKs are exported. If the game cannot start on the device, needs an account, or its menu cannot be reached, stop and record the result as inconclusive. Do not disable application protections to make the test pass. `1989/ci/preview.py` is a **different** test of the documented opt-in host contract, not this stock-game check.
