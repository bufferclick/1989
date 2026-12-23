# 1989 File Desk / Lantern Room experiment

Can a player hand an enabled `.roto` resource to an Android game that **already has its own Open Document picker**, without that game implementing the 1989 provider API? This lab addresses [route 19](../checks/mod-routes.md). Android does not add an import button to other games. **Lantern Room is an original playable test control, not Granny: Legacy.**

## Try the data path

Use the two separately named lab APKs; neither updates the daily manager or the game. No permissions, accounts or network connection are needed. The manager reuses the production [`Library` and `PackageFormat`](../android/app/src/main/java/app/buffer/n1989/) source. This experiment adds **outbound** file delivery; it doesn't assume a ROTO-aware host and doesn't grant one app access to another's private directory.

1. Open **Lantern Room**. Its default combination is **Hall → Cellar → Loft**, with no subtitle.
2. In **1989 File Desk**, **Import .roto → Downloads → [Lantern-Shift.roto](Lantern-Shift.roto)**. No file is shared yet. Tap **Offer lantern.json**.
3. In **Lantern Room → Choose lantern card**, open the Files navigation drawer, choose **1989 File Desk → lantern.json**. The pack sets the subtitle and changes the working combination to **Loft → Hall → Cellar**. A wrong first room keeps the door closed. This is a test in the original *Lantern Room* puzzle, not the Granny menu.
4. Switch to File Desk and tap **Disable Lantern Shift**. Return to Lantern Room. It reopens the file on return; an expired offer restores the built-in route. A different offer requires a new selection, not silent redirection of the old document URI. **Forget card** restores the built-in route in the reader without changing the manager.

**Scope of the switch:** importing, editing the stack, replacing an offer or **Stop offering** retires the old document ID and its URI grants. No other file is listed. The provider only opens the current winning file for reading. It cannot erase a copy another app has already made or recall an already-open descriptor. The reader in this lab deliberately re-reads instead of caching the decoded mod. The manager's read-open count counts its *own* descriptor opens; queries are not reads, and reads are not a render or a trace of the game.

## Make a second card

Copy [`packs/lantern-shift`](packs/lantern-shift/) to a new source folder. Give it a different `id` and `title` in `roto.json`. The two tested slots are:

- **`overlay/menu/lantern.json`** — the File Desk can offer it as `application/json`. Lantern Room accepts up to 2 KiB of UTF-8 JSON with exactly `schema` (integer `1`), `subtitle` (nonempty plain line up to 64 code points, no controls), and `order` (a permutation of `Hall`, `Cellar`, `Loft`). It does not look for the example ID, a particular subtitle, 1989 metadata or a special URI.
- **`overlay/menu/subtitle.txt`** — the plain title line. This is a separate offer, also usable by an [author-integrated subtitle reader](../host/unity/README.md) via the **regular** manager. It is not an assertion that the supplied stock game reads text files.

For example, change the line to `Midnight Bell` and the order to `["Cellar","Loft","Hall"]`. Keep `subtitle.txt` consistent if you offer both slots. From the repository root compile to a **new** output outside the source folder:

```sh
python3 1989roto/tools/compiler.py path/to/new-source path/to/New-Card.roto
```

A phone needs only the resulting `.roto`, not the compiler. Import the new pack and make a fresh offer. The first enabled pack with that path wins. The second, differently authored control in [the device test](ci/device.py) checks that the data drives both presentation and play. The publisher would need to document an existing import schema or integrate a reader in a new build before this could count as support in Granny.
