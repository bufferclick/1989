// Local CI reads only the served build. After deployment --live checks the real static
// links without JavaScript; actual file transfers and digests belong to check_downloads.py.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {checkModEdition} from './mod_edition.mjs';
import {pixelBrowser} from '../../1989roto/web/check/monochrome.mjs';
import {catalogue,downloads,playerEdition} from '../../1989roto/web/src/downloads.js';

const live=process.argv.includes('--live');
const origin=live?'https://1989.ro.to':(process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4182');
if (!live) assert(['127.0.0.1','localhost'].includes(new URL(origin).hostname));
const {sitePullRequest}=JSON.parse(await readFile(new URL('../../1989roto/web/package.json',import.meta.url),'utf8'));
const cards=catalogue.filter(m=>[downloads.controls,downloads.credits,downloads.textures].includes(m.download));
assert.equal(cards.length,3);assert.equal(playerEdition,'26.19');
const browser=await pixelBrowser();
try {
  // The warmed-cache live check uses checkModEdition separately, after a real deployment.
  for (const javaScriptEnabled of live?[false]:[true,false]) {
    const ctx=await browser.newContext({javaScriptEnabled,viewport:{width:390,height:844}}),p=await ctx.newPage();
    if (!live) await ctx.route('https://**/*',r=>r.abort());
    if(javaScriptEnabled){await p.goto(origin);await checkModEdition(p,playerEdition,sitePullRequest);}
    else {
      const old=JSON.parse(await readFile(new URL('../../1989roto/web/src/unlisted.json',import.meta.url),'utf8'));
      await p.goto(origin+'/downloads/android/');
      assert.equal(await p.getByRole('link',{name:'Download APK',exact:true}).getAttribute('href'),downloads.player);
      assert.equal(await p.locator('[data-player-edition]').innerText(),playerEdition);
      await p.goto(origin+'/mods/');assert.equal(await p.getByRole('article').count(),catalogue.length);
      for(const {slug,sha256,filename} of old){
        for(const path of [`/mods/${slug}/`,`/art/${slug}.svg`,`/packs/${sha256}/${filename}`]){
          const r=await ctx.request.get(origin+path);assert.equal(r.status(),404,path);await r.dispose();
        }
      }
      for(const m of catalogue){
        await p.goto(origin+'/mods/');await p.getByRole('article').filter({has:p.getByRole('heading',{name:m.title,exact:true})}).getByRole('link').click();
        await p.waitForURL(origin+`/mods/${m.slug}/`);await p.getByRole('heading',{name:m.title,exact:true}).waitFor();
        const path=await p.getByRole('link',{name:'Download .roto',exact:true}).getAttribute('href');
        const url=new URL(path,origin);assert.equal(url.origin,origin);assert.equal(url.pathname.split('/').pop(),m.filename);
        const response=await ctx.request.get(url.href);assert.equal(response.status(),200);const data=await response.body();
        assert.equal(url.pathname,`/packs/${createHash('sha256').update(data).digest('hex')}/${m.filename}`);
        if(m.download.startsWith('https://'))assert.equal(await p.getByRole('link',{name:'GitHub mirror',exact:true}).getAttribute('href'),m.download);else assert.equal(await p.getByRole('link',{name:'GitHub mirror',exact:true}).count(),0);
        if(cards.includes(m))assert.match(await p.locator('.mod-description').innerText(),/Requires 1989 player 26\.18/);
        const older=p.getByRole('link',{name:'Download Credits 1.0',exact:true});
        if(m.id==='buffer.no-start-credits')assert.equal(await older.getAttribute('href'),downloads.legacyCredits);else assert.equal(await older.count(),0);
      }
    }
    await ctx.close();console.log(`PR ${sitePullRequest}, mobile JS ${javaScriptEnabled}: verified the distinct compatible pack links and old Credits download.`);
  }
} finally {await browser.close();}
