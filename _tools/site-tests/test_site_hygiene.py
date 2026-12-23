"""Site hygiene (Dec 9, 2026 fix round): privacy of session replay, security headers, what gets published, cache stamps,
timers that stop when nobody is looking, and phone-size polish found in review.
The file checks need no browser; the rest open pages the same way the other checks do."""
import os
import re
import subprocess
import sys
import tempfile

import pytest

import server
from conftest import ROOT, backend_file, html_files, sitemap_paths

FILES = html_files()
REL = lambda f: os.path.relpath(f, ROOT).replace(os.sep, '/')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


# ---------- 1. Session replay (Microsoft Clarity) never loads where a visitor types ----------
# A field a visitor can type into: any textarea or select, and any input except buttons, boxes and hidden ones. That covers
# pay, salary, name, email and phone fields, and also the inline-script templates that build fields at run time.
FIELD = re.compile(r'<(textarea|select)\b|<input\b(?![^>]*\btype=["\']?(?:button|submit|reset|hidden|checkbox|radio|file|range|color|image)\b)', re.I)
PERSONAL = re.compile(r'pay|salary|wage|name|e-?mail|phone|tel\b', re.I)


def clarity(html):
    return 'clarity.ms' in html


@pytest.mark.parametrize('file', FILES, ids=[REL(f) for f in FILES])
def test_no_session_replay_where_visitors_type(file):
    html = open(file, encoding='utf-8').read()
    if not clarity(html):
        return
    fields = [m.group(0) for m in FIELD.finditer(html)]
    assert not fields, ('%s loads Microsoft Clarity (session replay) but has %d field(s) a visitor types into (pay, salary, name, '
                        'email, phone or other text), for example %r. Remove Clarity from this page.' % (REL(file), len(fields), fields[0]))


def test_no_session_replay_on_404():
    """404.html is served for every mistyped URL, so a mangled emailed link (with a key in it) would be recorded"""
    assert not clarity(read('404.html')), '404.html loads Microsoft Clarity'


def test_field_rule_catches_personal_fields():
    """the rule above must see the kinds of fields it is meant for (a guard against the regex quietly matching nothing)"""
    for sample in ['<input id="mine" type="text" placeholder="For example: 55,000">', '<input type="email" name="email">',
                   '<input type=tel id=phone>', '<textarea id="oText">', '<select id="fSt">', '<input id="name">']:
        assert FIELD.search(sample), sample
    for sample in ['<input type="checkbox">', '<input type="radio" name="x">', '<input type="hidden" name="salary">']:
        assert not FIELD.search(sample), sample
    assert PERSONAL.search('placeholder="salary"')


def test_free_page_builder_keeps_clarity_off_tools():
    """_tools/build-free.py writes /free/ pages; any page it writes with a field must not get Clarity either"""
    src = read('_tools/build-free.py')
    if 'clarity.ms' in src:
        for out in ['free/index.html', 'free/laid-off-72-hours/index.html', 'free/follow-up-scripts/index.html']:
            assert not FIELD.search(read(out)), out


# ---------- 3. Security headers (Cloudflare Pages _headers file) ----------
def parse_headers(text):
    """Cloudflare Pages _headers, read by the same code the local test server uses"""
    import server
    return server.load_headers_text(text)


