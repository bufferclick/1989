import {topics,offlineManual,humanChapters} from './guide.mjs';
import {trustedRows} from './src/first-party.js';
import { downloads, catalogue, playerEdition } from './src/downloads.js';
import { build } from 'esbuild';
import { cp, readFile, writeFile, mkdir, rm, readdir, stat } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { verifyRoot } from './check/root.mjs';
process.chdir(fileURLToPath(new URL('.', import.meta.url)));
const publishing = process.argv.includes('--release');
const {version: siteVersion, sitePullRequest} = JSON.parse(await readFile('package.json','utf8'));
assert(Number.isSafeInteger(sitePullRequest) && sitePullRequest >= 4, 'Set the reviewed site PR number');
const edition = siteVersion.split('.').slice(0,2).join('.');
let version = edition, offer, apk;
const hasFeed = await stat('../updates/latest.json').then(s=>s.isFile(),()=>false);
if (hasFeed) {
  offer = JSON.parse(await readFile('../updates/latest.json','utf8')); version = offer.version;
  if (publishing) assert.equal(version, edition, 'Use the signed APK and feed for this edition');
  assert.match(version,/^\d{2}\.[1-9]\d{0,2}$/); const [year, seq]=version.split('.').map(Number);
  assert(offer.schema === 1 && offer.package === 'app.buffer.n1989' && offer.versionCode === year*1000+seq && ['stable','preview'].includes(offer.channel));
  assert.equal(offer.apk, `downloads/1989.${version}.apk`); apk = await readFile('../'+offer.apk);
  assert(apk.length === offer.bytes && apk.length > 0 && apk.length <= 32*1024*1024);
  assert.equal(createHash('sha256').update(apk).digest('hex'),offer.sha256);
} else if (publishing) throw Error('Release packaging requires the verified APK and its release feed in downloads/ and updates/.');
await rm('dist',{force:true,recursive:true});
for(const dir of ['admin','account','mods','art','downloads']) await mkdir('dist/'+dir,{recursive:true});
if (offer) { await mkdir('dist/updates'); await cp('../updates/latest.json','dist/updates/latest.json'); await writeFile('dist/'+offer.apk,apk); }
for (const asset of ['archive.css','public-config.js','art/sigil.svg','art/1989-transparent.svg','art/load-order.svg','art/pocket-menu.svg','art/double-saturation.svg',...catalogue.map(row=>row.icon)]) await cp('public/'+asset,'dist/'+asset);
await cp('../downloads/roto-mod-compiler.exe','dist/downloads/roto-mod-compiler.exe');
await writeFile('dist/.nojekyll',''); await writeFile('dist/CNAME','1989.ro.to\n');
await build({absWorkingDir:process.cwd(),entryPoints:['src/app.js'],outdir:'dist',format:'esm',bundle:true,splitting:true,minify:true,target:'es2022',chunkNames:'assets/[name]-[hash]',legalComments:'eof'});
const bundleId = createHash('sha256').update(await readFile('dist/app.js')).digest('hex').slice(0,16);
const styleId = createHash('sha256').update(await readFile('dist/archive.css')).digest('hex').slice(0,16);
// Keep 'mods' readable by a cached older site that only understands real downloads.
const registry={schema:1,mods:catalogue.filter(v=>v.download!==null),preview:catalogue.filter(v=>v.download===null)};
const updates=JSON.parse(await readFile('src/mod-releases.json','utf8'));
assert(new Set(updates.map(r=>r.bundleId)).size===updates.length && new Set(updates.map(r=>r.id)).size===updates.length);
const listingKeys=new Set();
for(const r of updates){
  assert(/^[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}$/.test(r.id) && /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(r.bundleId) && /^\d{1,4}(?:\.\d{1,4}){1,2}$/.test(r.version));
  assert(/^[0-9a-f]{64}$/.test(r.sha256) && Number.isInteger(r.bytes) && r.bytes>0 && r.bytes<=17*1024*1024 && Array.isArray(r.legacy) && r.legacy.every(h=>/^[0-9a-f]{64}$/.test(h)));
  const row=registry.mods.find(v=>v.id===r.id);
  if(r.community){const {listing,githubId,revision,download}=r.community;
    assert(!row && !listingKeys.has(listing) && /^[-_A-Za-z0-9]{20}$/.test(listing) && /^\d{1,40}$/.test(githubId) && Number.isSafeInteger(revision) && revision>0 && download.startsWith('https://karnlinks.pages.dev/'));listingKeys.add(listing);
    assert(/^https:\/\/github\.com\/bufferclick\/1989\/releases\/download\/roto-(?:mods|compiler)-\d{2}\.\d{1,3}\/[A-Za-z0-9-]{1,80}\.roto$/.test(r.file));
  }else assert(row?.version===r.version && row.download===r.file,'Pack not bound to this catalogue release: '+r.id);
}
// The shipping 26.13 parser does not understand a minimum edition. Do not offer
// its users a meter update whose appearance requires the new renderer. Preserve
// the verified legacy→1.1 adoption path in the backwards-compatible array.
for(const r of updates)if(r.requiresPlayer!==undefined)assert(/^\d{2}\.[1-9]\d{0,2}$/.test(r.requiresPlayer));
const previousStats=JSON.parse(await readFile('src/legacy-stats.json','utf8'));
assert.equal(previousStats.id,'buffer.performance-stats');assert.equal(previousStats.version,'1.1');
assert.equal(previousStats.bundleId,updates.find(r=>r.id===previousStats.id).bundleId);
registry.updates=[...updates.filter(r=>r.requiresPlayer===undefined && r.id!==previousStats.id),previousStats];
registry.playerUpdates=updates;
trustedRows(registry);const feed=JSON.stringify(registry);
await mkdir('dist/guide/ai',{recursive:true});await mkdir('dist/guide/authoring',{recursive:true});
// The companion retains its public source filename; the player repo names the same guide separately.
const prompt=await readFile('../Ai knowledge.readme','utf8').catch(e=>{if(e.code!=='ENOENT')throw e;return readFile('../roto-mod-instructions.readme','utf8');});
assert(prompt.includes('https://github.com/bufferclick/1989 ')&&prompt.includes('https://github.com/bufferclick/1989roto '));
await writeFile('dist/guide/ai/author-prompt.txt',prompt);await writeFile('dist/guide/authoring/offline-guide.txt',offlineManual(playerEdition));
await writeFile('dist/catalogue.json',feed+'\n');
const escape=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const template = await readFile('page.html','utf8');
const homepage = (await readFile('home.html','utf8')).replace('$PLAYER_EDITION',playerEdition);
const pages=[];
function add(route,kind,title,intro,content,dynamic=false){pages.push({route,kind,title,intro,content,dynamic});}
const link=(href,label,cls='button primary')=>`<a class="${cls}" href="${escape(href)}">${escape(label)}</a>`;
const chapter=(href,title,summary='')=>`<article class="chapter"><a href="${href}"><h3>${escape(title)}</h3>${summary?`<p>${escape(summary)}</p>`:''}<span class="visually-hidden">Open page</span></a></article>`;
const credit=`<span class="credit"><img class="avatar" src="https://github.com/bufferclick.png?size=48" alt="" referrerpolicy="no-referrer">@bufferclick</span>`;
const mark='<span class="ai-badge">Made with Generative Ai</span>';
const modCard=row=>`<article class="card"><a class="card-link" href="/mods/${row.slug}/"><img class="mod-icon" src="/${row.icon}" alt=""><div class="cardbody"><small>${escape(row.category)} · v${escape(row.version)}</small><h3>${escape(row.title)}</h3><p>${escape(row.description)}</p><div class="cardfoot">${credit}${row.usesAI&&row.showAIBadge!==false?mark:''}</div></div></a></article>`;
const body=html=>`<article class="paper manual">${html}</article>`;
add('','home','1989 Mod Manager','Choose mods, sign a separate game and make your own .roto files.',homepage);
add('downloads','home','Downloads','Players and tools by Buffer.',homepage);
add('downloads/android','download','1989 for Android',`Player ${playerEdition} · Android 9 or later`,body(`<p>Install the player, not a replacement for the original game. Update in place to keep your existing library and signing key. No mods are included. Choose optional files on the <a href="/mods/">mods page</a>.</p><a class="button primary" data-player-apk href="${escape(downloads.player)}">Download APK</a> ${link('/guide/install/','Install guide','button ghost')}`));
add('downloads/compiler','download','ROTO Mod Compiler','Offline Electron editor for Windows x64.',body(`<p>Choose a project folder, save a .1989project, and build a .roto. The EXE contains no game or bundled mods. Get optional files from the <a href="/mods/">mods page</a>.</p>${link(downloads.compiler,'Download EXE')} ${link('/guide/authoring/','Make a mod','button ghost')} ${link('/guide/ai/','AI guide','button ghost')}`));
add('downloads/windows','download','1989 for Windows','Desktop manager · Future release',body('<p>No desktop mod manager download is available. The <a href="/downloads/compiler/">Windows compiler</a> is available for creating mods; the Android player signs the game.</p>'));
// Build visible HTML from the very same chapters and released text as the offline guides.
// No fetch, client-side renderer, truncation or closed disclosure is needed to read the book.
const fullAI = `<h2>Complete AI author guide</h2>
<p>Yes: give this guide to an AI and describe a mod. Ask for the editable project and compiled .roto for your installed edition. For example: “Make a draggable Practice menu with a +100 gold button for 1989 26.14.” A guide can author supported actions; it cannot add a new game interface by itself.</p>
<p>The current handbook includes a copyable offline builder. Choose the documented contract for your installed player. The room selector requires 26.15 or later. The released compiler guide remains available separately.</p>
<div class="manual-actions"><button type="button" class="button primary" data-copy-ai hidden aria-controls="complete-ai-text">Copy entire AI guide</button>${link('/guide/ai/author-prompt.txt','Plain text','button ghost')} ${link(downloads.guide,'Download released guide','button ghost')}</div>
<p role="status" class="copy-status" data-copy-status></p><pre class="full-ai" aria-label="Complete AI author guide"><code id="complete-ai-text">${escape(prompt)}</code></pre>`;
const humanDownload=link('/guide/authoring/offline-guide.txt','Save the complete non-AI manual (.txt)','button ghost');
function bookChapter(key, showTitle=true) {
  const [title,html]=topics[key];
  return `<section class="manual-chapter" data-chapter="${key}">${showTitle?`<h2>${escape(title)}</h2>`:''}${showTitle?html.replaceAll('<h2>','<h3>').replaceAll('</h2>','</h3>'):html}${key==='ai'?fullAI:''}</section>`;
}
const toc=Object.entries(topics).map(([slug,[title]])=>chapter('/guide/'+slug+'/',title)).join('');
add('guide','guide','User guide','Read the complete manual here, or open a chapter on its own.',
  body(`<h2>Chapters</h2><div class="chapter-index">${toc}</div><p>${humanDownload}</p>`+
    [...humanChapters,'mobile-signing','ai'].map(key=>bookChapter(key)).join('')));
