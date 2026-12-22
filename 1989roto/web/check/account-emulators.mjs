// Genuine SDK, Auth emulator and RTDB rules; no production config or real passwords.
// Only the non-shipping test entry connects the SDKs to loopback.
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
import {initializeTestEnvironment} from '@firebase/rules-unit-testing';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {readFile} from 'node:fs/promises';

const projectId='demo-1989';
const env=await initializeTestEnvironment({projectId,database:{host:'127.0.0.1',port:9000,rules:await readFile(new URL('../../database.rules.json',import.meta.url),'utf8')}});
const config={apiKey:'demo-only',appId:'1:123:web:abcd',projectId,authDomain:projectId+'.firebaseapp.com',databaseURL:`https://${projectId}.firebaseio.com`,region:'europe-west1'};
const {outputFiles}=await build({stdin:{resolveDir:fileURLToPath(new URL('../',import.meta.url)),contents:`
import {initializeApp} from 'firebase/app';import {getAuth,connectAuthEmulator} from 'firebase/auth';import {getDatabase,connectDatabaseEmulator} from 'firebase/database';
import {connect as realConnect} from './src/account.js';export {enter,leave,mine,queue,call} from './src/account.js';
export function connect(cfg,...args){if(cfg.projectId!=='demo-1989')throw Error('Demo project only');const app=initializeApp(cfg);connectAuthEmulator(getAuth(app),'http://127.0.0.1:9099',{disableWarnings:true});connectDatabaseEmulator(getDatabase(app),'127.0.0.1',9000);return realConnect(cfg,...args);}`},bundle:true,format:'esm',write:false});
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN});
try {
  const page=await browser.newPage(); const failures=[]; page.on('pageerror',e=>failures.push(e.name));
  await page.route('**/*',r=>{
    const u=new URL(r.request().url()); if(u.hostname!=='127.0.0.1')return r.abort();
    if(u.pathname==='/public-config.js')return r.fulfill({contentType:'text/javascript',body:'window.ROTO_CONFIG='+JSON.stringify(config)});
    if(/^\/assets\/account-[A-Z0-9]+\.js$/.test(u.pathname))return r.fulfill({contentType:'text/javascript',body:outputFiles[0].text});
    return r.continue();
  });
  await page.goto('http://127.0.0.1:4173/account/');const btn=(scope,name)=>scope.getByRole('button',{name,exact:true});const dialog=page.getByRole('dialog');
  const name=dialog.getByLabel('Username',{exact:true}),password=dialog.getByLabel('Password',{exact:true});
  const secret=randomUUID(),handle='four';
  await btn(page,'Create an account').click();await name.fill('abc');await btn(dialog,'Next').click();assert.equal(await name.evaluate(e=>e.validity.valid),false);
  assert.equal(await name.getAttribute('maxlength'),'15');await name.fill('Buffer');await btn(dialog,'Next').click();await dialog.getByRole('alert').filter({hasText:'reserved'}).waitFor();
  await name.fill('a'.repeat(15));await btn(dialog,'Next').click();await password.fill(secret);await btn(dialog,'Show password').click();assert.equal(await password.getAttribute('type'),'text');
  await btn(dialog,'Change username').click();await name.fill('Four');await btn(dialog,'Next').click();assert.equal(await password.inputValue(),'');assert.equal(await password.getAttribute('type'),'password');
  await password.fill(secret);await btn(dialog,'Show password').click();await btn(dialog,'Hide password').click();assert.equal(await password.inputValue(),secret);
  await btn(dialog,'Create account').click();const profile=page.getByRole('heading',{name:'@'+handle});await profile.waitFor();await page.getByText('Member since').waitFor();
  await page.reload();await profile.waitFor();await btn(page,'Sign out').click();await btn(page,'Create an account').click();await name.fill(handle);await btn(dialog,'Next').click();await password.fill(secret);await btn(dialog,'Create account').click();await dialog.getByRole('alert').filter({hasText:'unavailable'}).waitFor();
  await btn(dialog,'Close dialog').click();await btn(page,'Sign in').click();await name.fill(handle);await password.fill('wrong-'+secret);await btn(dialog,'Sign in').click();await dialog.getByRole('alert').filter({hasText:'Incorrect'}).waitFor();
  await password.fill(secret);await btn(dialog,'Sign in').click();
  try { await profile.waitFor({timeout:12000}); } catch {
    const message=(await page.locator('#dialog-body .error, #toast').allTextContents()).join(' / ');
    throw Error('Real repeat sign-in did not restore the profile: '+message.slice(0,350));
  }
  await page.goto('http://127.0.0.1:4173/admin/');await page.getByText('This account does not have access.',{exact:false}).waitFor();
  // Verify the UID through the public Auth API, not an emulator admin/export endpoint.
  const identity=await fetch('http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-only',{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:handle+'@users.1989.invalid',password:secret,returnSecureToken:true})
  });assert.equal(identity.status,200,'Local Auth verification failed');
  const {localId:uid,email}=await identity.json();assert.equal(email,handle+'@users.1989.invalid');assert.match(uid,/^[A-Za-z0-9_-]{1,128}$/);
  await env.withSecurityRulesDisabled(async c=>{
    const data=(await c.database().ref('profiles/'+uid).once('value')).val();assert.deepEqual(Object.keys(data).sort(),['joinedAt','username']);assert.equal(data.username,handle);assert(Number.isSafeInteger(data.joinedAt)&&data.joinedAt>0);
  });
  assert.deepEqual(failures,[]);console.log('PASS: real Auth registration and duplicate rejection, wrong/correct password, show/hide/reset, session reload, private UID-keyed RTDB profile with server time and no password, non-staff denial. Demo project only.');
} finally {await browser.close();await env.cleanup();}
