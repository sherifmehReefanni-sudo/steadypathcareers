"""Sam live in 3D (Dec 22, 2026): assets/sam-live.js (when he plays), assets/sam-live.css (the clock of each move), assets/sam3d.js
and sam3d.bin (how he is drawn) and the stills in img/sam/3d. It replaced the flat, SVG-drawn Sam of Dec 9; the rules that Sam had
are kept: a move is within 1.6 s (2.4 s where he is the focus), plays once, stops by itself, never runs off screen, in a hidden tab
or under reduced motion, and nothing on the page shifts. New for 3D: he is fetched once and only when needed, one WebGL view draws
every Sam, nothing is drawn while he is still, and any device that should not draw 3D keeps the still.
The test pages set window.SAM_SOFT, because the check machines have no graphics chip."""
import gzip
import hashlib
import json
import os
import re
import subprocess

import pytest

from conftest import ROOT

ORIGIN = 'http://sam.test'
POSES = ['wave', 'cheer', 'think', 'check', 'hold', 'point', 'rest', 'shrug']
MOVES = {'wave': 1600, 'tilt': 1400, 'point': 1600, 'point-left': 1600, 'cheer': 1600, 'tick': 1600, 'scout': 1600, 'think': 1600,
         'settle': 1600, 'shrug': 1600, 'blink': 400}
FOCUS_MAX_MS = 2400
TYPES = {'.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.bin': 'application/octet-stream'}


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


@pytest.fixture
def sam_page(browser):
    """sam_page(body, ...) -> a page at http://sam.test/ with the shipped files. page.requests lists every path asked for."""
    contexts = []

    def _open(body, reduced=False, width=1000, height=800, soft=True, init='', wait=True, js=True):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, service_workers='block', java_script_enabled=js,
                                  reduced_motion='reduce' if reduced else 'no-preference')
        contexts.append(ctx)
        page = ctx.new_page()
        page.set_default_timeout(60000)
        page.errors, page.requests = [], []
        page.on('pageerror', lambda e: page.errors.append(str(e)))
        html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/assets/sam-live.css"><script>%s%s'
                'window.cls = 0; new PerformanceObserver(l => l.getEntries().forEach(e => { window.cls += e.value; })).observe({ type: "layout-shift", buffered: true });'
                '</script><style>body{margin:0;background:#fff}</style></head><body>%s<script src="/assets/sam-live.js?v=t1"></script></body></html>'
                % ('window.SAM_SOFT = true;' if soft else '', init, body))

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
            return r.fulfill(status=200, content_type=TYPES.get(os.path.splitext(f)[1], 'text/plain'), body=open(f, 'rb').read())
        ctx.route('**/*', route)
        page.goto(ORIGIN + '/')
        if wait:
            page.wait_for_function(LIVE)
            page.wait_for_function(IN_VIEW)
        return page

    yield _open
    for c in contexts:
        c.close()


def sam(pose, extra='', width=64):
    return ('<span class="sam-live sam-c" data-pose="%s"%s><img class="s" style="display:inline-block;width:%dpx;height:auto" src="/img/sam/3d/sam-%s.webp" alt="" width="%d" height="%d"></span>'
            % (pose, extra, width, pose, width, round(width * 470 / 320)))


LIVE = '() => [...document.querySelectorAll(".sam-live")].every(e => e._sam === 2 && e.querySelector("canvas"))'
IN_VIEW = '() => [...document.querySelectorAll(".sam-live")].every(e => e._in === true)'
RUNNING = '() => document.getAnimations().filter(a => a.playState === "running").length'
ALL = '() => document.getAnimations().length'
DRAWN = '() => SamLive.state().drawn'
STILL = '() => SamLive.state().running === false'
HIDE = """(h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); document.dispatchEvent(new Event('visibilitychange')); }"""
PIX = """(sel) => { const c = document.querySelector(sel), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let h = 0, n = 0;
  for (let i = 0; i < d.length; i += 4) { if (d[i + 3] > 8) n++; h = (h * 31 + d[i] + d[i + 1] * 3 + d[i + 2] * 7 + d[i + 3]) >>> 0; } return [h, n / (c.width * c.height)]; }"""


