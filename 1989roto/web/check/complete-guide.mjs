// Compare the actual deployed book (HTML AND download) to the expected local
// chapter sequence. Compatibility URLs are bookmarks, never a second guide.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {handbook,txtPath,oldChapters} from '../handbook/book.mjs';
import {pixelBrowser} from './monochrome.mjs';
const live=process.argv.includes('--live'),origin=live?'https://1989.ro.to':process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4173';
if(!live)assert(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const expected=await handbook();
for(const path of [txtPath,'/guide/ai/author-prompt.txt','/guide/authoring/offline-guide.txt']){const r=await fetch(origin+path);assert.equal(r.status,200);assert.equal(await r.text(),expected.text,path);}
const browser=await pixelBrowser();try{
  for(const width of [320,1024]){
    const ctx=await browser.newContext({javaScriptEnabled:false,viewport:{width,height:844}}),p=await ctx.newPage();
    for(const route of ['/','/downloads/']){
      await p.goto(origin+route);for(const name of ['android','windows']){
        const link=p.locator(`.releases a[href="/downloads/${name}/"]`),svg=link.locator('.product-icon svg');assert(await svg.isVisible());assert.equal(await svg.locator('path').getAttribute('fill'),'currentColor');const box=await svg.boundingBox();assert(box.width>=24&&box.height>=24);
      }assert((await p.locator('a[href="/downloads/windows/"]').innerText()).includes('Future release'));
    }
    await p.goto(origin+'/guide/');const file=p.locator('main a').first();assert.equal(await file.innerText(),'Download entire guide as .txt');assert.equal(await file.getAttribute('href'),txtPath);assert.equal(await file.getAttribute('download'),'1989-guide.txt');
    assert.deepEqual(await p.locator('section[data-chapter]').evaluateAll(els=>els.map(el=>el.dataset.chapter)),expected.sections.map(s=>s.id));
    for(const {id,title,html} of expected.sections){
      const matches=await p.locator('#ch-'+id).evaluate((el,{title,html})=>{
        const dom=new DOMParser().parseFromString(html,'text/html');const c=el.cloneNode(true);c.querySelector('p.chapter-number').remove();const h=c.querySelector('h2');if(h.textContent!==title)return false;h.remove();c.querySelector('a.back-to-book').remove();return c.textContent===dom.body.textContent&&el.checkVisibility();
      },{title,html});assert(matches,id);
    }
    assert.equal(await p.locator('main a[href*="/guide/ai/"],main a[href*="/guide/authoring/"],#complete-ai-text').count(),0);
    await p.getByRole('link',{name:/Case study: Custom Theme Songs/}).click();await p.waitForURL('**/guide/#ch-music');assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    for(const [old,id] of Object.entries(oldChapters)){await p.goto(origin+'/guide/'+old+'/');await p.waitForURL('**/guide/#ch-'+id);assert(await p.locator('#ch-'+id).isVisible());}
    await ctx.close();
  }
  console.log(`${expected.sections.length} complete chapters including all source listings and both platform marks read without JavaScript. Single TXT SHA-256 ${createHash('sha256').update(expected.text).digest('hex')}.`);
}finally{await browser.close();}
