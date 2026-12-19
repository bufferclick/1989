const test = require('node:test'),
  assert = require('node:assert/strict'),
  fs = require('node:fs'),
  path = require('node:path');
const menu = path.resolve(__dirname, '../app/src/main/assets/menu');
const scene = require(menu + '/scene.json'),
  M = require(menu + '/profile.js');
function disk(value) {
  return { getItem: () => value, setItem: (_, v) => (value = v) };
}

test('PC v1.0.3 menu inventory and all referenced sprite payloads', () => {
  const products = M.catalog(scene);
  assert.deepEqual(
    [1, 2, 3, 4, 5].map((n) => products.filter((p) => p.page === n).length),
    [3, 3, 3, 3, 1],
  );
  assert.equal(products.find((p) => p.id === 'CustomItemSpawns').units, 30);
  const badges = scene.ProMenu.filter((r) => r.name === 'IconAc').map((r) => r.sprite);
  assert.equal(new Set(badges).size, 34);
  assert.ok(badges.includes('Ach_Final'));
  for (const r of Object.values(scene).flat()) {
    assert.ok(r.rect.every(Number.isFinite));
    if (r.sprite) assert.ok(fs.existsSync(menu + '/pc/' + r.sprite + '.webp'), r.sprite);
  }
});
test('fresh profile does not invent currency, unlocks, skins, times or trophies', () => {
  const m = M.create(scene, disk('bad json'));
  assert.deepEqual(m.profile.trophies, []);
  assert.equal(m.purchase('Grandpa'), 'insufficient');
  assert.equal(m.roll(), null);
  assert.equal(m.profile.units, 0);
  assert.equal(m.max('DiffSlider'), 3);
});
test('earnings-backed purchases enforce prices, prerequisites and idempotence across relaunches', () => {
  const d = disk(JSON.stringify({ units: 65 }));
  let m = M.create(scene, d);
  assert.equal(m.purchase('Hollow'), 'prerequisite');
  assert.equal(m.purchase('GrandpaShotgun'), 'prerequisite');
  assert.equal(m.profile.units, 65);
  assert.equal(m.purchase('Impossible'), 'purchased');
  assert.equal(m.max('DiffSlider'), 4);
  assert.equal(m.purchase('Hollow'), 'purchased');
  assert.equal(m.purchase('Hollow'), 'owned');
  m = M.create(scene, d);
  assert.equal(m.max('DiffSlider'), 5);
  assert.equal(m.profile.units, 5);
  assert.equal(m.purchase('Extras'), 'insufficient');
});
test('capsule costs exactly half a coin; unowned skins cannot be equipped', () => {
  const d = disk('{"units":2}');
  let m = M.create(scene, d);
  assert.equal(m.equip('CarKey', 'Brown'), false);
  assert.deepEqual(
    m.roll(() => 0),
    { item: 'WeaponKey', color: 'Rainbow' },
  );
  assert.equal(m.profile.units, 1);
  assert.ok(m.equip('WeaponKey', 'Rainbow'));
  m = M.create(scene, d);
  assert.equal(m.profile.equipped.WeaponKey, 'Rainbow');
  assert.equal(m.count('WeaponKey', 'Rainbow'), 1);
  m.roll(() => 0);
  assert.equal(m.count('WeaponKey', 'Rainbow'), 2);
  assert.equal(m.roll(), null);
  assert.ok(m.equip('WeaponKey', 'White'));
  assert.deepEqual(
    M.odds.map((v) => v.toFixed(1)),
    ['0.4', '2.3', '5.4', '7.0', '7.0', '8.5', '10.9', '14.0', '18.6', '26.0'],
  );
});
test('stored settings are bounded, persisted, and do not unlock purchased difficulty levels', () => {
  const d = disk('{"settings":{"DiffSlider":400,"seed":"oops","lang":"?","VolumeSlider":42}}');
  let m = M.create(scene, d);
  assert.equal(m.settings.DiffSlider, 3);
  assert.equal(m.settings.lang, 'EN');
  assert.equal(m.settings.VolumeSlider, 1);
  assert.equal(m.settings.seed, '0');
  m.set('VolumeSlider', 0.41);
  m.set('lang', 'ZH');
  m.set('Option_Music', false);
  m.set('DiffSlider', 5);
  m.set('seed', '-313');
  m = M.create(scene, d);
  assert.equal(m.settings.VolumeSlider, 0.41);
  assert.equal(m.settings.lang, 'ZH');
  assert.equal(m.settings.Option_Music, false);
  assert.equal(m.settings.DiffSlider, 3);
  assert.equal(m.settings.seed, '-313');
});