def test_security_headers_file():
    path = os.path.join(ROOT, '_headers')
    assert os.path.isfile(path), 'no _headers file at the site root'
    text = read('_headers')
    assert all(len(l) <= 2000 for l in text.splitlines()), 'Cloudflare limits each _headers line to 2,000 characters'
    rules = parse_headers(text)
    assert len(rules) <= 100, 'Cloudflare allows at most 100 header rules'
    for p, hs in rules:
        for k, v in hs:
            assert k == '!' or v, 'header without a value in rule %s: %s' % (p, k)
    every = {k.lower(): v for k, v in server.headers_for(rules, '/portal/').items()}
    assert every.get('x-content-type-options') == 'nosniff'
    assert every.get('referrer-policy') == 'strict-origin-when-cross-origin'
    pp = every.get('permissions-policy', '')
    for feat in ('camera=()', 'microphone=()', 'geolocation=()'):
        assert feat in pp, 'Permissions-Policy does not deny %s' % feat
    assert every.get('x-frame-options') == 'DENY', 'pages (the portal above all) can be framed by another site'
    start = {k.lower(): v for k, v in server.headers_for(rules, '/start/').items()}
    # /start/ has its own rule and also matches /start/* if Cloudflare's splat matches an empty rest; the same value twice is fine
    assert set(x.strip() for x in start.get('permissions-policy', '').split(',')) == {'camera=()', 'microphone=(self)', 'geolocation=()'}, (
        'the intake form needs its own page to be allowed the microphone (the optional Speak button), got %r' % start.get('permissions-policy'))
    assert start.get('x-frame-options') == 'DENY'
    csp = every.get('content-security-policy', '')
    assert csp == "frame-ancestors 'none'", ('the enforced CSP stays frame-ancestors only until the report-only policy is switched '
                                              'on as _tools/CSP_PLAN.md says (update this check in that commit), got %r' % csp)
    assert every.get('strict-transport-security') == 'max-age=31536000; includeSubDomains', every.get('strict-transport-security')
    for path in ['/', '/portal/', '/start/', '/start/v2/', '/answer/', '/pay/', '/free/ghost-check/', '/assets/site.js']:
        csp_check(server.headers_for(rules, path), path)
    portal = policy(server.headers_for(rules, '/portal/'))
    for host in ('clarity.ms', 'cloudflareinsights.com', 'greenhouse.io', 'lever.co'):
        assert host not in ' '.join(sum(portal.values(), [])), 'the portal policy allows %s, which nothing there uses' % host
    assert portal['frame-src'] == ['https://docs.google.com'], 'the portal document preview needs Google Docs frames'
    for p, hs in rules:  # pages.dev copies (preview and project names) are never indexed
        if p.startswith('https://'):
            assert p.endswith('.pages.dev/*') and dict(hs).get('X-Robots-Tag') == 'noindex', p


def policy(headers):
    """the one Content-Security-Policy-Report-Only a path gets, as {directive: [sources]}"""
    vals = [v for k, v in headers.items() if k.lower() == 'content-security-policy-report-only']
    assert len(vals) == 1, 'expected one report-only policy, got %r' % vals
    assert ', ' not in vals[0], 'two report-only policies were joined (detach the site-wide one first): %r' % vals[0]
    out = {}
    for part in vals[0].split(';'):
        words = part.split()
        if words:
            assert words[0] not in out, 'directive %s twice' % words[0]
            out[words[0]] = words[1:]
    return out


def csp_check(headers, path):
    """the report-only policy keeps the safe defaults and lets the page reach the live backend (assets/backend.js), nothing wider"""
    d = policy(headers)
    for k, v in {'default-src': ["'self'"], 'object-src': ["'none'"], 'base-uri': ["'none'"], 'frame-ancestors': ["'none'"],
                 'form-action': ["'self'"], 'worker-src': ["'self'"]}.items():
        assert d.get(k) == v, '%s: %s should be %s, got %s' % (path, k, v, d.get(k))
    every = sum(d.values(), [])
    assert "'unsafe-eval'" not in every and '*' not in every and 'https:' not in every and 'data:' not in d.get('script-src', []), (
        path, d)
    # both backend addresses in assets/backend.js (live and rollback, as /answer/ allows them), each exactly, and no other
    b = backend_file()
    own = ['https://%s.supabase.co/functions/v1/' % b['ref'], b['apps'], 'https://script.googleusercontent.com']
    for n in own:
        assert n in d['connect-src'], '%s: connect-src does not allow the backend %s (change _headers with backend.js)' % (path, n)
    other = [x for x in d['connect-src'] if ('supabase.co' in x or 'google' in x) and x not in own]
    assert not other, '%s: connect-src allows another backend address: %s' % (path, other)


