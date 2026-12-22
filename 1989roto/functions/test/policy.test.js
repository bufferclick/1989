import test from "node:test";
import assert from "node:assert/strict";
import {
  fields,
  download,
  github,
  handleFromEmail,
  draft,
  review,
} from "../policy.js";
const a = { uid: "one", name: "creator" },
  d = fields({
    title: "Clock",
    description: "Time display",
    github: "https://github.com/bufferclick",
    download: "https://karnlinks.pages.dev/clock",
    thumbnail: "https://images.example.org/t.png",
    category: "Utilities",
  });
test("download and GitHub hosts are exact", () => {
  for (const url of [
    "http://karnlinks.pages.dev/a",
    "https://karnlinks.pages.dev.evil.test/a",
    "https://karnlinks.pages.dev@evil.test/a",
    "https://other.test/https://karnlinks.pages.dev/a",
  ])
    assert.throws(() => download(url));
  assert.throws(() => github("https://github.com/user/repo"));
  assert.equal(handleFromEmail("buf@users.1989.invalid"), "buf");
  assert.equal(handleFromEmail("buffer@example.com"), null);
});
test("draft, review, owner edits and stale moderation are isolated", () => {
  let v = draft(null, false, 0, a, d, 1);
  assert.equal(v.live, undefined);
  assert.equal(review(v, 9, true, "", 2), undefined);
  v = review(v, 1, true, "", 2);
  assert.equal(v.live.title, "Clock");
  assert.equal(draft(v, true, 1, { uid: "two", name: "x" }, d, 3), undefined);
  v = draft(v, true, 1, a, { ...d, title: "New" }, 3);
  assert.equal(v.live.title, "Clock");
  assert.equal(v.status, "pending");
  v = review(v, 2, false, "Revise", 4);
  assert.equal(v.live.title, "Clock");
  assert.equal(v.status, "rejected");
});

test('registration hook rejects reserved and out-of-policy names without locking out old sign-ins', async () => {
  const {canRegister} = await import('../policy.js');
  for (const s of ['bbbb','a'.repeat(15)]) assert(canRegister(s));
  for (const s of ['buf','buffer','a'.repeat(16),'@abc','a.bcd',null]) assert(!canRegister(s));
  assert.equal(handleFromEmail('abc@users.1989.invalid'),'abc');
});
