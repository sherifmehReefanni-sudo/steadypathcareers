"""The public pages in the road look (Dec 23, 2026): every page except the home page, the portal and the sign-up form.
  - the shared parts (header, footer, files, the place at the top) are what _tools/road_pages.py writes from the home page;
  - no sideways scroll at 320, 390 and 1366 px, one <h1>, and one left edge for the header, the headline and what follows;
  - the words are readable in light and dark: 4.5 to 1, or 3 to 1 for large words. Over the picture at the top this is measured on the
    pixels behind each line;
  - the site's own fonts only, a focus ring that shows, and nothing of the 3D Sam before the page has loaded.
The sample documents (sample/review), /answer/ and the offline page have their own small look and are checked for the same basics."""
import importlib.util
import io
import os
import re

import pytest
from PIL import Image

from conftest import ROOT, html_files

_spec = importlib.util.spec_from_file_location('road_pages', os.path.join(ROOT, '_tools', 'road_pages.py'))
ROAD = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(ROAD)
REL = lambda f: os.path.relpath(f, ROOT).replace(os.sep, '/')
SMALL = [REL(f) for f in html_files() if REL(f).startswith('sample/review/')] + ['answer/index.html', 'offline.html']
OTHERS = r'(index\.html|portal/|start/|intake/|google[0-9a-f]+\.html)$|^(portal|start|intake)/'
ALL = sorted(ROAD.PAGES) + SMALL
url = lambda rel: '/no-such-page/' if rel == '404.html' else ROAD.url(rel)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


def test_every_public_page_is_in_the_road_look():
    """a new page that nobody added to the table in _tools/road_pages.py fails here"""
    left = [REL(f) for f in html_files() if REL(f) not in ALL and not re.match(OTHERS, REL(f))]
    assert not left, left


def test_shared_parts_are_the_home_pages():
    assert ROAD.problems() == [], 'run python3 _tools/road_pages.py'
    home = read('index.html')
    for rel in ROAD.PAGES:
        s = read(rel)
        for part in (r'<header class="top">.*?</header>', r'<footer>.*?</footer>'):
            words = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.search(part, t, re.S).group(0)))
            assert words(s) == words(home), rel


def test_only_the_sites_own_fonts():
    for f in [os.path.join(ROOT, r) for r in ALL] + [os.path.join(ROOT, 'assets', c) for c in ('road-pages.css', 'sample-review.css', 'answer.css', 'road-pages.js')]:
        s = open(f, encoding='utf-8').read()
        if f.endswith('.js'):  # the "new version" strip is the same block in site.js and home.js, and names a fallback stack
            s = re.sub(r"font:700 15px[^;]*;", '', s)
        assert not re.search(r'fonts\.g(oogleapis|static)\.com|Manrope|Newsreader|Bebas|Great Vibes', s), REL(f)


LUM = '''window.__lum = c => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
window.__ratio = (a, b) => { const x = __lum(a), y = __lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };'''
# every piece of text outside the picture, against the colour painted behind it
TEXT = '''() => { const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number), out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const t = w.currentNode, e = t.parentElement; if (!t.data.trim() || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) || e.closest('.open, .top, .close, script, style, noscript, option')) continue;
    const r = document.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect(); if (b.width < 2 || b.height < 2) continue;
    const cs = getComputedStyle(e), fg = rgb(cs.color); let bg = [0, 0, 0, 0], p = e;
    for (; p; p = p.parentElement) { const c = rgb(getComputedStyle(p).backgroundColor), a = c.length < 4 ? 1 : c[3]; if (!a) continue; const k = a * (1 - bg[3]); bg = [0, 1, 2].map(i => bg[i] + c[i] * k).concat(bg[3] + k); if (bg[3] > .99) break; }
    const size = parseFloat(cs.fontSize), need = size >= 24 || size >= 18.66 && +cs.fontWeight >= 700 ? 3 : 4.5, got = __ratio(fg, bg); if (got < need) out.push([t.data.trim().slice(0, 40), +got.toFixed(2), cs.color, bg.map(Math.round).join()]); }
  return out; }'''
# the lines of words over the picture: where they are and what colour they have
LINES = '''() => [...document.querySelectorAll('.open-say h1, .open-say .lede, .open-say .fine, .rp .top nav a, .rp .top .brand span')].filter(e => e.checkVisibility()).flatMap(e => { const r = document.createRange(); r.selectNodeContents(e), cs = getComputedStyle(e);
  let p = e, solid = false; for (; p && !p.matches('.open, .wrap'); p = p.parentElement) if (!/, 0\\)|transparent/.test(getComputedStyle(p).backgroundColor)) solid = true; if (solid) return [];
  return [...r.getClientRects()].map(b => [e.textContent.trim().slice(0, 30), b.x, b.y, b.width, b.height, cs.color.match(/\\d+/g).slice(0, 3).map(Number), parseFloat(cs.fontSize)]); })'''.replace("r.selectNodeContents(e), cs", "r.selectNodeContents(e); const cs")


def lum(c):
    f = lambda v: v / 255 / 12.92 if v / 255 <= .03928 else ((v / 255 + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])


