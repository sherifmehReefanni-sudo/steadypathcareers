/* Sam live, in 3D (Dec 22, 2026; the flat, SVG-drawn version it replaces is in git before that date).
   Built into assets/sam-live.js by build.mjs. This small file decides when Sam plays; assets/sam3d.js draws him.
   PLACING SAM: wrap a still image of him, sized by the page, in
     <span class="sam-live sam-c" data-pose="wave" data-move="wave" data-once="home-close"><img src="/img/sam/3d/sam-wave.webp" ...></span>
   sam-c gives the span no box of its own (display: contents), so the page's sizing of the img applies unchanged. When the 3D
   Sam is ready, his canvas takes over the img's class, style, width and height in the same pose, so nothing shifts.
   After building a screen by script, call SamLive.scan(screen) (cheap, safe to repeat). SamLive.play(el, 'cheer') plays a move
   when something real happens; it waits while Sam is loading, off screen or the tab is hidden.
     data-pose    the still he starts from: wave cheer think check hold point rest shrug
     data-move    plays once when he first comes into view (see --sam-moves in sam-live.css for the list)
     data-once    a key: that data-move plays at most once per page view, even when a script rebuilds the screen
     data-timing  "focus" plays the move at its full length (only where Sam is the focus, never beside body text)
     data-blinks  blinks after a move (default 1, at most 3)
     data-ticks   how many ticks his clipboard shows (0 to 2, default 2)
     data-idle    "on": after his move he breathes, looks around and fidgets for at most 30 s of on-screen time per appearance
                  or move, then he is still. A Sam 90 px or wider also looks toward the mouse while it moves (not under reduced motion).
     data-label   names him for screen readers; without it he is decorative
   SamLive.sheet(el, svg, 'Pay lookup') puts a page's own icon and a name on his clipboard in place of the ticks (the "present" move holds it up).
   WHAT IT COSTS: sam3d.js and sam3d.bin (about 660 KB together, compressed) are fetched only when a Sam is near the screen,
   after the page has finished loading, and are then kept by the browser and the service worker for every other page.
   THE STILL STAYS, and nothing is fetched, with reduced motion, data saver, a slow connection or very little memory (where the browser
   tells us; Safari and Firefox do not), no graphics chip,
   or no JavaScript. If the 3D view fails later, the still comes back.
   window.SAM_SOFT = true (the site checks set it) allows drawing without a graphics chip.
   No timers here: a CSS animation on the span (sam-k) is the clock for every move. Out of view: a running move resets and plays
   when he is back. Hidden tab: paused. Each Sam has its own observers, dropped when he leaves the page. */
