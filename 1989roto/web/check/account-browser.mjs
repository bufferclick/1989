// Isolated UX failures. The separate account-emulators check exercises the real Firebase popup and store.
import {pixelBrowser,checkFrame} from './monochrome.mjs';
import assert from 'node:assert/strict';
const base=process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4173';const browser=await pixelBrowser();
try {
  const page=await browser.newPage();await page.route('https://**/*',r=>r.abort());
  await page.route('**/assets/account-*.js',r=>r.fulfill({contentType:'text/javascript',body:`
let emit, session;export async function connect(c,changed){emit=changed;session=JSON.parse(sessionStorage.getItem('session'));emit(session)}
export async function enter(){if(window.testCode)throw Object.assign(Error(),{code:window.testCode});session={uid:'fixture',githubId:'12',handle:'Demo-Creator',label:'@Demo-Creator',ready:false,profileStatus:'read-denied'};emit(session);return session;}
export async function refresh(){session={...session,ready:true,joinedAt:1700000000000};sessionStorage.setItem('session',JSON.stringify(session));emit(session)}
export async function call(op,data){if(op==='submitOverlayV2'&&data.operation==='describe')return {revisionSchema:2};throw Error('Unexpected write');}
export async function leave(){sessionStorage.removeItem('session');emit(null)}export async function mine(){return {}};` }));
  await page.goto(base+'/account/'); const button=name=>page.getByRole('button',{name,exact:true}), login=button('Continue with GitHub');await login.waitFor();
  assert.equal(await page.locator('input').count(),0);await checkFrame(page,'GitHub welcome');
  for(const [code,message] of [['auth/popup-closed-by-user','cancelled'],['auth/popup-blocked','Allow pop-ups'],['auth/unauthorized-domain','not authorized'],['auth/operation-not-allowed','not enabled'],['auth/account-exists-with-different-credential','not been linked']]) {
    await page.evaluate(code=>{window.testCode=code},code);await login.click();await page.getByRole('alert').filter({hasText:message}).waitFor();await button('Close').click();
  }
  await page.evaluate(()=>{window.testCode=null});await login.click();await page.getByText('The database denied access to your private profile.',{exact:false}).waitFor();await page.getByRole('link',{name:'Profile setup for the site owner'}).waitFor();assert.equal(await page.getByRole('link',{name:'Submit a mod'}).count(),0);
  await button('Retry profile').click();await page.getByText('Member since').waitFor();await page.getByRole('link',{name:'Submit a mod'}).click();await page.getByLabel('Does this mod use generative AI in any way?').waitFor();assert.equal(await page.locator('form [name=github]').count(),0);await page.getByRole('link',{name:/Account|@Demo-Creator/,exact:true}).click();await button('Sign out').click();await login.waitFor();
  await page.route('**/public-config.js',r=>r.fulfill({contentType:'text/javascript',body:'window.ROTO_CONFIG={};'}));await page.reload();await page.getByText('Accounts aren’t configured on this site yet.').waitFor();assert.equal(await login.count(),0);
  console.log('GitHub-only UI: one action; blocked, cancelled and misconfigured provider; incomplete profile/retry; sign-out and unconfigured installation passed.');
}finally{await browser.close();}