def test_security_headers_are_served(open_page, base_url):
    page = open_page(None)
    for path in ['/', '/portal/', '/pay/']:
        r = page.context.request.get(base_url + path, max_redirects=0)
        h = {k.lower(): v for k, v in r.headers.items()}
        assert h.get('x-frame-options') == 'DENY', '%s can be framed' % path
        assert h.get('x-content-type-options') == 'nosniff', path
        assert h.get('strict-transport-security', '').startswith('max-age='), '%s has no HSTS' % path
        assert "default-src 'self'" in h.get('content-security-policy-report-only', ''), '%s has no report-only CSP' % path
        if path == '/':  # the pages.dev noindex rules must never reach the real domain
            assert 'x-robots-tag' not in h, 'the home page sends X-Robots-Tag: %s' % h.get('x-robots-tag')


# ---------- 4. What is published: the build step leaves repo-only files out ----------
def test_build_output_leaves_out_internal_files():
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'dist')
        subprocess.run(['bash', os.path.join(ROOT, '_tools', 'build-dist.sh'), out], check=True, cwd=ROOT)
        top = set(os.listdir(out))
        for gone in ['_tools', '.github', '.git', 'AGENTS.md', 'CLAUDE.md']:
            assert gone not in top, '%s would be published' % gone
        assert not [n for n in top if n.startswith('.')], 'a dot-file would be published: %s' % sorted(top)
        for keep in ['_headers', '_redirects', 'sw.js', 'robots.txt', 'sitemap.xml', '404.html', 'offline.html',
                     'manifest.webmanifest', 'favicon.ico', 'assets', 'img', 'media']:
            assert keep in top, '%s is missing from the published folder' % keep
        for path in sitemap_paths() + ['/portal/', '/answer/', '/start/v2/', '/delete-account/', '/pay/', '/intake/']:
            f = os.path.join(out, path.lstrip('/'), 'index.html') if path.endswith('/') else os.path.join(out, path.lstrip('/'))
            assert os.path.isfile(f), '%s is missing from the published folder' % path
        # everything else in the repo is published byte for byte
        for d, dirs, files in os.walk(ROOT):
            dirs[:] = [x for x in dirs if not x.startswith('.') and not (d == ROOT and x == '_tools')]
            for name in files:
                rel = os.path.relpath(os.path.join(d, name), ROOT)
                if d == ROOT and (name.startswith('.') or name.endswith('.md')):
                    continue
                assert os.path.isfile(os.path.join(out, rel)), '%s is missing from the published folder' % rel


# ---------- service worker: every precached stamped asset matches what the pages ask for ----------
def test_precache_stamps_match_pages():
    sw = read('sw.js')
    stamped = dict(re.findall(r"'(/assets/[\w.-]+)\?v=([\w.-]+)'", sw))
    bad = []
    for f in FILES:
        for asset, v in re.findall(r'(/assets/[\w.-]+)\?v=([\w.-]+)', open(f, encoding='utf-8').read()):
            if asset in stamped and stamped[asset] != v:
                bad.append('%s asks for %s?v=%s, sw.js precaches ?v=%s' % (REL(f), asset, v, stamped[asset]))
    assert not bad, '\n'.join(bad)


# ---------- 5. Dead weight ----------
def test_services_loads_illustration_library_only_when_near():
    html = read('services/index.html')
    assert not re.search(r'^\s*import\s[^;]*hairline\.js', html, re.M), '/services/ imports hairline.js on load'


def test_services_illustration_library_waits(open_page):
    page = open_page(None, width=390, height=844)
    got = []
    page.on('request', lambda r: got.append(r.url) if 'hairline.js' in r.url else None)
    page.goto(page.base + '/services/', wait_until='load')
    page.wait_for_timeout(400)
    assert not got, 'hairline.js (214 KB) loaded before its illustration came near the screen'
    page.locator('#hl-drawer').scroll_into_view_if_needed()
    page.wait_for_timeout(1200)
    assert got, 'hairline.js never loaded when its illustration was on screen'
    assert page.locator('#hl-drawer svg').count(), 'the drawer illustration did not draw'


