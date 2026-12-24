// Hold the initial anonymous catalogue request open across the first paint. Verify
// one GET, one ready list on navigation, and no private collection in speculative reads.
import assert from 'node:assert/strict';import {pixelBrowser} from './monochrome.mjs';
const origin=process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4173',b=await pixelBrowser(),id='abcdefghijklmnopqrst';
try{
 const p=await b.newPage();const reads=[];let finish;const ready=new Promise(r=>finish=r);
 await p.route('**/public-config.js',r=>r.fulfill({contentType:'text/javascript',body:'window.ROTO_CONFIG={}'}));
 await p.route('https://**/*',async r=>{const path=new URL(r.request().url()).pathname;if(r.request().url().includes('firebasedatabase.app')) {reads.push(path);if(path==='/catalog.json'){await ready;return r.fulfill({json:{[id]:{title:'Warm listing',description:'Approved',category:'Other',download:'https://karnlinks.pages.dev/demo',github:'Example',creator:'Example',publishedAt:42}}});}return r.fulfill({json:null});}return r.abort();});
 await p.goto(origin+'/');const mods=p.getByRole('link',{name:'Mods',exact:true});await p.locator('#entry-screen').waitFor();assert.equal(await p.locator('nav').isVisible(),false);finish();await mods.click();
 await p.getByRole('heading',{name:'Warm listing'}).waitFor();await p.getByRole('article').filter({hasText:'Warm listing'}).getByRole('link').click();await p.getByRole('link',{name:'Download .roto'}).waitFor();assert.equal(new URL(p.url()).pathname,'/mods/community/'+id+'/');
 assert.deepEqual(reads.sort(),['/announcements.json','/catalog.json']);assert.doesNotMatch(await p.locator('#view').innerText(),/Reading|Loading/);
 console.log('First navigation and detail used the already-warmed catalogue without private preloads.');
 // A blocked app module cannot mark the route ready. The shell itself must reveal
 // real content at the deadline and spare the next page a second twelve-second wait.
 const offline=await b.newPage();await offline.clock.install();
 await offline.route('**/app.js?*',r=>r.abort());await offline.route('https://**/*',r=>r.abort());
 await offline.goto(origin+'/guide/');const nav=offline.getByRole('navigation',{name:'Main navigation'});
 assert.equal(await offline.locator('#entry-screen').isVisible(),true);
 assert.equal(await nav.isVisible(),false);await offline.clock.fastForward(12001);await nav.waitFor();
 await nav.getByRole('link',{name:'Downloads'}).click();await offline.waitForURL('**/downloads/',{waitUntil:'load'});assert.equal(await offline.locator('html').getAttribute('data-preparing'),null,'Static next page did not inherit ready edition');
 assert.equal(await offline.locator('#entry-screen').isVisible(),false);assert.equal(await nav.isVisible(),true);
 console.log('With the app module blocked, the static guide opened at the deadline and Downloads opened without another splash.');
}finally{await b.close();}

// The app shell, not storage of an identity claim, carries the session across public links.
const shell=await pixelBrowser();try{
 const p=await shell.newPage();await p.route('https://**/*',r=>r.abort());
 await p.route('**/assets/account-*.js',r=>r.fulfill({contentType:'text/javascript',body:`export async function connect(c,emit){window.boots=(window.boots||0)+1;await new Promise(r=>setTimeout(r,100));emit({uid:'demo',githubId:'12',handle:'Demo',label:'@Demo',ready:true,profileStatus:'ready'});}export async function readLikes(){return ['12']}export function watchLikes(mod,ok){const t=setTimeout(()=>ok(['12']),80);return ()=>clearTimeout(t);}`}));
 await p.goto(origin+'/');await p.getByRole('link',{name:'@Demo',exact:true}).waitFor();await p.locator('#entry-screen').waitFor({state:'hidden'});
 await p.evaluate(()=>{window.shellMarker=true;window.guestFlash=false;new MutationObserver(()=>{if(document.querySelector('#account span').textContent==='Account')window.guestFlash=true}).observe(document.querySelector('#account'),{childList:true,subtree:true});});
 await p.getByRole('navigation').getByRole('link',{name:'Mods',exact:true}).click();await p.getByRole('heading',{name:'Mod catalogue'}).waitFor();const card=p.getByRole('article').filter({has:p.getByRole('heading',{name:'Performance Stats',exact:true})});await card.getByText('Liked by @Demo').waitFor();await card.getByRole('link').click();await p.getByRole('link',{name:'Download .roto'}).waitFor();await p.getByText('Liked by @Demo').waitFor();await p.goBack();await p.getByRole('heading',{name:'Mod catalogue'}).waitFor();assert.deepEqual(await p.evaluate(()=>[window.shellMarker,window.guestFlash,window.boots]),[true,false,1]);
 console.log('One session bootstrap across home, catalogue, detail and Back; no guest-label flash, warm hearts retained.');
}finally{await shell.close();}