(function (w, d) {
  var mq = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : { matches: true };
  var cs = d.currentScript, once = {}, kept = {}, stage = null, loading = null, off = false, wait = [], live = [];
  var S = w.SamLive = { calm: false, play: play, stop: stop, scan: scan, sheet: sheet, state: function () { return stage ? stage.stats() : off ? 'off' : loading ? 'loading' : 'idle'; },
    base: cs && cs.src ? cs.src.replace(/[^\/]*$/, '') : '/assets/', q: cs && cs.src.split('?')[1] };
  function still() { return S.calm || mq.matches || !w.IntersectionObserver; }
  function at(el, k) { return el.getAttribute('data-' + k); }
  function box(el) { return el && el.closest ? el.closest('.sam-live') : null; }
  function each(f) { [].forEach.call(d.querySelectorAll('.sam-live'), function (el) { if (el._sam === 2) f(el); }); }
  function clear(el) { el.className = el.className.replace(/(^|\s)(m-\S+|sam-hold)/g, ''); el._m = null; }
  function halt(el) { clear(el); if (el._g) el._g.stop(); }
  function known(el, m) {
    return /^[a-z-]+$/.test(m) && (' ' + getComputedStyle(el).getPropertyValue('--sam-moves') + ' ').indexOf(' ' + m + ' ') >= 0;
  }
  /* a phone on data saver, a slow line or very little memory keeps the still */
  function able() {
    var n = w.navigator || {}, c = n.connection || {};
    return !off && !!w.DecompressionStream && !!w.WebGL2RenderingContext && !c.saveData && !/2g|3g/.test(c.effectiveType || '') && !(n.deviceMemory && n.deviceMemory <= 2);
  }
  function start(el, m) {
    var late = el.classList.contains('sp-late') ? (parseFloat(el.style.getPropertyValue('--sp-late')) || 0) / 1000 : 0;
    clear(el); void el.offsetWidth; el.classList.add('m-' + m); el._m = m;
    if (m === 'idle') el._g.idle(true); else el._g.play(m, at(el, 'timing') === 'focus', late);
  }
  function play(el, m) {
    el = box(el);
    m = m || (el && at(el, 'move'));
    if (!el || !m || still() || !known(el, m)) return false;
    if (el._sam !== 2 && !up(el)) return false;
    el._idled = 0;
    el._next = m;
    if (el._sam === 2 && el._in && !d.hidden) { el._next = null; start(el, m); if (at(el, 'once')) once[at(el, 'once')] = 1; }
    return true;
  }
  /* a drawing for his clipboard: kept until he is live, then drawn */
  function sheet(el, svg, name) {
    el = box(el); if (!el || !svg) return;
    var s = svg.cloneNode(true), im = new Image();
    s.setAttribute('width', 96); s.setAttribute('height', 96); s.setAttribute('style', 'color:#17233f'); el._name = name;
    im.onload = function () { if (el._name !== name) return; el._sheet = function (g, w, h) {
      g.fillStyle = '#fffaf0'; g.fillRect(0, 0, w, h); g.drawImage(im, (w - 96) / 2, 30, 96, 96); g.fillStyle = '#17233f'; g.textAlign = 'center'; g.font = '800 25px Overpass,system-ui,sans-serif';
      var a = name.replace(/^Laid off\? /, '').split(' '), l = [''], i; for (i = 0; i < a.length; i++) { if (l[l.length - 1] && g.measureText(l[l.length - 1] + ' ' + a[i]).width > w - 14) l.push(''); l[l.length - 1] += (l[l.length - 1] ? ' ' : '') + a[i]; }
      for (i = 0; i < l.length; i++) g.fillText(l[i], w / 2, 160 + i * 27 - (l.length > 1 ? 8 : 0)); }; if (el._sam === 2) el._g.sheet(el._sheet); };
    im.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(s));
  }
  function stop(el) { el = box(el); if (el) { halt(el); el._next = null; } }
  /* he left the page: let go of everything, the kept entry for his data-once key included */
  function drop(el) {
    var k = at(el, 'once'), n = live.indexOf(el);
    if (n >= 0) live.splice(n, 1);
    if (k && kept[k] === el) delete kept[k];
    if (el._io) el._io.disconnect(); if (el._near) el._near.disconnect(); el._io = el._near = null; el._sam = 3; clear(el); if (el._g) el._g.remove(); }
  function seen(es) {
    es.forEach(function (e, i) {
      /* a busy page can report "in" and "out" together: only the last word counts, or his one play is spent unseen */
      if (es.slice(i + 1).some(function (x) { return x.target === e.target; })) return;
      var el = box(e.target);
      if (!el.isConnected) { drop(el); return; }
      el._in = e.isIntersecting;
      el._g.show(el._in);
      if (!el._in) {
        if (el._m === 'idle') el.classList.add('sam-hold');
        /* an unfinished move plays again when he is back, unless data-once: then the start was its one play */
        else { if (el._m && el._m !== 'blinks' && !at(el, 'once')) el._next = el._m; halt(el); }
      } else if (el._next) play(el, el._next);
      else if (el._m === 'idle') el.classList.toggle('sam-hold', d.hidden);
      else idle(el);
    });
  }
  function ended(ev) {
    var el = ev.currentTarget, m = el._m, n;
    if (ev.target !== el || ev.animationName !== 'sam-k') return;
    if (m === 'blinks' && --el._b > 0) { start(el, 'blinks'); return; }
    clear(el);
    el._g.end();
    if (m === 'idle') { el._idled = 1; return; }
    n = Math.min(3, Math.max(0, parseInt(at(el, 'blinks') || '1', 10) || 0));
    if (m !== 'blinks' && m !== 'blink' && n) { el._b = n; start(el, 'blinks'); } else idle(el);
  }
  /* the idle runs once (30 s) per appearance or move */
  function idle(el) {
    if (at(el, 'idle') === 'on' && !el._idled && !el._m && el._in && !d.hidden && !still()) start(el, 'idle');
  }
  function ticks(el) { var v = parseInt(at(el, 'ticks'), 10); return isNaN(v) ? 2 : Math.max(0, Math.min(2, v)); }
  /* swap the still for his canvas, in the same box and the same pose */
  function ready(el) {
    if (off) { el._sam = 0; return; }
    var img = el.querySelector('img'), c = d.createElement('canvas'), label = at(el, 'label'), key = at(el, 'once'), was = key && kept[key];
    ['class', 'style'].forEach(function (k) { var v = img && img.getAttribute(k); if (v != null) c.setAttribute(k, v); });
    if (img) { c.classList.add('sam-own'); if (img.getAttribute('width')) c.style.setProperty('--sam-w', img.getAttribute('width') + 'px'); }
    c.width = 320; c.height = 470;
    if (label) { c.setAttribute('role', 'img'); c.setAttribute('aria-label', label); } else c.setAttribute('aria-hidden', 'true');
    if (img) img.replaceWith(c); else el.appendChild(c);
    try {
      el._g = stage.add(c, at(el, 'pose') || 'hold', { ticks: ticks(el), from: was && !was.isConnected ? was._g : null, fail: function () { back(el, c, img); } });
    } catch (e) { back(el, c, img); return; }
    if (el._sheet) el._g.sheet(el._sheet);
    if (key) kept[key] = el;
    live.push(el);
    if (el._next === undefined) el._next = once[key] ? null : at(el, 'move');
    el._sam = 2;
    el.addEventListener('animationend', ended);
    (el._io = new IntersectionObserver(seen, { threshold: 0.5 })).observe(c);
  }
  /* the 3D view stopped working: the still comes back, for good */
  function back(el, c, img) { var n = live.indexOf(el); if (n >= 0) live.splice(n, 1); off = true; clear(el); if (el._io) el._io.disconnect(); el._io = null; el._sam = 0; if (img && c.parentNode) c.replaceWith(img); }
  /* asked before anything is downloaded: can this device draw 3D with its graphics chip? */
  function chip() {
    try {
      var g = d.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: !w.SAM_SOFT }), x = g && g.getExtension('WEBGL_lose_context'), i, name;
      if (!g) return false;
      /* some browsers draw 3D on the main processor and do not say so; the renderer's name does */
      i = g.getExtension('WEBGL_debug_renderer_info');
      name = String(g.getParameter(i ? i.UNMASKED_RENDERER_WEBGL : g.RENDERER));
      if (x) x.loseContext();
      return !!w.SAM_SOFT || !/swiftshader|llvmpipe|softpipe|software|basic render/i.test(name);
    } catch (e) { return false; }
  }
  function load() {
    if (loading) return;
    if (!chip()) { off = true; wait.splice(0).forEach(function (el) { el._sam = 0; }); return; }
    loading = 1;
    var go = function () {
      var q = S.q ? '?' + S.q : '';
      Promise.all([import(S.base + 'sam3d.js' + q), fetch(S.base + 'sam3d.bin' + q)]).then(function (r) {
        if (!r[1].ok) throw 0;
        return r[0].readParts(r[1]).then(function (D) {
          var big = 0; [].forEach.call(d.querySelectorAll('.sam-live img, .sam-live canvas'), function (i) { big = Math.max(big, i.clientHeight); });
          return r[0].createStage(D, { shadows: big >= 180, soft: !!w.SAM_SOFT, still: still });
        }).then(function (st) {
          stage = st;
          wait.splice(0).forEach(function (el) { if (el.isConnected) ready(el); else el._sam = 0; });
        });
      }).catch(function () { off = true; wait.splice(0).forEach(function (el) { el._sam = 0; }); });
    };
    if (d.readyState === 'complete') go(); else w.addEventListener('load', go);
  }
  function up(el) {
    if (el._sam === 1 || el._sam === 2) return true;
    if (el._sam === 3) return false;
    if (still() || !able()) return false;
    el._sam = 1;
    if (stage) { ready(el); return el._sam === 2; }
    /* fetch him only once he is near the screen */
    (el._near = new IntersectionObserver(function (es) {
      if (!el.isConnected) { drop(el); return; }
      if (!es.some(function (e) { return e.isIntersecting; })) return;
      el._near.disconnect(); el._near = null;
      if (stage || off) ready(el); else { wait.push(el); load(); }
    }, { rootMargin: '300px' })).observe(el.querySelector('img') || el);
    return true;
  }
  function scan(root) {
    [].forEach.call((root || d).querySelectorAll('.sam-live'), up);
    /* a screen rebuilt by script: an observer does not report a Sam that was removed while off screen, so look */
    live.slice().forEach(function (el) { if (!el.isConnected) drop(el); });
  }
  d.addEventListener('visibilitychange', function () {
    each(function (el) {
      el.classList.toggle('sam-hold', !!el._m && (d.hidden || !el._in));
      if (!d.hidden && el._in && el._next) play(el, el._next);
      else if (!d.hidden) idle(el);
    });
  });
  if (mq.addEventListener) mq.addEventListener('change', function () { if (mq.matches) each(halt); });
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { scan(); });
  else scan();
})(window, document);
