"""Sam live (Dec 9, 2026): the rigged Sam in img/sam/live/, assets/sam-live.css and assets/sam-live.js.

The motion rule (owner decision, Dec 9): Sam moves when something happens or when he gives a direction, and is still while
the person reads, types or decides. Each move lasts at most 1.6 s, then at most 3 blinks, then he is still. Never a loop.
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
MOVES = {'wave': 1300, 'blink': 400, 'tilt': 900, 'point': 1000, 'point-left': 1300, 'cheer': 1200, 'tick': 1200,
         'scout': 1600, 'think': 1200, 'settle': 900}
OWN = {'wave': 'wave', 'blink': 'wave', 'tilt': 'think', 'point': 'point', 'point-left': 'point', 'cheer': 'cheer',
       'tick': 'hold', 'scout': 'check', 'think': 'think', 'settle': 'rest'}


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


def still_file(pose):
    """the approved still: the shipped file, or for rest (not shipped on the site) the approved copy beside the generator"""
    return 'img/sam/sam-%s.svg' % pose if pose != 'rest' else '_tools/sam/approved/sam-rest.svg'


@pytest.fixture
def sam_page(browser):
    """sam_page(body_html, reduced=False, width=1200, height=800) -> page at http://sam.test/ with sam-live.css and .js"""
    contexts = []

    def _open(body, reduced=False, width=1200, height=800, scale=1):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=scale,
                                  reduced_motion='reduce' if reduced else 'no-preference', service_workers='block')
        contexts.append(ctx)
        page = ctx.new_page()
        page.errors = []
        page.on('pageerror', lambda e: page.errors.append(str(e)))
        html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/assets/sam-live.css">'
                '<style>body{margin:0;background:#fff}.sam-live{width:160px}</style></head><body>%s'
                '<script src="/assets/sam-live.js"></script></body></html>' % body)

        def route(r):
            url = r.request.url
            if r.request.method != 'GET' or not url.startswith(ORIGIN + '/'):
                return r.abort()
            rel = url[len(ORIGIN) + 1:].split('?')[0]
            if rel == '':
                return r.fulfill(status=200, content_type='text/html', body=html)
            f = os.path.realpath(os.path.join(ROOT, rel))
            if not f.startswith(ROOT + os.sep) or not os.path.isfile(f):
                return r.fulfill(status=404, body='')
            ct = {'.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml'}.get(os.path.splitext(f)[1], 'text/plain')
            return r.fulfill(status=200, content_type=ct, body=open(f, 'rb').read())
        ctx.route('**/*', route)
        page.goto(ORIGIN + '/')
        page.wait_for_function('() => [...document.querySelectorAll(".sam-live")].every(e => e.querySelector("svg.sam-rig"))')
        return page

    yield _open
    for c in contexts:
        c.close()


