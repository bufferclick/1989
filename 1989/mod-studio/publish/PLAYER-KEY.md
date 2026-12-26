# Updates that keep your mods and local game key

Android requires the same package ID and signing key for an in-place update. V3 (`.signed`) was a fixed preview with a discarded one-build key. Keep that installation and any games it signed. Previously issued numbered previews and the retained-key player install **beside** it. Do not uninstall anything to force an update.

**26.12 is already signed on the permanent channel.** [Public APK and update-feed verification](../../checks/results/mod-studio/v26.12/publication.json). Do **not** run first-time setup again for this player. Keep the encrypted backup privately; restoring the same key is different from rotating it. The instructions below are for first setup or recovery, not for installing a mod.

## On Android: Termux (recommended) or Google Cloud Shell

This is for **the owner publishing updates to the 1989 player**. You do **not** need to do it just to use mods or preserve the FOV of a game signed on your phone. Player updates and signed-game updates are two different Android identities.

1. **Check before generating anything.** If the Windows attempt only made a folder and printed `can't open file`, that command did not make a key. If you *do* have an original `player.p12`, keep it: privately restore that encrypted file to `$HOME/1989-private-backup/player.p12` and use `--existing` below. If `ANDROID_PLAYER_SIGNING` is already set in `bufferclick/1989`, **stop**; there is no new key to configure. GitHub does not let you download a secret as a backup.
2. **Pick a private interactive terminal.** In a maintained Termux installation, run the first block. Use Termux's private home, not `/sdcard`, Downloads, or a Git checkout. In your own Google Cloud Shell, skip the `pkg` line: run `command -v python3 gh keytool base64 sha256sum` and install missing tools first (on a Debian-based shell: `sudo apt-get update && sudo apt-get install python3 gh openjdk-17-jdk-headless coreutils`). Cloud Shell login is not GitHub login. Its home is cloud storage; prefer Termux if you don't want signing material there.

```sh
# Termux only
pkg update && pkg install python gh openjdk-17 coreutils
```

```sh
# In either terminal: sign in to the GitHub account allowed to set this repo's Actions secrets.
gh auth login --hostname github.com --web
```

3. **First-time setup only:** paste this block as shell commands, **not** a Markdown link or Python filename. It downloads only the public helper at a pinned revision, checks its bytes, then prompts privately. For a restore after losing the Actions secret, change just the last Python command to `python3 "$helper" --existing "$backup/player.p12"` **before** running it. Never delete a key or generate another to resolve an error.

```sh
(
  set -eu
  umask 077
  tools="$HOME/1989-player-tools/1989/mod-studio/publish"
  backup="$HOME/1989-private-backup"
  mkdir -p "$tools" "$backup"; chmod 700 "$backup"
  helper="$tools/setup-player-key.py"
  gh api 'repos/bufferclick/1989/contents/1989/mod-studio/publish/setup-player-key.py?ref=21e03c302fc161d76ec29999a89377b58624ecbe' --jq '.content' > "$tools/helper.b64"
  base64 -d "$tools/helper.b64" > "$helper"
  printf '%s  %s\n' afa302e088e9f7620d26ae921610db82264ad00c5d01c54eeaa88fa31e690af0 "$helper" | sha256sum -c -
  python3 "$helper" "$backup/player.p12"
)
```

4. On success the helper prints **Configured**. It sets only `ANDROID_PLAYER_SIGNING` and refuses to overwrite a `.p12` or rotate an existing secret. Keep a second encrypted backup outside Termux/Cloud Shell and its password separately in a password manager. Uninstalling Termux removes its private files. **Never send the key, password, authentication code or token to anyone, including chat.** A later stable build must still be signed and tested with this key. Your existing previews stay installed separately.

## On Windows

**Once, on Buffer’s own computer:** install JDK 17 (with `keytool`), Python 3.9+, and GitHub CLI. Sign in with `gh auth login` in your private terminal with permission to set repository Actions secrets. From PowerShell in **`C:\Users\Doue`** (or any working directory), copy the commands below as plain text. The previous `can't open file` happened before key generation: `[setup-player-key.py](...)` is Markdown, not a Windows filename. Creating the backup folder alone did not run the helper.

```powershell
$backup = Join-Path $HOME '1989-private-backup'
$tools = Join-Path $HOME '1989-player-tools\1989\mod-studio\publish'
New-Item -ItemType Directory -Force -Path $backup,$tools | Out-Null
$helper = Join-Path $tools 'setup-player-key.py'
$encoded = gh api 'repos/bufferclick/1989/contents/1989/mod-studio/publish/setup-player-key.py?ref=21e03c3' --jq '.content'
if ($LASTEXITCODE -ne 0) { throw 'Could not download the helper. Check gh auth status in this terminal.' }
[IO.File]::WriteAllBytes($helper, [Convert]::FromBase64String(($encoded -join '')))
if ((Get-FileHash -Algorithm SHA256 $helper).Hash -ne 'afa302e088e9f7620d26ae921610db82264ad00c5d01c54eeaa88fa31e690af0') { throw 'Unexpected helper bytes; stopping.' }
py -3 "$helper" (Join-Path $backup 'player.p12')
```

Already have this player's `.p12`? **Do not delete or replace it.** The helper refuses overwrite. Only if restoring that original `player` key and the secret is missing, use `py -3 "$helper" --existing (Join-Path $backup 'player.p12')`. An already configured secret is left alone. `Get-Command gh,keytool,py` checks prerequisites. The helper needs the repository owner's GitHub access to list/set Actions secrets; it prints “Configured” only after `gh secret set` succeeds.

On Linux/macOS: `mkdir -m 700 -p "$HOME/1989-private-backup"` then `python3 1989/mod-studio/publish/setup-player-key.py "$HOME/1989-private-backup/player.p12"`. Save the password in a password manager. Back up the encrypted `.p12` privately. **Never paste the password, keystore, or a GitHub credential into chat.** The helper refuses to rotate existing credentials and sets only `ANDROID_PLAYER_SIGNING`. It does not touch the daily manager, Game Jolt, the website or the keys phones generate for their game copies.

A player version bump requests a public stable release. CI signs `app.buffer.n1989.player` only with the retained owner key and tests that APK before publication. **If the secret is missing, signing stops.** There is no replacement key or preview release. Later releases must use the same key, a larger version code, and `1989-player-vYY.N` tags. On entry the stable app checks this channel. 26.15 and earlier show the offer after the private download is verified; the 26.16 updater shows **New update available** on discovery and enables **Update** only after verification. Android still asks for confirmation. **⋯ → Updates** can check manually or turn off automatic checks.

For subsequent editions, follow the [automatic stable release and production OTA checks](STABLE.md).
