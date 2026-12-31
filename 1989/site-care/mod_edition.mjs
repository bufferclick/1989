// Runs on the canonical site after deployment, or on the built site as a local
// rehearsal. No install, login, download of an APK or write to the catalogue.
import assert from 'node:assert/strict';
import {catalogue,downloads} from '../../1989roto/web/src/downloads.js';

export async function checkModEdition(page, edition, pr, {retiredCredits=false} = {}) {
  const mirrored=['26.18','26.19','26.22'].includes(edition);
  const origin = new URL(page.url()).origin;
  const card = title => page.getByRole('article').filter({has:page.getByRole('heading',{name:title,exact:true})});
  const expectPath = route => page.waitForURL(u => u.origin===origin && u.pathname===route);
  await page.locator('#entry-screen').waitFor({state:'hidden'});
  assert.equal(await page.locator('.site-revision').innerText(),'PR #'+pr);
  assert.equal(await page.locator('[data-player-edition]').innerText(),edition);
  await page.evaluate(()=>{window.__editionVisit=true;});
  await page.getByRole('link',{name:/1989 for Android/}).click();
  await expectPath('/downloads/android/');
  await page.getByRole('link',{name:'Download APK'}).waitFor();
  assert.equal(await page.locator('[data-player-apk]').getAttribute('href'),downloads.player);
  assert.equal(await page.locator('main a[href$=".roto"], main a[href$=".zip"]').count(),0);
  await page.getByRole('navigation').getByRole('link',{name:'Downloads',exact:true}).click();
  await page.getByRole('link',{name:/ROTO Mod Compiler/}).click();
  await expectPath('/downloads/compiler/');
  const exe=page.getByRole('link',{name:'Download EXE',exact:true});await exe.waitFor();
  assert.equal(await exe.getAttribute('href'),downloads.compiler);
  assert.equal(await page.locator('main a[href$=".roto"], main a[href$=".zip"]').count(),0);
  await page.getByRole('navigation').getByRole('link',{name:'Mods',exact:true}).click();
  await expectPath('/mods/');
  for (const {slug,title,version,download,showAIBadge} of catalogue) {
    const link=card(title).getByRole('link');await link.waitFor();
    assert.equal(await link.getAttribute('href'),`/mods/${slug}/`);await link.click();
    await expectPath(`/mods/${slug}/`);await page.getByRole('heading',{name:title,exact:true}).waitFor();
    assert((await page.locator('#page-intro').innerText()).includes(`v${version}`));
    const file=page.getByRole('link',{name:'Download .roto',exact:true});
    if (download) {
      await file.waitFor();if(mirrored){
        assert.match(await file.getAttribute('href'),/^\/packs\/[a-f0-9]{64}\/[A-Za-z0-9-]+\.roto$/);if(download.startsWith('https://'))assert.equal(await page.getByRole('link',{name:'GitHub mirror'}).getAttribute('href'),download);else assert.equal(await page.getByRole('link',{name:'GitHub mirror'}).count(),0);
      }else assert.equal(await file.getAttribute('href'),download);
      if(edition==='26.15' && slug==='granny-spawn-selector') assert.match(await page.locator('.mod-description').innerText(),/1 Basement, 2 Living room, 3 Bedroom, and 4 Middle floor/);
      if(edition==='26.15' && slug==='performance-stats') assert.match(await page.locator('.mod-description').innerText(),/2 pixels right with no vertical change/);
      if(slug==='performance-stats') assert.match(await page.locator('.mod-description').innerText(),/sign and install the game again/i);
    } else {
      assert.equal(slug,'granny-spawn-selector');await page.getByText('Download not available yet.',{exact:true}).waitFor();assert.equal(await file.count(),0);
    }
    assert.equal(await page.getByText('Made with Generative Ai',{exact:true}).isVisible(),!mirrored && showAIBadge!==false);
    if (mirrored && ['better-controls','textures','no-start-credits'].includes(slug)) {
      assert.match(await page.locator('.mod-description').innerText(),/Requires 1989 player 26\.18/);
      const legacy=page.getByRole('link',{name:'Download Credits 1.0',exact:true});
      if(slug==='no-start-credits') assert.equal(await legacy.getAttribute('href'),downloads.legacyCredits);
      else assert.equal(await legacy.count(),0);
    }
    await page.goBack();await expectPath('/mods/');
  }
  if(retiredCredits)assert.equal(await card('No Start Credits').count(),0);else await card('No Start Credits').waitFor();
  assert.equal(await page.evaluate(()=>window.__editionVisit),true);
  for (const [slug,title] of [['pocket-menu','Pocket Menu'],['double-saturation','Double Saturation']]) {
    if (mirrored && slug==='double-saturation') continue;
    // Both list removal and a useful, non-downloadable old bookmark matter.
    assert.equal(await card(title).count(),0);
    const bookmark=await page.context().newPage();
    try {
      const response=await bookmark.goto(origin+`/mods/${slug}/`,{waitUntil:'domcontentloaded'});
      if(slug==='pocket-menu' && mirrored){assert.equal(response.status(),404);continue;}
      await bookmark.getByText('No longer listed',{exact:true}).waitFor();
      assert.equal(await bookmark.getByRole('link',{name:'Download .roto',exact:true}).count(),0);
    } finally { await bookmark.close(); }
  }
  const feed=await page.evaluate(async()=>{
    const response=await fetch('/catalogue.json',{cache:'no-store',credentials:'omit'});
    if(!response.ok) throw Error('Public catalogue is unavailable');return response.json();
  });
  const stats=rows=>rows.filter(r=>r.id==='buffer.performance-stats');
  const [prior]=stats(feed.updates),[next]=stats(feed.playerUpdates);
  assert.equal(stats(feed.updates).length,1);assert.equal(stats(feed.playerUpdates).length,1);
  assert.deepEqual([prior.version,next.version,next.requiresPlayer],['1.1','1.2','26.14']);
  assert.equal(prior.bundleId,next.bundleId);assert.notEqual(prior.sha256,next.sha256);
  assert.equal(next.file,downloads.stats);assert(!feed.updates.some(r=>r.id==='buffer.no-start-credits'));
  if(mirrored) {
    const issued=[['buffer.better-controls','1.0',downloads.controls],['buffer.granny-textures','1.0',downloads.textures]];
    if(retiredCredits){
      for(const rows of [feed.mods,feed.standalone,feed.playerUpdates,feed.siteUpdates])assert(!rows.some(r=>r.id==='buffer.no-start-credits'));
      assert(!Object.hasOwn(feed.siteFiles,'buffer.no-start-credits'));
    }else issued.push(['buffer.no-start-credits','1.1','https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/No-Start-Credits.roto']);
    assert.equal(feed.mods.length,3);assert.deepEqual(feed.preview,[]);
    assert.equal(feed.standalone.length,retiredCredits?3:4);assert.equal(feed.playerUpdates.length,retiredCredits?6:7);
    assert.equal(feed.siteUpdates.length,1);assert.equal(feed.siteMods.length,1);
    assert.equal(Object.keys(feed.siteFiles).length,retiredCredits?7:8);
    for(const [id,version,file] of issued){
      const [row]=feed.playerUpdates.filter(r=>r.id===id);
      assert.equal(feed.playerUpdates.filter(r=>r.id===id).length,1);
      assert.deepEqual([row.requiresPlayer,row.version,row.file],['26.18',version,file]);
      assert(feed.standalone.some(m=>m.id===id && m.download===file));assert(!feed.updates.some(r=>r.id===id));
    }
    assert(feed.playerUpdates.some(r=>r.id==='buffer.granny-optimized' && r.file===downloads.optimized && r.requiresPlayer==='26.17'));
  }else assert(feed.playerUpdates.some(r=>r.id==='buffer.no-start-credits'&&r.requiresPlayer==='26.14'&&r.file===downloads.credits));
  if(edition==='26.15') {
    assert.equal(feed.mods.length,4);assert.deepEqual(feed.preview,[]);
    assert(!feed.updates.some(r=>r.id==='buffer.granny-spawn-selector'));
    assert(feed.playerUpdates.some(r=>r.id==='buffer.granny-spawn-selector' && r.requiresPlayer==='26.15' && r.version==='1.1' && r.file===downloads.selector));
  }
}
