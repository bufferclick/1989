import test from "node:test";
import assert from "node:assert/strict";
import {
  catalogRows,
  filterRows,
  allowedDownload,
  imageURL,
} from "../src/catalog.js";
const a = {
  creator: "crea",
  title: "Field Notes",
  github: "bufferclick",
  description: "Text resource",
  category: "Utilities",
  publishedAt: 1,
  download: "https://karnlinks.pages.dev/field",
};
test("only records with supported download origins and valid display fields become cards", () => {
  const key = "-".repeat(20);
  assert.equal(catalogRows({ [key]: a }).length, 1);
  for (const url of [
    "https://karnlinks.pages.dev.bad.test/a",
    "http://karnlinks.pages.dev/a",
    "https://karnlinks.pages.dev@bad.test/a",
    "javascript:void(0)",
  ]) {
    assert.equal(allowedDownload(url), false);
    assert.equal(catalogRows({ [key]: { ...a, download: url } }).length, 0);
  }
  assert.equal(imageURL("data:text/html,not-an-image"), "");
});
test("query, category and sort compose without mutating the catalogue", () => {
  const b = { ...a, title: "Aardvark", category: "Other", publishedAt: 2 };
  const rows = [a, b];
  assert.deepEqual(filterRows(rows, { query: "CREA", sort: "title" }), [b, a]);
  assert.deepEqual(
    filterRows(rows, { category: "Utilities", query: "field" }),
    [a],
  );
  assert.deepEqual(rows, [a, b]);
});

test('catalogue accepts GitHub credits outside the old registration limits and historical credits', async () => {
  const {validGitHub} = await import('../src/catalog.js');
  for (const s of ['a','2cool','New-Name','a'.repeat(39),'alice_enterprise']) {
    assert(validGitHub(s)); assert.equal(catalogRows({['-'.repeat(20)]:{...a,creator:s,github:s}}).length,1);
  }
  for (const s of ['-bad','bad-','a'.repeat(40),'https://github.com/other','@abc',null]) assert(!validGitHub(s));
  assert.equal(catalogRows({['-'.repeat(20)]:{...a,creator:'old_'}}).length,1);
});
