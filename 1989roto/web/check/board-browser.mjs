import {checkFrame,pixelBrowser} from './monochrome.mjs';
import assert from 'node:assert/strict';import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {downloads} from '../src/downloads.js';
const base=process.env.ROTO_TEST_ORIGIN || 'http://127.0.0.1:4173',repo=fileURLToPath(new URL('../../',import.meta.url));
const fixture={'abcdefghijklmnopqrst':{title:'Reference file',creator:'tester',github:'bufferclick',category:'Utilities',publishedAt:1700000000000,description:'A test listing for search and filtering.',download:'https://karnlinks.pages.dev/example',thumbnail:''}};
const capture=process.argv.includes('--capture'),release=process.argv.includes('--release');
const browser=await pixelBrowser();
try{
 for(const width of [320,390,768,1280]){
  const page=await browser.newPage({viewport:{width,height:850}});const errors=[];page.on('pageerror',e=>errors.push(e.message));let offline=true;
  await page.route('https://**/*',route=>{const u=new URL(route.request().url());if(!offline&&u.hostname==='modsfor1989-default-rtdb.europe-west1.firebasedatabase.app')return route.fulfill({json:u.pathname==='/catalog.json'?fixture:null});return route.abort();});
  const fits=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`overflow ${width}: ${page.url()}`);
  await page.goto(base+'/');await fits();assert.deepEqual(await page.locator('.releases h3').allTextContents(),['1989 for Android','1989 for Windows','ROTO Mod Compiler']);assert(await page.getByText('Future release',{exact:true}).isVisible());
  assert.equal(await page.locator('.hero img').count(),0,`No numbered ROTO illustration at ${width}px`);
  assert(await page.getByRole('heading',{name:'Getting started'}).isVisible());
  if(release)assert.equal(await page.getByRole('link',{name:'Download APK'}).getAttribute('href'),downloads.player);
  assert.equal(await page.locator('a[href$=".roto"],a[href*="publisher"]').count(),0);const frame=await checkFrame(page,`Downloads at ${width}`);if(width===1280&&capture)await fs.writeFile(repo+'/docs/downloads.png',frame);
  await page.getByRole('link',{name:'Browse mods'}).click();assert.equal(new URL(page.url()).pathname,'/mods/');await page.getByText(/Community listings couldn’t load/).waitFor();await page.getByRole('heading',{name:'Legacy: Granny'}).waitFor();await fits();
  await checkFrame(page,`Offline catalogue at ${width}`);
  const featured=page.getByRole('article').filter({has:page.getByRole('heading',{name:'Legacy: Granny'})});assert.equal(await featured.getByRole('link').getAttribute('href'),'../downloads/Legacy-Granny.roto');
  await page.getByRole('heading',{name:'Buffer’s Speedrun mod'}).waitFor();assert((await page.getByRole('article').filter({hasText:'Buffer’s Speedrun mod'}).getByRole('link').getAttribute('href')).endsWith('/roto-compiler-26.9/Buffers-Speedrun.roto'));
  offline=false;await page.getByRole('button',{name:'Retry'}).click();await page.getByRole('heading',{name:'Reference file'}).waitFor();
  await page.getByRole('searchbox').fill('missing item');await page.getByText('No mods match these filters.').waitFor();await page.getByRole('button',{name:'Clear filters'}).click();
  await page.getByRole('button',{name:'Utilities',exact:true}).click();assert.equal(await page.getByRole('link',{name:'Download .roto'}).getAttribute('href'),fixture.abcdefghijklmnopqrst.download);
  await page.getByRole('searchbox').fill('TeStEr');await page.getByRole('combobox',{name:'Sort mods'}).selectOption('title');assert(await page.getByRole('heading',{name:'Reference file'}).isVisible());
  await page.getByRole('link',{name:'Guide',exact:true}).click();await page.getByRole('heading',{name:'User guide'}).waitFor();await fits();await checkFrame(page,'Guide');
  await page.getByRole('link',{name:'Announcements',exact:true}).click();await page.getByText('No announcements have been posted yet.').waitFor();await fits();
  await page.getByRole('link',{name:'Account',exact:true}).click();await page.getByRole('button',{name:'Continue with GitHub',exact:true}).waitFor();assert.equal(await page.locator('input[type=password]').count(),0);await fits();await checkFrame(page,'Account');
  await page.goto(base+'/admin');await page.getByText('Restricted staff area.').waitFor();assert.equal(await page.getByRole('button',{name:'Post announcement'}).count(),0);await fits();await checkFrame(page,'Restricted moderation');
  await page.goto(base+'/#catalog');await page.waitForURL('**/mods/');await page.getByRole('heading',{name:'Legacy: Granny'}).waitFor();
  await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.locator('.button').first().evaluate(e=>getComputedStyle(e).transitionDuration),'0s');
  assert.deepEqual(errors,[]);await page.close();console.log(`${width}px: direct routes, offline first-party file, retry, filter/search/sort, account state, guide, moderation gate, no overflow or chromatic UI pixels.`);
 }
 const plain=await browser.newContext({javaScriptEnabled:false});const p=await plain.newPage();await p.goto(base+'/');assert((await p.getByRole('link',{name:'Download EXE'}).getAttribute('href')).endsWith('/roto-compiler-26.9/roto-mod-compiler.exe'));assert(await p.getByRole('link',{name:'AI author readme (.txt)'}).isVisible());await p.goto(base+'/mods');assert(await p.getByRole('link',{name:'Download Speedrun .roto'}).isVisible());await plain.close();
 const paths=['index.html','mods/index.html','admin/index.html','account/index.html','downloads/roto-mod-compiler.exe','downloads/Legacy-Granny.roto'];
 if(release){const f=JSON.parse(await fs.readFile(repo+'/updates/latest.json'));paths.push(f.apk,'updates/latest.json');}
 for(const path of paths){const r=await fetch(base+'/'+path);assert.equal(r.status,200);assert(Buffer.from(await r.arrayBuffer()).equals(await fs.readFile(repo+'/'+path)));}
 for(const name of ['publisher.html','downloads.html','field-clock.roto','functions/index.js','database.rules.json','ops/pack.py','web/src/account.js'])assert.equal((await fetch(base+'/'+name)).status,404,name);
 console.log('No-JS downloads, exact served bytes and exclusions verified.');
}finally{await browser.close();}
