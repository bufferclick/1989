const test = require('node:test'),
  assert = require('node:assert/strict');
const { phone } = require('./browser.cjs');
const M = require('../app/src/main/assets/menu/profile.js');
const btn = (p, label) => p.getByRole('button', { name: label, exact: true });
const tap = (p, label) => btn(p, label).tap({ timeout: 4000 });
const check = (p, label) => p.getByRole('checkbox', { name: label, exact: true });
const title = (p) => p.locator('#screenName').textContent();

test('touch navigation, PC options, visual settings, localization, final gameplay guard', async () => {
  const h = await phone(800, 360),
    p = h.page,
    errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  try {
    await h.launch();
    assert.equal(await p.getByText("Buffer's Mobile Rust Port", { exact: true }).first().isVisible(), true);
    await tap(p, 'Play');
    assert.equal(await title(p), 'Options');
    assert.equal(await check(p, 'Music').getAttribute('aria-checked'), 'true');
    await check(p, 'Music').tap();
    const diff = p.getByRole('slider', { name: 'Difficulty', exact: true });
    await diff.focus();
    await diff.press('End');
    assert.ok((await p.locator('#paint').textContent()).includes('Difficulty: Extreme'));
    await tap(p, 'Visuals');
    await check(p, 'Colorblind').tap();
    await p.getByRole('button', { name: /NEXT/i }).tap();
    assert.ok(await p.getByLabel('FPS Cap', { exact: true }).isVisible());
    await p.getByLabel('FPS Cap', { exact: true }).selectOption({ label: '60' });
    await tap(p, 'Apply & Save');
    await tap(p, 'Back');
    await tap(p, 'Continue');
    assert.equal(await title(p), 'Game Tips');
    await tap(p, 'Continue');
    assert.equal(await p.locator('#dialogTitle').textContent(), 'Coming soon');
    await p.keyboard.press('Escape');
    assert.equal(await title(p), 'Game Tips');
    await h.launch();
    await tap(p, 'Play');
    assert.equal(await check(p, 'Music').getAttribute('aria-checked'), 'false');
    assert.equal(await p.getByRole('slider', { name: 'Difficulty', exact: true }).inputValue(), '3');
    await p.keyboard.press('Escape');
    await tap(p, 'Language: English');
    await tap(p, 'Español');
    assert.equal(await p.locator('html').getAttribute('lang'), 'es');
    await tap(p, 'Jugar');
    assert.equal(await title(p), 'Opciones');
    assert.deepEqual(errors, []);
  } finally {
    await h.close();
  }
});
test('all shop and achievement pages, real balance feedback, inventory and Back', async () => {
  const h = await phone(),
    p = h.page;
  try {
    await h.launch();
    await tap(p, 'Shop');
    await tap(p, 'Buy Grandpa Option');
    assert.match(await p.locator('#notice').innerText(), /Not enough coins/i);
    for (let i = 2; i <= 5; i++) {
      await tap(p, 'Next page');
      assert.ok((await p.locator('#paint').textContent()).includes(i + ' / 5'));
    }
    assert.ok(await btn(p, 'Buy Lava Mode').isVisible());
    await tap(p, 'Toy Capsule');
    await tap(p, 'Insert Coin');
    assert.match(await p.locator('#notice').innerText(), /Not enough coins/i);
    await tap(p, 'Inventory');
    await tap(p, 'Weapon Key');
    assert.ok(await p.getByRole('button', { name: 'Rainbow · 0' }).isDisabled());
    await p.keyboard.press('Escape');
    await tap(p, 'Back');
    await tap(p, 'Back');
    await tap(p, 'Back');
    await tap(p, 'Achievements');
    for (let i = 2; i <= 4; i++) await tap(p, 'Next page');
    await p.getByRole('button', { name: /^Truly a Legacy:/ }).tap();
    assert.equal(await p.locator('#dialogTitle').textContent(), 'Truly a Legacy');
    await p.keyboard.press('Escape');
    await tap(p, 'Back');
    await tap(p, 'Quit');
    await tap(p, 'Cancel');
    assert.equal(await title(p), 'Granny: Legacy');
  } finally {
    await h.close();
  }
});
test('purchases reveal the linked Play settings and survive restart', async () => {
  const h = await phone(),
    p = h.page;
  try {
    await h.launch();
    await p.evaluate((k) => localStorage.setItem(k, '{"units":60}'), M.SLOT);
    await h.launch();
    await tap(p, 'Shop');
    await tap(p, 'Buy Grandpa Option');
    await tap(p, "Buy Grandpa's Shotgun Option");
    await tap(p, 'Back');
    await tap(p, 'Play');
    assert.equal(await p.getByRole('slider', { name: 'Grandpa', exact: true }).getAttribute('max'), '2');
    await h.launch();
    assert.equal(await p.evaluate((k) => JSON.parse(localStorage.getItem(k)).units, M.SLOT), 40);
  } finally {
    await h.close();
  }
});
test('leaderboard reads the public API, displays run details and handles unavailable service', async () => {
  const h = await phone(),
    p = h.page;
  let fail = false;
  try {
    await p.route('https://www.speedrun.com/api/v1/**', async (route) => {
      if (fail) return route.abort();
      const url = route.request().url();
      const data = url.endsWith('categories')
        ? [{ id: 'test', name: 'Example category', type: 'per-game' }]
        : url.endsWith('variables')
          ? []
          : {
              players: { data: [] },
              runs: [
                {
                  place: 1,
                  run: {
                    times: { primary_t: 61.5 },
                    players: [{ name: 'Test guest' }],
                    weblink: 'https://www.speedrun.com/run/test',
                    videos: { links: [] },
                  },
                },
              ],
            };
      return route.fulfill({ json: { data } });
    });
    await h.launch();
    await tap(p, 'Speedrun.com leaderboard');
    await tap(p, 'Watch');
    assert.ok(await p.getByText('No video was submitted.').isVisible());
    await tap(p, 'Back');
    fail = true;
    await tap(p, 'Refresh');
    await p.getByText('Could not connect to Speedrun.com. Try Refresh.').waitFor();
    await tap(p, 'Close');
    await tap(p, 'Game Jolt');
    assert.equal(
      await p.getByRole('link', { name: 'Sign In' }).getAttribute('href'),
      'https://gamejolt.com/login',
    );
  } finally {
    await h.close();
  }
});
