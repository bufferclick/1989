// A community database row can never grant itself first-party download privileges.
export function trustedRows(feed,base) {
  if(feed?.schema!==1||!Array.isArray(feed.mods)||!feed.mods.length||feed.mods.length>50)throw Error('Invalid curated catalogue');
  const ids=new Set();return feed.mods.map((row,i)=>{
    const {id,title,version,category,badge,description,download,filename}=row;
    if(!/^buffer\.[a-z0-9-]{1,48}$/.test(id)||ids.has(id)||!['Visuals','Gameplay','Utilities','Other'].includes(category)||
       ![title,description,badge].every(x=>typeof x==='string'&&x.length>0&&x.length<=600)||!/^\d+\.\d+(\.\d+)?$/.test(version)||!/^[A-Za-z0-9-]+\.roto$/.test(filename))throw Error('Invalid curated mod');
    ids.add(id);const local=download==='downloads/Legacy-Granny.roto';
    if(!local&&!/^https:\/\/github\.com\/bufferclick\/1989\/releases\/download\/roto-compiler-\d+\.\d+\/[A-Za-z0-9-]+\.roto$/.test(download)||!download.endsWith('/'+filename))throw Error('Invalid first-party URL');
    return Object.freeze({id,title,creator:'Buffer',github:'bufferclick',version,category,badge,description,filename,download:local?base+download:download,publishedAt:feed.mods.length-i});
  });
}