# ---------------- files ----------------

def test_built_files_match_their_sources():
    """built.json is written by build.mjs: a source edited without a build, or a built file edited by hand, fails here"""
    built = json.loads(read('_tools/sam/3d/built.json'))
    assert len(built) == 9  # Dec 22, 2026: the home page road added road.src.js, digits.json and assets/road.js
    for rel, sha in built.items():
        path = os.path.join(ROOT, rel if rel.startswith('assets/') else '_tools/sam/3d/' + rel)
        assert hashlib.sha256(open(path, 'rb').read()).hexdigest() == sha, '%s changed: run node _tools/sam/3d/build.mjs' % rel


def test_size_budget_and_no_timers():
    css, js = read('assets/sam-live.css'), read('assets/sam-live.js')
    small = len(gzip.compress(css.encode(), 9)) + len(gzip.compress(js.encode(), 9))
    assert small < 4096, 'what every page loads for Sam is %d bytes gzip (budget 4096)' % small
    engine = open(os.path.join(ROOT, 'assets/sam3d.js'), 'rb').read()
    model = os.path.getsize(os.path.join(ROOT, 'assets/sam3d.bin'))
    total = len(gzip.compress(engine, 9)) + model
    assert total < 420 * 1024, 'the 3D Sam is %d KB (budget 420; it was 720 before Dec 23, 2026, when his shape was made lighter)' % (total // 1024)
    for p in POSES:
        assert os.path.getsize(os.path.join(ROOT, 'img/sam/3d/sam-%s.webp' % p)) < 24 * 1024, p
    assert not re.search(r'setInterval|setTimeout|requestAnimationFrame', js), 'sam-live.js uses a timer'
    src = read('_tools/sam/3d/sam3d.src.js')
    assert not re.search(r'setInterval|setTimeout', src), 'sam3d.src.js uses a timer'
    assert 'infinite' not in css, 'an endless animation in sam-live.css'
    assert '@keyframes' in css and css.index('@keyframes') > css.index('prefers-reduced-motion:no-preference')
    for d, _, names in os.walk(os.path.join(ROOT, '_tools/sam/3d')):
        if 'node_modules' in d:
            continue
        for n in names:
            if n.endswith(('.js', '.css', '.py', '.mjs', '.md')):
                assert '\u2014' not in open(os.path.join(d, n), encoding='utf-8').read(), 'em dash in ' + n


def test_engine_calls_no_other_host():
    """drawn from this site's own files only: no other address in our code, no eval (the site's security policy forbids both)"""
    assert not re.search(r'https?://', read('_tools/sam/3d/sam3d.src.js') + read('assets/sam-live.js'))
    assert not re.search(r'\beval\(|new Function\(', read('assets/sam3d.js'))


def test_the_apps_flat_sam_is_unchanged():
    """the phone apps still draw the flat Sam: his source is kept in _tools/sam/flat and still gives the approved drawings"""
    r = subprocess.run(['node', os.path.join(ROOT, '_tools/sam/flat/test/test_same_look.js')], capture_output=True, text=True)
    assert r.returncode == 0 and 'PASS' in r.stdout, r.stdout + r.stderr


# ---------------- the swap ----------------

def test_the_live_sam_starts_in_the_stills_pose(sam_page):
    """his first frame is the still he replaces: under 4% of the box differs visibly"""
    page = sam_page(''.join('<div id="p-%s" style="display:inline-block">%s</div>' % (p, sam(p, width=160)) for p in POSES), width=1400, height=700)
    for p in POSES:
        d = page.evaluate("""async (p) => { const c = document.querySelector('#p-' + p + ' canvas'), i = new Image(); i.src = '/img/sam/3d/sam-' + p + '.webp'; await i.decode();
          const get = (x) => { const k = document.createElement('canvas'); k.width = 80; k.height = 118; const g = k.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 80, 118); g.drawImage(x, 0, 0, 80, 118); return g.getImageData(0, 0, 80, 118).data; };
          const a = get(c), b = get(i); let n = 0; for (let j = 0; j < a.length; j += 4) if (Math.max(Math.abs(a[j] - b[j]), Math.abs(a[j + 1] - b[j + 1]), Math.abs(a[j + 2] - b[j + 2])) > 60) n++; return n / 9440; }""", p)
        assert d < .04, '%s: %.1f%% of the box differs from the still' % (p, d * 100)
    assert not page.errors


def test_upgrade_keeps_the_box_and_shifts_nothing(sam_page):
    body = ('<style>.wk .step{width:64px;height:auto;display:block}</style><div class="wk"><span class="sam-live sam-c" data-pose="think"><img id="x" class="step" src="/img/sam/3d/sam-think.webp" alt="" width="64" height="94"></span><p>text</p></div>'
            + sam('hold', width=120) + '<p>after</p>')
    page = sam_page(body)
    r = page.evaluate('() => [...document.querySelectorAll(".sam-live canvas")].map(c => { const b = c.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })')
    assert r == [[64, 94], [120, 176]], r
    assert page.evaluate('() => window.cls') == 0
    assert page.evaluate('() => document.querySelectorAll(".sam-live img").length') == 0


def test_fetched_once_for_any_number_of_sams_and_only_near_the_screen(sam_page):
    page = sam_page('<div style="height:3000px"></div>' + sam('wave') + sam('cheer') + sam('wave') + sam('hold'), wait=False)
    page.wait_for_timeout(800)
    assert not [r for r in page.requests if 'sam3d' in r], 'the 3D Sam was fetched while no Sam was near the screen'
    page.evaluate('() => window.scrollTo(0, 1e6)')
    page.wait_for_function(LIVE)
    assert sorted(r for r in page.requests if 'sam3d' in r) == ['assets/sam3d.bin', 'assets/sam3d.js']
    assert page.evaluate('() => SamLive.state().sams') == 4


@pytest.mark.parametrize('why, kw', [
    ('reduced motion', {'reduced': True}), ('no graphics chip', {'soft': False}),
    ('data saver', {'init': "Object.defineProperty(navigator, 'connection', { value: { saveData: true, effectiveType: '4g' } });"}),
    ('a slow line', {'init': "Object.defineProperty(navigator, 'connection', { value: { effectiveType: '3g' } });"}),
    ('little memory', {'init': "Object.defineProperty(navigator, 'deviceMemory', { value: 2 });"}),
    ('an old browser', {'init': 'delete window.DecompressionStream;'})])
def test_the_still_stays_and_nothing_is_fetched(sam_page, why, kw):
    page = sam_page(sam('wave', ' data-move="wave" data-idle="on"'), wait=False, **kw)
    page.wait_for_timeout(900)
    assert page.evaluate('() => !!document.querySelector(".sam-live img") && !document.querySelector(".sam-live canvas")'), why
    assert not [r for r in page.requests if 'sam3d' in r], '%s: the 3D Sam was fetched' % why
    assert page.evaluate(ALL) == 0
    assert not page.errors


def test_the_still_comes_back_if_the_3d_view_is_lost(sam_page):
    page = sam_page(sam('wave') + sam('hold'), init="const g0 = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { const c = g0.call(this, k, o); if (k === 'webgl2') window.gl = c; return c; };")
    page.evaluate("() => window.gl.getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_function('() => document.querySelectorAll(".sam-live img").length === 2 && !document.querySelector(".sam-live canvas")')
    assert page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "wave")') is False
    assert not page.errors


def test_a_lost_view_never_blanks_a_sam_further_down(sam_page):
    """review, Dec 22: a Sam not reached yet when the 3D view is lost keeps his still when the visitor gets there"""
    page = sam_page(sam('wave') + '<div style="height:4000px"></div>' + sam('cheer', ' id="far" data-move="wave"'), wait=False,
                    init="const g0 = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { const c = g0.call(this, k, o); if (k === 'webgl2') window.gl = c; return c; };")
    page.wait_for_function('() => document.querySelector(".sam-live")._sam === 2')
    page.evaluate("() => window.gl.getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_function('() => !document.querySelector("canvas")')
    page.evaluate('() => window.scrollTo(0, 1e6)')
    page.wait_for_timeout(700)
    assert page.evaluate('() => !!document.querySelector("#far img") && !document.querySelector("canvas")')
    assert not page.errors


def test_a_view_lost_during_setup_keeps_the_still(sam_page):
    """review, Dec 22 (second round): the 3D view is lost while the materials are being prepared"""
    page = sam_page(sam('wave', ' data-move="wave"'), wait=False, init="""const g0 = HTMLCanvasElement.prototype.getContext; let n = 0; HTMLCanvasElement.prototype.getContext = function (k, o) { const c = g0.call(this, k, o);
      if (k === 'webgl2' && ++n === 2) { const l = c.linkProgram.bind(c); let once = 0; c.linkProgram = (p) => { l(p); if (!once++) c.getExtension('WEBGL_lose_context').loseContext(); }; } return c; };""")
    page.wait_for_function('() => SamLive.state() === "off"')
    page.wait_for_timeout(300)
    assert page.evaluate('() => !!document.querySelector(".sam-live img") && !document.querySelector("canvas")')
    assert not page.errors


def test_play_before_he_has_loaded_waits_then_plays(sam_page):
    page = sam_page('<div id="s"></div>', wait=False)
    assert page.evaluate('(h) => { const s = document.getElementById("s"); s.innerHTML = h; return SamLive.play(s.firstChild, "cheer"); }', sam('hold')) is True
    page.wait_for_function('() => /m-cheer/.test(document.querySelector(".sam-live").className)')
    assert page.evaluate('() => { const e = document.createElement("span"); e.className = "sam-live"; document.body.append(e); SamLive.stop(e); return true; }')
    assert not page.errors


def test_the_mouse_does_not_wake_him_under_reduced_motion(sam_page):
    """review, Dec 22: Reduce Motion turned on while the page is open stops everything, the look toward the mouse included"""
    page = sam_page(sam('hold', width=140))
    page.mouse.move(300, 300)
    page.mouse.move(420, 200)
    page.wait_for_function('() => SamLive.state().running === true')
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_function(STILL)
    n = page.evaluate(DRAWN)
    for x in range(200, 700, 50):
        page.mouse.move(x, 250)
    page.wait_for_timeout(500)
    assert page.evaluate(DRAWN) == n and page.evaluate(STILL)


def test_a_missing_file_keeps_the_still(sam_page):
    page = sam_page(sam('wave', ' data-move="wave"'), wait=False, init="const f = window.fetch; window.fetch = (u, o) => /sam3d/.test(u) ? Promise.resolve(new Response('', { status: 404 })) : f(u, o);")
    page.wait_for_function('() => SamLive.state() === "off"')
    assert page.evaluate('() => !!document.querySelector(".sam-live img")')
    assert not page.errors


# ---------------- moves ----------------

def test_every_move_moves_him_ends_in_time_then_blinks_then_stops(sam_page):
    page = sam_page(''.join('<span id="m-%s">%s</span>' % (m, sam('hold', ' data-m="%s"' % m)) for m in MOVES), width=1200)
    declared = {}
    for m, ms in MOVES.items():
        sel = '#m-%s .sam-live' % m
        before = page.evaluate(PIX, sel + ' canvas')
        assert page.evaluate('([s, m]) => SamLive.play(document.querySelector(s), m)', [sel, m]) is True, m
        assert ('m-' + m) in page.get_attribute(sel, 'class').split(), m
        declared[m] = page.evaluate('(s) => getComputedStyle(document.querySelector(s)).animationDuration', sel)
        assert declared[m] == '%gs' % (ms / 1000) and ms <= 1600, (m, declared[m])
        if m != 'blink':
            page.wait_for_function('([s, h]) => (%s)(s)[0] !== h' % PIX, arg=[sel + ' canvas', before[0]], timeout=20000)
        page.evaluate('() => document.getAnimations().forEach(a => a.finish())')
        page.wait_for_timeout(60)
        want = [] if m == 'blink' else ['m-blinks']
        assert [c for c in page.get_attribute(sel, 'class').split() if c.startswith('m-')] == want, m
        page.evaluate('() => document.getAnimations().forEach(a => a.finish())')
        page.wait_for_timeout(60)
        assert page.evaluate(ALL) == 0, m
    page.wait_for_function(STILL)
    assert not page.errors


# Dec 23, 2026: the client portal's moves (README). The action is the point there, so they may run past 1.6 s, never past 2.7
PORTAL_MOVES = {'yes': 1900, 'drop': 2400, 'approve': 2400, 'tie': 2700, 'relax': 2700}


def test_the_portal_moves_play_end_and_leave_nothing_behind(sam_page):
    page = sam_page(''.join('<span id="m-%s">%s</span>' % (m, sam('hold', ' data-blinks="0"')) for m in PORTAL_MOVES), width=1200)
    start = {m: page.evaluate(PIX, '#m-%s canvas' % m) for m in PORTAL_MOVES}
    for m, ms in PORTAL_MOVES.items():
        sel = '#m-%s .sam-live' % m
        assert page.evaluate('([s, m]) => SamLive.play(document.querySelector(s), m)', [sel, m]) is True, m
        assert page.evaluate('(s) => getComputedStyle(document.querySelector(s)).animationDuration', sel) == '%gs' % (ms / 1000), m
        page.wait_for_function('([s, h]) => (%s)(s)[0] !== h' % PIX, arg=[sel + ' canvas', start[m][0]], timeout=20000)
        # the end of the move, by its own clock: he fills the same share of his box as before (no bin or page left in it)
        page.wait_for_function('() => document.getAnimations().length === 0', timeout=30000)
        page.wait_for_function(STILL, timeout=30000)
        page.evaluate('(s) => SamLive.stop(document.querySelector(s))', sel)
        assert abs(page.evaluate(PIX, sel + ' canvas')[1] - start[m][1]) < .02, m
    assert not page.errors


def test_focus_timing_is_within_its_limit(sam_page):
    page = sam_page(''.join(sam('hold', ' data-timing="focus" data-m="%s"' % m) for m in MOVES))
    for m in MOVES:
        s = page.evaluate('(m) => { const e = document.querySelector("[data-m=" + m + "]"); SamLive.play(e, m); return parseFloat(getComputedStyle(e).animationDuration) * 1000; }', m)
        assert MOVES[m] <= s <= FOCUS_MAX_MS, (m, s)


def test_nothing_is_drawn_once_he_is_still(sam_page):
    """after the move, the blink and the easing back, the drawing loop ends: no frame is drawn while a page just sits there"""
    page = sam_page(sam('wave'))
    page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "wave")')
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=30000)
    page.wait_for_function(STILL, timeout=30000)
    n = page.evaluate(DRAWN)
    page.wait_for_timeout(900)
    assert page.evaluate(DRAWN) == n and page.evaluate(STILL)


