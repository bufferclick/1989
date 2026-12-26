# reading | Choose the right path
1989 takes small, declarative mod files and uses them to build a separate, locally signed copy of Granny: Legacy Mobile 1.3.3. A reader with a phone can start at Install. A mod author can start at Soft Fall and build a playable example. Someone implementing a missing feature should start at the stock game map, not at the ZIP writer.

## Can an AI make any mod from this book?
No. This is a guide to the documented 1989 interfaces for a particular game and player, not every part of Granny: Legacy or an editable copy of the shipped Unity project. More text cannot create a game hook. Distinguish three cases:
- Supported: “give me a Practice menu with a +25 gold button and a frame meter.” Both actions have consumers. The TXT-only Practice recipe was built and played on Android 14 with public player 26.14: the shop balance went from 0 to 25, the meter produced gameplay samples, and the menu disappeared after disabling and signing again. That proves this recipe on that setup, not every variation.
- A new combination: pair half gravity with the existing frame meter. Identify both exact slots, check their minimum editions and priority, then test them together and separately. A plausible combination is not automatically a tested one.
- Missing capability: “play my own chase recording except during Holiday mode.” A stock music selector or a chase option in the shop does not accept an author’s audio file. The Custom Theme Songs case study separates what is known from the new importer, playback integration, state changes and device tests that would be needed.
Give an AI the complete TXT, the installed player and game versions, and an observable success condition. Ask it to name the documented consumer for each requested effect and supply editable files and a reproducible test. If a consumer is missing, ask for that gap explicitly, not an invented filename, a fake download or a promise that an untested mod works.

## Which file do I need?
- I want to play: the original supported game, the stable Android player and one or more separate `.roto` files. You do not need the compiler, an account, Android Studio or a Windows machine.
- I want to edit: an ordinary source folder, its `roto.json`, exact payload filenames, and optionally a `.1989project`. The project and the published mod are different files. Make a copy of the editable source before experimenting.
- I want to understand the implementation: the stock widget inventory, compiler source, Android validator, local game assembly and device tests are all identified below. The code appendix is included in the text download, not just linked to it.
- I want to add something the engine does not expose: describe the runtime consumer and success test first. A working ZIP writer is not a game runtime. The Custom Theme Songs chapter takes this path all the way from the brief to an acceptance test.

## Versions in this book
The game version is 1.3.3. A player edition such as 26.16 describes 1989 for Android, not Granny. A compiler edition describes the Windows authoring program. A version such as Performance Stats 1.2 identifies an independent mod family. They do not advance together. In particular, 26.16 can change what a previously downloaded `.roto` does after re-signing without changing a byte of that `.roto`.

Player 26.18 supports Better Controls 1.0, TEXTURES 1.0 and No Start Credits 1.1. These are separate downloads: updating 1989 does not add mods or change the already-installed game. For an existing Credits 1.0, keep the library row. Tap the update count on Home; only eligible rows say “update available”, even when off. Sign Granny and confirm Android’s game Update to apply the replacement. For the two new mods use Add mod → Download published mods, then Choose .roto files. Select the files themselves, not a download ZIP.

The player source reader is pinned to the build that became public 26.17. Android 14 updated the installed public 26.16 app through its normal release channel and read back the exact 26.17 APK. Check the player edition on your own device. The public Windows compiler is still 26.15; the separately labelled project-worker listings describe the tested authoring source, not a newly released EXE. The offline writer in the Practice workshop checks the selected player contract.

## What “works” means
```text
Editable project -> validated effect -> .roto archive -> Android Files import
  -> enabled winning slot -> signed separate game -> installed game
  -> matched in-game observation -> disabled + re-signed -> stock behavior
```
A green check on one arrow does not verify the arrows to its right. A room name in a manifest is not a screenshot, a screenshot is not a measured actor position, and an import notification is not a signed game. Ask at which arrow a problem first appears. That distinction avoids rebuilding an entire project to fix a library toggle.

# identities | One game, two applications, three kinds of identity
The original game and the signed copy are separate Android applications. The player holds a library and a local game-signing identity. It is neither a system-wide mod loader nor a service that injects callbacks into the stock app. A game copy already installed on the phone will not change until Android accepts an update to it.

## Package names and keys
`app.buffer.n1989.player` identifies the stable player. `app.buffer.n1989.grannylegacy.modded` is the normal locally signed game identity. The stock game is `com.OmegaMegaGigalIntel.GrannyLegacy`. Android also compares signatures for an update. Matching the visible game name or copying its icon does not make two apps interchangeable. If the old player still has your games and library, keep it. Do not clear storage to solve a signing mismatch.

## IDs inside a mod
`id` is the readable mod identifier. `bundleUuid` is the generated family identity, created once for the editable source. `version` is the mod revision. Keep both IDs stable across compatible releases of the same mod. Give an unrelated fork its own IDs. Never take a published project's UUID to make an unrelated file look like an update. Minor version components are numeric: 1.10 is later than 1.9.

```json
{"id":"example.practice-menu","title":"Practice menu","creator":"Your name","version":"1.0","target":"granny-legacy-android"}
```
`creator` is a byline. It does not authenticate an account or transfer ownership of a website listing. Moderation and verified GitHub identity on the website are separate from names in untrusted files. The library image, launcher image and creator avatar are three separate surfaces: use a square still PNG for a library icon, not a screenshot of a profile or the signed game's whole cover.

## Restore before comparing
Use the same player, normal game ID, local signing key, stock input and mod priority for comparative tests. Start from a known effect: sign with the mod off and open the game. Enable it, sign again and confirm Android's Update. Return to the same scene. Turn it off, sign once more and confirm that the original behavior returns. Do not substitute a fresh isolated save for the restored condition unless isolation is the feature under test.

# game-map | Granny: Legacy Mobile 1.3.3 — what is actually in the game
The supported stock input is an Android release, not the desktop 1.0.3 port and not a general Unity project. Its data archive declares Unity 2022.3.62f2. A matching filename is insufficient: the player checks the base bytes. If the original changes, the correct response is to map and test that version independently, not reuse offsets from 1.3.3.

## Follow the stock UI
On a fresh ordinary launch the title exposes Play and Quit, Shop and Achievements. Play opens Options, not the house. The reviewed Options screen contains General settings, Audio volume, Visuals, Difficulty, Item Preset Chooser, Unlockables, Back and Continue. Continue leads through the game's tips/start screen into play. A useful test records both this transition and a live HUD with a working Pause button. A picture of the Options page cannot show where Granny actually started.

`UI/FirstPart/GrannyText` is an Image, not a text editor. `UI/FirstPart/LegacyText` is a TextMeshProUGUI label. PlayB and QuitB each include a Button. A stock renderer proves a label can be drawn. It does not prove a place to store new user text, a loader for new files or a reusable callback that will work on a cloned button. Use the inventory following this chapter for the precise distinction between observations and static declarations.

## Sliders that look alike are not aliases
The Item Preset Chooser chooses the game's item arrangement. The four-stop Granny Spawn Selector is a separate optional control. The FPS Limit is in Visuals; the FOV slider and Texture Quality slider are separate controls there. The Chase Music slider represents existing chase choices. Moving one handle is not proof that another setting changed. Tests should keep the original control's value and position as a negative control.

