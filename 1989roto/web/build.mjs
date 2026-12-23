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
for (const asset of ['archive.css','public-config.js','art/sigil.svg','art/1989-transparent.svg','art/load-order.svg']) await cp('public/'+asset,'dist/'+asset);
await cp('../downloads/roto-mod-compiler.exe','dist/downloads/roto-mod-compiler.exe');
await cp('../downloads/Legacy-Granny.roto','dist/downloads/Legacy-Granny.roto');
await writeFile('dist/.nojekyll',''); await writeFile('dist/CNAME','1989.ro.to\n');
await build({absWorkingDir:process.cwd(),entryPoints:['src/app.js'],outdir:'dist',format:'esm',bundle:true,splitting:true,minify:true,target:'es2022',chunkNames:'assets/[name]-[hash]',legalComments:'eof'});
const bundleId = createHash('sha256').update(await readFile('dist/app.js')).digest('hex').slice(0,16);
const feed=JSON.stringify({schema:1,mods:catalogue});
await writeFile('dist/catalogue.json',feed+'\n');
const escape=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const template = await readFile('page.html','utf8');
const homepage = (await readFile('home.html','utf8')).replace('$PLAYER_EDITION',playerEdition).replace('$PLAYER',downloads.player).replace('$COMPILER',downloads.compiler).replace('$GUIDE',downloads.guide);
const pages={home:{title:'Downloads',hero:'1989 Mod Manager',intro:'Choose mods, sign a game copy, and install it from 1989. Create your own .roto files with the Windows compiler.'},
  mods:{title:'Mods',intro:'Browse, filter and download .roto files.'},account:{title:'Account',intro:'Your creator profile and submissions.'},admin:{title:'Staff access',intro:'Review submitted mods and announcements.'}};
for (const [page, spec] of Object.entries(pages)) {
  const home=page==='home', base=home?'./':'../';
  const hero=`<section class="hero ${home?'':'smallhero'}"><div class="wrap hero-inner"><div><p class="eyeline">${home?'Buffer Software &nbsp; / &nbsp; Android tools':'1989 &nbsp; / &nbsp; Mod Manager'}</p><h1 id="location">${spec.hero||spec.title}</h1><p id="page-intro">${spec.intro}</p></div></div></section>`;
  const guest = page === 'mods' ? catalogue.map(row=>`<div class="pane"><h2>${escape(row.title)}</h2><p>${escape(row.description)}</p><a href="${row.download.startsWith('downloads/')?'$BASE':''}${escape(row.download)}" download="${escape(row.filename)}">Download ${escape(row.title)} .roto</a></div>`).join('') : `<div class="pane">${page==='account'?'Sign-in':'Staff access'} requires JavaScript and the configured account service.</div>`;
  const side = page === 'mods' ? `<aside class="paper pane side"><h2>Creators</h2><p>Have a mod to share? Sign in to submit it for review.</p><div class="actions"><button id="submit" class="button primary" type="button">Submit a mod</button><a class="arrow" href="$BASEaccount/">My submissions</a></div></aside>` : '';
  const html = template.replace('$BUNDLE',bundleId).replace('$FIRST_PARTY',page==='mods'?`<script type="application/json" id="curated">${feed.replaceAll('<','\\u003c')}</script>`:'').replace('$HERO',hero).replace('$CONTENT', home?homepage:`<div class="${side?'catalog-layout':'maincol'}"><section class="board" id="view" aria-label="${spec.title}">${guest}</section>${side}</div>`)
    .replaceAll('href="$BASEmods/', `href="$BASEmods/?edition=${playerEdition}`).replace('$SITE_PR',String(sitePullRequest)).replaceAll('$TITLE',spec.title).replaceAll('$BASE',base).replace('$ROUTE',page).replace(`data-nav="${page==='mods'?'catalog':page}"`,`data-nav="${page==='mods'?'catalog':page}" aria-current="page"`);
  await writeFile(`dist/${home?'':page+'/'}index.html`, html);
}

// The dist tree is an allowlist, never a copy of the source/ops directory. Mirror only these files into the local Pages root.
async function mirror(dir='') {for(const e of await readdir(path.join('dist',dir),{withFileTypes:true})) {const name=path.join(dir,e.name);if(name==='.nojekyll')continue; if(e.isDirectory()) {await mkdir('../'+name,{recursive:true});await mirror(name);}else await cp(path.join('dist',name),path.join('..',name));}}
await verifyRoot('dist', sitePullRequest); await mirror(); await verifyRoot('..', sitePullRequest);
console.log(`Built root Downloads, /mods/, /account/ and restricted moderation. ${offer?'Verified local '+offer.apk:'No APK advertised in development build.'}`);
