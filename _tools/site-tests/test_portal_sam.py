"""Sam in every view of the client portal (assets/portal-app.js PART r20, its CSS PART; the road look, Dec 23, 2026).
  - one Sam per view, standing on the road in that view's scene (standing still on Plan & billing, none on Delete my account);
  - each view that comes to the front plays its motion once; a redraw of the same view never replays it;
  - a win makes the view's own Sam act (yes, approve, cheer) with a ring of lines, and no second (pop-up) Sam appears;
  - Reduce Motion: everything is still, also when it is turned on while a view is moving;
  - the tab going to the background stops every motion at its end state, and nothing replays on return;
  - no timer and no fetch in the r20 code, no new interval anywhere in the portal, and nothing loops.
Demo portal only (made-up data, nothing is sent). The same blocks as conftest.py: GET to the site only."""
import os
import re

import pytest

from conftest import ROOT

# test-only: a log of every move class a portal Sam gets (sam-live.js keeps no list of its own)
LOG = '''window.SAM_SOFT = true; window.__samLog = []; new MutationObserver(function (ms) {
  var first = new Map();
  ms.forEach(function (m) { if (!first.has(m.target)) first.set(m.target, m.oldValue || ''); });
  first.forEach(function (old, el) { if (!el.classList || !el.classList.contains('sam-live')) return;
    var was = old.match(/(^|\\s)m-[a-z-]+/g) || [], h = el.closest('.sp-head');
    (el.className.match(/(^|\\s)m-[a-z-]+/g) || []).forEach(function (c) {
      if (was.map(function (x) { return x.trim(); }).indexOf(c.trim()) < 0) window.__samLog.push([h ? h.getAttribute('data-sp') : '?', c.trim()]); }); }); })
  .observe(document, { attributes: true, attributeOldValue: true, attributeFilter: ['class'], subtree: true });'''

SAMS = '''() => [...document.querySelectorAll('#app .sam-live')].map(e => [e.closest('.sp-head') ? e.closest('.sp-head').getAttribute('data-sp') : '?', e.getAttribute('data-pose')])'''
RUNNING = '''() => document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.target
  && a.effect.target.closest && a.effect.target.closest('#app')).map(a => (a.animationName || a.constructor.name) + ' on ' + (a.effect.target.className.baseVal != null ? a.effect.target.className.baseVal : a.effect.target.className))'''
READY = '() => typeof S !== "undefined" && S.status === "ready" && typeof spSamHtml === "function"'


@pytest.fixture
def portal(browser, base_url, is_live):
    ctxs = []

    def _open(path='/portal/?demo=1', reduced=False, width=1280, height=900, ready=True):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, service_workers='block',
                                  reduced_motion='reduce' if reduced else 'no-preference', locale='en-US', timezone_id='America/New_York')
        ctxs.append(ctx)
        page = ctx.new_page()
        page.requests, page.errors = [], []
        page.on('pageerror', lambda e: page.errors.append(str(e)))

        def route(r):
            if r.request.method != 'GET' or not r.request.url.startswith(base_url + '/') or '/cdn-cgi/' in r.request.url:
                return r.abort()
            page.requests.append(r.request.url[len(base_url):])
            return r.continue_()
        ctx.route('**/*', route)
        page.add_init_script(LOG)
        page.goto(base_url + path, wait_until='load')
        if is_live and not page.evaluate('() => typeof spSamHtml === "function"'):
            pytest.skip('the portal Sam (r20) is not on the live site yet')
        if ready:
            page.wait_for_function(READY, timeout=45000)
        return page

    yield _open
    for c in ctxs:
        c.close()


def plays(page):
    return [x for x in page.evaluate('() => window.__samLog') if x[1] not in ('m-blinks', 'm-idle')]


def settle(page, timeout=45000):
    page.wait_for_function(RUNNING.replace('.map(', '.filter(() => true).map(') + '.length === 0', timeout=timeout)


# ---------------- one Sam per view ----------------

