import test from 'node:test';
import assert from 'node:assert/strict';
import { bufferRole } from '../grant-buffer.js';
import { BUFFER_GITHUB_ID, PROVIDER } from '../policy.js';

const owner = {uid:'a-firebase-uid', providerData:[{providerId:PROVIDER,uid:BUFFER_GITHUB_ID}], customClaims:{keep:true}};
function fixture(record = owner) {
  let current = structuredClone(record), writes = 0;
  return {
    get writes() { return writes; },
    async getUserByProviderUid(provider, id) { assert.equal(provider,PROVIDER); assert.equal(id,BUFFER_GITHUB_ID); return structuredClone(current); },
    async getUser(uid) { assert.equal(uid,current.uid); return structuredClone(current); },
    async setCustomUserClaims(uid, claims) { assert.equal(uid,current.uid); writes++; current.customClaims = claims; }
  };
}
test('read-only check and idempotent, verified grant to the linked Firebase UID', async () => {
  const auth = fixture();
  assert.equal(await bufferRole(auth), 'not granted');
  assert.equal(auth.writes,0);
  assert.equal(await bufferRole(auth,{grant:true}), 'granted and verified');
  assert.deepEqual((await auth.getUser(owner.uid)).customClaims,{keep:true,bufferAdmin:true});
  assert.equal(await bufferRole(auth,{grant:true}), 'already granted');
  assert.equal(auth.writes,1);
});
test('disabled, unlinked, differently linked or unexpected Firebase accounts are not promoted', async () => {
  for (const record of [{...owner,disabled:true},{uid:'other',displayName:'bufferclick'},
    {...owner,providerData:[{providerId:PROVIDER,uid:'123'}]}, {...owner,providerData:[{providerId:'password',uid:BUFFER_GITHUB_ID}]}]) {
    const auth = fixture(record);
    await assert.rejects(bufferRole(auth,{grant:true}), /Expected an enabled Firebase user/);
    assert.equal(auth.writes,0);
  }
  const auth = fixture();
  await assert.rejects(bufferRole(auth,{grant:true,expectedUid:'other'}), /Expected an enabled Firebase user/);
  assert.equal(auth.writes,0);
});
test('no success message without confirming the write on the same linked account', async () => {
  const auth = fixture();
  auth.getUser = async () => owner;
  await assert.rejects(bufferRole(auth,{grant:true}), /Write not confirmed/);
  const unlinked = fixture(); unlinked.getUser = async () => ({...owner,providerData:[],customClaims:{bufferAdmin:true}});
  await assert.rejects(bufferRole(unlinked,{grant:true}), /Expected an enabled Firebase user/);
});
