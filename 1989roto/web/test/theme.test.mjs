import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const read = path => readFile(new URL(path, import.meta.url), 'utf8');
test('theme chrome, illustration and browser theme-color use achromatic RGB', async () => {
  for (const path of ['../public/archive.css','../public/art/load-order.svg','../public/art/sigil.svg','../public/art/1989-transparent.svg','../page.html']) {
    const text = await read(path);
    for (const [,hex] of text.matchAll(/#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{4}|[0-9a-f]{3})\b/gi)) {
      const rgb = hex.length <= 4 ? [...hex].map(ch => ch + ch).join('') : hex;
      assert(rgb.slice(0,2) === rgb.slice(2,4) && rgb.slice(2,4) === rgb.slice(4,6), `${path}: #${hex}`);
    }
  }
});
