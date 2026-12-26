import {test} from 'node:test';import assert from 'node:assert/strict';import {trustedRows,curatedFeed} from '../src/first-party.js';import {catalogue} from '../src/downloads.js';import {dynamicRoute,pathForMod} from '../src/routes.js';import {submission,unpack} from '../src/disclosure.js';
const feed=curatedFeed(catalogue);
test('each curated pack has its own page, author and immutable download',()=>{
  const rows=trustedRows(feed,'/');
  assert.deepEqual(rows.map(pathForMod).sort(),['fast-intro','performance-stats','granny-spawn-selector','granny-optimized','no-start-credits','better-controls','textures','double-saturation'].map(s=>`/mods/${s}/`).sort());
  assert.deepEqual(feed.standalone.map(m=>m.slug).sort(),['better-controls','granny-optimized','no-start-credits','textures']);
  assert(rows.every(r=>r.github==='bufferclick'&&r.usesAI&&r.icon.endsWith('.svg')&&r.download.endsWith('/'+r.filename)));
  for(const [slug,version] of [['no-start-credits','1.1'],['better-controls','1.0'],['textures','1.0']]){
    const r=rows.find(v=>v.slug===slug);assert.equal(r.version,version);assert.match(r.description,/Requires 1989 player 26\.18/);assert(r.download.includes('/roto-mods-26.18/'));
  }
  const selector=rows.find(v=>v.slug==='granny-spawn-selector');assert.equal(selector.version,'1.1');assert.match(selector.description,/Requires 1989 player 26.15/);
  assert.match(rows.find(r=>r.slug==='performance-stats').description,/2 pixels right/);
});
test('reject unsafe origins, duplicate slugs or creators',()=>{for(const mods of [[],[catalogue[0],catalogue[0]],...['javascript:alert(1)','https://github.com/other/repo/releases/download/v1/Fast-Intro.roto','//example.org/mod.roto','downloads/Legacy-Granny.roto'].map(download=>[{...catalogue[0],download}]),[{...catalogue[0],github:'not-the-author'}]])assert.throws(()=>trustedRows({schema:1,mods}));});
test('slug reader distinguishes public, private and invalid paths',()=>{const id='abcdefghijklmnopqrst';assert.equal(dynamicRoute(`/mods/community/${id}/`).id,id);assert.equal(dynamicRoute(`/admin/submissions/owner/${id}/`).kind,'review');assert.equal(dynamicRoute(`/account/submissions/${id}/edit/`).kind,'edit');for(const v of ['//evil.example/','/mods/community/bad/','/admin/submissions/bad%2Fuid/'+id+'/'])assert.equal(dynamicRoute(v),null);});
test('an explicit boolean round trips; a historical description or missing field is not a declaration',()=>{
  for(const answer of ['Yes','No']){
    const v=submission({description:'A utility',icon:'https://example.org/icon.png',disclosure:answer});
    assert.equal(unpack(v).usesAI,answer==='Yes');assert.equal(v.description,'A utility');
  }
  const old=unpack({description:'A utility\n\nMade using generative AI',thumbnail:'old.png'});
  assert.equal(old.usesAI,null);assert.equal(old.description,'A utility');assert.equal(old.icon,'old.png');assert.throws(()=>submission({disclosure:''}));
});

test('preview entries cannot supply files and public entries cannot omit them',()=>{assert.throws(()=>trustedRows({schema:1,mods:[{...catalogue[0],download:null}]}));assert.throws(()=>trustedRows({schema:1,mods:[catalogue[0]],preview:[{...catalogue[1],download:catalogue[0].download}]}));});

test('standalone pack releases do not break clients that only read compiler-era mods',()=>{
 const sample={...catalogue[0],id:'buffer.example',slug:'example',icon:'art/example.svg',filename:'Example.roto',download:'https://github.com/bufferclick/1989/releases/download/roto-mods-26.17/Example.roto'};
 const old=catalogue.filter(v=>v.download.includes('/roto-compiler-')), f=curatedFeed([...old,sample]);assert.deepEqual(f.mods,old);assert.deepEqual(f.standalone,[sample]);assert.equal(trustedRows(f).at(-1).download,sample.download);
 for(const download of [old[0].download,sample.download+'?x',sample.download.replace('bufferclick','other')])assert.throws(()=>trustedRows({...f,standalone:[{...sample,download}]}));
 for(const download of [undefined,''])assert.throws(()=>trustedRows(curatedFeed([...old,{...sample,download}])));
 assert.throws(()=>trustedRows({...f,standalone:[sample,sample]}));assert.throws(()=>trustedRows({...f,mods:[...old,sample],standalone:[]}));
});

test('site-only files never expand a compiler-era or community download grant',()=>{
 const [local]=feed.siteMods;assert.equal(feed.siteMods.length,1);
 const clean=structuredClone(feed);delete clean.siteMods;assert.equal(trustedRows(clean).length,7);
 for(const download of ['//example.org/Foo.roto',local.download+'?v=1',local.download.replace('/packs/','/other/'),local.download.replace(local.filename,'../'+local.filename)])
   assert.throws(()=>trustedRows({...feed,siteMods:[{...local,download}]}));
 assert.throws(()=>trustedRows({...feed,siteMods:[{...local,id:'buffer.pocket-menu'}]}));
});

test('an older cached feed cannot restore withdrawn cards',async()=>{
 const {default:old}=await import('../src/unlisted.json',{with:{type:'json'}});
 const stale=structuredClone(feed);stale.siteMods.push(...old.map(r=>({...stale.siteMods[0],...r})));
 assert.deepEqual(trustedRows(stale),trustedRows(feed));
});