for(const [slug,[title,html]] of Object.entries(topics)) {
  const content=slug==='authoring'
    ? `<p class="manual-kicker">Complete non-AI manual · Player ${playerEdition}</p>${humanDownload}`+humanChapters.map(key=>bookChapter(key,key!==slug)).join('')
    : html+(slug==='ai'?fullAI:'');
  add('guide/'+slug,'guide',title,'1989 field manual',body(content+'<p><a href="/guide/">Read the complete manual</a></p>'));
}
add('mods','mods','Mods','Browse the catalogue. Open a card for details and its download.',catalogue.map(modCard).join(''),true);
for(const v of catalogue)add('mods/'+v.slug,'mod',v.title,`v${v.version} · ${v.category}`,body(`<div class="detail-heading"><img class="mod-icon" src="/${v.icon}" alt=""><a href="/creators/bufferclick/">${credit}</a>${v.usesAI&&v.showAIBadge!==false?mark:''}</div><p class="mod-description">${escape(v.description)}</p><div class="likes-bar" data-like-mod="${v.slug}" data-like-title="${escape(v.title)}"></div>${v.download?link(v.download,'Download .roto')+' '+link('/guide/install/','How to install','button ghost'):'<p><b>Download not available yet.</b> Keep your installed player. This page will carry the file when the compatible player and mod are verified.</p>'}<dl><dt>Game</dt><dd>Granny: Legacy Mobile 1.3.3</dd><dt>Mod ID</dt><dd>${v.id}</dd><dt>Maintainer</dt><dd><a href="https://github.com/bufferclick">@bufferclick on GitHub</a></dd></dl><p><a href="/mods/">Back to mods</a></p>`));
// Keep bookmarked detail URLs clear without re-listing retired mods or touching any phone library.
for (const [slug,title] of [['pocket-menu','Pocket Menu'],['double-saturation','Double Saturation']])
  add('mods/'+slug,'archive',title,'No longer listed',body('<p>This mod has been removed from the catalogue. Existing installations are unchanged.</p>'+link('/mods/','Browse current mods','button ghost')));
