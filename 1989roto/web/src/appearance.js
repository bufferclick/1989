// A missing key means system, including after a storage clear in another tab.
const key = '1989.theme';
const valid = value => value === 'light' || value === 'dark' ? value : 'system';

export function installAppearance() {
  const root = document.documentElement, picker = document.querySelector('#site-theme');
  if (!picker) return;
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  let choice = valid(root.dataset.theme);
  function paint() {
    if (choice === 'system') delete root.dataset.theme;
    else root.dataset.theme = choice;
    const effective = choice === 'system' ? media.matches ? 'dark' : 'light' : choice;
    picker.value = choice;
    picker.parentElement.dataset.choice = choice;
    picker.parentElement.title = `Color theme: ${choice}${choice === 'system' ? ` (${effective})` : ''}`;
    document.querySelector('meta[name="theme-color"]').content = effective === 'dark' ? '#171717' : '#ffffff';
  }
  picker.addEventListener('change', () => {
    choice = valid(picker.value);
    try { if (choice === 'system') localStorage.removeItem(key); else localStorage.setItem(key, choice); } catch { /* In-memory choice still works. */ }
    paint();
  });
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) { choice = valid(event.newValue); paint(); }
  });
  if (media.addEventListener) media.addEventListener('change', paint);
  else media.addListener(paint);
  paint(); picker.parentElement.hidden = false;
}
