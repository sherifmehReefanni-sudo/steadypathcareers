"""Sam live (Dec 9, 2026): the rigged Sam in img/sam/live/, assets/sam-live.css and assets/sam-live.js.

The motion rule (owner decision, Dec 9): Sam moves when something happens or when he gives a direction, and is still while
the person reads, types or decides. Each move lasts at most 1.6 s, then one blink by default (at most 3), then he is still.
Never a loop. Owner decision (Dec 9): a Sam marked data-timing="focus" (the focus of the moment, never beside body
text) plays the same move at its full length, up to 2.4 s; both timings ship in one CSS file and are checked here. The
optional idle is off by default and runs at most 30 s on screen.
These checks hold the files to that rule, and the rigged drawing to the approved look.

Sam is not on any live page yet, so these pages are made up here and served from the repo under http://sam.test/ by the
test itself (no server, no outside host; anything else is refused). They run the same in the local and live checks.
"""
import base64
import gzip
import os
import re
import shutil
import subprocess

import pytest

from conftest import ROOT

ORIGIN = 'http://sam.test'
POSES = ['wave', 'point', 'cheer', 'hold', 'think', 'check', 'rest']
MOVES = {'wave': 1600, 'blink': 400, 'tilt': 1400, 'point': 1600, 'point-left': 1600, 'cheer': 1600, 'tick': 1600,
         'scout': 1600, 'think': 1600, 'settle': 1600}
FOCUS = {'wave': 2000, 'point': 1700, 'point-left': 1900, 'cheer': 2200, 'tick': 2200, 'scout': 2400, 'think': 2400}
MAX_MOVE_MS = 1600  # the owner's rule (DECISIONS_2026-12-09 item 4); never raise this without his written yes
OWN = {'wave': 'wave', 'blink': 'wave', 'tilt': 'think', 'point': 'point', 'point-left': 'point', 'cheer': 'cheer',
       'tick': 'hold', 'scout': 'check', 'think': 'think', 'settle': 'rest'}


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


def still_file(pose):
    """the approved still: the shipped file, or for rest (not shipped on the site) the approved copy beside the generator"""
    return 'img/sam/sam-%s.svg' % pose if pose != 'rest' else '_tools/sam/test/fixtures/sam-rest.svg'


@pytest.fixture
def sam_page(browser):
    """sam_page(body_html, reduced=False, width=1200, height=800, scale=1, script=True) -> page at http://sam.test/ with
    sam-live.css (and sam-live.js unless script=False; then the test adds it). page.requests lists every path asked for;
    window.cls sums the layout shifts."""
    contexts = []

    def _open(body, reduced=False, width=1200, height=800, scale=1, script=True):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=scale,
                                  reduced_motion='reduce' if reduced else 'no-preference', service_workers='block')
        contexts.append(ctx)
        page = ctx.new_page()
        page.errors, page.requests = [], []
        page.on('pageerror', lambda e: page.errors.append(str(e)))
        html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/assets/sam-live.css">'
                '<script>window.cls = 0; new PerformanceObserver(l => l.getEntries().forEach(e => { window.cls += e.value; }))'
                '.observe({ type: "layout-shift", buffered: true });</script>'
                '<style>body{margin:0;background:#fff}</style></head><body>%s%s</body></html>' % (
                    body, '<script src="/assets/sam-live.js"></script>' if script else ''))

        def route(r):
            url = r.request.url
            if r.request.method != 'GET' or not url.startswith(ORIGIN + '/'):
                return r.abort()
            rel = url[len(ORIGIN) + 1:].split('?')[0]
            page.requests.append(rel)
            if rel == '':
                return r.fulfill(status=200, content_type='text/html', body=html)
            f = os.path.realpath(os.path.join(ROOT, rel))
            if not f.startswith(ROOT + os.sep) or not os.path.isfile(f):
                return r.fulfill(status=404, body='')
            ct = {'.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml'}.get(os.path.splitext(f)[1], 'text/plain')
            return r.fulfill(status=200, content_type=ct, body=open(f, 'rb').read())
        ctx.route('**/*', route)
        page.goto(ORIGIN + '/')
        if script:
            page.wait_for_function(UPGRADED)
        return page

    yield _open
    for c in contexts:
        c.close()


def span(pose, extra='', width=160):
    """the recommended markup for a script-built Sam: the box on the span, the still only for no-JavaScript visitors"""
    return '<span class="sam-live" data-pose="%s" style="width:%dpx"%s><noscript><img src="/%s" alt=""></noscript></span>' % (
        pose, width, extra, still_file(pose))


UPGRADED = '() => [...document.querySelectorAll(".sam-live")].every(e => e.querySelector("svg.sam-rig"))'


