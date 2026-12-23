"""The home page's road (Dec 22, 2026; _tools/sam/3d/road.src.js). Dec 23, 2026: it opens at the board (the $62,000 stop is gone) and has a phone budget. The page is complete without it: six sections of words over still
pictures. Where a device can draw it, the road is live and Sam acts out each stop. Checked here:
  1. plain: without JavaScript and under reduced motion every stop shows its words and its picture, nothing 3D is downloaded, and
     nothing scrolls sideways;
  2. live: at each stop he does that stop's action, only that stop's words show, and the numbers in the hills are the page's own;
  3. the words are always reachable: links land on their stop, and keyboard focus brings a stop into view;
  4. it stops drawing when the tab is hidden, when it is scrolled away and when nothing has happened for a while;
  5. if the file is missing or the 3D view is lost, the plain page comes back, at the same place in it;
  6. a posting never shows another posting's answer, however fast the buttons are pressed;
  7. every line of words can be read against the real pixels behind it;
  8. it opens at the board, with the board and Sam whole and clear of the words, and scrolling on steps closer;
  9. a phone draws at most 120 thousand triangles and 90 calls in any frame, shadows included, at 1.5 times its pixels, prepares nothing
     new once it is live, and measures nothing on the page while it scrolls.
SP_ROAD_HOLD stops the road's own loop so a check can step it by hand (no waiting on a slow software renderer)."""
import base64
import os
import re

import pytest

from conftest import PRICES, ROOT

STOPS = ['top', 'how', 'standards', 'posted-pay', 'tailor', 'pricing']
ON = "() => document.documentElement.classList.contains('road-on')"


@pytest.fixture
def home(browser, base_url, is_live):
    if is_live:
        pytest.skip('the road is not on the live site yet')
    ctxs = []

    def _open(reduced=False, js=True, width=1280, height=800, hold=True, block=None, path='/', scheme='light', wait=True, dpr=1, touch=False, init=''):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, service_workers='block', java_script_enabled=js, color_scheme=scheme, device_scale_factor=dpr, has_touch=touch,
                                  reduced_motion='reduce' if reduced else 'no-preference', locale='en-US')
        ctxs.append(ctx)
        page = ctx.new_page()
        page.requests, page.errors = [], []
        page.on('pageerror', lambda e: page.errors.append(str(e)))

        def route(r):
            u = r.request.url
            if r.request.method != 'GET' or not u.startswith(base_url + '/') or '/cdn-cgi/' in u or (block and block in u):
                return r.abort()
            page.requests.append(u[len(base_url):])
            return r.continue_()
        ctx.route('**/*', route)
        if js:
            page.add_init_script('window.SAM_SOFT = true;' + ('window.SP_ROAD_HOLD = true;' if hold else '') + init)
        page.goto(base_url + path, wait_until='load')
        if js and not reduced and wait:
            page.wait_for_function(ON, timeout=60000)
        return page

    yield _open
    for c in ctxs:
        c.close()


def plain_ok(page):
    got = page.evaluate("""() => [...document.querySelectorAll('.stop')].map(s => { const w = s.querySelector('.say'), h = w.querySelector('h1, h2'), i = s.querySelector('.view img'), c = getComputedStyle(w);
      return { id: s.id, tall: s.offsetHeight >= innerHeight - 1, words: c.opacity === '1' && c.position !== 'fixed' && h.offsetHeight > 0, inside: w.getBoundingClientRect().bottom <= s.getBoundingClientRect().bottom + 1, pic: i.offsetWidth > 0 }; })""")
    assert [g['id'] for g in got] == STOPS, got
    assert all(g['tall'] and g['words'] and g['inside'] and g['pic'] for g in got), got
    assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth'), 'the page scrolls sideways'
    assert page.evaluate("() => document.querySelector('h1').getBoundingClientRect().top >= document.querySelector('.top .wrap').getBoundingClientRect().bottom") or page.evaluate('() => scrollY'), 'the header covers the first words'