def span(pose, extra=''):
    return '<span class="sam-live" data-pose="%s"%s><img src="/img/sam/sam-%s.svg" alt=""></span>' % (pose, extra, pose if pose != 'rest' else 'wave')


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
    r = subprocess.run([node, os.path.join(ROOT, '_tools', 'sam', 'test_same_look.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize('pose', POSES)
def test_rigged_pose_at_rest_draws_the_approved_still(sam_page, pose):
    """At rest the rigged pose renders like the approved still at 2x. Allowed: under 0.5% of pixels differing at all, and
    under 0.05% by more than 16 of 255 on any channel. The only differences are anti-aliasing along the sleeve edges,
    where one sleeve curve is now drawn as two exact halves (the elbow), and the edge of the hidden elbow discs.
    The same holds for the upgraded span with sam-live.css and sam-live.js loaded (nothing in them changes the still)."""
    still, live = read(still_file(pose)), read('img/sam/live/sam-%s.svg' % pose)
    # each render goes into the same box at the same place: the same drawing at another place on the page differs by
    # about 0.5% of pixels from raster tiling alone, which would hide what this check is for
    page = sam_page('<span class="sam-live" id="s" data-pose="%s" style="width:320px">%s</span>' % (pose, live),
                    reduced=True, width=400, height=600, scale=2)
    shots = {}
    for label, svg in (('still', still), ('rigged svg', live), ('still again', still)):
        page.evaluate('(t) => { const s = document.getElementById("s"); s.innerHTML = t; s.querySelector("svg").style.display = "block"; }', svg)
        shots[label] = page.locator('#s').screenshot()
    # back to the still <img> fallback, then let sam-live.js fetch and inline img/sam/live/sam-<pose>.svg itself
    page.evaluate('(p) => { const s = document.getElementById("s"); s.innerHTML = "<img alt=\'\' src=\'/" + p + "\'>"; s._sam = 0; SamLive.scan(); }', still_file(pose))
    page.wait_for_function('() => document.querySelector("#s svg.sam-rig")')
    shots['upgraded span'] = page.locator('#s').screenshot()  # the rigged svg as sam-live.js leaves it, with the CSS on
    r = shot_diff(page, shots['still'], shots['still again'])
    assert r['any'] == 0, 'the same still rendered twice differs: the comparison is not stable'
    for label in ('rigged svg', 'upgraded span'):
        r = shot_diff(page, shots['still'], shots[label])
        print('%s %s: %.3f%% of pixels differ, %.4f%% by more than 16, max %d' % (pose, label, 100.0 * r['any'] / r['n'], 100.0 * r['big'] / r['n'], r['mx']))
        assert r['any'] / r['n'] < 0.005 and r['big'] / r['n'] < 0.0005, '%s %s: %d of %d pixels differ (%d by more than 16, max %d)' % (
            pose, label, r['any'], r['n'], r['big'], r['mx'])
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
        assert d == '%gs' % (MOVES[m] / 1000.0) and MOVES[m] <= 1600, '%s lasts %s' % (m, d)
    assert page.evaluate(RUNNING) > len(MOVES), 'the moves did not start'
    page.wait_for_function('() => document.getAnimations().length === 0', timeout=12000)
    log = page.evaluate('() => log')
    for m, dur in MOVES.items():
        assert dur <= 1600
        ends = [e for e in log if e[0] == m]
        assert ends and ends[0][1] == 'sam-k', '%s: no end of move' % m
        assert ends[0][2] < dur + 1000, '%s took %d ms of wall time (move %d ms; slack for a busy test machine)' % (m, ends[0][2], dur)
        blinks = ends[1:]
        assert len(blinks) == (0 if m in ('blink', 'settle') else 1), '%s: %d blink phases after the move' % (m, len(blinks))
    left = page.evaluate('''() => [...document.querySelectorAll('.sam-live [class^="s-"]')].filter(g => {
        const t = getComputedStyle(g).transform; return t !== 'none' && !g.classList.contains('s-lids'); }).length''')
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
    assert size < 3072, 'sam-live.css + sam-live.js are %d bytes gzip (budget 3072)' % size
    assert not re.search(r'setInterval|setTimeout|requestAnimationFrame', js), 'sam-live.js uses a timer'
    assert 'infinite' not in css, 'an endless animation in sam-live.css'
    assert css.count('@media (prefers-reduced-motion:no-preference)') == 1 and '@keyframes' not in css.split('@media')[0]
    for rel in ('assets/sam-live.css', 'assets/sam-live.js', '_tools/sam/APP_PORT.md', '_tools/sam/demo.html', '_tools/sam/moves.js'):
        assert '\u2014' not in read(rel), 'em dash in ' + rel


def test_sam_is_not_on_any_page_yet():
    """this round builds Sam live only; placing him on pages is the next round"""
    for rel in ('index.html', 'portal/index.html', 'start/index.html'):
        assert 'sam-live' not in read(rel), 'sam-live is on ' + rel
