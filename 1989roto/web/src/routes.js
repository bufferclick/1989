// Stable IDs, not mutable titles, identify community and private records. All navigation is a real link.
export const slotId=/^[-_A-Za-z0-9]{20}$/;
const owner=/^[-_A-Za-z0-9]{1,128}$/;
export const handle=/^[a-z0-9](?:[a-z0-9_-]{0,37}[a-z0-9])?$/i;
export function pathForMod(row){return row.curated ? `/mods/${row.slug}/` : `/mods/community/${row.id}/`;}
export const creatorPath=h=>`/creators/${h.toLowerCase()}/`;
export function dynamicRoute(path){
  const a=path.replace(/^\/|\/$/g,'').split('/');const is=(...s)=>s.every((v,i)=>a[i]===v);
  if(a.length===3&&is('mods','community')&&slotId.test(a[2]))return {kind:'community',id:a[2]};
  if(a.length===2&&is('announcements')&&slotId.test(a[1]))return {kind:'notice',id:a[1]};
  if(a.length===2&&is('members') && /^\d{1,40}$/.test(a[1])) return {kind:'member',id:a[1]};
  if(a.length===2&&is('creators')&&handle.test(a[1]))return {kind:'creator',login:a[1]};
  if(is('account','submissions')&&slotId.test(a[2])&&(a.length===3||a.length===4&&a[3]==='edit'))return {kind:a[3]?'edit':'submission',id:a[2]};
  if((is('admin','submissions')||is('moderation','submissions'))&&a.length===4&&owner.test(a[2])&&slotId.test(a[3]))return {kind:'review',uid:a[2],id:a[3]};
  return null;
}