TABS = [('home', 'homeHello', 'wave'), ('jobs', 'jobsWaiting', 'check'), ('docs', 'docsWaiting', 'hold'), ('apps', 'ivSoon', 'hold'),
        ('iv', 'ivSoon', 'hold'), ('more', 'more', 'wave'), ('feedback', 'feedback', 'wave'), ('prefs', 'prefs', 'check'),
        ('fit', 'fit', 'think'), ('practice', 'practice', 'point'), ('offer', 'offer', 'think'), ('training', 'training', 'check')]


def test_one_sam_per_view(portal):
    page = portal(reduced=True)
    for view, place, pose in TABS:
        page.evaluate('v => go(v)', view)
        assert page.evaluate(SAMS) == [[place, pose]], (view, page.evaluate(SAMS))
        # in the header, decorative
        assert page.evaluate('() => !!document.querySelector("#app header.sky .wrap > .sp-head[aria-hidden=true] .sam-live")'), view
    page.evaluate('() => go("feedback", true)')
    assert page.evaluate(SAMS) == [['help', 'think']]
    # on Plan & billing he only stands there (the lead, Dec 23, 2026); none on Delete my account (deletion text kept plain)
    for view, sams in (('billing', [['billing', 'rest']]), ('delete', [])):
        page.evaluate('v => go(v)', view)
        if page.evaluate('() => S.view') == view:
            assert page.evaluate(SAMS) == sams, view
    assert not page.errors


def test_one_sam_by_state_and_on_the_other_screens(portal):
    page = portal(reduced=True)
    # Home, Jobs and Documents with nothing to do rest; a closed posting this week thinks, no jobs yet scouts
    page.evaluate('''() => { S.data.jobs.forEach(j => { if (!ansOf(j)) j.answer = 'Yes'; }); S.data.docs.forEach(d => { d.status = 'Approved'; }); go('jobs'); }''')
    assert page.evaluate(SAMS) in ([['jobsDone', 'rest']], [['jobsClosed', 'think']])
    page.evaluate('() => { S.data.jobs = []; render(); }')
    assert page.evaluate(SAMS) == [['jobsEmpty', 'check']]
    page.evaluate('() => go("docs")')
    assert page.evaluate(SAMS) == [['docsDone', 'rest']]
    page.evaluate('() => { S.data.docs = []; render(); }')
    assert page.evaluate(SAMS) == [['docsEmpty', 'wave']]
    assert page.evaluate('() => document.querySelectorAll("#app .card.empty .sam-live").length') == 0, 'a second Sam in the empty state'
    # the interview prep page: none in the header, one small still Sam below all the details (Reef's rule in the app)
    page.goto(page.url.split('/portal/')[0] + '/portal/?demo=1', wait_until='load')
    page.wait_for_function(READY)
    ok = page.evaluate('''() => { const x = (S.data.apps || []).filter(a => pvHas(a))[0]; if (!x) return false; openPrep(x.id); return S.view === 'prep'; }''')
    if ok:
        assert page.evaluate(SAMS) == [['prep', 'hold']]
        assert page.evaluate('() => !document.querySelector("#app header .sp-head") && document.querySelector("#app .pmain > .sp-head:last-child").getAttribute("data-spmove")') == ''
    # a review screen and an apply screen
    page.evaluate('''() => { const j = S.data.jobs.filter(j => jobDocs(j).length)[0]; openFlow('review', j.id); }''')
    assert page.evaluate(SAMS) == [['review', 'hold']]
    # the swipe deck: one Sam beside the cards, a resting one once all caught up
    page.evaluate('() => closeFlow()')
    page.evaluate('() => { S.deck = { ids: [S.data.jobs[0].id], i: 0, more: false, qFor: null, y: 0, tried: {} }; render(); }')
    assert page.evaluate(SAMS) == [['deck', 'hold']]
    page.evaluate('() => { S.deck = { ids: [], i: 0, more: false, qFor: null, y: 0, tried: {} }; render(); }')
    assert page.evaluate(SAMS) == [['deckDone', 'rest']]
    assert page.evaluate('() => document.querySelectorAll(".sam-live").length') == 1
    page.evaluate('() => { S.deck = null; document.body.classList.remove("deck-lock"); render(); }')
    # opening, error and offline screens
    page.evaluate('() => { S.status = "loading"; render(); }')
    assert page.evaluate(SAMS) == [['loading', 'check']]
    page.evaluate('() => { S.status = "error"; S.errKind = "offline"; render(); }')
    assert page.evaluate(SAMS) == [['offline', 'think']]
    page.evaluate('() => { S.errKind = "net"; render(); }')
    assert page.evaluate(SAMS) == [['offline', 'think']]
    assert not page.errors