IN_VIEW = '() => [...document.querySelectorAll(".sam-live")].every(e => e._in === true)'
RUNNING = '() => document.getAnimations().filter(a => a.playState === "running").length'
ALL = '() => document.getAnimations().length'
DIFF = '''async ([a, b]) => {
  const ld = s => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = 'data:image/png;base64,' + s; });
  const [A, B] = await Promise.all([ld(a), ld(b)]);
  const c = document.createElement('canvas'); c.width = A.width; c.height = A.height; const x = c.getContext('2d');
  x.drawImage(A, 0, 0); const da = x.getImageData(0, 0, c.width, c.height).data;
  x.clearRect(0, 0, c.width, c.height); x.drawImage(B, 0, 0); const db = x.getImageData(0, 0, c.width, c.height).data;
  let any = 0, big = 0, mx = 0;
  for (let i = 0; i < da.length; i += 4) { let m = 0; for (let k = 0; k < 4; k++) m = Math.max(m, Math.abs(da[i + k] - db[i + k]));
    if (m) { any++; if (m > 16) big++; if (m > mx) mx = m; } }
  return { n: A.width * A.height, any, big, mx, same: A.width === B.width && A.height === B.height };
}'''


def shot_diff(page, a, b):
    r = page.evaluate(DIFF, [base64.b64encode(a).decode(), base64.b64encode(b).decode()])
    assert r['same'], 'the two renders are not the same size'
    return r


# ---------------- 1. same look ----------------

