/* Read-only public speedrun.com integration. No PC credentials, fabricated times,
   remote HTML or scripts. Responses are rendered as text; videos open externally. */
(function () {
  'use strict';
  const BASE = 'https://www.speedrun.com/api/v1/';
  async function get(path) {
    const ctrl = new AbortController(),
      timer = setTimeout(() => ctrl.abort(), 12000);
    try {
      const r = await fetch(BASE + path, { signal: ctrl.signal, credentials: 'omit' });
      if (!r.ok) throw Error('HTTP ' + r.status);
      return (await r.json()).data;
    } finally {
      clearTimeout(timer);
    }
  }
  const id = (s) => encodeURIComponent(s);
  const gameId = 'w6jg0ex6'; // The public game ID linked by the PC leaderboard.
  let categories;
  async function directory(force) {
    if (categories && !force) return categories;
    const [cats, vars] = await Promise.all([
      get('games/' + gameId + '/categories'),
      get('games/' + gameId + '/variables'),
    ]);
    categories = cats
      .filter((c) => c.type === 'per-game')
      .map((c) =>
        Object.assign({}, c, {
          filters: vars.filter(
            (v) =>
              v['is-subcategory'] &&
              (!v.category || v.category === c.id) &&
              ['global', 'full-game'].includes(v.scope.type),
          ),
        }),
      );
    return categories;
  }
  async function times(category, filters) {
    const query = new URLSearchParams({ embed: 'players', top: '100' });
    Object.keys(filters).forEach((k) => {
      if (filters[k]) query.set('var-' + k, filters[k]);
    });
    const board = await get('leaderboards/' + id(gameId) + '/category/' + id(category) + '?' + query);
    const runners = (board.players && board.players.data) || [];
    return board.runs.map(({ place, run }) => ({
      place,
      time: run.times.primary_t,
      date: run.date || '—',
      players: run.players
        .map((p) => {
          const user = runners.find((e) => e.id && e.id === p.id);
          return p.name || user?.names?.international || '—';
        })
        .join(', '),
      comment: run.comment || '',
      url: run.weblink,
      video: run.videos?.links?.[0]?.uri || '',
    }));
  }
  function clock(seconds) {
    const ms = Math.round(seconds * 1000);
    return (
      Math.floor(ms / 60000) +
      ':' +
      String(Math.floor(ms / 1000) % 60).padStart(2, '0') +
      '.' +
      String(ms % 1000).padStart(3, '0')
    );
  }
  window.RunBoard = { directory, times, clock };
})();
