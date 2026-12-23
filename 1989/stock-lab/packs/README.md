# ROTO inputs for the actual stock HUD test driver

These archives specify **one point for the game's own movement-stick editor**. They contain no game assets, synthetic HUD, code or subtitle. They are inputs for the hosted [stock driver](../layout_experiment.py), **not** plug-and-play imports in the ordinary Android manager. The unchanged game receives the same touch and device motion a player would use; it never opens either archive. Do not move these into game directories.

| ROTO 1 archive | Pack ID | Authored editor tap (x,y from top left at 1440 × 720) | Archive SHA-256 |
|---|---|---|---|
| [Left-Middle.roto](Left-Middle.roto) | `buffer.stick-left` | `(397,441)` | `8a1884d3acb83c33c85ff9768957c130e80d3b7641fce89fe5f3829f42dd67fb` |
| [Low-Middle.roto](Low-Middle.roto) | `buffer.stick-low` | `(537,527)` | `d6a2a959e119d6da22a016eddd35fdd08fdcd4731a02740444a72af8ee3883d1` |

Each archive is **548 bytes**, including a normal ROTO 1 manifest and a 73-byte `overlay/hud/stick-tap.json`. The [two authored sources](../profiles/) are the same bytes tested before wrapping them in ROTO. [`stick_pack.py`](../stick_pack.py) uses the existing package compiler; the reader rejects extra entries, wrong digests, duplicate JSON properties and points outside a reviewed non-button area. It does not accept gesture scripts or commands. `test_profiles.py` rebuilds both byte-for-byte and tests rejection cases.

To inspect a file locally without a device: `python 1989/stock-lab/stick_pack.py inspect 1989/stock-lab/packs/Left-Middle.roto`.

[**Verified result**: original → A → cold relaunch → B → Reset](../../checks/results/mobile-1.3.3/hud-profiles/README.md). [15-second frame comparison](../../checks/results/mobile-1.3.3/hud-profiles/stock-hud-comparison.mp4?raw=1).