def test_generator_same_look_and_built_files_current():
    """rig off is byte for byte the approved generator; the stills are the approved output; built files are current"""
    node = shutil.which('node')
    if not node:
        pytest.skip('node is not installed')
    r = subprocess.run([node, os.path.join(ROOT, '_tools', 'sam', 'test', 'test_same_look.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# Limits per scale, from measured values (Dec 9, 2026, headless Chromium, all seven poses) with a margin of about a
# quarter: (share of pixels that differ at all, share that differ by more than 16 of 255 on any channel). The share is
# larger at 1x because the sleeve edges, where all the differences sit, are a larger share of a small picture.
# Worst measured (wrist, cuff and forearm outline in the forearm's back layer, Dec 9): see the SAMLOOK lines; the 2x and
# 3x limits are the original ones from the first rig and must not be loosened. 1x: a freshly inserted SVG rasterises
# its anti-aliased edges slightly differently, up to about 0.65% / 0.11%, the same pixels every run.
LIMITS = {1: (0.0082, 0.0014), 2: (0.0025, 0.0004), 3: (0.0015, 0.00025)}


@pytest.mark.parametrize('scale', [1, 2, 3])
@pytest.mark.parametrize('pose', POSES)
def test_rigged_pose_at_rest_draws_the_approved_still(sam_page, pose, scale):
    """At rest the rigged pose renders like the approved still at 1x, 2x and 3x (limits above). The only differences are
    anti-aliasing along the sleeve edges, where one sleeve curve is now drawn as two exact halves (the elbow), and the
    edge of the hidden elbow discs. The same holds for the upgraded span with sam-live.css and sam-live.js loaded
    (nothing in them changes the still)."""
    still, live = read(still_file(pose)), read('img/sam/live/sam-%s.svg' % pose)
    # each render goes into the same box at the same place: the same drawing at another place on the page differs by
    # about 0.5% of pixels from raster tiling alone, which would hide what this check is for
    page = sam_page('<span class="sam-live" id="s" data-pose="%s" style="width:320px">%s</span>' % (pose, live),
                    width=400, height=600, scale=scale)  # motion allowed: under reduced motion a still img is kept, not upgraded; nothing plays here
    shots = {}
    # the first renders of a page can differ from later ones (raster warm-up, sometimes for two inserts at 1x), so the
    # still is inserted and shot again until two inserts in a row match; that settled render is the reference
    put = '(t) => { const s = document.getElementById("s"); s.innerHTML = t; s.querySelector("svg").style.display = "block"; }'
    prev = None
    for _ in range(6):
        page.evaluate(put, still)
        cur = page.locator('#s').screenshot()
        if prev is not None and shot_diff(page, prev, cur)['any'] == 0:
            break
        prev = cur
    shots['still'] = cur
    for label, svg in (('rigged svg', live), ('still again', still)):
        page.evaluate(put, svg)
        page.locator('#s').screenshot()  # warm-up for the new content
        shots[label] = page.locator('#s').screenshot()
    # back to the still <img> fallback, then let sam-live.js fetch and inline img/sam/live/sam-<pose>.svg itself
    page.evaluate('(p) => { const s = document.getElementById("s"); s.innerHTML = "<img alt=\'\' style=\'display:block\' src=\'/" + p + "\'>"; s._sam = 0; SamLive.scan(); }', still_file(pose))
    page.wait_for_function('() => document.querySelector("#s svg.sam-rig")')
    page.locator('#s').screenshot()  # warm-up again: a new element's first screenshot can differ from later ones
    shots['upgraded span'] = page.locator('#s').screenshot()  # the rigged svg as sam-live.js leaves it, with the CSS on
    r = shot_diff(page, shots['still'], shots['still again'])
    assert r['any'] == 0, 'the same still rendered twice differs: the comparison is not stable'
    for label in ('rigged svg', 'upgraded span'):
        r = shot_diff(page, shots['still'], shots[label])
        print('SAMLOOK %s %dx %s: %.3f%% of pixels differ, %.4f%% by more than 16, max %d' % (
            pose, scale, label, 100.0 * r['any'] / r['n'], 100.0 * r['big'] / r['n'], r['mx']))
        lim_any, lim_big = LIMITS[scale]
        assert lim_any is not None and r['any'] / r['n'] < lim_any and r['big'] / r['n'] < lim_big, '%s %dx %s: %d of %d pixels differ (%d by more than 16, max %d)' % (
            pose, scale, label, r['any'], r['n'], r['big'], r['mx'])
    assert not page.errors


def test_the_approved_stills_are_untouched():
    """the rig never rewrites the shipped stills (their bytes are the approved generator's; see test_same_look.js)"""
    for p in POSES[:-1]:
        s = read('img/sam/sam-%s.svg' % p)
        assert 'sam-rig' not in s and 'class="s-' not in s, 'img/sam/sam-%s.svg was rigged in place' % p


# ---------------- 2. moves ----------------

def test_every_move_ends_in_time_then_blinks_then_stops(sam_page):
    """Every move on its own pose, all at once (also two or more Sams on one page): each move's clock ends within its
    duration (at most 1.6 s), then at most data-blinks blinks (here 1), then no animation is left at all, and every
    part is back at its still transform."""
    body = ''.join(span(OWN[m], ' data-blinks="1" data-m="%s"' % m) for m in MOVES)
    page = sam_page(body, height=2000)
    page.wait_for_function(IN_VIEW)  # play() waits for the observer's first report; so does the check
    page.evaluate('''() => { window.log = []; document.querySelectorAll('.sam-live').forEach(el => {
        el.addEventListener('animationend', e => { if (e.target === el) log.push([el.dataset.m, e.animationName, performance.now() - window.t0, el.className]); }); }); }''')
    started = page.evaluate('() => { window.t0 = performance.now(); return [...document.querySelectorAll(".sam-live")].map(el => SamLive.play(el, el.dataset.m)); }')
    assert all(started), started
    # the declared length of each move's clock (what ends the move) is its duration, never over 1.6 s
    declared = page.evaluate('() => [...document.querySelectorAll(".sam-live")].map(el => [el.dataset.m, getComputedStyle(el).animationDuration])')
    for m, d in declared:
        assert d == '%gs' % (MOVES[m] / 1000.0) and MOVES[m] <= MAX_MOVE_MS, '%s lasts %s' % (m, d)
    assert page.evaluate(RUNNING) > len(MOVES), 'the moves did not start'
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=12000)
    log = page.evaluate('() => log')
    for m, dur in MOVES.items():
        assert dur <= MAX_MOVE_MS
        ends = [e for e in log if e[0] == m]
        assert ends and ends[0][1] == 'sam-k', '%s: no end of move' % m
        assert ends[0][2] < dur + 1000, '%s took %d ms of wall time (move %d ms; slack for a busy test machine)' % (m, ends[0][2], dur)
        blinks = ends[1:]
        assert len(blinks) == (0 if m in ('blink', 'settle') else 1), '%s: %d blink phases after the move' % (m, len(blinks))
    left = page.evaluate('''() => [...document.querySelectorAll('.sam-live [class^="s-"]')].filter(g => {
        const t = getComputedStyle(g).transform; return t !== 'none' && !g.matches('.s-lids, .s-squint'); }).length''')
    hidden = page.evaluate('''() => [...document.querySelectorAll('.s-mSmile, .s-mBig, .s-mO, .s-mSide')].filter(g => getComputedStyle(g).opacity !== '0').length''')
    assert hidden == 0, '%d extra mouths are still showing after the moves' % hidden
    assert left == 0, '%d parts are not back at their still transform' % left
    assert page.evaluate('() => [...document.querySelectorAll(".sam-live")].every(e => !/(^|\\s)m-/.test(e.className))')
    assert not page.errors


def test_blinks_are_capped_at_three(sam_page):
    page = sam_page(span('wave', ' data-blinks="9"'))
    page.wait_for_function(IN_VIEW)  # play() waits for the observer's first report; so does the check
    el = page.locator('.sam-live')
    page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "tilt")')
    page.wait_for_function('() => /m-blinks/.test(document.querySelector(".sam-live").className)', timeout=3000)
    assert page.evaluate('() => getComputedStyle(document.querySelector(".sam-live .s-lids")).animationIterationCount') == '3'
    assert 'm-blinks' in el.get_attribute('class')


def test_ticks_follow_the_attribute(sam_page):
    """data-ticks shows progress with or without motion: 0, 1 or 2 ticks on the clipboard"""
    page = sam_page(span('hold', ' data-ticks="1"'), reduced=True)
    vis = '() => [...document.querySelectorAll(".s-tick")].map(t => getComputedStyle(t).visibility)'
    assert page.evaluate(vis) == ['visible', 'hidden']
    page.evaluate('() => document.querySelector(".sam-live").setAttribute("data-ticks", "0")')
    assert page.evaluate(vis) == ['hidden', 'hidden']
    page.evaluate('() => document.querySelector(".sam-live").removeAttribute("data-ticks")')
    assert page.evaluate(vis) == ['visible', 'visible']


# ---------------- 3. never when nobody can see it ----------------

def test_auto_move_waits_for_view_and_resets_when_out_of_view(sam_page):
    body = '<div style="height:1500px"></div>' + span('wave', ' data-move="wave"') + '<div style="height:1500px"></div>'
    page = sam_page(body, height=700)
    page.wait_for_timeout(400)
    assert page.evaluate(ALL) == 0, 'Sam moved while off screen'
    page.locator('.sam-live').scroll_into_view_if_needed()
    page.wait_for_function('() => document.getAnimations().length > 0', timeout=3000)
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=3000)
    # back in view: the unfinished move plays again
    page.locator('.sam-live').scroll_into_view_if_needed()
    page.wait_for_function('() => /m-wave/.test(document.querySelector(".sam-live").className)', timeout=3000)
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=10000)
    # finished: scrolling away and back does not replay it
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(200)
    page.locator('.sam-live').scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    assert page.evaluate(ALL) == 0, 'a finished one-shot move replayed on scroll'
    # a play() call while off screen waits until he is in view
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(200)
    assert page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "cheer")') is True
    page.wait_for_timeout(300)
    assert page.evaluate(ALL) == 0, 'played while off screen'
    page.locator('.sam-live').scroll_into_view_if_needed()
    page.wait_for_function('() => /m-cheer/.test(document.querySelector(".sam-live").className)', timeout=3000)
    assert not page.errors


