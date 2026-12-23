# Does the new File Desk pack change the actual stock title?

**No additional `Legacy: Granny` appeared.** We imported the new [Lantern Shift pack](../../../../picker-lab/Lantern-Shift.roto) into the exact signed File Desk that passed the [separate playable test](../../picker-lab/v1/README.md). This time the **Lantern Room test reader was not installed**. We launched the unchanged `com.OmegaMegaGigalIntel.GrannyLegacy` Mobile 1.3.3 APK normally three times on a fresh Android 14 emulator. Unlike the older opt-in ROTO provider test, this offered the winning 14-byte text as a regular read-only Android Files document. Offering a document does not pick it on another app's behalf.

| State on the same device | Later stock frame | Result under the built-in title |
|---|---|---|
| Pack disabled; no offer | [37.08 s from cold launch](01-off-15s.png) | No extra line |
| Enabled; `subtitle.txt` offered | [31.48 s](02-offered-15s.png) | No extra line |
| Disabled again; offer retired | [31.38 s](03-off-again-15s.png) | No extra line |

I compared these unedited foreground frames, not just their hashes. All have the original **GRANNY** and script *legacy*; differences in the animated scene are not a subtitle. The [manager after the enabled launch](file-desk-after.png) shows `buffer.lantern-shift`, `subtitle.txt`, 14 bytes. Its own read-open count was **0 before, 0 after**. That count is evidence about this one file, not visibility into the game. The player did not make a file selection in the game. This test rules out *offering this text and launching stock* as a working method, not every possible music, folder or content feature.

### Followed two leads after the comparison

- Tapping the artwork (not Buy) on [Custom Chase Music Option](music-6-ui.png) left the stock Shop on page 2/4 at the later sample: zero coins, cost four, no picker, format or folder shown. This does **not** tell us which choices appear after a normal unlock. We didn't buy anything or modify currency. [Two optional audio controls and the next test](../../../chase-audio/README.md).
- From the actual room, tapping the gear opened [in-game Options](gear-6-ui.png). Sensitivity, Music, Volume, Timer, **Controls Positioning**, Quit Game, Restart Run, Resume and a Game Info summary; no save-transfer or music-file importer visible on this page. The same 12 non-hidden public directories at depth 1–2 were observed before and after this gameplay/settings visit (excluding Android). Deeper, hidden and player-created folders weren't tested.

[Run](https://github.com/bufferclick/1989/actions/runs/51328495892) · [complete frames including earlier samples](https://github.com/bufferclick/1989/actions/runs/51328495892/artifacts/17661945125) · [stock/manager identity, condition record and digests](comparison.json) · [follow-up inputs and folder observations](follow-up.json) · [verified handoff](provenance.json). Stock SHA-256 `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c`; File Desk SHA-256 `18e33de9fc532931bc1561e1f35db08eee6b0851232d46f9d89da2d83eb6a034`. No game APK, save, injection or cross-app private trace in this handoff.

[Follow-up on Controls Positioning and the version label](../layout-menu/README.md): Controls Management showed built-in controls, Reset and Back, not a file import on the reviewed page.
