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
 console.log('One bounded entry screen; first navigation and detail used the already-warmed catalogue without private preloads.');
}finally{await b.close();}