def test_hidden_tab_pauses_and_visible_resumes(sam_page):
    page = sam_page(span('check'))
    page.wait_for_function(IN_VIEW)  # play() waits for the observer's first report; so does the check
    page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "scout")')
    assert page.evaluate(RUNNING) > 0
    page.evaluate('''() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
        document.dispatchEvent(new Event('visibilitychange')); }''')
    assert page.evaluate(RUNNING) == 0, 'animations kept running in a hidden tab'
    page.wait_for_timeout(100)  # a CSS pause lands on the next frame
    at = page.evaluate('() => document.getAnimations()[0].currentTime')
    page.wait_for_timeout(400)
    assert page.evaluate('() => document.getAnimations()[0].currentTime') == at, 'the paused move moved on'
    page.evaluate('''() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
        document.dispatchEvent(new Event('visibilitychange')); }''')
    assert page.evaluate(RUNNING) > 0, 'did not resume when the tab came back'
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=10000)
    # a play() while the tab is hidden waits for the tab to show
    page.evaluate('''() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
        document.dispatchEvent(new Event('visibilitychange')); SamLive.play(document.querySelector('.sam-live'), 'tilt'); }''')
    assert page.evaluate(ALL) == 0


def test_reduced_motion_never_moves(sam_page):
    body = ''.join(span(OWN[m], ' data-move="%s"' % m) for m in MOVES)
    page = sam_page(body, reduced=True, height=2400)
    page.wait_for_timeout(500)
    assert page.evaluate(ALL) == 0
    assert page.evaluate('() => [...document.querySelectorAll(".sam-live")].map(el => SamLive.play(el, "cheer"))') == [False] * len(MOVES)
    # even if a move class were set by someone else, the CSS has no motion under reduced motion
    page.evaluate('() => document.querySelectorAll(".sam-live").forEach(el => el.classList.add("m-cheer"))')
    assert page.evaluate(ALL) == 0
    assert not page.errors


def test_two_sams_do_not_interfere(sam_page):
    page = sam_page(span('wave', ' id="a"') + span('wave', ' id="b"'))
    page.wait_for_function(IN_VIEW)  # play() waits for the observer's first report; so does the check
    page.evaluate('() => SamLive.play(document.getElementById("a"), "wave")')
    assert 'm-wave' in page.get_attribute('#a', 'class').split() and page.get_attribute('#b', 'class').split() == ['sam-live']
    assert page.evaluate('() => document.getAnimations().every(a => document.getElementById("a").contains(a.effect.target))')
    page.evaluate('() => SamLive.play(document.getElementById("b"), "tilt")')
    assert 'm-wave' in page.get_attribute('#a', 'class'), 'playing on b stopped a'
    page.evaluate('() => SamLive.stop(document.getElementById("b"))')
    assert 'm-wave' in page.get_attribute('#a', 'class'), 'stopping b stopped a'
    # the fetched SVGs carry no ids, so two copies of one pose cannot clash
    assert page.evaluate('() => document.querySelectorAll(".sam-live [id]").length') == 0
    assert not page.errors


# ---------------- 4. files ----------------