## Scenes versus code
The source appendix includes 1989's own reader, scene authoring and runtime code. It does not contain the game's original proprietary C#, project, fonts, recordings or audio library. The recorded widget and settings data were read from a pinned release. They are not editable source, a comprehensive API or a substitute for the game's maintainer. The historical `original-port/` work concerns the PC release, with diagnostic builds and different input paths. Do not import its method names or performance numbers as if they described Mobile 1.3.3.

# resolution | Predict the winning effect before signing
Treat slots as independent named resources. Scan enabled mods from the top of the library to the bottom. At the first valid claim to each slot, record a winner. Other enabled mods can still win other slots. A disabled or fully shadowed mod remains visible in the library; its label or icon is not proof it was selected. Library artwork is descriptive, not a game effect.

```text
Order    Enabled  Requests                  Effective result
A        yes      gravity=.5                gravity A
B        yes      gravity=2, saturation=2   gravity already won; saturation B
C        no       intro=20                  no intro change
```
Move B above A and sign again: gravity is now 2 and saturation remains 2. Disable A without moving anything and the same two winners remain. Disable B and sign: A wins gravity; saturation falls back to stock. This is per-setting precedence, not merging JSON object properties or combining numeric multipliers. Two menu mods do not automatically merge their button lists.

## Old projects and minimum editions
An old player may know the ZIP format yet reject a newer effect. Modern player rows bind exact download bytes, a family and a minimum compatible edition; legacy discovery and explicit adoption are handled separately. Do not publish a feature that requires the next player on a legacy feed that cannot express that requirement. If a pack no longer appears as an update, compare the installed family, version and player edition before re-importing files.

## The three most common false positives
- A player update installed correctly, but you opened the previous signed game without signing again. Inspect the library and install the new game copy in place.
- Two mods both changed the same setting; you are testing the lower one. Use Mod details to identify the winner, then simplify the stack to one mod and repeat.
- You changed a `.1989project` or raw JSON but imported the previous `.roto`. Build to a new filename, inspect the manifest and record its digest. Changes to the work folder do not rewrite an already published archive.

# file-contract | Read a ROTO archive without trusting its name
A ROTO 1 file is a deterministic ZIP envelope for data. The distribution is not a nested project folder and has no executable entry point. A pack can carry artwork, short text and JSON objects understood by a particular host. No `.cs`, `.dll`, `.dex`, arbitrary file paths, JavaScript, WAV or OGG are accepted gameplay callbacks in the standard pack format.

## Source versus payload
Source contains `roto.json` and `overlay/…`. The root archive entry is `manifest.json`, written by the compiler. The compiler sorts the payload entries and records exact byte lengths and SHA-256 values. The UTF-8 bytes of a JSON newline are part of that length; changing a line ending can change the digest. The bundle identity is in the ZIP comment, not in the list of effect files. Do not attach your own post-build archive comment or let a ZIP editor remove it.

```python
# Inspect your own built pack. Does not extract or execute files.
import hashlib, json, zipfile
from pathlib import Path
p = Path('Practice-1.0.roto')
with zipfile.ZipFile(p) as z:
    manifest = json.loads(z.read('manifest.json'))
    print(manifest['id'], manifest['version'], z.comment.decode('ascii'))
    for row in manifest['files']:
        data = z.read(row['path'])
        assert (len(data), hashlib.sha256(data).hexdigest()) == (row['bytes'], row['sha256'])
        print(row['path'], len(data))
```
This snippet is a readback for a small pack you just built, not a hardened importer for arbitrary uploads. The production archive reader has independent size and path limits. A digest proves consistency with known bytes; it is not a cryptographic endorsement by the named creator. The catalogue additionally binds a particular family, release and immutable asset to an approved row.

## Fail in the right place
The raw container writer knows which file types and paths fit inside ROTO. The project editor checks whether the supported player can consume those slot payloads. The Android host checks again; it must not trust desktop validation. A repeatable unknown-slot ZIP can be structurally sound and still useless. For a real deliverable require both the byte-level and in-game tests.

# recipes | Combining effects without making up actions
Build one behavior at a time. To get a meter that starts visible, include `overlay/hud/performance.json`. To offer a button that toggles it, include a menu button with `toggleStats` and no `value`. To change saturation, use the initial saturation slot, a runtime `setSaturation` button, or both if you want a start value and a reversible user control. These are game-local display operations, not system-wide filters.

```json
{"title":"Practice","buttons":[{"label":"Warm up","action":"setSaturation","value":1.5},{"label":"Original color","action":"setSaturation","value":1},{"label":"Show or hide meter","action":"toggleStats"}]}
```
The menu handle and buttons are host-owned. Their placement is not the stock Unity title canvas. A `label` such as MUSIC, SHOP or Continue changes the displayed words only. Renaming `toggleStats` to `playMusic` is not a feature addition. It changes the request to an unsupported action and should fail validation. Likewise, adding a field named `callback` to an existing valid object does not give it a native event.

## Values versus presentation
- Gravity is a validated multiplier of world gravity. Test an actual physics body; animations and scripted player controllers may not reflect the same multiplier.
- The global clock changes the simulation clock. It does not increase the number of distinct presented frames per second and is not a remedy for a hot phone.
- The intro slot scopes acceleration to the loaded intro/restart interval. It restores the baseline at control. Disk reads, Android launch, shader compilation and the Unity logo are different phases.
- No Start Credits changes the startup playlist. It does not remove the game's author attribution from the game or make file I/O run fifty times faster.
- Add Gold is a bounded action on the separate local game. Test with the intended game open. It is not a remote currency endpoint, paid entitlement or instruction to edit another app's private saves.

## Split a brief into tests
For “brighter with an FPS readout and an easier landing,” define three independent checks: color on/off at a fixed menu scene, changing buffer-derived numbers during play, and a comparable falling physics object. State your frame cap. Do not call the whole bundle broken because one behavior has no observer; report which effects won and which outcomes were actually seen.

# spawn | Separate Granny spawn selection from Item Preset
The pack family requests exactly four fixed room names. It supplies neither world coordinates nor a scene path. The player builds a separate native-style Options slider and uses the selected stop when entering the run. It must not replace the stock Item Preset listeners or change item distribution. Use an unchanged preset value when comparing all four stops.

```text
1  Basement      basement
2  Living room   living-room
3  Bedroom       bedroom
4  Middle floor  middle-floor
```
The stable 26.16 handoff used separate Files import, four games entered in order 3, 1, 4, 2, playable HUD/Pause, then disable and sign again to restore the original layout. A separate non-shipping observer measured the actor against the expected markers. Production player proof used no actor observer. Together these address two questions: can a user finish the flow, and did the actual actor start in the selected area?

## The changing caption in 26.17
In the 26.17 signed game the selector rail was 79 px below Item Preset at 1440 × 720. Each stop showed one room name: `Granny spawn (Bedroom)` at stop 3, for example. Stops 3, 1, 4 and 2 were played; turning the separate selector mod off and signing again restored the original bundle. The recipe activates the added control on Play, not while the title is still loading. It is the player's scene recipe that changes; editing a library label, applying a different icon or reinstalling only the old `.roto` cannot shift a rail in an already installed game.

