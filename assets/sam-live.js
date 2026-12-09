/* Sam live (Dec 9, 2026). <span class="sam-live" data-pose="hold" data-move="tick" data-ticks="1"><img ...still...></span>
   is upgraded to the rigged inline SVG (img/sam/live/sam-<pose>.svg, or one already inside the span). data-move plays once
   when he first comes into view; SamLive.play(el, 'cheer') plays a move when something real happens. A move ends in the
   still pose, then up to data-blinks blinks (default 2, at most 3), then he is still.
   No timers: CSS animations run the moves, and the end of the container's clock animation (sam-k) moves him on.
   Out of view: a running move is reset and plays when he is back. Hidden tab: paused. Reduced motion: never moves.
   Moves and timings: _tools/sam/moves.js (built into assets/sam-live.css). */
(function (w, d) {
  var mq = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : { matches: true };
  var io = w.IntersectionObserver && new IntersectionObserver(seen, { threshold: 0.5 });
  var cs = d.currentScript, all = [];
  var S = w.SamLive = { calm: false, play: play, stop: stop, scan: scan,
    base: cs && cs.src ? cs.src.replace(/assets\/[^\/]*$/, 'img/sam/live/') : '/img/sam/live/' };
  function still() { return S.calm || mq.matches || !io; }
  function box(el) { return el && el.closest ? el.closest('.sam-live') : null; }
  function clear(el) {
    el.className = el.className.replace(/(^|\s)(m-\S+|sam-hold)/g, '');
    el._m = null;
  }
  function start(el, m) { clear(el); void el.offsetWidth; el.classList.add('m-' + m); el._m = m; }
  function play(el, m) {
    el = box(el);
    if (!el) return false;
    m = m || el.getAttribute('data-move');
    if (!m || still()) return false;
    el._next = m;
    if (el._sam === 2 && el._in && !d.hidden) { el._next = null; start(el, m); }
    return true;
  }
  function stop(el) { el = box(el); if (el) { clear(el); el._next = null; } }
  function seen(es) {
    es.forEach(function (e) {
      var el = e.target;
      el._in = e.isIntersecting;
      if (!el._in) { if (el._m && el._m !== 'blinks') el._next = el._m; clear(el); }
      else if (el._next) play(el, el._next);
    });
  }
  function ended(ev) {
    var el = ev.currentTarget, m = el._m, n;
    if (ev.target !== el || ev.animationName !== 'sam-k') return;
    clear(el);
    n = Math.min(3, Math.max(0, parseInt(el.getAttribute('data-blinks') || '2', 10) || 0));
    if (m !== 'blinks' && m !== 'blink' && n && el.querySelector('.s-lids')) {
      el.style.setProperty('--sam-b', n);
      start(el, 'blinks');
    }
  }
  function ready(el) {
    var s = el.querySelector('svg');
    s.setAttribute('focusable', 'false');
    el._sam = 2;
    el.addEventListener('animationend', ended);
    if (el.getAttribute('data-move') && el._next === undefined) el._next = el.getAttribute('data-move');
    all.push(el);
    if (io) io.observe(el);
  }
  function up(el) {
    if (el._sam) return;
    el._sam = 1;
    if (el.querySelector('svg.sam-rig')) return ready(el);
    var img = el.querySelector('img'), alt = img ? img.alt : '';
    fetch(el.getAttribute('data-src') || S.base + 'sam-' + el.getAttribute('data-pose') + '.svg').then(function (r) {
      return r.ok ? r.text() : '';
    }).then(function (t) {
      if (t.indexOf('sam-rig') < 0) { el._sam = 0; return; }
      el.innerHTML = t;
      var s = el.querySelector('svg');
      if (alt) s.setAttribute('aria-label', alt);
      else { s.removeAttribute('role'); s.removeAttribute('aria-label'); s.setAttribute('aria-hidden', 'true'); }
      ready(el);
    }, function () { el._sam = 0; });
  }
  function scan(root) { [].forEach.call((root || d).querySelectorAll('.sam-live'), up); }
  d.addEventListener('visibilitychange', function () {
    all.forEach(function (el) {
      el.classList.toggle('sam-hold', d.hidden && !!el._m);
      if (!d.hidden && el._in && el._next) play(el, el._next);
    });
  });
  if (mq.addEventListener) mq.addEventListener('change', function () { if (mq.matches) all.forEach(clear); });
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { scan(); });
  else scan();
})(window, document);
