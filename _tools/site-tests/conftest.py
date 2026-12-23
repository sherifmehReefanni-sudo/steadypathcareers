"""Shared setup for the Steady Path site checks.

Safety first: these tests must never touch real data. Every request the page makes goes through route() below:
  - only GET/HEAD to the site itself is allowed;
  - every POST/PUT/DELETE is blocked, wherever it goes (so no intake, sign-in email, funnel ping, consent or feedback can be sent);
  - every other host is blocked (Apps Script backend, Stripe, Brevo, Clarity, Cloudflare analytics, Google Fonts, YouTube...);
  - redirects are followed hop by hop here, not by the browser: a same-site page that redirects to another host is blocked
    (the browser would otherwise follow it without asking, so a future redirect to Stripe or the backend could leak);
  - WebSockets are refused (Playwright's routing does not see them);
  - Cloudflare's analytics beacon (/cdn-cgi/rum) is blocked, so test visits never count as real traffic.
Direct test-process requests (page.context.request) are GET-only, same-site, and always use max_redirects=0.
A test fails if the page throws a JavaScript error, or if anything on any page it opens (in any browser context) breaks the
site's Content-Security-Policy (sent as Content-Security-Policy-Report-Only by _headers until it is enforced, so the browser only
reports; see _tools/CSP_PLAN.md).

Where it runs:
  - default: a local copy of this repo (server.py), so a push is checked before anyone sees it;
  - SP_BASE_URL=https://steadypathcareers.com: the live site, same blocks apply.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse

import pytest
from playwright.sync_api import Error as PlaywrightError, sync_playwright

import server

ROOT = server.ROOT
# the one place for prices, trial length and billing wording (_tools/pricing.json), read by the checks that look at them
sys.dont_write_bytecode = True  # no __pycache__ beside _tools/pricing.py
sys.path.insert(0, os.path.join(ROOT, '_tools'))
import pricing  # noqa: E402
PRICES = pricing.load_config(ROOT)['values']
LIVE_URL = os.environ.get('SP_BASE_URL', '').rstrip('/')


def part_of(items, part):
    """the checks of one part, 'k/n' (GitHub runs the suite in n parts side by side): every n-th check, starting at the k-th"""
    k, n = (int(x) for x in part.split('/'))
    assert 1 <= k <= n, 'SP_PART must be k/n with k from 1 to n, got %r' % part
    return items[k - 1::n]


def pytest_collection_modifyitems(items):
    if os.environ.get('SP_PART'):  # not set: the whole suite, as on a person's computer
        items[:] = part_of(items, os.environ['SP_PART'])


@pytest.fixture(scope='session')
def base_url():
    if LIVE_URL:
        yield LIVE_URL
        return
    srv = server.start(0)
    yield 'http://127.0.0.1:%d' % srv.server_address[1]
    srv.shutdown()


@pytest.fixture(scope='session')
def is_live():
    return bool(LIVE_URL)


# ---- CSP: every page in every browser context a check makes reports its CSP violations here (report-only or enforced) ----
CSP_PAGES = []  # every page opened in the session; each keeps .csp, the violations the browser reported on it
CSP_LISTENER = ("document.addEventListener('securitypolicyviolation', function (e) { window.__spCsp("
                "[e.disposition, e.effectiveDirective, e.blockedURI, e.sourceFile + ':' + e.lineNumber].join(' ')); }, true);")


def _csp_page(page):
    if not hasattr(page, 'csp'):
        page.csp = []
    CSP_PAGES.append(page)


def _csp_report(source, text):
    page = source['page']
    if not hasattr(page, 'csp'):
        page.csp = []
    page.csp.append(text)


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--enable-unsafe-swiftshader'])  # the 3D Sam's checks draw without a graphics chip
        plain = b.new_context

        def new_context(*a, **kw):
            """browser.new_context, with the CSP listener in every frame before any page script (the binding survives navigation)"""
            ctx = plain(*a, **kw)
            ctx.on('page', _csp_page)
            ctx.expose_binding('__spCsp', _csp_report)
            ctx.add_init_script(CSP_LISTENER)
            return ctx
        b.new_context = new_context
        yield b
        b.close()


@pytest.fixture(autouse=True)
def csp_guard():
    """fails the test if any page it opened, in any context, broke the Content-Security-Policy. A check that triggers a
    violation on purpose asserts it and clears page.csp. Runs after every other fixture's teardown (contexts are closed)."""
    start = len(CSP_PAGES)
    yield
    found = ['%s: %s' % (p.url, v) for p in CSP_PAGES[start:] for v in p.csp]
    assert not found, 'Content-Security-Policy violations (see _headers and _tools/CSP_PLAN.md):\n' + '\n'.join(found[:20])


