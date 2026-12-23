import assert from 'node:assert/strict';
import { readFile, stat } from 'node:fs/promises';
import { dirname, resolve, sep } from 'node:path';
export async function verifyRoot(dir, sitePullRequest) {
  const root=resolve(dir);
  for (const name of ['index.html','admin/index.html','mods/index.html','account/index.html']) {
    const p=resolve(root,name), html=await readFile(p,'utf8');
    assert.match(html,/<!doctype html>/i); assert.doesNotMatch(html,/\$(?:BASE|ROUTE|TITLE|APK|VERSION|HERO|CONTENT)\b/);
    assert(html.includes(`<p class="wrap site-revision">PR #${sitePullRequest}</p></footer>`), `Missing footer revision on ${name}`);
    assert.match(html,/src="(?:\.\.?\/)app\.js\?v=[a-f0-9]{16}"/);
    if(name==='index.html') assert.doesNotMatch(html,/art\/load-order\.svg|field-clock|href="[^"]+\.roto"|publisher\.html|admin\//i);
    for(const [,url] of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
      if(url.startsWith('https://')||url.startsWith('#'))continue;
      const ref=url.split(/[?#]/)[0], file=resolve(dirname(p),ref,...(ref.endsWith('/')?['index.html']:[]));
      assert(file.startsWith(root+sep) && (await stat(file)).isFile(),`Missing ${name}: ${ref}`);
    }
  }
  const app=await readFile(resolve(root,'app.js'),'utf8');
  for(const [,chunk] of app.matchAll(/(?:import\(|from\s*)"(\.\/assets\/[\w-]+\.js)"/g)) assert((await stat(resolve(root,chunk))).isFile());
}
