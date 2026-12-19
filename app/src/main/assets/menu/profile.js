/* Persistent, local menu state. All prices are in half-coins so the capsule's
   0.5-coin transaction never depends on floating point rounding. */
(function (root) {
  'use strict';
  const SLOT = 'granny.legacy.mobile.profile.v1';
  const items = ['WeaponKey', 'CarKey', 'Screwdriver', 'ChainCutter', 'CuttingPliers'];
  const colors = ['Rainbow', 'Pink', 'Purple', 'Red', 'Yellow', 'Orange', 'Green', 'Blue', 'Gray', 'Brown'];
  const weights = [1, 6, 14, 18, 18, 22, 28, 36, 48, 67];
  const totalWeight = weights.reduce((a, b) => a + b, 0);
  const odds = weights.map((w) => (100 * w) / totalWeight);
  const prereq = { GrandpaShotgun: 'Grandpa', Hollow: 'Impossible' };
  const gate = {
    GrandpaSlider: 'Grandpa',
    Option_NewStuff: 'Extras',
    Option_NM: 'NightmareOption',
    Option_HolidayStuff: 'HolidayStuff',
    ChasesSlider: 'CC',
    Option_VarietyItems: 'CustomItemSpawns',
    VersionSlider: 'VersionControl',
    GrannyWP: 'GrannyWP',
    Option_EXTRAP: 'Extra Traps',
    Option_LavaMode: 'Lava Mode',
  };
  const defaults = {
    lang: 'EN',
    Option_Music: true,
    Option_Granny: true,
    Option_Spiders: false,
    Option_ExtraLocks: false,
    Option_Dark: false,
    Option_SmoothM: false,
    Option_NM: false,
    Option_Slendrina: false,
    Option_NewStuff: false,
    Option_VarietyItems: false,
    Option_EXTRAP: false,
    Option_LavaMode: false,
    Option_RandomSeed: true,
    DiffSlider: 1,
    VolumeSlider: 1,
    GrandpaSlider: 0,
    Option_HolidayStuff: 0,
    ChasesSlider: 0,
    VersionSlider: 8,
    GrannyWP: 0,
    PresetSlider: 0,
    seed: '0',
    Option_Flash: false,
    Option_Vsync: false,
    Option_Limping: true,
    Option_LightBulbs: false,
    Option_Glitches: false,
    Option_OcclusionCulling: true,
    Option_MotionBlur: false,
    Option_ChaseEffect: false,
    Option_AmbientOcc: false,
    QualitySlider: 3,
    FOVSlider: 1,
    OutlinesS: 0,
    SliderInteract: 0,
    colorblind: false,
    skip: false,
    screenMode: 1,
    resolution: 0,
    fps: 0,
    graphicsApi: 0,
    sensitivity: 1,
    postProcessing: true,
    filmGrain: true,
    pauseBlur: false,
    sharpening: false,
    fxaa: false,
  };
  const ranges = {
    DiffSlider: 5,
    VolumeSlider: 1,
    GrandpaSlider: 2,
    Option_HolidayStuff: 7,
    ChasesSlider: 3,
    VersionSlider: 8,
    GrannyWP: 2,
    PresetSlider: 6,
    QualitySlider: 3,
    FOVSlider: 7,
    OutlinesS: 10,
    SliderInteract: 1,
    screenMode: 3,
    resolution: 7,
    fps: 1000,
    graphicsApi: 2,
    sensitivity: 8,
  };
  const languages = ['EN', 'ES', 'PT', 'RU', 'ZH'];
  function checked(key, value) {
    if (key === 'lang') return languages.includes(value) ? value : defaults.lang;
    if (key === 'seed')
      return /^-?\d{1,10}$/.test(String(value)) && +value >= -2147483648 && +value <= 2147483647
        ? String(+value)
        : '0';
    if (typeof defaults[key] === 'boolean') return typeof value === 'boolean' ? value : defaults[key];
    if (!Number.isFinite(value)) return defaults[key];
    if (key === 'sensitivity') return Math.min(8, Math.max(0.1, Math.round(value * 1000) / 1000));
    const n = key === 'VolumeSlider' ? Math.round(value * 100) / 100 : Math.round(value);
    return Math.min(ranges[key], Math.max(0, n));
  }
  function indexed(rows) {
    return rows.reduce((arr, row) => {
      const path = row.parent < 0 ? row.name : arr[row.parent].path + '/' + row.name;
      arr.push(Object.assign({ path }, row));
      return arr;
    }, []);
  }
  function catalog(scene) {
    const shop = indexed(scene.Shop);
    return shop
      .filter((r) => /^Product-/.test(r.name))
      .map((r) => {
        const under = shop.filter((o) => o.path.startsWith(r.path + '/'));
        const id = r.name.slice(8);
        return {
          id,
          page: Number(/List_(\d+)/.exec(r.path)[1]),
          icon: r.sprite,
          units: 2 * Number(under.find((o) => o.name === 'CountCoins').text),
          label: under.find((o) => o.name.startsWith('Buyable_')).text,
          requires: prereq[id] || null,
        };
      });
  }
  function create(scene, storage) {
    const products = catalog(scene),
      ids = products.map((p) => p.id);
    let raw = {};
    try {
      raw = JSON.parse(storage.getItem(SLOT)) || {};
    } catch (_) {
      /* fresh profile */
    }
    const knownTrophies = scene.ProMenu.filter((r) => r.name === 'IconAc').map((r) => r.sprite);
    const profile = { version: 1, settings: {}, units: 0, owned: [], trophies: [], skins: {}, equipped: {} };
    const settings = profile.settings;
    for (const k of Object.keys(defaults)) settings[k] = checked(k, (raw.settings || {})[k] ?? defaults[k]);
    if (Number.isSafeInteger(raw.units) && raw.units >= 0) profile.units = raw.units;
    profile.owned = ids.filter((id) => Array.isArray(raw.owned) && raw.owned.includes(id));
    profile.trophies = knownTrophies.filter((id) => Array.isArray(raw.trophies) && raw.trophies.includes(id));
    function count(item, color) {
      return color === 'White' ? 1 : profile.skins[item + ':' + color] || 0;
    }
    for (const item of items) {
      for (const color of colors) {
        const key = item + ':' + color,
          n = (raw.skins || {})[key];
        if (Number.isSafeInteger(n) && n > 0) profile.skins[key] = n;
      }
      const eq = (raw.equipped || {})[item];
      profile.equipped[item] = colors.includes(eq) && count(item, eq) ? eq : 'White';
    }
    function save() {
      storage.setItem(SLOT, JSON.stringify(profile));
    }
    function has(id) {
      return profile.owned.includes(id);
    }
    function max(key) {
      if (key === 'DiffSlider') return has('Hollow') && has('Impossible') ? 5 : has('Impossible') ? 4 : 3;
      if (key === 'GrandpaSlider') return has('GrandpaShotgun') ? 2 : 1;
      return ranges[key];
    }
    settings.DiffSlider = Math.min(max('DiffSlider'), settings.DiffSlider);
    settings.GrandpaSlider = Math.min(max('GrandpaSlider'), settings.GrandpaSlider);
    function set(k, v) {
      if (!Object.prototype.hasOwnProperty.call(defaults, k)) return;
      settings[k] = checked(k, v);
      if (typeof defaults[k] === 'number') settings[k] = Math.min(max(k), settings[k]);
      save();
    }
    function purchase(id) {
      const p = products.find((v) => v.id === id);
      if (!p) return 'unknown';
      if (has(id)) return 'owned';
      if (p.requires && !has(p.requires)) return 'prerequisite';
      if (profile.units < p.units) return 'insufficient';
      profile.units -= p.units;
      profile.owned.push(id);
      save();
      return 'purchased';
    }
    function roll(random = Math.random) {
      if (profile.units < 1) return null;
      const item = items[Math.min(items.length - 1, Math.floor(random() * items.length))];
      let v = random() * totalWeight,
        i = 0;
      while (i < weights.length - 1 && v >= weights[i]) v -= weights[i++];
      const color = colors[i];
      profile.units--;
      profile.skins[item + ':' + color] = count(item, color) + 1;
      save();
      return { item, color };
    }
    function equip(item, color) {
      if (!items.includes(item) || !(colors.includes(color) || color === 'White') || !count(item, color))
        return false;
      profile.equipped[item] = color;
      save();
      return true;
    }
    return { profile, settings, products, has, max, set, purchase, roll, equip, count };
  }
  const api = { create, indexed, catalog, gate, items, colors, odds, languages, defaults, SLOT };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.LegacyProfile = api;
})(typeof window !== 'undefined' ? window : globalThis);
