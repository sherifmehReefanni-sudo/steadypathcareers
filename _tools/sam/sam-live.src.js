/* Sam live (Dec 9, 2026). Markup for a script-built screen (one download, the still only without JavaScript):
     <span class="sam-live" data-pose="hold" data-move="tick" data-ticks="1" style="width:64px">
       <noscript><img src="/img/sam/sam-hold.svg" alt="" width="64" height="94"></noscript></span>
   or with the rigged SVG from img/sam/live/ already inside the span (no download at all). A span holding a sized still
   <img> also works: the SVG takes over the img's class, style, width and height, so the box does not change.
   After building a screen by script, call SamLive.scan(screen) (cheap, safe to repeat). SamLive.play(el, 'cheer')
   plays a move when something real happens; it upgrades the span first if needed and waits while Sam is off screen or
   the tab is hidden. data-move plays once when he first comes into view. A move ends in the still pose, then
   data-blinks blinks (default 1, at most 3), then he is still. Decorative unless data-label="..." names him.
   IDLE (optional, off by default, the owner's choice): data-idle="on" adds a faint breath and irregular blinks, at most
   30 s of on-screen time per appearance or move: it pauses (does not restart) while he is out of view or the tab is
   hidden, resumes where it was, and once used up he is still until the next move (CSS animations, no timers).
   No timers: CSS animations run the moves; the end of the span's clock animation (sam-k) moves him on.
   Out of view: a running move resets and plays when he is back. Hidden tab: paused. Reduced motion: never moves.
   No list of elements is kept: each Sam has its own observer, dropped when he leaves the page.
   PLACING SAM WHERE A STILL ALREADY STANDS (the site's pattern): wrap the existing <img> in
     <span class="sam-live sam-c" data-pose="wave" data-move="wave" data-once="home-close"><img ...></span>
   sam-c gives the span no box of its own (display: contents), so the page's sizing of the img applies unchanged and
   nothing shifts; the SVG takes over the img's class, style, width and height. data-once="key" plays the data-move
   at most once per page view, even when a script rebuilds the screen. data-timing="focus" plays the move at its full
   length (only where Sam is the focus of the moment, never beside body text). Under reduced motion, or if this script
   never runs, the img stays exactly as it is.
   Moves and timings: _tools/sam/moves.js (built into assets/sam-live.css). */
