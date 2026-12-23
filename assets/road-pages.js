/* Steady Path Careers: what every page except the home page needs (Dec 23, 2026). The pages work without it: this keeps the header, the
   theme and the menu working, tells people about a new version, opens answers for printing, marks where the reader is in a guide, and
   says when a table is wider than the screen. No timers that repeat, no requests, nothing sent anywhere. */
(function () {
  'use strict';
  var d = document, root = d.documentElement;
  function $(id) { return d.getElementById(id); }
  function all(s, e) { return Array.prototype.slice.call((e || d).querySelectorAll(s)); }
  function mm(q) { try { return window.matchMedia(q); } catch (e) { return null; } }
  var hasIO = 'IntersectionObserver' in window;

  /* r43: the service worker and its updates. An installed app left open checks for a new release when it comes back into view
     (at most once in 30 minutes). When a new worker takes over a page that an older one was already running, nothing reloads
     under the person: a strip at the top of the page offers Refresh or Not now. Never on first install. With unsent text in a field, the bar says so.
     This block is the same in assets/site.js, assets/home.js and assets/road-pages.js. */
  (function () {
    if (!('serviceWorker' in navigator)) return;
    try {
      var sw = navigator.serviceWorker, had = !!sw.controller, last = Date.now(), GAP = 30 * 60000, off = false;
      var typing = function () {
        var f = document.querySelectorAll('textarea, input'), i, el, ty;
        for (i = 0; i < f.length; i++) { el = f[i]; ty = (el.getAttribute('type') || 'text').toLowerCase(); if (/^(hidden|checkbox|radio|submit|button|reset|file|range|color|image)$/.test(ty) || el.readOnly || el.disabled) continue; if (String(el.value || '').trim()) return true; }
        return false;
      };
      var bar = function () {
        if (off || document.getElementById('spUpd')) return;
        /* A strip in the normal flow, first in <body>: it pushes the page down and never sits over a header, a nav, the
           portal's bottom bar, the intake buttons or a dialog. On the live road, where the scene is pinned behind everything, home.css
           pins it to the bottom of the window instead. "Not now" hides it until the next page load. */
        var st = document.createElement('style');
        st.textContent = '#spUpd{position:static;box-sizing:border-box;width:100%;margin:0;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:6px 12px;padding:8px max(12px,env(safe-area-inset-right,0px)) 8px max(12px,env(safe-area-inset-left,0px));padding-top:max(8px,env(safe-area-inset-top,0px));background:#17233f;color:#fff;border-bottom:1px solid rgba(255,255,255,.45);font:700 15px/1.35 Overpass,system-ui,-apple-system,"Segoe UI",sans-serif;text-align:center}#spUpd p{margin:0;min-width:0;flex:0 1 auto}#spUpd div{display:flex;gap:8px;flex:none}#spUpd button{min-height:44px;min-width:44px;padding:0 16px;border-radius:10px;font:inherit;font-weight:800;cursor:pointer}#spUpd .go{border:0;background:#f7b84a;color:#17233f}#spUpd .go:hover{background:#ffc968}#spUpd .no{border:1.5px solid rgba(255,255,255,.6);background:transparent;color:#fff}#spUpd .no:hover{background:rgba(255,255,255,.12)}#spUpd button:focus-visible{outline:3px solid #fff;outline-offset:2px}@media (min-width:761px){#spUpd~#app .login .say .theme-btn{margin-top:var(--sp-upd-h,60px)}}@media print{#spUpd{display:none}}';
        document.head.appendChild(st);
        var el = document.createElement('div'); el.id = 'spUpd'; el.setAttribute('role', 'status');
        var p = document.createElement('p'), acts = document.createElement('div'), b = document.createElement('button'), n = document.createElement('button');
        b.type = 'button'; b.className = 'go'; b.textContent = 'Refresh'; n.type = 'button'; n.className = 'no'; n.textContent = 'Not now';
        var say = function () { p.textContent = typing() ? 'A new version is ready. Send or save what you typed, then refresh.' : 'A new version is ready.'; size(); };
        var size = function () { try { document.documentElement.style.setProperty('--sp-upd-h', el.offsetHeight + 'px'); } catch (e) {} }; /* re-measured whenever the text changes or the window resizes */
        var shift = function (dy) { try { if (dy && window.scrollY > 0 && !document.documentElement.classList.contains('road') && !(window.CSS && CSS.supports && CSS.supports('overflow-anchor', 'auto'))) window.scrollBy(0, dy); } catch (e) {} }; /* keeps the reader's place where the browser does not */
        b.addEventListener('click', function () { location.reload(); });
        n.addEventListener('click', function () { off = true; var h = el.offsetHeight; document.removeEventListener('input', say, true); el.remove(); st.remove(); shift(-h); });
        acts.appendChild(b); acts.appendChild(n); el.appendChild(p); el.appendChild(acts);
        document.body.insertBefore(el, document.body.firstChild); shift(el.offsetHeight);
        try { document.documentElement.style.setProperty('--sp-upd-h', el.offsetHeight + 'px'); } catch (e) {} /* the portal sign-in screen pins its theme button to the screen top: it moves down by the strip's height */
        setTimeout(say, 60); /* filled a moment after it is in the page, so screen readers announce it */
        document.addEventListener('input', say, true); window.addEventListener('resize', size);
      };
      sw.addEventListener('controllerchange', function () { if (!had) { had = true; return; } bar(); }); /* the first worker taking control is the install, not an update */
      sw.register('/sw.js').then(function (reg) {
        document.addEventListener('visibilitychange', function () {
          if (document.visibilityState !== 'visible' || Date.now() - last < GAP) return;
          last = Date.now(); try { var u = reg.update(); if (u && u['catch']) u['catch'](function () {}); } catch (e) {}
        });
      }, function () {});
    } catch (e) {}
  })();

  /* theme: follows the system until the visitor picks one; the pick is kept in localStorage "sp-theme" */
  (function () {
    var b = $('themeb'), mq = mm('(prefers-color-scheme: dark)');
    if (!b) return;
    function now() { var t = root.getAttribute('data-theme'); if (t === 'light' || t === 'dark') return t; return mq && mq.matches ? 'dark' : 'light'; }
    function sync() {
      var l = now() === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'; b.setAttribute('aria-label', l); b.title = l;
      try { document.dispatchEvent(new Event('sp-theme')); } catch (e) {}
    }
    b.hidden = false;
    b.addEventListener('click', function () { var n = now() === 'dark' ? 'light' : 'dark'; root.setAttribute('data-theme', n); try { localStorage.setItem('sp-theme', n); } catch (e) {} sync(); });
    if (mq && mq.addEventListener) mq.addEventListener('change', sync);
    sync();
  })();

  /* small-screen menu: a details element, so it also opens without this script */
  (function () {
    var m = $('menu');
    if (!m) return;
    m.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('a')) m.open = false; });
    document.addEventListener('click', function (e) { if (m.open && !m.contains(e.target)) m.open = false; });
    m.addEventListener('focusout', function (e) { if (m.open && e.relatedTarget && !m.contains(e.relatedTarget)) m.open = false; });
    m.addEventListener('keydown', function (e) { if (e.key === 'Escape' && m.open) { m.open = false; m.querySelector('summary').focus(); } });
    /* r41: an in-page link always closes the menu, however it was followed */
    window.addEventListener('hashchange', function () { m.open = false; });
  })();

  /* the header has no background over the picture, and gets one below it */
  (function () {
    var o = d.querySelector('.open');
    if (!o || !hasIO) { d.body.classList.add('past'); return; }
    new IntersectionObserver(function (e) { d.body.classList.toggle('past', !e[e.length - 1].isIntersecting); }, { rootMargin: '-70px 0px 0px 0px' }).observe(o);
  })();

  /* printing: every answer is opened, so nothing is left out */
  window.addEventListener('beforeprint', function () { all('details:not(.menu)').forEach(function (x) { x.open = true; }); });

  /* a guide's contents: the part being read is marked */
  (function () {
    var links = all('.stops a'); if (!links.length || !hasIO) return;
    var seen = {}, io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { seen[e.target.id] = e.isIntersecting; });
      var on = null; links.forEach(function (a) { if (!on && seen[a.hash.slice(1)]) on = a; });
      if (on) links.forEach(function (a) { if (a === on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    }, { rootMargin: '-90px 0px -45% 0px' });
    links.forEach(function (a) { var s = $(a.hash.slice(1)); if (s) io.observe(s); });
  })();

  /* wide tables: a line above says they move, and the right edge fades until the end is reached */
  (function () {
    var t = all('.tw'); if (!t.length) return;
    var hints = t.map(function (x) {
      var h = d.createElement('p'); h.className = 'tw-hint'; h.hidden = true; h.setAttribute('aria-hidden', 'true');
      h.textContent = 'Swipe the table sideways to see every column.'; x.parentNode.insertBefore(h, x);
      x.addEventListener('scroll', function () { x.classList.toggle('tw-end', x.scrollLeft + x.clientWidth >= x.scrollWidth - 2); }, { passive: true });
      return h;
    });
    var pend = false;
    function check() { pend = false; t.forEach(function (x, i) { var more = x.scrollWidth > x.clientWidth + 1; x.classList.toggle('tw-more', more); hints[i].hidden = !more; x.classList.toggle('tw-end', more && x.scrollLeft + x.clientWidth >= x.scrollWidth - 2); }); }
    check(); window.addEventListener('resize', function () { if (!pend) { pend = true; window.requestAnimationFrame(check); } });
  })();

  /* Sam listens: he nods when a question is opened (Questions) */
  (function () { var s = d.querySelector('.place .sam-live'); all('.faq details').forEach(function (x) { x.addEventListener('toggle', function () { if (x.open && s && window.SamLive) window.SamLive.play(s, 'nod'); }); }); })();
})();
