# GitHub sign-in for 1989

Visitors click **Continue with GitHub** once. The first successful OAuth sign-in creates a Firebase Auth user; subsequent sign-ins return to the same Firebase UID through the linked numeric GitHub user ID. No site password, username form, public email, repo access or token paste. Do not sign a real user in for an automated test.

## Put the site online

1. In **[Firebase Authentication → Sign-in method](https://console.firebase.google.com/project/modsfor1989/authentication/providers)**, enable **GitHub**. Keep its OAuth client ID and **client secret in the provider settings only**. In the corresponding GitHub **OAuth App**, set **Authorization callback URL** to the URI Firebase shows: `https://modsfor1989.firebaseapp.com/__/auth/handler`. It is **not** `https://1989.ro.to/account/`. Add `1989.ro.to` to **Authentication → Settings → Authorized domains**. Disable password/unused providers for this GitHub-only installation after reviewing any existing accounts. Don't authorize random preview domains.
2. **Before inviting users**, open the [Realtime Database](https://console.firebase.google.com/project/modsfor1989/database) → `modsfor1989-default-rtdb` → **Rules**. Review and publish the supplied [`database.rules.json`](../database.rules.json). Alternatively, from the companion root: `firebase login` then `firebase deploy --only database --project modsfor1989`. Back up existing data first. Never leave the database in public test mode. The public catalogue and announcements must not contain secrets or pending submissions.
3. Deploy the updated Functions below for **submissions and moderation**. The previous callables reject GitHub sessions, and old password-only Auth blocking hooks (if installed) will reject the sign-in itself. Replace them **before** switching the front end. Basic GitHub sign-in and private profile creation need only Auth + the database rules if there are no blocking hooks installed.
4. [The GitHub sign-in PR is merged](https://github.com/bufferclick/1989roto/pull/2). Both `public-config.js` and `web/public/public-config.js` already include the project's public Web SDK config. No `SETUP` step, admin key or other credential belongs in the browser. GitHub Pages serves `main:/` over HTTPS; merging a PR does **not** deploy any Firebase rules or functions.
5. Open `/account/` in a fresh browser window. Click **Continue with GitHub**, approve the app on GitHub, and return. Check that your GitHub identity appears under Firebase Authentication and your private profile under `profiles/{uid}`. Reload, sign out and sign back in: same UID, ID and join date. If the browser blocks the popup, allow it for this site and retry. If consent succeeds but the page says the creator profile wasn't confirmed, check the live rules/ban state, then click **Retry profile**. Do not register a duplicate account.

## Profile recovery

**Signed in with GitHub** confirms Authentication worked. Do not register again, change OAuth providers, or make `profiles` public. **Member since** and **My submissions** appear only after the site reads a matching private record at `profiles/{Firebase UID}`.

- **Still waiting**: the database check continues. A late success opens the desk automatically. If the connection failed, reconnect and click **Retry profile**; this refreshes the Firebase session token, not the GitHub consent screen.
- **Database denied access**: check the actual [Realtime Database Rules](https://console.firebase.google.com/project/modsfor1989/database/modsfor1989-default-rtdb/rules), not Firestore or the Authentication providers. A Pages update does not publish rules. Also check account bans and legacy data; a denied read is *not* proof the profile is missing. The app will not try another path to read it.
- **No profile / creation not confirmed**: the site normally creates the record under the supplied create-once rules. If the read is permitted but the first write is denied, it rechecks for another tab's creation, then can ask the deployed `syncProfile` callable to initialize only that verified caller. It still requires a normal private read-back. A deployment using the [supplied rules](../database.rules.json) doesn't need Functions for this step. A server-managed installation needs the updated callable, not one that requires an existing profile to create one.
- **Saved account needs review**: check the UID, linked numeric GitHub ID, join date, and any pre-existing profile/submissions as an authorized operator. Do not delete data, relink by handle/email, lift bans or grant staff to fix a profile.

### Upgrade the old 1989 rules (no website redeploy)

If `/account/` shows **PR #4** and **no profile / creation not confirmed**, the page read an empty private profile, the transaction was denied, and the callable did not confirm creation. That message does not identify the published policy. The old password policy with only `.read` at `profiles/$uid` produces this exact result. Prove which rules are actually live rather than changing Auth or repeatedly editing the site.

As the Firebase project operator, [open the source checkout in Cloud Shell](https://shell.cloud.google.com/cloudshell/editor?cloudshell_git_repo=https%3A%2F%2Fgithub.com%2Fbufferclick%2F1989.git&cloudshell_git_branch=arena%2F8537d727-captest&project=modsfor1989&show=terminal). From its root run:

```sh
bash 1989roto/ops/profile-setup.sh --upgrade-profile-rules
```

Use an up-to-date checkout; authorize Google's own prompt if asked. On `modsfor1989-default-rtdb` in `europe-west1`, this compares the **whole** published policy. It replaces only the exact old read-only/password policy or the previous PR #4 policy with the [current rules](../database.rules.json), then reads them back. It does not publish from `ops/rule-history/`; those are comparison fixtures. Unknown/shared rules are left alone. As with a console publish, schedule an exclusive rules edit: the API does not provide an atomic rules lock. Only private `profiles`/`submissions` policy changes; public catalog/announcement access is unchanged. Legacy password sessions no longer read those private paths.

It then checks the Auth provider binding for @bufferclick and reports a short status (missing/valid profile, blocked account, or legacy data) if the operator also has read access. It **does not** create, delete, transfer or unban an account, grant roles, or touch any drafts. If the recorded status allows a first profile, click **Retry profile**; **Member since** confirms the normal client creation and read-back. If using the Rules editor instead, publish the **whole root `database.rules.json`**, never a history snapshot; rerunning the command with already-current rules only verifies and diagnoses them.

### If the database was never set up

Use a Google account authorized for `modsfor1989`. Verify the `modsfor1989-default-rtdb` instance exists in `europe-west1` (create it in **locked mode** if this is a new, dedicated installation). [Open this source branch in Cloud Shell](https://shell.cloud.google.com/cloudshell/editor?cloudshell_git_repo=https%3A%2F%2Fgithub.com%2Fbufferclick%2F1989.git&cloudshell_git_branch=arena%2F8537d727-captest&project=modsfor1989&show=terminal). Review the [site policy](../database.rules.json): catalog/announcements are public; profiles and submissions are private. From the root of the `1989` checkout:

```sh
bash 1989roto/ops/profile-setup.sh --install-if-empty
```

`--check` only compares rules. `--install-if-empty` is for first-time setup when no one else is writing data or editing rules: it checks for an empty, locked database, installs the reviewed policy and reads it back. If the policy is already current it does nothing. It refuses to replace custom rules or install over existing data. For a shared or nonempty instance, back up your data, review the differences in the Rules editor and publish the appropriate policy yourself. The helper doesn't edit user data, grant roles, deploy Functions or use a GitHub PAT. After verification, click **Retry profile**.

## Give @bufferclick the 1989 moderation role

Use a Google account authorized to manage **Firebase Authentication users** in `modsfor1989`. [Open the operator repo in Google Cloud Shell](https://shell.cloud.google.com/cloudshell/editor?cloudshell_git_repo=https%3A%2F%2Fgithub.com%2Fbufferclick%2F1989.git&cloudshell_git_branch=arena%2F8537d727-captest&project=modsfor1989&show=terminal). In the terminal at the root of the `1989` checkout run:

```bash
bash 1989roto/ops/bufferclick-role.sh --grant
```

Authorize Google's Cloud Shell prompt if asked. `--check` instead of `--grant` only reads the role. This one-time operator helper looks up the **linked GitHub provider ID `266074872`**, not a typed handle, email or GitHub token. It sets and reads back the `bufferAdmin` custom claim on that Firebase account, preserving its other claims. It does not create accounts, grant Google Cloud IAM permissions, change database rules or lift bans. No UID to copy, key file to download, Site Care PR or website redeployment needed. The grant is live **only after** the tool reports `granted and verified` or `already granted` against the real project.

Sign out of 1989, sign back in **with GitHub** to get the new token, then open [the moderation desk](https://1989.ro.to/admin/). The saved-profile check and backend access rules still apply. Review, announcement and ban actions also require the deployed moderation Functions below.

## What is stored

- Firebase Authentication owns the session and linked `github.com` account. The app does not request additional GitHub scopes, extract the OAuth access token, or store GitHub tokens, secrets, emails or passwords in RTDB. Firebase SDK session persistence on the device is expected.
- The user's only client write is **one creation** of `profiles/{uid}` with `githubId` equal to the signed token's provider ID value and `joinedAt` resolved by the database server. Only that GitHub identity can read it. The Unicode display name and email are **not** usernames or authorization inputs. Fresh sign-in uses the provider's login; returning sessions can resolve the public login by numeric ID. If GitHub lookup is offline, the page can show the verified ID instead. Only the trusted backend can store/update the canonical `username`. Renaming on GitHub doesn't transfer ownership. A signed-in session without a verified saved profile does not unlock creator tools.
- Existing catalogue credits stay readable. No account is linked, overwritten or promoted by matching email or handle. Existing password accounts/data are **not deleted**. There is no password sign-in here. Migrate legacy data only after an operator separately verifies both identities; do not give it to whoever currently has the same username.

## Backend, moderation and bans

Keep `catalog`/`announcements` guest-readable; private drafts are under `submissions/{ownerUid}`. Client writes cannot publish, moderate or set roles. The callable handlers check the sign-in provider, Firebase UID, current linked GitHub ID, disabled status and bans. Submissions get the verified GitHub login and avatar credit from the server, not a submitted GitHub URL. If the blocking hook supplied no trusted login, a callable resolves the fixed `https://api.github.com/user/{numericId}` public endpoint and checks its returned ID; it fails closed if GitHub is unavailable. Download and image origin restrictions still apply. Approval publishes only reviewed revisions.

**Signed in, but cannot submit?** [Check and deploy just the three review functions](SUBMISSIONS.md). Do not change database rules or generate another Android key.

The catalogue now requires `submitOverlayV2` on new/edit forms. Deploy the updated review and publication Functions to enable submissions. A signed-in visit first sends only `{operation:"describe"}` to `submitOverlayV2`; it verifies the caller and returns revision schema 2 without writing a profile, quota or draft. If the API is missing, incompatible or unavailable, no form opens. **Check again** retries without a new login. No fallback to a previous callable can discard a disclosure. Pages can ship the catalogue and manuals independently; a green emulator run is not a production Firebase deployment. Both Yes and No persist in the private revision and get copied to the public row **only on approval**. No and historical missing values show no badge; a missing value is not an explicit No. Old `thumbnail` artwork is still readable as the mod icon. No data rewrite or broader database rules are needed.

- Use Node 22, the Firebase CLI and an authorized operator account. From the companion root: `npm ci --prefix functions`. For the full backend, enable Cloud Functions/billing and upgrade Auth to **Identity Platform** for `checkRegistration` and `checkLogin`. Set the Secret Manager value `ROTO_NETWORK_KEY` using `firebase functions:secrets:set ROTO_NETWORK_KEY --project modsfor1989` on your machine, not in chat. Deploy `firebase deploy --only functions:roto --project modsfor1989`. Verify the two blocking hooks in Identity Platform and the `publishRevision` trigger for the regional database. Do not enable delivery of OAuth access/refresh tokens to these functions; the provider metadata is sufficient.
- Staff access requires **both** the trusted `bufferAdmin` claim and a current GitHub session for the pinned ID. Run the operator grant above; a display name, public email, profile URL or legacy admin label alone grants nothing.
- Account bans deny private data access, disable Auth and revoke refresh tokens. Network blocks additionally require the deployed Identity Platform hooks. They use the platform-supplied address, not browser headers. `private/lastNetwork` contains a keyed address and observation time; a network ban needs an observation within 30 days. Shared/changing IPs limit its precision. Disclose this processing and configure retention. For a mistaken ban, an operator can remove the applicable UID and network ban and re-enable the Auth account. Test these flows in staging, not against real users.

## Repeat isolated checks

`npm test --prefix functions` and `npm test --prefix web` run the policy checks. Serve the built site with `node web/serve.mjs`. With Java 21, Chromium, Node 22 and Firebase CLI installed:

```sh
firebase emulators:exec --only auth,database --project demo-1989 'node web/check/rules.mjs && node web/check/account-emulators.mjs && node functions/test/handlers-emulators.mjs'
```

This uses Firebase's simulated GitHub provider, **not** production OAuth. For submission the browser test sends an authenticated `describe` and a real revision via the Web SDK to the actual onCall HTTP wrapper on loopback; it reads back the private pending row from demo RTDB. The handler check also runs the production callable/blocking/trigger bodies with local event envelopes. It does not verify your actual GitHub callback, Firebase Console settings, deployed hooks or Pages deployment.