# ---------- 2. Timers stop when the tab is hidden or the hero is off screen ----------
def _hide(page, hidden):
    page.evaluate("""h => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h });
                           Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => h ? 'hidden' : 'visible' });
                           document.dispatchEvent(new Event('visibilitychange')); }""", hidden)


def test_home_shooting_star_timer_stops_when_hidden(open_page):
    page = open_page(None)
    page.emulate_media(reduced_motion='no-preference', color_scheme='dark')
    page.goto(page.base + '/', wait_until='load')
    page.wait_for_timeout(600)
    st = lambda: page.evaluate('window.__spSky && window.__spSky.state()')
    assert st()['shootTimer'], 'shooting-star timer did not start with the hero on screen'
    _hide(page, True)
    assert not st()['shootTimer'], 'shooting-star timer keeps running in a hidden tab'
    _hide(page, False)
    page.wait_for_timeout(100)
    assert st()['shootTimer'], 'shooting-star timer did not start again when the tab came back'
    page.evaluate("document.querySelector('#fields, footer').scrollIntoView()")
    page.wait_for_timeout(500)
    assert not st()['shootTimer'], 'shooting-star timer keeps running with the hero off screen'


def test_home_tickers_pause_when_hidden(open_page):
    page = open_page(None)
    page.emulate_media(reduced_motion='no-preference')
    page.goto(page.base + '/', wait_until='load')
    page.locator('#tk1').scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    paused = lambda: page.evaluate("[...document.querySelectorAll('.ticker div')].map(d => getComputedStyle(d).animationPlayState)")
    assert set(paused()) == {'running'}, 'tickers do not move on screen'
    _hide(page, True)
    assert set(paused()) == {'paused'}, 'tickers keep moving in a hidden tab'
    _hide(page, False)
    assert set(paused()) == {'running'}, 'tickers did not start again'
    page.evaluate('window.scrollTo(0, 0)')
    page.wait_for_timeout(500)
    assert set(paused()) == {'paused'}, 'tickers keep moving off screen'


def test_home_tickers_still_under_reduced_motion(open_page):
    page = open_page('/')  # the checks open pages with reduced motion
    names = page.evaluate("[...document.querySelectorAll('.ticker div')].map(d => getComputedStyle(d).animationName)")
    assert names and set(names) == {'none'}, 'tickers move although the visitor asked for reduced motion'


# ---------- 7. Phone polish ----------
def test_level_up_tables_say_they_scroll(open_page):
    page = open_page('/level-up/', width=390, height=844)
    info = page.evaluate("""[...document.querySelectorAll('.tw')].map(t => ({over: t.scrollWidth > t.clientWidth + 1,
        hint: !!(t.previousElementSibling && t.previousElementSibling.classList.contains('tw-hint') && t.previousElementSibling.offsetHeight)}))""")
    assert any(i['over'] for i in info), 'no Level up table is wider than a phone; this check needs a new example'
    for i in info:
        assert i['hint'] == i['over'], 'a table that scrolls sideways has no visible hint (or one that fits shows a hint)'
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.wait_for_timeout(300)
    hints = page.evaluate("[...document.querySelectorAll('.tw-hint')].filter(h => h.offsetHeight).length")
    over = page.evaluate("[...document.querySelectorAll('.tw')].filter(t => t.scrollWidth > t.clientWidth + 1).length")
    assert hints == over, 'scroll hints do not follow the table width on a wide screen'


def _tap_height(page, sel):
    """how tall the tappable area of each element is: probe up and down from its middle with elementFromPoint"""
    return page.evaluate("""sel => [...document.querySelectorAll(sel)].slice(0, 12).map(a => {
        a.scrollIntoView({block: 'center'}); const r = a.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
        const hit = dy => { const e = document.elementFromPoint(x, y + dy); return !!e && (e === a || a.contains(e)); };
        let up = 0, dn = 0; while (up < 40 && hit(-(up + 1))) up++; while (dn < 40 && hit(dn + 1)) dn++; return up + dn + 1; })""", sel)


