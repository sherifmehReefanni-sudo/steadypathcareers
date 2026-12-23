/* Steady Path Careers home page (Dec 22, 2026). Every job, posting, person and number in this file is a made-up sample.
   The page works without assets/road.js: this file runs every control, and tells the road (window.SPRoad) when there is one. */
(function () {
  'use strict';

  /* Welcome video. While WELCOME_VIDEO is empty, the "Watch how it works" line stays hidden. Set it to the mp4 path and, if you
     have one, WELCOME_POSTER to a still image, and it appears. */
  var WELCOME_VIDEO = '/media/welcome-r55.mp4';
  var WELCOME_POSTER = '/media/welcome-r55-poster.jpg';
  /* the video's length as words */
  var WELCOME_LENGTH = '1 minute 6 seconds';
  var WELCOME_CAPTIONS = '/media/welcome-r55.vtt';

  var root = document.documentElement;
  function $(id) { return document.getElementById(id); }
  function all(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function mm(q) { try { return window.matchMedia(q); } catch (e) { return null; } }
  var rm = mm('(prefers-reduced-motion: reduce)'), still = !!(rm && rm.matches);
  var hasIO = 'IntersectionObserver' in window;

  /* r43: the service worker and its updates. An installed app left open checks for a new release when it comes back into view
     (at most once in 30 minutes). When a new worker takes over a page that an older one was already running, nothing reloads
     under the person: a strip at the top of the page offers Refresh or Not now. Never on first install. With unsent text in a field, the bar says so.
     This block is the same in assets/site.js and assets/home.js. */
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

  /* sample jobs at the "No posted pay, no job" stop: pick a level, then Pass or Yes. On the live road the pay is the number standing
     in the hills; without it, the pay is on the page */
  (function () {
    var box = $('deck'), note = $('deckNote'), n = 0, lvl = 'pro';
    if (!box) return;
    var DECKS = {
      hourly: [['Warehouse Associate', '$21 to $24 per hour', 'Example Logistics, Edison, NJ', 'Day shift, weekdays. About 20 minutes from home.'],
        ['Front Desk Coordinator', '$20 to $23 per hour', 'Sample Dental Group, Freehold, NJ', 'You already run a busy front desk. Benefits start day one.'],
        ['Pharmacy Technician', '$22 to $26 per hour', 'Demo Health, Staten Island, NY', 'Your certification is listed as required. Full-time, set schedule.']],
      pro: [['Account Manager', '$78,000 to $92,000', 'Sample Insurance Partners, Roseland, NJ', 'Your book-of-business experience matches the first three requirements.'],
        ['Office Manager', '$62,000 to $72,000', 'Example Co., Red Bank, NJ', 'You ran the front office for a busy practice. About 15 minutes from home.'],
        ['Staff Accountant', '$70,000 to $82,000', 'Demo Manufacturing, remote in NJ', 'Month-end close and reconciliations are the core of the role, and of your resume.']],
      exec: [['Director of Operations', '$165,000 to $190,000', 'Example Health Network, Newark, NJ', 'Multi-site operations and a P&L of similar size to the one you ran.'],
        ['VP, Client Services', '$210,000 to $240,000', 'Sample Financial Group, New York, NY', 'You built and led a 40-person client team. Base pay is posted.'],
        ['Head of Finance', '$180,000 to $205,000', 'Demo Software, remote in NY', 'Reports to the CEO. Your audit and fundraising work lines up.']]
    };
    function show(quiet) {
      var j = DECKS[lvl][n % 3];
      $('samplePay').textContent = j[1]; $('sampleTitle').textContent = j[0]; $('sampleCo').textContent = j[2]; $('sampleWhy').textContent = j[3];
      if (!quiet && window.SPRoad) window.SPRoad.sample({ pay: j[1] });
    }
    function answer(yes) {
      var name = DECKS[lvl][n % 3][0];
      if (window.SPRoad) window.SPRoad.answer(yes);
      note.textContent = yes ? 'Yes to ' + name + '. Your tailored resume and cover letter would usually arrive in your portal within 1 to 2 business days.'
        : 'Passed on ' + name + '. In your portal you can tell us why.';
      n++; show();
    }
    $('bYes').onclick = function () { answer(true); };
    $('bNo').onclick = function () { answer(false); };
    function setLevel(v) { lvl = v; n = 0; all('.seg button').forEach(function (x) { x.setAttribute('aria-pressed', x.getAttribute('data-lvl') === v ? 'true' : 'false'); }); }
    all('.seg button').forEach(function (b) { b.onclick = function () { setLevel(b.getAttribute('data-lvl')); show(); note.textContent = 'Sample jobs, made up. Try Pass or Yes.'; try { localStorage.setItem('sp-level', lvl); } catch (e) {} }; });
    try { var sv = localStorage.getItem('sp-level'); if (sv && DECKS[sv]) setLevel(sv); } catch (e) {}
    show(true);
  })();

  /* checker demo: three made-up postings. The checks tick off one at a time (all at once for reduced motion). On the live road the
     posting rides up to Sam, and the answer shows as his stamp lands. */
  (function () {
    var ol = $('tSteps'), v = $('tVerdict'), hold = document.querySelector('.ticket');
    if (!ol) return;
    var CH = ['The employer\'s own posting', 'Pay stated by the employer', 'Still open', 'In your area, or remote for your state', 'Pay that can reach your floor'];
    var POSTS = [
      { t: 'Customer Success Manager', m: 'Example Co., Morristown, NJ', pay: '$85,000 to $98,000 a year', r: [[1, 'Found on the company careers page.'], [1, '$85,000 to $98,000 per year.'], [1, 'Open and taking applications.'], [1, 'Hybrid, about 35 minutes from home.'], [1, '$85,000 to $98,000. Your floor is $80,000.']], v: 'Passed. Sent to your portal with the pay and why it fits.' },
      { t: 'Sales Associate', m: 'Sample Retail Group, Paramus, NJ', pay: 'No pay posted', r: [[1, 'Found on the company careers page.'], [0, 'The posting says "competitive pay" and gives no number.']], v: 'Not sent. No pay posted, so it never reaches you.' },
      { t: 'Operations Analyst', m: 'Demo Partners, Jersey City, NJ', pay: '$72,000 to $84,000 a year', r: [[1, 'Found on the company careers page.'], [1, '$72,000 to $84,000 per year.'], [0, 'The employer\'s page says the job is no longer accepting applications. The job board copy was still up.']], v: 'Not sent. The job board still listed it, but the employer had closed it.' }];
    var timers = [], started = false, turn = 0;
    function run(i, now) {
      timers.forEach(clearTimeout); timers = [];
      var mine = ++turn, p = POSTS[i], ok = p.r.every(function (x) { return x[0]; }), road = window.SPRoad;
      $('tTitle').textContent = p.t; $('tMeta').textContent = p.m; $('tPay').textContent = p.pay; v.className = 'verdict'; v.textContent = 'Checking';
      ol.innerHTML = CH.map(function (c, k) { return '<li><i>' + (k + 1) + '</i><div><b>' + esc(c) + '</b><small>Not checked yet</small></div></li>'; }).join('');
      var li = ol.children, slow = (now || still) ? 0 : 480;
      if (!now && road) road.check({ t: p.t, co: p.m.replace(/, NJ$/, ''), pay: p.pay.replace(' a year', ''), has: /\$/.test(p.pay) });
      function verdict() { if (mine !== turn) return; v.className = 'verdict ' + (ok ? 'pass' : 'fail'); v.textContent = p.v; }
      function step(k) {
        var r = p.r[k];
        li[k].className = 'on ' + (r[0] ? 'pass' : 'fail');
        li[k].querySelector('i').textContent = r[0] ? '\u2713' : '\u2715';
        li[k].querySelector('small').textContent = r[1];
        if (k === p.r.length - 1) { for (var n = k + 1; n < li.length; n++) li[n].querySelector('small').textContent = 'Not checked. The posting was already out.'; if (!now && window.SPRoad) window.SPRoad.verdict(ok, verdict); else verdict(); }
      }
      p.r.forEach(function (r, k) { if (slow) timers.push(setTimeout(function () { step(k); }, (road ? 500 : 0) + slow * (k + 1))); else step(k); });
    }
    all('.post').forEach(function (b) {
      b.onclick = function () { started = true; all('.post').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }); run(+b.getAttribute('data-p')); };
    });
    run(0, true);
    /* the first posting is checked when Sam reaches the gate (live), or when the list comes into view */
    window.addEventListener('sp-gate', function () { if (!started) { started = true; run(0); } });
    if (hasIO && !still) {
      var io = new IntersectionObserver(function (en) { if (!en[0].isIntersecting || root.classList.contains('road')) return; io.disconnect(); if (!started) { started = true; hold.style.minHeight = hold.offsetHeight + 'px'; run(0); setTimeout(function () { hold.style.minHeight = ''; }, 3200); } }, { threshold: .4 });
      io.observe(hold);
    }
  })();

  /* the header has no background over the road, and gets one below it. Until the live road takes over, this also shows the stop the
     reader is at. Two observers, no scroll listener. */
  (function () {
    var rest = document.querySelector('.rest'), stops = all('.stop');
    if (!hasIO || !rest) return;
    new IntersectionObserver(function (e) { document.body.classList.toggle('past', e[e.length - 1].isIntersecting || e[e.length - 1].boundingClientRect.top < 0); }, { rootMargin: '0px 0px -90% 0px' }).observe(rest);
    var io = new IntersectionObserver(function (es) { if (root.classList.contains('road-on')) { io.disconnect(); return; } es.forEach(function (e) { if (root.classList.contains('road')) e.target.classList.toggle('in', e.isIntersecting); }); }, { rootMargin: '-50% 0px -49.9% 0px' });
    stops.forEach(function (s) { io.observe(s); });
    /* the road itself is a module, fetched once the page has loaded */
    if (root.classList.contains('road')) { var go = function () { var me = document.querySelector('script[src*="/assets/home.js"]'), m = document.createElement('script'); m.type = 'module'; m.src = '/assets/road.js' + (me && me.src.indexOf('?') > 0 ? me.src.slice(me.src.indexOf('?')) : ''); m.onerror = function () { window.SPLook.plain(); }; document.body.appendChild(m); }; if (document.readyState === 'complete') go(); else window.addEventListener('load', go); }
  })();

  /* welcome video: nothing shows until WELCOME_VIDEO is set */
  (function () {
    var d = $('vid');
    if (!WELCOME_VIDEO || !d || !d.showModal) return;
    var opener = null, box = $('vidBox');
    all('[data-video-ui]').forEach(function (el) { el.hidden = false; });
    if (WELCOME_LENGTH) {
      var el = $('sLen'); if (el) { el.textContent = WELCOME_LENGTH; el.hidden = false; }
    }
    all('[data-video]').forEach(function (b) {
      b.addEventListener('click', function () {
        opener = b;
        var v = box.querySelector('video');
        if (!v) {
          v = document.createElement('video');
          v.controls = true; v.setAttribute('playsinline', ''); v.preload = 'none';
          if (WELCOME_POSTER) v.poster = WELCOME_POSTER;
          v.src = WELCOME_VIDEO;
          if (WELCOME_CAPTIONS) { var tr = document.createElement('track'); tr.kind = 'captions'; tr.srclang = 'en'; tr.label = 'English'; tr.src = WELCOME_CAPTIONS; v.appendChild(tr); }
          box.classList.add('has-video'); box.appendChild(v);
        }
        d.showModal();
        var p = v.play(); if (p && p.catch) p.catch(function () {});
      });
    });
    d.addEventListener('close', function () { var v = d.querySelector('video'); if (v) { v.pause(); try { v.currentTime = 0; } catch (e) {} } if (opener) opener.focus(); });
    $('vidX').onclick = function () { d.close(); };
    d.addEventListener('click', function (e) { if (e.target === d) d.close(); });
  })();

  /* one resume line, three made-up examples */
  (function () {
    var ba = $('ba'); if (!ba) return;
    var T = [['Registered Nurse, Med-Surg', 'Epic charting, 5 to 6 patients per shift, precepting new nurses', 'Responsible for patient care and documentation.', 'Cared for 5 to 6 patients per shift on a 32-bed med-surg unit, charted in Epic, and precepted 4 new-grad nurses.'],
      ['IT Support Technician', 'ServiceNow tickets, Microsoft 365, new-hire laptop setup', 'Helped employees with computer issues.', 'Resolved about 40 ServiceNow tickets a week and set up Microsoft 365 accounts and laptops for 60 new hires.'],
      ['Account Executive, B2B', 'New business, Salesforce, hitting quota', 'Sold services to business customers.', 'Opened 22 new small-business accounts in one year, tracked every deal in Salesforce, and finished at 112% of quota.']];
    function set(i, quiet) {
      var t = T[i];
      $('tlJob').textContent = t[0]; $('tlAsk').textContent = t[1]; $('tlB').textContent = t[2]; $('tlA').textContent = t[3];
      if (quiet) return;
      ba.classList.remove('swap'); void ba.offsetWidth; ba.classList.add('swap');
    }
    all('.tabs button').forEach(function (b) {
      b.onclick = function () { all('.tabs button').forEach(function (q) { q.setAttribute('aria-pressed', q === b ? 'true' : 'false'); }); set(+b.getAttribute('data-t')); };
    });
    set(0, true);
  })();

  /* fields tickers. The same list is in the page as plain text for screen readers and for no-script visitors. */
  (function () {
    var A = [['Office and customer service', 1], 'Administrative assistant', 'Receptionist', 'Customer service rep', ['Payroll, HR and finance', 1], 'Payroll specialist', 'HR coordinator', 'Bookkeeper', 'Analyst', ['Sales and insurance', 1], 'Account executive', 'Insurance agent', 'Claims adjuster', ['Nursing and healthcare', 1], 'RN', 'LPN', 'CNA', 'Medical assistant', 'Surgical tech', ['Senior leadership', 1], 'Director of operations', 'VP, client services', 'Head of finance'],
      B = [['IT and tech', 1], 'Help desk', 'Systems admin', 'Developer', 'QA', 'Security', ['Construction and skilled trades', 1], 'Electrician', 'HVAC tech', 'Carpenter', 'Estimator', 'Site supervisor', ['Warehouse, logistics and driving', 1], 'Warehouse associate', 'Inventory clerk', 'CDL driver', ['Schools and public service', 1], 'Paraprofessional', 'Teacher', 'Case worker', ['Healthcare admin and dental', 1], 'Medical billing and coding', 'Dental assistant', ['Facilities, retail and hospitality', 1], 'Maintenance tech', 'Store supervisor'];
    function fill(id, L) {
      var el = $(id); if (!el) return;
      var h = L.map(function (v) { return Array.isArray(v) ? '<span class="f">' + esc(v[0]) + '</span>' : '<span>' + esc(v) + '</span>'; }).join('');
      el.innerHTML = still ? h : h + h;
    }
    fill('tk1', A); fill('tk2', B);
    /* r41: the tickers only move while they are on screen; Dec 9, 2026: and while the tab is showing. Under reduced motion they
       never move (home.css lays them out as still wrapped rows). */
    if (!hasIO || still) return;
    var tks = all('.ticker').map(function (t) { t.classList.add('off'); return { t: t, seen: false }; });
    function set() { tks.forEach(function (k) { k.t.classList.toggle('off', !k.seen || document.hidden); }); }
    tks.forEach(function (k) { new IntersectionObserver(function (e) { k.seen = e[0].isIntersecting; set(); }).observe(k.t); });
    document.addEventListener('visibilitychange', set);
  })();

  /* draw-in moments (skipped for reduced motion, so nothing is ever left waiting) */
  (function () {
    if (!hasIO || still) return;
    [document.querySelector('.radar')].forEach(function (el) {
      if (!el) return;
      el.classList.add('wait');
      new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { el.classList.remove('wait'); o.disconnect(); } }, { threshold: .35 }).observe(el);
    });
  })();
  /* Sam below the road: he holds up the tool you point at, and nods when you open a question */
  (function () {
    var ts = $('toolSam'), fs = $('faqSam'), last = null, SL = function () { return window.SamLive; };
    all('.tools a').forEach(function (a, i) {
      var lift = function () { if (last === a || !ts || !SL() || !SL().sheet) return; last = a; SL().sheet(ts, a.querySelector('svg'), a.querySelector('h3').textContent); SL().play(ts, 'present'); };
      a.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') lift(); }); a.addEventListener('focus', lift);
      if (!i && ts) ts._first = [a.querySelector('svg'), a.querySelector('h3').textContent];
    });
    if (ts && ts._first && SL() === undefined) window.addEventListener('load', function () { if (SL() && SL().sheet) SL().sheet(ts, ts._first[0], ts._first[1]); });
    all('.faq details').forEach(function (d) { d.addEventListener('toggle', function () { if (d.open && fs && SL()) SL().play(fs, 'nod'); }); });
  })();
})();