@pytest.mark.parametrize('width,height', [(1280, 800), (390, 760), (320, 600), (844, 390), (820, 1180)])
@pytest.mark.parametrize('how', ['no script', 'reduced motion'])
def test_the_page_is_complete_without_the_road(home, how, width, height):
    page = home(reduced=how == 'reduced motion', js=how != 'no script', width=width, height=height)
    plain_ok(page)
    for i in range(6):
        page.locator('.stop').nth(i).scroll_into_view_if_needed()
        page.wait_for_timeout(120)
    page.wait_for_timeout(300)
    if how != 'no script':
        assert page.evaluate("() => [...document.querySelectorAll('.view img')].every(i => i.complete && i.naturalWidth > 0)"), 'a road picture did not load'
    assert not [r for r in page.requests if 'sam3d.' in r or 'road.js' in r], page.requests
    assert not page.errors


def test_short_windows_keep_the_plain_page(home):
    page = home(width=844, height=390, wait=False)
    page.wait_for_timeout(500)
    assert not page.evaluate("() => document.documentElement.classList.contains('road')")
    plain_ok(page)


# what he is doing a moment after he arrives, stop by stop (the owner's list, Dec 22, 2026)
DOES = ['wave', 'write', 'stamp', 'point', 'give', 'open']


@pytest.mark.parametrize('width,height', [(1280, 800), (390, 760)])
def test_he_acts_out_each_stop(home, width, height):
    page = home(width=width, height=height)
    page.evaluate("""() => { window.at = async (i, n) => { const d = SPRoad.debug, seen = []; d.go(i); await new Promise(r => setTimeout(r, 60)); d.jump(i);
      for (let k = 0; k < n; k++) { d.step(1 / 30, false); const s = SPRoad.stats().doing; if (s && seen[seen.length - 1] !== s) seen.push(s); if (k % 4 === 0) await new Promise(r => setTimeout(r, 16)); }
      return { seen, stop: SPRoad.stats().stop, showing: [...document.querySelectorAll('.stop.in')].map(s => s.id) }; }; }""")
    for i, want in enumerate(DOES):
        r = page.evaluate('([i, n]) => at(i, n)', [i, 1100 if i == 2 else 40])
        assert want in r['seen'], (STOPS[i], r)
        assert r['stop'] == i and r['showing'] == [STOPS[i]], r
        # the words fit above the fold and are not cut off
        assert page.evaluate("(id) => { const w = document.querySelector('#' + id + ' .say'), b = Math.max(...[...w.children].filter(e => e.offsetHeight).map(e => e.getBoundingClientRect().bottom)); return b <= innerHeight; }", STOPS[i]), STOPS[i]
    assert page.locator('#tVerdict').inner_text().startswith('Passed.'), 'the answer did not show when the stamp landed'
    assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth')
    assert not page.errors


def test_the_numbers_in_the_hills_are_the_pages_own(home):
    page = home()
    n = page.evaluate('() => SPRoad.stats().numbers')
    low = lambda sel: re.search(r'\$[\d,]+', page.locator(sel).text_content()).group(0)
    assert n == [low('#samplePay'), '$' + PRICES['plan_monthly']], n
    page.evaluate("() => { SPRoad.debug.go(3); document.querySelector('[data-lvl=exec]').click(); }")
    assert page.evaluate('() => SPRoad.stats().numbers')[0] == low('#samplePay') == '$165,000'
    page.evaluate("() => document.getElementById('bYes').click()")
    assert 'Yes to Director of Operations' in page.locator('#deckNote').text_content()
    assert page.evaluate('() => SPRoad.stats().numbers')[0] == low('#samplePay') == '$210,000'


STOP = "async (i) => { const d = SPRoad.debug; d.go(i); await new Promise(r => setTimeout(r, 60)); d.jump(i); for (let k = 0; k < 20; k++) d.step(1 / 30, false); }"


