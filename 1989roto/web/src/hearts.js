import {el,btn} from './dom.js';
import {githubId,loginFor} from './community.js';
import {validGitHub} from './catalog.js';

// A public credit, never an authority. Only send the provider's public numeric ID to GitHub.
export function personCredit(id, knownName) {
  if (!githubId(id)) return el('span',{},knownName || 'Legacy account');
  const wrap=el('span',{class:'person-credit'}), name=el('a',{href:`/members/${id}/`},'GitHub #'+id);
  wrap.append(el('img',{class:'avatar',alt:'',loading:'lazy',referrerpolicy:'no-referrer',src:`https://avatars.githubusercontent.com/u/${id}?s=48`,onerror:e=>e.target.hidden=true}),name);
  const label=login=>{ if (validGitHub(login)) name.textContent='@'+login; };
  if (knownName) label(knownName); else void loginFor(id).then(label);
  return wrap;
}
export function heartMount(mod,title) {return el('div',{'data-like-mod':mod,'data-like-title':title,class:'likes-bar'});}
export function hearts({session,pending,service,modal,toast}) {
  const mounted=new Map();
  function mount(node) {
    const mod=node.dataset.likeMod,title=node.dataset.likeTitle;
    let rows=null,failed=false,busy=false,stop,panel,timer,version=0;
    const summary=el('span',{class:'like-summary'}),heart=btn('♡',async()=>{
      const me=session();
      if (!me?.ready) { modal(me?'Creator profile required':'Sign in to like this mod',el('p',{},'Likes are saved to your GitHub-linked account.'),el('a',{class:'button primary',href:'/account/'},'Open account'));return; }
      if (!rows || busy || !service()) return;
      busy=true;paint();
      try { await service().toggleLike(mod,!rows.includes(me.githubId)); }
      catch { toast('Like not saved. Check your connection and account access.'); }
      finally { busy=false;paint(); }
    },'heart');
    function list() {
      if (!panel?.isConnected) return;
      if (!rows) {panel.replaceChildren(el('p',{},failed?'Likes couldn’t load.':'Loading likes…'),btn('Retry',subscribe));return;}
      if (!rows.length) {panel.replaceChildren(el('p',{},'No likes yet.'));return;}
      const ul=el('ul',{class:'people'});panel.replaceChildren(ul);
      const me=session();
      for (const id of rows) ul.append(el('li',{},personCredit(id,me?.githubId===id ? me.handle : null)));
    }
    const show=btn('Likes',()=>{panel=el('div',{});modal('Likes',el('p',{},title),panel);list();},'likes-link');
    function paint() {
      const me=session(),pressed=Boolean(rows?.includes(me?.githubId)),v=++version;
      heart.textContent=pressed?'♥':'♡';heart.setAttribute('aria-pressed',String(pressed));
      heart.setAttribute('aria-label',(pressed?'Unlike ':'Like ')+title);heart.disabled=busy || pending() || Boolean(me?.ready&&!rows);
      summary.textContent=!rows ? failed?'Likes unavailable':'Loading likes…' : !rows.length ? 'No likes yet' : '';
      if (rows?.length) {
        const first=rows[0], n=rows.length-1, label=name=>{ if(v===version)summary.textContent='Liked by '+(name?'@'+name:'GitHub #'+first)+(n?' and '+n+(n===1?' other':' others'):''); };
        label(me?.githubId===first ? me.handle : null);void loginFor(first).then(name=>{if(name)label(name)});
      }
      list();
    }
    function subscribe() {
      clearTimeout(timer);stop?.();stop=null;failed=false;rows=null;
      if(service()?.watchLikes) {
        timer=setTimeout(()=>{if(!rows){failed=true;paint();}},8000);
        stop=service().watchLikes(mod,ids=>{clearTimeout(timer);rows=ids;failed=false;paint();},()=>{clearTimeout(timer);rows=null;failed=true;paint();});
      } else failed=true;
      paint();
    }
    node.replaceChildren(heart,summary,show);subscribe();
    return {paint,service:service(),dispose:()=>{++version;clearTimeout(timer);stop?.();}};
  }
  return () => {
    const nodes=new Set(document.querySelectorAll('[data-like-mod]'));
    for(const [node,binding] of mounted) if(!nodes.has(node)||binding.service!==service()) {binding.dispose();mounted.delete(node);}
    for(const node of nodes) {if(!mounted.has(node))mounted.set(node,mount(node));else mounted.get(node).paint();}
  };
}
