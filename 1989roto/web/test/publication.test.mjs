import test from 'node:test';import assert from 'node:assert/strict';import {publications} from '../src/publication.js';import {curatedFeed} from '../src/first-party.js';import {catalogue} from '../src/downloads.js';
const id='abcdefghijklmnopqrst';
test('Index, bulletin and curated releases warm in parallel; no draft, UID or auth path is cached', async()=>{
  const saved=new Map(),seen=[];let at=1;const deps={storage:{setItem:(k,v)=>saved.set(k,v),getItem:k=>saved.get(k)},now:()=>at,curated:async()=>curatedFeed(catalogue)};
  const row={title:'Demo',description:'Mod',github:'Example',creator:'Example',category:'Other',publishedAt:15,download:'https://karnlinks.pages.dev/demo',usesAI:false,ownerUid:'private-field',draft:{memo:'private-field'}};
  const store=publications({...deps,load:async area=>{seen.push(area);return area==='catalog'?{[id]:row}:null;}});await Promise.all([store.warm(),store.warm()]);assert.deepEqual(seen,['catalog','announcements']);assert(![...saved.values()].join('').includes('private-field'));assert.equal((await store.get('catalog'))[id].usesAI,false);assert.deepEqual(await store.get('curated'),curatedFeed(catalogue));
  const next=publications({...deps,load:async()=>{throw Error('offline')}});assert.equal((await next.get('catalog'))[id].title,'Demo');assert.throws(()=>next.get('submissions'));at+=45001;await assert.rejects(next.get('catalog'),/offline/);
});
test('failed warmups never hide recovery; approval supersedes an in-flight stale read', async()=>{
  let state='offline',finish;const lag=new Promise(r=>finish=r);
  const mod={title:'Just approved',description:'Local test',github:'Name',creator:'Name',category:'Other',publishedAt:1,download:'https://karnlinks.pages.dev/demo'};
  const store=publications({load:async()=>{if(state==='offline')throw Error('offline');if(state==='pending')return lag;return {[id]:mod}}});
  await assert.rejects(store.get('catalog'));state='pending';const stale=store.get('catalog');state='published';const ack=store.afterWrite('catalog');finish(null);
  assert.deepEqual(await stale,{});assert.equal((await ack)[id].title,mod.title);assert.equal((await store.get('catalog'))[id].title,mod.title);
});
