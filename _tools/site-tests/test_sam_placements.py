"""Sam on real pages. Dec 9, 2026: the first placements; Dec 17: the portal (test_portal_sam.py); Dec 22: the 3D Sam, on every page
people read (owner, Dec 22, 2026: "I want to put live 3d Sam on all pages"; this replaces the earlier rule that kept him off Privacy,
Terms, pricing and the sample pages).
  - home (rebuilt Dec 22, 2026, owner: what he does must match what the section says): the live road is test_road.py; below it he gives
    a thumbs up beside "A good fit", shakes his head beside "Not a fit", holds up a tool, listens beside the questions, and waves at the
    close (focus timing);
  - every inner page: one Sam in the place at the top (_tools/road_pages.py holds the table), never over words or buttons;
  - intake: welcome and done; portal: one per view.
Each plays once per page view, never again on scroll back or re-render, is hidden from screen readers, moves nothing on the page,
stops when done, and is exactly the still image without JavaScript or under reduced motion.
The pages come from the local copy (or SP_BASE_URL) with the same blocks as conftest.py: GET to the site only."""
import importlib.util
import os
import re

import pytest

from conftest import ROOT

HOME_SAMS = {'home-fit': 'thumbs', 'home-notfit': 'no', 'home-tools': 'present', 'home-faq': 'listen', 'home-close': 'wave'}
_spec = importlib.util.spec_from_file_location('road_pages', os.path.join(ROOT, '_tools', 'road_pages.py'))
PLACE = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PLACE)
SCENES = PLACE.PAGES  # every inner page has a Sam in the place at the top
LIVE = '() => [...document.querySelectorAll(".sam-live")].every(e => e._sam === 2 && e.querySelector("canvas"))'
# test-only: a log of every move class Sam gets (sam-live.js keeps no list of its own)
LOG = '''window.SAM_SOFT = true; window.__samLog = []; new MutationObserver(function (ms) {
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
    # by position in the page, because a still is swapped for his canvas while this walks
    for i in range(page.locator(sel).count()):
        page.evaluate('([s, i]) => { const e = document.querySelectorAll(s)[i]; if (e) e.scrollIntoView({ block: "center" }); }', [sel, i])
        page.wait_for_timeout(250)


def wake_all(page):
    """he is fetched and set up only near the screen, so walk down the page until every Sam is live"""
    for _ in range(12):
        scroll_through(page, '.sam-live > *')
        if page.evaluate(LIVE):
            return
        page.wait_for_timeout(500)
    raise AssertionError('not every Sam became live')


def end_idle(page):
    """the idle lasts up to 30 s; the checks finish it instead of waiting"""
    page.evaluate('() => document.getAnimations().forEach(a => { const t = a.effect && a.effect.target; if (t && t.classList.contains("m-idle")) a.finish(); })')


def test_home_sams_play_once_each_and_stop(site_page):
    page = site_page('/')
    page.set_default_timeout(60000)
    wake_all(page)
    want = sorted([k, 'm-' + m] for k, m in HOME_SAMS.items())
    for _ in range(8):
        if len(plays(page)) >= len(want):
            break
        scroll_through(page, '.sam-live > *')
    for _ in range(60):
        end_idle(page)
        if page.evaluate(SAM_IDLE):
            break
        page.wait_for_timeout(250)
    first = plays(page)
    assert sorted(first) == want, first
    # back up and down again: nothing replays
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(300)
    scroll_through(page, '.sam-live > *')
    page.wait_for_timeout(500)
    assert plays(page) == first, 'a Sam played again on scroll back'
    # the close Sam is focus timing, the others short
    assert page.get_attribute('[data-once="home-close"]', 'data-timing') == 'focus'
    assert all(page.get_attribute('[data-once="%s"]' % k, 'data-timing') is None for k in HOME_SAMS if k != 'home-close')
    # decorative: hidden from screen readers, never focusable
    assert page.evaluate('() => [...document.querySelectorAll(".sam-live canvas")].every(s => s.getAttribute("aria-hidden") === "true" && !s.getAttribute("role") && s.tabIndex < 0)')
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
    page.set_default_timeout(60000)
    wake_all(page)
    page.evaluate('() => window.scrollTo(0, 0)')
    after = boxes(page, '.sam-live canvas')
    assert len(before) == 5 and before == after, (before, after)
    shifts = page.evaluate('() => window.__shifts')
    assert not [s for s in shifts if s['sam']], shifts


def test_home_without_javascript_is_the_stills(site_page):
    page = site_page('/', js=False)
    imgs = page.evaluate('() => [...document.querySelectorAll(".sam-live img")].map(i => i.getAttribute("src").split("?")[0])')
    assert imgs == ['/img/sam/3d/sam-%s.webp' % p for p in ('hold', 'shrug', 'hold', 'rest', 'cheer')]


def test_home_reduced_motion_keeps_the_stills(site_page):
    page = site_page('/', reduced=True)
    scroll_through(page, '.sam-live img')
    page.wait_for_timeout(500)
    assert page.evaluate('() => document.querySelectorAll(".sam-live img").length') == 5
    assert page.evaluate('() => document.querySelectorAll(".sam-live canvas").length') == 0
    assert not [r for r in page.requests if 'sam3d.' in r], 'the moving Sam was downloaded under reduced motion'
    assert plays(page) == []


def portal_empty(page):
    page.wait_for_function('() => typeof S !== "undefined" && S.status === "ready"', timeout=10000)
    # r20: Sam plays as a view comes to the front, so empty Documents is opened from another view (Jobs: he scouts there)
    page.evaluate('() => { S.data.docs = []; S.view = "jobs"; render(); go("docs"); }')


def test_portal_empty_docs_waves_once_per_view(site_page):
    page = site_page('/portal/?demo=1&v=docs')
    portal_empty(page)
    page.wait_for_function('() => document.querySelector(".sp-head[data-sp=docsEmpty] .sam-live canvas")', timeout=60000)
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-wave")', timeout=30000)
    page.wait_for_function(SAM_IDLE, timeout=30000)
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
    box = page.evaluate(size, '.sp-head .sam-live canvas')
    still = site_page('/portal/?demo=1&v=docs', reduced=True)
    portal_empty(still)
    still.evaluate('() => window.scrollTo(0, 0)'); page.evaluate('() => window.scrollTo(0, 0)')
    assert page.evaluate(size, '.sp-head .sam-live canvas') == still.evaluate(size, '.sp-head .sam-live img'), box
    assert page.get_attribute('.sp-head .sam-live canvas', 'aria-hidden') == 'true'
    assert page.evaluate(SAM_IDLE)
    assert not page.errors


def test_portal_empty_docs_still_under_reduced_motion(site_page):
    page = site_page('/portal/?demo=1&v=docs', reduced=True)
    portal_empty(page)
    page.wait_for_timeout(600)
    assert page.evaluate('() => !!document.querySelector(".sp-head[data-sp=docsEmpty] .sam-live img.sp-sami") && !document.querySelector(".sp-head .sam-live canvas")')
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


# ---------------- every inner page (owner, Dec 22, 2026) ----------------

# pages with no Sam, and why: the email-answer page runs under its own strict policy and is one tap; the offline page has no
# connection to fetch him with; sample/review is a set of documents, shown as documents; the others are not pages people read
NO_SAM = r'(answer/|offline\.html|sample/review/|intake/|google[0-9a-f]+\.html)'
OWN_SAM = {'index.html': 5, 'start/index.html': 0, 'start/v2/index.html': 0, 'portal/index.html': 0}  # placed by hand, or by their scripts


def html_pages():
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        for f in files:
            if f.endswith('.html'):
                yield os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/')


def test_every_page_people_read_has_sam_and_one_version():
    """a new page without him, a page builder that dropped him, or a file with another version stamp fails here"""
    for rel in html_pages():
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        n = len(re.findall(r'<span class="sam-live', text))
        if re.match(NO_SAM, rel):
            assert n == 0 and 'sam-live' not in text, rel
            continue
        assert rel in SCENES or rel in OWN_SAM, '%s has no Sam: add it to _tools/road_pages.py (or to NO_SAM with the reason)' % rel
        assert n == OWN_SAM.get(rel, 1), (rel, n)
        assert 'sam-live.css?v=' in text and 'sam-live.js?v=' in text, rel
        if rel in SCENES:
            assert PLACE.span(*PLACE.PAGES[rel]) in text, '%s is not what road_pages.py writes (run it)' % rel
    for rel in list(html_pages()) + ['sw.js', 'assets/intake2.js', 'assets/portal-app.js']:
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        for v in re.findall(r"(?:sam-live\.(?:css|js)|img/sam/3d/[^?'\"]*(?:' \+ pose \+ ')?\.webp)\?v=([\w-]+)", text):
            assert v == PLACE.SAM, '%s: %s, not %s' % (rel, v, PLACE.SAM)
    assert 'sam3d.' not in re.sub(r'/\*.*?\*/', '', open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read(), flags=re.S), 'the 3D files are precached for people who may never need them'


@pytest.mark.parametrize('width', [1280, 900, 768, 740, 700, 620, 390, 320])
def test_the_scene_sam_covers_no_words_and_widens_no_page(site_page, width):
    """at eight widths, on every page: he is inside the screen, over the picture only, and never blocks a link or button"""
    for rel in sorted(SCENES):
        path = '/no-such-page/' if rel == '404.html' else '/' + rel.replace('index.html', '')
        page = site_page(path, reduced=True, width=width)
        r = page.evaluate("""() => { const i = document.querySelector('.hero-sam'), a = i.getBoundingClientRect(), hit = [];
          document.querySelectorAll('.open h1, .open p, .open a, .open button, main h2, main p, main a, .top a').forEach(e => { if (e.closest('.place') || !e.checkVisibility()) return; /* the links of the closed menu have a place but are not on the screen */
            /* the lines of text themselves (a button counts as its whole box), against his picture without its empty side margins */
            const t = document.createRange(); t.selectNodeContents(e); const in_ = a.width * .14, rs = e.matches('.btn, .tool') ? [e.getBoundingClientRect()] : [...t.getClientRects()];
            if (rs.some(b => b.width && b.height && b.left < a.right - in_ && b.right > a.left + in_ && b.top < a.bottom - 4 && b.bottom > a.top + 4)) hit.push(e.textContent.trim().slice(0, 40)); });
          return { n: document.querySelectorAll('.hero-sam').length, ok: i.complete && i.naturalWidth > 0, w: Math.round(a.width), left: a.left, right: a.right, vw: document.documentElement.clientWidth, over: (() => { const w = document.documentElement.scrollWidth; i.style.display = 'none'; const without = document.documentElement.scrollWidth; i.style.display = ''; return w - without; })(), hit, pe: getComputedStyle(i).pointerEvents }; }""")
        assert r['n'] == 1 and r['ok'], (rel, r)
        assert r['w'] >= 100 and r['over'] <= 0 and r['pe'] == 'none', (rel, width, r)
        shown = r['w'] * .28  # the empty margin at each side of his picture
        assert r['left'] + shown >= 0 and r['right'] - shown <= r['vw'], (rel, width, r)
        assert not r['hit'], (rel, width, r['hit'])
        page.context.close()


def test_a_scene_sam_goes_live_plays_once_and_rests(site_page):
    page = site_page('/services/')
    page.set_default_timeout(60000)
    page.wait_for_function(LIVE)
    page.wait_for_function('() => window.__samLog.length > 0')
    assert plays(page) == [['hero', 'm-tick']]
    for _ in range(60):
        end_idle(page)
        if page.evaluate(SAM_IDLE):
            break
        page.wait_for_timeout(250)
    page.wait_for_function('() => SamLive.state().running === false')
    page.evaluate('() => window.scrollTo(0, 1e5)')
    page.wait_for_timeout(300)
    page.evaluate('() => window.scrollTo(0, 0)')
    page.wait_for_timeout(500)
    assert plays(page) == [['hero', 'm-tick']]
    assert not [s for s in page.evaluate('() => window.__shifts') if s['sam']]
    assert sorted(x.split('?')[0] for x in page.requests if 'sam3d.' in x) == ['/assets/sam3d.bin', '/assets/sam3d.js']
    assert not page.errors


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
    page.wait_for_function('() => document.querySelector("#i2 .sam-live[data-once=intake-hi] canvas")', timeout=60000)
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-wave")', timeout=30000)
    page.wait_for_function(SAM_IDLE, timeout=30000)
    assert page.get_attribute('#i2 .sam-live', 'data-timing') is None, 'the intake Sam is not short timing'
    assert page.get_attribute('#i2 .sam-live canvas', 'aria-hidden') == 'true'
    # he ticks off what is done at each new stop, once; coming back to a stop never plays again (no second wave)
    for sid in ('resume', 'welcome', 'titles', 'welcome'):
        page.evaluate('id => window.__i2go(id)', sid)
        page.wait_for_timeout(300)
    page.wait_for_function(SAM_IDLE, timeout=30000)
    seen = plays(page)
    assert seen[0] == ['intake-hi', 'm-wave'] and len(seen) == len({x[0] for x in seen}), seen
    assert all(x in (['intake-stop2', 'm-tick'], ['intake-stop3', 'm-tick']) for x in seen[1:]), seen
    page.evaluate('id => window.__i2go(id)', 'confirmSend')
    page.wait_for_timeout(200)
    for k in ('agreeTrue', 'agreeTrial'):
        page.check('#i2 [data-b="%s"]' % k)
    page.fill('#i2 [data-k="signature"]', 'Pat Example')
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(300)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_function('() => window.__samLog.some(x => x[1] === "m-cheer")', timeout=30000)
    page.wait_for_function(SAM_IDLE, timeout=30000)
    seen = plays(page)
    assert seen[-1] == ['intake-done', 'm-cheer'] and len(seen) == len({x[0] for x in seen}), seen
    assert all(x[1] == 'm-tick' and x[0] in ('intake-stop2', 'intake-stop3', 'intake-stop5') for x in seen[1:-1]), seen
    assert page.evaluate('() => document.querySelectorAll(".sam-live").length') == 1
    assert not page.errors


def test_intake_sams_are_the_stills_under_reduced_motion(site_page):
    page = intake_page(site_page, reduced=True)
    page.wait_for_timeout(800)
    assert page.evaluate('() => !!document.querySelector("#i2 .sam-live img[src^=\'/img/sam/3d/sam-wave.webp\']") && !document.querySelector("#i2 .sam-live canvas")')
    assert not [r for r in page.requests if 'sam3d.' in r], 'the moving Sam was downloaded under reduced motion'
    assert plays(page) == []
