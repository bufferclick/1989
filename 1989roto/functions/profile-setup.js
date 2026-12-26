// Operator-only RTDB setup. Never bundled in Pages or deployed as a Function.
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual as same } from 'node:util';
import { applicationDefault, deleteApp, initializeApp } from 'firebase-admin/app';
import { getAuth } from 'firebase-admin/auth';
import { getDatabase } from 'firebase-admin/database';
import { BUFFER_GITHUB_ID, PROVIDER, matchesProfile } from './policy.js';

const projectId = 'modsfor1989';
const databaseURL = 'https://modsfor1989-default-rtdb.europe-west1.firebasedatabase.app';
const guide = 'https://console.firebase.google.com/project/modsfor1989/database/modsfor1989-default-rtdb/rules';
const locked = doc => doc?.rules && typeof doc.rules === 'object' && !Array.isArray(doc.rules) &&
  Object.keys(doc).length === 1 && Object.entries(doc.rules).every(([k,v]) =>
    ['.read','.write'].includes(k) && (v === false || v === 'false'));
const json = async path => JSON.parse(await readFile(new URL(path, import.meta.url), 'utf8'));

export async function loadPolicies() {
  const expected = await json('../database.rules.json');
  const history = {pr19:await json('../ops/rule-history/pr19.snapshot.json'),pr18:await json('../ops/rule-history/pr18.snapshot.json'),pr13:await json('../ops/rule-history/pr13.snapshot.json'),pr12:await json('../ops/rule-history/pr12.snapshot.json'),pr11:await json('../ops/rule-history/pr11.snapshot.json'), password:await json('../ops/rule-history/password-read-only.snapshot.json'),
    pr4:await json('../ops/rule-history/pr4.snapshot.json')};
  return {expected,history};
}

const digest = v => createHash('sha256').update(JSON.stringify(v)).digest('hex');
export async function checkRules(db, expected, isEmpty, action, history) {
  const live = await db.getRulesJSON();
  if (same(live, expected)) return 'current';
  const prior = Object.keys(history).find(k => same(live,history[k]));
  if (prior) {
    if (action === '--upgrade-profile-rules') return 'scope'; // Never broaden the old approval.
    if (action === '--update-curated-likes') {
      if (!['pr18','pr19'].includes(prior) || digest(expected) !== 'faedba4dfcb4d7553fa62c88f475d2024b73a8506fd804878fa91943cd222c13') return 'scope';
    } else if (action === '--upgrade-authored-pack-likes') {
      if (prior !== 'pr18' || digest(expected) !== '6633836d9ff829a56a8bb11e7e5a3103e396591890fb3d0d6f4c3915ae5edb1c') return 'scope';
    } else if (action === '--upgrade-site-rules') {
      // This option retains its ORIGINAL target. Never run a newer rules migration
      // as a side effect of the older approval, and never downgrade a current policy.
      if (['pr18','pr19'].includes(prior)) return prior;
      if (['6633836d9ff829a56a8bb11e7e5a3103e396591890fb3d0d6f4c3915ae5edb1c','faedba4dfcb4d7553fa62c88f475d2024b73a8506fd804878fa91943cd222c13'].includes(digest(expected))) expected = history.pr18;
      if (digest(expected) !== '1d1c9549b09f78207a2abdff82cb193eaa7794235bee348c8a6c9e56579e8b35') return 'scope';
    } else return prior;
  } else {
    if (!locked(live)) return 'custom';
    if (action !== '--install-if-empty') return 'locked';
    if (!await isEmpty('')) return 'populated';
  }
  // This API has no atomic compare-and-set. Run during an exclusive rules edit window.
  if (!same(await db.getRulesJSON(), live)) return 'changed';
  await db.setRules(expected);
  if (!same(await db.getRulesJSON(), expected)) return 'unconfirmed';
  return prior ? 'upgraded-'+prior : 'installed';
}

// Optional, read-only diagnosis for the operator's own verified account. No client-
// supplied UID, user list, account creation, data edits, role changes or raw records in output.
export async function ownerProfileStatus(auth, db, isEmpty) {
  let user;
  try { user = await auth.getUserByProviderUid(PROVIDER, BUFFER_GITHUB_ID); }
  catch (e) { if (e?.code === 'auth/user-not-found') return 'not-linked'; throw e; }
  if (!user?.providerData?.some(p => p.providerId === PROVIDER && p.uid === BUFFER_GITHUB_ID) ||
      typeof user.uid !== 'string' || !/^[-_a-zA-Z0-9]{1,128}$/.test(user.uid)) return 'not-linked';
  if (user.disabled) return 'disabled';
  if (!await isEmpty('bans/'+user.uid)) return 'banned';
  const profile = (await db.ref('profiles/'+user.uid).get()).val();
  if (profile !== null) return matchesProfile(profile,BUFFER_GITHUB_ID) ? 'saved' : 'legacy-profile';
  return await isEmpty('submissions/'+user.uid) ? 'can-create' : 'orphan-drafts';
}

