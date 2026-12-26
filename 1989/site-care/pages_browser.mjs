// Carry ONLY an anonymous public HTTP cache across the deployment. Request routing would
// disable the cache; a new cold browser is not evidence about a returning phone.
import {checkModEdition} from './mod_edition.mjs';
import {createHash} from 'node:crypto';import {catalogue} from '../../1989roto/web/src/downloads.js';import assert from 'node:assert/strict';import os from 'node:os';import path from 'node:path';import fs from 'node:fs/promises';import {createRequire} from 'node:module';
const require=createRequire(new URL('../../1989roto/web/package.json',import.meta.url));const {chromium}=require('playwright-core');
const [phase,cache,revision='26.10']=process.argv.slice(2),manualUpdate=['26.12-manual','26.12-creators','26.12-community'].includes(revision),edition=manualUpdate?'26.12':revision.split('-')[0],site='https://1989.ro.to';assert(['before','after'].includes(phase)&&path.isAbsolute(cache));
const releases={
 '26.19-player':{previousPR:21,oldRoute:'/mods/',oldTitle:'Double Saturation',oldScript:'/app.js?v=d5ecf3d5079fb0cc',oldAsset:'assets/account-SHLBGPBQ.js'},
 '26.18-curated':{previousPR:19,oldRoute:'/mods/',oldTitle:'Legacy: Granny',oldScript:'/app.js?v=6307d1e5053653a9',oldAsset:'assets/account-SHLBGPBQ.js'},
 '26.18-collection':{previousPR:18,oldRoute:'/mods/?edition=26.17',oldTitle:'GrannyOptimized',oldScript:'/app.js?v=8a6d1b225f0bf961',oldAsset:'assets/account-SHLBGPBQ.js'},
 '26.17-docs':{previousPR:17,oldRoute:'/mods/?edition=26.16',oldTitle:'Granny Spawn Selector',oldScript:'/app.js?v=090b9cb9323adf1e',oldAsset:'assets/account-SHLBGPBQ.js'},
 '26.16-guide':{previousPR:16,oldRoute:'/mods/?edition=26.15',oldTitle:'Granny Spawn Selector',oldScript:'/app.js?v=a0f2e049b93d2fec',oldAsset:'assets/account-4EFUFLVH.js'},
 '26.15':{previousPR:15,oldRoute:'/mods/?edition=26.14',oldTitle:'Granny Spawn Selector',oldScript:'/app.js?v=aec7260f004448ef',oldAsset:'assets/account-4EFUFLVH.js'},
 // Pinned to the served PR 14 tree, not a locally rebuilt PR 14 app.js.
 '26.14':{previousPR:14,oldRoute:'/mods/?edition=26.13',oldTitle:'Pocket Menu',oldScript:'/app.js?v=2120201c78c90583',oldAsset:'assets/account-4EFUFLVH.js'},
 '26.13-navigation':{"previousPR": 13, "oldRoute": "/mods/?edition=26.13", "oldTitle": "Fast Intro mod", "oldScript": "/app.js?v=5e078fb784dd9c63", "oldAsset": "assets/account-RXPSRXGM.js"},
 '26.13':{"previousPR": 12, "oldRoute": "/mods/?edition=26.12", "oldTitle": "Fast Intro mod", "oldScript": "/app.js?v=d430090cdc4785a6", "oldAsset": "assets/account-RXPSRXGM.js"},
 '26.12-community':{previousPR:11,oldRoute:'/mods/?edition=26.12',oldTitle:'Fast Intro mod',oldScript:'/app.js?v=343ebcb39ddf39c9',oldAsset:'assets/account-FY6JRB7W.js'},
 '26.12-creators':{previousPR:10,oldRoute:'/mods/?edition=26.12',oldTitle:'Fast Intro mod',oldScript:'/app.js?v=adc4a3e812b0b7dd',oldAsset:'assets/account-6XOVHRSI.js'},
 '26.12-manual':{oldRoute:'/mods/?edition=26.12',oldTitle:'Fast Intro mod',oldScript:'/app.js?v=1c5e4e9ce6364a4c',oldAsset:'assets/account-2ZOADOMU.js'},
 '26.10':{oldRoute:'/mods/',oldTitle:'Buffer’s Speedrun mod',oldScript:'/app.js',oldAsset:'Buffers-Speedrun.roto'},
 '26.12':{oldRoute:'/mods/?edition=26.11',oldTitle:'Fast Intro mod',oldScript:'/app.js?v=f033198ed2a453dd',oldAsset:'roto-compiler-26.11/Fast-Intro.roto'},
 '26.11':{oldRoute:'/mods/?edition=26.10',oldTitle:'Fast Intro mod',oldScript:'/app.js?v=f867deb3cb0a6270',oldAsset:'roto-compiler-26.10/Fast-Intro.roto'},
};const old=releases[revision];assert(old);
const profile=await fs.mkdtemp(path.join(os.tmpdir(),'anonymous-roto-'));const context=await chromium.launchPersistentContext(profile,{executablePath:process.env.CHROME_BIN,headless:true,viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true,args:['--disk-cache-dir='+cache,'--disable-lcd-text']});
const p=await context.newPage();const card=title=>p.getByRole('article').filter({has:p.getByRole('heading',{name:title,exact:true})});
const stillCached=()=>p.evaluate(async ({oldScript,oldAsset})=>{try{const r=await fetch(oldScript,{cache:'only-if-cached',mode:'same-origin'});return r.ok&&(await r.text()).includes(oldAsset);}catch{return false;}},old);
async function currentCard(){const current=card('Fast Intro mod');await current.waitFor();const suffix=`/roto-compiler-${edition}/Fast-Intro.roto`;await p.waitForFunction(s=>Array.from(document.querySelectorAll('article a')).some(a=>a.href.endsWith(s)),suffix);assert((await current.getByRole('link').getAttribute('href')).endsWith(suffix));if(edition==='26.11')assert((await current.innerText()).includes('20×'));}
try{
 if(phase==='before'){
   await p.goto(site+old.oldRoute,{waitUntil:'domcontentloaded'});await card(old.oldTitle).waitFor();assert((await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));assert(await stillCached());
   console.log('Warmed the actual previous catalogue and its own JavaScript in an anonymous mobile browser.');
 }else{
   await p.goto(['26.13-navigation','26.14','26.15','26.16-guide','26.17-docs','26.18-collection','26.18-curated','26.19-player'].includes(revision)?site+'/':site+'/?edition='+edition,{waitUntil:'domcontentloaded'});assert(await stillCached(),'The previous module must still be readable from disk.');
   if(revision==='26.19-player'){
     assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));
     await checkModEdition(p,edition,22);assert.equal(await card('Legacy: Granny').count(),0);
     console.log('::notice title=Returning phone browser::PR 21 assets stayed cached; PR 22 served the 26.19 APK and the same eight mods.');
   }else if(revision==='26.18-curated'){
     assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));
     await checkModEdition(p,edition,21);assert.equal(await card('Legacy: Granny').count(),0);
     console.log('::notice title=Returning phone browser::PR 19 assets stayed cached; the new catalogue showed the eight current mods.');
   }else if(revision==='26.18-collection'){
     assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));
     await checkModEdition(p,edition,19);
     console.log('::notice title=Returning mobile browser::Cached PR 18 module retained; PR 19 served the current player, all 17 catalogue detail pages and compatible downloads.');
   }else if(revision==='26.17-docs'){
     assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));await p.locator('#entry-screen').waitFor({state:'hidden'});
     await p.getByRole('link',{name:'Guide',exact:true}).click();await p.locator('[data-docs][data-enhanced]').waitFor();assert.equal(await p.locator('main a').first().getAttribute('href'),'/guide/1989-guide.txt');
     await p.getByRole('combobox',{name:'Color theme'}).selectOption('dark');await p.locator('#book-contents > summary').click();await p.getByRole('searchbox',{name:'Filter chapters'}).fill('Custom Theme');await p.locator('.chapter-tree').getByRole('link',{name:/Case study: Custom Theme Songs/}).click();await p.waitForURL('**/guide/#ch-music');
     assert(await p.locator('#ch-music').isVisible());await p.getByRole('link',{name:'Mods',exact:true}).click();await p.waitForURL('**/mods/');await p.locator('article.card').first().waitFor();assert.equal(await p.locator('.site-revision').innerText(),'PR #18');assert.equal(await p.evaluate(()=>getComputedStyle(document.documentElement).colorScheme),'dark');
     const optimized=catalogue.find(m=>m.id==='buffer.granny-optimized');const link=card(optimized.title).getByRole('link');await link.click();await p.waitForURL('**/mods/granny-optimized/');const file=p.getByRole('link',{name:'Download .roto',exact:true});await file.waitFor();assert.equal(await file.getAttribute('href'),optimized.download);assert.match(await p.locator('.mod-description').innerText(),/Requires 1989 player 26.17/);
     const feed=await p.evaluate(async()=>{const r=await fetch('/catalogue.json',{cache:'no-store',credentials:'omit'});if(!r.ok)throw Error('No public feed');return r.json();});assert.equal(feed.mods.length,4);assert.deepEqual(feed.standalone.map(m=>m.download),[optimized.download]);assert(!feed.updates.some(m=>m.id===optimized.id));assert(feed.playerUpdates.some(m=>m.id===optimized.id&&m.requiresPlayer==='26.17'&&m.file===optimized.download));
     console.log('::notice title=Returning mobile browser::PR 17 module retained. PR 18 chapter navigation, complete TXT and dark mode across routes; separate GO file and compatible feed verified.');
   }else if(revision==='26.16-guide'){
     assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));await p.locator('#entry-screen').waitFor({state:'hidden'});
     await p.getByRole('link',{name:'Guide',exact:true}).click();await p.getByRole('link',{name:'Download entire guide as .txt'}).waitFor();assert.equal(await p.locator('main a').first().getAttribute('href'),'/guide/1989-guide.txt');
     await p.getByRole('link',{name:/Case study: Custom Theme Songs/}).click();await p.waitForURL('**/guide/#ch-music');await p.getByRole('link',{name:'Mods',exact:true}).click();await p.waitForURL('**/mods/');
     assert.equal(await p.locator('.site-revision').innerText(),'PR #17');const row=p.locator('article.card a.card-link[href="/mods/fast-intro/"]');await row.click();await p.getByRole('link',{name:'Download .roto'}).waitFor();assert.doesNotMatch(await p.locator('main').innerText(),/made (with|using) generative ai/i);
     console.log('::notice title=Returning mobile browser::Old PR 16 module retained; PR 17 served one complete guide and no mod disclosure label.');
   }else if(revision==='26.14'||revision==='26.15'){
     assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));
     await checkModEdition(p, revision, old.previousPR+1);
     console.log(`::notice title=Returning mobile browser::Cached PR ${old.previousPR} module retained. Checked canonical home, ${edition} APK, each mod page, its download and player-compatible feed anonymously.`);
   }else if(revision==='26.13-navigation'){
     await p.locator('#entry-screen').waitFor({state:'hidden'});assert.equal(await p.locator('[data-player-edition]').textContent(),'26.13');
     assert.equal(await p.locator('.site-revision').textContent(),'PR #14');await p.evaluate(()=>window.__rotoLiveTab=1);
     await p.getByRole('link',{name:/1989 for Android/}).click();await p.getByRole('link',{name:'Download APK'}).waitFor();assert((await p.locator('[data-player-apk]').getAttribute('href')).endsWith('/1989-player-v26.13/1989.apk'));
     await p.getByRole('navigation').getByRole('link',{name:'Mods',exact:true}).click();const stats=card('Performance Stats');await stats.getByRole('button',{name:'Likes',exact:true}).waitFor();await stats.getByRole('link').click();
     await p.waitForURL('**/mods/performance-stats/');await p.getByRole('link',{name:'Download .roto',exact:true}).waitFor();
     await p.getByRole('button',{name:'Likes',exact:true}).click();await p.getByRole('dialog',{name:'Likes',exact:true}).waitFor();await p.keyboard.press('Escape');await p.goBack();await card('Pocket Menu').getByRole('link').waitFor();
     assert.equal(await p.evaluate(()=>window.__rotoLiveTab),1);assert.equal(await p.locator('#account span').textContent(),'Account');
     console.log('::notice title=Returning mobile browser::Cached PR 13 module retained. Canonical live home, stable APK, catalogue, heart detail and Back used a single PR 14 document; no private sign-in or writes.');
   }else if(edition==='26.13'){
     await p.goto(site+'/mods/?edition=26.13');
     for(const {slug,title,download} of catalogue){
       const link=card(title).getByRole('link');await link.waitFor();assert.equal(await link.getAttribute('href'),'/mods/'+slug+'/');
       await link.click();assert.equal(await p.getByRole('link',{name:'Download .roto'}).getAttribute('href'),download);await p.goBack();
     }
     await p.goto(site+'/downloads/android/?edition=26.13');assert((await p.getByRole('link',{name:'Download APK'}).getAttribute('href')).includes('1989-player-v26.13/1989.apk'));
     console.log('::notice title=Returning mobile browser::Previous module retained; the new edition opens all four released mod detail pages and the stable 26.13 download.');
   }else if(edition==='26.12'){
     await p.getByRole('link',{name:/Browse mods/}).click();await card('Performance Stats').waitFor();
     for(const {title,slug,download} of catalogue){
       const c=card(title);assert.equal(await c.getByRole('link').getAttribute('href'),'/mods/'+slug+'/');
       await c.getByRole('link').click();await p.reload();assert.equal(new URL(p.url()).pathname,'/mods/'+slug+'/');
       assert.equal(await p.getByRole('link',{name:'Download .roto'}).getAttribute('href'),download);
       assert(await p.getByText('Made with Generative Ai',{exact:true}).isVisible());
       assert(await p.getByRole('link',{name:'@bufferclick',exact:true}).isVisible());await p.goBack();}
     await p.goto(site+old.oldRoute);await card('Performance Stats').waitFor();assert(!await p.getByRole('heading',{name:'Legacy: Granny'}).count());
     // A still-fresh 26.11 document can retain its direct-link UI. Its separately
     // revalidated feed must nevertheless offer the current files, not 26.11 or Legacy.
     for(const {title,slug,download} of catalogue){const link=await card(title).getByRole('link').getAttribute('href');assert([download,'/mods/'+slug+'/'].includes(link));}
     await p.goto(site+'/guide/authoring/');await p.getByRole('heading',{name:'Make your first mod by hand'}).waitFor();assert.equal(await p.locator('a[href*="#"]').count(),0);
     if(manualUpdate){
       await p.goto(site+'/downloads/');assert(await p.locator('.platform-android svg').isVisible()&&await p.locator('.platform-windows svg').isVisible());
       assert((await p.getByRole('link',{name:/1989 for Windows/}).innerText()).includes('Future release'));
       await p.getByRole('link',{name:'Guide',exact:true}).click();assert.equal(new URL(p.url()).pathname,'/guide/');
       const text=await p.locator('#complete-ai-text').textContent();assert.equal(createHash('sha256').update(text).digest('hex'),'4540155d978ff361f6a22933469edf4d7fd4d8778296a08c7c6164363dc66d11');
       assert(!(await p.locator('script[type=module]').getAttribute('src')).endsWith(old.oldScript));
       await p.getByRole('button',{name:'Copy entire AI guide'}).waitFor();
       if(revision==='26.12-creators')assert.equal(await p.locator('main a[href$="/ops/SUBMISSIONS.md"]').count(),0);
       if(revision==='26.12-community'){
         await p.goto(site+'/mods/fast-intro/');await p.getByRole('button',{name:'Likes',exact:true}).click();await p.getByRole('dialog',{name:'Likes',exact:true}).waitFor();
         await p.touchscreen.tap(2,2);await p.getByRole('dialog').waitFor({state:'hidden'});
         await p.goto(site+'/moderation/');await p.getByText('Restricted staff area.',{exact:false}).waitFor();assert.equal(await p.getByRole('button',{name:'Registration IP…'}).count(),0);
         console.log('::notice title=Public community UI::Guest can open and dismiss the Likes menu. Moderation is locked; no private account or draft was queried as an operator.');
       }
       console.log(`::notice title=Returning mobile browser::PR #${old.previousPR??9} script still present in the HTTP cache. Verified the updated module, both mod detail pages, platform logos, Future release label and the complete released AI text on /guide/.`);
     } else console.log('::notice title=Returning mobile browser::Previous 26.11 script present in HTTP cache; both author-credited mod pages opened and reloaded, Back and old edition bookmark passed. Human author guide served without fragment links.');
   }else{
   await p.getByRole('link',{name:'Browse mods'}).click();await currentCard();assert.equal(new URL(p.url()).searchParams.get('edition'),edition);const script=await p.locator('script[type=module]').getAttribute('src');assert.match(script,/app\.js\?v=[a-f0-9]{16}$/);assert(!script.endsWith(old.oldScript));
   await p.goto('about:blank');await p.goBack({waitUntil:'domcontentloaded'});await currentCard();
   if(edition==='26.11'){await p.goto(site+old.oldRoute,{waitUntil:'domcontentloaded'});await currentCard();} // A bookmarked v2 catalogue must refresh its independent feed too.
   console.log(`::notice title=Returning mobile browser::Restored previous public HTTP cache; old module readable from disk. Live ${edition} Fast Intro link on visit and return${edition==='26.11'?', including the old edition bookmark':''}.`);
   }
 }
}finally{await context.close();await fs.rm(profile,{recursive:true,force:true});}
