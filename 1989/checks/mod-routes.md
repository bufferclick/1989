# Finding a mod the stock Android game actually consumes

**Target:** the [301,250,979-byte Mobile 1.3.3 APK][identity], not the PC release, a game screenshot, an Android window placed over the game or an app with a similar title. First choice: **`Legacy: Granny` directly under the built-in title**. If an importer supports a different asset, prove that asset separately; do not call it a subtitle. An Android API version, file extension or an entry in an archive is not an install contract.

**Pass gate for stock:** identify a player-accessible input (actions/location, exact bytes, format and load event); keep the game APK/signer fixed. Starting in the same scene, capture **original → changed by the new data → restored after removal**. Also change the input to a second distinctive value to rule out a hard-coded demo. Record package in foreground, data hashes, controls and original frames. A host acknowledgement is useful for diagnosis but doesn't pass the visual gate. Don't repeat a negative without a changed hypothesis.

**Where the tests landed:** The [new File Desk/pack on the real title][files] had **0 read opens and no extra line**. Its [separate playable control][control] passed. The [actual title map][map] identifies the GRANNY image and a separate `LEGACY` text label, not a stock subtitle input. The same map finds a **0–3 integer slider** labelled `Chase Music (default)` and a separate seed input. A [calibrated outbound-client and localization check][ingress] found no stock picker/ROTO marker in the checked Android/managed literal tables, no standard localization binding on the title, and four named chase choices. Runtime behavior after a normal unlock and any external file contract remain unverified.

**Separately signed target:** [1989 Title Builder passed a different gate](results/title-builder/v1/README.md): the manager bakes the subtitle into a new copy, signs it under a distinct package ID, and Android installs it alongside stock. This supplies the playable subtitle, but is not a positive result for any unchanged-stock importer.

## Routes and stopping conditions

New stock investigations come first. **Open** means a hypothesis, not a supported feature. **Needs contract** means don't guess filenames, permissions, undocumented endpoints or commands. Rows 24 onward require cooperation and are *not* alternate ways of passing the unchanged-stock gate.