@pytest.mark.parametrize('width,height', [(1366, 650), (1440, 900), (1920, 1080), (820, 1180), (390, 844), (390, 664), (360, 640)])
def test_it_opens_at_the_board_and_steps_closer(home, width, height):
    """owner, Dec 23, 2026: start at the board. The whole board and all of Sam are in the window, and no line of words touches them"""
    page = home(width=width, height=height)
    assert '$62,000' not in page.locator('#top').inner_text()
    wide = []
    for i, name in enumerate(STOPS[:2]):
        page.evaluate(STOP, i)
        b = page.evaluate('() => SPRoad.debug.boxes()')
        wide.append(b['board'][2] - b['board'][0])
        for k, r in b.items():
            assert r[0] >= 0 and r[2] <= width and r[1] > 0 and r[3] <= height, (name, k, r)
        for x, y, w, h, *_, t in page.evaluate(LINES, name):
            for k, r in b.items():
                assert x + w <= r[0] or x >= r[2] or y + h <= r[1] or y >= r[3], (name, t, 'over', k)
        if i == 0:
            assert not page.evaluate("() => document.getElementById('how').classList.contains('in')")
    assert wide[1] > wide[0] * (1.15 if width > 380 else 1.05), 'the second stop does not step closer: %s' % wide


# counts what really reaches the graphics chip, shadows included, and every question the frame asks the page about its layout
COUNT = """window.G = { calls: 0, tris: 0, shadow: 0, links: 0, reads: 0 }; (() => { const P = WebGL2RenderingContext.prototype; let sh = false; const bf = P.bindFramebuffer; P.bindFramebuffer = function (a, f) { sh = !!f; return bf.call(this, a, f); };
  const n = (m, c) => m === 4 ? c / 3 : m === 5 ? c - 2 : 0, wrap = (k, f) => { const o = P[k]; P[k] = function (...a) { G.calls++; G.tris += f(a); if (sh) G.shadow++; return o.apply(this, a); }; };
  wrap('drawElements', a => n(a[0], a[1])); wrap('drawArrays', a => n(a[0], a[2])); wrap('drawElementsInstanced', a => n(a[0], a[1]) * a[4]); wrap('drawArraysInstanced', a => n(a[0], a[2]) * a[3]);
  const l = P.linkProgram; P.linkProgram = function (p) { G.links++; return l.call(this, p); };
  const E = Element.prototype, g = E.getBoundingClientRect; E.getBoundingClientRect = function () { G.reads++; return g.call(this); };
  for (const [o, k] of [[HTMLElement.prototype, 'offsetTop'], [HTMLElement.prototype, 'offsetHeight'], [E, 'clientHeight'], [E, 'clientWidth']]) { const d = Object.getOwnPropertyDescriptor(o, k); Object.defineProperty(o, k, { ...d, get() { G.reads++; return d.get.call(this); } }); } })();"""


def test_the_phone_budget(home):
    page = home(width=430, height=820, dpr=3, touch=True, init=COUNT)
    w, h, cw, ch = page.evaluate("() => { const c = document.getElementById('roadView'); return [c.width, c.height, c.clientWidth, c.clientHeight]; }")
    assert w <= cw * 1.5 + 1 and h <= ch * 1.5 + 1, 'more than 1.5 pixels a point: %s' % [w, h, cw, ch]
    seen = page.evaluate("""async () => { const d = SPRoad.debug, out = []; d.go(0); await new Promise(r => setTimeout(r, 60)); d.jump(0); d.step(1 / 30); G.links = 0;
      for (let q = 0; q <= 5.001; q += .1) { d.go(q); await new Promise(r => setTimeout(r, 20)); G.reads = 0; for (let k = 0; k < 8; k++) d.step(1 / 30, false); G.calls = G.tris = G.shadow = 0; d.step(1 / 30); out.push([+q.toFixed(1), G.calls, G.tris, G.reads, G.shadow]); }
      return out; }""")
    assert all(r[4] > 0 for r in seen[2:]), 'no shadows while he walks'
    assert max(r[1] for r in seen) <= 90, ('draw calls', max(seen, key=lambda r: r[1]))
    assert max(r[2] for r in seen) <= 120000, ('triangles', max(seen, key=lambda r: r[2]))
    assert not [r for r in seen if r[3]], 'the page is measured while it scrolls'
    assert page.evaluate('() => G.links') == 0, 'a material was prepared after the live road was shown'
    # standing still, only breathing: the shadows are not drawn again
    for stop in (0, 1, 4):
        quiet = page.evaluate("""async (i) => { const d = SPRoad.debug; d.go(i); await new Promise(r => setTimeout(r, 60)); d.jump(i); for (let k = 0; k < 240; k++) d.step(1 / 30, false); let least = 99; for (let k = 0; k < 200; k++) { const m = d.state().move; G.shadow = 0; d.step(1 / 30, k % 8 === 0); if (k % 8 === 0 && !m) least = Math.min(least, G.shadow); } return least; }""", stop)
        assert quiet == 0, 'shadows are drawn again while he only breathes (stop %d)' % stop


