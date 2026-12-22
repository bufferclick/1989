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

test('new handles are 4–15; legacy creators and logins remain readable', async () => {
  const {validHandle,signupHandle} = await import('../src/catalog.js');
  for (const s of ['aaaa','a_12','a'.repeat(15)]) assert.equal(signupHandle(s),true);
  for (const s of ['abc','a'.repeat(16),'1abc','a b c','@abcd','éabc','abcd!']) assert.equal(signupHandle(s),false);
  assert(validHandle('abc')); assert(validHandle('a'.repeat(24)));
});