def test_sign_in_has_one_waving_sam(portal):
    page = portal('/portal/', ready=False)
    page.wait_for_function('() => typeof S !== "undefined" && S.status === "signin"', timeout=45000)
    assert page.evaluate(SAMS) == [['signin', 'wave']]
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-wave")', timeout=45000)
    # the email box and its button are still there and usable
    assert page.locator('#email').is_visible() and page.locator('#linkBtn').is_enabled()
    assert not page.errors


# ---------------- motion: once per view, never on a redraw ----------------

def test_each_view_plays_once_when_it_comes_to_the_front(portal):
    page = portal()
    page.evaluate('() => go("more")')
    page.wait_for_function('() => window.__samLog.some(x => x[0] === "more" && x[1] === "m-wave")', timeout=45000)
    settle(page)
    for _ in range(3):
        page.evaluate('() => render()')
        page.wait_for_timeout(300)
    assert [x for x in plays(page) if x[0] == 'more'] == [['more', 'm-wave']], plays(page)
    assert page.evaluate(RUNNING) == [], 'a redraw replayed motion'
    # another view, then back: each arrival plays again, once
    page.evaluate('() => go("jobs")')
    page.wait_for_function('() => window.__samLog.some(x => x[0] === "jobsWaiting" && x[1] === "m-scout")', timeout=45000)
    page.evaluate('() => go("more")')
    page.wait_for_function('() => window.__samLog.filter(x => x[0] === "more" && x[1] === "m-wave").length === 2', timeout=45000)
    settle(page)
    assert not page.errors


def test_the_app_motion_plays_and_ends(portal):
    """Sam arrives, the page's parts slide up one after another, the decided count counts up, the interest ring draws"""
    page = portal()
    page.evaluate('''() => { window.__cnt = []; go('jobs'); const el = document.querySelector('.sp-cnt');
      window.__cnt.push(el.textContent); requestAnimationFrame(function f() { if (!el.isConnected) return; window.__cnt.push(el.textContent);
        if (window.__cnt.length < 60) requestAnimationFrame(f); }); }''')
    names = page.evaluate('() => document.getAnimations().map(a => a.animationName)')
    for n in ('spUp', 'spArrive'):
        assert n in names, (n, names)
    if page.evaluate('() => !!document.querySelector("#app .sp-ring")'):
        assert 'spRing' in names
    page.wait_for_timeout(900)
    seen = page.evaluate('() => window.__cnt')
    to = page.get_attribute('.sp-cnt', 'data-to')
    assert seen[0] == '0' and seen[-1] == to and len(set(seen)) > 2, seen
    # the stagger: later cards start later, and the entrance is over by 580 ms
    delays = page.evaluate('''() => [...document.querySelectorAll('#app .pmain > *')].slice(0, 8).map(e => getComputedStyle(e).getPropertyValue('--spi').trim() || '0')''')
    assert delays[:3] == ['0', '1', '2'] and max(int(d) for d in delays) <= 6, delays
    settle(page)
    assert page.evaluate(RUNNING) == []
    assert page.text_content('.sp-cnt') == to


# ---------------- wins ----------------

