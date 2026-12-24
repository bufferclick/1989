// Exercise real navigation and controls; stub only the account transport on a local origin.
// The separate Auth/RTDB emulator suite tests the actual callable/revision and publication policy.
import assert from 'node:assert/strict';
import { pixelBrowser } from './monochrome.mjs';
const origin=process.env.ROTO_TEST_ORIGIN || 'http://127.0.0.1:4182';
assert(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const id='abcdefghijklmnopqrst', question='Does this mod use generative AI in any way?';
const module=`const uid='fixture',id=${JSON.stringify(id)},who={uid,label:'@example-user',ready:true,joinedAt:1000};
export async function connect(_,notify){notify(who)}
export async function call(op,data){if(op!=='submitOverlayV2')throw Error('Unknown callable');if(data.operation==='describe'){if(sessionStorage.paused==='schema')return {};if(sessionStorage.paused)throw Object.assign(Error(),{code:sessionStorage.paused});return {revisionSchema:2}}sessionStorage.setItem('submitted',JSON.stringify(data));return sessionStorage.noReceipt?{}:{id};}
export async function mine(){const data=JSON.parse(sessionStorage.getItem('submitted'));return data ? {[id]:{ownerUid:uid,creator:'example-user',revision:1,status:'pending',draft:{...data,github:'example-user'}}} : {}}`;
const b=await pixelBrowser();
try {
  const paused=await b.newPage();await paused.route('https://**/*',r=>r.abort());
  await paused.route('**/assets/account-*.js',r=>r.fulfill({contentType:'text/javascript',body:module}));
  await paused.addInitScript(()=>{sessionStorage.paused='functions/not-found'});await paused.goto(origin+'/submit/');
  await paused.getByText('The review endpoint was not found.',{exact:false}).waitFor();
  assert(!await paused.getByRole('button',{name:'Continue with GitHub'}).count());
  assert((await paused.getByRole('link',{name:'Site owner: enable submissions'}).getAttribute('href')).endsWith('/ops/SUBMISSIONS.md'));
  await paused.evaluate(()=>{sessionStorage.paused='schema'});await paused.getByRole('button',{name:'Check again'}).click();
  await paused.getByText('The review service answered but does not support',{exact:false}).waitFor();
  assert.equal(await paused.getByRole('button',{name:'Submit for review'}).count(),0);
  assert.equal(await paused.evaluate(()=>sessionStorage.getItem('submitted')),null);
  await paused.evaluate(()=>sessionStorage.removeItem('paused'));await paused.getByRole('button',{name:'Check again'}).click();
  await paused.getByLabel(question).waitFor();
  await paused.getByLabel(/Download URL/).fill('https://karnlinks.pages.dev/mod');
  await paused.getByLabel(/Mod icon URL/).fill('https://images.example.org/mod.png');
  await paused.getByLabel('Mod title').fill('Demo file');await paused.getByLabel('Description').fill('Test description.');
  await paused.getByLabel(question).selectOption('No');await paused.evaluate(()=>{sessionStorage.noReceipt='1'});
  await paused.getByRole('button',{name:'Submit for review'}).click();await paused.getByRole('alert').filter({hasText:'did not confirm a submission ID'}).waitFor();
  assert.equal(new URL(paused.url()).pathname,'/submit/');await paused.close();
  for(const answer of ['Yes','No']){
    const p=await b.newPage();await p.route('https://**/*',r=>r.abort());
    await p.route('**/assets/account-*.js',r=>r.fulfill({contentType:'text/javascript',body:module}));
    await p.goto(origin+'/submit/');const disclosure=p.getByLabel(question);await disclosure.waitFor();
    assert.equal(await disclosure.inputValue(),'');
    await p.getByLabel(/Download URL/).fill('https://karnlinks.pages.dev/mod');
    await p.getByLabel(/Mod icon URL/).fill('https://images.example.org/mod.png');
    await p.getByLabel('Mod title').fill('Demo file');await p.getByLabel('Description').fill('Tested description.');
    await p.getByRole('button',{name:'Submit for review'}).click();assert.equal(await p.evaluate(()=>sessionStorage.getItem('submitted')),null);
    await disclosure.selectOption(answer);await p.getByRole('button',{name:'Submit for review'}).click();await p.waitForURL('**/account/submissions/');
    const v=await p.evaluate(()=>JSON.parse(sessionStorage.getItem('submitted')));assert.equal(v.usesAI,answer==='Yes');assert.equal(v.icon,'https://images.example.org/mod.png');assert.equal(v.description,'Tested description.');assert(!('github' in v || 'ownerUid' in v));
    await p.getByRole('link',{name:/Demo file/}).click();await p.getByRole('link',{name:'Edit submission'}).waitFor();assert.equal(new URL(p.url()).pathname,`/account/submissions/${id}/`);
    assert.equal(await p.getByText('Made with Generative Ai',{exact:true}).count(),answer==='Yes'?1:0);
    await p.getByRole('link',{name:'Edit submission'}).click();await disclosure.waitFor();assert.equal(new URL(p.url()).pathname,`/account/submissions/${id}/edit/`);assert.equal(await disclosure.inputValue(),answer);
    await disclosure.selectOption(answer==='Yes'?'No':'Yes');await p.getByRole('button',{name:'Send edit for review'}).click();await p.waitForURL('**/account/submissions/');
    const edit=await p.evaluate(()=>JSON.parse(sessionStorage.getItem('submitted')));assert.equal(edit.usesAI,answer!=='Yes');assert.equal(edit.id,id);assert.equal(edit.revision,1);await p.close();
  }
  console.log('New and edited forms, private canonical URLs and disclosure badges passed with Yes and No. No live writes.');
} finally {await b.close()}
