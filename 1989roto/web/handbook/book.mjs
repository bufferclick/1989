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
  put('workshop','Workshop: build a working Practice menu offline',`<p>Everything required to write the example pack is below. Use Python 3.11 or newer; no network or package install is needed. Save the contents between each pair of file markers, without the markers. Put <code>author.py</code> beside the Practice directory, not inside it. Run the command from their shared parent. Keep your generated bundle UUID. This program builds a .roto; do not put the program itself inside the mod.</p>`+
    block('Practice/roto.json','{"id":"example.practice-menu","title":"Practice menu","creator":"Your name","version":"1.0","target":"granny-legacy-android"}')+
    block('Practice/overlay/ui/menu.json','{"title":"Practice","buttons":[{"label":"+25 gold","action":"addGold","value":25},{"label":"Frame meter","action":"toggleStats"}]}')+
    `<h3>Writer and contract checker</h3>${block('author.py',writer)}<h3>Build and inspect</h3>${code('python author.py 26.16 Practice Practice-1.0.roto\npython -m zipfile -l Practice-1.0.roto')}<p>The first run initializes a missing family ID. Subsequent runs retain it. Use a fresh output filename, then import with Files, enable, sign and confirm Android’s install. Open the draggable handle and use Frame meter. Close and reopen the menu, add 25 in the local game, and compare its balance with the initial reading. Disable and sign to remove the menu; that is not a rollback of previously earned or spent currency. Avoid modifying other variables in the same test.</p>`);
  put('examples','Six real mod projects, file by file',`<p>These are the exact text payloads and identities from published or historical source families. Inspect them to understand the contract; do not copy another family’s UUID into a new release. Binary artwork is not text. Download the original package or provide your own valid PNG as appropriate. The archived menu and saturation examples still illustrate supported slots but are not active catalogue listings.</p>`+Object.entries(ref.examples).map(([folder,files])=>`<h3>${esc(JSON.parse(files['roto.json']).title)}</h3><p><code>1989roto/mods-src/${esc(folder)}/</code></p>`+Object.entries(files).sort(([a],[b])=>a==='roto.json'?-1:b==='roto.json'?1:a.localeCompare(b)).map(([name,value])=>`<h4>${esc(name)}</h4>${code(value)}`).join('')).join(''));
  for(const s of ref.sources){assert.equal(createHash('sha256').update(s.code).digest('hex'),s.sha256);put('src-'+s.key,s.title,`<p>${esc(s.intro)}</p><p>${esc(s.edition)} · <a href="${GH}/blob/${s.revision}/${s.path}">${esc(s.path)}</a></p><p>Source SHA-256: <code>${s.sha256}</code>.</p>${code(s.code)}`);}
  const groupIds=[['Start here',['reading','install','identities','game-map','inventory']],['Build a mod',['authoring','format','file-contract','resolution','recipes','workshop','examples']],['Observe the game',['spawn','boot','performance','testing','diagnosis']],['Develop and share',['music','new-slot','publishing','handoff','mobile-signing']],['Source reader',ref.sources.map(s=>'src-'+s.key)]];
  const sections=groupIds.flatMap(([group,ids])=>ids.map(id=>({...all[id],group})));assert.deepEqual(new Set(sections.map(v=>v.id)),new Set(Object.keys(all)));assert(sections.every(s=>s.html&&s.title));
  const pad=i=>String(i+1).padStart(2,'0');const name='The 1989 field guide';const deck='Play, build and test mods for Granny: Legacy Mobile 1.3.3.';
  const contents=sections.map((s,i)=>`${pad(i)}  ${s.group} / ${s.title}`).join('\n');
  const text=`${name}\n${deck}\n\nCONTENTS\n${contents}\n\n`+sections.map((s,i)=>`${pad(i)} / ${s.group}\n${s.title}\n${'='.repeat(s.title.length)}\n\n${plain(s.html)}`).join('\n\n\n')+'\n';
  const jump=id=>`/guide/#ch-${id}`;
  const toc=groupIds.map(([group,ids])=>`<div><h3>${esc(group)}</h3><ol>${ids.map(id=>`<li><a href="${jump(id)}"><span>${pad(sections.findIndex(s=>s.id===id))}</span> ${esc(all[id].title)}</a></li>`).join('')}</ol></div>`).join('');
  const html=`<article class="paper manual field-guide"><div class="book-tools"><a download="1989-guide.txt" href="${txtPath}" class="button primary">Download entire guide as .txt</a><span>${sections.length} chapters · ${ref.sources.length} source files · UTF-8, ${Math.ceil(Buffer.byteLength(text)/1024)} KiB</span></div><p>One book on this page and in the download. Code, examples and source references are included offline. Use the contents or your browser’s Find.</p><nav id="book-contents" aria-label="Guide contents"><h2>Contents</h2><div class="book-index">${toc}</div></nav>`+
    sections.map((s,i)=>`<section class="manual-chapter" id="ch-${s.id}" data-chapter="${s.id}"><p class="chapter-number">${pad(i)} / ${esc(s.group)}</p><h2>${esc(s.title)}</h2>${s.html}<a class="back-to-book" href="/guide/#book-contents">Back to contents ↑</a></section>`).join('')+'</article>';
  return {name,deck,sections,text,html};
}
