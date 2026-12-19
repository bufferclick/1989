/* Paint the original title scene in PC coordinates. Visuals and hit targets are
   separate layers: transparent padding grows a touch target without stretching art. */
(function () {
  'use strict';
  const paint = document.querySelector('#paint'),
    touch = document.querySelector('#touch');
  function fit() {
    const v = document.querySelector('#viewport');
    document.querySelector('#stage').style.transform =
      'translate(-50%,-50%) scale(' + Math.min(v.clientWidth / 1920, v.clientHeight / 1080) + ')';
  }
  addEventListener('resize', fit);
  fit();
  function at(el, r) {
    const [x, y, w, h] = r;
    Object.assign(el.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
    return el;
  }
  function box(tag, cls, r, parent) {
    const e = document.createElement(tag);
    e.className = cls;
    at(e, r);
    parent.append(e);
    return e;
  }
  function clear(keepTouch) {
    paint.textContent = '';
    if (!keepTouch) touch.textContent = '';
  }
  const url = (name) => 'url("pc/' + encodeURIComponent(name) + '.webp")';
  function image(row) {
    const e = box('div', 'piece', row.rect, paint);
    const tint = row.tint || '#ffffffff';
    if (!row.sprite) e.style.backgroundColor = tint;
    else if (
      ['Checkmark', 'GrannyCoinTint', 'ColoredItemDisplay'].some((prefix) => row.sprite.startsWith(prefix)) &&
      tint !== '#ffffffff'
    ) {
      e.style.webkitMask = url(row.sprite) + ' center/100% 100% no-repeat';
      e.style.backgroundColor = tint;
    } else {
      e.style.backgroundImage = url(row.sprite);
      if (tint !== '#ffffffff') {
        const [r, g, b, a] = tint
          .slice(1)
          .match(/../g)
          .map((n) => parseInt(n, 16) / 255);
        if (r === g && g === b) e.style.filter = 'brightness(' + r + ')';
        else if (r === 1 && g === 0 && b === 0) e.style.filter = 'url(#locked-red)';
        if (a < 1) e.style.opacity = a;
      }
    }
    transform(e, row);
    return e;
  }
  function transform(e, r) {
    e.style.transform =
      'rotate(' + (r.angle || 0) + 'deg) scale(' + (r.flip ? -1 : 1) + ',' + (r.flipY ? -1 : 1) + ')';
  }
  function text(r, value) {
    const e = box('div', 'piece writing', r.rect, paint);
    const s = e.style;
    s.fontSize = r.size + 'px';
    s.textAlign = r.align || 'center';
    s.justifyContent = r.vertical === 'start' ? 'flex-start' : r.vertical === 'end' ? 'flex-end' : 'center';
    if (r.ink) s.color = r.ink;
    if (r.font) s.fontFamily = r.font + ',sans-serif';
    if (r.bold) s.fontWeight = '700';
    if (r.underline) s.textDecoration = 'underline';
    transform(e, r);
    const span = document.createElement('span');
    span.textContent = value;
    e.append(span);
    return span;
  }
  function hit(r, label, fn, role, checked) {
    const e = box('button', 'hot', r, touch);
    e.type = 'button';
    e.setAttribute('aria-label', label);
    if (role) {
      e.setAttribute('role', role);
      e.setAttribute('aria-checked', String(checked));
    }
    e.onclick = fn;
    return e;
  }
  function range(r, label, value, max, step, change, done) {
    const [x, y, w, h] = r;
    const e = box('input', 'range', [x, y + h / 2 - 34, w, 68], touch);
    e.type = 'range';
    e.min = 0;
    e.max = max;
    e.step = step;
    e.value = value;
    e.setAttribute('aria-label', label);
    function variable() {
      e.style.setProperty('--value', (100 * e.value) / Math.max(1, max) + '%');
    }
    variable();
    e.oninput = () => {
      variable();
      change(+e.value);
    };
    e.onchange = () => done(+e.value);
    return e;
  }
  function extra(r, label, fn, cls = 'pcButton') {
    const e = box('button', cls, r, touch);
    e.textContent = label;
    e.onclick = fn;
    return e;
  }
  window.Draw = { fit, at, clear, image, text, hit, range, extra };
})();
