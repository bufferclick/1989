// The single chapter sequence drives both outputs. Build-time only: no framework,
// CDN, account, runtime fetching, or JS requirement for reading or downloading.
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { topics, GH } from '../guide.mjs';

const read=name=>readFile(new URL(name,import.meta.url),'utf8');
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const unescape=s=>s.replaceAll('&quot;','"').replaceAll('&gt;','>').replaceAll('&lt;','<').replaceAll('&amp;','&');
const code=s=>`<pre><code>${esc(s.replace(/\n$/,''))}</code></pre>`;
const inline=s=>esc(s).replace(/`([^`\n]+)`/g,'<code>$1</code>');
export const txtPath='/guide/1989-guide.txt';
export const oldChapters={install:'install',authoring:'authoring',format:'format',testing:'testing',publishing:'publishing','mobile-signing':'mobile-signing',ai:'workshop'};

function notes(source){
  const chapters={};let current,list=false,fence=null;
  function closeList(){if(list)current.html+='</ul>';list=false;}
  for(const line of source.split('\n')){
    if(fence!==null){if(line==='```'){current.html+=code(fence.join('\n'));fence=null;}else fence.push(line);continue;}
    if(!line.startsWith('- '))closeList();
    if(!line)continue;
    if(line.startsWith('# ')){
      const [,id,title]=/^# ([\w-]+) \| (.+)$/.exec(line)??[];assert(id&&title&&!chapters[id],line);
      chapters[id]=current={id,title,html:''};
    }else if(line.startsWith('## '))current.html+=`<h3>${inline(line.slice(3))}</h3>`;
    else if(line.startsWith('```'))fence=[];
    else if(line.startsWith('- ')){if(!list)current.html+='<ul>';list=true;current.html+=`<li>${inline(line.slice(2))}</li>`;}
    else current.html+=`<p>${inline(line)}</p>`;
  }
  assert(fence===null,'Unclosed code fence');closeList();return chapters;
}
// Protect exact code (indentation and empty lines included) while making links
// useful offline. Only the static, escaped chapter markup above enters here.
function plain(html){
  const literals=[];
  let s=html.replace(/<pre><code>([\s\S]*?)<\/code><\/pre>/g,(_,value)=>`\n\n\u0001${literals.push(unescape(value))-1}\u0002\n\n`);
  s=s.replace(/<a href="([^"]+)">([^<]*)<\/a>/g,(_,url,label)=>`${label} (${new URL(url,'https://1989.ro.to/').href})`)
    .replaceAll('<li>','\n• ').replace(/<(?:h3|dt|pre)>/g,'\n').replace(/<\/(?:p|li|dd|dt|ul|ol|dl|h3|pre)>/g,'\n').replace(/<[^>]*>/g,'');
  return unescape(s).trim().replace(/\n{3,}/g,'\n\n').replace(/\u0001(\d+)\u0002/g,(_,i)=>literals[Number(i)]);
}

