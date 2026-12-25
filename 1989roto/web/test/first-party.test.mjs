import {test} from 'node:test';import assert from 'node:assert/strict';import {trustedRows} from '../src/first-party.js';import {catalogue} from '../src/downloads.js';import {dynamicRoute,pathForMod} from '../src/routes.js';import {submission,unpack} from '../src/disclosure.js';
const feed={schema:1,mods:catalogue.filter(v=>v.download),preview:catalogue.filter(v=>v.download===null)};test('the curated cards have distinct pages, real authors, icons and releases',()=>{const rows=trustedRows(feed,'/');assert.deepEqual(rows.map(pathForMod),['/mods/fast-intro/','/mods/performance-stats/','/mods/no-start-credits/','/mods/granny-spawn-selector/']);assert(rows[3].download.endsWith('/Granny-Spawn-Selector.roto'));assert.equal(rows[3].version,'1.1');assert.match(rows[3].description,/Requires 1989 player 26.15/);assert.match(rows[1].description,/2 pixels right/);assert(rows.every(v=>v.github==='bufferclick'&&v.usesAI&&v.icon.endsWith('.svg')&&(v.download===null || v.download.endsWith(v.filename))));});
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
