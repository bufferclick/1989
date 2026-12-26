# Does touching the actual title open a subtitle editor?

**No editor or file picker appeared in the reviewed samples.** On a fresh Android 14 emulator, the program tapped a bright pixel of **GRANNY** at `(1075,142)`. After a separate cold launch, it held a bright pixel of the script **legacy** at `(1115,266)` for seven seconds. These are the two [actual mapped title objects](../title-map/README.md), not the version number. The original APK, signer and foreground package were checked. No manager or pack was installed in this run.

| Condition | Original device capture | What appeared |
|---|---|---|
| Starting title | [Before any input](title-before.png) | GRANNY + script *legacy* |
| Tap GRANNY | [6.00–7.18 s from tap command](granny-after.png) | Same menu, no text entry |
| Long-press *legacy* | [1.10–2.03 s into seven-second hold](legacy-held.png) | Same menu during the press |
| Release *legacy* | [12.37–13.29 s from press start](legacy-after.png) | Still no editor, file dialog or added line |
| Positive control: tap Play | [Options](working-options.png) | This ordinary touch actually changed screens |

All five recorded post-input title samples stayed in `com.OmegaMegaGigalIntel.GrannyLegacy`. The GRANNY mask matched at 1.0; the *legacy* mask matched at .993–1.0. In the bounded rectangle immediately below `(880,298)–(1251,364)` there were **0 pixels** at luminance ≥175. That's a check for bright lettering, not OCR or proof of an empty region everywhere; the conclusion also comes from visually inspecting the original frames. These touches do not expose a title edit action. They don't test every possible game event. The [separate pack-offered result](../file-desk/README.md) is where actual document-read counts were observed.

[Run](https://github.com/bufferclick/1989/actions/runs/51335746125) · [all original frames](https://github.com/bufferclick/1989/actions/runs/51335746125/artifacts/17663843783) · [record](record.json) · [verified provenance](provenance.json).
