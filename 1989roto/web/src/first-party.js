// A community database row can never grant itself first-party download privileges.
// Older open tabs reject pack-only release tags inside mods. They can safely ignore standalone.
export function curatedFeed(rows) {
  const mods=[], standalone=[], preview=[];
  for (const row of rows) {
    if (row.download === null) preview.push(row);
    else if (typeof row.download === 'string' && row.download.includes('/releases/download/roto-mods-')) standalone.push(row);
    else mods.push(row); // Let trustedRows reject malformed/missing downloads, never silently drop them.
  }
  return {schema:1, mods, ...(standalone.length ? {standalone} : {}), preview};
}
export function trustedRows(feed, base='/') {
  const preview=feed?.preview??[], standalone=feed?.standalone??[];
  if(feed?.schema!==1||!Array.isArray(feed.mods)||!feed.mods.length||!Array.isArray(preview)||!Array.isArray(standalone)||feed.mods.length+standalone.length+preview.length>50)throw Error('Invalid curated catalogue');
  const rows=[...feed.mods,...standalone,...preview], ids=new Set(),slugs=new Set();
  return rows.map((row,i)=>{
    const {id,slug,title,version,category,badge,description,download,filename,github,usesAI,icon}=row;
    if(!/^buffer\.[a-z0-9-]{1,48}$/.test(id)||ids.has(id)||!/^([a-z0-9]+-)*[a-z0-9]+$/.test(slug)||slugs.has(slug)||slug==='community'||
       github!=='bufferclick'||typeof usesAI!=='boolean'||icon!==`art/${slug}.svg`||!['Visuals','Gameplay','Utilities','Other'].includes(category)||
       ![title,description,badge].every(x=>typeof x==='string'&&x.length>0&&x.length<=600)||!/^\d+\.\d+(\.\d+)?$/.test(version)||!/^[A-Za-z0-9-]+\.roto$/.test(filename))throw Error('Invalid curated mod');
    if(i>=feed.mods.length+standalone.length){if(download!==null)throw Error('A testing entry cannot advertise a download');}
    else if(i>=feed.mods.length){if(!/^https:\/\/github\.com\/bufferclick\/1989\/releases\/download\/roto-mods-\d{2}\.\d{1,3}\/[A-Za-z0-9-]{1,80}\.roto$/.test(download)||!download.endsWith('/'+filename))throw Error('Invalid standalone mod URL');}
    else if(!/^https:\/\/github\.com\/bufferclick\/1989\/releases\/download\/roto-compiler-\d+\.\d+\/[A-Za-z0-9-]+\.roto$/.test(download)||!download.endsWith('/'+filename))throw Error('Invalid first-party URL');
    ids.add(id);slugs.add(slug);return Object.freeze({id,slug,title,creator:github,github,version,category,badge,description,filename,download,icon:base+icon,usesAI,curated:true,publishedAt:rows.length-i});
  });
}
