# 1989 ROTO

[Downloads](https://1989.ro.to/) · [Mods](https://1989.ro.to/mods/) · [Account](https://1989.ro.to/account/)

1989 for Android arranges `.roto` data files and signs a separate game that applies them. **Stock Granny: Legacy Mobile 1.3.3 does not display the example subtitle.** See the [recorded stock test](https://github.com/bufferclick/1989/tree/arena/8537d727-captest/1989/checks). The Windows download on the site is the mod **compiler**, not a desktop mod manager. Neither it nor the Android APK includes mods. Download each optional `.roto` individually from its catalogue page.

## The mod catalogue

The catalogue serves **17 individual `.roto` files** under `/packs/<sha256>/<filename>`. Thirteen are for Granny; four are labelled reference packs for separate readers. The original Speedrun effect has its own Classic Wake family alongside Fast Intro. The previous Pocket Menu listing is removed. Older clients still receive their compatible release feed.

In the new player, open **Add mod → Mod catalogue**, search or choose a category and tap **Install**. Files go directly into 1989’s private library; signing the game is a separate action. On the public 26.18 player use the existing Files import for game mods. The other-host references are not 26.18 signing profiles. The complete TXT restores all 17 author projects and the compiler offline, including the source pack artwork. It contains maintained PC-port code and 1989 source, not the original Mobile Unity project.

## What belongs here

| Location | Purpose |
| --- | --- |
| `index.html`, `mods/`, `account/`, `admin/`, `assets/`, `art/` | Built pages and browser assets; root stays the downloads page |
| `downloads/`, `updates/` | Retained historical downloads/feed. Current immutable releases are linked from `web/src/downloads.js`. |
| `web/` | Site source, locked dependencies, browser and account checks |
| `functions/`, `database.rules.json`, `firebase.json`, `ops/` | Firebase backend, access policy and operator documentation |
| `compiler/`, `tools/`, `examples/`, `mods-src/` | Compiler and author sources; not website downloads |

Pages serves `main:/`. `_config.yml` excludes development and operator directories from its build; the GitHub repository itself is public. **Never put a password, admin key or service account in it.** Standalone `web/dist/` is a clean runtime-only tree. Retired ZIP publishers, duplicate executables and obsolete generated chunks are not needed.

## Reading the field guide

The [field guide](https://1989.ro.to/guide/) has a chapter sidebar on desktop and a **Chapters** menu on phones. Press `/` to filter chapter titles. Chapter and subsection links can be bookmarked. The theme control in the top bar applies across the site: **System** follows your device; **Light** and **Dark** override it for this browser. With JavaScript disabled the whole book remains readable and still follows the system theme.

[Download the entire guide as plain text](https://1989.ro.to/guide/1989-guide.txt) to read offline or give it to an AI. The book covers the supported `.roto` recipes and how to test them. It is not the game's complete source or a guarantee that a new feature works: an unimplemented behavior needs a matching player or game change, and a successful build is not an in-game test.

## Accounts

Click **Continue with GitHub**. The first sign-in creates a Firebase Authentication account; returning users get the same account. No 1989 username or password to choose. The private Firebase RTDB profile at `profiles/{uid}` binds the verified numeric GitHub ID to the server join time. Creator credit comes from GitHub, not a typed profile link. Only the matching GitHub identity for @bufferclick can read the moderation directory and review queue. Existing password data is not claimed by matching a name or email.

[Firebase activation and testing](ops/FIREBASE.md). The public web configuration is included. Authorize `1989.ro.to`, verify the GitHub OAuth callback and publish the GitHub-aware database rules. Update any deployed password-only Auth hooks. A Pages merge does not deploy Firebase.

## Build and verify

With Node 22, run `npm ci --prefix web`, `node web/build.mjs --release`, then `npm test --prefix web` and `npm test --prefix functions`. The builder verifies the released APK in `downloads/` against `updates/latest.json`; don't re-sign it. `node web/serve.mjs` serves only `web/dist/`. See `web/check/` for browser and Firebase emulator checks. `python ops/pack.py SOMEDIR` creates a runtime-only archive, not a publisher kit. No operator executable is hosted on the public downloads page.

## Signed-game mods and the project editor

Use [1989 for Android](https://github.com/bufferclick/1989/blob/arena/8537d727-captest/1989/mod-studio/README.md). The [offline Electron editor](https://github.com/bufferclick/1989/tree/roto-compiler-26.15/1989roto/desktop) builds project folders into `.roto` files. [Fast Intro source](https://github.com/bufferclick/1989/tree/roto-compiler-26.15/1989roto/mods-src/fast-intro) · [low-gravity example](https://github.com/bufferclick/1989/tree/roto-compiler-26.15/1989roto/mods-src/low-gravity). An author can combine only the supported data slots; a valid ZIP is not an arbitrary game plugin. Project title, Android launcher name, game package ID and ROTO mod ID are separate. [Windows build and test workflow](https://github.com/bufferclick/1989/actions/runs/51674859732).

[Read the guide](https://1989.ro.to/guide/) · [Download the entire guide as .txt](https://1989.ro.to/guide/1989-guide.txt). [Fast Intro](https://1989.ro.to/mods/fast-intro/), [Performance Stats](https://1989.ro.to/mods/performance-stats/), [No Start Credits](https://1989.ro.to/mods/no-start-credits/), [Granny Spawn Selector](https://1989.ro.to/mods/granny-spawn-selector/) and [GrannyOptimized](https://1989.ro.to/mods/granny-optimized/) (26.17+) are by [@bufferclick](https://1989.ro.to/creators/bufferclick/). A mod can have a detail page while its player is in testing; it has no download button until its public release is verified. The old Legacy: Granny example is removed from the active website, not from previously installed libraries or historical release records. Existing packs remain readable in the player.

Player **26.18+** supports three separate downloads: [Better Controls 1.0](https://1989.ro.to/mods/better-controls/), [TEXTURES 1.0](https://1989.ro.to/mods/textures/) and [No Start Credits 1.1](https://1989.ro.to/mods/no-start-credits/). Keep an installed Credits 1.0: open 1989 online and tap the mod update count. This replaces the library entry without switching it on or changing the signed game. Sign again to apply enabled mods. For a first install use **Add mod → Choose .roto files**. The Credits page keeps the 1.0 download for players 26.14–26.17.

Each catalogue card opens its own path. Static pages are generated for shipped mods, downloads, guides and staff/creator entry points. For later community records GitHub Pages uses its custom 404 and a validated static reader to restore the canonical path without a fragment. Only approved public data is read; private rows still require the authorized account. New submissions require a square mod icon URL and an explicit generative AI disclosure. The signed-in site writes a private revision directly to Realtime Database; an approved version stays public while its replacement is reviewed. No submission callable or paid Functions plan is required. [Moderation](https://1989.ro.to/moderation/) contains **All submitted mods** and the account directory. Account mod restrictions and server-verified registration-IP blocks are separate. Hearts on curated and community mods are per signed-in account; **Likes** shows the people behind the count. The answer is submission metadata; mod pages do not display a disclosure badge. [Production policy and optional Auth services](ops/FIREBASE.md).

### Mod update records (26.13, 26.14 and 26.15+)

The Android player reads the same `catalogue.json` as the website. From 26.18 it also reads the published first-party `official-mods.json`: one compatible revision per family, even when both catalogues list the same update. The legacy `updates` list keeps a compatible Stats 1.1 for 26.13; `playerUpdates` adds Stats 1.2 and No Start Credits for 26.14. The separate Granny Spawn Selector 1.1 is on playerUpdates only, with requiresPlayer 26.15. The unchanged Stats 1.2 pack draws two pixels farther right after signing with 26.15. It never scrapes a download button or installs an interstitial. Each reviewed release has a persistent bundle UUID, readable mod ID, numeric version, immutable release URL, byte count and SHA-256. A new project gets its own UUID; keep the project/source ID between releases. ZIP member hashes and slot validation still apply after the whole download is checked. The library switches the installed revision without moving the row or changing its on/off switch. Old untagged packs migrate only from exact reviewed manifests, not because their title, creator or game package name looks similar.

A community listing without a reviewed release remains a normal manual download. To enable one: review the **actual .roto** and its ownership against the approved listing. Keep the same listing, author and bundle ID for follow-ups; do not let a submission claim someone else's ID. Mirror those exact bytes as a `.roto` asset under an immutable `roto-mods-YY.N` release in the primary repository. In the primary checkout, run `python3 1989roto/tools/catalogue.py Mod.roto --listing KEY --approved approved-public-row.json --mirror URL` (repeat `--prior OLD.roto` for reviewed pre-UUID versions). Add the resulting record to `web/src/mod-releases.json` through normal site review. Never use private drafts as a public manifest. The phone checks the live public listing's numeric author, revision and landing URL before offering **and** applying a community update; a revoked, changed or unreadable listing cannot update a library. No account token or list of installed mods is sent.
