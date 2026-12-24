// Check what readers see without JS, including the final line of the released text.
// The optional live check visits public Pages only: no profile, login or mod submission.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {topics} from '../guide.mjs';
import {pixelBrowser} from './monochrome.mjs';
const live=process.argv.includes('--live'), origin=live?'https://1989.ro.to':process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4173';
if(!live)assert(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const response=await fetch(origin+'/guide/ai/author-prompt.txt');assert.equal(response.status,200);
const text=await response.text();
const here = rel=>new URL(rel, import.meta.url);
if(live){
  // Live checks describe the deployed PR, NOT a working branch's unpublished guide.
  const {createHash}=await import('node:crypto');
  assert.equal(createHash('sha256').update(text).digest('hex'),'3d81da4abc86da0c63f37bea4a62ffb49c36bdbdda03a6a820db9fac8387c69b');
}else{
  const source=await readFile(here('../../Ai knowledge.readme'),'utf8').catch(e=>{if(e.code!=='ENOENT')throw e;return readFile(here('../../roto-mod-instructions.readme'),'utf8')});
  assert.equal(text,source);
}
const chapters=['authoring','format','install','testing','publishing'];
const b=await pixelBrowser();try{
  for(const width of [320,1024]){
    const ctx=await b.newContext({javaScriptEnabled:false,viewport:{width,height:844}}),p=await ctx.newPage();
    for(const route of ['/','/downloads/']){
      await p.goto(origin+route);for(const name of ['android','windows']){
        const link=p.locator(`.releases a[href="/downloads/${name}/"]`),svg=link.locator('.product-icon svg');
        assert(await svg.isVisible());assert.equal(await svg.locator('path').getAttribute('fill'),'currentColor');
        const box=await svg.boundingBox();assert(box.width>=24&&box.height>=24);assert.equal((await link.locator('.product-icon').innerText()).trim(),'');
      }
      assert((await p.locator('a[href="/downloads/windows/"]').innerText()).includes('Future release'));
    }
    for(const path of ['/guide/','/guide/ai/','/guide/authoring/']){
      await p.goto(origin+path);const ids=await p.locator('[data-chapter]').evaluateAll(nodes=>nodes.map(n=>n.dataset.chapter));
      assert.equal(await p.locator('a[href$="/ops/SUBMISSIONS.md"]').count(),0);
      assert.equal(await p.getByText('Signed in but can’t submit?',{exact:true}).count(),0);
      if(path!=='/guide/ai/')assert.deepEqual(ids,path==='/guide/'?[...chapters,'mobile-signing','ai']:chapters);
      // Check every chapter's content, not just the presence of its heading or chapter link.
      for(const key of ids.filter(id=>id!=='ai')){
        const [title,html]=topics[key],hasTitle=!(path==='/guide/authoring/'&&key==='authoring');
        assert(await p.locator(`[data-chapter="${key}"]`).evaluate((node,{html,title,hasTitle})=>{
          const doc=new DOMParser().parseFromString(html,'text/html');
          return node.textContent===(hasTitle?title:'')+doc.body.textContent &&
            [...node.querySelectorAll('p,li,h2,h3,dt,dd,pre')].every(e=>e.checkVisibility()&&e.offsetHeight>0);
        },{html,title,hasTitle}),key);
      }
      if(path!=='/guide/authoring/'){
        const code=p.locator('#complete-ai-text');assert(await code.isVisible());assert.equal(await code.textContent(),text);
        assert(await code.evaluate(e=>e.parentElement.scrollHeight<=e.parentElement.clientHeight+1));
      }
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    await ctx.close();
  }
  if(!live){ // Clipboard permissions and data stay in this local test browser.
    const ctx=await b.newContext({permissions:['clipboard-read','clipboard-write']}),p=await ctx.newPage();await p.goto(origin+'/guide/ai/');
    await p.getByRole('button',{name:'Copy entire AI guide'}).click();await p.getByText('Complete guide copied.').waitFor();
    assert.equal(await p.evaluate(()=>navigator.clipboard.readText()),text);await ctx.close();
  }
  console.log('Both monochrome platform logos, five complete human chapters and every byte of the AI guide verified without JavaScript on mobile and desktop.');
}finally{await b.close();}