@pytest.mark.parametrize('rel', ALL)
def test_layout_and_contrast(open_page, rel):
    page = open_page(None, width=1366, height=768)
    page.add_init_script(LUM)
    bad = []
    for scheme in ('light', 'dark'):
        page.emulate_media(color_scheme=scheme)
        page.goto(page.base + url(rel), wait_until='load')
        assert page.locator('h1').count() == 1, rel
        for width in (1366, 390, 320):
            page.set_viewport_size({'width': width, 'height': 844 if width < 700 else 768})
            page.wait_for_timeout(120)
            over = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
            if over > 0:
                bad.append('%s %d: scrolls sideways by %dpx' % (scheme, width, over))
            if rel in ROAD.PAGES and scheme == 'light':
                edge = page.evaluate("""() => { const t = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().left; }, q = s => document.querySelector(s);
                    return [q('.top .brand').getBoundingClientRect().left, q('.sign').getBoundingClientRect().left, t(q('h1')) , q('.open ~ section .wrap').getBoundingClientRect().left + parseFloat(getComputedStyle(q('.open ~ section .wrap')).paddingLeft), q('footer .brand').getBoundingClientRect().left]; }""")
                if max(edge) - min(edge) > 5:  # the first letter of a headline has a little air of its own
                    bad.append('%d: the header, the headline and the content start at %s' % (width, [round(e, 1) for e in edge]))
            if width != 320:
                bad += ['%s %d: %s' % (scheme, width, x) for x in page.evaluate(TEXT)]
            if width != 320 and rel in ROAD.PAGES:
                lines = page.evaluate(LINES)
                page.add_style_tag(content='.open-say *, .top nav a, .top .brand span { color: transparent !important; text-decoration-color: transparent !important }')
                im = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
                page.evaluate("document.head.lastElementChild.remove()")
                for words, x, y, w, h, color, size in lines:
                    if y + h > im.height or w < 2:
                        continue
                    box = im.crop((int(x), int(y), int(x + w), int(y + h))).resize((max(1, int(w) // 3), max(1, int(h) // 3)))
                    fg = lum(color)
                    ratios = sorted((max(fg, b) + .05) / (min(fg, b) + .05) for b in map(lum, zip(*[iter(box.tobytes())] * 3)))
                    worst = ratios[len(ratios) // 50]  # all but the darkest or lightest 2% of the spots behind the line
                    if worst < (3 if size >= 24 else 4.5):
                        bad.append('%s %d: "%s" over the picture has contrast %.2f' % (scheme, width, words, worst))
    assert not bad, '%s\n  ' % rel + '\n  '.join(bad[:20])
    assert not page.errors, page.errors


@pytest.mark.parametrize('rel', ['free/index.html', 'pay/index.html', 'free/tracker/index.html', 'guides/index.html', 'level-up/index.html', 'free/follow-up-scripts/index.html'])
def test_focus_ring_shows(open_page, rel):
    """the first 25 stops of the Tab key all have a ring at least 2px wide that stands out from what is behind it"""
    page = open_page(url(rel))
    seen = 0
    for _ in range(25):
        page.keyboard.press('Tab')
        got = page.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return null; const on = e.closest('.mine-row, .ofr-pills label') || e, c = getComputedStyle(on);
            return [e.outerHTML.slice(0, 90), c.outlineStyle, parseFloat(c.outlineWidth), c.outlineColor, c.getPropertyValue('--focus').trim()]; }""")
        if not got:
            continue
        seen += 1
        assert got[1] == 'solid' and got[2] >= 2 and 'rgba(0, 0, 0, 0)' not in got[3], got
    assert seen >= 15


def test_tap_targets_on_a_phone(open_page):
    """buttons, fields and links that stand alone are at least 44px tall"""
    for rel in sorted(ROAD.PAGES):
        page = open_page(url(rel), width=390, height=844, wait=200)
        small = page.evaluate("""() => [...document.querySelectorAll('main button, main .btn, main input:not([type=radio]):not([type=file]), main select, main summary, .stops a, .street a, .boards a, .ways a, .top a, .top button, .top summary, footer a')]
            .filter(e => e.checkVisibility() && !e.closest('.vh')).map(e => [e.textContent.trim().slice(0, 30) || e.id, Math.round(e.getBoundingClientRect().height)]).filter(x => x[1] < 44)""")
        small = [s for s in small if not (rel == '404.html' and '@' in s[0])]  # an address inside a sentence
        assert not small, (rel, small)
        page.context.close()


def test_the_pay_sign_shows_the_figure(open_page):
    page = open_page('/pay/')
    assert page.inner_text('#onSign') == '$ ?'
    page.fill('#q', 'nurse')
    page.wait_for_timeout(400)
    first = page.eval_on_selector('#res .mid', 'e => e.querySelector("[data-count]").getAttribute("data-count")')
    assert page.inner_text('#onSign') == '$' + format(int(first), ',')
    fits = page.evaluate("""() => { const p = document.querySelector('.place').getBoundingClientRect(), s = document.getElementById('onSign').getBoundingClientRect(), iw = p.height * 3.4; return s.width / iw; }""")
    assert fits < .182, 'the figure is wider than the sign (%.3f of the picture)' % fits
    page.click('[data-st=NY]')
    page.wait_for_timeout(300)
    assert page.inner_text('#onSign') != '$' + format(int(first), ',')
    page.fill('#q', '')
    page.wait_for_timeout(200)
    assert page.inner_text('#onSign') == '$ ?'


def test_pages_read_without_javascript(browser, base_url):
    ctx = browser.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base_url) else r.abort())
    page = ctx.new_page()
    for rel in ('how-we-check/index.html', 'guides/laid-off/index.html', 'services/index.html'):
        page.goto(base_url + url(rel), wait_until='load')
        assert page.locator('h1').is_visible() and page.locator('main h2').first.is_visible()
        page.locator('.menu summary').click()
        assert page.locator('.menu-panel a').first.is_visible(), 'the menu needs JavaScript'
    ctx.close()
