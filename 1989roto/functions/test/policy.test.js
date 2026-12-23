import test from 'node:test';
import assert from 'node:assert/strict';
import { fields, download, draft, review, githubPrincipal, eventIdentity, profileValue, resolveLogin, BUFFER_GITHUB_ID } from '../policy.js';
const a = {uid:'one',name:'Creator-123'}, input = {title:'Clock',description:'Time display',github:'someone-else',creator:'buffer',download:'https://karnlinks.pages.dev/clock',usesAI:false,thumbnail:'https://images.example.org/t.png',category:'Utilities'};
const d = fields(input,a.name);
test('only the verified GitHub login is credited; URL origins stay exact',()=>{
  assert.equal(d.github,a.name); assert.throws(()=>fields(input,undefined));
  for (const url of ['http://karnlinks.pages.dev/a','https://karnlinks.pages.dev.evil.test/a','https://karnlinks.pages.dev@evil.test/a','https://other.test/https://karnlinks.pages.dev/a']) assert.throws(()=>download(url));
});
test('owner edits, review and stale moderation remain isolated',()=>{
  let v=draft(null,false,0,a,d,1); assert.equal(v.live,undefined); assert.equal(review(v,9,true,'',2),undefined);
  v=review(v,1,true,'',2);assert.equal(v.live.github,a.name);assert.equal(draft(v,true,1,{uid:'two',name:'x'},d,3),undefined);
  v=draft(v,true,1,a,{...d,title:'New'},3);assert.equal(v.live.title,'Clock'); assert.equal(review(v,2,false,'Revise',4).live.title,'Clock');
});
const token = (id,provider='github.com')=>({bufferAdmin:true,firebase:{sign_in_provider:provider,identities:{'github.com':[id]}}});
const user = id=>({displayName:'buffer',customClaims:{bufferAdmin:true},providerData:[{providerId:'github.com',uid:id}]});
test('verified provider + stable ID; no email or mutable handle authorizes anything',()=>{
  assert.equal(githubPrincipal(token('12'),user('12')).admin,false);
  assert.equal(githubPrincipal(token(BUFFER_GITHUB_ID),user(BUFFER_GITHUB_ID)).admin,true);
  assert.equal(githubPrincipal({...token(BUFFER_GITHUB_ID),bufferAdmin:false},user(BUFFER_GITHUB_ID)).admin,false);
  for(const candidate of [token('12','password'),token('12','google.com'),token('13'),{}]) assert.equal(githubPrincipal(candidate,user('12')),null);
  assert.equal(githubPrincipal(token('12'),{...user('12'),disabled:true}),null);
});
test('blocking event accepts GitHub login without an email, rejects another provider / mismatched ID',()=>{
  const event={data:user('12'),additionalUserInfo:{providerId:'github.com',profile:{id:12,login:'Name-1'}}};
  assert.deepEqual(eventIdentity(event),{githubId:'12',login:'Name-1'});
  assert.equal(eventIdentity({...event,data:user('13')}),null);
  assert.equal(eventIdentity({...event,additionalUserInfo:{providerId:'password'}}),null);
});
test('first account, returning account and rename preserve ownership and join time; no implicit migration',()=>{
  const p=profileValue(null,'12','Creator-123',51);assert.deepEqual(profileValue(p,'12','Renamed',99),{githubId:'12',username:'Renamed',joinedAt:51});
  assert.equal(profileValue(p,'13','Creator-123',90),undefined);assert.equal(profileValue({username:'buffer',joinedAt:50},'12','buffer',99),undefined);
});
test('without a provider-attested login the server resolves an exact numeric ID, never a submitted URL',async()=>{
  const res = async(url,options)=>{assert.equal(url,'https://api.github.com/user/12');assert(!options.headers.Authorization);return {ok:true,json:async()=>({id:12,login:'2-new-name'})};};
  assert.equal(await resolveLogin({githubId:'12'},res),'2-new-name');await assert.rejects(resolveLogin({githubId:'99'},async()=>({ok:true,json:async()=>({id:12,login:'test'})})));
  await assert.rejects(resolveLogin({githubId:'not-an-id'},res));
});
test('moderated AI disclosure and icon follow the approved revision only',()=>{
 for(const bad of [undefined,'Yes',1,null])assert.throws(()=>fields({...input,usesAI:bad},a.name));
 const yes=fields({...input,usesAI:true},a.name);assert.equal(yes.description,'Time display');assert.equal(yes.icon,input.thumbnail);
 const live=review(draft(null,false,0,a,yes,1),1,true,'',2);const edit=draft(live,true,1,a,d,3);assert.equal(edit.live.usesAI,true);assert.equal(review(edit,2,true,'',4).live.usesAI,false);
});
