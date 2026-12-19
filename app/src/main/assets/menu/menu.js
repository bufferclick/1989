/* Touch controllers for the PC scene. Names here are the names in level0;
   layout, iconography, catalogue prices and trophy descriptions come from scene.json. */
(async function () {
  'use strict';
  const $ = (s) => document.querySelector(s),
    D = window.Draw,
    M = window.LegacyProfile;
  const source = await fetch('scene.json').then((r) => r.json());
  const state = M.create(source, localStorage),
    { profile, settings: s } = state;
  const panels = Object.fromEntries(Object.entries(source).map(([k, rows]) => [k, M.indexed(rows)]));
  const flags = { EN: 'united-kingdom', ES: 'spain', PT: 'brazil', RU: 'russia', ZH: 'china' };
  const langNames = { EN: 'English', ES: 'Español', PT: 'Português', RU: 'Русский', ZH: '中文' };
  const langs = await Promise.all(
    ['ES', 'PT', 'RU', 'ZH'].map(async (code) => {
      const t = await fetch('pc/' + code + '.txt').then((r) => r.text());
      const map = new Map(
        t
          .trim()
          .split(/\r?\n/)
          .map((line) => {
            const [k, v] = line.split('\t');
            return [k.toLowerCase(), v];
          }),
      );
      map.set('coming soon', { ES: 'Próximamente', PT: 'Em breve', RU: 'Скоро', ZH: '即将推出' }[code]);
      const words = [...map.keys()]
        .sort((a, b) => b.length - a.length)
        .map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
      return [code, { map, re: new RegExp('\\b(?:' + words.join('|') + ')(?=\\W|$)', 'gi') }];
    }),
  );
  const dict = Object.fromEntries(langs);
  function tr(str) {
    str = String(str);
    const d = dict[s.lang];
    if (!d) return str;
    const direct = d.map.get(str.trim().toLowerCase());
    if (direct) return /^[A-Z][A-Z ]+$/.test(str) ? direct.toUpperCase() : direct;
    return str.replace(d.re, (m) => d.map.get(m.toLowerCase()) || m);
  }
  const diffs = ['Easy', 'Normal', 'Hard', 'Extreme', 'Impossible', 'Hollow'];
  const hues = {
    White: '#ffffff',
    Pink: '#ff83b2',
    Purple: '#9f54ff',
    Red: '#ee5050',
    Yellow: '#ffe24d',
    Orange: '#ffa545',
    Green: '#6ec452',
    Blue: '#458fed',
    Gray: '#979797',
    Brown: '#935d3d',
    Rainbow: '#e78fc9',
  };
  const itemNames = {
    WeaponKey: 'Weapon Key',
    CarKey: 'Car Key',
    Screwdriver: 'Screwdriver',
    ChainCutter: 'Chain Cutter',
    CuttingPliers: 'Cutting Pliers',
  };
  const outlines = [
    'off',
    'white',
    'black',
    'red',
    'green',
    'blue',
    'yellow',
    'orange',
    'cyan',
    'lime',
    'magenta',
  ];
  let panel = 'FirstPart',
    shopMode = 'ShopMain',
    shopPage = 1,
    achPage = 1,
    flagOpen = false,
    reward = null,
    busy = false;
  let active = true,
    boardTicket = 0,
    ntimer,
    modalBack = null,
    lastFocus = null;
  const music = new Audio(),
    ambient = new Audio(),
    idle = $('#idle');
  music.loop = true;
  music.preload = 'auto';
  ambient.loop = true;
  const effects = Object.fromEntries(
    ['ButtonClick', 'Purchase', 'InsertCoin1', 'LandBall'].map((n) => [n, new Audio('pc/' + n + '.mp3')]),
  );
  function sound(n = 'ButtonClick') {
    if (!active) return;
    const a = effects[n];
    a.volume = s.VolumeSlider * 0.7;
    a.currentTime = 0;
    a.play().catch(() => {});
  }
  function soundscape() {
    const tune =
      state.has('HolidayStuff') && s.Option_HolidayStuff === 1
        ? 'Menu_Christmas'
        : state.has('HolidayStuff') && s.Option_HolidayStuff === 2
          ? 'Halloween_MenuMusic'
          : 'MainMenu';
    if (music.dataset.track !== tune) {
      music.dataset.track = tune;
      music.src = 'pc/' + tune + '.mp3';
    }
    music.volume = s.VolumeSlider * 0.35;
    const noise = panel === 'LoadItUpPart' ? 'OutsideBGsound' : 'BackgroundNoice1';
    if (ambient.dataset.track !== noise) {
      ambient.dataset.track = noise;
      ambient.src = 'pc/' + noise + '.mp3';
    }
    ambient.volume = s.VolumeSlider * 0.12;
    if (active) ambient.play().catch(() => {});
    else ambient.pause();
    if (active && s.Option_Music) music.play().catch(() => {});
    else music.pause();
    if (active && panel === 'FirstPart' && idle.getAttribute('src')) idle.play().catch(() => {});
    else idle.pause();
  }
  window.menuActive = (v) => {
    active = !!v && !document.hidden;
    soundscape();
    if (!active) Object.values(effects).forEach((a) => a.pause());
  };
  document.addEventListener('visibilitychange', () => window.menuActive(!document.hidden));
  function notice(msg) {
    clearTimeout(ntimer);
    $('#notice').textContent = tr(msg);
    ntimer = setTimeout(() => ($('#notice').textContent = ''), 2400);
  }
  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function action(where, label, fn) {
    const b = el('button', tr(label));
    b.onclick = () => {
      sound();
      fn();
    };
    where.append(b);
    return b;
  }
  function link(where, label, url) {
    let u;
    try {
      u = new URL(url);
    } catch (_) {
      return;
    }
    if (u.protocol !== 'https:') return;
    const a = el('a', tr(label));
    a.href = u.href;
    where.append(a);
    return a;
  }
  function modal(title, { wide = false, back = closeModal } = {}) {
    if ($('#dialogLayer').hidden) lastFocus = document.activeElement;
    flagOpen = false;
    modalBack = back;
    const layer = $('#dialogLayer'),
      content = $('#dialogContent');
    content.textContent = '';
    layer.hidden = false;
    $('#viewport').setAttribute('inert', '');
    $('#dialog').className = wide ? 'wide' : '';
    $('#dialog').scrollTop = 0;
    const h = el('h1', tr(title));
    h.id = 'dialogTitle';
    h.tabIndex = -1;
    content.append(h);
    h.focus();
    return content;
  }
  function closeModal() {
    boardTicket++;
    $('#dialogLayer').hidden = true;
    $('#viewport').removeAttribute('inert');
    modalBack = null;
    if (lastFocus?.isConnected) lastFocus.focus({ preventScroll: true });
  }
  function buttons(c) {
    const a = el('div', null, 'actions');
    c.append(a);
    return a;
  }
  function message(title, body, icon) {
    const c = modal(title);
    if (icon) {
      const img = el('img');
      img.className = 'icon';
      img.alt = '';
      img.src = 'pc/' + icon + '.webp';
      c.append(img);
    }
    if (body) c.append(el('p', tr(body)));
    action(buttons(c), 'Back', closeModal);
  }
  function go(next, mode) {
    panel = next;
    flagOpen = false;
    if (mode) shopMode = mode;
    reward = null;
    render();
    soundscape();
  }
  function back() {
    if (!$('#dialogLayer').hidden) {
      (modalBack || closeModal)();
      return;
    }
    if (flagOpen) {
      flagOpen = false;
      render();
      return;
    }
    if (panel === 'FirstPart') {
      quit();
      return;
    }
    if (panel === 'Advanced') {
      graphicsDraft = null;
      go('PartVisuals');
      return;
    }
    if (panel === 'PartVisuals' || panel === 'LoadItUpPart') {
      go('SecondPart');
      return;
    }
    if (panel === 'Shop' && shopMode !== 'ShopMain') {
      go('Shop', shopMode === 'InventorySkins' ? 'ShopItemSkins' : 'ShopMain');
      return;
    }
    go('FirstPart');
  }
  window.menuBack = back;
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      back();
    }
  });
  $('#dialogLayer').addEventListener('click', (e) => {
    if (e.target === $('#dialogLayer')) back();
  });
  function quit() {
    const c = modal('Are you sure you want to quit?');
    const a = buttons(c);
    action(a, 'Cancel', closeModal);
    action(a, 'Quit', () => {
      if (location.hostname === 'appassets.androidplatform.net') location.href = '/quit';
      else {
        closeModal();
        go('FirstPart');
      }
    });
  }
  const prodId = (path) => {
    const m = /\/Product-([^/]+)/.exec(path);
    return m && m[1];
  };
  const inventoryItem = (path) => {
    const m = /\/Item_([^/]+)/.exec(path);
    return m && m[1];
  };
  function toggleValue(name, row) {
    const item = inventoryItem(row.path);
    if (item) return profile.equipped[item] === name.replace('Option', '');
    if (name === 'Option_Dark' && s.DiffSlider >= 3) return true;
    if (name === 'Option_ExtraLocks' && s.DiffSlider >= 2) return true;
    return !!s[name];
  }
  function visible(r, parent) {
    const n = r.name,
      p = r.path;
    if (!parent) return true;
    if (parent.control === 'slider' && ['Background', 'Fill Area', 'Handle Slide Area'].includes(n))
      return false;
    if (n === 'Checkmark') {
      const k = p.split('/').slice(-3)[0];
      return toggleValue(k, r);
    }
    if (panel === 'SecondPart') {
      if (M.gate[n]) return state.has(M.gate[n]);
      if (n === 'Option_Slendrina') return profile.trophies.includes('Ach_6');
      if (n === 'PresetSlider') return !(state.has('CustomItemSpawns') && s.Option_VarietyItems);
      if (n === 'SeedSystemStuff') return state.has('CustomItemSpawns') && s.Option_VarietyItems;
      if (n === 'SeedNumber') return true;
      if (['TypeSeed', 'SaveEnterSeed'].includes(n)) return false;
      if (n.endsWith('Holder') && parent.name === 'DifficultiesBox')
        return n === diffs[s.DiffSlider] + 'Holder';
    } else if (panel === 'ProMenu') {
      if (/^List\d$/.test(n)) return n === 'List' + achPage;
      if (n === 'ArrowBack') return achPage > 1;
      if (n === 'ArrowNext') return achPage < 4;
      if (n === 'RouteAchievementsNotice') return achPage === 2 || achPage === 4;
    } else if (panel === 'Shop') {
      if (n.startsWith('List_')) return n === 'List_' + shopPage;
      if (['ShopMain', 'ShopItemSkins', 'InventorySkins'].includes(n)) return n === shopMode;
      if (n === 'ArrowBack') return shopPage > 1;
      if (n === 'ArrowNext') return shopPage < 5;
      if (n === 'CoverShotgunOption') return !state.has('Grandpa');
      if (n === 'CoverHollowOption') return !state.has('Impossible');
      if (n === 'CoverPurchase') return state.has(prodId(p));
      if (n === 'GotNewItemText') return !!reward;
      if (['ShopT', 'HowToEarn', 'CoinHolder'].includes(n)) return shopMode !== 'InventorySkins';
    }
    return !r.off;
  }
  function sliderLabel(k) {
    switch (k) {
      case 'VolumeSlider':
        return 'Audio volume';
      case 'DiffSlider':
        return 'Difficulty - ' + diffs[s[k]];
      case 'PresetSlider':
        return (
          'Item Preset Chooser (' + ['in order', 'One', 'Two', 'Three', 'Four', 'Five', 'Random'][s[k]] + ')'
        );
      case 'FOVSlider':
        return 'Field of view (' + (60 + s[k] * 5) + 'f' + (s[k] === 1 ? ' - Default' : '') + ')';
      case 'QualitySlider':
        return 'Texture quality (' + ['very low', 'low', 'medium', 'high'][s[k]] + ')';
      case 'OutlinesS':
        return 'Outlines (' + outlines[s[k]] + ')';
      case 'GrandpaSlider':
        return 'Grandpa (' + ['off', 'on with cane', 'on with shotgun'][s[k]] + ')';
      case 'Option_HolidayStuff':
        return (
          'H.D : ' +
          ['Off', 'Christmas', 'Halloween', 'Valentines', 'Easter', 'Summer', 'St. Patrick', 'Pride'][s[k]]
        );
      case 'ChasesSlider':
        return 'Chase Music (' + ['default', '1', '2', '3'][s[k]] + ')';
      case 'GrannyWP':
        return 'Granny Weapon (' + ['Bat', 'Cane', 'Pepper spray'][s[k]] + ')';
      case 'VersionSlider':
        return 'Game Version (1.' + s[k] + ')';
      case 'SliderInteract':
        return 'Primary Interaction (' + (s[k] ? 'F' : 'E') + ')';
      default:
        return k;
    }
  }
  function label(r, parent) {
    const n = r.name,
      p = r.path;
    if (n === 'LegacyText') return 'Granny: Legacy';
    if (n === 'GameJoltName') return 'Not signed in';
    if (parent?.control === 'slider' && n === 'TextOption') return sliderLabel(parent.name);
    if (n === 'ListCounterShop') return shopPage + ' / 5';
    if (n === 'ListCounter') return achPage + ' / 4';
    if (p === 'Shop/CoinHolder/CountCoins') return String(profile.units / 2);
    if (n === 'RarityColor')
      return (
        'Color Rarity :\n' +
        M.colors.map((col, i) => '- ' + col + ' (' + M.odds[i].toFixed(1) + '%)').join('\n')
      );
    if (n === 'GotNewItemText' && reward) return '> ' + reward.color + ' ' + itemNames[reward.item] + ' <';
    if (n.startsWith('ColorText_')) {
      const col = n.slice(10);
      return (
        '* ' +
        (col === 'White' ? 'Default' : col) +
        ' : ' +
        (col !== 'White' && state.count(inventoryItem(p), col) > 0 ? state.count(inventoryItem(p), col) : '')
      );
    }
    if (n === 'SeedNumber') return s.Option_RandomSeed ? 'Random' : s.seed;
    if (n === 'HintKeyBind') return '[ Back ]';
    return r.text;
  }
  const normalLabels = {
    PlayB: 'Play',
    QuitB: 'Quit',
    ShopB: 'Shop',
    Pro: 'Achievements',
    GameJolt: 'Game Jolt',
    Back: 'Back',
    BackB: 'Back',
    ContinueB: 'Continue',
    Visuals: 'Visuals',
    ArrowBack: 'Previous page',
    ArrowNext: 'Next page',
    'Speedrun.com': 'Speedrun.com leaderboard',
    ButtonToyCapsule: 'Toy Capsule',
    InsertCoinB: 'Insert Coin',
    InventoryB: 'Inventory',
    TypeSeedButton: 'Current Seed',
    KeycodesB: 'Keybinds',
  };
  function handle(r) {
    sound();
    const n = r.name,
      id = prodId(r.path);
    if (id && r.control === 'button') {
      const result = state.purchase(id);
      if (result === 'purchased') {
        sound('Purchase');
        render();
        notice('Purchased!');
      } else
        notice(
          {
            insufficient: 'Not enough coins!',
            owned: 'Purchased!',
            prerequisite: (state.products.find((p) => p.id === id)?.requires || '') + ' required',
          }[result],
        );
      return;
    }
    switch (n) {
      case 'PlayB':
        go('SecondPart');
        break;
      case 'ContinueB':
        if (panel === 'SecondPart') go('LoadItUpPart');
        else message('Coming soon', 'Gameplay is not included in this update. Your settings are saved.');
        break;
      case 'Visuals':
        go('PartVisuals');
        break;
      case 'Back':
      case 'BackB':
        back();
        break;
      case 'ShopB':
        shopPage = 1;
        go('Shop', 'ShopMain');
        break;
      case 'Pro':
        achPage = 1;
        go('ProMenu');
        break;
      case 'QuitB':
        quit();
        break;
      case 'KeycodesB':
        go('KeyMenu');
        break;
      case 'GameJolt':
        account();
        break;
      case 'Speedrun.com':
        leaderboard();
        break;
      case 'ArrowBack':
      case 'ArrowNext': {
        const d = n === 'ArrowNext' ? 1 : -1;
        if (panel === 'Shop') shopPage = Math.min(5, Math.max(1, shopPage + d));
        else achPage = Math.min(4, Math.max(1, achPage + d));
        render();
        break;
      }
      case 'ButtonToyCapsule':
        go('Shop', 'ShopItemSkins');
        break;
      case 'InventoryB':
        go('Shop', 'InventorySkins');
        break;
      case 'InsertCoinB':
        capsule();
        break;
      case 'TypeSeedButton':
        editSeed();
        break;
    }
  }
  function toggle(r) {
    sound();
    const k = r.name,
      item = inventoryItem(r.path);
    if (item) {
      if (!state.equip(item, k.slice(6))) notice('Unlock this color in the Toy Capsule.');
    } else if ((k === 'Option_Dark' && s.DiffSlider >= 3) || (k === 'Option_ExtraLocks' && s.DiffSlider >= 2))
      notice('Required by this difficulty.');
    else state.set(k, !s[k]);
    render();
    soundscape();
  }
  function editSeed() {
    const c = modal('Current Seed');
    const input = el('input');
    input.type = 'text';
    input.inputMode = 'numeric';
    input.maxLength = 11;
    input.value = s.seed;
    input.setAttribute('aria-label', tr('Current Seed'));
    c.append(input);
    const a = buttons(c);
    const commit = () => {
      if (!/^-?\d{1,10}$/.test(input.value) || +input.value > 2147483647 || +input.value < -2147483648) {
        notice('Enter a 32-bit integer.');
        return;
      }
      state.set('seed', input.value);
      state.set('Option_RandomSeed', false);
      closeModal();
      render();
    };
    input.onkeydown = (e) => {
      if (e.key === 'Enter') commit();
    };
    action(a, 'Cancel', closeModal);
    action(a, 'Apply & Save', commit);
    input.focus();
    input.select();
  }
  function capsule() {
    if (busy) return;
    const won = state.roll();
    if (!won) {
      notice('Not enough coins!');
      return;
    }
    sound('InsertCoin1');
    reward = null;
    busy = true;
    render();
    setTimeout(
      () => {
        busy = false;
        if (panel === 'Shop' && shopMode === 'ShopItemSkins') {
          sound('LandBall');
          reward = won;
          render();
          notice(won.color + ' ' + itemNames[won.item]);
        }
      },
      s.skip ? 0 : 850,
    );
  }
  function trophy(r, rows) {
    const title = rows.find((x) => x.path === r.path + '/A_Name')?.text,
      desc = rows.find((x) => x.path === r.path + '/A_Desc')?.text,
      icon = rows.find((x) => x.path === r.path + '/IconAc')?.sprite;
    if (!title || !icon) return;
    const i = rows.find((x) => x.path === r.path + '/IconAc');
    const [x, y, w, h] = i.rect;
    D.hit([x, y, w + 290, h], tr(title) + ': ' + tr(desc), () =>
      message(title, tr(desc) + '\n\n' + (profile.trophies.includes(icon) ? 'Unlocked' : 'Locked'), icon),
    );
  }
  function editInventory(item) {
    const c = modal(itemNames[item]);
    const a = el('div', null, 'tabs');
    c.append(a);
    for (const col of ['White', ...M.colors]) {
      const b = action(a, (col === 'White' ? 'Default' : col) + ' · ' + state.count(item, col), () => {
        state.equip(item, col);
        closeModal();
        render();
      });
      b.disabled = !state.count(item, col);
      if (profile.equipped[item] === col) b.className = 'chosen';
    }
    action(buttons(c), 'Back', closeModal);
  }
  function info(r, rows) {
    const n = r.name,
      k = r.path.split('/').slice(-2)[0];
    const ids = {
      Option_Spiders: 'TextArachnoYes',
      Option_NewStuff: 'TextExtrasYes',
      Option_VarietyItems: 'TextDynamicSpawns',
      Option_EXTRAP: 'TextExtraTraps',
      Option_Glitches: 'TextGlitchesWarn',
      Option_OcclusionCulling: 'TextOcclusionCullingWarn',
      UnlockedT: 'NothingUnlockedText',
    };
    const hint = rows.find((o) => o.name === ids[k]);
    if (hint) {
      const [x, y, w, h] = r.rect;
      D.hit(
        [x + w / 2 - 42, y + h / 2 - 32, 84, 64],
        tr('Game Info') + ': ' + tr(k.replace('Option_', '')),
        () => message('Game Info', hint.text),
      );
    }
  }
  const boardNames = {
    FirstPart: 'Granny: Legacy',
    SecondPart: 'Options',
    PartVisuals: 'Visuals',
    LoadItUpPart: 'Game Tips',
    Shop: 'Shop',
    ProMenu: 'Achievements',
    KeyMenu: 'Keybinds',
    Advanced: 'Visuals',
  };
  function camera() {
    let plate =
      {
        FirstPart: 'hall',
        ProMenu: 'achievements',
        Shop: shopMode === 'ShopMain' ? 'shop' : 'capsule',
        LoadItUpPart: 'tips',
      }[panel] || 'options';
    document.body.classList.toggle('pauseBlur', s.pauseBlur && s.postProcessing);
    $('#camera').style.filter = s.postProcessing && s.sharpening ? 'contrast(1.09)' : 'none';
    $('#camera').style.backgroundImage = 'url("camera/' + plate + '.jpg")';
    idle.hidden = panel !== 'FirstPart';
  }
  function render(paintOnly = false) {
    const previous = document.activeElement?.getAttribute('aria-label');
    D.clear(paintOnly);
    camera();
    document.documentElement.lang = s.lang === 'ZH' ? 'zh-CN' : s.lang.toLowerCase();
    $('#screenName').textContent = tr(boardNames[panel]);
    if (panel === 'Advanced') {
      advanced();
      return;
    }
    const rows = panels[panel],
      vis = [],
      controls = [];
    for (let index = 0; index < rows.length; index++) {
      let r = rows[index];
      const parent = rows[r.parent];
      vis[index] = (!parent || vis[r.parent]) && visible(r, parent);
      if (!vis[index]) continue;
      // The PC runtime makes room for its fifth Image Effects control.
      if (panel === 'PartVisuals') {
        const offsets = {
          Option_OcclusionCulling: -137,
          Option_MotionBlur: -172,
          Option_ChaseEffect: -158,
          Option_AmbientOcc: -194,
        };
        const key = r.path.split('/')[1];
        if (offsets[key]) r = { ...r, rect: [r.rect[0] + offsets[key], ...r.rect.slice(1)] };
      }
      if (r.name === 'IconAc')
        r = {
          ...r,
          tint: profile.trophies.includes(r.sprite) ? '#ffffffff' : s.colorblind ? '#888888ff' : '#ff0000ff',
        };
      if (r.name === 'ImageOption')
        r = { ...r, sprite: 'OutlineExample_' + (s.OutlinesS === 0 ? '0' : s.OutlinesS + 1) };
      if (
        r.name === 'Background' &&
        inventoryItem(r.path) &&
        parent.name.startsWith('Option') &&
        !state.count(inventoryItem(r.path), parent.name.slice(6))
      )
        r = { ...r, tint: '#aaaaaa90' };
      if (r.name === 'ItemDisplayColor')
        r = { ...r, tint: hues[profile.equipped[inventoryItem(r.path)]] + 'ff' };
      if (s.lang !== 'EN' && ['ContinueB', 'PlayB', 'QuitB'].includes(r.name)) {
        if (r.name === 'ContinueB') D.image({ ...r, sprite: 'ContinueBuy' });
        D.text(
          { rect: r.rect, size: r.name === 'ContinueB' ? 62 : 94, bold: true },
          tr(normalLabels[r.name]),
        );
      } else if (r.sprite !== undefined) D.image(r);
      if (r.text !== undefined) {
        let value = label(r, parent);
        const span = D.text(r, r.name === 'LegacyText' ? value : tr(value));
        if (r.name === 'RarityColor') span.style.lineHeight = '1.08';
      }
      if (paintOnly) continue;
      if (r.control === 'button') {
        const product = prodId(r.path);
        const label = product
          ? 'Buy ' +
            state.products
              .find((p) => p.id === product)
              .label.replace(/\*/g, '')
              .trim()
          : normalLabels[r.name] || r.name;
        controls.push(() => {
          const a = [...r.rect];
          if (a[3] < 84) {
            a[1] -= (84 - a[3]) / 2;
            a[3] = 84;
          }
          D.hit(a, tr(label), () => handle(r));
        });
      } else if (r.control === 'toggle') {
        const item = inventoryItem(r.path),
          key = r.name;
        const title = item
          ? itemNames[item] + ' · ' + key.slice(6)
          : rows.find((o) => o.path === r.path + '/TextOption')?.text || key;
        const [x, y, w, h] = r.rect;
        controls.push(() =>
          D.hit(
            item ? [x - 205, y - 4, w + 210, h + 8] : [x + w / 2 - 72, y - 65, 144, h + 83],
            tr(title),
            () => toggle(r),
            'checkbox',
            toggleValue(key, r),
          ),
        );
      } else if (r.control === 'slider') {
        controls.push(() => {
          const k = r.name,
            e = D.range(
              r.rect,
              tr(sliderLabel(k).split(/ \(| - /)[0]),
              s[k],
              state.max(k),
              k === 'VolumeSlider' ? 0.01 : 1,
              (v) => {
                state.set(k, v);
                e.setAttribute('aria-valuetext', tr(sliderLabel(k)));
                render(true);
                soundscape();
              },
              () => {
                sound();
                render();
              },
            );
          e.setAttribute('aria-valuetext', tr(sliderLabel(k)));
        });
      } else if (r.name === 'Warn') controls.push(() => info(r, rows));
      else if (r.name === 'UnlockedT') {
        controls.push(() =>
          D.hit([42, 548, 390, 58], tr('Unlockables'), () =>
            message('Unlockables', rows.find((o) => o.name === 'NothingUnlockedText').text),
          ),
        );
      } else if (/^Ach\d+$/.test(r.name)) controls.push(() => trophy(r, rows));
      else if (r.name === 'ItemDisplay') {
        controls.push(() =>
          D.hit(r.rect, tr(itemNames[inventoryItem(r.path)]), () => editInventory(inventoryItem(r.path))),
        );
      }
    }
    controls.forEach((fn) => fn());
    if (panel === 'FirstPart') {
      const sp = D.text({ rect: [1171, 443, 800, 58], size: 39, bold: true }, "Buffer's Mobile Rust Port");
      sp.className = 'subtitle';
      if (!paintOnly) languagePicker();
    }
    if ((panel === 'SecondPart' || panel === 'LoadItUpPart') && !paintOnly)
      D.extra(
        [32, 986, 184, 62],
        tr('Back'),
        () => {
          sound();
          back();
        },
        'pcButton pcArrow',
      );
    if (panel === 'PartVisuals') {
      extraToggle([1510, 874], 'Colorblind', 'colorblind', paintOnly);
      if (!paintOnly)
        D.extra(
          [1577, 60, 266, 66],
          tr('NEXT'),
          () => {
            sound();
            go('Advanced');
          },
          'pcButton pcArrow',
        );
    }
    if (panel === 'Shop' && shopMode === 'ShopItemSkins' && busy && !s.skip) {
      const ball = el('div', null, 'capsuleDrop');
      $('#paint').append(ball);
    }
    if (panel === 'Shop' && shopMode === 'ShopItemSkins')
      extraToggle([614, 987], 'Skip Animations', 'skip', paintOnly);
    if (!paintOnly && previous) {
      const next = [...$('#touch').children].find((e) => e.getAttribute('aria-label') === previous);
      if (next) next.focus({ preventScroll: true });
    }
  }
  function extraToggle([cx, cy], label, k, paintOnly) {
    D.text({ rect: [cx - 175, cy - 97, 350, 68], size: 44 }, tr(label));
    D.image({ sprite: 'UISprite', rect: [cx - 19, cy - 19, 38, 38] });
    if (s[k]) D.image({ sprite: 'Checkmark', rect: [cx - 19, cy - 19, 38, 38], tint: '#000000ff' });
    if (!paintOnly)
      D.hit(
        [cx - 90, cy - 90, 180, 124],
        tr(label),
        () => {
          state.set(k, !s[k]);
          sound();
          render();
        },
        'checkbox',
        s[k],
      );
  }
  function languagePicker() {
    const codes = flagOpen ? [s.lang, 'ZH', 'ES', 'PT', 'RU', 'EN'] : [s.lang];
    codes.forEach((c, i) => {
      const b = D.extra(
        [34, 982 - i * 69, i ? 310 : 207, 68],
        '',
        () => {
          sound();
          if (i === 0) flagOpen = !flagOpen;
          else {
            state.set('lang', c);
            flagOpen = false;
          }
          render();
        },
        'flagButton',
      );
      const img = el('img');
      img.src = 'pc/' + flags[c] + '.webp';
      img.alt = '';
      b.append(img, el('span', i === 0 ? c + (flagOpen ? '⌄' : '⌃') : langNames[c]));
      b.setAttribute('aria-label', i === 0 ? 'Language: ' + langNames[c] : langNames[c]);
    });
  }
  function account() {
    const c = modal('Game Jolt');
    const logo = el('img');
    logo.className = 'icon';
    logo.alt = 'Game Jolt';
    logo.src = 'pc/GJAPILogo.webp';
    c.append(logo);
    c.append(
      el('p', tr('Not signed in')),
      el(
        'p',
        'Use Game Jolt in your browser. Your mobile coins, skins and achievements stay on this device.',
      ),
    );
    const a = buttons(c);
    link(a, 'Sign In', 'https://gamejolt.com/login');
    link(a, 'Create Account', 'https://gamejolt.com/join');
    link(a, 'Granny: Legacy', 'https://gamejolt.com/games/granny-legacy-rust-edition/1129518');
    action(a, 'Close', closeModal);
  }
  async function leaderboard() {
    let page = 0,
      runs = [],
      cats = [],
      current,
      values = {};
    const c = modal('Speedrun Leaderboard', { wide: true });
    let body = el('div');
    c.append(body);
    const footer = buttons(c);
    action(footer, 'Refresh', () => load(true));
    action(footer, 'Close', closeModal);
    function plain(msg) {
      body.textContent = '';
      body.append(el('p', tr(msg)));
    }
    function dropdown(label, entries, value, change) {
      const lab = el('label', tr(label)),
        select = el('select');
      select.setAttribute('aria-label', tr(label));
      entries.forEach(([k, v]) => {
        const o = el('option', v);
        o.value = k;
        select.append(o);
      });
      select.value = value;
      select.onchange = () => change(select.value);
      lab.append(select);
      body.append(lab);
    }
    function filters() {
      body.textContent = '';
      dropdown(
        'Category',
        cats.map((k) => [k.id, k.name]),
        current.id,
        (key) => choose(key),
      );
      for (const v of current.filters) {
        dropdown(
          v.name,
          [['', 'All'], ...Object.entries(v.values.values).map(([key, x]) => [key, x.label])],
          values[v.id],
          (val) => {
            values[v.id] = val;
            page = 0;
            loadRuns();
          },
        );
      }
    }
    function draw() {
      filters();
      if (!runs.length) {
        body.append(el('p', tr('No verified runs in this category.')));
        return;
      }
      const table = el('table');
      const header = el('tr');
      ['#', 'Runner', 'Date', 'Time', 'Video'].forEach((k) => header.append(el('th', tr(k))));
      table.append(header);
      for (const r of runs.slice(page * 10, page * 10 + 10)) {
        const row = el('tr');
        [String(r.place), r.players, r.date, RunBoard.clock(r.time)].forEach((v) => row.append(el('td', v)));
        const td = el('td');
        action(td, 'Watch', () => detail(r));
        row.append(td);
        table.append(row);
      }
      body.append(table);
      const a = buttons(body);
      action(a, '‹', () => {
        page--;
        draw();
      }).disabled = page === 0;
      a.append(el('span', tr('Page') + ' ' + (page + 1) + ' / ' + Math.ceil(runs.length / 10)));
      action(a, '›', () => {
        page++;
        draw();
      }).disabled = (page + 1) * 10 >= runs.length;
    }
    function detail(r) {
      body.textContent = '';
      body.append(
        el('h2', r.players + ' · ' + RunBoard.clock(r.time)),
        el('p', r.comment || tr('No note from the runner.')),
      );
      const a = buttons(body);
      if (r.video) link(a, 'Open Video', r.video);
      else body.append(el('p', tr('No video was submitted.')));
      link(a, 'Open Run', r.url);
      action(a, 'Back', returnBoard);
      modalBack = returnBoard;
    }
    function returnBoard() {
      modalBack = closeModal;
      draw();
    }
    async function loadRuns() {
      const ticket = ++boardTicket;
      filters();
      body.append(el('p', tr('Loading Speedrun.com…')));
      try {
        const result = await RunBoard.times(current.id, values);
        if (ticket !== boardTicket) return;
        runs = result;
        draw();
      } catch (_) {
        if (ticket === boardTicket) {
          filters();
          body.append(el('p', tr('Could not load this category. Try Refresh.')));
        }
      }
    }
    function choose(key) {
      current = cats.find((x) => x.id === key);
      page = 0;
      values = {};
      for (const v of current.filters) {
        const opts = Object.keys(v.values.values);
        if (opts.length) values[v.id] = v.values.default || '';
      }
      return loadRuns();
    }
    async function load(force) {
      modalBack = closeModal;
      const ticket = ++boardTicket;
      plain('Loading Speedrun.com…');
      try {
        const result = await RunBoard.directory(force);
        if (ticket !== boardTicket) return;
        cats = result;
        if (!cats.length) {
          plain('No data.');
          return;
        }
        await choose(current && cats.some((x) => x.id === current.id) ? current.id : cats[0].id);
      } catch (_) {
        if (ticket === boardTicket) plain('Could not connect to Speedrun.com. Try Refresh.');
      }
    }
    await load(false);
  }
  function advanced() {
    showGraphics();
  }
  // The second Visuals page is constructed at runtime on PC. Keep its draft
  // separate: Cancel/Back discard, Reset edits the draft, Apply commits it.
  let graphicsDraft = null;
  function showGraphics() {
    const keys = [
      'screenMode',
      'resolution',
      'fps',
      'sensitivity',
      'graphicsApi',
      'postProcessing',
      'filmGrain',
      'pauseBlur',
      'sharpening',
      'fxaa',
    ];
    if (!graphicsDraft) graphicsDraft = Object.fromEntries(keys.map((k) => [k, s[k]]));
    const g = graphicsDraft,
      controls = $('#touch');
    const rect = (x, y, w, h) => [2 * x, 2 * y, 2 * w, 2 * h];
    const write = (x, y, w, h, value, size = 35) => D.text({ rect: rect(x, y, w, h), size }, tr(value));
    function click(x, y, w, h, label, fn, cls = 'textButton') {
      return D.extra(
        rect(x, y, w, h),
        tr(label),
        () => {
          sound();
          fn();
        },
        'pcButton ' + cls,
      );
    }
    function cancel() {
      graphicsDraft = null;
      go('PartVisuals');
    }
    for (const r of panels.PartVisuals.filter((r) => ['Back', 'BackT', 'VisualsT'].includes(r.name))) {
      if (r.sprite) D.image(r);
      if (r.text) D.text(r, tr(r.text));
      if (r.control) D.hit(r.rect, tr('Back'), cancel);
    }
    const modes = ['Windowed', 'Fullscreen', 'Borderless Fullscreen', 'Exclusive Fullscreen'];
    const sizes = [
      Math.round(innerWidth * devicePixelRatio) + ' x ' + Math.round(innerHeight * devicePixelRatio),
      '960 x 540',
      '1280 x 720',
      '1366 x 768',
      '1600 x 900',
      '1920 x 1080',
      '2560 x 1440',
      '3840 x 2160',
    ];
    const apis = ['DX11', 'DX12', 'Vulkan'];
    function select(x, y, w, label, labels, value, change) {
      const e = el('select');
      e.className = 'nativeChoice';
      D.at(e, rect(x, y, w, 35));
      e.setAttribute('aria-label', tr(label));
      labels.forEach((v) => e.append(el('option', tr(v))));
      e.selectedIndex = value;
      e.onchange = () => {
        sound();
        change(e.selectedIndex);
      };
      controls.append(e);
    }
    write(125, 134, 125, 44, 'Screen Mode');
    select(302, 138, 157, 'Screen Mode', modes, g.screenMode, (v) => {
      g.screenMode = v;
    });
    write(468, 134, 142, 44, 'FPS Cap');
    const caps = [0, 30, 60, 75, 90, 120, 144, 240];
    if (!caps.includes(g.fps)) caps.push(g.fps);
    select(
      646,
      138,
      113,
      'FPS Cap',
      caps.map((v) => (v ? String(v) : 'Unlimited')),
      caps.indexOf(g.fps),
      (i) => {
        g.fps = caps[i];
        render();
      },
    );
    const number = el('input');
    number.className = 'numberField';
    number.type = 'number';
    number.min = 0;
    number.max = 1000;
    number.value = g.fps;
    number.setAttribute('aria-label', tr('FPS Cap') + ' value');
    D.at(number, rect(759, 137, 62, 38));
    number.onchange = () => {
      g.fps = Math.min(1000, Math.max(0, Math.round(+number.value || 0)));
      render();
    };
    controls.append(number);
    function stepper(x, y, w, k, label, values) {
      const change = (d) => {
        g[k] = (g[k] + d + values.length) % values.length;
        render();
      };
      const prev = click(x, y, 35, 38, '‹', () => change(-1));
      prev.setAttribute('aria-label', 'Previous ' + tr(label));
      write(x + 36, y, w - 72, 38, values[g[k]]);
      const next = click(x + w - 35, y, 35, 38, '›', () => change(1));
      next.setAttribute('aria-label', 'Next ' + tr(label));
    }
    write(121, 212, 119, 40, 'Resolution');
    stepper(291, 211, 174, 'resolution', 'Resolution', sizes);
    write(480, 212, 127, 40, 'Sensitivity');
    const sv = write(755, 212, 58, 40, g.sensitivity.toFixed(3), 32);
    const range = D.range(
      rect(628, 222, 116, 20),
      tr('Sensitivity'),
      g.sensitivity,
      8,
      0.001,
      (v) => {
        g.sensitivity = v;
        sv.textContent = v.toFixed(3);
      },
      () => sound(),
    );
    range.min = 0.1;
    write(348, 261, 132, 40, 'Graphics API');
    stepper(470, 260, 147, 'graphicsApi', 'Graphics API', apis);
    D.image({ sprite: '', rect: rect(144, 302, 672, 1) });
    D.text({ rect: rect(330, 307, 300, 38), size: 45, underline: true }, tr('Image Effects'));
    const effects = {
      postProcessing: 'Post-Processing',
      filmGrain: 'Film Grain',
      pauseBlur: 'Pause Blur',
      sharpening: 'Sharpening',
      fxaa: 'Anti-Aliasing (FXAA)',
    };
    Object.keys(effects).forEach((k, i) => {
      const x = 192 + i * 144;
      write(x - 80, 350, 160, 50, effects[k], k === 'fxaa' ? 33 : 44);
      D.image({ sprite: 'UISprite', rect: rect(x - 10, 398, 20, 20) });
      if (g[k]) D.image({ sprite: 'Checkmark', tint: '#000000ff', rect: rect(x - 10, 398, 20, 20) });
      D.hit(
        rect(x - 68, 350, 136, 86),
        tr(effects[k]),
        () => {
          g[k] = !g[k];
          sound();
          render();
        },
        'checkbox',
        g[k],
      );
    });
    click(157, 470, 160, 45, 'Reset Defaults', () => {
      keys.forEach((k) => (g[k] = M.defaults[k]));
      render();
    });
    click(424, 470, 115, 45, 'Cancel', cancel);
    click(638, 470, 180, 45, 'Apply & Save', () => {
      const restart = g.graphicsApi !== s.graphicsApi;
      keys.forEach((k) => state.set(k, g[k]));
      cancel();
      if (restart) notice('Restart required');
    });
  }
  idle.addEventListener('error', () => (idle.hidden = true));
  idle.src = 'camera/hall.mp4';
  render();
  soundscape();
  setTimeout(() => {
    const boot = $('#boot');
    boot.style.opacity = 0;
    setTimeout(() => (boot.hidden = true), 300);
  }, 520);
})().catch((err) => {
  const boot = document.querySelector('#boot');
  boot.textContent = 'The menu could not load. Tap to retry.';
  boot.onclick = () => location.reload();
  console.error(err);
});
