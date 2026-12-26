// Actual signInWithPopup + Firebase's simulated GitHub chooser, Auth session and RTDB.
// No real GitHub credentials, OAuth grants, production users or database writes.
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
import {initializeTestEnvironment} from '@firebase/rules-unit-testing';
import {localAccountAdmin} from '../../functions/test/callable-http.mjs';
import {upgradeEmulatorRules} from '../../functions/test/upgrade-emulator-rules.mjs';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {readFile} from 'node:fs/promises';
const projectId='demo-1989',base='http://127.0.0.1:4173';
// Start with the exact read-only/password rules reported on the live site. Publishing
// the replacement below changes only the emulator's policy, not its Auth users or data.
const env=await initializeTestEnvironment({projectId,database:{host:'127.0.0.1',port:9000,
  rules:await readFile(new URL('../../ops/rule-history/password-read-only.snapshot.json',import.meta.url),'utf8')}});
const config={apiKey:'demo-only',appId:'1:123:web:abcd',projectId,authDomain:projectId+'.firebaseapp.com',databaseURL:`https://${projectId}.firebaseio.com`,region:'europe-west1'};
const wire=await localAccountAdmin();
const {outputFiles}=await build({stdin:{resolveDir:fileURLToPath(new URL('../',import.meta.url)),contents:`
import {initializeApp} from 'firebase/app';import {getAuth,connectAuthEmulator} from 'firebase/auth';import {getDatabase,connectDatabaseEmulator} from 'firebase/database';import {getFunctions,connectFunctionsEmulator} from 'firebase/functions';import {connect as realConnect} from './src/account.js';export * from './src/account.js';
export function connect(cfg,...args){if(cfg.projectId!=='demo-1989')throw Error('Demo project only');const app=initializeApp(cfg);connectAuthEmulator(getAuth(app),'http://127.0.0.1:9099',{disableWarnings:true});connectDatabaseEmulator(getDatabase(app),'127.0.0.1',9000);connectFunctionsEmulator(getFunctions(app,cfg.region),'127.0.0.1',${wire.port});return realConnect(cfg,...args);}`},bundle:true,format:'esm',write:false});
let diagnosticPage;
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN});
try {
  const ctx=await browser.newContext(),page=diagnosticPage=await ctx.newPage();let display='2-test-creator',creatorId;const failures=[];page.on('pageerror',e=>failures.push(e.name));
  await ctx.route('**/*',async r=>{
    const url=new URL(r.request().url());
    // Google's static gapi iframe library is used even by Firebase's local popup resolver.
    if(url.protocol==='https:' && ['apis.google.com','www.gstatic.com'].includes(url.hostname))return r.continue();
    if(url.hostname==='api.github.com' && /^\/user\/\d+$/.test(url.pathname)) return r.fulfill({json:{id:url.pathname.split('/').pop(),login:url.pathname.endsWith('/266074872')?'bufferclick':creatorId && !url.pathname.endsWith('/'+creatorId)?'Demo-'+url.pathname.split('/').pop():display}});
    if(url.hostname==='modsfor1989-default-rtdb.europe-west1.firebasedatabase.app' && url.pathname==='/catalog.json') return r.fulfill({response:await ctx.request.get('http://127.0.0.1:9000/catalog.json?ns=demo-1989')});
    if(url.hostname!=='127.0.0.1')return r.abort();
    if(url.pathname==='/public-config.js')return r.fulfill({contentType:'text/javascript',body:'window.ROTO_CONFIG='+JSON.stringify(config)});
    if(/^\/assets\/account-[A-Z0-9]+\.js$/.test(url.pathname))return r.fulfill({contentType:'text/javascript',body:outputFiles[0].text});
    return r.continue();
  });
  await page.goto(base+'/account/');const btn=name=>page.getByRole('button',{name,exact:true});
  const chooser=async()=>{const [win]=await Promise.all([ctx.waitForEvent('page'),btn('Continue with GitHub').click()]);await win.waitForURL('http://127.0.0.1:9099/emulator/auth/handler**');return win;};
  let win=await chooser();await win.locator('#add-account-button').click();await win.locator('#email-input').fill('demo-creator@example.test');await win.locator('#display-name-input').fill('Test display, not a login');await win.locator('#screen-name-input').fill(display);await win.locator('#sign-in').click();
  const ready=async(label)=>{await page.getByRole('heading',{name:'@'+label,exact:true}).waitFor();await page.getByText('Member since',{exact:true}).waitFor()};
  await page.getByText('The database has no profile for this account,',{exact:false}).waitFor();
  await btn('Sign out').waitFor();assert.equal(await page.getByRole('link',{name:'Submit a mod'}).count(),0);
  const users=await fetch(`http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/projects/${projectId}/accounts:batchGet`,{headers:{Authorization:'Bearer owner'}});assert.equal(users.status,200);
  const linked=(await users.json()).users.filter(u=>u.providerUserInfo?.some(p=>p.providerId==='github.com' && /^\d{40}$/.test(p.rawId)));
  assert.equal(linked.length,1);const [u]=linked;assert(u.localId);
  await env.withSecurityRulesDisabled(async c=>assert.equal((await c.database().ref('profiles/'+u.localId).once('value')).exists(),false));
  await upgradeEmulatorRules();
  await btn('Retry profile').click();await ready(display);
  console.log('PASS: previously denied GitHub profile transaction recovered by changing only the RTDB rules, then Retry profile in the same browser session.');
  async function inspect(){let data;await env.withSecurityRulesDisabled(async c=>{data=(await c.database().ref('profiles').once('value')).val()});return data;}
  const all=await inspect();const fresh=Object.entries(all).filter(([uid,p])=>!['owner','staff','old'].includes(uid)&&/^\d{40}$/.test(p.githubId));assert.equal(fresh.length,1);
  const [uid,record]=fresh[0];creatorId=record.githubId;assert.deepEqual(Object.keys(record).sort(),['githubId','joinedAt']);assert(Number.isSafeInteger(record.joinedAt)&&record.joinedAt>0);
  // The user's actual Firebase UID and provider identity must agree with the private record.
  assert.equal(uid,u.localId);assert(u.providerUserInfo.some(p=>p.providerId==='github.com'&&p.rawId===record.githubId));
  display='renamed-creator';await page.reload();await ready(display);await btn('Sign out').click();win=await chooser();await win.locator('.js-reuse-account').first().click();await ready(display);assert.deepEqual((await inspect())[uid],record);
  // A real denied read must not become a fabricated profile or a fresh GitHub login.
  await env.withSecurityRulesDisabled(c=>c.database().ref(`bans/${uid}`).set({at:1}));
  await page.reload();await page.getByText('The database denied access to your private profile.',{exact:false}).waitFor();
  await btn('Sign out').waitFor();assert.equal(await page.getByRole('link',{name:'Submit a mod'}).count(),0);assert.equal(await page.getByText('Member since',{exact:true}).count(),0);
  await env.withSecurityRulesDisabled(c=>c.database().ref(`bans/${uid}`).remove());
  await btn('Retry profile').click();await ready(display);assert.deepEqual((await inspect())[uid],record);
  await page.goto(base+'/admin/');await page.getByText('This account does not have access.',{exact:false}).waitFor();assert.equal(await page.getByRole('link',{name:'Post announcement'}).count(),0);assert.deepEqual(failures,[]);
  console.log('PASS: actual GitHub-provider popup against demo Auth, first-time private UID/ID record, persistent session, repeat GitHub identity and unchanged join date, rename display, denied profile read/recovery without new OAuth, and non-staff denial. No production OAuth.');
  // Repeat the reported journey: an already signed-in creator opens /submit/. No mocked
  // submission endpoint is served. The actual Firebase database must acknowledge the private revision.
  await page.goto(base+'/account/');await ready(display);
  await page.getByRole('link',{name:'Submit a mod'}).click();
  const ai=page.getByLabel('Does this mod use generative AI in any way?');await ai.waitFor();
  await page.getByLabel(/Download URL/).fill('https://karnlinks.pages.dev/wire-fixture');
  await page.getByLabel(/Mod icon URL/).fill('https://images.example.org/wire.png');
  await page.getByLabel('Mod title').fill('Wire test mod');await page.getByLabel('Description').fill('A private test in the demo project.');
  await ai.selectOption('No');await btn('Submit for review').click();
  await Promise.race([page.waitForURL('**/account/submissions/'),page.locator('form .error:not(:empty)').waitFor().then(async()=>{throw Error('Demo form rejected write: '+await page.locator('form .error').innerText())})]);
  await page.getByRole('link',{name:/Wire test mod/}).click();await page.getByRole('link',{name:'Edit submission'}).waitFor();
  const id=new URL(page.url()).pathname.split('/').at(-2);assert.match(id,/^[-_A-Za-z0-9]{20}$/);
  await env.withSecurityRulesDisabled(async c=>{
    const v=(await c.database().ref(`submissions/${uid}/${id}`).once('value')).val();
    assert.equal(v.status,'pending');assert.equal(v.ownerUid,uid);assert.equal(v.githubId,record.githubId);assert.equal(v.draft.github,undefined);assert.equal(v.draft.usesAI,false);assert.equal(v.draft.icon,'https://images.example.org/wire.png');
    assert.equal((await c.database().ref(`catalog/${id}`).once('value')).exists(),false);
  });
  assert.deepEqual(failures,[]);
  console.log('PASS: GitHub popup → direct SDK multi-location write → private demo database receipt with immutable creator, icon and explicit No. No submission callable or production write.');
  await page.goto(base+'/mods/fast-intro/');await btn('Like Fast Intro mod').click();await page.getByText('Liked by @'+display,{exact:true}).waitFor();
  await btn('Likes').click();await page.getByRole('dialog').getByRole('link',{name:'@'+display}).waitFor();await page.mouse.click(3,3);assert.equal(await page.getByRole('dialog').count(),0);
  await page.goto(base+'/moderation/');await page.getByText('This account does not have access.',{exact:false}).waitFor();assert.equal(await btn('Registration IP…').count(),0);
  await page.goto(base+'/account/');await ready(display);await btn('Sign out').click();await wire.directoryFixtures();
  win=await chooser();await win.locator('.js-reuse-account[data-id-token*="266074872"]').click();await page.getByRole('link',{name:'Moderation',exact:true}).waitFor();
  await page.getByRole('link',{name:'Moderation',exact:true}).click();await page.getByText('Account ID: wire-auth-only',{exact:true}).waitFor();
  await page.getByRole('link',{name:'All submitted mods'}).click();await page.getByRole('link',{name:/Wire test mod/}).click();
  await btn('Accept').click();await btn('Approve this revision').click();await page.getByText('approved / revision 1',{exact:true}).waitFor();
  await env.withSecurityRulesDisabled(async c=>{const v=(await c.database().ref('catalog/'+id).once('value')).val();assert.equal(v.github,display);assert.equal(v.githubId,creatorId);assert.equal(v.usesAI,false);});
  const reviewURL=page.url();await page.goto(base+'/mods/community/'+id+'/');await btn('Like Wire test mod').click();await btn('Unlike Wire test mod').waitFor();await page.goto(reviewURL);
  await btn('Mod access…').click();await btn('Restrict submissions').click();await page.getByText('Mod submissions restricted.',{exact:true}).waitFor();
  await page.goto(base+'/moderation/');const member=page.getByRole('listitem').filter({has:page.getByText('Account ID: '+uid,{exact:true})});await member.getByText('Mod submissions restricted',{exact:true}).waitFor();
  await member.getByRole('button',{name:'Registration IP…'}).click();await page.getByText(/No recent server-verified/).waitFor();await page.keyboard.press('Escape');
  await page.goto(base+'/mods/fast-intro/');await btn('Like Fast Intro mod').click();await page.getByText('Liked by @'+display+' and 1 other',{exact:true}).waitFor();
  await btn('Likes').click();await page.getByRole('dialog').getByRole('link',{name:'@bufferclick'}).waitFor();await page.mouse.click(3,3);await btn('Unlike Fast Intro mod').click();await page.getByText('Liked by @'+display,{exact:true}).waitFor();
  assert.deepEqual(failures,[]);
  console.log('PASS: browser owner-only directory including Auth-only member, queue, direct approval, restrictions, distinct unavailable IP control, persistent hearts, both usernames/profile links and backdrop dismissal.');
}catch(e){if(diagnosticPage?.url().startsWith(base+'/'))console.error('Demo page status:',(await diagnosticPage.locator('main').innerText()).slice(-480));throw e;}finally{await browser.close();await wire.close();await env.cleanup();}
