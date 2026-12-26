// Bounded, memory-only cache of PUBLIC liker IDs. Never persist an auth decision,
// draft, private profile or per-user permission. A failed read is not zero likes.
export function likeCache(service){
  const values=new Map(), work=new Map();let serial=0;
  const peek=key=>{const v=values.get(key);return v&&Date.now()-v.at<45000?v.rows:null;};
  function put(key,rows){values.delete(key);values.set(key,{rows:Array.isArray(rows)?rows:null,at:Date.now()});if(values.size>128)values.delete(values.keys().next().value);}
  async function load(key){
    if(!/^(?:[-_a-zA-Z0-9]{20}|[a-z0-9]+(?:-[a-z0-9]+)+)$/.test(key))return;
    if(peek(key)||!service()?.readLikes)return;
    if(!work.has(key)){const generation=serial,previous=values.get(key);const p=service().readLikes(key).then(rows=>{if(generation===serial&&values.get(key)===previous)put(key,rows);}).finally(()=>{if(work.get(key)===p)work.delete(key)});work.set(key,p);}
    await work.get(key);
  }
  return {peek,put,warm:keys=>Promise.allSettled([...new Set(keys)].slice(0,32).map(load)),reset(){++serial;values.clear();work.clear();}};
}