## Useful acceptance photos
At every stop capture the entire Options surface, not just the new text. Check that there is only one room caption, no neighbouring caption outside the rail, no clipping of the longest room name, and visible gaps to the adjacent Item Preset and Continue controls. Hold the preset unchanged. Enter an actual run, observe a moving game and open Pause. Disable the selector, rebuild and confirm both standard Options and a normal game start. A slider screenshot is a layout test; it is not a spawn-location test.

# boot | Credits, the Unity wordmark and real loading time
Stock Mobile 1.3.3 contains an authored three-entry startup playlist. The first sprite has an empty recorded name and a 2 s duration. The other entries are `DVloperskylt3` at 2 s and `OmGiCredit_GrannyProjects` at 3.5 s. No Start Credits 1.0 omits the latter two; it does not make the stock engine wordmark disappear. In 26.18, pack 1.1 adds a local loading screen during startup. In the 6 Hz cold-launch comparison the wordmark matched 9 stock frames, 0 with Credits alone, 0 with Credits and Stats, and 10 with Credits turned back off. That is a presentation change, not faster engine initialization.

## Why a shorter playlist is not fifty times faster loading
Several things can overlap: Android creating the process, Unity starting, texture or shader work, a minimum splash display and the first menu frame. A 2.00 s authored interval divided by 50 is 0.04 s. It may not control the engine's own minimum display or total title-ready time. The 26.17 recipe requests the shorter surviving entry without accelerating the global game clock. The 0.04 s entry was read back in the signed game. At six samples per second, the Unity mark matched eight stock frames and ten modified frames; neither a skip nor a visible fifty-fold reduction was observed.

## How to test it
```text
Stock: force-stop -> launch and record -> first recognized Unity frame -> two credit artworks -> visible interactive title
Signed: force-stop -> launch and record -> compare the same regions and intervals -> visible interactive title
Read back installed playlist separately. Keep original build and save, device size and sampling cadence fixed.
```
Use the stock recording to locate the wordmark; compare actual pixels against that control instead of declaring absence because OCR failed once. A missed frame at six samples per second cannot prove no splash appeared. Separate “no credit artwork in these captures,” “wordmark matched,” “time between first and last matched frames” and “time until Play responded.” Each is a different measurement. Repeating a cold launch is more useful than extrapolating a single fast second launch with warmed caches.

# performance | Delivered frames, heating and touch response
Performance Stats attaches to the signed game's delivered image stream. The displayed FPS is a whole-number presentation of an interval average; the milliseconds are the average elapsed time per delivered buffer over that observation window. Neither number comes from the configured cap. An Android display refreshing at 120 Hz can still show many repetitions of a slow game's last image.

```text
Five timestamps (ms):   0   16   32   64   80
Intervals:                 16   16   32   16
4 intervals / .080 s = 50 delivered FPS; mean interval = 20 ms.
The 32 ms interval is still a stutter. Do not average four instantaneous FPS values instead.
```

## Useful comparisons
Keep the same Performance Stats pack enabled on both sides; if it introduces overhead, both sides pay it. Use the same game, edition, sign key, screen size, FOV, visible scene, cap, texture settings and input route. Read the stock FPS Limit caption after moving it. A rightmost handle or `vSyncCount=0` is not evidence that the game selected Unlimited. On Mobile 1.3.3 the observed captions, left to right, are FPS Limit (V-Sync), (30), (60), (90), (120), and (144). These were read from all six matched stock Visuals frames in Android check 51810586409. Neither V-Sync nor 144 means uncapped. Use 144 for a highest-stock-limit comparison and label it as such. A genuinely uncapped comparison needs a build with a separately verified uncapped setting; even then GPU, CPU, compositor, display or thermal policy can limit the delivered frames.

Use repeated A/B/B/A runs and keep raw producer timestamps, visible meter samples and the duration of each take. Discard setup/loading time only according to a rule chosen before measuring. Count stalls in the observed gameplay window. For aggregate FPS add delivered intervals and divide by total time. Report median and p95 frame times, sample counts and the longest interval as well as FPS. A smoother p95 is useful even if a 60 Hz display cannot show a higher average.

## GrannyOptimized — player 26.17 contract
`overlay/graphics/render-budget.json` with `{"profile":"mobile"}` selects a bounded, reversible player recipe, not an arbitrary tuning script. Download GrannyOptimized 1.0 separately from Mods; the GO library art identifies the pack. It is not bundled in the player or an update for another family. Fixed DPI requests a 240-DPI render target and avoids forcing the Android window or display to a different user density. Quality-tier edits limit LOD and texture work, disable LOD cross-fading and soft vegetation, and cap particle collision raycasts. The original tiers already had shadows and antialiasing disabled; listing those as wins would misrepresent the stock input. Lower detail and sharper LOD transitions are tradeoffs.

The touch path requests unbuffered dispatch for a touchscreen gesture and still forwards it exactly once. This avoids writing an input polling loop or simulating taps. It cannot guarantee lower end-to-end latency on every device. Disabling the mod and signing the same game again should restore the stock quality fields. Do not combine a clock change or an FPS cap override with a test meant to isolate rendering work.

## What the tested player delivered
On the exact 26.17 player, four Day 1 gameplay windows kept Performance Stats on and the stock selector at FPS Limit (144). In order: A1 off 2.16 FPS / p95 486.43 ms; B1 on 2.22 / 478.11; B2 on after a cold relaunch 2.28 / 465.48; A2 restored 2.11 / 500.66. Summed intervals divided by summed elapsed time: 2.13 FPS off and 2.25 on (+5.4% on this software renderer). All observed intervals exceeded 33.3 ms. The median tap-to-observed-Pause time did not improve. These figures are not handset FPS, battery savings or a physical latency measurement. The earlier +8.4% rehearsal used another player build; do not pool the windows.

## Measuring the phone, not the emulator
An API 34 software renderer is useful for reproducible game UI and buffer observations, not estimating an A56's battery drain or surface temperature. For sustained handset measurements, record model, refresh settings, charge state, starting thermal state, room conditions, game area and route. Test identical lengths with rest between runs. An uncapped run may produce more frames and more heat, even if the work per frame goes down. Use uncapped measurements for headroom; choose a sustainable cap for everyday play.

For perceived input delay, film a repeatable gesture and the first visible resulting change with an external high-speed camera. Count frames and convert using the camera's actual frame rate. Repeat; summarize the distribution and include measurement uncertainty. An adb tap followed by a matched Pause screenshot gives a useful functional upper bound including adb and capture delays, not touch-to-photon latency. Stop a session if Android reports thermal stress; do not disable protection.

# music | Case study: Custom Theme Songs
Brief: put MUSIC immediately to the left of SHOP using the stock-looking title UI. Let the player add a Granny theme and a separate chase track. The imported chase choice should be selectable inside the native Options selector. An enabled custom theme should win even during Holiday mode. Turning custom music off must restore the correct original music without deleting the user's choices.

