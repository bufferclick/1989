# Enable mod submissions

`1989.ro.to` serves static pages. GitHub sign-in, a saved creator profile, and a deployed review service are three separate things. Publishing Pages does not deploy `submitOverlayV2`. If the service check fails, **no submission was sent**. Don't create another account, clear data, include credentials in a mod, or make database paths publicly writable.

**For the Google account authorized to deploy Functions in `modsfor1989`:** [open the website repository in Google Cloud Shell](https://shell.cloud.google.com/cloudshell/editor?cloudshell_git_repo=https%3A%2F%2Fgithub.com%2Fbufferclick%2F1989roto.git&project=modsfor1989&show=terminal). In the repository root (the directory containing `firebase.json`), first run:

```sh
bash ops/submissions.sh --check
```

This makes one anonymous, read-only `describe` request to the exact regional callable. It sends no draft, user ID or token. **404** means the URL wasn't found; check **Firebase Console → Functions → europe-west1**. **403**, missing CORS or a transport error are different: check invocation policy, the network and the function logs. A callable **401 UNAUTHENTICATED** response with site CORS is expected when signed out; it proves reachability, not that an authenticated user can submit.

To install the reviewed service, use **Node 22**, an authorized Google account and a Firebase project with billing enabled for Cloud Functions. This operation can incur Cloud Functions/Build/Artifact Registry usage. It does not change your billing plan or grant you permissions. Use Google's own sign-in/authorization in your private terminal; never send a token or service-account key to the site or chat.

```sh
# In Cloud Shell if necessary:
nvm install 22 && nvm use 22
bash ops/submissions.sh --deploy
```

Run this in an interactive terminal. Review the Firebase CLI's retry-billing and artifact-retention prompts; **cancel** if it proposes deleting functions or asks for an unrelated secret. Do not add `--force`.

The helper installs the locked dependencies, runs policy tests, and deploys only **submitOverlayV2**, **reviewOverlay** and **publishRevision** in codebase `roto`. It does not deploy RTDB rules, unrelated functions or authentication hooks, or modify the Android signer. If deployment fails, resolve the reported project/billing/permission issue with the project owner; `Check again` in the browser cannot install a missing endpoint. If an operator deploys from the primary `1989` repository instead, run `cd 1989roto` first.

**Verify in your own account:** open [Submit a mod](https://1989.ro.to/submit/), click **Check again**, and send the mod you actually intend to submit. [My submissions](https://1989.ro.to/account/submissions/) should show the new private **pending** revision with its icon and AI answer. Accept it in moderation only if you intend to publish it. An edit must not replace an approved public listing until approved again. A Firebase emulator run is not a production submission receipt. See [the backend guide](FIREBASE.md) for sign-in, profile and staff setup.
