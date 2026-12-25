import {dynamicRoute} from './routes.js';
// Keep the verified session and public data alive between ordinary links. Read *only*
// generated HTML routes; never treat downloads, user-supplied URLs or error pages as views.
export function navigation(paths, prepare, display){
  let visit=0, displayedPath=location.pathname;const allowed=new Set(paths);
  async function go(url,pop=false){
    const id=++visit, dynamic=dynamicRoute(url.pathname),reader=dynamic&&!allowed.has(url.pathname);
    const source=reader?'/read/':url.pathname;
    if(!allowed.has(source))return false;
    try{
      const [res]=await Promise.all([fetch(source,{credentials:'omit',redirect:'error',cache:'no-cache',signal:AbortSignal.timeout(8000)}),prepare(url.pathname)]);
      if(!res.ok||!res.headers.get('content-type')?.includes('text/html'))throw Error();
      const doc=new DOMParser().parseFromString(await res.text(),'text/html');
      if(doc.documentElement.dataset.edition!==document.documentElement.dataset.edition||!doc.querySelector('.hero')||!doc.querySelector('main#content'))throw Error();
      if(id!==visit)return true;
      if(!pop){history.replaceState({...history.state,top:scrollY},'');history.pushState({roto:true,top:0},'',url);}
      displayedPath=url.pathname;await display(doc);if(id===visit){document.querySelector('main').focus({preventScroll:true});window.scrollTo(0,pop?(history.state?.top||0):0);}
    }catch{if(id===visit){if(reader)location.assign('/read/?page='+encodeURIComponent(url.pathname));else if(pop)location.reload();else location.assign(url);}}
    return true;
  }
  history.replaceState({...history.state,roto:true},'');
  document.addEventListener('click',e=>{
    if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
    const a=e.target.closest?.('a[href]');if(!a||a.target||a.hasAttribute('download'))return;
    const u=new URL(a.href);if(u.origin!==location.origin||u.search||u.hash||!(allowed.has(u.pathname)||dynamicRoute(u.pathname)))return;
    e.preventDefault();void go(u);
  });
  window.addEventListener('popstate',()=>{
    // Native chapter anchors have no router state. A same-document history move
    // belongs to hashchange, not a second fetch/remount of the whole handbook.
    if (location.pathname === displayedPath && displayedPath === '/guide/') { ++visit; return; }
    if (history.state?.roto || location.pathname === '/guide/') void go(new URL(location.href),true);
    else location.reload();
  });
  return path=>go(new URL(path,location.origin));
}
