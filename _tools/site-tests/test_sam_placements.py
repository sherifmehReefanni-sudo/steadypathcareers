"""Sam live on real pages (r2-sam, Dec 9, 2026): the first placements, each replacing a still Sam that was already there.
  - home, "How it works" (#how): the four step Sams tick once each as they scroll into view (short timing);
  - home, closing "Ready when you are.": the cheer Sam waves once (focus timing);
  - portal (r20, Dec 17): the header Sam of each view replaced the wave Sam of empty Documents and empty Jobs; for empty
    Documents he waves once each time the view comes to the front, never on a redraw (short timing). The rest of the portal
    Sam is checked in test_portal_sam.py.
Each plays once per page view, never again on scroll back or re-render, is hidden from screen readers, moves nothing on
the page, stops when done, and is exactly the old still image without JavaScript or under reduced motion.
The pages come from the local copy (or SP_BASE_URL) with the same blocks as conftest.py: GET to the site only."""
import os
import re

import pytest

from conftest import ROOT

HOME_SAMS = ['week-1', 'week-2', 'week-3', 'week-4', 'home-close']
# test-only: a log of every move class Sam gets (sam-live.js keeps no list of its own)
LOG = '''window.__samLog = []; new MutationObserver(function (ms) {
  var first = new Map();
  ms.forEach(function (m) { if (!first.has(m.target)) first.set(m.target, m.oldValue || ''); });
  first.forEach(function (old, el) { if (!el.classList || !el.classList.contains('sam-live')) return;
    var was = old.match(/(^|\\s)m-[a-z-]+/g) || [];
    (el.className.match(/(^|\\s)m-[a-z-]+/g) || []).forEach(function (c) {
      if (was.map(function (x) { return x.trim(); }).indexOf(c.trim()) < 0) window.__samLog.push([el.getAttribute('data-once'), c.trim()]); }); }); })
  .observe(document, { attributes: true, attributeOldValue: true, attributeFilter: ['class'], subtree: true });
window.__shifts = []; new PerformanceObserver(function (l) { l.getEntries().forEach(function (e) {
  window.__shifts.push({ v: e.value, sam: (e.sources || []).some(function (s) { return s.node && s.node.closest && s.node.closest('.sam-live'); }) }); }); })
  .observe({ type: 'layout-shift', buffered: true });'''


@pytest.fixture
def site_page(browser, base_url, is_live):
    if is_live:
        pytest.skip('Sam live is not on the live site yet')
    ctxs = []

    def _open(path, reduced=False, js=True, width=1280, height=800):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, service_workers='block', java_script_enabled=js,
                                  reduced_motion='reduce' if reduced else 'no-preference', locale='en-US')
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
        if js:
            page.add_init_script(LOG)
        page.goto(base_url + path, wait_until='load')
        return page

    yield _open
    for c in ctxs:
        c.close()


# no animation left on Sam (the portal has its own animations elsewhere on the page)
SAM_IDLE = '() => document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest(".sam-live")).length === 0'


def plays(page):
    return [x for x in page.evaluate('() => window.__samLog') if x[1] not in ('m-blinks', 'm-idle')]


def scroll_through(page, sel):
    for el in page.query_selector_all(sel):
        el.scroll_into_view_if_needed()
        page.wait_for_timeout(250)


def test_home_sams_play_once_each_and_stop(site_page):
    page = site_page('/')
    page.wait_for_function('() => [...document.querySelectorAll(".sam-live")].every(e => e.querySelector("svg.sam-rig"))', timeout=10000)
    scroll_through(page, '.sam-live svg')
    page.wait_for_timeout(300)
    page.wait_for_function('() => document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest(".sam-live")).length === 0', timeout=15000)
    first = plays(page)
    assert sorted(first) == sorted([[k, 'm-tick'] for k in HOME_SAMS[:4]] + [['home-close', 'm-wave']]), first
    # back up and down again: nothing replays
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(300)
    scroll_through(page, '.sam-live svg')
    page.wait_for_timeout(500)
    assert plays(page) == first, 'a Sam played again on scroll back'
    # the close Sam is focus timing, the step Sams short
    assert page.get_attribute('[data-once="home-close"]', 'data-timing') == 'focus'
    assert all(page.get_attribute('[data-once="week-%d"]' % i, 'data-timing') is None for i in range(1, 5))
    # decorative: hidden from screen readers, never focusable
    assert page.evaluate('() => [...document.querySelectorAll(".sam-live svg")].every(s => s.getAttribute("aria-hidden") === "true" && s.getAttribute("focusable") === "false" && !s.getAttribute("role"))')
    assert not page.errors


def boxes(page, sel):
    # relative to the step or section Sam stands in (other parts of the page lay out differently with and without JS)
    return page.evaluate('''(sel) => [...document.querySelectorAll(sel)].map(e => { const r = e.getBoundingClientRect(),
      c = e.closest('li, .wrap').getBoundingClientRect();
      return [Math.round(r.x - c.x), Math.round(r.y - c.y), Math.round(r.width), Math.round(r.height)]; })''', sel)