def _same_site(url, base):
    u, b = urlparse(url), urlparse(base)
    hosts = {b.netloc, 'www.' + b.netloc, b.netloc.replace('www.', '', 1)}
    return u.scheme == b.scheme and u.netloc in hosts


@pytest.fixture
def open_page(browser, base_url):
    """open_page(path, width=1280) -> page. The page keeps .blocked (requests stopped) and .errors (JS errors)."""
    contexts, closed = [], []

    def _open(path='/', width=1280, height=900, wait=600):
        ctx = browser.new_context(viewport={'width': width, 'height': height}, service_workers='block',
                                  reduced_motion='reduce', locale='en-US', timezone_id='America/New_York')
        contexts.append(ctx)
        page = ctx.new_page()
        page.blocked, page.errors, page.base = [], [], base_url  # page.csp: CSP violations (browser fixture, csp_guard)

        def allowed(method, url):
            return method in ('GET', 'HEAD') and _same_site(url, base_url) and '/cdn-cgi/rum' not in url

        def route(r):
            try:
                serve(r)
            except PlaywrightError:
                # ignored only for a late request (a lazy image) from a page or context its test has already closed
                if ctx in closed or page.is_closed():
                    return
                raise

        def serve(r):
            req = r.request
            if not allowed(req.method, req.url):
                page.blocked.append('%s %s' % (req.method, req.url[:120]))
                return r.abort()
            resp = r.fetch(max_redirects=0)
            url, hop = req.url, resp
            for _ in range(6):  # walk the redirect chain before the browser sees it
                if not 300 <= hop.status < 400:
                    break
                nxt = urljoin(url, hop.headers.get('location', ''))
                if not allowed('GET', nxt):
                    page.blocked.append('REDIRECT %s -> %s' % (req.url[:80], nxt[:120]))
                    return r.abort()
                url, hop = nxt, ctx.request.get(nxt, max_redirects=0, fail_on_status_code=False)
            else:
                page.blocked.append('REDIRECT LOOP %s' % req.url[:120])
                return r.abort()
            r.fulfill(response=resp)

        ctx.route('**/*', route)
        ctx.add_init_script("window.WebSocket = function (u) { throw new Error('WebSocket blocked by site tests: ' + u); };")
        page.on('pageerror', lambda e: page.errors.append(str(e)[:300]))
        if path is not None:
            page.goto(base_url + path, wait_until='load')
            page.wait_for_timeout(wait)
        return page

    yield _open
    errors = []
    for ctx in contexts:
        for p in ctx.pages:
            errors += ['%s: %s' % (p.url, e) for e in p.errors]
        closed.append(ctx)  # before close, so a request still in flight is known to belong to a closed test
        ctx.close()
    assert not errors, 'JavaScript errors on the page:\n' + '\n'.join(errors)


def sitemap_paths():
    tree = ET.parse(os.path.join(ROOT, 'sitemap.xml'))
    locs = [e.text.strip() for e in tree.iter() if e.tag.endswith('loc') and e.text]
    return [urlparse(u).path or '/' for u in locs]


def html_files():
    out = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        out += [os.path.join(d, f) for f in files if f.endswith('.html')]
    return sorted(out)


def visible_text(page):
    return re.sub(r'\s+', ' ', page.inner_text('body'))


# ---- the backend the site calls live (assets/backend.js), for every check that looks at backend calls ----
DEV_REF_SHA256 = '416b0f88a64bc299ac63f290ca1e5f2b9b0292c4e2a4f31544d44d4e87cf0bf5'  # the dev project's ref, hashed: never live
APPS_HOSTS = 'https://script.google.com https://script.googleusercontent.com'
ANSWER_CSP_TODAY = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src " + APPS_HOSTS +
                    "; base-uri 'none'; form-action 'none'; object-src 'none'")


def real_ref(ref):
    """a production project ref: 20 lowercase letters, and never the dev project"""
    import hashlib
    return bool(re.fullmatch(r'[a-z]{20}', ref or '')) and hashlib.sha256(ref.encode()).hexdigest() != DEV_REF_SHA256


