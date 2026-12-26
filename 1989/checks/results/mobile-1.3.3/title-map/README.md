# What draws the actual Mobile 1.3.3 title?

The [ordinary menu screenshot](../play-menu/before-play.png) shows **GRANNY** above script *legacy*. They are **two different widgets**, not one flattened title or an Android text field. The [read-only menu map](contracts.json) from the pinned release puts both on `UI/FirstPart`:

| What the player sees | Authored object | What the reader resolved |
|---|---|---|
| GRANNY | `GrannyText` | Unity UI `Image`, referencing a packaged sprite named `GrannyText` |
| *legacy* | `LegacyText` | `TextMeshProUGUI`, with authored text `LEGACY` |
| Play / Quit | `PlayB` / `QuitB` | `Image` **and** `Button` on each node, with sprites `PlayButton` / `QuitButtonPress` |

The two title nodes are active in the authored hierarchy. Neither has a standard `Button` or `InputField` among the UI components the reader identified on that node. The same group contains Shop, Achievements, and V1.3.3, matching the live title. **A renderable text label is not an input contract.** This doesn't prove there are no event handlers, dynamic labels, other menus, or a separately documented importer. It does identify the exact UI objects to test rather than tapping an unrelated version label or treating a receipt as a render.

## What “custom” in the Shop tells us now

- The Shop caption reads `Custom Chase Music Option`. The separate Options object `UI/SecondPart/ChasesSlider` is a standard **Slider**, labelled **`Chase Music (default)`**. Its authored range is **0–3, whole numbers, initially 0**. Four slider positions are evidence for a setting, **not** four verified track names or support for WAV/OGG. The test did not unlock it, play a chase or choose a file.
- `UI/SecondPart/SeedSystemStuff/TypeSeed` is a standard **TMP input field**, not the title label. Its presence doesn't establish the accepted seed syntax, an unlocked screen, or a way to enter subtitle text. No seed or account value was entered.

## How this was measured

The [reader](../../../../stock-lab/ui_contract.py) checks the APK byte count and SHA-256 before reading standard, unencrypted Unity data. On this file the archive revision is `2022.3.62f2`. The reader identified standard UI renderer classes and hierarchy; it did **not** inspect game-defined methods, run game code, read saves, or export title pixels. For stripped TMP labels it accepted a field position only after **eight** distinct already-observed words in `level0` and **ten** in `level1` agreed. It decoded 314 nonempty labels in `level0` and 50 in `level1`. The slider check requires an owned handle RectTransform followed by valid standard slider fields. The [earlier label-only run](../ui-labels/contracts.json) independently found the same slider caption and seed input.

[Checked run](https://github.com/bufferclick/1989/actions/runs/51335217808) · [original JSON artifact](https://github.com/bufferclick/1989/actions/runs/51335217808/artifacts/17663481474) · [verified source, jobs and SHA-256](provenance.json). The structural report is not a stock pack installation or a substitute for a foreground device test.

**Device follow-through:** [Tap GRANNY, hold *legacy*, release, and tap Play as a working control](../title-touch/README.md). Neither title interaction exposed an editor in the reviewed frames.

**Packaged help follow-through:** a [second read of the same APK](https://github.com/bufferclick/1989/actions/runs/51336162632) reproduced the widget map and also included `resources.assets`. Across eight eligible serialized banks, four `TextAsset` entries were counted (all in `resources.assets`). **Zero** names met the bounded player-guide allowlist, so no bodies from those four were read and no worked player-file example came from this check. [Report with exact scope](guides/contracts.json) · [provenance](guides/provenance.json). An unrecognized name, dynamic UI or external publisher guide is not excluded.

[Outbound file-client and title-localization follow-up](../player-input-contract/README.md): the game contains four named chase captions; the two title nodes have render components, not a standard localization binding on either node. No external input contract identified.
