import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { checkRules } from '../profile-setup.js';

const expected = JSON.parse(await readFile(new URL('../../database.rules.json',import.meta.url)));
const locked = {rules:{'.read':false,'.write':false}};
const custom = {rules:{...locked.rules, other:{'.read':'auth != null'}}};
function fixture(states, empty = true) {
  const calls = [];
  return {calls, db:{async getRulesJSON() { calls.push('read rules'); assert(states.length); return states.shift(); },
    async setRules(rules) { assert.deepEqual(rules,expected); calls.push('install'); }},
    isEmpty:async () => { calls.push('check empty'); return empty; }};
}
test('no-op for live rules, never replace custom or shared policy; check does not write', async () => {
  for (const [live,install,want] of [[expected,true,'current'],[custom,true,'custom'],[locked,false,'locked']]) {
    const f = fixture([live]); assert.equal(await checkRules(f.db,expected,f.isEmpty,install),want);
    assert.deepEqual(f.calls,['read rules']);
  }
});
test('initial setup refuses a populated database or an intervening rules change', async () => {
  const f = fixture([locked],false); assert.equal(await checkRules(f.db,expected,f.isEmpty,true),'populated');
  assert(!f.calls.includes('install'));
  const g = fixture([locked,custom]); assert.equal(await checkRules(g.db,expected,g.isEmpty,true),'changed'); assert(!g.calls.includes('install'));
});
test('install only on an empty locked instance and verify rules after the write', async () => {
  for (const [after,want] of [[expected,'installed'],[locked,'unconfirmed']]) {
    const f = fixture([locked,locked,after]); assert.equal(await checkRules(f.db,expected,f.isEmpty,true),want);
    assert.deepEqual(f.calls,['read rules','check empty','read rules','install','read rules']);
  }
});