def test_byte_budget_and_no_timers():
    css, js = read('assets/sam-live.css'), read('assets/sam-live.js')
    size = len(gzip.compress(css.encode(), 9)) + len(gzip.compress(js.encode(), 9))
    # budget raised from 3 KB to 6 KB on Dec 9, 2026 (coordinator, with the acting pass and the review fixes)
    assert size < 6144, 'sam-live.css + sam-live.js are %d bytes gzip (budget 6144)' % size
    assert not re.search(r'setInterval|setTimeout|requestAnimationFrame', js), 'sam-live.js uses a timer'
    assert 'infinite' not in css, 'an endless animation in sam-live.css'
    assert css.count('@media (prefers-reduced-motion:no-preference)') == 1 and '@keyframes' not in css.split('@media')[0]
    for rel in ('assets/sam-live.css', 'assets/sam-live.js', '_tools/sam/APP_PORT.md', '_tools/sam/demo.html', '_tools/sam/moves.js',
                '_tools/sam/README.md', '_tools/sam/ART_LIMITS.md', '_tools/sam/sam-live.src.js'):
        assert '\u2014' not in read(rel), 'em dash in ' + rel


# ---------------- 5. review fixes (Dec 9, 2026) ----------------

ADD_POOL = '''([n, svg, label]) => { const c = document.createElement('div'); c.id = 'pool';
  c.innerHTML = Array(n).fill(svg ? '<span class="sam-live" data-pose="wave">' + svg + '</span>'
                                  : '<span class="sam-live" data-pose="cheer" style="width:40px"></span>').join('');
  document.body.append(c); SamLive.scan(c); }'''
POOL_READY = '''() => [...document.querySelectorAll('#pool .sam-live')].every(e => e.querySelector('svg.sam-rig') && e._in !== undefined)'''


def dom_nodes(page, cdp):
    for _ in range(3):
        cdp.send('HeapProfiler.collectGarbage')
    page.wait_for_timeout(50)
    for _ in range(3):
        cdp.send('HeapProfiler.collectGarbage')
    return cdp.send('Memory.getDOMCounters')['nodes']


def test_no_leak_when_sams_are_added_and_removed(sam_page):
    """The portal and intake rebuild their screens all the time. 200 Sams added and removed, twice, inline and fetched,
    some mid-move: after garbage collection no Sam's nodes stay in memory (DevTools DOM node count back near the start).
    One Sam is about 120 nodes, so 200 kept Sams would be some 24,000."""
    page = sam_page('<p>start</p>', height=600)
    cdp = page.context.new_cdp_session(page)
    base = dom_nodes(page, cdp)
    counts = []
    for rnd, svg in enumerate((read('img/sam/live/sam-wave.svg'), None, read('img/sam/live/sam-wave.svg'), None)):
        page.evaluate(ADD_POOL, [200, svg, ''])
        page.wait_for_function(POOL_READY, timeout=20000)
        page.evaluate('() => [...document.querySelectorAll("#pool .sam-live")].slice(0, 6).forEach(e => SamLive.play(e, "wave"))')
        page.evaluate('() => document.getElementById("pool").remove()')
        page.wait_for_timeout(150)
        counts.append(dom_nodes(page, cdp) - base)
    print('SAMLEAK nodes kept after each round of 200 (inline, fetched, inline, fetched):', counts)
    assert max(counts) < 300, 'Sams stayed in memory after removal: %s nodes kept' % counts
    assert not page.errors


def test_upgrade_keeps_the_box_and_shifts_nothing(sam_page):
    """A Sam sized by the page (the home page sizes the still with .week .sam-step) or by the span keeps exactly the box
    the still had when he is upgraded, and nothing on the page moves (layout shift 0)."""
    body = ('<style>.wk .sam-step{width:64px;height:auto;display:block}</style>'
            '<div class="wk"><span class="sam-live" id="a" data-pose="think"><img class="sam-step" src="/img/sam/sam-think.svg" '
            'alt="" width="64" height="94"></span><p>text after a</p></div>'
            '<span class="sam-live" id="b" data-pose="check" style="width:64px"><noscript><img src="/img/sam/sam-check.svg" '
            'alt="" width="64" height="94"></noscript></span><p>text after b</p>'
            '<span class="sam-live" id="c" data-pose="hold"><img src="/img/sam/sam-hold.svg" alt="" width="64" height="94"></span><p>c</p>')
    page = sam_page(body, script=False)
    page.wait_for_function('() => [...document.images].every(i => i.complete)')
    box = '() => ["a", "b", "c"].map(id => { const r = document.getElementById(id).getBoundingClientRect(); return [Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10]; })'
    before = page.evaluate(box)
    page.add_script_tag(url='/assets/sam-live.js')
    page.wait_for_function(UPGRADED)
    page.wait_for_timeout(300)
    after = page.evaluate(box)
    cls = page.evaluate('() => window.cls')
    print('SAMBOX before', before, 'after', after, 'layout shift', cls)
    assert before == [[64, 94], [64, 94], [64, 94]], before
    assert after == before, 'Sam changed size when upgraded: %s -> %s' % (before, after)
    assert cls == 0, 'layout shift %s' % cls


def test_noscript_markup_downloads_one_file_per_pose(sam_page):
    """The recommended markup keeps the still only for visitors without JavaScript: one live SVG per pose, cached for
    every Sam of that pose, and never the still as well"""
    page = sam_page(span('wave') + span('wave') + span('cheer') + span('cheer') + span('hold'))
    stills = [r for r in page.requests if r.startswith('img/sam/sam-') or r.startswith('_tools/')]
    live = sorted(r for r in page.requests if r.startswith('img/sam/live/'))
    assert not stills, 'the still downloaded as well: %s' % stills
    assert live == ['img/sam/live/sam-cheer.svg', 'img/sam/live/sam-hold.svg', 'img/sam/live/sam-wave.svg'], live


