// Exercise the production handler bodies with demo Auth/RTDB. The event envelopes below
// stand in for Functions/Identity Platform transport; this never registers a live trigger.
import assert from 'node:assert/strict';
import { deleteApp, getApp } from 'firebase-admin/app';
import { getAuth } from 'firebase-admin/auth';
import { declaredParams } from 'firebase-functions/params';
import { getDatabase } from 'firebase-admin/database';
import { BUFFER_GITHUB_ID, PROVIDER } from '../policy.js';
import {changeRegistrationBlock} from '../registration.js';
import { bufferRole } from '../grant-buffer.js';

const demo = 'demo-1989';
assert.equal(process.env.GCLOUD_PROJECT, demo, 'Use firebase emulators:exec --project demo-1989');
assert.match(process.env.FIREBASE_DATABASE_EMULATOR_HOST ?? '', /^(127\.0\.0\.1|localhost):9000$/);
assert.match(process.env.FIREBASE_AUTH_EMULATOR_HOST ?? '', /^(127\.0\.0\.1|localhost):9099$/);
process.env.FIREBASE_CONFIG = JSON.stringify({projectId:demo, databaseURL:`https://${demo}.firebaseio.com`});
process.env.ROTO_NETWORK_KEY = 'local-demo-only';
const handlers = await import('../index.js');
const auth = getAuth(), db = getDatabase();
// Deploy discovery resolves global params BEFORE function selectors. The review-only
// deploy cannot require a secret used solely by the two out-of-scope login hooks.
assert(!declaredParams.some(p=>p.name==='ROTO_NETWORK_KEY'));
for(const name of ['submitOverlayV2','reviewOverlay','publishRevision'])
  assert(!handlers[name].__endpoint.secretEnvironmentVariables?.length);
for(const name of ['checkRegistration','checkLogin'])
  assert.deepEqual(handlers[name].__endpoint.secretEnvironmentVariables,[{key:'ROTO_NETWORK_KEY'}]);

