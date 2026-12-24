// Tab-local warm data for the three public publications ONLY. No generic Firebase path,
// Auth, draft, moderation or per-user state ever enters storage or speculative reads.
import {catalogRows,readPublic} from './catalog.js';
import {trustedRows} from './first-party.js';
import {slotId} from './routes.js';

export function notices(obj) {
  return Object.entries(obj??{}).filter(([id,v])=>slotId.test(id)&&v?.creator==='buffer'&&v.github==='bufferclick'&&typeof v.title==='string'&&typeof v.body==='string'&&Number.isFinite(v.createdAt))
    .map(([id,{title,body,github,creator,createdAt}])=>({id,title,body,github,creator,createdAt})).sort((a,b)=>b.createdAt-a.createdAt);
}
const fields=['title','description','category','github','creator','githubId','publishedAt','icon','download','usesAI'];
const publicFields=rows=>Object.fromEntries(rows.map(r=>[r.id,Object.fromEntries(fields.filter(k=>['boolean','string','number'].includes(typeof r[k])).map(k=>[k,r[k]]))]));
export function publications({load=readPublic,storage,now=Date.now,curated=async()=>{
  const r=await fetch('/catalogue.json',{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(6500)});
  if(!r.ok)throw Error('Catalogue unavailable');return r.json();
}}={}) {
  const pending=new Map(), saved=new Map(), ttl=45000;
  const prefix='1989.public.v13.';
  const codecs={
    catalog:data=>publicFields(catalogRows(data)),
    announcements:data=>Object.fromEntries(notices(data).map(({id,...row})=>[id,row])),
    curated:data=>{
      const clean=trustedRows(data,'').map(({creator,curated,publishedAt,...row})=>row);
      return {schema:1,mods:clean.filter(r=>r.download),preview:clean.filter(r=>!r.download)};
    }
  };
  function get(area,refresh=false){
    if(!Object.hasOwn(codecs,area))throw Error('Not a public publication');
    if(pending.has(area))return pending.get(area);
    const key=prefix+area;
    if(!refresh){
      let old=saved.get(area);
      if(!old)try {
        const raw=storage?.getItem(key);
        if(raw&&raw.length<260000){const v=JSON.parse(raw);old={at:v.at,data:codecs[area](v.data)};}
      }catch{/* storage denied or invalid */}
      if(old&&old.at<=now()&&now()-old.at<ttl)return Promise.resolve(old.data);
    }
    // Cache only successful reads. An offline warm-up must not prevent a later
    // visit after connectivity returns, including a Retry from a different page.
    const work=(async()=>{
      const data=codecs[area](await (area==='curated'?curated():load(area)));
      const record={at:now(),data};saved.set(area,record);
      try{const s=JSON.stringify(record);if(s.length<260000)storage?.setItem(key,s);else storage?.removeItem(key);}
      catch{/* private browsing or quota */}
      return data;
    })().finally(()=>pending.delete(area));
    pending.set(area,work);return work;
  }
  async function afterWrite(area){
    // Never let a pre-write request win a race with a just-approved publication.
    await pending.get(area)?.catch(()=>{});
    saved.delete(area);try{storage?.removeItem(prefix+area);}catch{}
    return get(area,true);
  }
  return {get,afterWrite,warm:()=>Promise.allSettled(Object.keys(codecs).map(k=>get(k)))};
}
