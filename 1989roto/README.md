# 1989 ROTO

[Downloads](https://1989.ro.to/) · [Mods](https://1989.ro.to/mods/) · [Account](https://1989.ro.to/account/)

The Android manager arranges `.roto` data files. **Stock Granny: Legacy Mobile 1.3.3 does not display the example subtitle.** See the [recorded stock test](https://github.com/bufferclick/1989/tree/arena/8537d727-captest/1989/checks). The Windows download on the site is the mod **compiler**, not a desktop mod manager.

## What belongs here

| Location | Purpose |
| --- | --- |
| `index.html`, `mods/`, `account/`, `admin/`, `assets/`, `art/` | Built pages and browser assets; root stays the downloads page |
| `downloads/`, `updates/` | One versioned manager, one Windows compiler, featured mod and matching feed |
| `web/` | Site source, locked dependencies, browser and account checks |
| `functions/`, `database.rules.json`, `firebase.json`, `ops/` | Firebase backend, access policy and operator documentation |
| `compiler/`, `tools/`, `examples/`, `mods-src/` | Compiler and author sources; not website downloads |

Pages serves `main:/`. `_config.yml` excludes development and operator directories from its build; the GitHub repository itself is public. **Never put a password, admin key or service account in it.** Standalone `web/dist/` is a clean runtime-only tree. Retired ZIP publishers, duplicate executables and obsolete generated chunks are not needed.

## Accounts

Click **Continue with GitHub**. The first sign-in creates a Firebase Authentication account; returning users get the same account. No 1989 username or password to choose. The private Firebase RTDB profile at `profiles/{uid}` binds the verified numeric GitHub ID to the server join time. Creator credit comes from GitHub, not a typed profile link. The admin role also requires a trusted custom claim. Existing password data is not claimed by matching a name or email.

[Firebase activation and testing](ops/FIREBASE.md). The public web configuration is included. Authorize `1989.ro.to`, verify the GitHub OAuth callback and publish the GitHub-aware database rules. Update any deployed password-only Auth hooks. A Pages merge does not deploy Firebase.

## Build and verify

With Node 22, run `npm ci --prefix web`, `node web/build.mjs --release`, then `npm test --prefix web` and `npm test --prefix functions`. The builder verifies the released APK in `downloads/` against `updates/latest.json`; don't re-sign it. `node web/serve.mjs` serves only `web/dist/`. See `web/check/` for browser and Firebase emulator checks. `python ops/pack.py SOMEDIR` creates a runtime-only archive, not a publisher kit. No operator executable is hosted on the public downloads page.

## Signed-game mods and the project editor

For the separate signed-copy route, use [1989 Mod Studio](../1989/mod-studio/README.md), not the stock-game manager on the downloads page. [Ai knowledge.readme](Ai%20knowledge.readme) is the standalone handoff for an AI mod author. [Buffer's Speedrun mod source](mods-src/buffers-speedrun) is a complete example. `python tools/compiler.py` opens **Create new project** (Python with Tk and Pillow); `python tools/compiler.py --project Project.1989project New.roto` builds saved settings. An APK export name, Android launcher name, Android bundle ID and ROTO mod ID are different fields. The Windows project edition is built and smoke-tested [here](../.github/workflows/1989-roto-projects.yml); this does not replace the live site's downloads.