async function addUser(uid, githubId) {
  const imported = await auth.importUsers([{uid, customClaims:{keepThisClaim:true}, providerData:[{providerId:PROVIDER,uid:githubId}]}]);
  assert.equal(imported.successCount, 1);
  return auth.getUser(uid);
}
function event(data, login, ip = '192.0.2.1') {
  return {data, additionalUserInfo:{providerId:PROVIDER, profile:{id:data.providerData[0].uid, login}}, ipAddress:ip};
}
async function signIn(e) {
  const {sessionClaims} = await handlers.checkLogin.run(e);
  return {uid:e.data.uid, token:{...e.data.customClaims, ...sessionClaims,
    firebase:{sign_in_provider:PROVIDER, identities:{[PROVIDER]:[e.data.providerData[0].uid]}}}};
}
try {
  const creator = await addUser('handler-creator','314159');
  const candidate = await addUser('handler-staff',BUFFER_GITHUB_ID);
  assert.equal(await bufferRole(auth), 'not granted');
  assert.equal(await bufferRole(auth, {grant:true}), 'granted and verified');
  assert.equal(await bufferRole(auth, {grant:true}), 'already granted');
  const staff = await auth.getUser(candidate.uid);
  assert.deepEqual(staff.customClaims, {keepThisClaim:true,bufferAdmin:true});
  assert.notEqual((await auth.getUser(creator.uid)).customClaims?.bufferAdmin,true);
  console.log('PASS: verified owner lookup and grant in the Auth emulator (other claims preserved; only the linked GitHub owner promoted).');
  const old = await addUser('handler-legacy','314160');
  const get = async path => (await db.ref(path).get()).val();
  await db.ref(`submissions/${old.uid}/old-draft`).set({status:'pending'});
  await assert.rejects(signIn(event(old,'Old-Name')), {code:'permission-denied'});
  assert.equal(await get(`profiles/${old.uid}`), null);

  // No blocking hook / no client create: the signed caller can bootstrap only their own
  // new profile. Other callables still need a saved matching record.
  const tokenFor = u => ({uid:u.uid,token:{firebase:{sign_in_provider:PROVIDER, identities:{[PROVIDER]:[u.providerData[0].uid]}}}});
  await assert.rejects(handlers.syncProfile.run({auth:tokenFor(old),data:{}}), {code:'failed-precondition'});
  assert.equal(await get(`profiles/${old.uid}`),null);
  const fresh = await addUser('handler-bootstrap','314161'), who = tokenFor(fresh);
  const path = `profiles/${fresh.uid}`;
  await assert.rejects(handlers.submitOverlayV2.run({auth:who,data:{}}), {code:'failed-precondition'});
  await assert.rejects(handlers.syncProfile.run({data:{}}), {code:'unauthenticated'});
  await assert.rejects(handlers.syncProfile.run({auth:{uid:fresh.uid,token:tokenFor(old).token},data:{}}), {code:'permission-denied'});
  const first = await handlers.syncProfile.run({auth:who,data:{}});
  assert.equal(first.githubId,'314161');assert(first.joinedAt>0);assert.deepEqual(await get(path),first);
  assert.deepEqual(await handlers.syncProfile.run({auth:who,data:{}}),first);
  await db.ref(path).set({username:'legacy',joinedAt:1});
  await assert.rejects(handlers.syncProfile.run({auth:who,data:{}}),{code:'failed-precondition'});
  assert.deepEqual(await get(path),{username:'legacy',joinedAt:1});
  console.log('PASS: server profile bootstrap without a blocking hook or client write, repeat no-op, and legacy/orphan/identity denials.');
  const e = event(creator,'First-Creator');
  await handlers.checkRegistration.run(e);
  const principal = await signIn(e), start = await get(`profiles/${creator.uid}`);
  assert.equal(start.githubId,'314159');assert.equal(start.username,'First-Creator');
  const describe={operation:'describe'};
  const before=await Promise.all([get(`private/limits/${creator.uid}`),get(`submissions/${creator.uid}`)]);
  assert.deepEqual(await handlers.submitOverlayV2.run({auth:principal,data:describe}),{revisionSchema:2});
  assert.deepEqual(await Promise.all([get(`private/limits/${creator.uid}`),get(`submissions/${creator.uid}`)]),before);
  assert.deepEqual(await get(`profiles/${creator.uid}`),start);
  await assert.rejects(handlers.submitOverlayV2.run({data:describe}),{code:'unauthenticated'});
  const data = {title:'Mod title', description:'Test submission', category:'Visuals',
    download:'https://karnlinks.pages.dev/example', usesAI:false,icon:'https://images.example.org/mod.png'};
  const {id} = await handlers.submitOverlayV2.run({auth:principal,data});
  const submission = `submissions/${creator.uid}/${id}`;
  assert.equal((await get(submission)).draft.github,'First-Creator');assert.equal((await get(submission)).draft.usesAI,false);assert.equal(await get(`catalog/${id}`),null);
  const decision = {ownerUid:creator.uid,id,revision:1,decision:'accept'};
  await assert.rejects(handlers.reviewOverlay.run({auth:principal,data:decision}), {code:'permission-denied'});

  const admin = await signIn(event(staff,'Staff-Account','192.0.2.2'));
  const publish = async () => handlers.publishRevision.run({params:{id,uid:creator.uid},data:{after:await db.ref(`${submission}/live`).get()}});
  await handlers.reviewOverlay.run({auth:admin,data:decision});await publish();
  assert.equal((await get(`catalog/${id}`)).usesAI,false);
  const renamed = await signIn(event(creator,'Renamed-Creator'));
  const record = await get(`profiles/${creator.uid}`);
  assert.deepEqual(record,{...start,username:'Renamed-Creator'});
  await handlers.submitOverlayV2.run({auth:renamed,data:{...data,usesAI:true,id,revision:1}});
  assert.equal((await get(submission)).draft.usesAI,true);assert.equal((await get(`catalog/${id}`)).usesAI,false);
  await handlers.reviewOverlay.run({auth:admin,data:{...decision,revision:2}});
  await handlers.publishRevision.run({params:{id,uid:creator.uid}, data:{after:await db.ref(`${submission}/live`).get()}});
  const live = await get(`catalog/${id}`);
  assert.equal(live.ownerUid,creator.uid);assert.equal(live.creator,'Renamed-Creator');assert.equal(live.github,live.creator);assert.equal(live.usesAI,true);assert.equal(live.icon,data.icon);

  await assert.rejects(handlers.listSiteAccounts.run({auth:principal,data:{}}),{code:'permission-denied'});
  const directory=await handlers.listSiteAccounts.run({auth:admin,data:{}});assert(directory.users.some(u=>u.uid===old.uid));
  assert(directory.users.every(u=>Object.keys(u).sort().join(',')==='githubId,joinedAt,uid'));
  await assert.rejects(handlers.registrationBlock.run({auth:principal,data:{uid:old.uid,action:'block'}}),{code:'permission-denied'});
  await assert.rejects(handlers.registrationBlock.run({auth:admin,data:{uid:admin.uid,action:'block'}}),{code:'failed-precondition'});
  const obs=await get('private/lastNetwork/'+creator.uid), cmd={target:creator.uid,action:'block',by:admin.uid,observedAt:obs.at};
  await assert.rejects(handlers.registrationBlock.run({auth:admin,data:{uid:creator.uid,action:'block',observedAt:obs.at}}),{code:'failed-precondition'}); // no registered production hook in demo
  await assert.rejects(changeRegistrationBlock(db,{...cmd,observedAt:1},async()=>true),{code:'failed-precondition'});
  await changeRegistrationBlock(db,cmd,async()=>true); // emulate control-plane confirmation, not a deployed hook
  await assert.rejects(handlers.checkRegistration.run(event(old,'New')), {code:'permission-denied'});
  await handlers.checkRegistration.run(event(old,'Other','192.0.2.101'));
  await signIn(e);assert.equal((await auth.getUser(creator.uid)).disabled,false); // signup only: no sign-in ban
  await handlers.registrationBlock.run({auth:admin,data:{uid:creator.uid,action:'remove'}});await handlers.checkRegistration.run(e);
  await db.ref('submissionRestrictions/'+creator.uid).set(true);
  await assert.rejects(handlers.submitOverlay.run({auth:renamed,data}),{code:'permission-denied'});
  await assert.rejects(handlers.submitOverlayV2.run({auth:renamed,data}),{code:'permission-denied'});
  await handlers.checkRegistration.run(e);await signIn(e);await db.ref('submissionRestrictions/'+creator.uid).remove();
  console.log('PASS: owner-only Auth users including profile-less accounts; separate verified-network signup block, existing sign-in unaffected, removal, and mod restrictions on both legacy submit endpoints.');
  await handlers.banCreator.run({auth:admin, data:{ownerUid:creator.uid,id,network:true}});
  assert((await auth.getUser(creator.uid)).disabled);
  await assert.rejects(handlers.syncProfile.run({auth:renamed,data:{}}), {code:'permission-denied'});
  await assert.rejects(signIn(e), {code:'permission-denied'});
  await assert.rejects(handlers.checkRegistration.run(event(old,'Other')), {code:'permission-denied'});
  console.log('PASS: handler integration with demo Auth/RTDB: provider-bound profile, legacy isolation, rename/edit under same UID, review/publication and account/network bans.');
} finally { await deleteApp(getApp()); }
