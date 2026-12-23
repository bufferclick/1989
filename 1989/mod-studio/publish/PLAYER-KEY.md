# Updates that keep your mods and local game key

Android requires the same package ID and signing key for an in-place update. V3 (`.signed`) was a fixed preview with a discarded one-build key. Keep that installation and any games it signed. The 26.9 preview and retained-key player install **beside** it. Do not uninstall anything to force an update.

**Once, on Buffer’s own computer:** install JDK 17 (with `keytool`), Python 3.9+, and GitHub CLI. Sign in with `gh auth login` in your private terminal with permission to set repository Actions secrets. From this branch’s checkout, create a private backup folder **outside** the repository. On Windows PowerShell:

```powershell
$backup = Join-Path $HOME '1989-private-backup'
New-Item -ItemType Directory -Force $backup | Out-Null
py -3 1989/mod-studio/publish/setup-player-key.py "$backup/player.p12"
```

On Linux/macOS: `mkdir -m 700 -p "$HOME/1989-private-backup"` then `python3 1989/mod-studio/publish/setup-player-key.py "$HOME/1989-private-backup/player.p12"`. Save the password in a password manager. Back up the encrypted `.p12` privately. **Never paste the password, keystore, or a GitHub credential into chat.** The helper refuses to rotate existing credentials and sets only `ANDROID_PLAYER_SIGNING`. It does not touch the daily manager, Game Jolt, the website or the keys phones generate for their game copies.

Then request the **first stable player release** from this branch. CI signs `app.buffer.n1989.player` only with the retained owner key and tests that APK before publication. Without the secret it signs a separate preview ID, which is never offered as an update. Later stable releases must use the same key, a larger `26.x` code, and `1989-player-v26.x` tags. On entry the stable app checks this channel, downloads a newer verified APK privately, then offers **Update**. Android still asks for confirmation. **⋯ → Updates** can check manually or turn off automatic checks.