def test_blinks_default_to_one_and_stop_at_three(sam_page):
    page = sam_page(sam('hold', ' id="a"') + sam('hold', ' id="b" data-blinks="9"') + sam('hold', ' id="c" data-blinks="0"'))
    for i, want in (('a', 1), ('b', 3), ('c', 0)):
        page.evaluate('(i) => SamLive.play(document.getElementById(i), "tilt")', i)
        n = 0
        for _ in range(8):
            page.evaluate('() => document.getAnimations().forEach(a => a.finish())')
            page.wait_for_timeout(70)
            if 'm-blinks' not in page.get_attribute('#' + i, 'class').split():
                break
            n += 1
        assert n == want, (i, n)


def test_auto_move_waits_for_view_and_resets_when_out_of_view(sam_page):
    gap = '<div style="height:1500px"></div>'
    page = sam_page(gap + sam('wave', ' data-move="wave"') + gap, height=700, wait=False)
    page.wait_for_timeout(300)
    assert page.evaluate(ALL) == 0
    show = '() => document.querySelector(".sam-live").firstElementChild.scrollIntoView({ block: "center" })'
    page.evaluate(show)
    page.wait_for_function('() => /m-wave/.test(document.querySelector(".sam-live").className)')
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_function('() => document.getAnimations().length === 0')
    page.wait_for_function(STILL)
    page.evaluate(show)
    page.wait_for_function('() => /m-wave/.test(document.querySelector(".sam-live").className)')
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=30000)
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(200)
    page.evaluate(show)
    page.wait_for_timeout(500)
    assert page.evaluate(ALL) == 0, 'a finished one-shot move replayed on scroll'
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(200)
    assert page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "cheer")') is True
    page.wait_for_timeout(300)
    assert page.evaluate(ALL) == 0, 'played while off screen'
    page.evaluate(show)
    page.wait_for_function('() => /m-cheer/.test(document.querySelector(".sam-live").className)')
    assert not page.errors


