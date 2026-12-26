// No Auth admin credential in any tested operation. Seed distinct demo identities, then use
// the Web SDK under the actual policy for every read, submit, review, restriction and like.
import assert from 'node:assert/strict';
import {initializeTestEnvironment,assertFails,assertSucceeds} from '@firebase/rules-unit-testing';
import {readFile} from 'node:fs/promises';
import {writeRevision,reviewRevision,likeRows} from '../src/community.js';
const rules=await readFile(new URL('../../database.rules.json',import.meta.url),'utf8');
const env=await initializeTestEnvironment({projectId:'demo-1989',database:{host:'127.0.0.1',port:9000,rules}});
const user=(uid,id,admin=false)=>env.authenticatedContext(uid,{bufferAdmin:admin,firebase:{sign_in_provider:'github.com',identities:{'github.com':[id]}}}).database();
const staff=user('moderator','266074872'),author=user('author','123'),idle=user('no-drafts','456',true),guest=env.unauthenticatedContext().database();
const ts={'.sv':'timestamp'},id='-abcdefghijklmnopqrs',path=`submissions/author/${id}`;
const read=async(db,path)=>(await db.ref(path).once('value')).val();
const make=(previous,fields=good,budget={})=>writeRevision('author','123',id,previous,fields,budget,Date.now(),ts);
const row=async()=>({...await read(staff,path),id});
const send=(db,patch)=>db.ref().update(patch);
const good={title:'Morning',description:'A demo mod.',category:'Utilities',download:'https://karnlinks.pages.dev/morning',icon:'https://images.example.org/morning.png',usesAI:false};
try {
  for(const [db,uid,githubId] of [[author,'author','123'],[idle,'no-drafts','456'],[staff,'moderator','266074872']])
    await assertSucceeds(db.ref('profiles/'+uid).set({githubId,joinedAt:ts}));
  assert((await read(staff,'profiles'))['no-drafts']);
  for (const db of [guest,author,idle]) for(const p of ['profiles','submissions','submissionRestrictions','private/lastNetwork']) await assertFails(read(db,p));
  await assertFails(send(guest,make(0)));await assertFails(send(idle,make(0)));
  for (const [k,v] of [['usesAI',null],['usesAI','No'],['extra','field'],['download','https://example.org'],['icon','http://images.example.org/mod.png'],['github','another-name']]) {
    const m=make(0);m[path+'/draft'][k]=v;await assertFails(send(author,m));
  }
  for(const [k,v] of [['githubId','266074872'],['ownerUid','moderator'],['status','approved'],['revision',3],['creator','bufferclick']]) await assertFails(send(author,{...make(0),[path+'/'+k]:v}));
  const unmetered=make(0);delete unmetered['submissionBudget/author/n0'];await assertFails(send(author,unmetered));
  await assertSucceeds(send(author,make(0)));assert.equal((await row()).draft.usesAI,false);
  await assertFails(read(idle,path));await assertFails(read(guest,path));assert.equal(await read(guest,'catalog/'+id),null);
  await assertFails(author.ref(path+'/live').set(good));await assertFails(author.ref(path).remove());
  const accept=async()=>reviewRevision(await row(),true,'','123','Creator',ts);
  await assertFails(send(author,await accept()));await assertFails(send(idle,await accept()));
  await assertFails(staff.ref('catalog/'+id).set((await accept())['catalog/'+id])); // cannot bypass the review
  let wrong=await accept();wrong['catalog/'+id].title='Different title';await assertFails(send(staff,wrong));
  await assertSucceeds(send(staff,await accept()));assert.equal((await read(guest,'catalog/'+id)).usesAI,false);
  const edit={...good,title:'Revised title',usesAI:true};await assertSucceeds(send(author,make(1,edit)));
  assert.equal((await read(guest,'catalog/'+id)).title,'Morning');let stale=await accept();
  const budget=await read(author,'submissionBudget/author');await assertSucceeds(send(author,make(2,edit,budget)));
  await assertFails(send(staff,stale));assert.equal((await row()).status,'pending');
  await assertSucceeds(staff.ref('submissionRestrictions/author').set(true));
  await assertFails(send(author,make(3,good,await read(author,'submissionBudget/author'))));
  await assertFails(author.ref('submissionRestrictions/author').remove());await assertFails(send(staff,await accept()));
  await assertSucceeds(send(staff,reviewRevision(await row(),false,'Please revise.',null,null,ts)));
  assert.equal((await read(author,path)).status,'rejected');assert.equal((await read(guest,'catalog/'+id)).revision,1);
  for(const mod of [id,'fast-intro','performance-stats','granny-optimized','better-controls','textures','double-saturation','no-start-credits','granny-spawn-selector']) {
    const p='likes/'+mod;await assertFails(guest.ref(p+'/123').set(ts));await assertFails(idle.ref(p+'/123').set(ts));
    await assertSucceeds(author.ref(p+'/123').set(ts));await assertSucceeds(idle.ref(p+'/456').set(ts));
    assert.deepEqual(likeRows(await read(guest,p)),['123','456']);await assertFails(author.ref(p+'/123').set(ts));
    await assertFails(idle.ref(p+'/123').remove());await assertSucceeds(author.ref(p+'/123').remove());
    assert.deepEqual(likeRows(await read(guest,p)),['456']);
  }
  for(const slug of ['pocket-menu','legacy-granny','low-gravity','classic-wake','practice-menu','soft-fall','field-clock','lantern-shift','left-middle','low-middle']){
    await assertFails(read(guest,'likes/'+slug));await assertFails(author.ref('likes/'+slug+'/123').set(ts));
  }
  await assertFails(author.ref('likes/not-a-published-mod/123').set(ts));await assertFails(read(guest,'likes'));
  await assertSucceeds(staff.ref('submissionRestrictions/author').remove());await assertSucceeds(send(author,make(3,edit,await read(author,'submissionBudget/author'))));
  await assertSucceeds(send(staff,await accept()));assert.equal((await read(guest,'catalog/'+id)).usesAI,true);
  console.log('PASS: direct RTDB private creation, immutable creator, bounded writes, owner-only all profiles/queue, atomic review, stale decision denial, retained live listing, separate mod restriction, per-member hearts on all mod types.');
} finally {await env.clearDatabase();await env.cleanup();}
