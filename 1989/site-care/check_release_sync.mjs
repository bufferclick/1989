// Exercise the served bundle against future release *fixtures*. No publishing, account,
// or network calls to production. Keep the test useful when the built baseline advances.
import assert from 'node:assert/strict';
import {pixelBrowser} from '../../1989roto/web/check/monochrome.mjs';

const origin = process.env.ROTO_TEST_ORIGIN || 'http://127.0.0.1:4182';
assert(['localhost', '127.0.0.1'].includes(new URL(origin).hostname));
const base = 'https://github.com/bufferclick/1989/releases/download/1989-player-v';
const api = 'https://api.github.com/repos/bufferclick/1989/';
const tag = v => `1989-player-v${v}`;
function successor(v) {
  assert.match(v, /^\d{2}\.[1-9]\d{0,2}$/);
  const [major, minor] = v.split('.').map(Number);
  return minor < 999 ? `${major}.${minor+1}` : `${major+1}.1`;
}

const browser = await pixelBrowser();
try {
  const staticPage = await browser.newPage({javaScriptEnabled:false});
  await staticPage.route('https://**/*', route => route.abort());
  await staticPage.goto(origin);
  const baseline = await staticPage.locator('[data-player-edition]').innerText();
  await staticPage.close();
  const stable = successor(baseline), preview = successor(stable);

  for (const complete of [true, false]) {
    const p = await browser.newPage();
    let hits = 0;
    await p.route('**/public-config.js', r => r.fulfill({
      contentType:'application/javascript', body:'window.ROTO_CONFIG={}'
    }));
    await p.route('https://**/*', r => {
      const u = r.request().url();
      if (u === api+'git/matching-refs/tags/1989-player-v') {
        hits++;
        return r.fulfill({json:[stable, baseline, preview].map(v => ({ref:`refs/tags/${tag(v)}`}))});
      }
      const version = [stable, preview].find(v => u === api+'releases/tags/'+tag(v));
      if (!version) return r.abort();
      const files = complete || version === preview ? ['1989.apk', 'latest.json'] : ['1989.apk'];
      const assets = files.map(name => ({name, state:'uploaded', size:3500, digest:'sha256:'+'1'.repeat(64),
        browser_download_url:`${base}${version}/${name}`}));
      return r.fulfill({json:{tag_name:tag(version), prerelease:version===preview, draft:false, assets}});
    });
    const expected = complete ? stable : baseline;
    await p.goto(origin);
    await p.locator('#entry-screen').waitFor({state:'hidden'});
    assert.equal(await p.locator('[data-player-edition]').textContent(), expected);
    await p.getByRole('link', {name:/1989 for Android/}).click();
    await p.locator('[data-player-apk]').waitFor();
    assert.equal(await p.locator('[data-player-edition]').textContent(), expected);
    assert.equal(await p.locator('[data-player-apk]').getAttribute('href'), `${base}${expected}/1989.apk`);
    assert.equal(await p.getByRole('link',{name:'Download text-only APK'}).getAttribute('href'),
      'https://github.com/bufferclick/1989/releases/download/1989-player-snapshot-26.22-d973b7d/1989.apk');
    await p.goBack();
    await p.getByRole('heading', {name:'1989 Mod Manager', exact:true}).waitFor();
    assert.equal(await p.locator('[data-player-edition]').textContent(), expected);
    assert.equal(hits, 1);
    await p.close();
  }
  console.log(`Baseline ${baseline}: the label and APK followed the complete ${stable} fixture. An incomplete release and a newer preview did not replace the stable offer.`);
} finally { await browser.close(); }
