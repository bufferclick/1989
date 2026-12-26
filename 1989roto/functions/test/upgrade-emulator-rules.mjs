// Exercise the same rules API/upgrade as the operator, only on the disposable local emulator.
import assert from 'node:assert/strict';
import { initializeApp, deleteApp } from 'firebase-admin/app';
import { getDatabase } from 'firebase-admin/database';
import { loadPolicies, checkRules } from '../profile-setup.js';

export async function upgradeEmulatorRules() {
  assert.equal(process.env.GCLOUD_PROJECT, 'demo-1989');
  assert.match(process.env.FIREBASE_DATABASE_EMULATOR_HOST ?? '', /^(127\.0\.0\.1|localhost):9000$/);
  const app = initializeApp({projectId:'demo-1989',databaseURL:'https://demo-1989.firebaseio.com',
    credential:{getAccessToken:async () => ({access_token:'owner',expires_in:3600})}}, 'rules-test');
  try {
    const {expected,history} = await loadPolicies();
    const run = action => checkRules(getDatabase(app), expected, () => assert.fail('Upgrade should only touch rules'), action, history);
    assert.equal(await run('--upgrade-site-rules'), 'upgraded-password');
    assert.equal(await run('--upgrade-authored-pack-likes'), 'upgraded-pr18');
    assert.equal(await run('--upgrade-authored-pack-likes'), 'current'); // exact read-back, no second write
  } finally { await deleteApp(app); }
}
