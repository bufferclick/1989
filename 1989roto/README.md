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

Sign up with a **4–15 character username** (letter first, then letters, digits or underscores; case-insensitive). Next choose a password of at least ten characters. Show/Hide is off by default. Firebase **Authentication** owns the login; **Realtime Database** stores the private `{username, joinedAt}` profile at `profiles/{uid}`. Passwords never belong in that record. Registration succeeds in the UI only after the profile is saved and read back. Existing 3–24 character handles remain valid for sign-in.

[Firebase setup and deployment checklist](ops/FIREBASE.md). The database URL alone cannot enable signup. Updating this repository does not enable Auth providers, publish database rules or deploy Functions.

## Build and verify

With Node 22, run `npm ci --prefix web`, `node web/build.mjs --release`, then `npm test --prefix web` and `npm test --prefix functions`. The builder verifies the released APK in `downloads/` against `updates/latest.json`; don't re-sign it. `node web/serve.mjs` serves only `web/dist/`. See `web/check/` for browser and Firebase emulator checks. `python ops/pack.py SOMEDIR` creates a runtime-only archive, not a publisher kit. No operator executable is hosted on the public downloads page.