def test_footnote_links_are_easy_to_tap(open_page):
    page = open_page('/free/laid-off-72-hours/', width=390, height=844)
    hs = _tap_height(page, 'sup.fn a')
    assert hs and min(hs) >= 44, 'footnote links have tap areas of %s px (need 44)' % hs


def test_support_links_are_easy_to_tap(open_page):
    page = open_page('/support/', width=390, height=844)
    hs = _tap_height(page, 'main li a')
    assert hs and min(hs) >= 44, 'support links have tap areas of %s px (need 44)' % hs


def test_trail_circles_not_clipped_on_phone(open_page):
    """the dotted left rail: its circles (drawn 25% bigger, with a 3px ring, once reached) must sit fully inside the screen and
    clear of the section headings, or the rail is not shown at phone width"""
    page = open_page('/about/', width=390, height=844)
    marks = page.evaluate("""[...document.querySelectorAll('.trail .mark')].filter(c => c.ownerSVGElement.getClientRects().length
        && getComputedStyle(c.ownerSVGElement).visibility !== 'hidden' && getComputedStyle(c.ownerSVGElement).display !== 'none').map(c => {
        const r = c.getBoundingClientRect(), cx = (r.left + r.right) / 2, rad = (+c.getAttribute('r') * 1.25) + 1.5 * 1.25;
        return [cx - rad, cx + rad]; })""")
    h2 = page.evaluate("Math.min(...[...document.querySelectorAll('main h2')].map(h => h.getBoundingClientRect().left))")
    for lo, hi in marks:
        assert lo >= 1 and hi <= h2 - 2, 'trail circle spans %.1f to %.1f px; screen starts at 0, headings at %.1f' % (lo, hi, h2)


def test_video_caption_readable(open_page):
    page = open_page('/', width=390, height=844)
    page.locator('#sLen').scroll_into_view_if_needed()
    bg = page.evaluate("getComputedStyle(document.getElementById('sLen')).backgroundColor")
    m = re.match(r'rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)', bg)
    assert m and float(m.group(4) or 1) >= 0.7, 'the video length caption has no solid backing (%s)' % bg

    def lum(c):
        c = [x / 255 for x in c]
        c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    a = float(m.group(4) or 1)
    worst = [int(m.group(i)) * a + 255 * (1 - a) for i in (1, 2, 3)]  # backing over a white poster
    fg = [int(x) for x in re.findall(r'\d+', page.evaluate("getComputedStyle(document.getElementById('sLen')).color"))[:3]]
    ratio = (max(lum(fg), lum(worst)) + .05) / (min(lum(fg), lum(worst)) + .05)
    assert ratio >= 4.5, 'video caption contrast %.2f' % ratio


@pytest.mark.parametrize('path', ['/about/', '/sample/', '/how-we-check/'])
def test_dark_mode_illustrations_not_bright(open_page, path):
    page = open_page(None, width=390, height=844)
    page.emulate_media(color_scheme='dark')
    page.goto(page.base + path, wait_until='load')
    page.wait_for_timeout(300)
    bright = page.evaluate("""[...document.querySelectorAll('svg.ill [fill]')].filter(e => {
        const f = getComputedStyle(e).fill.match(/\\d+/g); if (!f) return false; const r = e.getBBox ? e.getBBox() : {width: 0, height: 0};
        return r.width * r.height > 2500 && (+f[0] + +f[1] + +f[2]) / 3 > 225; }).length""")
    assert bright == 0, '%s: %d large cream or white shapes in dark mode' % (path, bright)


# ---------- 8. Level up never points at one client ----------
def test_level_up_does_not_name_a_client_search():
    for rel in ['level-up/index.html', '_tools/build-levelup.py']:
        assert "client's search" not in read(rel), rel
    assert 'example' in read('level-up/index.html').split('Postings that mention it')[0][-900:], 'the counts are not labeled as an example'