@pytest.mark.parametrize('width', [1280, 390])
def test_home_sams_take_exactly_the_stills_place(site_page, width):
    """the moving Sam sits in exactly the box the still had (desktop and phone), and no layout shift involves him"""
    still = site_page('/', js=False, width=width)
    before = boxes(still, '.sam-live img')
    page = site_page('/', width=width)
    page.wait_for_function('() => [...document.querySelectorAll(".sam-live")].every(e => e.querySelector("svg.sam-rig"))', timeout=10000)
    after = boxes(page, '.sam-live svg')
    assert len(before) == 5 and before == after, (before, after)
    scroll_through(page, '.sam-live svg')
    shifts = page.evaluate('() => window.__shifts')
    assert not [s for s in shifts if s['sam']], shifts


def test_home_without_javascript_is_the_old_stills(site_page):
    page = site_page('/', js=False)
    imgs = page.evaluate('() => [...document.querySelectorAll(".sam-live img")].map(i => i.getAttribute("src").split("?")[0])')
    assert imgs == ['/img/sam/sam-think.svg', '/img/sam/sam-check.svg', '/img/sam/sam-point.svg', '/img/sam/sam-hold.svg', '/img/sam/sam-cheer.svg']


def test_home_reduced_motion_keeps_the_stills(site_page):
    page = site_page('/', reduced=True)
    scroll_through(page, '.sam-live img')
    page.wait_for_timeout(500)
    assert page.evaluate('() => document.querySelectorAll(".sam-live img").length') == 5
    assert page.evaluate('() => document.querySelectorAll(".sam-live svg").length') == 0
    assert not [r for r in page.requests if '/img/sam/live/' in r], 'the moving Sam was downloaded under reduced motion'
    assert plays(page) == []


def portal_empty(page):
    page.wait_for_function('() => typeof S !== "undefined" && S.status === "ready"', timeout=10000)
    # r20: Sam plays as a view comes to the front, so empty Documents is opened from another view (Jobs: he scouts there)
    page.evaluate('() => { S.data.docs = []; S.view = "jobs"; render(); go("docs"); }')


def test_portal_empty_docs_waves_once_per_view(site_page):
    page = site_page('/portal/?demo=1&v=docs')
    portal_empty(page)
    page.wait_for_function('() => document.querySelector(".sp-head[data-sp=docsEmpty] .sam-live svg.sam-rig")', timeout=10000)
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-wave")', timeout=5000)
    page.wait_for_function(SAM_IDLE, timeout=10000)
    # the screen is drawn again (as the portal does on every change): no second wave
    for _ in range(3):
        page.evaluate('() => render()')
        page.wait_for_timeout(400)
    assert [x[1] for x in plays(page) if x[1] == 'm-wave'] == ['m-wave'], plays(page)
    # one Sam: the empty card has none of its own now
    assert page.evaluate('() => document.querySelectorAll(".sam-live").length') == 1
    assert page.evaluate('() => document.querySelectorAll(".e-docs .sam-live").length') == 0
    # the same box as the still image (measured under reduced motion, where the still stays)
    size = '(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; }'
    box = page.evaluate(size, '.sp-head .sam-live svg')
    still = site_page('/portal/?demo=1&v=docs', reduced=True)
    portal_empty(still)
    still.evaluate('() => window.scrollTo(0, 0)'); page.evaluate('() => window.scrollTo(0, 0)')
    assert page.evaluate(size, '.sp-head .sam-live svg') == still.evaluate(size, '.sp-head .sam-live img'), box
    assert page.get_attribute('.sp-head .sam-live svg', 'aria-hidden') == 'true'
    assert page.evaluate(SAM_IDLE)
    assert not page.errors


def test_portal_empty_docs_still_under_reduced_motion(site_page):
    page = site_page('/portal/?demo=1&v=docs', reduced=True)
    portal_empty(page)
    page.wait_for_timeout(600)
    assert page.evaluate('() => !!document.querySelector(".sp-head[data-sp=docsEmpty] .sam-live img.sp-sami") && !document.querySelector(".sp-head .sam-live svg")')
    assert plays(page) == []


def test_portal_keeps_the_still_if_the_script_is_missing(browser, base_url, is_live):
    """if sam-live.js never loads, the portal still draws the still image and nothing breaks"""
    if is_live:
        pytest.skip('Sam live is not on the live site yet')
    ctx = browser.new_context(service_workers='block', reduced_motion='no-preference')
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    ctx.route('**/*', lambda r: r.abort() if (r.request.method != 'GET' or not r.request.url.startswith(base_url + '/')
                                              or 'sam-live' in r.request.url) else r.continue_())
    page.goto(base_url + '/portal/?demo=1&v=docs', wait_until='load')
    portal_empty(page)
    page.wait_for_timeout(300)
    assert page.evaluate('() => !!document.querySelector(".sp-head[data-sp=docsEmpty] .sam-live img.sp-sami")')
    assert not errors, errors
    ctx.close()


# ---------------- the focus rule ----------------