| # | Route | Deciding experiment / when to stop | Evidence and current status |
|---:|---|---|---|
| 1 | Creator content from the title's Shop | Open its landing page; look for a local/custom tab. A list of fixed purchases isn't an importer. Don't buy anything. | [All 4 pages][catalog] inspected; custom music lead in row 10 |
| 2 | Community challenges from Achievements | Open its landing page and look for user-created challenges or codes vs. fixed award criteria. Stop at login. | [All 4 pages][catalog] inspected; built-in award criteria |
| 3 | In-game instructions for a file/folder | Open the `?` in Options. Follow only an explicit player-content instruction with an example. | [Tap at `[?]`][branches] left Options visible with Arachnophobia checked; no help page |
| 4 | Scenario or level selection after Continue | Look for a custom-level picker before play. Record the next scene; don't attribute its normal transition to a mod. | [Game Tips][branches], then [first-person house at ~50 s][catalog]; no selector in those samples |
| 5 | A portable layout or profile from the pause menu | Look for an explicit Export/Import in an ordinary disposable game session. If present, round-trip a game-exported copy first, not private saves. | [In-game Options][gear] → [Controls Management][layout]: icons, Reset, Back; no visible import/export on either page. Selecting the [stick icon][held] gave a tap-position + shake instruction. [Two external ROTO-driven profiles, persistence and reset][hud] passed via that UI, **not** a stock file importer |
| 6 | A shared seed/challenge code | Find a visible **input** for authored codes, not a difficulty slider. Verify two known codes give different stock layouts and can be reset. Such a code cannot by itself add menu text. | [Shop page 3][seed] shows Seed Spawn System Option, **15 coins**. Zero on test install; [authored `TypeSeed` text field][map]; no runtime entry or accepted syntax verified |
| 7 | A custom entry in Item Preset Chooser | Check the chooser's endpoints/labels on a disposable session for import/create vs fixed numbered presets. Restore initial state. | [Right endpoint][preset] changed from “in order” to **(5)**. No picker opened; built-in setting only |
| 8 | Texture/theme picker in Visuals | Inspect for an authored file selector vs quality integers. If found, try a distinctive original image of the documented size. | [Visuals still][visuals]; observed graphics controls, no visible importer there |
| 9 | Official translation pack | Require a mobile language-file template and selection/reload instructions; change one known label. A translation replacement still isn't an *extra* line. | [Release listing][release] has only an APK; [no standard localization binding on either title node][ingress]; needs contract |
| 10 | Built-in custom music | Look for a track picker or developer guide (not Music on/off or volume). Use two original tones and a silent control only if supported. | **Lead:** [Shop page 2][music] lists Custom Chase Music Option for **4 coins**. [Artwork tap][cardtap] left page 2 visible. [Holding both art and caption][held] still showed Shop. [The Options control][map] is a four-position slider, with [four stock captions][ingress]: default, 1.7.9.3, Granny 2, Granny 3. Zero coins on test install. [Audio controls][tones] not played in stock |
| 11 | Player-painted cosmetic or skin | Require a template plus an actual “use my image” action; try an original small contrasting motif. Shop unlocks alone don't count. | [All Shop pages][catalog] reviewed; no visible template/import option; needs a skin input |
| 12 | A portable map/level archive | Require mobile editor export + player import for **this** version. Test one authored marker in the scene, then remove archive. | [Release][release] supplies no editor/format; needs contract |
| 13 | A player-created directory scanned at boot | Get an exact public path, data schema and load event from a worked example. Place one reversible test file via Files only then. | No new dirs in the [first-launch check][folders] or [after first actual gameplay][files]; neither tested a documented manually created folder |
| 14 | Downloaded pack delivered via in-game catalog | Require a documented opt-in catalog/creator workflow and a published mobile test item; use only its normal UI. A website download into 1989 is not a game catalog. | [Companion vs. game][guide]; needs contract |
| 15 | Android Files → Open with | Resolve a player's document and look for the game. Only try an actual open for an advertised type. | [Resolver + manifest][interfaces]; no stock document target found |
| 16 | Share sheet → game | Query for a single document and a bundle of documents. Stop if neither is a public share target. | [Single/multi share controls][diagnosis]; neither resolved |
| 17 | A publisher-defined launch/deep link to import an item | Require an exported matching filter **and** documented URI semantics. No guessing launcher extras. | [Exported filters][interfaces]; no entry found |
| 18 | The game's own Android Files storage root | Look for an exported DocumentsProvider and an advertised writable destination; don't use raw app directories. | [APK/manifest][identity]; none declared |
| 19 | The game acts as an Android Files **client** | Look for a system Open dialog initiated **inside** the game, then supply exactly its supported MIME/schema. This doesn't require an exported filter on the game. | [Static report explicitly leaves this open][identity]; [Independent reader passed][control]; [stock: merely offering the text][files] yielded 0 opens and no subtitle. The [new outbound-client check][ingress] did detect the working picker control, not those markers in stock. Stock-initiated pick still unverified |
| 20 | User grants the game a whole content tree | Distinct from choosing one file: require an explicit “choose content folder” UI; add and remove one file from the selected public tree and cold launch. | [Static report][identity] cannot detect an outbound tree picker; open |
| 21 | Android's declared resource overlay targets | Check the packaged `overlayable` declarations for a user-modifiable menu resource. Don't replace package resources if absent. | [SDK inspection][interfaces]: zero; not a Unity scene label API |
| 22 | Existing 1989 read-only provider | Pair the signed stock game, switch the single `.roto` off/on/off, compare its own title. Don't retry with another string unless there's a reader. | [26.8 frames/receipt][stock]: correct local winner, **no added line** |
| 23 | Published Android mod kit or working author example | Check the mobile release, game page, public source listings and platform/version of candidates. Require a reproducible data-only sample before using any third-party kit. | [Release][release], [source review][loader]; [version-label tap][layout] left the title visible; no stock mobile author kit verified |
| 24 | Author-integrated subtitle slot in Unity | Maintainer wires a dedicated uGUI label to the existing reader; test the authored mobile scene, disable, reopen. Game needs one integrating build, not a build per `.roto`. | [Available integration][unity]; mobile scene/build missing |
| 25 | Author implements generic single-file import | Publish a small versioned schema and consume the picked URI via the platform instead of pairing/installing a runtime. Verify stale URI + invalid document + reset. | [Playable Files control passed][control], including a second value, altered game rule and stale grant; **not Granny** |
| 26 | Author-provided folder watcher | In a development build, consume allowlisted data from a user-selected SAF tree on scene enter; test additions/removal and revoked grants. | Different grant lifetime from [the current provider][unity]; needs maintainer build |
| 27 | Author-side localization extension | Add an *optional second* localization key/label with blank fallback to the actual title scene. Ship a user-language table and test missing/empty/changed key; not merely replacing title text. | [UI placement requirement][unity]; needs maintainer build |
| 28 | Author publishes an additive content-scene slot | Use a versioned mobile SDK/exporter for data-only scenes and an allowlisted load point. Validate rendering and unloading a room in a development build. | [Release][release] lacks this SDK; needs maintainer build |
| 29 | Publisher-distributed theme pack | Publisher builds an opt-in app-delivered pack and selector; verify install/select/unselect on its supported build. A separately signed lookalike APK isn't that pack. | [Stock package identity][identity]; needs publisher cooperation |
| 30 | Publisher beta with mod support already integrated | Request a separately identifiable opt-in test build and **one known-good file**. Pin that build; run the same visual controls and label the result as beta, never stock 1.3.3. | [Minimal question for the maintainer][unity]; no such build in [1.3.3][release] |

