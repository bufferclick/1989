# Turn on mod submissions

This is a one-time Firebase deployment for `modsfor1989`. Use the Google account you use in [Firebase Console → Functions](https://console.firebase.google.com/project/modsfor1989/functions). The project needs the **Blaze (pay-as-you-go)** plan to deploy Cloud Functions. If you don’t want to enable billing, stop here; switching terminals won’t change that requirement. The script does not change your plan. You don’t need your Android signing key.

## From your Android phone

**1. In Termux**, run this block. It opens a small Debian environment with Node 22 already installed, without rooting your phone. Use a current Termux and PRoot-Distro 5 or later.

```sh
pkg update && pkg install -y proot-distro &&
proot-distro install --name roto-submit node:22-bookworm-slim &&
proot-distro login --isolated roto-submit
```

**2. At the new Linux prompt**, run this block. It uses the public **1989roto** repository, not the Android app repository.

```sh
apt-get update && apt-get install -y --no-install-recommends ca-certificates git python3 &&
git clone --depth 1 https://github.com/bufferclick/1989roto.git "$HOME/1989roto" &&
bash "$HOME/1989roto/ops/submissions.sh" --phone-deploy
```

Open the Firebase CLI’s sign-in link in your phone’s browser. Choose your Google account for `modsfor1989`. Enter the returned code **only in your own terminal**. Review Firebase’s deployment prompts. It deploys just `submitOverlayV2`, `reviewOverlay` and `publishRevision` in `europe-west1`. It does not change database rules. If it asks to delete functions, cancel rather than adding `--force`.

**3. After deployment**, go to [Submit a mod](https://1989.ro.to/submit/) and tap **Check again**. Submit the mod you actually want reviewed. **Pending** in [My submissions](https://1989.ro.to/account/submissions/) is your receipt; it’s not a public listing yet. You don’t need to republish the website.

**Returning to the setup?** Don’t reinstall or clone again. In Termux run `proot-distro login --isolated roto-submit`. Inside, `bash "$HOME/1989roto/ops/submissions.sh" --check` checks the endpoint without sending a mod. Only rerun `--phone-deploy` if deployment is still needed. If your checkout predates these instructions, update it with `git -C "$HOME/1989roto" pull --ff-only` first.

## If you already have the checkout in Cloud Shell

From the `1989roto` directory containing `firebase.json`, select Node 22 (`nvm install 22 && nvm use 22`) and run `bash ops/submissions.sh --deploy`. Use the interactive terminal, not the editor’s output panel. There is no need to do both this and the phone setup.

## If something fails

- **Billing / Blaze required:** check the billing plan for `modsfor1989`. Neither Termux nor another GitHub sign-in fixes a billing requirement.
- **Not authenticated / project access denied:** check which Google account the Firebase CLI signed in. It must be the one you use for this project, not your website’s GitHub session.
- **`--check` reports HTTP 404:** no function answered at the configured URL. Check the deploy output and the `europe-west1` region in Firebase Console. **HTTP 401 UNAUTHENTICATED with site CORS** is the expected response to this anonymous check after deployment; it is not a signed-in test. Other errors do not prove the function is missing.
- **Something else:** share the first `Error:` line and which command printed it, not the full debug log, sign-in URL, tokens, or authorization code.

[Backend and moderation reference](FIREBASE.md) · [PRoot-Distro install and login commands](https://github.com/termux/proot-distro#commands-reference).
