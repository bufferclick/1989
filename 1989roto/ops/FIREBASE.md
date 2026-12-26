# Firebase operations · 1989.ro.to

## GitHub sign-in and Realtime Database

Keep [GitHub enabled in Authentication](https://console.firebase.google.com/project/modsfor1989/authentication/providers), `1989.ro.to` in Authorized domains, and the Firebase callback `https://modsfor1989.firebaseapp.com/__/auth/handler` on the GitHub OAuth App. OAuth client secrets stay in provider settings, never in Pages. The Firebase web configuration is public. Review legacy password users and any blocking hooks before changing providers; matching an email or a handle is **not** an account migration.

Publish the [community RTDB policy](../database.rules.json) on the dedicated `modsfor1989-default-rtdb` instance in `europe-west1`. See [the rules-only production switch](SUBMISSIONS.md). GitHub Pages does not update the live policy. No Functions deployment is needed for the current submission form, review queue, saved-profile directory, mod restrictions, or hearts.

The operator helper `bash ops/profile-setup.sh --check` compares the live rules without printing account contents. `--upgrade-site-rules` only upgrades a recognized complete prior policy; `--install-if-empty` is for an empty, locked database during exclusive setup. Both verify the resulting policy. Run with authorized Google Application Default Credentials. No data deletion, account grants, or automatic migration. Review unknown policies manually. Do not publish a historical snapshot.

### Stored data and access

| Path | Access and purpose |
| --- | --- |
| `profiles/{uid}` | The first signed GitHub session can create only its own token-bound `githubId` and server `joinedAt`. Members can read their own matching profile. Only the verified owner can list profiles. Orphaned drafts and mismatched legacy records require manual identity review. |
| `submissions/{uid}/{id}` | Private to its creator and the owner. Validated title, description, category, HTTPS icon, allowed download, explicit Yes/No and immutable GitHub ID. Edits require the next revision. No author writes to a review or public listing. |
| `submissionBudget/{uid}` | Eight new revisions for new mods and fifty edits per rolling hour, using bounded per-user time slots. The rules require a fresh budget slot and the corresponding private revision in the same write. |
| `catalog/{id}` | Public approved fields only. An owner decision and the matching exact revision publish atomically. A pending or rejected edit leaves the public version unchanged. |
| `submissionRestrictions/{uid}` | Owner-only toggle. Prevents new/edit submissions and approval while restricted; does not block sign-in, likes, guest reads, or sign-ups from a shared IP. |
| `likes/{mod}/{githubId}` | One server timestamp per GitHub identity on a curated or published community mod. A member can set/remove only their own like. The per-mod list is public by design; it exposes no private profile, Firebase UID, email or IP. GitHub public identity lookups supply display names, never privileges. |
| `private/` | Server-only; not readable even through the owner's browser SDK. |

The owner-only desk checks the Auth provider, **immutable linked GitHub ID `266074872`**, matching saved profile and absence of a ban in the rules, not just in the UI. Pages serves a static shell to anyone; that does not grant a private read or action. The public profile reader never reads the private member directory. A failed GitHub display lookup leaves an ID, not another person’s handle.

**Profile recovery:** stay in the same session and use **Retry profile** after resolving denied reads or create-once rules. Only a matching database read unlocks creator tools. If a UID already owns legacy data, verify the provider binding before migration; do not overwrite the profile, delete drafts, or sign up a duplicate account. The optional `syncProfile` bootstrap cannot replace a conflicting record.

## Optional trusted operations

Realtime Database rules cannot enumerate Firebase Auth records without site profiles, receive a trusted client IP, or veto a Firebase Auth registration. The desk always lists saved site profiles. The owner-only regional `listSiteAccounts` callable adds paginated Auth users, including those whose profile was never created. It returns only Firebase UID, linked public GitHub ID if present, and join time. If this service is unavailable, the desk labels the partial directory; it never calls the submission queue a list of all accounts.

For **registration-only IP blocks**, the Identity Platform `checkLogin` hook stores a keyed identifier for the platform-supplied sign-in address and an observation time in `private/lastNetwork/{uid}`. `registrationBlock` accepts a target UID and confirmation, not a client IP. A new block requires a network observed within 30 days and confirmation that this version of `checkRegistration` is active and registered for `beforeCreate`. The control-plane checks need `firebaseauth.configs.get` and `cloudfunctions.functions.get` on this project. If these cannot be verified, it records **no** new block. Removing a saved block is possible even if the observation has expired. Keys and raw addresses are never returned to the browser.

`checkRegistration` rejects a new account on a matching network. `checkLogin` deliberately does **not** consult registration-only blocks: existing accounts on that network can still sign in. Separate legacy full-account/network bans retain their original semantics. A shared or changing address is not a person identifier; explain the processing, protect the keyed secret and configure retention. A group of people may share one address. Undo a registration block in the same desk.

These optional services require a trusted Firebase deployment authorized for `modsfor1989`; the blocking hooks require Identity Platform. Configure `ROTO_NETWORK_KEY` in Secret Manager (not Git or the browser). With Node 22, the Firebase CLI, and Functions billing already enabled, the scoped targets are:

```sh
npm ci --prefix functions
firebase deploy --project modsfor1989 --only functions:roto:listSiteAccounts,functions:roto:registrationBlock,functions:roto:checkRegistration,functions:roto:checkLogin
```

Review the deployment and the registered before-create/before-sign-in URIs in Identity Platform. Do not forward OAuth credentials to the hooks. This command does **not** enable billing, modify RTDB rules or deploy legacy submission callables. On installations with older Admin SDK submission handlers, update/retire those separately so they cannot bypass a mod restriction. Legacy announcement/full-ban functions also require the `bufferAdmin` claim on the linked owner. `bash ops/bufferclick-role.sh --check` / `--grant` is for that legacy role only, not for ordinary reviews or likes.

## Verification

`python3 ops/community-rules.py --check` verifies that the publishable JSON matches the readable policy source. Run `npm test --prefix web` and `npm test --prefix functions`. With the release site served by `node web/serve.mjs`, Chromium, Java 21 and Firebase CLI installed:

```sh
firebase emulators:exec --project demo-1989 --only auth,database 'node web/check/rules.mjs && node web/check/community-rules.mjs && node web/check/account-emulators.mjs && node functions/test/handlers-emulators.mjs'
```

Only the `demo-1989` emulators and their simulated identities are used for writes. The new browser flow serves **no** submission callable. Neither a green emulator run nor an anonymous public-likes response proves a signed-in production submission or a deployed blocking hook.

To update only the first-party Like targets to the current eight mods, review the changes against the exact `ops/rule-history/pr18.snapshot.json` or `pr19.snapshot.json` policy, then use `--update-curated-likes`. Unrecognized policies are refused. No vote data is deleted; deploying Pages does not deploy database rules.
