# 26.14 Android candidate — not a public release

[Player device check](https://github.com/bufferclick/1989/actions/runs/51653090516) · [paired clock comparison](clocks.json) · [device record](record.json) · [artifact provenance](provenance.json).

This candidate is `app.buffer.n1989.player` / 26014, with the same signer as public 26.13. APK SHA-256: `4449f7ed5a32781efc82d9d7e738dde1edaf0ee94f7d9733670387bce0591ad4`. No game APK or signing material is included.

The [library capture](mod-update-badges.png) shows **UPDATE AVAILABLE** on Performance Stats and disabled Fast Intro, not on Legacy: Granny. The rehearsal applied both replacements and inspected the resulting versions and bundle IDs. Order and switches stayed the same. The signed game built with Stats 1.2 showed [changing bottom-left readings in gameplay](performance-stats.png), including [[3.0, 385.8], [2.0, 510.2]]. The second value is frame time, not network latency.

The rehearsal uses runner-owned transport. It is not a public OTA. The separate handoff tests the actual public 26.13 APK, its library and the re-signed installed game. The four-room selector is not in this candidate.

[First handoff](handoff-first.json): the real public 26.13 player kept all three library entries during an offline Android update to these exact bytes. The two signed-game video read-backs passed. In the separate re-sign test, the new game came to the foreground but its title remained too dim to pass the stock title check. That run did **not** establish a complete game upgrade or a public OTA.
