import test from 'node:test';
import assert from 'node:assert/strict';
import { confirmProfile, observeProfile } from '../src/creator-profile.js';

const id = '12', saved = {githubId:id, joinedAt:1234};
const denied = Object.assign(Error('Permission denied'), {code:'PERMISSION_DENIED'});
function ops(reads, overrides = {}) {
  const calls = [];
  const only = fn => async name => { calls.push(name); return fn(); };
  const read = only(() => { assert(reads.length); const value = reads.shift(); if (value instanceof Error) throw value; return value; });
  return {calls, setup:{read:() => read('read'), checkSession:() => {},
    create:() => only(overrides.create ?? (() => {}))('create'),
    bootstrap:() => only(overrides.bootstrap ?? (() => assert.fail('Unexpected bootstrap')))('sync')}};
}
test('first profile needs a private read-back; an existing profile needs no write', async () => {
  for (const fresh of [true,false]) {
    const {calls,setup} = ops(fresh ? [null,saved] : [saved]);
    assert.deepEqual(await confirmProfile(id, setup), saved);
    assert.deepEqual(calls, fresh ? ['read','create','read'] : ['read']);
  }
});
test('a concurrent creator wins without another write or a callable', async () => {
  const {calls,setup} = ops([null,saved],{create:() => {throw denied;}});
  assert.deepEqual(await confirmProfile(id,setup), saved); assert.deepEqual(calls,['read','create','read']);
});
test('server-managed creation is optional and must still pass the ordinary private read', async () => {
  for (const last of [saved,null,denied,{githubId:'13',joinedAt:9}]) {
    const {calls,setup} = ops([null,null,last],{create:() => {throw denied;}, bootstrap:() => saved});
    if (last === saved) assert.deepEqual(await confirmProfile(id,setup), saved);
    else await assert.rejects(confirmProfile(id,setup), {profileReason:last === null ? 'unconfirmed' : last === denied ? 'read-denied' : 'conflict'});
    assert.deepEqual(calls,['read','create','read','sync','read']);
  }
});
test('blocked/invalid records never trigger bootstrap; missing Functions do not forge success', async () => {
  for (const bad of [denied,{username:'legacy'},{githubId:'13',joinedAt:23},{githubId:id,joinedAt:0}]) {
    const {calls,setup} = ops([bad]);
    await assert.rejects(confirmProfile(id,setup), {profileReason:bad === denied ? 'read-denied' : 'conflict'});
    assert.deepEqual(calls,['read']);
  }
  const {setup} = ops([null,null],{create:() => {throw denied;}, bootstrap:() => {throw Error('not deployed');}});
  await assert.rejects(confirmProfile(id,setup), {profileReason:'create-denied'});
});
test('a session change while reading cannot start a create or sync', async () => {
  const {calls,setup} = ops([]); let valid = true;
  setup.read = async () => { valid = false; return null; };
  setup.checkSession = () => { if (!valid) throw Error('changed'); };
  await assert.rejects(confirmProfile(id,setup), /changed/); assert.deepEqual(calls,[]);
});
test('a slow confirmation is delivered even after the UI deadline, without retry', async () => {
  const updates = []; let finish;
  const work = new Promise(resolve => { finish = resolve; });
  await observeProfile(work, state => updates.push(state), 1);
  assert.deepEqual(updates,[{status:'slow'}]); finish(saved);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(updates,[{status:'slow'},{status:'ready',profile:saved}]);
});
test('network and access failures produce safe, distinct states', async () => {
  for (const [e,status] of [[Error('Client is offline'),'offline'],[denied,'read-denied'],[Error('internal details'),'unconfirmed']]) {
    const result=[]; await observeProfile(confirmProfile(id,ops([e]).setup), s=>result.push(s));
    assert.deepEqual(result,[{status}]);
  }
});
