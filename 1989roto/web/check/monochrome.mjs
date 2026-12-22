import assert from 'node:assert/strict';
import {chromium} from 'playwright-core';
// Keep both pixel tests on the same display profile and font rasterizer. LCD
// subpixel text is monitor-dependent and isn't part of the site's palette.
export const pixelBrowser = () => chromium.launch({headless:true,executablePath:process.env.CHROME_BIN,args:['--disable-lcd-text','--force-color-profile=srgb']});

// Check the rendered browser frame, including artwork, focus rings and native form
// controls. Browser fixtures block remote images; creators' own artwork is not UI chrome.
export async function checkFrame(page, label) {
  const png = await page.screenshot({fullPage: true, animations: 'disabled', caret: 'hide'});
  const counts = await page.evaluate(async encoded => {
    const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
    const image = await createImageBitmap(new Blob([bytes], {type: 'image/png'}));
    const ctx = new OffscreenCanvas(image.width, image.height).getContext('2d');
    ctx.drawImage(image, 0, 0);
    const {data} = ctx.getImageData(0, 0, image.width, image.height);
    image.close();
    let colored = 0, light = 0, dark = 0; const samples = [];
    for (let i = 0; i < data.length; i += 4) {
      const lo = Math.min(data[i], data[i+1], data[i+2]);
      const hi = Math.max(data[i], data[i+1], data[i+2]);
      if (hi - lo > 2) { colored++; if (samples.length < 4) samples.push({x:(i/4)%ctx.canvas.width,y:Math.floor((i/4)/ctx.canvas.width),rgb:[...data.slice(i,i+3)]}); }
      if (lo >= 245) light++;
      if (hi <= 32) dark++;
    }
    return {colored, light, dark, samples, total: data.length / 4};
  }, png.toString('base64'));
  assert.equal(counts.colored, 0, `${label}: chromatic pixels in ${JSON.stringify(counts)}`);
  assert(Math.min(counts.light, counts.dark) > counts.total * .01, `${label}: frame is missing its light or dark surface`);
  return png;
}
