# Field guide, appearance and published download checks

[Read online](https://1989.ro.to/guide/) · [Download the complete plain-text book](https://1989.ro.to/guide/1989-guide.txt) · [Reviewed companion PR](https://github.com/bufferclick/1989roto/pull/18). The served TXT is 197,281 bytes; SHA-256 `fcc407b653785e835fbce547a15ea0be74ae7b4855f93c417e3679c9a56da667`.

- [Proposal](proposal.json): exact build/source blobs compared to all changed paths and protected downloads on the PR 17 base. No deletions.
- [Live Pages](pages.json): 25 matching public responses. A returning browser kept the PR 17 HTTP cache, opened the new reader, filtered chapters, switched theme, navigated to Mods, and found the separate GrannyOptimized download. Fresh browsers checked System, Light and Dark at 320, 800 and 1360 px. Script-free mobile and desktop browsers read all 40 chapters and the full TXT at the canonical and both former addresses.
- [Independent tests](checks.json): the new TXT alone built Practice. On the public 26.14 Android player running on an API 34 emulator, the shop balance went 0 → 25 → 25, the meter reported gameplay, and disabling and signing again removed the menu. The separate account tests used emulators. This verifies one recipe, not arbitrary AI-generated mods.
- [Public 26.17 player and OTA](../../mod-studio/v26.17/README.md) · [Separate GO pack readback](../../mod-studio/v26.17/granny-optimized-release.json). The compatibility feed requires 26.17 for GO; neither the old four pack downloads nor the 26.15 compiler was replaced.