def test_a_win_cheers_the_views_own_sam(portal):
    page = portal()
    page.evaluate('() => go("docs")')
    settle(page)
    page.click('[data-approve]')
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-approve")', timeout=45000)
    assert page.evaluate('() => document.querySelectorAll("#app .sp-head.sp-win").length + document.querySelectorAll("#app .sp-head .sp-burst").length') >= 1
    assert page.evaluate('() => document.querySelectorAll(".sam-live").length') == 1, 'a second Sam appeared'
    assert page.evaluate('() => !document.querySelector(".r52-cheer")')
    settle(page)
    assert page.evaluate('() => !document.querySelector("#app .sp-head.sp-win")'), 'the rays did not end'
    # a saved Yes is a win too
    page.evaluate('() => { window.__samLog.length = 0; go("jobs"); }')
    settle(page)
    page.evaluate('() => { window.__samLog.length = 0; }')
    page.evaluate('''() => { const j = S.data.jobs.filter(j => !ansOf(j) && !j.closed)[0]; j.answer = 'Yes'; render(); }''')
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-yes")', timeout=45000)
    assert not page.errors


def test_the_prep_sam_never_moves(portal):
    page = portal()
    ok = page.evaluate('''() => { const x = (S.data.apps || []).filter(a => pvHas(a))[0]; if (!x) return false; openPrep(x.id); return S.view === 'prep'; }''')
    if not ok:
        pytest.skip('no prep sheet in the demo data')
    page.evaluate('() => spWin()')
    page.wait_for_timeout(900)
    assert plays(page) == [x for x in plays(page) if x[0] != 'prep'], plays(page)


# ---------------- Reduce Motion ----------------

def test_reduced_motion_is_still_everywhere(portal):
    page = portal(reduced=True)
    for view, _, _ in TABS:
        page.evaluate('v => go(v)', view)
        assert page.evaluate(RUNNING) == [], view
        assert page.evaluate('() => !document.getElementById("app").classList.contains("sp-in")'), view
        # the still image, never upgraded to the moving Sam
        assert page.evaluate('() => !!document.querySelector("#app .sp-head img.sp-sami") && !document.querySelector("#app .sp-head canvas")'), view
    page.evaluate('() => go("jobs")')
    assert page.text_content('.sp-cnt') == page.get_attribute('.sp-cnt', 'data-to')
    page.evaluate('() => go("docs")')
    page.click('[data-approve]')
    page.wait_for_timeout(600)
    assert page.evaluate(RUNNING) == []
    assert not page.evaluate('() => document.querySelector("#app .sp-win")')
    assert plays(page) == []
    assert not [r for r in page.requests if 'sam3d.' in r], 'the moving Sam was downloaded under Reduce Motion'
    assert not page.errors


def test_reduce_motion_turned_on_mid_view_stops_everything(portal):
    page = portal()
    page.evaluate('() => go("jobs")')
    page.wait_for_timeout(120)
    assert page.evaluate(RUNNING) != [], 'nothing was moving to stop'
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_timeout(100)
    assert page.evaluate(RUNNING) == []
    assert page.evaluate('() => !/(^|\\s)m-/.test(document.querySelector("#app .sp-head .sam-live").className)')
    assert page.text_content('.sp-cnt') == page.get_attribute('.sp-cnt', 'data-to')
    # and it stays still: a redraw and another view play nothing
    n = len(plays(page))
    page.evaluate('() => { render(); go("more"); }')
    page.wait_for_timeout(500)
    assert page.evaluate(RUNNING) == [] and len(plays(page)) == n


# ---------------- the tab in the background ----------------

HIDE = '''(h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h });
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => h ? 'hidden' : 'visible' });
  document.dispatchEvent(new Event('visibilitychange')); }'''


