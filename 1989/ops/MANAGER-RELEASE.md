# Keep the 1989 manager update-compatible

Android compares the installed app's signing identity to its update. The v26.7 release used a one-build key which CI deleted. There is no in-place 26.7 → 26.8 upgrade with a new key. Keep the original `.roto` files for a one-time **manager-only** reinstall; the stock game does not need to be changed. Never copy an APK signing key out of someone else's app or try to disable the OS check.

Before the first stable 26.8 release, the owner needs a retained manager key. Existing `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and (if different) `ANDROID_KEY_PASSWORD` Actions secrets continue to work. Don't replace working secrets. Without a retained key CI still builds, signs and tests an **installable candidate** but never spends the official version tag or advertises it as an in-place upgrade.

For a new key, use a **private terminal on your own machine** with JDK 17 and `gh` authenticated to an account with permission to manage the repository's Actions secrets. From this checkout:

```sh
mkdir -p -m 700 "$HOME/1989-signing-backup"
bash 1989/ops/setup-manager-signing.sh --new "$HOME/1989-signing-backup/manager.p12"
```

The helper prompts privately, creates an encrypted PKCS12 backup outside Git, and writes **one encrypted GitHub secret** (`ANDROID_MANAGER_SIGNING`) over stdin. It refuses to overwrite either a backup or any existing signing configuration. `--existing` can use an owner-held PKCS12 with alias `manager` and a common key/store password. A different alias or store format can use the existing individual secrets instead. Keep the keystore and password backed up privately; never paste them into chat, commit them, or upload them as artifacts. A backup in an ephemeral terminal is not sufficient.

After configuration, run **1989 Android release** on the active release branch. Only a tested build with the retained key publishes `v26.8`; keep that same key for later editions. If a tested candidate already exists, it is not the final stable APK: do not promote its disposable signature. The build workflow compiles and tests the owner-signed bytes again. No game APK is signed by this workflow.

## What a phone checks

With automatic updates on, 26.8 checks on **each entry**, even if the current connection is metered. It lists the public repo's tag names over HTTPS (Git's read-only ref advertisement), then reads the small `latest.json` **on the numbered manager release**. It does not clone the repo, use a GitHub token, trust a URL supplied by an app, or confuse the game's `v1.3.3` release with a manager edition. There is a bounded GitHub Releases API path for legacy records or transient transport errors. Automatic background work is still unmetered and subject to Android scheduling. Setup has the switch and a manual check.

A newer preview is not an install offer. For a newer stable manager, the APK is downloaded into private storage and checked against length, SHA-256, package, version and installed signing certificate. A verified copy can be reused across entries without downloading the APK again. The user taps **Install verified update**; Android, not 1989, approves the installation. A network error is shown as an error, not “up to date.” The GitHub Actions test-only package is distinct from `app.buffer.n1989`, and its fixture endpoint is not in the distributed manager.
