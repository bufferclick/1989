// Two deployments at the same origin with a real, warm HTTP cache. No Playwright request routing
// (routing disables Chromium's cache). Model the previous 26.11 versioned entrypoint, then change only
// what the server serves. The old versioned app.js stays fresh and must NOT run against the new catalogue.
import http from 'node:http';import path from 'node:path';import fs from 'node:fs/promises';import {fileURLToPath} from 'node:url';import assert from 'node:assert/strict';import {pixelBrowser} from './monochrome.mjs';
const root=fileURLToPath(new URL('../dist/',import.meta.url));const current=JSON.parse(await fs.readFile(root+'/catalogue.json'));let edition=0,mode='initial',legacyGETs=0,versionedGETs=0,feedGETs=0;
const previous='?v=f033198ed2a453dd', previousEdition='?edition=26.11';
const oldJS="document.querySelector('main').textContent='Previously cached catalogue';";
const server=http.createServer(async(req,res)=>{try {const u=new URL(req.url,'http://site.invalid'),p=u.pathname;
 if(p==='/app.js'&&u.search===previous){legacyGETs++;res.setHeader('Content-Type','text/javascript');res.setHeader('Cache-Control','public,max-age=86400');return res.end(oldJS);}
 if(p==='/mods/'&&u.search===previousEdition&&!edition){res.setHeader('Cache-Control','public,max-age=86400');res.setHeader('Content-Type','text/html');return res.end(`<main></main><script type="module" src="/app.js${previous}"></script>`);}
 if(p==='/catalogue.json'){feedGETs++;res.setHeader('Content-Type','application/json');res.setHeader('Cache-Control','public,max-age=86400');if(mode==='offline')return res.writeHead(503).end();const rows=structuredClone(current);if(mode==='updated')rows.mods[0].title+=' · update fixture';return res.end(JSON.stringify(rows));}
 if(p==='/app.js'&&u.search)versionedGETs++;
 if(!/^\/(?:mods\/|app\.js|archive\.css|art\/[a-z0-9-]+\.svg|assets\/[\w-]+\.js|public-config\.js)$/.test(p))return res.writeHead(404).end();
 const file=path.join(root,p,p.endsWith('/')?'index.html':'');res.setHeader('Content-Type',({'.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.html':'text/html'})[path.extname(file)]);res.setHeader('Cache-Control',p.endsWith('/')?'no-cache':'public,max-age=86400');
 res.end(p==='/public-config.js'?'window.ROTO_CONFIG={};':await fs.readFile(file));
 }catch{res.writeHead(500).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port,browser=await pixelBrowser();try {
 const p=await browser.newPage();await p.goto(origin+'/mods/'+previousEdition);await p.getByText('Previously cached catalogue').waitFor();await p.goto('about:blank');await p.goto(origin+'/mods/'+previousEdition);await p.getByText('Previously cached catalogue').waitFor();assert.equal(legacyGETs,1,'old script must actually be cached');edition=1;
 // Leave a PR 19 tab's warm 17-card session cache in place across navigation.
 await p.evaluate(feed=>sessionStorage.setItem('1989.public.v14.curated',JSON.stringify({at:Date.now(),data:feed})),{...current,siteMods:[...current.siteMods,{...current.siteMods[0],id:'buffer.legacy-granny',slug:'legacy-granny',title:'Legacy: Granny',icon:'art/legacy-granny.svg'}]});
 // Even if BOTH the old HTML and its JS are fresh, a link from the updated player/home requests a new document.
 await p.goto('about:blank');await p.goto(origin+'/mods/');await p.getByRole('article').filter({hasText:'Fast Intro mod'}).waitFor();assert.equal(versionedGETs,1);assert.equal(legacyGETs,1);await p.waitForFunction(()=>performance.getEntriesByType('resource').some(x=>x.name.endsWith('catalogue.json')));
 assert.equal(await p.getByRole('article').filter({hasText:'Performance Stats'}).getByRole('link').getAttribute('href'),'/mods/performance-stats/');const first=feedGETs;mode='updated';await p.evaluate(()=>window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true})));await p.getByRole('heading',{name:'Fast Intro mod · update fixture'}).waitFor();assert(feedGETs>first,'returning tab must bypass fresh catalogue cache');
 assert.equal(await p.getByRole('heading',{name:'Legacy: Granny',exact:true}).count(),0);
 mode='offline';await p.goto('about:blank');await p.goto(origin+'/mods/');await p.getByRole('article').filter({hasText:'Fast Intro mod'}).waitFor();console.log('Verified the previous versioned module in a real HTTP cache, refreshed entry, retained-tab feed revalidation and offline first-party fallback.');
}finally{await browser.close();server.close();}