def test_a_posting_that_fails_is_stopped(home):
    page = home()
    page.evaluate("""async () => { const d = SPRoad.debug; d.go(2); await new Promise(r => setTimeout(r, 60)); d.jump(2); d.step(1 / 30, false); document.querySelector('[data-p="1"]').click();
      for (let k = 0; k < 500; k++) { d.step(1 / 30, false); if (k % 3 === 0) await new Promise(r => setTimeout(r, 16)); } }""")
    assert page.locator('#tVerdict').text_content() == 'Not sent. No pay posted, so it never reaches you.'
    assert page.locator('#tSteps li.fail b').all_text_contents() == ['Pay stated by the employer']


STAMPING = """async (p) => { const d = SPRoad.debug, nap = (ms) => new Promise(r => setTimeout(r, ms)); window.said = []; new MutationObserver(() => said.push(document.getElementById('tVerdict').textContent)).observe(document.getElementById('tVerdict'), { childList: true });
  d.go(2); await nap(60); d.jump(2); d.step(1 / 30, false); document.querySelector('[data-p="' + p + '"]').click();
  for (let k = 0; k < 900 && SPRoad.stats().doing !== 'stamp'; k++) { d.step(1 / 60, false); if (k % 3 === 0) await nap(16); }
  return SPRoad.stats().doing; }"""


@pytest.mark.parametrize('first,then,answer', [(0, 1, 'Not sent. No pay posted'), (1, 0, 'Passed.')])
def test_a_posting_never_shows_another_ones_answer(home, first, then, answer):
    page = home()
    assert page.evaluate(STAMPING, first) == 'stamp'
    page.evaluate("""async (p) => { const d = SPRoad.debug; said.length = 0; document.querySelector('[data-p="' + p + '"]').click();
      for (let k = 0; k < 480; k++) { d.step(1 / 30, false); if (k % 2 === 0) await new Promise(r => setTimeout(r, 16)); } }""", then)
    page.wait_for_timeout(100)
    said = page.evaluate('() => said')
    assert len(said) == 2 and said[0] == 'Checking' and said[1].startswith(answer), said