For route 23 the supplied [release record][release] lists just the game APK. GitHub README queries for `"Granny: Legacy" "texture pack" android` and `"Granny: Legacy" "map editor" mobile` returned no repositories at review; that is **not** an exhaustive search of player guides. A third-party code suggestion to attach a chase track to a project is not instructions for a player of the Android release.

Most useful missing evidence: **one example a player has already loaded in stock Mobile 1.3.3**, with the menu path or exact public folder, file and visible result. No account credentials, private tracing, modified game APK or publisher key needed.

[release]: https://github.com/bufferclick/1989/releases/tag/v1.3.3
[identity]: results/apk-check/v1.0/stock-logs.txt
[interfaces]: results/mobile-1.3.3/v26.6/public-interfaces.json
[diagnosis]: results/mobile-1.3.3/v26.6/README.md
[stock]: results/mobile-1.3.3/v26.8/README.md
[folders]: results/mobile-1.3.3/public-folders.json
[menus]: results/mobile-1.3.3/play-menu/README.md
[options]: results/mobile-1.3.3/play-menu/after-play-8s.png
[visuals]: results/mobile-1.3.3/play-menu/after-visuals.png
[lab]: ../picker-lab/README.md
[guide]: README.md
[unity]: ../host/unity/README.md
[loader]: lemonloader.md
[branches]: results/mobile-1.3.3/content-menus/README.md
[catalog]: results/mobile-1.3.3/catalog-pages/README.md
[music]: results/mobile-1.3.3/catalog-pages/shop-2.png
[seed]: results/mobile-1.3.3/catalog-pages/shop-3.png
[preset]: results/mobile-1.3.3/catalog-pages/preset-end.png
[control]: results/picker-lab/v1/README.md
[files]: results/mobile-1.3.3/file-desk/README.md
[gear]: results/mobile-1.3.3/file-desk/gear-6-ui.png
[cardtap]: results/mobile-1.3.3/file-desk/music-6-ui.png
[tones]: chase-audio/README.md
[layout]: results/mobile-1.3.3/layout-menu/README.md

[map]: results/mobile-1.3.3/title-map/README.md
[held]: results/mobile-1.3.3/held-controls/README.md

[hud]: results/mobile-1.3.3/hud-profiles/README.md

[ingress]: results/mobile-1.3.3/player-input-contract/README.md
