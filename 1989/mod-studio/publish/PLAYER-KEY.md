# Updates that keep your mods and local game key

Android requires the same package ID and signing key for an in-place update. V3 (`.signed`) was a fixed preview with a discarded one-build key. Keep that installation and any games it signed. The numbered previews and retained-key player install **beside** it. Do not uninstall anything to force an update.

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

Then request the **first stable player release** from this branch. CI signs `app.buffer.n1989.player` only with the retained owner key and tests that APK before publication. Without the secret it signs a separate preview ID, which is never offered as an update. Later stable releases must use the same key, a larger `26.x` code, and `1989-player-v26.x` tags. On entry the stable app checks this channel, downloads a newer verified APK privately, then offers **Update**. Android still asks for confirmation. **⋯ → Updates** can check manually or turn off automatic checks.