export async function handbook(){
  const [manuscript,writer,ref]=await Promise.all([read('field-notes.md'),read('author.py'),read('reference.json').then(JSON.parse)]);
  const all=notes(manuscript);
  const put=(id,title,html)=>{assert(!all[id]);all[id]={id,title,html};};
  for(const [id,[title,html]] of Object.entries(topics))put(id,title,html.replaceAll('<h2>','<h3>').replaceAll('</h2>','</h3>'));
  const game=ref.game;
  put('inventory','Stock UI inventory and evidence',`<p>Release ${esc(game.version)} · Unity ${esc(game.engine)}. Stock APK SHA-256: <code>${esc(game.stockSha256)}</code>. These are authored values, not necessarily the runtime values after preferences load. In particular a serialized FPS slider index is not a numeric frame limit.</p><h3>Title: observed component types</h3>${code(JSON.stringify(game.observedTitle,null,2))}<h3>Named chase choices in the stock wording</h3>${code(game.namedChoices.join('\n'))}<h3>Mapped sliders, by scene</h3>`+Object.entries(game.widgets).map(([bank,w])=>`<h4>${esc(bank)}</h4>`+code((w.sliders??[]).map(({uiGroup,range:r})=>`${uiGroup.join('/')}  |  ${r.minimum} to ${r.maximum}  |  ${r.wholeNumbers?'whole steps':'continuous'}  |  authored initial ${r.initialValue}`).join('\n')||'No mapped sliders in this group.')).join('')+`<h3>Inventory controls</h3>${code(JSON.stringify(game.sceneCounts,null,2))}<p><a href="${GH}/actions/runs/51335217808">Widget inventory run</a>. <a href="${GH}/actions/runs/51352975488">Player input contract run</a>. These scoped observations do not rule out dynamic bindings. The separate <a href="${GH}/actions/runs/51795927983">26.16 signed player run</a> checked real gameplay. Do not confuse the two kinds of evidence.</p>`);
  const block=(name,text)=>code(`BEGIN FILE: ${name}\n${text.trimEnd()}\nEND FILE`);
  put('workshop','Workshop: build a working Practice menu offline',`<p>Everything required to write the example pack is below. Use Python 3.11 or newer; no network or package install is needed. Use Copy on each named file below. In the TXT or script-free edition, save the contents between the file markers, without the markers. Put <code>author.py</code> beside the Practice directory, not inside it. Run the command from their shared parent. Keep your generated bundle UUID. This program builds a .roto; do not put the program itself inside the mod.</p>`+
    block('Practice/roto.json','{"id":"example.practice-menu","title":"Practice menu","creator":"Your name","version":"1.0","target":"granny-legacy-android"}')+
    block('Practice/overlay/ui/menu.json','{"title":"Practice","buttons":[{"label":"+25 gold","action":"addGold","value":25},{"label":"Frame meter","action":"toggleStats"}]}')+
    `<h3>Writer and contract checker</h3>${block('author.py',writer)}<h3>Build and inspect</h3>${code('python author.py 26.16 Practice Practice-1.0.roto\npython -m zipfile -l Practice-1.0.roto')}<p>The first run initializes a missing family ID. Subsequent runs retain it. Use a fresh output filename, then import with Files, enable, sign and confirm Android’s install. Open the draggable handle and use Frame meter. Close and reopen the menu, add 25 in the local game, and compare its balance with the initial reading. Disable and sign to remove the menu; that is not a rollback of previously earned or spent currency. Avoid modifying other variables in the same test.</p>`);
  put('examples','Example mod projects, file by file',`<p>These are the exact text payloads and identities from published or historical source families. Inspect them to understand the contract; do not copy another family’s UUID into a new release. Binary artwork is not text. Download the original package or provide your own valid PNG as appropriate. These are pinned historical inputs. For current projects, including the restored Double Saturation listing, use the authored collection chapter.</p>`+Object.entries(ref.examples).map(([folder,files])=>`<h3>${esc(JSON.parse(files['roto.json']).title)}</h3><p><code>1989roto/mods-src/${esc(folder)}/</code></p>`+Object.entries(files).sort(([a],[b])=>a==='roto.json'?-1:b==='roto.json'?1:a.localeCompare(b)).map(([name,value])=>`<h4>${esc(name)}</h4>${code(value)}`).join('')).join(''));
  const labFile=(path,body)=>{assert(body.endsWith('\n'));return code(`BEGIN LAB FILE: ${path}\n${body}END LAB FILE`);};
  const lab=ref.development;
  put('lab-packs','Rebuild the three player 26.18 packs from the TXT',`<p>These are the author inputs pinned at <a href="${GH}/tree/${lab.source}">${lab.source.slice(0,7)}</a>, not the files to select in Android Files. For installation use the individual .roto downloads on the <a href="/mods/">mods page</a>. To reproduce the exact bytes, use Python 3.11+. Save all eleven LAB FILE blocks under one new directory, including <code>worker/compiler.py</code> in the stable source reader and <code>worker/projects.py</code> in the working reader. Online, Save file keeps the exact bytes; place each file under the path shown. In the TXT save the content through its final newline, without the marker lines. No checkout, pip install, game data, network access or account is needed to build these three packs. Player 26.18 or later and the original game are separately required to exercise them.</p><p>Use these family IDs only to reproduce these exact examples locally. Create a new identity for an unrelated mod. Do not publish an experiment as an update to somebody else’s family. No Start Credits 1.1 is a replacement for 1.0 in a compatible player, not a second family. The Credits page also keeps the 1.0 download for older players.</p>`+lab.packs.map(row=>`<h3>${esc(row.name)}</h3>`+Object.entries(row.files).map(([name,body])=>labFile(name,body)).join('')+code(`python worker/compiler.py --project ${row.name}.1989project ${row.name}.roto`)+`<p>Expected ${row.bytes} bytes · SHA-256 <code>${row.sha256}</code>. A matching pack tests the authoring contract, not Android gameplay.</p>`).join(''));
  for(const s of ref.sources){assert.equal(createHash('sha256').update(s.code).digest('hex'),s.sha256);put('src-'+s.key,s.title,`<p>${esc(s.intro)}</p><p>${esc(s.edition)} · <a href="${GH}/blob/${s.revision}/${s.path}">${esc(s.path)}</a></p><p>Source SHA-256: <code>${s.sha256}</code>.</p>${s.key==='compiler'?labFile('worker/compiler.py',s.code):code(s.code)}`);}
  all.reading.html+=`<h3>Find your starting point</h3><ul><li><a href="/guide/#ch-workshop">Build a Practice mod for the released player</a></li><li><a href="/guide/#ch-textures">Add TEXTURES in an editable project</a></li><li><a href="/guide/#ch-mobile-textures">Choose a GLB with player 26.18</a></li><li><a href="/guide/#ch-lab-packs">Rebuild the three published packs from text</a></li><li><a href="/guide/#ch-target">Identify which code can change your game</a></li><li><a href="/guide/#ch-pc-input">Read the separate historical gameplay source</a></li><li><a href="/guide/#ch-evidence-map">Check the performance and update claims</a></li></ul>`;
  const rig=ref.skinBinding;
  put('skin-binding','The living Granny renderer and its 39 joints',`<p><a href="${rig.run}">Pinned Mobile 1.3.3 renderer survey</a>. ${esc(rig.scope)} The two renderers share mesh 3:588 and a single material, but live and ragdoll roots are distinct. These are scene-local references, not paths a pack can execute.</p><h3>Living actor</h3>${code(rig.live.path+' · root 0:'+rig.live.root.m_PathID)}<h3>Ragdoll</h3>${code(rig.ragdoll.path+' · root 0:'+rig.ragdoll.root.m_PathID)}<h3>Actual joint order</h3>${code(rig.live.names.map((n,i)=>String(i).padStart(2,'0')+'  '+n).join('\n'))}<p>Do not replace these transforms. The GLB may order its joints differently. Names alone do not encode rest matrices: export the rest rig from the intended renderer using the owner-source chapter.</p>`);
  for(const g of ref.collections){
    put(g.key,g.title,`<p>${esc(g.description)}</p>`+g.files.map(f=>{
      assert.equal(createHash('sha256').update(f.code).digest('hex'),f.sha256);assert(f.code.endsWith('\n'));
      return `<h3>${esc(f.name)}</h3><p><a href="${GH}/blob/${g.revision}/${f.path}">${esc(f.path)}</a> · SHA-256 <code>${f.sha256}</code></p>`+(g.key.startsWith('skin-')?code(`BEGIN OWNER FILE: ${f.name}\n${f.code}END OWNER FILE`):g.key==='lab-worker'?labFile('worker/'+f.name,f.code):code(f.code));
    }).join(''));
  }
  const volume=JSON.parse(await read('source-volume.json'));assert.equal(volume.schema,1);assert(/^[a-f0-9]{40}$/.test(volume.revision));
  const files=volume.groups.flatMap(g=>g.files);assert.equal(new Set(files.map(f=>f.path)).size,files.length);
  const appendix=volume.groups.map(g=>`SOURCE VOLUME / ${g.title}\n`+g.files.map(f=>{
    assert.equal(Buffer.byteLength(f.body,'utf8'),f.bytes);assert.equal(createHash('sha256').update(f.body).digest('hex'),f.sha256);
    return `BEGIN SOURCE: ${f.path} (${f.bytes} UTF-8 bytes; sha256 ${f.sha256})\n${f.body}\nEND SOURCE: ${f.path}\n`;
  }).join('\n')).join('\n');
  put('source-volume','Source index: which implementation should I change?',`<p>The complete TXT includes the files below verbatim, with original paths, byte counts and SHA-256. All come from <a href="${GH}/tree/${volume.revision}">one pinned development checkout</a>, not an APK extraction. These are source files, not a prebuilt game or a self-contained Android toolchain. The historical chapters above describe specific releases; a newer source file is not proof its feature shipped.</p><h3>Which Granny?</h3><p>The historical PC 1.0.3 chapters contain the maintained C# overlay and its fragments. The Rust gameplay prototype is a separate implementation. Neither is the original Mobile 1.3.3 Unity project. The public Mobile release supplies an installable APK, not the original C#, project settings, art or a license to republish them. For a new Mobile gameplay script, ask the maintainer for the authorized project and the matching scene; do not substitute PC code.</p>`+volume.groups.map(g=>`<h3>${esc(g.title)}</h3><ul>`+g.files.map(f=>`<li><a href="${GH}/blob/${volume.revision}/${f.path}">${esc(f.path)}</a> · ${f.bytes} bytes</li>`).join('')+'</ul>').join(''));
  const artwork=volume.art.map(f=>{
    const raw=Buffer.from(f.base64,'base64');assert.equal(raw.length,f.bytes);assert.equal(createHash('sha256').update(raw).digest('hex'),f.sha256);
    return `BEGIN PACK ART: ${f.path} (${f.bytes} PNG bytes; sha256 ${f.sha256})\n${f.base64}\nEND PACK ART: ${f.path}\n`;
  }).join('\n');
  const restore=await read('restore_project.py');
  put('authored-collection','Restore an entire mod project from the TXT',`<p>The downloadable TXT contains every authored pack’s metadata, payloads, and original pack-icon PNGs. No network, account, image editor, game installation or project checkout is needed for restoration. The historic buffers-speedrun directory is a predecessor of Fast Intro, not an update to install over it; classic-wake preserves the old effect as an authoring example. Field Clock, Lantern Shift, Left Middle and Low Middle are for other readers. A .roto that can be stored is not necessarily a Granny signing effect.</p><h3>Restore, inspect and rebuild</h3><p>Copy the following file from between its markers. With Python 3.11+, run it against the unmodified full TXT and a new directory. It reads bounded blocks, verifies each original digest and writes files; it does not run the recovered code. The digest detects copying errors, not the identity of whoever sent you the guide. Inspect the code before running it. The commands below rebuild a historical project for comparison; do not publish a different mod under someone else’s UUID.</p>${code('BEGIN RESTORE TOOL: restore_project.py\n'+restore+'END RESTORE TOOL')}${code('python -I -S restore_project.py 1989-guide.txt low-gravity scratch\ncd scratch\npython -I -S compiler.py mod Low-gravity.roto\npython -m zipfile -l Low-gravity.roto')}<h3>Available source folders</h3>${code(files.filter(f=>f.path.startsWith('1989roto/mods-src/') && f.path.endsWith('/roto.json')).map(f=>{const m=JSON.parse(f.body);return f.path.split('/')[2]+'  |  '+m.title+' v'+m.version+'  |  '+m.id;}).join('\n'))}<h3>Fork a project for a new effect</h3><p>Choose a fresh lowercase mod id, title and creator. Remove the copied bundleUuid, then run <code>python compiler.py --init-id mod</code> once. Retain the new UUID in subsequent releases. Edit only supported slots; build to a new filename and keep the original as a control. For a release, compare the actual manifest, play the game with it off and on, and collect evidence of the claimed difference. The source index distinguishes portable data from changes that require an authorized Unity build.</p>`);
  const groupIds=[['Start here',['reading','target','install','identities','game-map','inventory']],['Build a mod',['authoring','format','file-contract','resolution','recipes','workshop','examples']],['Observe the game',['spawn','boot','performance','control-case','evidence-map','testing','diagnosis']],['Develop and share',['music','new-slot','publishing','handoff','mobile-signing']],['Editable Unity: TEXTURES',['textures','skin-binding','skin-author','skin-decode','skin-apply','skin-test']],['Historical PC gameplay code',['pc-input','pc-interact','pc-items']],['Player 26.18 packs and their development sources',['mobile-textures','lab-packs','lab-worker','mobile-visual','mobile-picker','mobile-witness','hud-author','hud-edit','portable-host','heat-source']],['Stable source reader',ref.sources.map(s=>'src-'+s.key)],['AI implementation handoff',['engineering-handoff','authored-collection','source-volume']]];
  const sourceCount=files.length+ref.sources.length+ref.collections.reduce((n,g)=>n+g.files.length,0);
  const sections=groupIds.flatMap(([group,ids])=>ids.map(id=>({...all[id],group})));assert.deepEqual(new Set(sections.map(v=>v.id)),new Set(Object.keys(all)));assert(sections.every(s=>s.html&&s.title));
  const pad=i=>String(i+1).padStart(2,'0');const name='The 1989 field guide';const deck='Play, build and test mods for Granny: Legacy Mobile 1.3.3.';
  const contents=sections.map((s,i)=>`${pad(i)}  ${s.group} / ${s.title}`).join('\n');
  const text=`${name}\n${deck}\n\nCONTENTS\n${contents}\n\n`+sections.map((s,i)=>`${pad(i)} / ${s.group}\n${s.title}\n${'='.repeat(s.title.length)}\n\n${plain(s.html)}`).join('\n\n\n')+`\n\nPACK ART — ${volume.revision}\n\n${artwork}\n\nSOURCE VOLUME — ${volume.revision}\n\n${appendix}`;
  const jump=id=>`/guide/#ch-${id}`;
  const toc=groupIds.map(([group,ids])=>`<details class="chapter-group" open><summary>${esc(group)}<span aria-hidden="true">${String(ids.length).padStart(2,'0')}</span></summary><ol>${ids.map(id=>`<li><a class="chapter-link" href="${jump(id)}"><span aria-hidden="true">${pad(sections.findIndex(s=>s.id===id))}</span>${esc(all[id].title)}</a></li>`).join('')}</ol></details>`).join('');
  const ink=(path,size=18)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`;
  const bookIcon=ink('<path d="M4 4.5h6c1.2 0 2 .6 2 1.8 0-1.2.8-1.8 2-1.8h6v14h-6c-1 0-2 .7-2 1.5 0-.8-1-1.5-2-1.5H4zM12 6.3V20"/>');
  const download=ink('<path d="M12 3v11m-4-4 4 4 4-4M4.5 16v4h15v-4"/>',16);
  const html=`<article class="field-guide" data-docs>
    <header class="docs-intro"><p class="docs-crumb">Documentation <span aria-hidden="true">/</span> <b data-doc-group>Field guide</b></p>
      <h1 id="location">${esc(name)}</h1><p class="docs-deck">${esc(deck)} Learn which changes the player supports, how to write a .roto, and how to tell if it worked.</p>
      <div class="book-tools"><a download="1989-guide.txt" href="${txtPath}">${download}Download entire guide as .txt</a><span>${sections.length} chapters · ${sourceCount} source listings</span></div></header>
    <aside class="docs-rail"><details id="book-contents" open><summary>${bookIcon}<strong>Chapters</strong><span class="rail-count">${sections.length}</span><span class="rail-caret" aria-hidden="true">⌄</span></summary>
      <div class="rail-body"><label class="docs-search" hidden>${ink('<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',16)}<input type="search" aria-label="Filter chapters" placeholder="Filter chapters" autocomplete="off"><kbd aria-hidden="true">/</kbd></label>
      <nav class="chapter-tree" aria-label="Guide chapters">${toc}</nav><p class="no-chapters" role="status" hidden>No matching chapters.</p></div></details></aside>
    <div class="docs-reader manual">`+sections.map((s,i)=>{
      let n=0;const content=s.html.replaceAll('<h3>',()=>`<h3 id="ch-${s.id}--${++n}">`);
      return `<section class="manual-chapter" id="ch-${s.id}" data-chapter="${s.id}" tabindex="-1"><p class="chapter-number">Chapter ${pad(i)} <span>/</span> ${esc(s.group)}</p><h2>${esc(s.title)}</h2>${content}<a class="back-to-book" href="/guide/#book-contents">Back to contents ↑</a></section>`;
    }).join('')+`<nav class="chapter-pager" aria-label="Adjacent chapters" hidden></nav></div>
    <aside class="docs-outline" hidden><p>On this page</p><nav aria-label="On this page"></nav></aside></article>`;
  return {name,deck,sections,text,html};
}