def test_decorative_by_default_label_by_choice(sam_page):
    """Sam is decorative on every path (hidden from screen readers, not focusable) unless the page gives data-label,
    which makes him an image with that name. The same for an inline SVG and a fetched one, and for the files themselves."""
    inline = read('img/sam/live/sam-wave.svg')
    body = ('<span class="sam-live" id="i1" data-pose="wave">%s</span>'
            '<span class="sam-live" id="i2" data-pose="wave" data-label="Sam waves hello">%s</span>' % (inline, inline)
            + span('cheer', ' id="f1"') + span('cheer', ' id="f2" data-label="Sam cheers"')
            + '<span class="sam-live" id="f3" data-pose="hold"><img src="/img/sam/sam-hold.svg" alt="Sam holds a checklist"></span>')
    page = sam_page(body)
    a11y = '''(id) => { const s = document.querySelector('#' + id + ' svg');
      return [s.getAttribute('aria-hidden'), s.getAttribute('role'), s.getAttribute('aria-label'), s.getAttribute('focusable')]; }'''
    for i in ('i1', 'f1', 'f3'):
        assert page.evaluate(a11y, i) == ['true', None, None, 'false'], i
    assert page.evaluate(a11y, 'i2') == [None, 'img', 'Sam waves hello', 'false']
    assert page.evaluate(a11y, 'f2') == [None, 'img', 'Sam cheers', 'false']
    for p in POSES:
        head = re.match(r'<svg[^>]*>', read('img/sam/live/sam-%s.svg' % p)).group(0)
        assert 'aria-hidden="true"' in head and 'role=' not in head and 'aria-label' not in head, p


def test_late_sam_upgrades_then_plays_and_scan_is_idempotent(sam_page):
    """Screens built by script: play() on a span that is not upgraded yet upgrades it, then plays; scan() can run any
    number of times and fetches and wires each Sam once"""
    page = sam_page('<div id="screen"></div>')
    started = page.evaluate('''() => { const s = document.getElementById('screen');
      s.innerHTML = '<span class="sam-live" data-pose="cheer" style="width:100px"></span>'; return SamLive.play(s.firstChild, 'cheer'); }''')
    assert started is True
    page.wait_for_function('() => /(^|\\s)m-cheer(\\s|$)/.test(document.querySelector("#screen .sam-live").className)', timeout=5000)
    page.evaluate('''() => { const s = document.getElementById('screen');
      s.insertAdjacentHTML('beforeend', '<span class="sam-live" id="t" data-pose="think" style="width:100px"></span>');
      SamLive.scan(s); SamLive.scan(s); SamLive.scan(); }''')
    page.wait_for_function('() => document.querySelector("#t svg.sam-rig")')
    page.evaluate('() => { SamLive.scan(); SamLive.scan(document.getElementById("screen")); }')
    page.wait_for_timeout(200)
    assert page.requests.count('img/sam/live/sam-think.svg') == 1, page.requests
    assert page.evaluate('() => document.querySelectorAll("#t svg").length') == 1
    # nothing to upgrade: no pose and no SVG
    assert page.evaluate('() => { const e = document.createElement("span"); e.className = "sam-live"; document.body.append(e); return SamLive.play(e, "wave"); }') is False
    assert not page.errors


def test_unknown_move_and_ticks_out_of_range(sam_page):
    """an unknown move returns false and leaves nothing behind; data-ticks is clamped to 0..the rows of that clipboard"""
    page = sam_page(span('hold', ' id="h9" data-ticks="9"') + span('hold', ' id="hm" data-ticks="-3"')
                    + span('hold', ' id="hx" data-ticks="abc"') + span('hold', ' id="r3" data-rows="5" data-ticks="3"')
                    + span('hold', ' id="r9" data-rows="5" data-ticks="12"') + span('hold', ' id="r0" data-rows="5" data-ticks="0"'))
    page.wait_for_function(IN_VIEW)
    for m in ('dance', '', 'm-wave', 'wave cheer', '__proto__'):
        assert page.evaluate('(m) => SamLive.play(document.getElementById("h9"), m)', m) is False, m
        assert page.get_attribute('#h9', 'class') == 'sam-live', m
    shown = '''(id) => { const t = [...document.querySelectorAll('#' + id + ' .s-tick')];
      return [t.filter(x => getComputedStyle(x).visibility === 'visible').length, t.length, document.getElementById(id).getAttribute('data-ticks')]; }'''
    assert page.evaluate(shown, 'h9') == [2, 2, '2']
    assert page.evaluate(shown, 'hm') == [0, 2, '0']
    assert page.evaluate(shown, 'hx') == [2, 2, '2']
    assert page.evaluate(shown, 'r3') == [3, 5, '3']
    assert page.evaluate(shown, 'r9') == [5, 5, '5']
    assert page.evaluate(shown, 'r0') == [0, 5, '0']
    # the tick move draws as many ticks as are shown, within the move
    assert page.evaluate('() => SamLive.play(document.getElementById("r3"), "tick")') is True
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=8000)
    assert page.evaluate(shown, 'r3') == [3, 5, '3']