(function (w, d) {
  var mq = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : { matches: true };
  var cs = d.currentScript, got = {}, once = {};
  var S = w.SamLive = { calm: false, play: play, stop: stop, scan: scan,
    base: cs && cs.src ? cs.src.replace(/assets\/[^\/]*$/, 'img/sam/live/') : '/img/sam/live/', q: cs && cs.src.split('?')[1] };
  function still() { return S.calm || mq.matches || !w.IntersectionObserver; }
  function at(el, k) { return el.getAttribute('data-' + k); }
  function box(el) { return el && el.closest ? el.closest('.sam-live') : null; }
  function each(f) { [].forEach.call(d.querySelectorAll('.sam-live'), function (el) { if (el._sam === 2) f(el); }); }
  function clear(el) { el.className = el.className.replace(/(^|\s)(m-\S+|sam-hold)/g, ''); el._m = null; }
  function known(el, m) {
    return /^[a-z-]+$/.test(m) && (' ' + getComputedStyle(el).getPropertyValue('--sam-moves') + ' ').indexOf(' ' + m + ' ') >= 0;
  }
  function start(el, m) { clear(el); void el.offsetWidth; el.classList.add('m-' + m); el._m = m; }
  function play(el, m) {
    el = box(el);
    m = m || (el && at(el, 'move'));
    if (!el || !m || still() || !known(el, m)) return false;
    if (el._sam !== 2 && !up(el)) return false;
    el._idled = 0;
    el._next = m;
    if (el._sam === 2) {
      ticks(el);
      if (el._in && !d.hidden) { el._next = null; start(el, m); if (at(el, 'once')) once[at(el, 'once')] = 1; }
    }
    return true;
  }
  function stop(el) { el = box(el); if (el) { clear(el); el._next = null; } }
  function seen(es) {
    es.forEach(function (e) {
      var el = box(e.target);
      if (!el.isConnected) { if (el._io) el._io.disconnect(); el._io = null; el._sam = 3; clear(el); return; } /* one batch can hold two entries for him */
      el._in = e.isIntersecting;
      if (!el._in) {
        if (el._m === 'idle') el.classList.add('sam-hold');
        /* an unfinished move plays again when he is back, unless data-once: then the start was its one play */
        else { if (el._m && el._m !== 'blinks' && !at(el, 'once')) el._next = el._m; clear(el); }
      } else if (el._next) play(el, el._next);
      else if (el._m === 'idle') el.classList.toggle('sam-hold', d.hidden);
      else idle(el);
    });
  }
  function ended(ev) {
    var el = ev.currentTarget, m = el._m, n;
    if (ev.target !== el || ev.animationName !== 'sam-k') return;
    clear(el);
    if (m === 'idle') { el._idled = 1; return; }
    n = Math.min(3, Math.max(0, parseInt(at(el, 'blinks') || '1', 10) || 0));
    if (m !== 'blinks' && m !== 'blink' && n && el.querySelector('.s-lids')) {
      el.style.setProperty('--sam-b', n);
      start(el, 'blinks');
    } else idle(el);
  }
  /* the idle runs once (30 s) per appearance or move; leaving view before it ends lets it run again on return */
  function idle(el) {
    if (at(el, 'idle') === 'on' && !el._idled && !el._m && el._in && !d.hidden && !still()) start(el, 'idle');
  }
  function ticks(el) {
    var max = el.querySelectorAll('.s-tick').length, v = parseInt(at(el, 'ticks'), 10);
    if (max) el.setAttribute('data-ticks', isNaN(v) ? max : Math.max(0, Math.min(max, v)));
  }
  function ready(el) {
    var s = el.querySelector('svg'), label = at(el, 'label');
    s.removeAttribute('role'); s.removeAttribute('aria-label'); s.removeAttribute('aria-hidden');
    if (label) { s.setAttribute('role', 'img'); s.setAttribute('aria-label', label); } else s.setAttribute('aria-hidden', 'true');
    s.setAttribute('focusable', 'false');
    ticks(el);
    if (el._next === undefined) el._next = once[at(el, 'once')] ? null : at(el, 'move');
    el._sam = 2;
    el.addEventListener('animationend', ended);
    if (w.IntersectionObserver) (el._io = new IntersectionObserver(seen, { threshold: 0.5 })).observe(el.classList.contains('sam-c') ? s : el);
  }
  function up(el) {
    if (el._sam === 1 || el._sam === 2) return true;
    if (el.querySelector('svg.sam-rig')) { ready(el); return true; }
    if (still() && el.querySelector('img')) return false;
    var pose = at(el, 'pose'), rows = at(el, 'rows');
    if (!pose && !at(el, 'src')) return false;
    /* the poses carry the script's own ?v=, so new art arrives with a new script version */
    var src = at(el, 'src') || S.base + 'sam-' + pose + (rows ? '-' + rows : '') + '.svg' + (S.q ? '?' + S.q : '');
    el._sam = 1;
    (got[src] = got[src] || fetch(src).then(function (r) { return r.ok ? r.text() : ''; })).then(function (t) {
      if (t.indexOf('sam-rig') < 0) { delete got[src]; el._sam = 0; return; }
      var img = el.querySelector('img'), a = ['class', 'style', 'width', 'height'], s, i;
      if (img) img = a.map(function (k) { return img.getAttribute(k); });
      el.innerHTML = t;
      s = el.querySelector('svg');
      if (img) {
        for (i = 0; i < 4; i++) if (img[i] != null) s.setAttribute(a[i], img[i]);
        s.classList.add('sam-rig', 'sam-own');
      }
      ready(el);
    }, function () { delete got[src]; el._sam = 0; });
    return true;
  }
  function scan(root) { [].forEach.call((root || d).querySelectorAll('.sam-live'), up); }
  d.addEventListener('visibilitychange', function () {
    each(function (el) {
      el.classList.toggle('sam-hold', !!el._m && (d.hidden || !el._in));
      if (!d.hidden && el._in && el._next) play(el, el._next);
      else if (!d.hidden) idle(el);
    });
  });
  if (mq.addEventListener) mq.addEventListener('change', function () { if (mq.matches) each(clear); });
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { scan(); });
  else scan();
})(window, document);
