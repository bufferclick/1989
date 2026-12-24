// Only stable player tags and their own immutable APK/feed. Never trust the repo-wide
// “latest” release (it can be a compiler), a preview, a user URL, or an unissued tag.
const api='https://api.github.com/repos/bufferclick/1989/', prefix='1989-player-v';
const edition=/^(\d{2})\.([1-9]\d{0,2})$/;
const number=v=>edition.test(v)?Number(v.split('.')[0])*1000+Number(v.split('.')[1]):-1;
async function read(path){const r=await fetch(api+path,{cache:'no-store',credentials:'omit',redirect:'error',signal:AbortSignal.timeout(4000)});if(!r.ok)throw Error('Release service unavailable');return r.json();}
export async function currentPlayer(baseline,get=read){
  const refs=await get('git/matching-refs/tags/'+prefix);
  const versions=Array.isArray(refs)?refs.map(r=>r?.ref?.match(/^refs\/tags\/1989-player-v(\d{2}\.[1-9]\d{0,2})$/)?.[1]).filter(v=>v&&number(v)>number(baseline)).sort((a,b)=>number(b)-number(a)):[];
  for(const version of versions.slice(0,3)){
    const tag=prefix+version, origin='https://github.com/bufferclick/1989/releases/download/'+tag+'/';let r;
    try{r=await get('releases/tags/'+tag);}catch{continue;}
    const asset=(name,max)=>r?.assets?.filter(a=>a.name===name&&a.state==='uploaded'&&a.browser_download_url===origin+name&&Number.isSafeInteger(a.size)&&a.size>0&&a.size<=max&&/^sha256:[a-f0-9]{64}$/.test(a.digest)).length===1;
    if(r.tag_name===tag&&r.draft===false&&r.prerelease===false&&asset('latest.json',8192)&&asset('1989.apk',32*1024**2))return {version,url:origin+'1989.apk'};
  }
  return null;
}
export function followStable(baseline){
  let last=0,offer=null,flight;
  const paint=()=>{if(!offer)return;for(const node of document.querySelectorAll('[data-player-edition]'))node.textContent=offer.version;const link=document.querySelector('[data-player-apk]');if(link)link.href=offer.url;};
  function update(){paint();if(flight||Date.now()-last<300000)return flight;last=Date.now();flight=currentPlayer(offer?.version??baseline).then(v=>{if(v)offer=v;paint();}).catch(()=>{}).finally(()=>flight=null);return flight;}
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)update();});window.addEventListener('pageshow',update);setInterval(()=>{if(!document.hidden)update();},300000);return update;
}