def backend_file():
    """what assets/backend.js says: apps (the /exec URL), ref, supabase (the api URL), kind and url (the live one)"""
    js = open(os.path.join(ROOT, 'assets', 'backend.js'), encoding='utf-8').read()
    apps = re.search(r"var APPS_SCRIPT = '([^']+)';", js).group(1)
    ref = re.search(r"var PRODUCTION_REF = '([^']+)';", js).group(1)
    live = re.search(r'^  var LIVE = (APPS_SCRIPT|SUPABASE);$', js, re.M).group(1)
    sup = 'https://%s.supabase.co/functions/v1/api' % ref
    kind = 'supabase' if live == 'SUPABASE' else 'apps-script'
    return {'apps': apps, 'ref': ref, 'supabase': sup, 'kind': kind, 'url': sup if kind == 'supabase' else apps}


def answer_csp_flipped(ref):
    return ANSWER_CSP_TODAY.replace('connect-src ', 'connect-src https://%s.supabase.co ' % ref)


def answer_csps():
    """the /answer/ CSPs allowed for the live backend, exactly: Apps Script live: today's, or (after a rollback that kept it) the
    flipped one with a real ref; Supabase live: only the flipped one, with a real ref"""
    b = backend_file()
    flipped = {answer_csp_flipped(b['ref'])} if real_ref(b['ref']) else set()
    return ({ANSWER_CSP_TODAY} | flipped) if b['kind'] == 'apps-script' else flipped


def backend_post(blocked_entry):
    """True when a conftest-blocked entry is a POST to exactly the live backend URL"""
    return blocked_entry == 'POST ' + backend_file()['url'][:120]


# The one-line check every caller (portal, answer.js, intake2.js, ghost-check.js) runs once on window.SP_BACKEND. Each caller holds
# exactly this text; test_backend_switch.py checks that, so the four can never drift apart.
CALLER_CHECK = "function (w) { var d = w && Object.getOwnPropertyDescriptor(w, 'SP_BACKEND'), v = d && d.value, no = Object.freeze({ url: '', kind: '' }); if (!d || !('value' in d) || d.writable !== false || d.configurable !== false || Object.prototype.hasOwnProperty.call(w, 'SP_BACKEND_REFUSED') || !v || typeof v !== 'object' || !Object.isFrozen(v)) return no; var du = Object.getOwnPropertyDescriptor(v, 'url'), dk = Object.getOwnPropertyDescriptor(v, 'kind'), u = du && du.value, k = dk && dk.value; if (typeof u !== 'string' || typeof k !== 'string') return no; if (k === 'apps-script' && /^https:\\/\\/script\\.google\\.com\\/macros\\/s\\/[\\w-]{20,}\\/exec$/.test(u)) return Object.freeze({ url: u, kind: k }); if (k === 'supabase' && /^https:\\/\\/[a-z]{20}\\.supabase\\.co\\/functions\\/v1\\/api$/.test(u)) return Object.freeze({ url: u, kind: k }); return no; }"


# ---- a finished intake (every required answer given, nothing signed), for checks that go straight to the Send screen ----
# Send walks back to the first screen with a missing required answer (Dec 9, 2026), so a check of what happens on Send starts
# from answers saved on this device, the way a returning client's are. The name is not 'Pat Example', which the checks type as
# the signature and then look for in anything sent.
INTAKE_DONE = {
    'name': 'Sam Sample', 'email': 'sam@example.com', 'phone': '732-555-0123', 'contactBy': 'Email', 'city': 'Maplewood, NJ 07040',
    'jobNowTitle': 'Office Manager', 'education': "Bachelor's degree", 'start': 'Within 2 weeks', 'workAuth': 'Yes', 'sponsorship': 'No',
    'gaps': 'No', '_at': 0,
    'v2': {'situation': 'Employed, but looking', 'field': 'office', 'titles': ['Office Manager', 'Executive Assistant'],
           'seniority': 'Experienced (5 to 10 years)', 'payFloor': '65000', 'settingsPick': ['Remote'], 'empTypes': ['Full-time'],
           'proudestWin': 'Moved a 40-person office to a new building in one weekend.',
           'whyShare': 'I want a role with more room to grow.'},
}


def seed_intake(page, state=None):
    """before the page opens: put a saved intake on this device (both the live and the preview form's key), once per tab"""
    import json
    st = dict(state or INTAKE_DONE)
    page.add_init_script("""(function (s) { try { if (window.top !== window || sessionStorage.getItem('__seeded')) return;
      s._saved = Date.now(); var t = JSON.stringify(s); localStorage.setItem('sp_intake2', t); localStorage.setItem('sp_intake2_preview', t); sessionStorage.setItem('__seeded', '1'); } catch (e) {} })(%s);""" % json.dumps(st))
    return page