def test_hidden_tab_stops_motion_at_its_end_state(portal):
    page = portal()
    page.wait_for_function('() => [...document.querySelectorAll("#app .sam-live")].every(e => e.querySelector("canvas"))', timeout=45000)
    settle(page)
    page.evaluate('() => go("jobs")')
    page.wait_for_function('() => /(^|\\s)m-scout/.test(document.querySelector("#app .sp-head .sam-live").className)', timeout=45000)
    assert page.evaluate(RUNNING) != []
    page.evaluate(HIDE, True)
    assert page.evaluate(RUNNING) == []
    assert page.evaluate('() => !/(^|\\s)(m-|sam-hold)/.test(document.querySelector("#app .sp-head .sam-live").className)')
    assert page.text_content('.sp-cnt') == page.get_attribute('.sp-cnt', 'data-to')
    n = len(plays(page))
    page.evaluate(HIDE, False)
    page.wait_for_timeout(600)
    assert page.evaluate(RUNNING) == [] and len(plays(page)) == n, 'something replayed when the tab came back'
    # a win while hidden does nothing
    page.evaluate(HIDE, True)
    page.evaluate('() => spWin()')
    assert page.evaluate(RUNNING) == []
    assert not page.errors


# ---------------- no timers, no polling, no loops ----------------

def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


def part(text, start):
    a = text.index(start)
    b = text.find('/* ================================ PART:', a + 10)
    return text[a:] if b < 0 else text[a:b]


def test_no_timer_or_polling_added():
    js = part(read('assets/portal-app.js'), '/* ================================ PART: r20,')
    for bad in ('setInterval', 'setTimeout', 'requestIdleCallback', 'fetch(', 'XMLHttpRequest', 'post(', 'get({', 'refreshData', 'sendBeacon'):
        assert bad not in js, 'the r20 code uses ' + bad
    # the portal keeps exactly the intervals it had: the practice countdown (stopped off its screen)
    assert len(re.findall(r'setInterval\(', read('assets/portal-app.js'))) == 1
    assert 'R44_TICK = setInterval(' in read('assets/portal-app.js')
    assert 'setInterval(' not in read('portal/index.html')


def test_no_polling_while_a_view_sits(portal):
    page = portal()
    settle(page)
    page.evaluate('() => go("jobs")')
    page.wait_for_timeout(500)
    n = len(page.requests)
    page.wait_for_timeout(2500)
    assert page.requests[n:] == [], page.requests[n:]


def test_nothing_loops():
    css = part(read('assets/portal-app.css'), '/* ================================ PART: r20,')
    assert 'infinite' not in css and 'iteration-count' not in css
    for rel in ('assets/portal-app.css', 'assets/sam-live.css'):
        assert not re.search(r'(skel|sp-|sam)[^{}]*\{[^}]*infinite', read(rel)), rel


def test_every_portal_animation_ends(portal):
    page = portal()
    for view in ('home', 'jobs', 'docs', 'iv', 'more', 'practice'):
        page.evaluate('v => go(v)', view)
        page.wait_for_timeout(80)
        endless = page.evaluate('''() => document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest
          && a.effect.target.closest('#app') && !isFinite(a.effect.getComputedTiming().endTime)).map(a => a.animationName)''')
        assert endless == [], (view, endless)
        settle(page)
    assert not page.errors


# ---------------- review fixes (Dec 17, 2026) ----------------

def test_stills_of_the_offline_and_opening_screens_are_precached(portal):
    """offline, "couldn't reach" and "Opening your portal" show Sam's still with no connection: sw.js must precache each one
    (and the sign-in wave). The moving versions need not be: when their fetch fails, sam-live.js keeps the still."""
    sw = read('sw.js')
    page = portal(reduced=True)
    srcs = {}
    for name, js in (('loading', 'S.status = "loading"'), ('offline', 'S.status = "error"; S.errKind = "offline"'),
                     ('unreachable', 'S.status = "error"; S.errKind = "net"'), ('signin', 'S.status = "signin"')):
        page.evaluate('() => { %s; render(); }' % js)
        srcs[name] = page.evaluate('() => [...document.querySelectorAll("#app .sp-head img")].map(i => i.getAttribute("src"))')
        assert len(srcs[name]) == 1, (name, srcs[name])
    for name, ss in srcs.items():
        for src in ss:
            assert "'%s'" % src in sw, '%s: %s is not precached in sw.js' % (name, src)


