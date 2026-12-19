# Granny: Legacy — Buffer's Mobile Rust Port

Android 7.0+ landscape native port of the [PC v1.0.3 release](https://github.com/bufferclick/captest/releases/tag/v1.0.3). Install `RustLegacy<version>.apk` from [Releases](https://github.com/bufferclick/captest/releases). The mobile release tag is separate from the PC game.

### What runs on the phone

All application code is Rust (`native/src`), loaded directly by Android's built-in `android.app.NativeActivity`. No application Java/Kotlin, DEX, JavaScript, HTML, WebView, Unity player or video player. Rust uses the installed Android display, audio, HTTPS and browser APIs. Gradle, shell and Python are packaging, tests and **offline** asset tools, not app runtime code.

* The first scene drawn is the interactive title. No in-game loading screen, network bootstrap or artificial delay. Android controls its own system launch transition. Theme cutout support and sticky immersive mode fill the entire physical surface; controls and touch regions share one safe-area transform. Bottom controls sit above the launcher’s gesture area without shrinking the hall or title. Extra space moves the title's left/right groups apart instead of stretching the lettering.
* The hallway uses the PC plate and cropped original poses, not a new character design or a real-time Unity simulation. Offline motion compensation removes duplicate samples in the software reference capture. Rust traverses the pose atlas with eased endpoints and sub-frame blending on Android's **display callbacks**, not a 12 fps recording. The title artwork is ready for direct texture upload. Batched glyphs/sprites stay on the GPU until a control or layout changes; compatible swapchains only repaint the moving region. Static panels wait rather than repaint. After the first visible frame, a worker prepares textures for likely destinations (starting with Play → Options); input takes priority over warm uploads. Store inventories and unopened pose pages are not all preloaded. Audio decoders never block the first frame.
* Play → Options → both Visuals pages → Game Tips → final Continue: enter the 3D house on this working branch. Published 1.2.0 remains menu-only. Difficulty, item and seed choices, unlock conditions, store pages, capsule odds, skin inventory, achievement lists and translations follow the PC menu. Advanced changes are a draft until **Apply & Save**. On this branch the Graphics API selects **OpenGL ES** (default) or **Vulkan**. Both draw to the NativeActivity window; a phone that cannot initialize Vulkan returns to GL and shows a notice. DX11/DX12 are Windows APIs and are not offered on Android. PC window mode and resolution are stored preferences; the menu stays fullscreen.
* The public Speedrun.com leaderboard supports categories, subcategory filters, ten runs per page, dates, times and external video links. Game Jolt opens in the browser, not a credential form. Purchases, settings and skins persist in an app-private JSON file; no invented coins, achievements or remote account sync. This release does not import the older WebView's browser-storage profile.

### Touch controls on the working branch (1.4.0-dev)

From the title, choose **Reorder buttons**. Drag a tile in the layout preview, or use the arrows to select an overlapping tile. Size (65–165%) and opacity are per button. The movement pad, Interact, Secondary, Use item, Drop, Crouch, Timer, Game info and Skip intro can be moved. **Pause stays at the safe top left** and cannot be dimmed below 40%.

**Save** keeps the layout; **Save & test** opens it at full size. Hold the pad, swipe an empty area to look, and press actions with other fingers. Pause returns to the title on touch-down. Cancel or Android Back discards unsaved edits, including a reset. Positions are stored relative to the available safe area, not in pixels.

**Save & test** is the control test, not the game. The final Continue button uses that same saved layout in level1. The development APK uses version `1.4.0-dev` / `10400`; it cannot publish the `mobile-1.4.0` gameplay tag. The release workflow attaches the signed `.apk` itself, not a ZIP, when a release version is ready.

### Signed 1.3.0 menu candidate

[Download the ZIP containing `RustLegacy1.3.0.apk`](https://github.com/bufferclick/captest/actions/runs/50522645054/artifacts/17322814995) · [Build and device verification](https://github.com/bufferclick/captest/actions/runs/50522645054). Tested commit `02a7606`, APK 22,975,173 bytes, SHA-256 `0301cd9115bee3798b1ad72f875802e50357d114fd589822b25fa7e7319aa136`. This is an Actions candidate, **not a gameplay release**. Its one-run preview signer differs from 1.2.0; uninstalling a differently signed build removes its private profile.

- Buttons act on **finger-down**, without a hold timer, debounce or second activation on release. Sliders track the initiating finger; profile writes and audio do not block the input handler.
- The item preset slider reads **in order → Random → 1 → 2 → 3 → 4 → 5**. Its position changes, not the meaning of a saved preset. Extra Locks is checked and gray at Hard and above; Dark and Granny are checked and gray on Extreme, Impossible and Hollow. Lowering the difficulty restores the player's optional choices.
- The small green bar at the lower left reports recent **successful frame submissions**, not the selected cap or pose timeline. Static panels show `FPS IDLE` and do not refresh just to update the meter. Continuous animation follows display callbacks; the cap includes 360, custom values up to 1000, and Unlimited. The app requests a matching same-resolution display mode. Android, the panel, GPU workload and thermal policy determine the result. No 360 FPS handset result is claimed.
- To check the **displayed** rate on hardware, leave the title animating. Run `python3 tests/display_rate.py --list`, then `python3 tests/display_rate.py --layer 'EXACT BUFFER LAYER FROM LIST'`. Use the app's active SurfaceView/buffer, not a task or container. This reads actual presentation timestamps from SurfaceFlinger. If the OS does not expose them, use a Perfetto FrameTimeline trace. Record the handset, mode, backend and cap with the result; 360 Hz allows **2.78 ms per presented frame**.

The signed APK passed three API 34 emulator checks, including the GLES → Vulkan → process restart into Vulkan → GLES round trip. The two layout checks also passed language persistence, Android Back, and the first digitizer contact after Home/resume. Numbers below are observations on software-rendered emulators, not claims about phones or gameplay:

| Check | Active driver | 120 title intervals (submissions/s) | Held Play: native DOWN → Options submission |
|---|---|---:|---:|
| 960×540 | OpenGL ES | 29.8 | 44.9 ms |
| 1068×480, cutout | OpenGL ES | 25.9 | 26.5 ms |
| 960×540, before driver switch | OpenGL ES | 26.0 | 44.3 ms |
| Same emulator, restarted | Vulkan | 19.5 | 24.7 ms |

The Options frame was submitted **before** the test released Play. Those times exclude OS input delivery and screen scanout. They are not zero-latency claims.

**Gameplay recovery in progress:** no separate Unity project is required to run the recovery tools. The pinned Windows v1.0.3 release supplied `level1`, the C# field layouts, native gameplay pseudocode, plug-in decision tables and original house meshes. See `docs/pc-reference/gameplay/` and `art/pc/level1/`. The Android game never loads a Windows DLL. The front-door run uses the authored room, 3D collision and ray queries, drawers and doors, real preset item positions, the skinned Granny walk over 842 PC navigation polygons, line of sight, chase, investigation of a dropped item, capture and subsequent days. The front door checks the master key, both nails and the PC lock mask for the chosen version/difficulty. These rules are tested against the original Windows DLL. Other escape routes, arbitrary seeded item graphs, supporting puzzles, original cutscenes and full parity are still in progress. Build prerequisite for the offline level stage: `python3 -m pip install 'numpy==2.2.6' 'pillow==11.3.0'` (in a virtual environment).

**What the walkthrough verifies.** On the host, `staged_walk_entire_run` starts in the bedroom on Easy, preset 1, Extras on, Granny off. It opens the pliers drawer, cuts both circuits, pushes through the upstairs passage, crosses the dining window, fits the winch and raises the hammer in the well. It pulls both nails, unlocks the padlock, uses the remote and leaves with the master key. The driver can inspect the level to plan a route but can only move or operate objects through normal player inputs. This is **not** a claim that every preset is solvable, or an Android end-to-end escape recording.

With **Extras off**, the host walks the following original item placements:

* **Easy, preset 3:** feed the crow, take the pliers during its trip to the plate, cut both wires, unlock the car trunk and pull both nails. The same run places the book, triggers the crawl from the hall, picks up the spider key after its animation event, and opens the cellar hatch. The player retrieves the wheel crank, raises the cellar grille, walks to the winch in the cellar and brings it back to the well. The bucket contains the melon in this preset. Cutting it releases the padlock key, which the player uses at the front door. Finally the player opens the locked cabinet, knocks down the screwdriver with a dart, unscrews the rusty cover and retrieves the playhouse key. Both cogwheels are needed to open the toy lid. The walkthrough takes the master key from it and asserts `Outcome::Escaped` at the front door.
* **Normal, preset 3, Extra Locks on:** the same item layout, but the exit requires all six lock bits instead of three. The player finds the remote, opens the room under the stairs, takes the code to the front door, installs the battery, removes four panel screws and operates the switch. The test checks the lock mask in order (7 → 15 → 31 → 63), two nails and the final escape with the master key. **Extra Locks** does not enable the **Extras** item layout.
* **Normal, preset 4, Extra Locks off:** release the garage passenger door, open the animated glove compartment and take the cabinet key. The player trips the old-house plate, retrieves the hammer, takes off the plank, releases the rusty cover and enters the front-door code. In this preset the book is behind the secret panel; the master key is behind the four-screw cellar vent. The walkthrough opens it and leaves through the front door with lock bits `15`. This does not add a drivable car.
* **Easy, preset 5:** unlock the cabinet and load a dart. A miss against solid room geometry spends the dart and does **not** open the steel door. The player loads a second dart, walks to a clear view through the old-house opening and uses it at the plate. The door stays shut until the player returns to it and opens it. This is a puzzle replay, not a full preset-5 escape.
* **Easy, preset 2:** take the kitchen melon through the window, place it on the cutter and retrieve the **master key**, not the preset-3 padlock key. The test checks that it is unavailable before the blade arrives and is not duplicated by a second cut.

These are host replays with Granny off, not Android end-to-end playthroughs. Neither they nor the signed bedroom checks establish every preset or ending. The standing/crouched camera and controller use the PC clip dimensions; furniture, loose inventory, the grille and other animated parts update their collision and render transforms together.

Both house renderers now reject world batches wholly outside the camera frustum and reuse their camera/prop upload buffer. The host regression projects the culled vertices with the shader matrix to check that no batch crosses back into view. At commit `6121055`, in the initial 16:9, 65° bedroom view it submits 84,778 triangles and skips at least 26,010 more than the former behind-camera test. That is a draw-work count, not an FPS measurement.

Reproduce the staged tests (including those routes):

```sh
python3 tools/stage_level.py /tmp/house-assets
PC_STAGE=/tmp/house-assets/native/house cargo test --locked --release --manifest-path native/Cargo.toml staged_ -- --ignored
```

### Signed gameplay evidence (not a public gameplay release)

[Candidate `5f84e14` and emulator checks](https://github.com/bufferclick/captest/actions/runs/50538863415): the signed `1.4.0-dev` APK (34,008,021 bytes, SHA-256 `07a587554e3af14ec56dc9e9ae54e1a0338ae55fcc943922605da2d5e1616737`) passed packaging for all three ABIs and the GLES 16:9, GLES wide-cutout and selected Vulkan bedroom checks on API 34 x86-64 emulators. Picking up the vase changed 27–32% of the inspected foreground pixels. The 16:9 run also reached capture and Day 2 after dropping it. This artifact used a one-run preview signer. The [separate signed book-room replay](https://github.com/bufferclick/captest/actions/runs/50541724100) installed this same APK on a fresh 960×540 API 34 emulator. Starting with the bedroom book, the driver used the touchscreen to open the bookshelf, put the book on its stand, travel to the hall and return for the released spider key. The key was in hand (`36`) before the cellar hatch and consumed (`0`) at the hatch. Screenshots and the presented-frame trace are in that run's `device-book` artifact. Neither check demonstrates a full Android escape, the later garage changes, or a physical handset frame rate.

### Published 1.2.0

[Download the signed APK](https://github.com/bufferclick/captest/releases/download/mobile-1.2.0/RustLegacy1.2.0.apk) · [Release notes](https://github.com/bufferclick/captest/releases/tag/mobile-1.2.0) · [Build and Android checks](https://github.com/bufferclick/captest/actions/runs/50514213029). This release uses a preview signer; an existing 1.1.0 install must be uninstalled, which removes its local data.

Both API 34 emulator layouts (960×540 and 1068×480 with a 48 px left cutout) passed the menu, language round trip, saved-language restart and Home/resume checks with single digitizer contacts. The median time from a process-cold launch to **both Play and the title being visible** was 7.01 s, versus 17.29 s for 1.1.0 (three launches per build on the same emulator). The first 120 title swap intervals averaged 18.4/s and 22.6/s on the respective software-rendered emulators. A 60 Hz animation timeline is **not** a measured 60 FPS result on a physical phone.

### Reproduce a release build

Use a Linux build host with JDK 17, Gradle 8.9, Android SDK 34, Build Tools 35.0.0, NDK 28.2.13676358, and Rust 1.95.0. The emulator test also runs on Linux.

```sh
export RUSTUP_TOOLCHAIN=1.95.0
rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android
cargo test --locked --manifest-path native/Cargo.toml
tools/build-native.sh
gradle :app:assembleRelease
```

The APK must contain `lib/{arm64-v8a,armeabi-v7a,x86_64}/librustlegacy.so` and no DEX or web runtime. Build & Release APK in Actions runs the model/geometry tests, cross-compiles, aligns (16 KB pages), signs and verifies the release, then actually installs that **signed file** on an API 34 x86_64 emulator. The device matrix checks title motion, the green HUD, a held-down Play contact, difficulty/preset changes, fullscreen at two landscape ratios including a simulated cutout, Android Back, lifecycle and the gameplay guard. It also edits control positions/size/opacity through the touchscreen, checks the saved full-screen hit regions, Pause, Cancel and restart persistence. The Vulkan case applies the driver in the menu, restarts into it, checks the rendered pixels and switches back to GL. Each emulator uses its own physical panel size and the emulated hardware touchscreen. Screenshots and first-swap/title timing are in `device-16x9`, `device-wide-cutout` and `device-vulkan`. For an optional three-launch comparison to an older release, dispatch with `baseline` set to its version (e.g. `1.1.0`). Emulator timing isn't a guarantee about a particular handset.

Bump `mobileVersion`, `mobileVersionCode` and the crate version/lock for an update. Dispatch `build-apk.yml` on the working branch. Set `candidate_only=true` to test and retain the signed artifact without publishing a release. Only a passing build and device test can create `mobile-<version>` with `RustLegacy<version>.apk`; reruns cannot replace published binaries. Configure `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` in Actions for a stable signer. Without these the APK uses a **one-run preview key**: installing a build with a different signer requires uninstalling the previous app, deleting its local data.

### Asset provenance

`native/data/scene.json` is the exported PC `level0` Canvas layout; `art/pc` is source artwork/typefaces. `tools/import_pc.py` verifies and reads the repository's pinned PC archive. `tools/pack_atlases.py NotoSerifSC-Regular.otf` builds GPU sprite and glyph sheets; Chinese glyphs use Noto Serif SC (OFL notice in `docs/licenses`). To reproduce the title motion, run `tools/capture_idle.py ARCHIVE OUTPUT` on a disposable interactive Windows desktop, then `tools/bake_idle.py OUTPUT app/src/main/assets/native/idle` (Pillow, NumPy, OpenCV and etcpak). The normal build uses **only checked-in assets** and the Rust dependency lock; it doesn't launch the PC game or download fonts/art. `docs/pc-reference` contains original menu screenshots for comparison.
