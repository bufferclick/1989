import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { checkRules, ownerProfileStatus } from '../profile-setup.js';
import { BUFFER_GITHUB_ID, PROVIDER } from '../policy.js';

const load = async path => JSON.parse(await readFile(new URL(path,import.meta.url)));
const expected = await load('../../database.rules.json');
// Old operator actions are pinned to the exact approved policy. The draft
// catalogue change must NOT silently inherit their authorization.
const approved = await load('../../ops/rule-history/pr21.snapshot.json');
const history = {pr19:await load('../../ops/rule-history/pr19.snapshot.json'),pr18:await load('../../ops/rule-history/pr18.snapshot.json'), password:await load('../../ops/rule-history/password-read-only.snapshot.json'),
  pr13:await load('../../ops/rule-history/pr13.snapshot.json'),pr12:await load('../../ops/rule-history/pr12.snapshot.json'),pr11:await load('../../ops/rule-history/pr11.snapshot.json'), pr4:await load('../../ops/rule-history/pr4.snapshot.json')};
const locked = {rules:{'.read':false,'.write':false}};
const custom = {rules:{...history.password.rules, other:{'.read':'auth != null'}}};
const check='--check', install='--install-if-empty', upgrade='--upgrade-site-rules';
function fixture(states, empty = true, target = expected) {
  const calls = [];
  const db = {async getRulesJSON() { calls.push('read rules'); assert(states.length); return states.shift(); },
    async setRules(rules) { assert.deepEqual(rules,target); calls.push('install'); }};
  const isEmpty = async path => { assert.equal(path,''); calls.push('check empty'); return empty; };
  return {calls, run:(action,desired=expected) => checkRules(db,desired,isEmpty,action,history)};
}
test('current policy is a no-op; unknown/shared rules are never overwritten', async () => {
  for (const action of [check,install,upgrade]) {
    for (const [live,want] of [[expected,'current'],[custom,'custom']]) {
      const f = fixture([live]); assert.equal(await f.run(action),want); assert.deepEqual(f.calls,['read rules']);
    }
  }
});
test('initial setup still requires an empty locked database; upgrade cannot use this path', async () => {
  for (const action of [check,upgrade]) { const f=fixture([locked]); assert.equal(await f.run(action),'locked'); assert.deepEqual(f.calls,['read rules']); }
  const f = fixture([locked],false); assert.equal(await f.run(install),'populated'); assert(!f.calls.includes('install'));
  const g = fixture([locked,custom]); assert.equal(await g.run(install),'changed'); assert(!g.calls.includes('install'));
  for (const [after,want] of [[expected,'installed'],[locked,'unconfirmed']]) {
    const h=fixture([locked,locked,after]); assert.equal(await h.run(install),want);
    assert.deepEqual(h.calls,['read rules','check empty','read rules','install','read rules']);
  }
});
test('upgrade recognizes the whole site policy and verifies the write, even on a populated site', async () => {
  for (const [name,live] of Object.entries(history)) {
    for (const action of [check,install]) {
      const f=fixture([live]); assert.equal(await f.run(action),name); assert.deepEqual(f.calls,['read rules']);
    }
    if (['pr18','pr19'].includes(name)) {const f=fixture([live]);assert.equal(await f.run(upgrade),name);assert.deepEqual(f.calls,['read rules']);continue;}
    const f=fixture([live,live,history.pr18],false,history.pr18); assert.equal(await f.run(upgrade,approved),'upgraded-'+name);
    assert.deepEqual(f.calls,['read rules','read rules','install','read rules']);
    const g=fixture([live,custom]); assert.equal(await g.run(upgrade,approved),'changed'); assert(!g.calls.includes('install'));
    const h=fixture([live,live,custom],true,history.pr18); assert.equal(await h.run(upgrade,approved),'unconfirmed');
  }
});
test('catalogue-only approval changes just first-party like targets', async () => {
  const action='--update-curated-likes';
  for(const name of ['pr18','pr19']) {
    const prior=history[name];assert.deepEqual({...expected.rules,likes:null},{...prior.rules,likes:null});
    assert.notDeepEqual(expected.rules.likes,prior.rules.likes);
    const f=fixture([prior,prior,approved],false,approved);assert.equal(await f.run(action,approved),'upgraded-'+name);
    const draft=fixture([prior]);assert.equal(await draft.run(action),'scope');assert.deepEqual(draft.calls,['read rules']);
    assert.equal(await fixture([prior]).run('--upgrade-authored-pack-likes'),'scope');
  }
  for(const [live,want] of [[custom,'custom'],[history.pr11,'scope'],[expected,'current']]){
    const g=fixture([live]);assert.equal(await g.run(action),want);assert.deepEqual(g.calls,['read rules']);}
  const g=fixture([history.pr19]);assert.equal(await g.run(action,{rules:{...expected.rules,'.read':true}}),'scope');
});
test('refuse a future migration with public access changes even from a recognized policy',async () => {
  const prior=fixture([history.pr11]);assert.equal(await prior.run('--upgrade-profile-rules'),'scope');
  const f=fixture([history.password]); assert.equal(await f.run(upgrade,{rules:{...expected.rules,'.read':true}}),'scope');
  assert.deepEqual(f.calls,['read rules']);
});

test('owner diagnosis is read-only and scoped to the UID returned for the linked numeric provider ID', async () => {
  const uid='test-uid', linked={uid,providerData:[{providerId:PROVIDER,uid:BUFFER_GITHUB_ID}]};
  const saved={githubId:BUFFER_GITHUB_ID,joinedAt:123};
  for (const [user,banned,profile,drafts,want] of [[null,false,null,false,'not-linked'],[{...linked,providerData:[]},false,null,false,'not-linked'],
    [{...linked,disabled:true},false,null,false,'disabled'],[linked,true,null,false,'banned'],[linked,false,saved,false,'saved'],
    [linked,false,{username:'buffer'},false,'legacy-profile'],[linked,false,null,true,'orphan-drafts'],[linked,false,null,false,'can-create']]) {
    const auth={async getUserByProviderUid(provider,id) { assert.equal(provider,PROVIDER); assert.equal(id,BUFFER_GITHUB_ID);
      if (!user) throw Object.assign(Error(),{code:'auth/user-not-found'}); return user; }};
    const db={ref(path) { assert.equal(path,'profiles/'+uid); assert(!banned && user===linked); return {get:async()=>({val:()=>profile})}; }};
    const isEmpty=async path=>{assert(user===linked); if(path==='bans/'+uid) return !banned;
      assert.equal(path,'submissions/'+uid); assert(!banned && profile===null); return !drafts;};
    assert.equal(await ownerProfileStatus(auth,db,isEmpty),want);
  }
});