async function main(args) {
  const [action] = args;
  if (args.length !== 1 || !['--check','--install-if-empty','--upgrade-profile-rules','--upgrade-site-rules','--upgrade-authored-pack-likes','--update-curated-likes'].includes(action)) throw Error('usage');
  if (process.env.FIREBASE_DATABASE_EMULATOR_HOST || process.env.FIREBASE_AUTH_EMULATOR_HOST ||
      process.env.GOOGLE_CLOUD_PROJECT !== projectId) throw Error('project');
  const {expected,history} = await loadPolicies();
  const credential = applicationDefault();
  const app = initializeApp({credential, projectId, databaseURL});
  try {
    const db = getDatabase(app);
    const isEmpty = async path => {
      const {access_token} = await credential.getAccessToken();
      const res = await fetch(databaseURL+'/'+path+'.json?shallow=true', {headers:{Authorization:'Bearer '+access_token},
        redirect:'error', signal:AbortSignal.timeout(12000)});
      if (!res.ok) throw Error('inspection');
      return (await res.text()).trim() === 'null'; // Only presence; never fetch draft contents or print paths/tokens.
    };
    const result = await checkRules(db, expected, isEmpty, action, history);
    const messages = {
      current: 'The community database rules are already published and verified.',
      installed: 'Installed and verified the reviewed rules on the empty, locked database. Click Retry profile.',
      password: 'Earlier read-only policy. Use --upgrade-site-rules for the reviewed community policy.',
      pr18: 'Existing site rules. Review the current first-party Like targets and use --update-curated-likes.',
      pr19: 'Expanded collection rules. Review the eight current Like targets and use --update-curated-likes.',
      'upgraded-pr19': 'Verified the eight first-party Like targets. No vote data was deleted.',
      'upgraded-pr18': 'Verified the change to first-party Like targets. No data was changed.',
      pr13: 'Prior catalogue policy. Review the new first-party mod IDs before running --upgrade-site-rules.',
      'upgraded-pr13': 'Verified the new catalogue Like targets. No profile, vote or submission data was edited.',
      pr12: 'Earlier two-mod community policy. Review the two new mod slugs and use --upgrade-site-rules.',
      'upgraded-pr12': 'Verified the new mod slugs. No user data changed.',
      pr11: 'Earlier GitHub profile policy. Use --upgrade-site-rules.',
      'upgraded-pr11': 'Verified the new community rules. No user data changed.',
      pr4: 'The earlier PR #4 rules are published. Use --upgrade-site-rules.',
      'upgraded-password': 'Replaced the old read-only/password policy. The new GitHub profile rules are published and verified.',
      'upgraded-pr4': 'Replaced the previous PR #4 policy. The rewritten GitHub profile rules are published and verified.',
      locked: 'The database has locked rules, not the site rules. For first-time setup on an empty, dedicated database use --install-if-empty.',
      custom: 'Unrecognized live rules. No change made. Compare them in the Rules editor; do not overwrite another app’s policy.',
      scope: 'Not the authorized migration for this policy. No change made. Review the site rules, then use --upgrade-site-rules.',
      populated: 'The database already contains data. No change made. Review its data and rules before publishing the site policy.',
      changed: 'The rules changed during setup. Nothing was written. Review the current rules.',
      unconfirmed: 'The rules write was not confirmed. Inspect the live rules before doing anything else.'
    };
    console.log(messages[result]);
    if (!['current','installed','upgraded-pr4','upgraded-password','upgraded-pr11','upgraded-pr12','upgraded-pr13','upgraded-pr18'].includes(result)) {
      console.log(guide); process.exitCode = 1; return;
    }
    if (action === '--upgrade-site-rules') {
      try {
        const status = await ownerProfileStatus(getAuth(app), db, isEmpty);
        const advice = {
          'can-create':'No saved profile, account ban or unbound submissions found. Click Retry profile on /account/.',
          saved:'Matching saved profile found. Click Retry profile on /account/.',
          'legacy-profile':'An existing profile does not match this GitHub identity or has an invalid join date. Review migration; do not overwrite it.',
          'orphan-drafts':'Submissions exist without a bound profile. Creation is deliberately blocked. Review ownership before migration; do not delete the drafts.',
          'not-linked':'No confirmed GitHub binding for @bufferclick in this Firebase project. Check Authentication → Users.',
          disabled:'The Firebase account is disabled. Review its status; no change made.',
          banned:'The account has a site ban. Review it as an operator; no change made.'
        };
        console.log('Account check: '+advice[status]);
      } catch {
        console.log('Rules verified; the separate read-only account check was unavailable. Retry profile or inspect Auth and the database in the console.');
      }
    }
  } finally { await deleteApp(app); }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main(process.argv.slice(2)).catch(() => {
    console.error('Cannot verify the production rules. Run profile-setup.sh in authorized Cloud Shell. Check the default Realtime Database in europe-west1 and your permission to manage rules. '+guide);
    process.exitCode = 1;
  });
}
