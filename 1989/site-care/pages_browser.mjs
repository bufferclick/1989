// Anonymous, disposable Chromium. Carry ONLY its public HTTP cache across the deployment,
// not a browser profile, cookies, account data, or operator credentials. No route interception:
// Playwright's request routing disables the cache this regression is intended to exercise.
import assert from 'node:assert/strict';import os from 'node:os';import path from 'node:path';import fs from 'node:fs/promises';import {createRequire} from 'node:module';
const require=createRequire(new URL('../../1989roto/web/package.json',import.meta.url));const {chromium}=require('playwright-core');
const [phase,cache]=process.argv.slice(2),site='https://1989.ro.to';assert(['before','after'].includes(phase)&&path.isAbsolute(cache));
const profile=await fs.mkdtemp(path.join(os.tmpdir(),'anonymous-roto-'));const context=await chromium.launchPersistentContext(profile,{executablePath:process.env.CHROME_BIN,headless:true,viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true,args:['--disk-cache-dir='+cache,'--disable-lcd-text']});
const p=await context.newPage();try{
 if(phase==='before'){
   await p.goto(site+'/mods/',{waitUntil:'domcontentloaded'});await p.getByRole('article').filter({hasText:'Buffer’s Speedrun mod'}).waitFor();assert((await p.locator('script[type=module]').getAttribute('src')).endsWith('/app.js'));console.log('Warmed the actual PR #6 catalogue and unversioned module on an anonymous mobile browser.');
 }else{
   await p.goto(site+'/?edition=26.10',{waitUntil:'domcontentloaded'});
   // An old, already-cached response need not be replaced or cleared for the new page to work.
   const old=await p.evaluate(async()=>{try {const r=await fetch('/app.js',{cache:'only-if-cached',mode:'same-origin'});return r.ok&&(await r.text()).includes('Buffers-Speedrun.roto');}catch{return false;}});
   assert(old,'The previous unversioned catalogue must still be readable from the restored HTTP cache; do not count a cold browser as a returning client.');
   await p.getByRole('link',{name:'Browse mods'}).click();const target=p.getByRole('article').filter({has:p.getByRole('heading',{name:'Fast Intro mod',exact:true})});await target.waitFor();assert.equal(new URL(p.url()).searchParams.get('edition'),'26.10');assert.match(await p.locator('script[type=module]').getAttribute('src'),/app\.js\?v=[a-f0-9]{16}$/);assert((await target.getByRole('link').getAttribute('href')).endsWith('/roto-compiler-26.10/Fast-Intro.roto'));
   await p.goto('about:blank');await p.goBack({waitUntil:'domcontentloaded'});await target.waitFor();assert.equal(await p.getByRole('heading',{name:'Buffer’s Speedrun mod',exact:true}).count(),0);console.log(`::notice title=Returning mobile browser::Restored the pre-merge HTTP cache; live Fast Intro card, versioned script and link verified on visit and return. Previous unversioned script still readable from disk cache: ${old}.`);
 }
}finally{await context.close();await fs.rm(profile,{recursive:true,force:true});}