def test_hidden_tab_pauses_and_visible_resumes(sam_page):
    page = sam_page(sam('check'))
    page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "scout")')
    page.evaluate(HIDE, True)
    assert page.evaluate(RUNNING) == 0
    page.wait_for_timeout(100)
    at = page.evaluate('() => document.getAnimations()[0].currentTime')
    page.wait_for_timeout(300)
    assert page.evaluate('() => document.getAnimations()[0].currentTime') == at
    page.evaluate(HIDE, False)
    assert page.evaluate(RUNNING) > 0
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=30000)
    page.evaluate(HIDE, True)
    page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "tilt")')
    assert page.evaluate(ALL) == 0


def test_reduce_motion_turned_on_stops_him(sam_page):
    page = sam_page(sam('wave', ' data-idle="on"'))
    page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "wave")')
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_function('() => document.getAnimations().length === 0 && !/ m-/.test(document.querySelector(".sam-live").className)')
    page.wait_for_function(STILL)
    assert page.evaluate('() => SamLive.play(document.querySelector(".sam-live"), "wave")') is False


def test_two_sams_do_not_interfere(sam_page):
    """one rig draws them all: a move on one leaves the other's picture exactly as it was"""
    page = sam_page(sam('wave', ' id="a"') + sam('hold', ' id="b"'))
    b0 = page.evaluate(PIX, '#b canvas')
    page.evaluate('() => SamLive.play(document.getElementById("a"), "wave")')
    page.wait_for_timeout(700)
    assert page.evaluate(PIX, '#b canvas') == b0, 'b changed while a moved'
    page.evaluate('() => SamLive.play(document.getElementById("b"), "tilt")')
    assert 'm-wave' in page.get_attribute('#a', 'class')
    page.evaluate('() => SamLive.stop(document.getElementById("b"))')
    assert 'm-wave' in page.get_attribute('#a', 'class')
    assert not page.errors


