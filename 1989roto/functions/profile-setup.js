// Operator-only first-time RTDB setup. Never bundled in Pages or deployed as a Function.
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual as same } from 'node:util';
import { applicationDefault, deleteApp, initializeApp } from 'firebase-admin/app';
import { getDatabase } from 'firebase-admin/database';

const projectId = 'modsfor1989';
const databaseURL = 'https://modsfor1989-default-rtdb.europe-west1.firebasedatabase.app';
const guide = 'https://console.firebase.google.com/project/modsfor1989/database/modsfor1989-default-rtdb/rules';
const locked = doc => doc?.rules && typeof doc.rules === 'object' && !Array.isArray(doc.rules) &&
  Object.keys(doc).length === 1 && Object.entries(doc.rules).every(([k,v]) =>
    ['.read','.write'].includes(k) && (v === false || v === 'false'));

export async function checkRules(db, expected, isEmpty, install) {
  const live = await db.getRulesJSON();
  if (same(live, expected)) return 'current';
  if (!locked(live)) return 'custom';
  if (!install) return 'locked';
  // Initial setup only, not a migration. A public catalog/announcements policy must never
  // be installed over an unreviewed existing dataset. Do not fetch any user records.
  if (!await isEmpty()) return 'populated';
  if (!same(await db.getRulesJSON(), live)) return 'changed';
  await db.setRules(expected);
  return same(await db.getRulesJSON(), expected) ? 'installed' : 'unconfirmed';
}

async function main(args) {
  if (args.length !== 1 || !['--check','--install-if-empty'].includes(args[0])) throw Error('usage');
  if (process.env.FIREBASE_DATABASE_EMULATOR_HOST || process.env.FIREBASE_AUTH_EMULATOR_HOST ||
      process.env.GOOGLE_CLOUD_PROJECT !== projectId) throw Error('project');
  const expected = JSON.parse(await readFile(new URL('../database.rules.json', import.meta.url), 'utf8'));
  const credential = applicationDefault();
  const app = initializeApp({credential, projectId, databaseURL});
  try {
    const result = await checkRules(getDatabase(app), expected, async () => {
      const {access_token} = await credential.getAccessToken();
      const res = await fetch(databaseURL+'/.json?shallow=true', {headers:{Authorization:'Bearer '+access_token},
        redirect:'error', signal:AbortSignal.timeout(12000)});
      if (!res.ok) throw Error('inspection');
      return (await res.text()).trim() === 'null'; // Only check emptiness; no printing paths or tokens.
    }, args[0] === '--install-if-empty');
    const messages = {
      current: 'The reviewed GitHub profile rules are already live. Retry profile. If denied, review account access and any legacy record; do not replace or delete it.',
      installed: 'Installed the reviewed rules on the empty, locked database and verified them. Click Retry profile on /account/.',
      locked: 'The database has locked rules, not the site rules. For first-time setup on an empty, dedicated database use --install-if-empty.',
      custom: 'The live rules differ. No change made. Review and reconcile them in the Rules editor; do not overwrite another app’s policy.',
      populated: 'The database already contains data. No change made. Review its data and rules before publishing the site policy.',
      changed: 'The rules changed during setup. Nothing was written. Review the current rules.',
      unconfirmed: 'The rules write was not confirmed. Inspect the live rules before doing anything else.'
    };
    console.log(messages[result]);
    if (!['current','installed'].includes(result)) { console.log(guide); process.exitCode = 1; }
  } finally { await deleteApp(app); }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main(process.argv.slice(2)).catch(() => {
    console.error('Cannot verify the production database. Run the profile-setup.sh helper in an authorized Cloud Shell. Check that the default Realtime Database exists in europe-west1 and that your Google account can manage its rules. '+guide);
    process.exitCode = 1;
  });
}