## What exists today
The 1.3.3 Shop advertises “Custom Chase Music Option”; an observed stock listing costs four in-game coins. The ordinary Options hierarchy includes `UI/SecondPart/ChasesSlider` with an authored 0–3 whole-number range. The recorded captions name default, 1.7.9.3, Granny 2 and Granny 3. This is evidence of named choices. It is not evidence of a file picker, accepted audio formats, arbitrary user tracks, a fifth stock slot or playback of a user file. Do not change purchase flags, require someone to buy an item for a diagnostic or claim “custom” proves support.

The current `overlay/ui/menu.json` can create a draggable local menu, not a sibling in the title's native horizontal layout; it only knows three bounded actions. The compiler does not accept audio payloads. A file called `overlay/music/chase.ogg`, a string extra `action=playSong`, or renaming a WAV to `.roto` will not make the game load it. A green Android Files selection inside a separate application is not the game playing that music.

## Divide implementation responsibility
- Title owner: add a MUSIC button and a modal managed by the source game's title controller, or a newly audited host recipe for this exact stock version. Clone visuals, anchors, focus/keyboard treatment and scaling; do not reuse SHOP's purchase callback. Check left-of-SHOP fit in both narrow and wide safe areas.
- File owner: on explicit Add theme or Add chase, ask Android's normal document picker for one audio file. Only read the selected URI. Validate a size bound, actual codec/container, decoded duration and channel count. Copy to game-private storage transactionally or retain a granted URI with a clear missing-file fallback. A filename is not permission to read it forever.
- Selection owner: preserve the four original choices, normal unlock rules and the user's last stock selection. If designing a new option, model “custom” separately from original integer choices. The native caption and actual routing must refer to the same selection; extending a slider maximum without extending its consumer is a broken UI.
- Playback owner: the same music controller that handles scene changes, chase entry/exit and seasonal music must make the final decision. An independent looping Android player would layer music over the game's chase and ignore pause, volume and lifecycle.

## A reference decision table, not a shipping slot
```text
Custom toggle   Context              Valid selected track        Desired result
Off             Any                  Either                      Stock resolver (includes Holiday)
On              Chase / stock pick   Any                         Selected stock chase
On              Chase / custom pick  Valid custom chase          Custom chase
On              Chase / custom pick  Missing or unreadable       Last valid stock chase
On              Not chasing          Valid custom Granny theme   Custom theme, even on Holiday
On              Not chasing          No valid custom theme       Stock resolver for this scene
```
Selection and storage are different. Turning the toggle off should release active custom playback and restore the stock resolver immediately, not erase track choices or set Holiday mode to false. Turning it on should keep stock volume, mute, fade and pause behavior. A failed decode must not replace the last good track; cancel must not change state. Device storage URLs and a song's filename need not be sent to a website or published with the pack.

## Example resolver for a maintainer-owned Unity project
```csharp
// Illustrative source for an editable game, NOT a script the 1989 player accepts.
// stock() is the game's real resolver for this context, including seasonal rules.
static AudioClip Resolve(bool enabled, bool chasing, bool customChaseSelected,
                         AudioClip theme, AudioClip chase, Func<AudioClip> stock) {
    if (!enabled) return stock();
    if (chasing) return customChaseSelected && chase != null ? chase : stock();
    return theme != null ? theme : stock();
}
```
This function is deliberately pure. The real controller supplies decoded clips, applies fades, audio focus and pause, checks that callbacks still belong to the active scene, releases replaced clips, and asks the UI to re-render. It does not poll the filesystem each frame. If an older decode finishes after a newer selection, discard the stale result. When a stock event starts Holiday music, it must consult the same resolver; repeatedly stopping a separate stock source is not equivalent.

## Prove playback, not just an attractive menu
Use two own-rights test files with distinguishable content. The probes in the appendix produce a soft ascending phrase and a descending phrase. Record (1) stock theme and chase, (2) imported rising theme outside a chase, (3) descending track chosen in native Options during an actual chase, (4) the theme still winning in Holiday mode, (5) toggle off with stock Holiday and chase restored. Then cancel a picker, remove a previously selected file, pause/resume, relaunch and revisit Options. Confirm there is no doubled audio and no loss of stock choices. Do not release a `.roto` for this design until there is a compatible player with a bounded new contract and actual playback proof.

# new-slot | Extending 1989 when there is no existing slot
Start with a feature contract, not a class name. Identify the user-visible change, exact stock edition, the data the author needs to supply, who owns its lifetime, and the behavior when the file is absent or invalid. Delete every proposed key that the user does not need. If the feature cannot be implemented without arbitrary callbacks, do not expose those callbacks as a workaround.

```text
1. Stock control: identify an authored object or documented game-side interface.
2. Capability: implement one bounded consumer in the host, not in a .roto payload.
3. Input: validate types, allowed values, bytes and conflicts in the editor AND on Android.
4. Assembly: match the exact stock input; compose with the other winning recipes.
5. Runtime: test launch, change, pause/resume, repeated use, sign with effect disabled.
6. Distribution: independent versioned pack, minimum player, immutable reviewed bytes.
```
Stock UI nodes can have object references, persistent listeners and inactive ancestors. Be deliberate about which objects you clone and which references you preserve. Distinguish an add-on label from the stock label controlled by an existing game script. A stock-style widget with the wrong listener can look perfect in a screenshot and still change another setting. Compare the original preset, Continue, Back and game start with and without the new control.

## Write a negative test for each new freedom
If you add four room IDs, try missing, duplicated, reordered and unknown rooms. If you accept a boolean, reject the string `"true"` and integer `1`. If a key selects a named profile, reject extra clocks, arbitrary filenames, URIs or field offsets. If a new mode keeps saves, exercise the same Android game identity before and after an update. If a previous edition cannot run the effect, do not send it that release offer.

# diagnosis | Diagnose a failure without destroying the installation
## “I imported the file but nothing changes”
Verify the visible mod title, creator, version and enabled state. Check Mod details for skipped slots. Confirm the player recognizes the exact source version of Granny and that you approved Android's update for the *game* after signing. Open the correct signed game, not stock. Observe the action in its proper context: intro acceleration belongs to loaded intro, not the Unity splash; spawn belongs to Options followed by a real run.

## “Android wants to install a new app, not update”
Stop before proceeding if an in-place update was intended. Compare package name, global versus isolated game, player installation and signing history. Two copies with similar visible names may use different game IDs or keys. A settings file is not a keystore. A separate preview is not an upgrade to the permanent stable package. Keep the old installation until you understand which one owns your saves.

## “The meter didn't move”
The meter's position is in the local game host supplied by the player. The descriptor does not contain coordinates. Record the player version, sign again with Performance Stats enabled, and check the game that Android actually updated. Compare the letters FPS on equal-resolution captures, not left edges of strings with different digit counts. 26.15 moved the meter two physical pixels right; 26.16 kept that position; updating the same installed game from 26.16 to 26.17 moved those glyphs two physical pixels up with no further horizontal offset.