def test_idle_is_off_by_default_and_ends_within_30_seconds(sam_page):
    page = sam_page(sam('hold', ' id="a" data-idle="on"') + sam('hold', ' id="b"'))
    page.wait_for_function('() => /m-idle/.test(document.getElementById("a").className)')
    assert 'm-' not in page.get_attribute('#b', 'class').replace('sam-', '')
    assert page.evaluate('() => document.getAnimations().map(a => a.effect.getComputedTiming().endTime)') == [30000]
    page.evaluate(HIDE, True)
    page.wait_for_timeout(100)
    assert page.evaluate(RUNNING) == 0
    page.evaluate(HIDE, False)
    page.evaluate('() => document.getAnimations().forEach(a => a.finish())')
    page.wait_for_function('() => document.getAnimations().length === 0')
    page.wait_for_function(STILL)
    page.wait_for_timeout(300)
    assert page.evaluate(ALL) == 0, 'the idle restarted on its own'
    page.evaluate('() => { const d = document.createElement("div"); d.id = "push"; d.style.height = "3000px"; document.body.prepend(d); }')
    page.wait_for_function(STILL)
    assert not page.errors


def test_ticks_and_unknown_moves(sam_page):
    page = sam_page(''.join(sam('hold', ' id="t%s" data-ticks="%s"' % (i, v), 120) for i, v in enumerate(['0', '1', '2', '9', 'abc'])))
    green = """(id) => { const c = document.querySelector('#' + id + ' canvas'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200 && d[i + 1] > d[i] * 1.6 && d[i + 1] > d[i + 2] * 1.3) n++; return n; }"""
    g = [page.evaluate(green, 't%d' % i) for i in range(5)]
    assert g[0] == 0 and 0 < g[1] < g[2] and g[2] == g[3] == g[4], g
    for m in ('dance', '', 'm-wave', 'wave cheer', '__proto__'):
        assert page.evaluate('(m) => SamLive.play(document.getElementById("t0"), m)', m) is False, m