# ---------- 9. GitHub runs the suite in parts: every check is in exactly one ----------
def test_the_parts_cover_every_check_once():
    from conftest import part_of
    yml = read('.github/workflows/site-checks.yml')
    parts = [int(x) for x in re.search(r'part: \[([\d, ]+)\]', yml).group(1).split(',')]
    n = int(re.search(r'SP_PART: \$\{\{ matrix\.part \}\}/(\d+)', yml).group(1))
    assert parts == list(range(1, n + 1)), 'the matrix does not run every part: %s of %d' % (parts, n)
    got = [x for k in parts for x in part_of(list(range(1003)), '%d/%d' % (k, n))]
    assert sorted(got) == list(range(1003))


# ---------- 10. This repo is public: plans for a release that is not out yet are not kept in it ----------
NOTES = {'AGENTS.md', '_tools/CSP_PLAN.md', '_tools/FOUNDING_SWITCH.md', '_tools/LIVE_PAY_RELEASE.md', '_tools/PAUSED_PORTAL_RELEASE.md', '_tools/PROMISES_2026-12-09.md',
         '_tools/SHORT_INTAKE_RELEASE.md', '_tools/sam/APP_PORT.md', '_tools/sam/ART_LIMITS.md', '_tools/sam/README.md', 'assets/vendor/README.md'}


def test_no_new_note_lands_in_the_public_repo():
    have = {f for f in subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split('\n') if f.endswith('.md')}
    assert have <= NOTES, 'a new note: keep release steps and review notes outside this repo, or add the file here if everyone may read it: %s' % sorted(have - NOTES)


# ---- live payments release (Dec 19, 2026): the Terms and Privacy dates are placeholders until the release step fills them ----
PLACEHOLDERS = ('[RELEASE DATE]', '[EFFECTIVE DATE]')
HELD_DATES = {'terms/index.html', 'privacy/index.html'}  # the only pages allowed to hold them before the release


def served_text_files():
    """every file the site serves that holds text (folders starting with . or _ are never served)"""
    out = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        out += [os.path.join(d, f) for f in files if re.search(r'\.(html|js|json|vtt|xml|txt|webmanifest|css)$', f)]
    return sorted(out)


def placeholder_hits():
    hits = {}
    for f in served_text_files():
        with open(f, encoding='utf-8', errors='replace') as h:
            t = h.read()
        found = [p for p in PLACEHOLDERS if p in t]
        if found:
            hits[REL(f)] = found
    return hits


def test_date_placeholders_only_on_the_held_legal_pages():
    hits = placeholder_hits()
    assert set(hits) <= HELD_DATES, 'a date placeholder outside the Terms and Privacy pages: %s' % hits


STRIPE_TEST = ('buy.stripe.com/test_', 'billing.stripe.com/p/login/test_')


def stripe_test_hits():
    hits = {}
    for f in served_text_files():
        with open(f, encoding='utf-8', errors='replace') as h:
            t = h.read()
        found = [s for s in STRIPE_TEST if s in t]
        if found:
            hits[REL(f)] = found
    return hits


def test_stripe_test_links_only_in_the_portal():
    """before the release the portal's BILLING_LINKS are Stripe test links; no other served file may hold one"""
    hits = stripe_test_hits()
    assert set(hits) <= {'portal/index.html'}, 'a Stripe test link outside the portal: %s' % hits


@pytest.mark.skipif(os.environ.get('SP_RELEASE') != '1', reason='set SP_RELEASE=1 to check a release')
def test_release_has_no_date_placeholders():
    """at the release step (SP_RELEASE=1) no served page may still say [RELEASE DATE] or [EFFECTIVE DATE], or hold a Stripe test
    link (the portal's BILLING_LINKS must be the live ones)"""
    hits = placeholder_hits()
    assert not hits, 'fill in the dates before publishing: %s' % hits
    hits = stripe_test_hits()
    assert not hits, 'swap the Stripe test links for live ones before publishing: %s' % hits
