# Bring the archive online

**First, replace test-mode Realtime Database rules.** Paste `database.rules.json` into the Rules tab for `modsfor1989-default-rtdb` in `europe-west1` and click **Publish**, or deploy just the rules from the extracted companion root. Saving this file to GitHub does not change Firebase. Before making previously used branches public, inspect/back up existing `catalog` and `announcements` data. Do not put passwords, network identifiers or pending submissions in them.

```sh
firebase login
firebase deploy --only database --project modsfor1989
```

## What signup needs

Email/Password must be enabled on **modsfor1989**, `1989.ro.to` authorized, and the **new database rules** deployed. Basic new-user profile creation uses Auth + RTDB directly; a browser cannot set roles, edit the creation time, or save a password in a profile. New names are 4–15 characters, start with a letter and may contain digits/underscores. `buffer` remains reserved. Existing accounts outside the new length range keep their sign-in and existing profile. If a legacy profile is missing, the trusted `syncProfile` callable can restore it. Firebase enforces email uniqueness, including two simultaneous signups for the same normalized handle. A profile write failure is **not** reported as a completed signup: fix rules/config and sign in to retry. Don't create another account.

In the Windows Site Care tool, use the **public web app config** (Firebase console → Project settings → Your apps → Web). Supply JSON for `--firebase-config` or select it at the console prompt. Standard public `apiKey`, `appId`, `projectId`, `authDomain` and `databaseURL` are supported; only the validated project and public fields go in the PR. A service-account file is not a web config. Never send operator credentials in chat or commit them. If Hosting's reserved public init endpoint exists for this project, the tool can read it on your computer instead. GitHub cannot activate your Firebase project.

## Moderation and server-enforced registration policy

1. Use a Firebase project operator account, Node 22, the Firebase CLI and a project with billing and Cloud Functions available. The RTDB URL alone is **not** deployment access. Upgrade Firebase Authentication to **Identity Platform**; the blocking functions for registration and sign-in require it. Enable only email/password. Disable anonymous, email-link and third-party sign-in for this app. Configure password policy (at least 10 characters, enforce), quotas and budget alerts.
2. With public registration closed and before publishing a working client config, provision `buffer@users.1989.invalid` in the Auth console with a strong password controlled by Buffer. Record its **UID**. If test mode or public signup was used previously, do not promote an existing user merely because of their email. Verify ownership, reset credentials and revoke old sessions first. Handle names map to internal Auth email identifiers; the `.invalid` addresses cannot receive email or self-service resets. The operator must verify ownership out of band for account recovery.
3. On a trusted operator computer with Application Default Credentials for this project (not in the ZIP or browser), run `npm ci --prefix functions`. Set `GOOGLE_CLOUD_PROJECT=modsfor1989`, then run `node functions/grant-buffer.js VERIFIED_BUFFER_UID` using the actual UID. It sets the `bufferAdmin` custom claim on the checked account. Keep only this UID in that role. Never grant moderation from a registration form, typed handle, GitHub profile or client write.
4. In Secret Manager, set `ROTO_NETWORK_KEY` using `firebase functions:secrets:set ROTO_NETWORK_KEY --project modsfor1989` and the interactive prompt. Use a new high-entropy random secret from your password manager. Do not reuse a login password, print the value, or put it in source. Both blocking functions use the same key to pseudonymize verified source IP addresses. Rotating the key invalidates prior address matches; plan the migration first.
5. Deploy `firebase deploy --only functions:roto --project modsfor1989`. The Auth blocking functions are `checkRegistration` and `checkLogin`. Verify **both** are registered in Identity Platform's blocking-function settings, and that Identity Platform can invoke them. If your operator lacks the IAM roles needed for deployment or event triggers, have a project admin finish the deployment. **Do not enable public signup on a partially configured deployment.** Confirm `publishRevision` is attached to the named regional database instance.
6. Register a Firebase web app for the project. Put its **public** `apiKey` and `appId` into `public-config.js` at the hosted root and in `web/public/public-config.js` for future builds. Keep the given project ID, region and RTDB URL. Do not add service-account JSON, a PAT, secret or password. Add `1989.ro.to` to Firebase Auth's authorized domains. Publish only over HTTPS and enable **Enforce HTTPS** in GitHub Pages once the certificate is ready. Existing static bundles need no rebuild for a root config-only change. Sign out and back in as Buffer after assigning the role.

## What the backend enforces

- Anyone can read `catalog` and `announcements`. The only allowed client write is the first private profile at the authenticated user’s UID. It requires the matching internal email, password provider, a valid username, server timestamp, no ban, no extra fields, and the trusted claim for the reserved account. All moderation and catalogue writes remain server-only. Unpublished drafts live under `submissions/{ownerUid}/{id}`; owners can only read their own. Role-gated review reads also require Buffer's internal email and the password sign-in provider. All private reads check the live ban list.
- Callable functions independently check Firebase identity, current account state, role if needed, rate limits, field lengths and exact URL origins. The server derives creator identity; a submitted GitHub URL supplies only the avatar. Only `https://karnlinks.pages.dev/` download URLs pass. This origin restriction does not inspect the remote download contents; review linked files and changes manually.
- Accepting a pending revision snapshots it as `live`. A retriable database trigger publishes only the newest approved revision. Rejecting or editing a draft does not change the last approved card. Do not copy the private submission tree into a public branch.
- Account bans disable Auth, revoke refresh tokens and immediately deny private RTDB access via rules. Optional network bans use Identity Platform's observed sign-in IP, **never a client-supplied IP/header**. Only the most recent keyed address per account is retained; the ban operation requires an observation within 30 days. Shared or changing IPs limit what this can identify. The block affects registration and sign-in, not public browsing or another user's already-issued session. Disclose this processing in your privacy notice. Limit access to `private/*`, set a retention/deletion policy and monitor quotas.
- For a mistaken ban, an authorized operator must remove the relevant `bans/{uid}` and, if appropriate, its matching `private/networkBans` entry, then re-enable that Auth account. Other accounts on a shared address may be affected. Never publish the private branches or their keys.

## Checks before launch

Use a separate staging Firebase project for integration checks; change project ID, instance and URL consistently in its copy. Do not test moderation on real users. On a disposable staging account verify registration, reload persistence, sign-out, own submissions, rejection, revision conflicts, approval into the public catalogue, and an edit that leaves the prior public revision unchanged. A non-admin must not be able to load the private queue or call a moderation function. From a controlled test address verify both Auth blocks, not just a disabled browser button. Check guest browsing in a separate signed-out session. Use the emulator rules check below in addition to these tests; it doesn't test production Auth triggers.

```sh
npm ci --prefix functions && npm test --prefix functions
npm ci --prefix web && npm test --prefix web
# With the Firebase CLI and Java 21 installed. This targets a demo project, not production.
# Serve the built site locally on port 4173; use a local Chromium via CHROME_BIN.
firebase emulators:exec --only auth,database --project demo-1989 'node web/check/rules.mjs && node web/check/account-emulators.mjs'
```
