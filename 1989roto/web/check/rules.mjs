// Real RTDB emulator; never write to a production project.
import {initializeTestEnvironment,assertFails,assertSucceeds} from '@firebase/rules-unit-testing';
import {readFile} from 'node:fs/promises';
const env=await initializeTestEnvironment({projectId:'demo-1989',database:{host:'127.0.0.1',port:9000,rules:await readFile(new URL('../../database.rules.json',import.meta.url),'utf8')}});
const who=(uid,id,role=false,provider='github.com')=>env.authenticatedContext(uid,{bufferAdmin:role,firebase:{sign_in_provider:provider,identities:{'github.com':[id]}}}).database();
const read=(db,path)=>db.ref(path).once('value');
const record=id=>({githubId:id,joinedAt:{'.sv':'timestamp'}});
const owner=who('owner','12'),other=who('other','13'),staff=who('staff','266074872',true),guest=env.unauthenticatedContext().database();
try {
  await env.withSecurityRulesDisabled(c=>c.database().ref().set({catalog:{a:{title:'Live'}},announcements:{a:{body:'News'}},profiles:{old:{username:'buffer',joinedAt:1}},submissions:{legacy:{mod:{status:'pending'}}}}));
  await assertSucceeds(read(guest,'catalog'));await assertSucceeds(read(guest,'announcements'));
  await assertSucceeds(owner.ref('profiles/owner').set(record('12')));await assertSucceeds(staff.ref('profiles/staff').set(record('266074872')));
  await assertFails(who('legacy','15').ref('profiles/legacy').set(record('15')));await assertFails(read(who('legacy','15'),'submissions/legacy'));
  await env.withSecurityRulesDisabled(c=>c.database().ref('submissions/owner/mod').set({status:'pending'}));
  await assertSucceeds(read(owner,'profiles/owner'));await assertSucceeds(read(owner,'submissions/owner'));await assertSucceeds(read(staff,'submissions'));
  await assertFails(read(other,'profiles/owner'));await assertFails(read(other,'submissions/owner'));await assertFails(read(guest,'submissions'));
  for(const bad of [who('owner','12',true),who('owner','12',true,'password'),who('staff','266074872',true,'password'),who('staff','13',true)]) await assertFails(read(bad,'submissions'));
  await assertFails(read(who('owner','13'),'profiles/owner'));await assertFails(read(who('owner','13'),'submissions/owner'));
  for(const key of ['username','email','accessToken','bufferAdmin']) await assertFails(other.ref('profiles/other').set({...record('13'),[key]:'not allowed'}));
  for(const invalid of [{githubId:'13'},{joinedAt:{'.sv':'timestamp'}},{...record('13'),githubId:13}]) await assertFails(other.ref('profiles/other').set(invalid));
  await assertFails(who('malformed','invalid-id').ref('profiles/malformed').set(record('invalid-id')));
  await assertFails(env.authenticatedContext('missing-id',{firebase:{sign_in_provider:'github.com',identities:{}}}).database().ref('profiles/missing-id').set(record('13')));
  await assertFails(other.ref('profiles/other').set(record('12')));await assertFails(other.ref('profiles/else').set(record('13')));
  await assertFails(other.ref('profiles/other').set({...record('13'),joinedAt:10}));await assertFails(who('other','13',false,'password').ref('profiles/other').set(record('13')));
  await assertFails(guest.ref('profiles/other').set(record('13')));await assertFails(who('old','15').ref('profiles/old').set(record('15')));
  await assertFails(owner.ref('profiles/owner').remove());await assertFails(owner.ref('profiles/owner').update({joinedAt:5}));
  await assertFails(owner.ref('submissions/owner/mod').update({status:'approved'})); await assertFails(staff.ref('catalog').set({}));await assertFails(read(staff,'private'));
  await env.withSecurityRulesDisabled(c=>c.database().ref('bans').set({owner:true,staff:true,blocked:true}));
  await assertFails(who('blocked','17').ref('profiles/blocked').set(record('17')));
  await assertFails(read(owner,'profiles/owner'));await assertFails(read(owner,'submissions/owner'));await assertFails(read(staff,'submissions'));
  console.log('RTDB emulator: provider-bound creation and ownership, immutable ID/date, no arbitrary attribution/credentials, legacy profile isolation, staff and ban checks passed.');
}finally{await env.cleanup();}
