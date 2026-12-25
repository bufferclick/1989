// Real browser: native hashes and site-wide theme choice, including mobile, storage denial and no JS.
import assert from 'node:assert/strict';
import {handbook} from '../handbook/book.mjs';
import {pixelBrowser} from './monochrome.mjs';
const live=process.argv.includes('--live'), origin=live?'https://1989.ro.to':process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4173';
if(!live)assert(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const b=await pixelBrowser();
try {
  for(const width of [320,800,1360]){
    const ctx=await b.newContext({viewport:{width,height:800},colorScheme:'dark'}),p=await ctx.newPage();
    if(!live)await ctx.route('https://**/*',r=>r.abort());
    await p.goto(origin+'/guide/');await p.locator('[data-docs][data-enhanced]').waitFor();await p.locator('#entry-screen').waitFor({state:'hidden'});
    const picker=p.getByRole('combobox',{name:'Color theme'}), drawer=p.locator('#book-contents'), tree=drawer.locator('nav'), search=drawer.getByRole('searchbox');
    const color=()=>p.evaluate(()=>getComputedStyle(document.documentElement).colorScheme);
    const one=async id=>{await p.locator('#ch-'+id).waitFor({state:'visible'});assert.deepEqual(await p.locator('section[data-chapter]:not([hidden])').evaluateAll(s=>s.map(v=>v.dataset.chapter)),[id]);assert.equal(await tree.locator('[aria-current=page]').getAttribute('href'),'/guide/#ch-'+id);};
    assert.equal(await picker.inputValue(),'system');assert.equal(await color(),'dark');await p.emulateMedia({colorScheme:'light'});assert.equal(await color(),'light');
    await picker.selectOption('dark');assert.equal(await color(),'dark');await p.reload();await p.locator('#entry-screen').waitFor({state:'hidden'});assert.equal(await picker.inputValue(),'dark');await one('reading');
    assert.equal(await p.locator('main a').first().getAttribute('download'),'1989-guide.txt');
    assert.equal(await drawer.evaluate(n=>n.open),width>800);
    if(width>800){const rail=await drawer.boundingBox(),reader=await p.locator('.docs-reader').boundingBox();assert(rail.x+rail.width<=reader.x);assert(await p.getByRole('navigation',{name:'On this page'}).isVisible());}
    await p.keyboard.press('/');await search.fill('no-such-1989-chapter');assert(await drawer.getByText('No matching chapters.').isVisible());await search.fill('custom theme');
    await tree.getByRole('link',{name:/Case study: Custom Theme Songs/}).click();await one('music');assert.equal(new URL(p.url()).hash,'#ch-music');
    if(width<=800)assert.equal(await drawer.evaluate(n=>n.open),false);
    await p.evaluate(()=>window.__readerShell=document.querySelector('[data-docs]'));
    await p.getByRole('navigation',{name:'Adjacent chapters'}).locator('a.next').click();await one('new-slot');await p.goBack();await one('music');await p.goForward();await one('new-slot');assert(await p.evaluate(()=>window.__readerShell===document.querySelector('[data-docs]')));
    await p.goto(origin+'/guide/#ch-music--1');await one('music');assert(await p.locator('#ch-music--1').isVisible());assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if(!live && width===1360){
      await p.goto(origin+'/guide/#ch-workshop');await one('workshop');const block=p.locator('#ch-workshop .code-sample').first(),code=await block.locator('code').textContent();
      assert.equal(JSON.parse(code).id,'example.practice-menu');
      await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.__copied=text;}}}));await block.getByRole('button').click();assert.equal(await p.evaluate(()=>window.__copied),code);
      await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw Error('Denied');}}}));await block.getByRole('button').click();await block.getByRole('button',{name:'Selected — copy'}).waitFor();assert.equal(await p.evaluate(()=>getSelection().toString()),code);
    }
    if(!live && width===1360){
      await p.goto(origin+'/guide/#ch-lab-packs');await one('lab-packs');
      const local=p.locator('#ch-lab-packs .code-sample').filter({hasText:'mods-src/textures/overlay/actors/granny-visual.json'}),save=local.getByRole('link',{name:'Save file'});
      assert.equal(await save.getAttribute('download'),'granny-visual.json');
      const bytes=await save.evaluate(async a=>await (await fetch(a.href)).text());assert.equal(bytes,'{"profile":"living-granny"}\n');
      await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.__copied=text;}}}));await local.getByRole('button').click();assert.equal(await p.evaluate(()=>window.__copied),bytes);
    }
    await p.getByRole('link',{name:'Downloads',exact:true}).click();await p.waitForURL('**/downloads/');await p.locator('.releases').waitFor();assert.equal(await color(),'dark');
    await picker.selectOption('light');await p.emulateMedia({colorScheme:'dark'});assert.equal(await color(),'light');await picker.selectOption('system');assert.equal(await color(),'dark');
    await p.getByRole('link',{name:'Guide',exact:true}).click();await one('reading');await p.emulateMedia({colorScheme:'light'});assert.equal(await color(),'light');
    if(!live && width===1360){
      const peer=await ctx.newPage();await peer.goto(origin+'/account/');const peerPicker=peer.getByRole('combobox',{name:'Color theme'});
      await peerPicker.selectOption('dark');await p.waitForFunction(()=>document.documentElement.dataset.theme==='dark');assert.equal(await picker.inputValue(),'dark');
      // Clearing a local override restores each tab's own system scheme.
      await peerPicker.selectOption('system');await p.waitForFunction(()=>!document.documentElement.dataset.theme);assert.equal(await color(),'light');await peer.close();
    }
    await ctx.close();
  }
  const no=await b.newContext({javaScriptEnabled:false,colorScheme:'dark',viewport:{width:390,height:844}}),p=await no.newPage();await p.goto(origin+'/guide/');assert.equal(await p.locator('[data-chapter]:visible').count(),(await handbook()).sections.length);assert.equal(await p.evaluate(()=>getComputedStyle(document.documentElement).colorScheme),'dark');await no.close();
  const blocked=await b.newContext({colorScheme:'dark'});await blocked.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('disabled');}}));const tab=await blocked.newPage();await tab.goto(origin+'/mods/');await tab.getByRole('combobox',{name:'Color theme'}).selectOption('light');assert.equal(await tab.evaluate(()=>getComputedStyle(document.documentElement).colorScheme),'light');await blocked.close();
  console.log('Verified chapter filter, mobile menu, desktop sidebar, previous/next, Back/Forward, subsection permalinks, complete no-JS book and site-wide System/Light/Dark.');
} finally {await b.close();}