def test_decorative_unless_named(sam_page):
    page = sam_page(sam('wave', ' id="a"') + sam('wave', ' id="b" data-label="Sam waves hello"'))
    q = '(i) => { const c = document.querySelector("#" + i + " canvas"); return [c.getAttribute("aria-hidden"), c.getAttribute("role"), c.getAttribute("aria-label")]; }'
    assert page.evaluate(q, 'a') == ['true', None, None] and page.evaluate(q, 'b') == [None, 'img', 'Sam waves hello']


def test_screens_rebuilt_by_script_keep_one_view_and_leak_nothing(sam_page):
    """the portal and intake redraw their screens all the time: Sams added and removed 60 times leave none behind, a redraw with the
    same data-once carries on mid-move, and there is only ever one WebGL view"""
    page = sam_page('<div id="s"></div>', wait=False, init="window.views = 0; const g0 = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { if (k === 'webgl2') window.views++; return g0.call(this, k, o); };")
    one = sam('wave', ' data-once="k1" data-move="wave"')
    page.evaluate('(h) => { document.getElementById("s").innerHTML = h; SamLive.scan(); SamLive.scan(); }', one)
    page.wait_for_function('() => /m-wave/.test(document.querySelector("#s .sam-live").className)')
    for _ in range(60):
        page.evaluate('(h) => { document.getElementById("s").innerHTML = h; SamLive.scan(document.getElementById("s")); }', one)
    page.wait_for_function(LIVE)
    page.wait_for_function('() => SamLive.state().sams === 1')
    assert page.evaluate('() => window.views') == 2, 'the check for a graphics chip, then one view'
    page.evaluate('() => { document.getElementById("s").innerHTML = ""; }')
    page.wait_for_function('() => SamLive.state().sams === 0')
    assert not page.errors