add('creators/bufferclick','creator','@bufferclick','Creator profile',body(`${credit}<p><a href="https://github.com/bufferclick">GitHub profile</a></p>`)+catalogue.map(modCard).join(''),true);
for(const [route,kind,title,intro] of [['announcements','bulletin','Announcements','News and release notes from Buffer.'],['account','account','Account','Your GitHub creator profile.'],['account/submissions','desk','My submissions','Review the status of your own listings.'],['submit','submit','Submit a mod','Send a private revision to Buffer for review.'],['moderation','moderation','Moderation','Account and submission controls for @bufferclick.'],['moderation/submissions','admin','All submitted mods','Review private revisions.'],['admin','admin','Staff access','Restricted moderation desk.'],['admin/announcements/new','post','Post announcement','Staff access required.']])add(route,kind,title,intro,'<noscript><p class="pane">Enable JavaScript to use the configured account or catalogue service.</p></noscript>',true);
// GitHub Pages has no wildcard rewrite. Unknown, well-formed community paths travel via a
// real static reader and history.replaceState; the visible address stays canonical on reload.
add('read','reader','Catalogue entry','1989 catalogue and creator pages.','<noscript><p class="pane">Enable JavaScript to read a community listing or <a href="/mods/">browse published mods</a>.</p></noscript>',true);
add('404','notfound','Page not found','This address may be a community record or an old link.','<p class="pane"><a href="/mods/">Browse mods</a></p>',true);
for(const {route,kind,title,intro,content,dynamic} of pages){
  const home=kind==='home',notFound=kind==='notfound',base=notFound||kind==='reader'?'/':route?'../'.repeat(route.split('/').length):'./';
  const hero=`<section class="hero ${home?'':'smallhero'}"><div class="wrap hero-inner"><div><p class="eyeline">Buffer Software &nbsp; / &nbsp; 1989</p><h1 id="location">${escape(title)}</h1><p id="page-intro">${route==='downloads/android'?`Player <span data-player-edition>${playerEdition}</span> · Android 9 or later`:escape(intro)}</p></div></div></section>`;
  const side=kind==='mods'?`<aside class="paper pane side"><h2>Creators</h2><p>Have a mod to share?</p>${link('/submit/','Submit a mod')} ${link('/account/submissions/','My submissions','arrow')}</aside>`:'';
  const main=dynamic?`<div class="${side?'catalog-layout':'maincol'}"><section class="board" id="view">${content}</section>${side}</div>`:content;
  const html=template.replaceAll('$BUNDLE',bundleId).replaceAll('$STYLE',styleId).replace('$CANONICAL',kind==='reader'||notFound?'':`<link rel="canonical" href="https://1989.ro.to/${route?route+'/':''}">`).replace('$ROUTES',JSON.stringify(pages.filter(p=>p.kind!=='notfound').map(p=>'/'+(p.route?p.route+'/':'')))).replace('$FIRST_PARTY',dynamic?`<script type="application/json" id="curated">${feed.replaceAll('<','\\u003c')}</script>`:'').replace('$HERO',hero).replace('$CONTENT',()=>main).replace('$SITE_PR',String(sitePullRequest)).replaceAll('$TITLE',escape(title)).replaceAll('$BASE',base).replace('$ROUTE',kind);
  const dir=notFound?'dist':path.join('dist',route);await mkdir(dir,{recursive:true});await writeFile(path.join(dir,notFound?'404.html':'index.html'),html);
}
// The dist tree is an allowlist, never a copy of the source/ops directory. Mirror only these files into the local Pages root.
async function mirror(dir='') {for(const e of await readdir(path.join('dist',dir),{withFileTypes:true})) {const name=path.join(dir,e.name);if(name==='.nojekyll')continue; if(e.isDirectory()) {await mkdir('../'+name,{recursive:true});await mirror(name);}else await cp(path.join('dist',name),path.join('..',name));}}
await verifyRoot('dist', sitePullRequest); await mirror(); await verifyRoot('..', sitePullRequest);
console.log(`Built root Downloads, /mods/, /account/ and restricted moderation. ${offer?'Verified local '+offer.apk:'No APK advertised in development build.'}`);