def test_five_row_checklist_is_a_separate_variant():
    """The 5-row clipboard (pending owner approval) is its own file; the 2-row hold pose keeps the approved look."""
    five, two = read('img/sam/live/sam-hold-5.svg'), read('img/sam/live/sam-hold.svg')
    assert five.count('class="s-tick ') == 5 and two.count('class="s-tick ') == 2
    for size in (320, 104):
        assert os.path.isfile(os.path.join(ROOT, '_tools', 'sam', 'previews', 'hold-rows5-%d.png' % size))
    assert 'pending owner approval' in read('_tools/sam/README.md')


def test_one_blink_by_default(sam_page):
    """after a move: one blink unless data-blinks asks for more (at most 3)"""
    page = sam_page(span('wave', ' id="w"'))
    page.wait_for_function(IN_VIEW)
    page.evaluate('() => SamLive.play(document.getElementById("w"), "tilt")')
    page.wait_for_function('() => /(^|\\s)m-blinks/.test(document.getElementById("w").className)', timeout=4000)
    assert page.evaluate('() => getComputedStyle(document.querySelector("#w .s-lids")).animationIterationCount') == '1'
    assert page.evaluate('() => getComputedStyle(document.getElementById("w")).animationDuration') == '1.8s'


def test_idle_is_off_by_default_and_stops_itself(sam_page):
    """data-idle="on": a faint breath and blinks while in view, every animation finite and over within 30 s; when it ends
    he is still and it does not start again until his next move; off by default; never under reduced motion"""
    page = sam_page(span('wave', ' id="a" data-idle="on"') + span('wave', ' id="b"'))
    page.wait_for_function(IN_VIEW)
    page.wait_for_function('() => /(^|\\s)m-idle(\\s|$)/.test(document.getElementById("a").className)', timeout=3000)
    assert page.get_attribute('#b', 'class').split() == ['sam-live'], 'idle ran without data-idle'
    ends = page.evaluate('() => document.getAnimations().map(a => a.effect.getComputedTiming().endTime)')
    assert ends and all(e is not None and e <= 30000 for e in ends), ends
    assert page.evaluate('() => document.getAnimations().every(a => document.getElementById("a").contains(a.effect.target))')
    # hidden tab: paused
    page.evaluate("""() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
        document.dispatchEvent(new Event('visibilitychange')); }""")
    page.wait_for_timeout(100)
    assert page.evaluate(RUNNING) == 0
    page.evaluate("""() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
        document.dispatchEvent(new Event('visibilitychange')); }""")
    # run it to its end: then nothing is left and it does not restart
    page.evaluate('() => document.getAnimations().forEach(a => a.finish())')
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=3000)
    page.wait_for_timeout(400)
    assert page.evaluate(ALL) == 0 and 'm-idle' not in page.get_attribute('#a', 'class'), 'the idle restarted on its own'
    # a move re-arms it: move, blink, then the idle again
    page.evaluate('() => SamLive.play(document.getElementById("a"), "wave")')
    phases = []
    for _ in range(4):
        phases.append([c for c in page.get_attribute('#a', 'class').split() if c.startswith('m-')])
        if phases[-1] == ['m-idle']:
            break
        page.evaluate('() => document.getAnimations().forEach(a => a.finish())')
        page.wait_for_timeout(150)
    assert phases == [['m-wave'], ['m-blinks'], ['m-idle']], phases
    # out of view: it pauses, and back in view it carries on where it was (never a fresh 30 s)
    page.wait_for_timeout(600)
    clock = '() => document.getAnimations().find(a => a.animationName === "sam-k").currentTime'
    page.evaluate('() => { const d = document.createElement("div"); d.id = "push"; d.style.height = "3000px"; document.body.prepend(d); }')
    page.wait_for_function('() => /sam-hold/.test(document.getElementById("a").className)', timeout=3000)
    assert page.evaluate(RUNNING) == 0, 'the idle ran off screen'
    t_out = page.evaluate(clock)
    page.wait_for_timeout(700)
    assert page.evaluate(clock) == t_out, 'the idle moved on while off screen'
    page.evaluate('() => document.getElementById("push").remove()')
    page.wait_for_function('() => !/sam-hold/.test(document.getElementById("a").className)', timeout=3000)
    t_back = page.evaluate(clock)
    assert t_back >= t_out, 'the idle restarted on re-entry (%s after %s)' % (t_back, t_out)
    assert not page.errors
    calm = sam_page(span('wave', ' data-idle="on"'), reduced=True)
    calm.wait_for_timeout(600)
    assert calm.evaluate(ALL) == 0


