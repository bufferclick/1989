# Mobile 1.3.3 · four stock menu branches

[Device run](https://github.com/bufferclick/1989/actions/runs/51323599245) · [all before/4 s/12 s samples](https://github.com/bufferclick/1989/actions/runs/51323599245/artifacts/17658487528) · [tap coordinates, reference matches, timings and frame digests](menus.json). API 34, fresh emulator, untouched 1.3.3. No manager or test host. Each path started at a freshly launched stock title. Foreground checked before and after each game capture.

| Actual path/input | What the later sample shows |
|---|---|
| [Title → Shop](shop-12s.png) | Page **1 / 4**, zero coins, fixed Grandpa and Extras options, buy buttons, page arrow. No item was bought. |
| [Title → Achievements](achievements-12s.png) | Page **1 / 4**, named goals such as *Safe Start* with prewritten conditions. No create/import action on this page. |
| [Play → tap `[?]`](help-12s.png) | The screen is **still Options**, now with Arachnophobia checked (unchecked in the [original Options reference](../play-menu/after-play-8s.png)). No help page or import dialog appeared at the later sample. Do not describe this as a successful help navigation or as a mod effect. |
| [Play → Continue](continue-12s.png) | **Game Tips** and a second Continue button, not a custom content selector. |

No observed page here asked for a player file or displayed a format/path. This does not exclude other pages or a documented manual folder. The screenshots are the game's actual output, not the separate File Desk experiment. [30-route plan and pass gate](../../../mod-routes.md).

Follow-up: [all remaining catalog pages, the music/seed leads and the next screen after Game Tips](../catalog-pages/README.md).