def test_two_hundred_sams_with_new_keys_leave_nothing_in_memory(sam_page):
    """review, Dec 22: the portal gives every view a new key. 200 screens, half of them rebuilt while he is scrolled off screen: one Sam
    is registered at the end, and after garbage collection the page holds no more nodes than it began with"""
    page = sam_page('<div id="s"></div><div style="height:3000px"></div>', wait=False)
    put = '([h, i]) => { const s = document.getElementById("s"); s.innerHTML = h.replace("KEY", "sp" + i); SamLive.scan(s); }'
    one = sam('hold', ' data-once="KEY"')
    cdp = page.context.new_cdp_session(page)

    def nodes():
        for _ in range(2):
            cdp.send('HeapProfiler.collectGarbage')
            page.wait_for_timeout(100)
        return cdp.send('Memory.getDOMCounters')['nodes']
    page.evaluate(put, [one, 'a'])
    page.wait_for_function(LIVE)
    page.wait_for_function(IN_VIEW)
    base = nodes()
    for i in range(200):
        if i == 100:
            page.evaluate('() => window.scrollTo(0, 2500)')
            page.wait_for_timeout(200)
        page.evaluate(put, [one, i])
        if i % 20 == 0:
            page.wait_for_timeout(40)
    assert page.evaluate('() => SamLive.state().sams') == 1
    grew = nodes() - base
    assert grew < 40, '%d nodes stayed in memory' % grew
    assert not page.errors


def test_a_device_that_cannot_keep_up_stops_drawing_the_idle(sam_page):
    """review, Dec 22: at the last step down (tier 3) the idle ends for good, and nothing more is drawn"""
    page = sam_page(sam('hold', ' data-idle="on"', width=120), init="const n0 = window.requestAnimationFrame; let k = 0; window.requestAnimationFrame = (f) => n0((t) => f(t + (k += 90)));")
    page.wait_for_function('() => SamLive.state().tier === 3', timeout=120000)
    page.wait_for_function(STILL)
    assert 'm-idle' in page.get_attribute('.sam-live', 'class'), 'the idle clock had run out by itself, so this proves nothing'
    n = page.evaluate(DRAWN)
    page.mouse.move(300, 300)
    page.mouse.move(500, 200)
    page.wait_for_timeout(600)
    assert page.evaluate(DRAWN) == n and 'm-idle' in page.get_attribute('.sam-live', 'class')
