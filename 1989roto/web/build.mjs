import {handbook,oldChapters,txtPath} from './handbook/book.mjs';
import {trustedRows,curatedFeed} from './src/first-party.js';
import { downloads, catalogue, playerEdition, siteUpdates } from './src/downloads.js';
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
for (const asset of ['archive.css','public-config.js','art/sigil.svg','art/1989-transparent.svg','art/load-order.svg','art/double-saturation.svg',...catalogue.map(row=>row.icon)]) await cp('public/'+asset,'dist/'+asset);
await cp('../downloads/roto-mod-compiler.exe','dist/downloads/roto-mod-compiler.exe');
await writeFile('dist/.nojekyll',''); await writeFile('dist/CNAME','1989.ro.to\n');
await build({absWorkingDir:process.cwd(),entryPoints:['src/app.js'],outdir:'dist',format:'esm',bundle:true,splitting:true,minify:true,target:'es2022',chunkNames:'assets/[name]-[hash]',legalComments:'eof'});
const bundleId = createHash('sha256').update(await readFile('dist/app.js')).digest('hex').slice(0,16);
const styleId = createHash('sha256').update(await readFile('dist/archive.css')).digest('hex').slice(0,16);
// Keep 'mods' readable by a cached older site that only understands real downloads.
const registry=curatedFeed(catalogue);
const issued=JSON.parse(await readFile('src/mod-releases.json','utf8'));
const updates=[...issued,...siteUpdates];
assert(new Set(updates.map(r=>r.bundleId)).size===updates.length && new Set(updates.map(r=>r.id)).size===updates.length);
const listingKeys=new Set();
registry.siteFiles={};
for(const r of updates){
  assert(/^[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}$/.test(r.id) && /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(r.bundleId) && /^\d{1,4}(?:\.\d{1,4}){1,2}$/.test(r.version));
  assert(/^[0-9a-f]{64}$/.test(r.sha256) && Number.isInteger(r.bytes) && r.bytes>0 && r.bytes<=17*1024*1024 && Array.isArray(r.legacy) && r.legacy.every(h=>/^[0-9a-f]{64}$/.test(h)));
  const row=catalogue.find(v=>v.id===r.id && v.download);
  if(r.community){const {listing,githubId,revision,download}=r.community;
    assert(!row && !listingKeys.has(listing) && /^[-_A-Za-z0-9]{20}$/.test(listing) && /^\d{1,40}$/.test(githubId) && Number.isSafeInteger(revision) && revision>0 && download.startsWith('https://karnlinks.pages.dev/'));listingKeys.add(listing);
    assert(/^https:\/\/github\.com\/bufferclick\/1989\/releases\/download\/roto-(?:mods|compiler)-\d{2}\.\d{1,3}\/[A-Za-z0-9-]{1,80}\.roto$/.test(r.file));
  }else assert(row?.version===r.version && row.download===r.file,'Pack not bound to this catalogue release: '+r.id);
  const name=r.file.split('/').at(-1);assert(/^[A-Za-z0-9-]{1,80}\.roto$/.test(name));
  const dest=`packs/${r.sha256}/${name}`;
  // Source checkout: use the exact separately issued package. The standalone Pages
  // repository can rebuild offline using its previously published content-addressed file.
  // The player branch has a 1.1 candidate. The live site still promises the
  // immutable 1.0 bytes; never mirror a candidate under the old digest.
  const dir=r.id==='buffer.better-controls' && r.version==='1.0' ? '../../1989/mod-studio/ci/fixtures/public-26.22/' : '../../1989/mods/';
  let bytes;try{bytes=await readFile(dir+name);}catch(e){if(e.code!=='ENOENT')throw e;bytes=await readFile('../'+dest);}
  assert.equal(bytes.length,r.bytes);assert.equal(createHash('sha256').update(bytes).digest('hex'),r.sha256,`Changed archive ${name}`);
  await mkdir(path.dirname('dist/'+dest),{recursive:true});await writeFile('dist/'+dest,bytes);registry.siteFiles[r.id]='/'+dest;
}
// The shipping 26.13 parser does not understand a minimum edition. Do not offer
// its users a meter update whose appearance requires the new renderer. Preserve
// the verified legacy→1.1 adoption path in the backwards-compatible array.
for(const r of updates)if(r.requiresPlayer!==undefined)assert(/^\d{2}\.[1-9]\d{0,2}$/.test(r.requiresPlayer));
const previousStats=JSON.parse(await readFile('src/legacy-stats.json','utf8'));
assert.equal(previousStats.id,'buffer.performance-stats');assert.equal(previousStats.version,'1.1');
assert.equal(previousStats.bundleId,updates.find(r=>r.id===previousStats.id).bundleId);
registry.updates=[...updates.filter(r=>r.requiresPlayer===undefined && r.id!==previousStats.id),previousStats];
registry.playerUpdates=issued;registry.siteUpdates=siteUpdates;
trustedRows(registry);const feed=JSON.stringify(registry);
await mkdir('dist/guide/ai',{recursive:true});await mkdir('dist/guide/authoring',{recursive:true});
const book=await handbook();assert.equal(downloads.guide,txtPath);
// Old player bookmarks continue to work, but ALL text endpoints serve the same book.
for (const dest of [txtPath,'/guide/ai/author-prompt.txt','/guide/authoring/offline-guide.txt']) await writeFile('dist'+dest,book.text);
await writeFile('dist/catalogue.json',feed+'\n');
const escape=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const template = await readFile('page.html','utf8');
const homepage = (await readFile('home.html','utf8')).replace('$PLAYER_EDITION',playerEdition);
const pages=[];
function add(route,kind,title,intro,content,dynamic=false){pages.push({route,kind,title,intro,content,dynamic});}
const link=(href,label,cls='button primary')=>`<a class="${cls}" href="${escape(href)}">${escape(label)}</a>`;
const credit=`<span class="credit"><img class="avatar" src="https://github.com/bufferclick.png?size=48" alt="" referrerpolicy="no-referrer">@bufferclick</span>`;
const modCard=row=>`<article class="card"><a class="card-link" href="/mods/${row.slug}/"><img class="mod-icon" src="/${row.icon}" alt=""><div class="cardbody"><small>${escape(row.category)} · v${escape(row.version)}</small><h3>${escape(row.title)}</h3><p>${escape(row.description)}</p><div class="cardfoot">${credit}</div></div></a></article>`;
const body=html=>`<article class="paper manual">${html}</article>`;
add('','home','1989 Mod Manager','Choose mods, sign a separate game and make your own .roto files.',homepage);
add('downloads','home','Downloads','Players and tools by Buffer.',homepage);
// This commit-specific manual download is not the update feed. Only the stable
// link carries data-player-apk: followStable must never rewrite the snapshot.
const captionRelease = '1989-player-snapshot-26.22-d973b7d';
const playerReleases = 'https://github.com/bufferclick/1989/releases';
add('downloads/android','download','1989 for Android','Android 8 or later · Player only; game and mods not included.',body(`
<section aria-labelledby="caption-title">
  <h2 id="caption-title">Text-only startup · 26.22</h2>
  <p>Get the centered <code>wait a sec :3</code> screen with no loading bar. Tap to dismiss it. This snapshot is a manual install: an existing 26.22 player won’t offer it as a newer version.</p>
  <a class="button primary" data-caption-apk href="${playerReleases}/download/${captionRelease}/1989.apk">Download text-only APK</a>
  ${link(playerReleases+'/tag/'+captionRelease,'Snapshot notes','button ghost')}
  <p>Install over your existing 1989 player. Then sign the same game copy and confirm Android’s <strong>Update</strong> to apply the new screen. Keep both apps and their data.</p>
</section>
<section aria-labelledby="stable-title">
  <h2 id="stable-title">Stable player · <span data-player-edition>${playerEdition}</span></h2>
  <p>Use the standard release for automatic updates. Get optional mods on the <a href="/mods/">mods page</a>.</p>
  <a class="button ghost" data-player-apk href="${escape(downloads.player)}">Download APK</a> ${link('/guide/#ch-install','Install guide','button ghost')}
</section>`));
add('downloads/compiler','download','ROTO Mod Compiler','Offline Electron editor for Windows x64.',body(`<p>Choose a project folder, save a .1989project, and build a .roto. The EXE contains no game or bundled mods. Get optional files from the <a href="/mods/">mods page</a>.</p>${link(downloads.compiler,'Download EXE')} ${link('/guide/#ch-authoring','Make a mod','button ghost')}`));
add('downloads/windows','download','1989 for Windows','Desktop manager · Future release',body('<p>No desktop mod manager download is available. The <a href="/downloads/compiler/">Windows compiler</a> is available for creating mods; the Android player signs the game.</p>'));
add('guide','guide',book.name,book.deck,book.html);
// Keep old URLs as migration entries, not competing guides or duplicate manuals.
for (const [slug,id] of Object.entries(oldChapters)) {
  add('guide/'+slug,'moved','Guide','This chapter has moved into the complete guide.',body(link('/guide/#ch-'+id,'Open chapter in the guide')));
}
add('mods','mods','Mods','Browse the catalogue. Open a card for details and its download.',catalogue.map(modCard).join(''),true);
for(const v of catalogue)add('mods/'+v.slug,'mod',v.title,`v${v.version} · ${v.category}`,body(`<div class="detail-heading"><img class="mod-icon" src="/${v.icon}" alt=""><a href="/creators/bufferclick/">${credit}</a></div><p class="mod-description">${escape(v.description)}</p><div class="likes-bar" data-like-mod="${v.slug}" data-like-title="${escape(v.title)}"></div>${v.download?link(registry.siteFiles[v.id],'Download .roto')+(v.download.startsWith('https://')?' '+link(v.download,'GitHub mirror','button ghost'):'')+' '+link('/guide/#ch-install','How to install','button ghost'):'<p><b>Download not available yet.</b> Keep your installed player. This page will carry the file when the compatible player and mod are verified.</p>'}<dl><dt>Target</dt><dd>${v.category==='Other'?'Separate reader or lab · reference only in 1989':'Granny: Legacy Mobile 1.3.3'}</dd><dt>Mod ID</dt><dd>${v.id}</dd><dt>Maintainer</dt><dd><a href="https://github.com/bufferclick">@bufferclick on GitHub</a></dd></dl><p><a href="/mods/">Back to mods</a></p>`));
add('creators/bufferclick','creator','@bufferclick','Creator profile',body(`${credit}<p><a href="https://github.com/bufferclick">GitHub profile</a></p>`)+catalogue.map(modCard).join(''),true);
for(const [route,kind,title,intro] of [['announcements','bulletin','Announcements','News and release notes from Buffer.'],['account','account','Account','Your GitHub creator profile.'],['account/submissions','desk','My submissions','Review the status of your own listings.'],['submit','submit','Submit a mod','Send a private revision to Buffer for review.'],['moderation','moderation','Moderation','Account and submission controls for @bufferclick.'],['moderation/submissions','admin','All submitted mods','Review private revisions.'],['admin','admin','Staff access','Restricted moderation desk.'],['admin/announcements/new','post','Post announcement','Staff access required.']])add(route,kind,title,intro,'<noscript><p class="pane">Enable JavaScript to use the configured account or catalogue service.</p></noscript>',true);
// GitHub Pages has no wildcard rewrite. Unknown, well-formed community paths travel via a
// real static reader and history.replaceState; the visible address stays canonical on reload.
add('read','reader','Catalogue entry','1989 catalogue and creator pages.','<noscript><p class="pane">Enable JavaScript to read a community listing or <a href="/mods/">browse published mods</a>.</p></noscript>',true);
add('404','notfound','Page not found','This address may be a community record or an old link.','<p class="pane"><a href="/mods/">Browse mods</a></p>',true);
for(const {route,kind,title,intro,content,dynamic} of pages){
  const home=kind==='home',notFound=kind==='notfound',base=notFound||kind==='reader'?'/':route?'../'.repeat(route.split('/').length):'./';
  const hero=kind==='guide'?'<div class="hero" hidden></div>':`<section class="hero ${home?'':'smallhero'}"><div class="wrap hero-inner"><div><p class="eyeline">Buffer Software &nbsp; / &nbsp; 1989</p><h1 id="location">${escape(title)}</h1><p id="page-intro">${escape(intro)}</p></div></div></section>`;
  const side=kind==='mods'?`<aside class="paper pane side"><h2>Creators</h2><p>Have a mod to share?</p>${link('/submit/','Submit a mod')} ${link('/account/submissions/','My submissions','arrow')}</aside>`:'';
  const main=dynamic?`<div class="${side?'catalog-layout':'maincol'}"><section class="board" id="view">${content}</section>${side}</div>`:content;
  const html=template.replaceAll('$BUNDLE',bundleId).replaceAll('$STYLE',styleId).replace('$CANONICAL',kind==='moved'?`<meta http-equiv="refresh" content="0; url=/guide/#ch-${oldChapters[route.split('/')[1]]}"><link rel="canonical" href="https://1989.ro.to/guide/">`:kind==='reader'||notFound?'':`<link rel="canonical" href="https://1989.ro.to/${route?route+'/':''}">`).replace('$ROUTES',JSON.stringify(pages.filter(p=>p.kind!=='notfound').map(p=>'/'+(p.route?p.route+'/':'')))).replace('$FIRST_PARTY',dynamic?`<script type="application/json" id="curated">${feed.replaceAll('<','\\u003c')}</script>`:'').replace('$HERO',hero).replace('$CONTENT',()=>main).replace('$SITE_PR',String(sitePullRequest)).replaceAll('$TITLE',escape(title)).replaceAll('$BASE',base).replace('$ROUTE',kind);
  const dir=notFound?'dist':path.join('dist',route);await mkdir(dir,{recursive:true});await writeFile(path.join(dir,notFound?'404.html':'index.html'),html);
}
// The dist tree is an allowlist, never a copy of the source/ops directory. Mirror only these files into the local Pages root.
async function mirror(dir='') {for(const e of await readdir(path.join('dist',dir),{withFileTypes:true})) {const name=path.join(dir,e.name);if(name==='.nojekyll')continue; if(e.isDirectory()) {await mkdir('../'+name,{recursive:true});await mirror(name);}else await cp(path.join('dist',name),path.join('..',name));}}
await verifyRoot('dist', sitePullRequest); await mirror(); await verifyRoot('..', sitePullRequest);
console.log(`Built root Downloads, /mods/, /account/ and restricted moderation. ${offer?'Verified local '+offer.apk:'No APK advertised in development build.'}`);