def test_the_answer_still_comes_if_the_3d_view_is_lost_as_he_stamps(home):
    page = home()
    assert page.evaluate(STAMPING, 2) == 'stamp'
    page.evaluate("() => document.getElementById('roadView').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_function("() => !document.documentElement.classList.contains('road')", timeout=10000)
    assert page.locator('#tVerdict').text_content().startswith('Not sent. The job board still listed it')
    assert abs(page.evaluate("() => document.getElementById('standards').getBoundingClientRect().top")) < 2, 'the reader was moved to another part of the page'


@pytest.mark.parametrize('width,height', [(320, 568), (1024, 600), (844, 390)])
def test_a_window_the_words_do_not_fit_is_plain_from_the_start(home, width, height):
    page = home(width=width, height=height, wait=False, path='/#questions')
    page.wait_for_timeout(1500)
    assert not page.evaluate("() => document.documentElement.classList.contains('road')")
    assert not [r for r in page.requests if 'road.js' in r], 'the road was fetched for nothing'
    assert 0 <= page.evaluate("() => document.getElementById('questions').getBoundingClientRect().top") < 120


@pytest.mark.parametrize('width,height', [(1366, 650), (1280, 720), (390, 664), (375, 629), (360, 640)])
def test_common_windows_get_the_live_road(home, width, height):
    page = home(width=width, height=height)
    page.evaluate('() => SPRoad.debug.step(1 / 30, false)')
    assert page.evaluate(ON)


@pytest.mark.parametrize('width,height,live', [(360, 640, True), (320, 568, False)])
def test_fonts_that_arrive_late_do_not_cost_a_small_phone_the_road(browser, base_url, is_live, width, height, live):
    """The first look at "do the words fit" can come before the site's fonts, in a wider stand-in font."""
    if is_live:
        pytest.skip('needs the fonts held back')
    ctx = browser.new_context(viewport={'width': width, 'height': height}, service_workers='block', locale='en-US')
    held, late = [], [True]
    try:
        page = ctx.new_page()
        page.add_init_script('window.SAM_SOFT = true; window.SP_ROAD_HOLD = true;')
        page.route('**/*', lambda r: held.append(r) if late[0] and '/assets/fonts/' in r.request.url else r.continue_() if r.request.url.startswith(base_url + '/') else r.abort())
        page.goto(base_url + '/', wait_until='domcontentloaded')
        page.wait_for_function("() => !!window.SPLook")
        assert held, 'the fonts were not held back, so this proves nothing'
        assert page.evaluate("() => document.documentElement.classList.contains('road')") is live
        late[0] = False
        for r in held:
            r.continue_()
        if live:
            page.wait_for_function(ON, timeout=60000)
    finally:
        ctx.close()


@pytest.mark.parametrize('where', ['#see', '#fields', '#questions'])
def test_the_reader_stays_put_when_the_road_goes_away(home, where):
    page = home(path='/' + where)
    page.wait_for_timeout(300)
    top = "(s) => document.querySelector(s).getBoundingClientRect().top"
    was = page.evaluate(top, where)
    page.evaluate("() => document.getElementById('roadView').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_function("() => !document.documentElement.classList.contains('road')", timeout=10000)
    page.wait_for_timeout(200)
    assert abs(page.evaluate(top, where) - was) < 3


def test_a_new_window_size_keeps_the_stop(home):
    page = home(width=1280, height=800)
    page.evaluate("async () => { const d = SPRoad.debug; d.go(3); await new Promise(r => setTimeout(r, 80)); d.jump(3); d.step(1 / 30, false); }")
    for w, h in [(768, 1024), (390, 760), (1024, 768), (1366, 700)]:
        page.set_viewport_size({'width': w, 'height': h})
        page.wait_for_timeout(350)
        page.evaluate('() => SPRoad.debug.step(1 / 30, false)')
        assert page.evaluate("() => [...document.querySelectorAll('.stop.in')].map(s => s.id)") == ['posted-pay'], (w, h)
    page.set_viewport_size({'width': 760, 'height': 390})  # a phone on its side: the plain page, same stop
    page.wait_for_timeout(400)
    assert not page.evaluate("() => document.documentElement.classList.contains('road')")
    assert abs(page.evaluate("() => document.getElementById('posted-pay').getBoundingClientRect().top")) < 2


@pytest.mark.parametrize('size,turned', [((390, 760), (760, 390)), ((1280, 800), (1280, 500)), ((1280, 800), (900, 1000))])
def test_a_new_window_size_keeps_the_place_below_the_road(home, size, turned):
    page = home(width=size[0], height=size[1])
    page.evaluate("() => { document.querySelectorAll('.faq details').forEach(d => { d.open = true; }); }")
    page.wait_for_timeout(200)
    page.evaluate("() => document.querySelectorAll('.faq details')[5].scrollIntoView({ block: 'center' })")
    page.wait_for_timeout(400)
    page.set_viewport_size({'width': turned[0], 'height': turned[1]})
    page.wait_for_timeout(700)
    top, bottom = page.evaluate("() => { const b = document.querySelectorAll('.faq details')[5].getBoundingClientRect(); return [b.top, b.bottom]; }")
    assert bottom > 0 and top < turned[1], (top, bottom)


@pytest.mark.parametrize('width,height', [(1280, 800), (390, 760)])
def test_the_new_version_strip_can_be_used(home, width, height):
    page = home(width=width, height=height)
    page.evaluate("async () => { await navigator.serviceWorker; for (let i = 0; i < 2; i++) navigator.serviceWorker.dispatchEvent(new Event('controllerchange')); }")
    page.wait_for_selector('#spUpd .no')
    page.wait_for_timeout(200)
    over = page.evaluate("""() => { const u = document.getElementById('spUpd').getBoundingClientRect(); return [...document.querySelectorAll('#top .say > *')].filter(e => e.offsetHeight > 1 && e.getBoundingClientRect().bottom > u.top).length
      + ['.go', '.no'].filter(c => { const e = document.querySelector('#spUpd ' + c), b = e.getBoundingClientRect(); return document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2) !== e; }).length; }""")
    assert over == 0, 'the strip is covered, or covers the words'
    # the header stays, and the scene keeps its top (Chrome once dropped a strip of it)
    page.evaluate("async () => { const d = SPRoad.debug; d.go(2); await new Promise(r => setTimeout(r, 60)); d.jump(2); d.step(1 / 30, false); d.step(1 / 30); }")
    page.wait_for_timeout(700)
    assert page.evaluate("() => document.querySelector('.top').getBoundingClientRect().top") == 0
    png = base64.b64encode(page.screenshot()).decode()
    assert page.evaluate("""async (png) => { const im = new Image(); im.src = 'data:image/png;base64,' + png; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0);
      const a = g.getImageData(3, 3, 1, 1).data, b = g.getImageData(3, 130, 1, 1).data; return Math.max(...[0, 1, 2].map(i => Math.abs(a[i] - b[i]))); }""", png) < 60, 'the top of the scene is missing'
    page.locator('#spUpd .no').click(timeout=5000)
    assert page.locator('#spUpd').count() == 0


def test_the_menu_can_be_reached_on_a_phone_on_its_side(home):
    page = home(width=844, height=390, wait=False)
    page.locator('.menu summary').click()
    last = page.locator('.menu-panel a').last
    last.scroll_into_view_if_needed()
    b = last.bounding_box()
    assert b['y'] >= 0 and b['y'] + b['height'] <= 390, b


@pytest.mark.parametrize('scheme', ['light', 'dark'])
def test_every_control_on_the_plain_road_shows_a_focus_ring(home, scheme):
    page = home(reduced=True, scheme=scheme)
    page.locator('.brand').first.focus()
    seen = 0
    for _ in range(40):
        page.keyboard.press('Tab')
        r = page.evaluate("() => { const e = document.activeElement, c = getComputedStyle(e); return [!!e.closest('.stop'), c.outlineStyle, c.outlineWidth, e.textContent.trim()]; }")
        if r[0]:
            seen += 1
            assert r[1:3] == ['solid', '3px'], r
    assert seen >= 12, seen


@pytest.mark.parametrize('reduced', [False, True])
def test_links_are_not_hidden_by_the_header(home, reduced):
    page = home(reduced=reduced, path='/#faq')
    page.wait_for_timeout(300)
    assert page.evaluate("() => document.querySelector('#faq summary').getBoundingClientRect().top >= document.querySelector('.top .wrap').getBoundingClientRect().bottom - 2")
    if reduced:
        page.set_viewport_size({'width': 844, 'height': 390})
        for i in STOPS[1:]:
            page.evaluate('(i) => document.getElementById(i).scrollIntoView()', i)
            assert page.evaluate("(i) => document.querySelector('#' + i + ' h2').getBoundingClientRect().top - document.querySelector('.top .wrap').getBoundingClientRect().bottom", i) > 4, i
        # on the plain page words scroll under the header, so it needs a colour of its own, and a focus ring that shows on it
        page.evaluate("() => document.getElementById('posted-pay').scrollIntoView()")
        page.wait_for_timeout(400)
        assert page.evaluate("() => getComputedStyle(document.querySelector('.top .wrap')).backgroundColor") == 'rgb(23, 35, 63)'
        page.locator('.menu summary').focus()
        page.keyboard.press('Shift+Tab')
        assert page.evaluate("() => getComputedStyle(document.activeElement).outlineColor") == 'rgb(255, 255, 255)'


LINES = """(id) => { const s = document.getElementById(id), out = [], w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT); let n;
  while (n = w.nextNode()) { const e = n.parentElement, c = getComputedStyle(e); if (!n.textContent.trim()) continue; let off = false; for (let q = e; q && q !== s; q = q.parentElement) { const z = getComputedStyle(q); if (z.clipPath !== 'none' || z.visibility === 'hidden' || z.display === 'none') off = true; } if (off) continue;
    const r = document.createRange(); r.selectNodeContents(n); for (const b of r.getClientRects()) if (b.width > 3) out.push([b.left, b.top, b.width, b.height, c.color, parseFloat(c.fontSize), n.textContent.trim()]); } return out; }"""
READ = """async ([png, lines, oy]) => { const im = new Image(); im.src = 'data:image/png;base64,' + png; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
  const L = (r, v, b) => [r, v, b].map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((t, x, i) => t + x * [.2126, .7152, .0722][i], 0), bad = [];
  for (const [x, y, w, h, col, fs, t] of lines) { const d = g.getImageData(x, y + oy, Math.ceil(w), Math.ceil(h)).data, f = L(...col.match(/[\\d.]+/g).slice(0, 3).map(Number)), k = []; for (let i = 0; i < d.length; i += 4) { const q = L(d[i], d[i + 1], d[i + 2]); k.push((Math.max(q, f) + .05) / (Math.min(q, f) + .05)); } k.sort((a, b) => a - b); const low = k[Math.floor(k.length * .05)]; if (low < (fs >= 24 ? 3 : 4.5)) bad.push([t.slice(0, 50), +low.toFixed(2)]); } return bad; }"""


@pytest.mark.parametrize('scheme', ['light', 'dark'])
@pytest.mark.parametrize('look,width,height', [('live', 1366, 650), ('live', 1440, 900), ('live', 390, 664), ('plain', 1280, 800), ('plain', 844, 390), ('plain', 390, 760)])
def test_every_line_can_be_read(home, look, width, height, scheme):
    page = home(reduced=look == 'plain', width=width, height=height, scheme=scheme)
    for i, name in enumerate(STOPS):
        if look == 'live':
            page.evaluate("""async (i) => { const d = SPRoad.debug; d.go(i); await new Promise(r => setTimeout(r, 60)); d.jump(i); if (i === 2) document.querySelector('[data-p="1"]').click();
              for (let k = 0; k < (i === 2 ? 420 : 60); k++) { d.step(1 / 30, false); if (k % 3 === 0) await new Promise(r => setTimeout(r, 16)); } d.step(1 / 30); }""", i)
        else:
            page.evaluate("(i) => scrollTo(0, document.querySelectorAll('.stop')[i].offsetTop)", i)
            page.wait_for_function("(i) => { const m = document.querySelectorAll('.view img')[i]; return m.complete && m.naturalWidth > 0; }", arg=i, timeout=10000)
        page.wait_for_timeout(500)
        lines = page.evaluate(LINES, name)
        hide = page.add_style_tag(content='.say * { color: transparent !important; text-decoration-color: transparent !important; transition: none !important } .top { visibility: hidden }')
        page.wait_for_timeout(60)
        png = base64.b64encode(page.screenshot(full_page=look == 'plain')).decode()
        oy = page.evaluate('() => scrollY') if look == 'plain' else 0
        hide.evaluate('e => e.remove()')
        assert lines and page.evaluate(READ, [png, lines, oy]) == [], (name, 'words too close in colour to what is behind them')


@pytest.mark.parametrize('frag,stop', [('#how', 'how'), ('#first-week', 'how'), ('#standards', 'standards'), ('#promise', 'standards'), ('#tailor', 'tailor'), ('#pricing', 'pricing')])
def test_links_land_on_their_stop(home, frag, stop):
    page = home(path='/' + frag)
    page.wait_for_timeout(200)
    page.evaluate('() => SPRoad.debug.step(1 / 30, false)')
    assert page.evaluate("() => [...document.querySelectorAll('.stop.in')].map(s => s.id)") == [stop]


def test_keyboard_focus_brings_the_stop_into_view(home):
    page = home()
    page.evaluate("() => document.getElementById('bYes').focus()")
    page.wait_for_timeout(200)
    page.evaluate('() => SPRoad.debug.step(1 / 30, false)')
    assert page.evaluate("() => [...document.querySelectorAll('.stop.in')].map(s => s.id)") == ['posted-pay']
    # nothing on the road is taken away from keyboards or screen readers
    assert page.evaluate("() => [...document.querySelectorAll('.stop a, .stop button')].filter(e => !e.closest('[hidden]')).every(e => getComputedStyle(e).visibility === 'visible')")


def test_it_stops_drawing(home):
    page = home(hold=False, width=390, height=700)
    st = lambda: page.evaluate('() => SPRoad.stats()')
    a = st()['frames']
    page.wait_for_function('(a) => SPRoad.stats().frames > a + 2', arg=a, timeout=30000)
    hide = """h => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); document.dispatchEvent(new Event('visibilitychange')); }"""

    def quiet():
        page.wait_for_timeout(900)
        n = st()['frames']
        page.wait_for_timeout(900)
        return st()['frames'] == n and not st()['running']
    page.evaluate(hide, True)
    assert quiet(), 'it keeps drawing in a hidden tab'
    page.evaluate(hide, False)
    page.wait_for_function('() => SPRoad.stats().running', timeout=10000)
    page.evaluate("() => document.getElementById('questions').scrollIntoView()")
    assert quiet(), 'it keeps drawing when it is scrolled away'
    src = open(os.path.join(ROOT, '_tools', 'sam', '3d', 'road.src.js'), encoding='utf-8').read()
    assert 'idleT > 30' in src and 'setInterval(' not in src and 'setTimeout(' not in src


@pytest.mark.parametrize('block', ['road.js', 'sam3d.js', 'sam3d.bin'])
def test_the_plain_page_comes_back_if_a_file_is_missing(home, block):
    page = home(block=block, wait=False)
    page.wait_for_function("() => !document.documentElement.classList.contains('road')", timeout=30000)
    plain_ok(page)
    page.locator('#standards').scroll_into_view_if_needed()
    page.locator('[data-p="2"]').click()
    page.wait_for_timeout(2600)
    assert page.locator('#tVerdict').text_content().startswith('Not sent. The job board still listed it')
    assert not page.errors


def test_the_plain_page_comes_back_if_the_3d_view_is_lost(home):
    page = home()
    page.evaluate("() => document.getElementById('roadView').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_function("() => !document.documentElement.classList.contains('road')", timeout=10000)
    plain_ok(page)
    assert not page.errors


def test_reduced_motion_turned_on_later_brings_the_plain_page(home):
    page = home()
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_function("() => !document.documentElement.classList.contains('road')", timeout=10000)
    plain_ok(page)


def test_dark_mode_is_the_same_road_in_the_evening(home):
    page = home(scheme='dark')
    for i in range(6):
        page.evaluate("""async (i) => { const d = SPRoad.debug; d.go(i); await new Promise(r => setTimeout(r, 40)); d.jump(i); d.step(1 / 30, false); }""", i)
        assert not page.evaluate("() => document.documentElement.classList.contains('ink')"), 'dark words on an evening sky at stop %d' % i
    page.locator('#themeb').click()
    page.evaluate("() => { SPRoad.debug.step(1 / 30, false); }")
    assert page.evaluate("() => document.documentElement.classList.contains('ink')"), 'light mode did not bring the daylight back'


def test_fonts_come_from_this_site():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'assets', 'home.css'), encoding='utf-8').read()
    assert 'fonts.googleapis.com' not in html
    for f in re.findall(r"url\((/assets/fonts/[^)]+)\)", css):
        assert os.path.isfile(ROOT + f), f
