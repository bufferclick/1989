// Re-render first-party site artwork, never download an avatar from a mod URL.
// npm ci --prefix 1989roto/web; CHROME_BIN=/path/to/chrome node this-file
import {readFile,writeFile} from 'node:fs/promises';
import {catalogue} from '../../../1989roto/web/src/downloads.js';
import {pixelBrowser} from '../../../1989roto/web/check/monochrome.mjs';
const browser=await pixelBrowser();
try {
  const page=await browser.newPage();
  for (const mod of catalogue) {
    const svg=await readFile(new URL('../../../1989roto/web/public/'+mod.icon,import.meta.url));
    const png=await page.evaluate(async data=>{
      const img=new Image();img.src='data:image/svg+xml;base64,'+data;await img.decode();
      const canvas=document.createElement('canvas');canvas.width=canvas.height=128;
      canvas.getContext('2d').drawImage(img,0,0,128,128);return canvas.toDataURL('image/png').split(',')[1];
    },svg.toString('base64'));
    const name='mod_'+mod.slug.replaceAll('-','_')+'.png';
    await writeFile(new URL('../app/src/main/res/drawable-nodpi/'+name,import.meta.url),Buffer.from(png,'base64'));
  }
} finally {await browser.close();}
