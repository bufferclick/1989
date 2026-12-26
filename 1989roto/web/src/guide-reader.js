// All chapters and links exist in the static document. Enhance that same book;
// no chapter fetch, router dependency, duplicated article or account requirement.
export function mountGuide() {
  const book = document.querySelector('[data-docs]');
  if (!book) return () => {};
  const abort = new AbortController(), on = (node, type, fn) => node.addEventListener(type, fn, {signal:abort.signal});
  const drawer = book.querySelector('#book-contents'), rail = book.querySelector('.rail-body');
  const query = rail.querySelector('input'), empty = rail.querySelector('.no-chapters');
  const groups = [...rail.querySelectorAll('.chapter-group')], links = [...rail.querySelectorAll('.chapter-link')];
  const chapters = [...book.querySelectorAll('[data-chapter]')];
  const pager = book.querySelector('.chapter-pager'), outline = book.querySelector('.docs-outline'), outlineNav = outline.querySelector('nav');
  const narrow = matchMedia('(max-width: 800px)');
  let selected, frame, observed;
  const filesToRelease=[];
  function matchChapters() {
    const term = query.value.trim().toLowerCase();
    for (const a of links) a.parentElement.hidden = !a.textContent.toLowerCase().includes(term);
    for (const group of groups) {
      group.hidden = !group.querySelector('li:not([hidden])');
      if (term && !group.hidden) group.open = true;
    }
    empty.hidden = groups.some(g => !g.hidden);
  }
  function dock() { drawer.open = !narrow.matches; }
  function pageLink(i, direction) {
    const a = document.createElement('a'), label = document.createElement('small'), title = document.createElement('strong');
    a.href = links[i].href; a.className = direction; label.textContent = direction === 'next' ? 'Next chapter →' : '← Previous chapter';
    title.textContent = chapters[i].querySelector('h2').textContent; a.append(label,title); return a;
  }
  function codeTools(section) {
    for (const pre of section.querySelectorAll('pre')) {
      if (pre.parentElement.classList.contains('code-sample') || !pre.firstElementChild?.matches('code')) continue;
      const frame=document.createElement('div'), bar=document.createElement('div'), label=document.createElement('span'), button=document.createElement('button');
      // The offline book needs file delimiters. Online, show the name in the bar and
      // copy a directly saveable file (never include the delimiters in a JSON or Python file).
      const file=/^BEGIN (OWNER |LAB |)FILE: ([^\n]{1,100})\n([\s\S]*)\nEND \1FILE$/.exec(pre.textContent);
      if (file) pre.firstElementChild.textContent = file[3];
      frame.className='code-sample';bar.className='code-bar';label.textContent=file ? file[2] : 'Code';
      button.type='button';button.className='copy-code';button.textContent='Copy';button.setAttribute('aria-label','Copy code');
      if (file?.[1]==='LAB ') {
        // Preserve the last LF even when a clipboard or native text selection
        // drops it. Download the named source, never a remote executable.
        const a=document.createElement('a'),url=URL.createObjectURL(new Blob([file[3]+'\n'],{type:'text/plain;charset=utf-8'}));
        filesToRelease.push(url);a.href=url;a.download=file[2].split('/').at(-1);a.className='save-example';a.textContent='Save file';label.append(' · ',a);button.dataset.finalLf='';
      }
      pre.before(frame);bar.append(label,button);frame.append(bar,pre);
    }
  }
  on(book,'click',async e=>{
    const button=e.target.closest('.copy-code');if(!button)return;
    const code=button.closest('.code-sample').querySelector('code');
    try { await navigator.clipboard.writeText(code.textContent+(button.hasAttribute('data-final-lf')?'\n':''));button.textContent='Copied'; }
    catch { const range=document.createRange();range.selectNodeContents(code);const selection=getSelection();selection.removeAllRanges();selection.addRange(range);button.textContent='Selected — copy'; }
    button.setAttribute('aria-label',button.textContent);setTimeout(()=>{button.textContent='Copy';button.setAttribute('aria-label','Copy code');},2200);
  });
  function outlineFor(section) {
    observed?.disconnect(); outlineNav.replaceChildren();
    const headings = [...section.querySelectorAll('h3[id]')], anchors = new Map();
    for (const heading of headings) {
      const a = document.createElement('a'); a.href = '/guide/#'+heading.id; a.textContent = heading.textContent;
      outlineNav.append(a); anchors.set(heading,a);
    }
    outline.hidden = !headings.length;
    if (!headings.length || !('IntersectionObserver' in window)) return;
    observed = new IntersectionObserver(() => {
      const current = headings.filter(h => h.getBoundingClientRect().top <= innerHeight * .4).at(-1) || headings[0];
      for (const [h,a] of anchors) { if (h === current) a.setAttribute('aria-current','location'); else a.removeAttribute('aria-current'); }
    }, {rootMargin:'-8% 0px -60% 0px'});
    for (const heading of headings) observed.observe(heading);
  }
  function show(move) {
    const hash = location.hash.slice(1), target = document.getElementById(hash);
    const section = target?.closest('[data-chapter]') || chapters[0], i = chapters.indexOf(section);
    if (i < 0) return;
    if (move && query.value) { query.value='';matchChapters(); }
    if (selected !== section) {
      selected = section; chapters.forEach((node,n) => { node.hidden = i !== n; });
      links.forEach((link,n) => { if (n === i) link.setAttribute('aria-current','page'); else link.removeAttribute('aria-current'); });
      links[i].closest('details').open = true;
      book.querySelector('[data-doc-group]').textContent = links[i].closest('details').querySelector('summary').firstChild.textContent;
      pager.replaceChildren(); if (i > 0) pager.append(pageLink(i-1,'previous')); if (i+1 < chapters.length) pager.append(pageLink(i+1,'next'));
      codeTools(section);outlineFor(section);
    }
    book.toggleAttribute('data-inside', !!target?.closest('[data-chapter]'));
    document.title = hash && target?.closest('[data-chapter]') ? section.querySelector('h2').textContent+' · Field guide — 1989' : 'The 1989 field guide — 1989';
    if (target === drawer) drawer.open = true;
    else if (move && narrow.matches) drawer.open = false;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      if (!book.isConnected) return;
      if (target === drawer) drawer.querySelector('summary').focus({preventScroll:true});
      else if (target && target !== section && section.contains(target)) target.scrollIntoView({block:'start'});
      else if (move || target === section) { window.scrollTo(0,0); if (move) section.focus({preventScroll:true}); }
      if (drawer.open && !links[i].parentElement.hidden) {
        const link = links[i].getBoundingClientRect(), panel = rail.getBoundingClientRect();
        if (link.top < panel.top || link.bottom > panel.bottom) rail.scrollTop += link.top - panel.top - rail.clientHeight / 3;
      }
    });
  }
  on(query,'input',matchChapters);
  on(query,'keydown', e => { if (e.key === 'Enter') { const first = rail.querySelector('li:not([hidden]) .chapter-link'); if (first) first.click(); } });
  on(rail,'click',e => {
    const a = e.target.closest('a.chapter-link'); if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    // Selecting the current chapter does not dispatch hashchange.
    if (a.hash === location.hash) { e.preventDefault(); show(true); }
  });
  on(window,'hashchange',() => show(true));
  on(document,'keydown', e => {
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest('input,textarea,select,[contenteditable],dialog')) {
      e.preventDefault(); drawer.open = true; query.focus();
    } else if (e.key === 'Escape' && drawer.open) {
      if (query.value) { query.value=''; matchChapters(); query.focus(); }
      else if (narrow.matches) { drawer.open=false; drawer.querySelector('summary').focus(); }
    }
  });
  on(document,'click',e => { if (narrow.matches && drawer.open && !drawer.contains(e.target)) drawer.open=false; });
  on(narrow,'change',dock);
  book.dataset.enhanced=''; query.parentElement.hidden=false; pager.hidden=false;
  groups.at(-1).open=false; dock(); show(false);
  return () => { abort.abort(); cancelAnimationFrame(frame); observed?.disconnect();filesToRelease.forEach(url=>URL.revokeObjectURL(url)); };
}