## “The title appears stuck”
First distinguish a visible but unresponsive game from Android Home, another activity, a dark transition, or a real title. Record which foreground package you saw, whether Play responds, how long you waited, whether the game remained alive, and whether a completely plain signed copy behaves differently. Do not call an Options reference image proof that your signed game reached Options. Do not clear saves or reinstall everything just to make a test green.

## “My mod builder gave me only a spec”
Specify the installed player edition, a single observable goal and a reproducible test. Ask for a source tree and actual compiled `.roto` when the slot exists, or the specific missing consumer if it does not. Require a distinction between built, imported, applied on a phone and published. Give the builder this full text download; it includes the working writer and tests, not a separate short prompt. A sensible answer to a new capability may require a player change before a useful pack can exist.

# handoff | Record a reproducible result
```text
Game version + exact base digest:
Player edition + package:
Mod name, version, family, .roto digest:
Device, display resolution/density/refresh, renderer:
Other enabled mods in order, winning slots:
Global vs isolated game, Android Install or Update:
Baseline action and captured result:
Enabled action and captured result:
Disable + re-sign + restored result:
What was NOT measured:
```
For Performance Stats add the actual visible FPS Limit text, the time window, how many intervals were observed, whether the result is emulator or physical handset, and the raw series. For room selection add an Options capture at each stop, evidence that Item Preset stayed fixed and four real launches. For credits add cold-launch recordings, sampled wordmark/credit matches and title-ready times. For new audio add in-game recordings during the actual state transitions, not a video of a file browser preview.

Prefer an exact revision link and an artifact name over “latest branch” when sharing a result. Source, package, installed APK, public download and player update are distinct artifacts. An emulator run does not promise identical battery life or input latency on a phone. If a measurement did not pass, include the observed failure; never substitute a predicted time, a configured cap or a screenshot from an older player.

# target | Which code do you actually have?
Before giving an AI a mod brief, identify the build it may change. “Granny” can mean the shipped Mobile 1.3.3 APK, the 1989 player that builds a local copy, or an editable Unity project. A class with the right name in one of them does not imply a callable method in the other two.
## Find the shortest route to a test
- Existing `.roto` effect: start with the complete example projects and the stable slot reader. Match the exact path, value type, minimum edition, priority and disable behavior. Build the smallest changed pack and sign the game before adding art or a website listing.
- New stock UI: read the stock widget inventory, the title author and the room author. Identify the exact scene, GameObject, component type, listener and target that will do the work. A serialized Button is not code that can open Files, decode a mesh or persist a setting. Prove navigation and the receiving side separately.
- New runtime behavior: decide where it runs. The manager can choose files and prepare a sign. The local Android game host can respond to Android lifecycle or battery events. Unity owns bones, animation, collisions, raycasts and the active scene. Putting C# into the pack does not move the work into Unity.
- Android player 26.18+: the sign-time TEXTURES chapter and Lab files describe a separate stock-game adapter. Do not mix it up with the owner Unity importer or the stable 26.17 player.
- Game owner with the editable project: start with TEXTURES, then the four owner-source chapters. These contain the picker, mesh builder, rest-rig exporter, visual author, component wiring and engine test. They are intentionally separate from the public player contract.
- Historical gameplay code: the PC source chapters contain every maintained file under `original-port/unity/source/` at the cited revision. There are complete files and named `.cs.inc` fragments. They are useful for questions about touch ownership, views, doors and inventory in that diagnostic lineage. They are not Granny's entire game, the Mobile 1.3.3 project, or a replacement for missing actor AI, scenes or animation assets.
## Give the next developer a falsifiable brief
```text
Target game and edition:
Distribution: ordinary .roto / new player / editable game project
User action -> receiving component -> state change -> visible result:
Exact supported slot or named missing consumer:
Keep unchanged (including off path):
First negative test (what would a fake implementation also pass?):
Positive test in the actual target, with before/after values:
Inputs you own; files and evidence to return:
```
For a skin, “GLB imports” is the wrong final observation. Ask for the selected visual on the walking and attacking actor, identical collision probes, and restoration after choosing Original. For a moved button, press its former location as well as the new edge. For an updater, distinguish “a version is available”, “these library entries were replaced” and “Android installed the re-signed game.”