def focus_pages():
    pages = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        for f in files:
            if f.endswith('.html') and 'data-timing="focus"' in open(os.path.join(d, f), encoding='utf-8').read():
                rel = os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/')
                pages.append('/' + re.sub(r'index\.html$', '', rel))
    return pages


def test_focus_timing_is_never_beside_body_text(site_page):
    """data-timing="focus" (moves up to 2.4 s) only where Sam is the focus: no text block over 120 characters beside him
    or around him in the same card or section. Scripts must not build a focus Sam at all (checked by text)."""
    pages = focus_pages()
    assert pages == ['/'], pages  # update this list when a focus Sam is placed on purpose
    for path in pages:
        page = site_page(path, reduced=True)
        bad = page.evaluate('''() => [...document.querySelectorAll('.sam-live[data-timing="focus"]')].flatMap(el => {
          const box = el.closest('.card, section, article, li') || el.parentElement;
          return [...box.querySelectorAll('p, li, blockquote, dd, td')].map(b => b.textContent.trim())
            .filter(t => t.length > 120).map(t => (el.getAttribute('data-once') || '?') + ': ' + t.slice(0, 60)); })''')
        assert not bad, '%s: a focus Sam sits beside body text: %s' % (path, bad)
    for d, dirs, files in os.walk(os.path.join(ROOT, 'assets')):
        for f in files:
            if f.endswith('.js'):
                assert 'data-timing="focus"' not in open(os.path.join(d, f), encoding='utf-8').read(), f
    assert 'data-timing="focus"' not in read_portal()


def read_portal():
    return open(os.path.join(ROOT, 'portal', 'index.html'), encoding='utf-8').read()


def test_no_sam_on_pages_that_must_not_have_him():
    """no moving Sam on Privacy, Terms, pricing or any sample or review page, and the 5-row checklist is not used"""
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        for f in files:
            if not f.endswith(('.html', '.js')):
                continue
            rel = os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/')
            text = open(os.path.join(d, f), encoding='utf-8').read()
            assert 'data-rows="5"' not in text and 'sam-hold-5' not in text, 'the 5-row checklist is used in ' + rel
            if re.match(r'(privacy|terms|pay|sample|answer|services)/', rel):
                assert 'sam-live' not in text, 'Sam live on ' + rel


# ---------------- the intake (short intake, Dec 9, 2026): welcome wave and done cheer, short timing ----------------
INTAKE_SEED = '''(function () { if (sessionStorage.getItem('__s')) return; sessionStorage.setItem('__s', '1');
  var s = %s; s._saved = Date.now(); localStorage.setItem('sp_intake2_preview', JSON.stringify(s)); })();'''


def intake_page(site_page, reduced=False):
    from conftest import INTAKE_DONE
    import json
    page = site_page('/404.html', reduced=reduced, width=390, height=844)  # a same-site page first, so the routes below are set before the form opens
    page.route('**/start/', lambda r: r.fulfill(response=r.fetch(), body=r.fetch().text().replace(' data-preview="off"', '')))
    page.add_init_script(INTAKE_SEED % json.dumps(INTAKE_DONE))
    page.goto(page.url.split('/404.html')[0] + '/start/', wait_until='load')
    return page


def test_intake_sams_wave_and_cheer_once_each(site_page):
    page = intake_page(site_page)
    page.wait_for_function('() => document.querySelector("#i2 .sam-live[data-once=intake-hi] svg.sam-rig")', timeout=10000)
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-wave")', timeout=5000)
    page.wait_for_function(SAM_IDLE, timeout=10000)
    assert page.get_attribute('#i2 .sam-live', 'data-timing') is None, 'the intake Sam is not short timing'
    assert page.get_attribute('#i2 .sam-live svg', 'aria-hidden') == 'true'
    # moving on and coming back draws the welcome again: no second wave
    for sid in ('resume', 'welcome', 'titles', 'welcome'):
        page.evaluate('id => window.__i2go(id)', sid)
        page.wait_for_timeout(300)
    assert plays(page) == [['intake-hi', 'm-wave']], plays(page)
    page.evaluate('id => window.__i2go(id)', 'confirmSend')
    page.wait_for_timeout(200)
    for k in ('agreeTrue', 'agreeTrial'):
        page.check('#i2 [data-b="%s"]' % k)
    page.fill('#i2 [data-k="signature"]', 'Pat Example')
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(300)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-cheer")', timeout=8000)
    page.wait_for_function(SAM_IDLE, timeout=10000)
    assert plays(page) == [['intake-hi', 'm-wave'], ['intake-done', 'm-cheer']], plays(page)
    assert page.evaluate('() => document.querySelectorAll(".sam-live").length') == 1
    assert not page.errors


def test_intake_sams_are_the_stills_under_reduced_motion(site_page):
    page = intake_page(site_page, reduced=True)
    page.wait_for_timeout(800)
    assert page.evaluate('() => !!document.querySelector("#i2 .sam-live img[src^=\'/img/sam/sam-wave.svg\']") && !document.querySelector("#i2 .sam-live svg")')
    assert not [r for r in page.requests if '/img/sam/live/' in r], 'the moving Sam was downloaded under reduced motion'
    assert plays(page) == []
