# Submissions use Realtime Database

The current `/submit/` writes directly to `modsfor1989-default-rtdb`. **No Cloud Function, billing upgrade or additional sign-in is required for submissions, reviews, mod restrictions or likes.** A creator sees a receipt only after the database acknowledges the write. The legacy `submitOverlayV2` endpoint is not a health check for this site.

**Production switch (once):** In the [Firebase Rules editor](https://console.firebase.google.com/project/modsfor1989/database/modsfor1989-default-rtdb/rules), compare the published policy with this repository’s [database.rules.json](../database.rules.json). On this dedicated site database, publish the complete reviewed rules. Back up and review any custom rules first; never switch to public test mode. The editor works in a phone browser. A Pages merge does not publish Firebase rules.

For an authorized Cloud Shell session, `bash ops/profile-setup.sh --upgrade-site-rules` compares the entire live policy against known site policies, writes the reviewed replacement only on a match, and verifies it. `--check` is read-only. Unknown policies are left alone. These operations do not alter user data. The older `--upgrade-profile-rules` approval cannot authorize this broader change.

`/account/submissions/` shows a creator’s private revisions; `/moderation/submissions/` shows the owner’s review queue. Approval changes the status and writes the exact reviewed revision to `catalog` in a single database update. Denial or a pending edit does not remove the last approved download.

The owner can also open [Moderation](https://1989.ro.to/moderation/) to manage accounts that never submitted a mod. See [Firebase operations](FIREBASE.md) for the separate, optional **Auth-only account directory and registration-IP** services. An unavailable IP service does not disable submissions.

## Older installations only

PR #11 and earlier used `submitOverlayV2`, `reviewOverlay` and `publishRevision`. The old [phone deployment help](https://github.com/bufferclick/1989roto/blob/b970df91a27bbdbcbba35e1a8a21c1f8e77ddca0/ops/SUBMISSIONS.md) describes only those clients. `ops/submissions.sh --phone-deploy` is still scoped to those three Functions; **do not use it to enable current submissions**. If older Admin SDK handlers are still deployed, update or retire them before relying on the new submission restriction. Admin SDK writes bypass RTDB rules.
