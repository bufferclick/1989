# Read a 1989 subtitle in the game's own Unity menu

**For the maintainer of a Unity Android project.** This is source for the missing consumer of `overlay/menu/subtitle.txt`. It is not an APK patcher, a screen overlay, or a new manager. Copying it to Downloads, importing another `.roto`, or changing an APK signature will not install it into the [stock Mobile 1.3.3 build](../../checks/results/mobile-1.3.3/v26.8/README.md). No source project for that mobile release is included here. The historical PC port is a different game build.

## If you play the game rather than maintain it

You don't need to obtain the developer's Unity project, start a blank project, or ask for signing keys. The [supplied 1.3.3 release](https://github.com/bufferclick/1989/releases/tag/v1.3.3) contains the built mobile APK, not its editable menu scene. A PC-style `Mods` folder works **when game-side code reads it**. Android's shared storage and a game's installed application are different places; making a folder in the first doesn't install a reader in the second.

A smaller question for [the game's maintainer](https://gamejolt.com/games/grannylegacy/1011593): **“Does Granny: Legacy Mobile 1.3.3 support loading additional menu text from a player-accessible folder or an in-game import? If yes, could you share one supported example, its location/format, and when the menu loads it?”** If there is such a feature, 1989 can target that contract instead; no Unity project handoff is necessary. If not, the maintainer can integrate the small reader below in their own project and share just a development build. The check is always the actual game menu with the file off → on → off, not whether a folder was created.

## Wire it into the menu

1. In a development copy of **your game project**, merge this folder's `Assets/` into `Assets/`. `RotoMenuSubtitle.cs` uses Unity UI (uGUI). The two files in `Plugins/Android/` are **Java source plug-ins**; in the Inspector include them for Android. The component does not reference the example mod ID or hard-code “Legacy: Granny”.
2. Open the actual main menu scene or prefab. Add a dedicated **Canvas → UI → Text (Legacy)** label directly below the existing title, with an appropriate font, size, anchors and contrast. Leave its starting text empty. Attach `Buffer.Roto.RotoMenuSubtitle` to **that label**, not to the title. It can be a sibling below a TMP label or title image; the script does not replace either. Keep this object active only while the menu is visible. In the [mapped 1.3.3 menu](../../checks/results/mobile-1.3.3/title-map/README.md) the relevant siblings are `UI/FirstPart/GrannyText` (Image) and `UI/FirstPart/LegacyText` (TMP). In a matching **editable source project**, add the new empty label below `LegacyText`; leave both shipped widgets intact. Those object names are not external filenames.
3. In the game's **custom main Android manifest** add the provider query under `<manifest>` and the two opt-in declarations inside the existing `<application>` **after wiring the label**. Merge with existing elements; do not replace the activity or permissions. These declarations need no storage, networking, display-over-other-apps or special access permission.

   ```xml
   <queries><provider android:authorities="app.buffer.n1989.overlays" /></queries>
   ```
   ```xml
   <meta-data android:name="app.buffer.n1989.ROTO_API" android:value="1" />
   <meta-data android:name="app.buffer.n1989.MENU_SUBTITLE" android:value="true" />
   ```

4. If minifying the Android build, add `-keep class app.buffer.roto.RotoSubtitle { public static *; }` to the project's user ProGuard rules: Unity calls these methods via JNI. A custom activity handling warm starts must keep its current Intent updated (`setIntent(intent)` in `onNewIntent`, as well as normal Unity lifecycle forwarding). `Refresh()` is public if your menu has a custom show/new-intent event. Otherwise the component refreshes on enable and resume, and restores the authored label on disable or pause.
5. Build and sign your **own development variant** normally. Use a disposable device or a distinct development application ID; do not replace the installed stock game or its saves. Pair this build via **1989 → Setup → Identify from APK**. An eventual production update belongs to the game's publisher. Once an integrated game is installed, toggling or replacing subtitle mods changes data: **no rebuild or re-sign per mod**.

## What happens at launch

The component looks up the current 1989 launch ID, opens only the winning subtitle via Android's read-only content resolver, and decodes at most 384 UTF-8 bytes / 96 Unicode code points. No file browsing, dynamic code or redirects. Invalid text, no manager, no enabled resource, a direct launch or an unpaired host leaves the authored label alone. Rich text is off for the loaded value. The component attempts the manager's receipt **after** the label has gone through a frame with nonculled, nonempty text, not when it merely obtains a stream. The provider still checks the paired caller and current launch/stack. This is a host report, not an independent screenshot.

## Test at the right layer

- `check/LineChecks.java` tests the actual released text, UTF-8 bounds, malformed input and plain-text semantics.
- [Android reader check](https://github.com/bufferclick/1989/actions/runs/51129987033): the disposable `app.buffer.readercheck` client compiles the same Java source as the Unity adapter. It uses Android Files and the **released, signed manager**, compares direct vs managed launch, read-only vs explicit confirmation, and disabled fallback. All four passed on Android 14. It is **not** a Unity render or a stock-game test. No APK from this check is distributed.
- **Required game acceptance test:** on the maintainer-built mobile game, use fresh main-menu launches with the mod **off → on → off**. Capture the actual foreground game for each: `GRANNY` + built-in *legacy* only; the same title plus an additional **Legacy: Granny** directly underneath; and then the original title again. Try returning to the menu and switching apps. Record the game's version, signer and APK digest separately from stock. Never substitute an API client, screenshot of 1989, or a receipt for these three game captures. This last test has **not** been run on an integrated Mobile 1.3.3 build.
