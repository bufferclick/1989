// Exercise the built, unchanged site with a *fixture* future stable release, never a
// fabricated public tag, download, login or Pages deploy. The public check runs separately.
import assert from 'node:assert/strict';
import {pixelBrowser} from '../../1989roto/web/check/monochrome.mjs';
const origin=process.env.ROTO_TEST_ORIGIN||'http://127.0.0.1:4182';assert(['localhost','127.0.0.1'].includes(new URL(origin).hostname));
const b=await pixelBrowser(),url=v=>'https://github.com/bufferclick/1989/releases/download/1989-player-v'+v+'/';
try{for(const valid of [true,false]){
 const p=await b.newPage();let hits=0;
 await p.route('**/public-config.js',r=>r.fulfill({contentType:'application/javascript',body:'window.ROTO_CONFIG={}'}));
 await p.route('https://**/*',r=>{
   const u=new URL(r.request().url());if(u.hostname!=='api.github.com')return r.abort();
   if(u.pathname.endsWith('/git/matching-refs/tags/1989-player-v')){hits++;return r.fulfill({json:['26.15','26.14','26.9'].map(v=>({ref:'refs/tags/1989-player-v'+v}))});}
   const m=u.pathname.match(/^\/repos\/bufferclick\/1989\/releases\/tags\/1989-player-v(26\.1[45])$/);if(!m)return r.abort();
   const version=m[1],assets=['1989.apk','latest.json'].map(name=>({name,state:'uploaded',size:3500,digest:'sha256:'+'1'.repeat(64),browser_download_url:url(version)+name}));if(!valid)assets.pop();
   return r.fulfill({json:{tag_name:'1989-player-v'+version,prerelease:version==='26.15',draft:false,assets}});
 });
 const expected=valid?'26.14':'26.13';await p.goto(origin+'/');await p.locator('#entry-screen').waitFor({state:'hidden'});assert.equal(await p.locator('[data-player-edition]').textContent(),expected);
 await p.getByRole('link',{name:/1989 for Android/}).click();await p.locator('[data-player-apk]').waitFor();assert.equal(await p.locator('[data-player-edition]').textContent(),expected);assert.equal(await p.locator('[data-player-apk]').getAttribute('href'),url(expected)+'1989.apk');
 await p.goBack();await p.getByRole('heading',{name:'1989 Mod Manager',exact:true}).waitFor();assert.equal(await p.locator('[data-player-edition]').textContent(),expected);assert.equal(hits,1);await p.close();
}console.log('A future complete stable release updated both the visible version and APK in one visit; a newer preview and incomplete stable release did not displace the last verified offer. No publishing.');}finally{await b.close();}
