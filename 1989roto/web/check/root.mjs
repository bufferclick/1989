import {catalogue} from '../src/downloads.js';
import assert from 'node:assert/strict';import {readFile,stat} from 'node:fs/promises';import {dirname,resolve,sep} from 'node:path';
export const routes=['','downloads','downloads/android','downloads/windows','downloads/compiler','guide','guide/install','guide/authoring','guide/format','guide/testing','guide/publishing','guide/ai','guide/mobile-signing','mods',...catalogue.map(m=>'mods/'+m.slug),'creators/bufferclick','announcements','account','account/submissions','submit','admin','moderation','moderation/submissions','admin/announcements/new','read'];
export async function verifyRoot(dir,revision){const root=resolve(dir);
 for(const name of [...routes.map(v=>(v?v+'/':'')+'index.html'),'404.html']){const p=resolve(root,name),html=await readFile(p,'utf8');assert.match(html,/<!doctype html>/i);assert.doesNotMatch(html,/\$(?:BASE|ROUTE|TITLE|APK|VERSION|HERO|CONTENT|BUNDLE|STYLE|CANONICAL)\b/);assert(html.includes(`PR #${revision}</p></footer>`));assert.match(html,/app\.js\?v=[a-f0-9]{16}/);
  assert.equal(html.split('id="site-theme"').length,2,name+' needs one header theme control');
  for(const [,url] of html.matchAll(/(?:src|href)="([^"]+)"/g)){if(url.startsWith('https://'))continue;if(url.includes('#')){assert.match(url,/^\/guide\/#(?:book-contents|ch-[a-z0-9-]+)$/);const anchor=url.split('#')[1];assert((await readFile(resolve(root,'guide/index.html'),'utf8')).includes('id="'+anchor+'"'),url);}
  const ref=url.split(/[?#]/)[0];const file=resolve(ref.startsWith('/')?root:dirname(p),ref.replace(/^\//,''),...(ref.endsWith('/')?['index.html']:[]));assert(file.startsWith(root+sep)&&(await stat(file)).isFile(),name+' → '+ref);}
 }const app=await readFile(resolve(root,'app.js'),'utf8');for(const [,chunk] of app.matchAll(/(?:import\(|from\s*)"(\.\/assets\/[\w-]+\.js)"/g))assert((await stat(resolve(root,chunk))).isFile());
}
