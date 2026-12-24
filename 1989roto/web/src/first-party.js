// A community database row can never grant itself first-party download privileges.
export function trustedRows(feed, base='/') {
  const preview=feed?.preview??[];
  if(feed?.schema!==1||!Array.isArray(feed.mods)||!feed.mods.length||!Array.isArray(preview)||feed.mods.length+preview.length>50)throw Error('Invalid curated catalogue');
  const rows=[...feed.mods,...preview], ids=new Set(),slugs=new Set();
  return rows.map((row,i)=>{
    const {id,slug,title,version,category,badge,description,download,filename,github,usesAI,icon}=row;
    if(!/^buffer\.[a-z0-9-]{1,48}$/.test(id)||ids.has(id)||!/^([a-z0-9]+-)*[a-z0-9]+$/.test(slug)||slugs.has(slug)||slug==='community'||
       github!=='bufferclick'||typeof usesAI!=='boolean'||icon!==`art/${slug}.svg`||!['Visuals','Gameplay','Utilities','Other'].includes(category)||
       ![title,description,badge].every(x=>typeof x==='string'&&x.length>0&&x.length<=600)||!/^\d+\.\d+(\.\d+)?$/.test(version)||!/^[A-Za-z0-9-]+\.roto$/.test(filename))throw Error('Invalid curated mod');
    if(i>=feed.mods.length){if(download!==null)throw Error('A testing entry cannot advertise a download');}
    else if(!/^https:\/\/github\.com\/bufferclick\/1989\/releases\/download\/roto-compiler-\d+\.\d+\/[A-Za-z0-9-]+\.roto$/.test(download)||!download.endsWith('/'+filename))throw Error('Invalid first-party URL');
    ids.add(id);slugs.add(slug);return Object.freeze({id,slug,title,creator:github,github,version,category,badge,description,filename,download,icon:base+icon,usesAI,showAIBadge:row.showAIBadge!==false,curated:true,publishedAt:rows.length-i});
  });
}