def test_rig_json_gives_head_part_pivots_in_figure_units():
    """the app needs pivots in one space: head parts sit inside the head's scale(1.3) about 160 166"""
    import json
    rig = json.load(open(os.path.join(ROOT, 'img', 'sam', 'live', 'sam-rig.json')))
    for pose, d in rig['poses'].items():
        for g, (x, y) in d['pivots'].items():
            fx, fy = d['pivotsFigure'][g]
            if g in rig['inHead']:
                assert abs(fx - (160 + (x - 160) * 1.3)) < 0.01 and abs(fy - (166 + (y - 166) * 1.3)) < 0.01, (pose, g)
            else:
                assert (fx, fy) == (x, y), (pose, g)


def test_shipped_moves_keep_the_16_second_rule():
    """the CSS the site loads: every move's clock is at most 1.6 s (the owner's rule)"""
    css = read('assets/sam-live.css')
    durs = {m: int(ms) for m, ms in re.findall(r'\.sam-live\.m-([a-z-]+)\{animation:sam-k (\d+)ms linear\}', css) if m != 'idle'}
    assert set(durs) == set(MOVES), durs
    assert all(d <= MAX_MOVE_MS for d in durs.values()), durs
    assert durs == MOVES, durs
    focus = {m: int(ms) for m, ms in re.findall(r'data-timing=focus\]\.m-([a-z-]+) \*\{animation-duration:(\d+)ms\}', css)}
    assert focus == FOCUS and all(v <= 2400 for v in focus.values()), focus


MOUTH_FRAMES = '''(m) => { const el = document.querySelector('.sam-live'); SamLive.play(el, m);
  const an = document.getAnimations(), dur = parseFloat(getComputedStyle(el).animationDuration) * 1000, bad = [];
  for (let t = 0; t <= dur; t += 1000 / 30) {
    an.forEach(a => { a.pause(); a.currentTime = t; });
    const ops = [...el.querySelectorAll('.s-m0, .s-mSmile, .s-mBig, .s-mO, .s-mSide')].map(g => +getComputedStyle(g).opacity);
    const on = ops.filter(o => o > 0);
    if (on.length !== 1 || on[0] !== 1) bad.push([Math.round(t), ops]);
  }
  an.forEach(a => a.cancel()); SamLive.stop(el); return bad; }'''


@pytest.mark.parametrize('move', sorted(MOVES))
def test_exactly_one_mouth_at_every_frame(sam_page, move):
    """mouth changes are hard cuts: at every frame at 30 fps exactly one mouth shows, fully (no double or grey mouth)"""
    page = sam_page(span(OWN[move]))
    page.wait_for_function(IN_VIEW)
    assert page.evaluate(MOUTH_FRAMES, move) == []


def test_scout_hand_stays_under_the_binoculars(sam_page):
    """through the whole scout, at 30 fps, the hand keeps its place under the binoculars' right lens within 2 units"""
    page = sam_page(span('check', width=320))
    page.wait_for_function(IN_VIEW)
    drift = page.evaluate('''() => { const el = document.querySelector('.sam-live'), k = 320 / el.getBoundingClientRect().width;
      const c = (s) => { const r = el.querySelector(s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; };
      const off = () => { const l = c('.s-bino circle:nth-of-type(2)'), h = c('.s-handR circle'); return [h[0] - l[0], h[1] - l[1]]; };
      const rest = off(); SamLive.play(el, 'scout'); const an = document.getAnimations(); let worst = 0;
      for (let t = 0; t <= 1600; t += 1000 / 30) { an.forEach(a => { a.pause(); a.currentTime = t; });
        const o = off(); worst = Math.max(worst, Math.abs(o[0] - rest[0]) * k, Math.abs(o[1] - rest[1]) * k); }
      return worst; }''')
    assert drift < 2.0, 'the hand moved %.2f units away from its place under the binoculars' % drift


def test_two_observer_entries_in_one_batch_for_a_sam_who_left_the_page(sam_page):
    """Dec 22, 2026: on a busy machine one IntersectionObserver callback can hold two entries for the same Sam. When he had just
    left the page (a view was redrawn), the second entry used the observer the first had already ended, and threw."""
    page = sam_page('<span class="sam-live" data-pose="wave" data-move="wave"></span>', script=False)
    page.evaluate("""() => { const N = window.IntersectionObserver; window.__io = [];
        window.IntersectionObserver = class extends N { constructor(f, o) { super(f, o); this._f = f; window.__io.push(this); }
          observe(e) { this._e = e; super.observe(e); } disconnect() { this._off = (this._off || 0) + 1; super.disconnect(); } }; }""")
    page.add_script_tag(url=ORIGIN + '/assets/sam-live.js')
    page.wait_for_function('() => window.__io.length === 1 && window.__io[0]._e', timeout=5000)
    page.evaluate("""() => { const io = __io[0], x = { isIntersecting: false, intersectionRatio: 0, target: io._e };
        document.querySelector('.sam-live').remove(); setTimeout(() => { io._f([x, x], io); window.__ran = true; }); }""")
    page.wait_for_function('() => window.__ran === true || window.__io[0]._off', timeout=5000)
    page.wait_for_timeout(200)
    assert not page.errors, page.errors
    assert page.evaluate('[window.__ran, __io[0]._off]') == [True, 1], 'the observer is ended once, and the batch is read to its end'