# textures | TEXTURES: change Granny’s visual, not her hitbox
The requested interaction is a button with stock menu art labelled TEXTURES → Android Files → choose a compatible 3D model → see that model on the existing animated Granny. Public 26.17 cannot do this from a `.roto`. There is no model payload slot or installed game-side mesh importer. Renaming a GLB, listing a new JSON action, or adding a button that does nothing will not create one. The following path is for someone who controls an `editable Unity game project`. It does not require recreating Granny's behavior.
## Put the replacement at the rendering boundary
A `SkinnedMeshRenderer` draws vertices using its bone transforms, inverse bind poses and per-vertex weights. An Animator or Animation component drives those transforms. A collider is a separate component. Swap the renderer's `sharedMesh`, preserve the existing `bones`, `rootBone`, material and actor hierarchy, and do not move, rescale or replace the enemy GameObject. Enlarging a renderer's local culling bounds avoids a disappearing visual; it is not an instruction to enlarge a collider. If a particular game script regenerates collision from renderer bounds, test that separately.
## Assemble the owner build
- Use Unity 2022.3, uGUI, and an Android build with minimum API 28. Save the files from the four “Editable Unity: TEXTURES” chapters at their named paths. Put `Runtime/`, `Tests/` and `Editor/` under Assets. Android only: put `SkinDocuments.java` in `Assets/Plugins/Android/` as a Java source plug-in. If Java minification is enabled, keep `app.buffer.roto.SkinDocuments` and its public methods. The Python tools run outside the game.
- Copy a neutral menu Button with the stock normal, pressed and disabled art into a free slot. Remove its old persistent listeners; do not clone Play's navigation or Shop's purchase action. Change its child label to TEXTURES. Attach `TexturesButton`; assign a status Text if desired. The button creates or reuses the persistent `1989 Textures` service. For direct-to-house test scenes, create that service before the actor is enabled. An optional Original button calls `GrannyTextures.Restore`.
- Attach `GrannySkinTarget` to the living skinned renderer, not the ragdoll, an ending scene model or the enemy root. The menu can be in a different scene. Selection at the title is pending; acceptance happens when that exact renderer can supply its original bind poses. A file with the right bone count but the wrong rest pose must not replace a good skin.
## Build two real input files before trying a custom model
Select the living renderer in the editable project. Use Tools → 1989 → Export selected visual’s rest rig. This exports names, nearest deforming parent, inverse bind and local rest matrices, not Granny’s original triangles, textures or animation clips. If you have the pinned mobile APK rather than the editable original rig, save the two Authoring Python files beside one another. Install the ordinary asset reader and run `python Authoring/mobile_rig.py granny-legacy-v1.3.3.apk skin-rig.json`. It checks the original digest, reads the live renderer and bind poses, and writes only a rig descriptor. To install the reader: `python -m pip install UnityPy==1.25.4`. This is a way to author compatible inputs without the source project; it does not add an importer to the stock game.
Then with stock Python 3.11 run:
```sh
python Authoring/build_skin.py skin-rig.json narrow.glb --probe narrow
python Authoring/build_skin.py skin-rig.json wide.glb --probe wide
python Authoring/build_skin.py skin-rig.json my-visual.glb --geometry my-visual.json
```
The first two commands generate visibly different articulated prisms on the chosen rig. On the actual 39-joint mobile rig, Android asset check 51835895672 produced two 936-vertex, 65,996-byte GLBs with distinct geometry. The third is for your own art: supply an object with `vertices` and `triangles`. Each vertex needs `position` (XYZ in the renderer's right-handed, Y-up rest space), `normal` (unit XYZ), `uv` (UV0) and `weights` (one to four `[jointName, weight]` pairs summing to one). Triangles are zero-based triples. New filenames prevent accidental overwrite. Copy the resulting GLBs to Files; do not wrap them in a `.roto`.
## If you use another exporter
Use one embedded GLB 2.0, one uncompressed skinned indexed primitive, explicit triangle `mode: 4`, float positions, normals, UV0 and four weights, unsigned byte/short joints and indices, and explicit float MAT4 inverse binds. Max 8 MiB, 60,000 vertices and 60,000 triangles. Bake the vertex positions into the target renderer’s rest space; the loader does not instantiate scene transforms, import an Animator or load an external URI. It reflects Z, fixes winding, maps joints by name, compares converted inverse binds, validates indices and normalizes valid weights before making a new Unity Mesh. One existing material uses the existing atlas; changing the UV map changes which part of that atlas appears. This profile does not import a new material, PNG, expression rig, animation or arbitrary FBX.
## Prove the gameplay contract
1. In a disposable owner build, record stock walk/turn/attack with the original visual. Identify the live renderer, animation controller, roots and colliders; save the same fixed world-space ray or overlap probes for comparison.
2. Press TEXTURES and cancel. Open it again, select `narrow.glb`. A pending or successful file read is not success. Reach the living actor and check the accepted visual actually follows both upper and lower body motion. Repeat with `wide.glb`; the silhouette must differ.
3. At the same pose, repeat the collision probes; compare collider instances, transforms, shapes and observed hits. The larger-looking mesh must not reach the player sooner. A frozen mannequin or a new enemy with copied settings fails.
4. Test wrong bind matrices, an unknown joint, bad weight, invalid index, truncated GLB, an oversized document and Files cancellation. Keep the previous accepted visual. Cold launch with the accepted skin, then restore Original. Check a separately spawned ragdoll explicitly before promising it also changes.
The included Play Mode contract uses two bones, deliberately reversed joints, a real AnimationClip and `BakeMesh`. Generate its Resource with `python Tests/make_skin.py Assets/Resources/RotoTestSkin.bytes`. Run `VisualContract.SkinnedVerticesFollowOriginalBoneAndColliderStaysPut` in Unity Test Runner. One tip-weighted vertex should move 0.75 units while a root-weighted vertex and the capsule stay put. Unity run 51835731353 passed that test, including selection of a second visual, failed import retaining the accepted file, rebind from disk and restoring the original. This is a different test from an Android Files round trip or Granny's actual attack.

# control-case | Better Controls: from a screen coordinate to the real button
Public 26.17 uses the stock positioning experience and resets its six position flags and axes on a new sign. Player 26.18 adds a separate Better Controls family, not a hidden setting in GrannyOptimized. Its declarative slot is `overlay/controls/editor.json` with the single value `{"editor":"better-controls"}`. Older players do not gain an editor by importing that file. Use the three-pack authoring files for this slot; the older Practice writer only knows its documented editions.
## Trace one move end to end
1. Pause → Controls Positioning is `UI_Elements/SettingsOpened/RebindB`, not one of the buttons inside the old chooser. The first-party author follows the listener that opens the positioning panel. The working game routes that entry to a named editor in the manager. A library entry can open the same draft.
2. Six families are positionable: movement stick, pause/settings, crouch, primary interaction, drop and use. A family can control several mutually exclusive gameplay objects. Don't resize the child and the parent twice, or move the preview while leaving the real `Button` and `HeldUI` behind.
3. Select and drag to move. Tap the percentage header to switch scale and opacity; reset restores the selected property. Apply to all copies only that property, not one control's coordinates to the other five. A transparent tile remains selectable in the editor. The tray can be moved out of the way. Cancel should leave the saved profile alone.
4. Save for next sign, sign and install. The working implementation is not hot reload. It stores normalized centers and relative appearance in the manager; the signed scene uses anchors, pivot and local scale on the gameplay roots, plus graphic alpha on descendants. Off restores the stock bindings; no second Android gameplay touch surface is needed.
## Don't confuse the profile and the player's save
The stock game writes `CustomizedJoystick`, `JoystickX`, `JoystickY` and corresponding names for the five other control families. Its sensitivity slider writes `sensitivity`. Those are Unity preferences; Better Controls drafts are manager data. A global in-place game update should retain the game ID, signing identity and these values. On one 1440 × 720 Android re-sign run the stick moved from (210,522) to (414,462), remained there through a cold launch and was found at (413,462) after re-sign; the chosen sensitivity thumb remained at x=566. These are observations in a disposable signed game, not pixel coordinates to hard-code on another screen. A cold launch alone tests the wrong thing. A matching document alone also tests the wrong thing: move the slider away, import the older document and read the real thumb again.
An editor preview is not a hit test. In working-run 51836175459 the Pause centre moved from (63,60) to (1070,455) at 163% size and 70% opacity. A tap at the former location stayed in gameplay; a tap 50 pixels right of the new centre opened Pause. Re-entering the editor retained the position. The check then stopped while returning to the player; that run does not establish the later off/restore or document-import steps.

In player 26.18 a saved global editor draft adds a named `betterControls` object to `1989.global.settings/2`. Each of Joystick, Settings, Crouch, Main, Drop and Use has normalized X/Y, size, opacity and a moved flag. A v1 document does not contain that section and should leave the draft alone. Export through Global settings file, change the draft, import, then sign and install to apply a restored layout. Re-sign an older global game with a supporting player before transferring v2. The stock-position and sensitivity test is separate: a full cold export comparison includes `Preset`, not just the sliders you can see.
## Measure latency without promising a fake number
The working Android host requests unbuffered touchscreen dispatch for every signed game on touch-down. This does not introduce another timer and is not a GO, Better Controls or user opt-out setting. The OS, sensor, Unity input/update cycle, GPU, compositor and display still exist. A 120 Hz display has an 8.33 ms frame period; a 60 Hz display has 16.67 ms. A pointer can arrive just after a frame deadline. A universal maximum of 1 ms from touch to visible response is not achievable here. Record the hardware, refresh rate, sample size, measured stage and tail, not just the fastest tap.

# evidence-map | Read the result, not the feature name
## Did GrannyOptimized give lots more FPS or cool the phone?
On the selected Android 14 emulator comparison the elapsed-time-weighted result was 2.13 FPS off versus 2.25 on, about +5.4%. That is a small gain on a very slow software-rendered scene, not a large phone FPS result. The observed pause response did not improve. No physical phone temperature, watts or sustained thermal throttling was measured. Do not promise colder hardware. Use the same real phone, scene, cap, brightness, charging state, room temperature and repeated counterbalanced runs for a cooling comparison.
## What “heat” on screen means
The working Performance Stats host reads battery temperature in tenths of a degree Celsius from Android and, on supported versions, the OS thermal-status category. “Battery 35.7 °C” is not a CPU or GPU die reading, nor a guarantee that the case feels that warm. Unknown/missing readings must not display zero as a measurement. An emulator fixture that changes 31.6 → 35.7 and reads the UI establishes formatting and refresh only. It is not a heating experiment.
## Is a mod update installed?
“Update available” is discovery. “2 mods updated” with old → new revisions is a completed library replacement, not an APK offer. A fresh mod, a stale file and a failed download must not be counted as updated. A previous persistent receipt may remain visible until dismissed; Details identifies its revisions. Sign and install the game again to use the updated winning mods. Updating the player itself is a separate operation. Working-run 51836175459 used Files to replace an installed, disabled Better Controls 0.9 with 1.0. Re-entry still showed the receipt; dismissing it did not turn the mod on.
## Did Made with Unity disappear?
Shortening the first playlist entry and removing two authored credits did not remove the Unity wordmark on public 26.17. The 1.1 No Start Credits path on player 26.18 puts a dismissible local loading screen over startup until the colored game scene is ready (with a timeout). It is not a 50× engine clock. For a visible claim, record a cold launch from before the first frame to a matched, interactive title. Identify the wordmark in the stock recording, then search the signed recording at the same cadence and location. Require both a positive stock control and no signed matches, plus the restored off path. A faster time to title or an empty playlist is not this test. In boot subtest 51833811268, the wordmark matched 9 stock frames and 0 of 78 signed frames at 6 samples/s, with Stats enabled. Both reached the title. The later global.settings observer in that workflow failed; this subtest did not publish an update. A later cold comparison in 51835823900 found 8 stock matches, 0 of 79 with the mod and Stats, 10 of 95 after switching the mod off, and 0 of 65 with the mod alone. Play from the solo title opened Options. This was a working-host subtest before the separate 1.0 → 1.1 pack replacement, not a passing settings check or a 50× speed measurement.


The 26.18 source device check (51953310687, second attempt) identified the wordmark in 9 stock samples, 0 with Credits 1.1 and Stats, 0 with Credits alone, and 10 after turning Credits off. The first attempt never matched the unmodified stock title. These recordings compare visibility at 6 samples/s; they do not measure a phone’s engine loading speed.

# mobile-textures | Choose a Granny model on player 26.18
If you have player 26.17, update the same 1989 installation first: 26.17 does not implement this slot. If you control an editable Unity project and want an immediate visual change, use the owner chapters. The Android 26.18 slot has a different contract: choose in Files, then sign and install a new game copy. The GLB is not an APK, a texture PNG, a `.roto` payload, or a new AI for the enemy.
## Which files go where?
1. Download the separate `TEXTURES.roto` from the mods page or rebuild its exact inputs in the three-pack chapter. Its entire effect is `overlay/actors/granny-visual.json` containing `{"profile":"living-granny"}`. It selects code already in player 26.18. It does not contain a model or a script.
2. Export the Mobile 1.3.3 rest rig with `Authoring/mobile_rig.py` and make `narrow.glb` and `wide.glb` using `Authoring/build_skin.py` in the owner source reader. Or supply your own geometry on this rig. Use the existing material’s UV atlas. For this Android slot the limits are 1 MiB, 1,024 vertices and 3,072 indices (1,024 triangles), not the larger owner-importer limits. No external textures, additional meshes, animation clips or replacement bones are loaded.
3. Import the `.roto` in the manager; leave it enabled. For this layout turn off Better Controls, menu subtitle, scoped intro and room selector first. The manager should refuse an unsupported combination rather than silently switching another mod off. Sign and accept Android’s install prompt. Keep the original installation.
4. From the signed title, press TEXTURES and choose a `.glb` in Android Files. Cancel first; the current choice must stay selected. Try `narrow.glb`. A selection receipt records a private draft for this global or isolated game. It does not mean the visible Granny changed. Return to 1989, sign and accept the game update. Start a run and find the living actor. Repeat with `wide.glb`; try an incompatible file between good selections. A rejected file must leave the previous selection intact.
5. For the stock appearance with the button still available, choose Restore original, then sign and install. To remove the button as well, disable TEXTURES and sign again. There is no need to clear saves. This experiment does not target the separate ending or ragdoll renderer.
## Why not replace the shared mesh?
On this pinned game, the live and ragdoll renderers point to the same source mesh. Editing its vertices in place would change both. Instead the author appends a private bounded mesh, retains the original bind poses and materials, and redirects only the live renderer’s mesh reference when a valid choice is present. Remapping by joint name and verifying inverse binds allows a differently ordered joint table but refuses a different rest rig. Geometry is reflected into Unity’s axes; triangle winding and UVs are converted too. No collider is derived from the requested size. With no accepted selection, the renderer points to the original mesh.
## What evidence do I need?
Stock check 51838789490 at aee7a0d allocated mesh 867, kept mesh 588 unchanged and identified only the living renderer for redirection. The ordinary layout edits six archive blocks; the disposable camera layout edits ten. The camera was framed from 39 joints on original layer 10; no existing script or layer had to move. That is an asset check, not a sighting of a skin in gameplay. The accompanying device test reads the installed game, checks original components, and uses a camera attached only in a disposable test fixture. Its blank-geometry control must show background rather than another character or wall. Narrow and wide must each animate and cover measurably different areas. Look for the completed Android run, restore and off observations before calling this an installed-game result. Identical collision components still do not measure attack reach: compare contact at the same poses in controlled play before making a reach claim.

# engineering-handoff | A change request, from the player's tap to a tested mod
## Start by identifying the consumer
For the supported Android player, begin at `1989/android/app/build.gradle.kts`. The modstudio source set combines shared Android classes, the title builder, the player-specific classes and the generated recipe directory. The distribution and rehearsal transports are different source sets. A green rehearsal can verify installer and UI behavior but its package and signing key are not an update for the public APK. In the TXT, search `BEGIN SOURCE:` followed by a path from the next chapter. Read the named file's declared UTF-8 byte count, not up to the next blank line. The newline immediately before `END SOURCE:` is framing, not part of those bytes.
- A pack for a supported behavior contains a manifest, data files and a family UUID. `PackageFormat` verifies the container, `Packs.validate` verifies each effect, `Packs.stack` selects the winner, and `StudioPlan` applies the first-party implementation. A valid file with no consumer is not a new feature.
- The Android studio is not the signed game. An editor preference saved in the studio is invisible to Unity unless there is a verified bridge. A mutable gameplay setting belongs in the installed game or in a game-authorized transfer; never suggest reissuing the player APK to change it.
- An editable Unity project can implement a MonoBehaviour, attach it to a prefab and rebuild. A code-free mod imported by the released player cannot add a C# class, load a new native library or start another app of its choice. If your requested behavior needs an unsupported receiver, implement it in the authorized host first. Supply an honest compatibility message for older players.
## Example: a control editor you can actually use
Start from the six gameplay families, not the mock screen: Joystick, Settings (Pause), Crouch, Main, Drop and Use. Main and Use have mutually exclusive objects. Move each family root once; multiplying the scale again on its descendants changes text and hit bounds twice. Preserve the joystick handle's local transform. Treat opacity as visual: unless the design explicitly says otherwise, a transparent control remains touchable. Keep an outline in the editor so it can be recovered. Normalize centers to the play area, not the phone's full portrait screen. Test safe-area changes, different aspect ratios, overlapping controls, two held pointers, pointer cancellation, reset, cancel and changes to all controls.
A visible new gear is not a moved Pause button. Save a baseline with the stock HUD. Move the control far enough that old and new regions don't overlap. Enlarge it. Resume on the same installed APK. Press the old center (Pause must not open); press outside the old radius but inside the enlarged control (the actual Pause menu must open). Repeat after a cold launch. Record the installed base APK digest before editing and again after both tests. Do not re-sign, install, clear data, inject controls on behalf of the application or accept a screenshot of the draft. A re-sign test answers a different question. Separately observe what disabling the mod restores and whether a global-settings export/import preserves the intended fields.
## Where is the implementation, and which version uses it?
The released 26.18 editor redirects the Pause action to the Android manager. It never wrote into the live Unity scene: it saved a build preset and the next game installation carried those baked values. In the newer stock adapter in the source volume, `hud_recipe.py` preserves the original Positioning button and its enabled writer. Moving a control with that native menu is a gameplay setting. Editing an advanced manager build preset is still a different operation; resizing the stock Mobile HUD from this preset is not a live save.
For an authorized editable Unity build, copy the `game-editor` source group verbatim. Bind `LiveHudLayout.playArea` and its six `families` to the real run-scene root RectTransforms after the stock preference reader sets their positions. Set the pause action to `LiveHudPanel.OpenEditor`. The temporary handle moves the bound transform; graphics and the real Button raycast rect travel together. The service scales each original root once and modulates its CanvasGroup, so original partial opacity and nonuniform scale are retained. Save commits in the game's private PlayerPrefs. Cancel, reset, close, disable and fresh scene binding have separate code paths. The README in the volume includes the scene lifecycle and Play Mode test instructions. These are real C# implementations, not a claim that the original Mobile APK compiles new source on import.
## Example: composing a visual with scene mods
Use the exact stock digest and the resolved feature set. Produce the final subtitle/intro/room/HUD scene layout first. Resolve the new mesh object ID against the resulting shared asset bank; never assume the first unused stock ID is still free. Re-locate persistent title, clock and geometry parameters after every splice. Write a directory from actual final bank sizes. Check the bytes at each expected parameter, reject overlaps and budget overflow, keep unrelated original blocks compressed, and keep observation cameras out of shipping builds. Test the standalone key and all nonempty composition keys. On Android choose a model, install, open the actual TEXTURES picker on the modified title, use the room selector, reach gameplay, then disable and compare the restored bundle. A subtitle in a screenshot crop is not part of the TEXTURES button. Use independent witnesses for the two features. On Android rehearsal run 51976181252 at c1d49e1, all six enabled mods signed together. The complete button mask matched the reference at IoU 0.9991, the picker opened, the installed copy used private mesh 881, the third room stop and gameplay Pause worked, and turning everything off restored the exact stock bundle with the same signer. This test did not change the bytes of the released 26.18 player.
## Example: adding a mod to the website and the phone catalogue
`1989roto/tools/catalogue.py` reads the exact issued archive. Keep the immutable release URL for existing clients and record ID, bundle UUID, version, bytes, digest and required player. Add the human card (author, title, category, description and icon). The candidate site generates `/packs/<sha256>/<filename>` and publishes a separate copy of the actual bytes. The native catalogue joins metadata to the reviewed release, lists disabled or not-yet-downloadable items honestly, and downloads to private temporary storage. Never treat a moderated landing page or an editorial revision number as an archive or a mod version. A release with no website card is not a website publication.
Compare every installed row, including ones that are off or shadowed. A matching title is not identity. Use the declared family or an exact reviewed legacy fingerprint. Report a different or unavailable website version without downgrading anything. Verify length, digest, manifest, slots and identity before committing a new revision directory. An unsuccessful download must leave priority, switch state and installed game unchanged. Exercise fresh install, in-place update of an off row, same version, locally newer version, same title/wrong family, obsolete player, truncated download, stale community approval and offline re-entry. Never force the user through a browser and back through Files for an in-app Install action.
## Hand an AI a reproducible brief
State the targeted game/build, the installed player edition, the APK owner, the minimum compatible player, the exact mod family or the request for a new one, and what tap or visible gameplay result must change. Identify the negative control: what must remain untouched while enabled, and what disabling restores. Ask for the smallest supported data edit first, then separate the authoring, player, runtime and site changes. Require an executed test and record of which APK/pack it exercised. For missing proprietary source, request it from the rights holder; don't relabel a reconstruction or an untested sample as the original game.

## Example: release a website-only pack without breaking older phones
Keep the previously issued `updates` and `playerUpdates` arrays readable by their original clients. A site-only file has no GitHub mirror unless one actually exists. Register its family, revision, minimum player, byte count and SHA-256 in `web/src/collection.json`; bind its presentation to `siteMods` and its byte record to `siteUpdates`. The only file URL in this group is `/packs/<exact digest>/<simple filename>.roto` on the configured website. In the development player, use Add mod → Published mods, search or select a category and tap Install. Install changes the private library, not the installed game or the contents of Downloads. The website also serves the same bytes to a browser with JavaScript off. Preserve the older URL for existing release clients.
For a pre-UUID family use the reviewed old manifest, not a title match. As a historical example, compare Legacy: Granny 1.0 with `Legacy-Subtitle.roto` 1.1: the subtitle bytes are unchanged; the reviewed old fingerprint authorizes adoption into the stable bundle. A different local subtitle with the same name is not eligible. Classic Wake instead has a new ID and bundle so the older speedrun effect can coexist with Fast Intro. The four reference packs are deliberately absent from the Granny effect dispatcher, even when a reference also contains a subtitle. These examples are no longer offered through Published mods. Removing a listing does not remove a player’s own imported file. The Layout Test and Morning files in CI are test inputs, not additional releases.
## Extending gravity rather than just repackaging it
To request a gravity setting, compare the requested multiplier against `projects.py` and `Slots.kt` first. A value of 0.5 already works: one JSON file is sufficient. If you need 0.75, changing the source JSON alone is a negative test: both validators must reject it today. In a new host edition explicitly add the finite value to the compiler and Android allowlists, and extend the offline authoring checker. Read `world-settings/fields.py` and `StudioPlan.bundle` to see how the audited stock float is located and multiplied. Do not let the JSON name a scene offset. Test new player with old and new packs, old player with new pack, disabled restoration and two gravity packs at opposite stack orders. Time a repeatable fall with fixed launch height and fixed scene clock; frame count or screen brightness alone is not a gravity measurement. Only after the new player exists should the catalogue advertise that pack’s higher minimum.
