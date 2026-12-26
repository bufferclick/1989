# Check GO on the phone that actually gets hot

The Android lab's software renderer is not your phone. This is an optional, **local** procedure for a compatible 26.17+ player and the separately installed Performance Stats and GrannyOptimized packs. It does not install a game, unlock FPS, change thermal limits, or send results anywhere. The parser and refusal paths have automated tests; no physical phone result is included in this repository.

## Before you begin

- Don't benchmark a hot phone. Stop if the device is uncomfortable to hold or Android shows a temperature warning. Leave Android's thermal and battery protections alone. You don't need to run this to use the mod.
- Use the same phone, charger state, display refresh setting, brightness, quality selection, room and scene in all four takes. Take off a case or change battery-saver mode **only** if you'll keep that condition identical for all takes. Give the phone time to return to a similar starting temperature between takes.
- Use Python 3.10+ and Android Platform Tools on a computer you trust. Connect exactly one phone by USB, authorize that computer in Android's debugging prompt and leave the cable connected. Disable debugging again when finished. No root or other elevated access is needed. Use the default signed game package, not an isolated clone.

## Four matched takes, about 24 seconds of frames each

```sh
python 1989/optimization-lab/phone_trial.py my-go-trial --limit 144
```

Use a new output directory. On a warm phone use a comfortable cap such as `--limit 60`; don't compare 60 in one take with 144 in another. In stock 1.3.3 the menu's fastest numeric option is **FPS Limit (144), not unlimited**. Keep Performance Stats enabled and follow the prompts:

1. **A1 – off.** Disable GO in the library, sign, and update the installed game. Cold-launch, read the label in Visuals, enter the Day 1 HUD and hold the same view. Confirm the exact label at the prompt.
2. **B1 – on.** Enable GO and sign/install the update. Repeat the same scene, cap and warm-up.
3. **B2 – still on.** Fully close the signed game and cold-launch again. Don't rebuild or change settings. Repeat.
4. **A2 – restored.** Disable GO, sign/install, and repeat. Leave GO off or re-enable and sign once you're done, according to your preference.

The tool temporarily enables only the game's diagnostic `RotoBench` log tag. It checks the installed flags and foreground process, measures between two exact frame markers without clearing any logs, then restores the tag. Close and reopen the game after finishing or interrupting the test. If the phone disconnected before cleanup, reconnect and reboot it to clear the temporary logging property. Older or vendor-modified systems may not expose all the shell readers; a refused run is **not** a zero or a speedup.

Each completed take gets its own JSON: timestamps, delivered FPS, median/p95/worst frame time, count over 33.3 ms, Android thermal status and battery temperature where available. The game setting is manually confirmed, not automatically verified by OCR. The tool does not save a serial number, screen, complete logcat or list of installed apps. It produces `result.txt` only after four complete takes. Compare both on runs with **both** off runs, not just the single fastest number.

## What those measurements can and can't tell you

A shorter p95 means the slow end of frame delivery improved. The battery sensor is not a skin or processor sensor. An unchanged battery temperature over a short trial says little about heat after half an hour, and an FPS increase alone doesn't mean less power at the same cap. Don't extrapolate software-rendered emulator FPS to a handset.

For **physical responsiveness**, film the finger and screen together on a second device in high-frame-rate mode. At the same Day 1 HUD and cap, use the same action (for example Pause). Count camera frames from first finger contact to the first visible response; convert with `1000 × frame difference / actual capture FPS`. Use the capture frame rate, not the slowed playback rate. At 240 fps each camera frame is about 4.17 ms, and both landmarks have uncertainty. Take several taps in each state, report the median and spread, and keep angle and screen location fixed. The automated emulator tap-to-observed-Pause check includes ADB and screenshot matching; it is **not** this measurement.