# Plan & billing and Delete my account are about money and leaving: no motion at all, a standing Sam on the first and none on the second (the road look, Dec 23, 2026; before it
# the billing page drew a path, slid its parts in and ran a shine over the plan card)
ANIMS = '''() => document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('#app'))
  .map(a => a.animationName + ' ' + (a.effect.target.getAttribute('class') || a.effect.target.tagName) + ' x' + a.effect.getComputedTiming().iterations).sort()'''


@pytest.mark.parametrize('width', [1280, 375])
def test_billing_and_delete_are_still(portal, width):
    page = portal('/portal/?demo=1&v=more', width=width)
    for view in ('billing', 'delete'):
        page.wait_for_timeout(1500)
        page.evaluate('v => go(v)', view)
        assert page.evaluate('() => S.view') == view
        page.wait_for_timeout(100)
        assert page.evaluate(ANIMS) == [], (view, page.evaluate(ANIMS))
        page.evaluate('() => window.scrollTo(0, document.body.scrollHeight)')
        page.wait_for_timeout(200)
        assert page.evaluate(ANIMS) == [], (view, page.evaluate(ANIMS))
        assert page.evaluate(SAMS) == ([['billing', 'rest']] if view == 'billing' else [])
        page.evaluate('() => go("more")')


ALLOWED_LOOPS = {'dkspin'}  # the deck's "Saving..." spinner


def test_no_endless_animation_anywhere_in_the_portal(portal):
    """owner, Dec 17, 2026: no animation in the portal repeats without end, Plan & billing included. One known loop is listed
    for a later decision: the deck's "Saving..." spinner (dkspin)."""
    endless = '''() => document.getAnimations().filter(a => a.effect && a.effect.getComputedTiming().iterations === Infinity).map(a => a.animationName)'''
    for width in (1280, 375):
        page = portal('/portal/?demo=1&v=more', width=width)
        for view in ('home', 'jobs', 'docs', 'apps', 'iv', 'more', 'feedback', 'prefs', 'fit', 'practice', 'offer', 'training', 'billing', 'delete'):
            page.evaluate('v => go(v)', view)
            page.wait_for_timeout(250)
            page.evaluate('() => window.scrollTo(0, document.body.scrollHeight)')
            page.wait_for_timeout(250)
            assert page.evaluate(endless) == [], (width, view, page.evaluate(endless))
        page.evaluate('() => go("feedback", true)')
        page.evaluate('() => { const x = S.data.apps.filter(a => pvHas(a))[0]; if (x) openPrep(x.id); }')
        page.wait_for_timeout(250)
        assert page.evaluate(endless) == []
    # and in the stylesheets, only the known loop says infinite
    for rel in ('portal/index.html', 'assets/portal-app.css', 'assets/sam-live.css'):
        for m in re.finditer(r'animation:\s*([\w-]+)[^;}]*\binfinite\b', read(rel)):
            assert m.group(1) in ALLOWED_LOOPS, '%s: %s repeats forever' % (rel, m.group(0))
    # the portal never draws site.js's scene, whose glow and drift are endless
    assert 'SP.scene(' not in read('portal/index.html') + read('assets/portal-app.js')


def test_a_win_with_sam_scrolled_away_is_dropped(portal):
    page = portal(width=390, height=700)  # on a computer the scene stays in view; on a phone it scrolls away
    page.evaluate('() => go("jobs")')
    settle(page)
    page.evaluate('() => { window.scrollTo(0, 1600); }')
    page.wait_for_timeout(400)
    assert page.evaluate('() => document.querySelector("#app .sp-head").getBoundingClientRect().bottom < 0')
    n = len(plays(page))
    page.evaluate('() => spWin()')
    page.wait_for_timeout(300)
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(1200)
    assert len(plays(page)) == n, 'a cheer saved while he was off screen played later: %s' % plays(page)[n:]
    assert not page.evaluate('() => document.querySelector("#app .sp-win")')
    # in view, a win still cheers
    page.evaluate('() => spWin()')
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-cheer")', timeout=45000)
