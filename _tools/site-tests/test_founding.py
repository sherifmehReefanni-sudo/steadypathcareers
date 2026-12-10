"""The founding offer (r7, Dec 10, 2026). One switch, founding_open in _tools/pricing.json, decides on every page whether the
founding price and wording show (see _tools/FOUNDING_SWITCH.md and the FOUNDING_SWITCH note in _tools/pricing.py):
1. In the portal the founding lines follow the same rule as the buy buttons (billOpen: the backend's billing.open when it sends
   one, else region NJ), so NJ, NY and remote clients the backend lets buy see the same founding lines.
2. With the switch off, no page (every sitemap page, /start/, /start/v2/ and the portal plan screen for every region) shows a
   founding price or founding wording, today and after the live billing wording is merged; the regular plan price stays.
3. Opened from the app (from=app): no price, plan pitch, founding wording or purchase link, with the switch on or off.
4. With no billing object the portal draws exactly what it drew before this change.
Demo mode only; the switch-off pages are served from memory (pricing.apply on a copy of the config), so no file is written.
Every POST is blocked by the conftest and each portal test checks none was tried."""
import copy
import json
import os
import re
import subprocess

import pytest

from conftest import ROOT, pricing, sitemap_paths
from test_portal import no_post

CFG = pricing.load_config(ROOT)
V = CFG['values']
R = pricing.render(CFG)
FOUNDING = re.compile(r'(?i)\bfounding\b|\$%s\b|\bwith code\b' % V['founding_monthly'])
FOUND_LINES = [R['portal_founding_ribbon'], R['portal_founding_offer'], R['portal_founding_code_hint'], R['portal_founding_today'],
               R['portal_founding_stays']]
PAGES = sorted(set(sitemap_paths() + ['/start/', '/start/v2/']))
BEFORE = '0168d69'  # the r6 head this change is built on (live main 4ed96d4 plus the unpublished paused portal)

# billing objects as the backend sends them (app.billing_for): "open" only once BILLING_REGIONS is changed from NJ
CAN_BUY = {
    'NJ, default regions': {'region': 'NJ'},
    'NJ, open': {'region': 'NJ', 'open': True},
    'NY, open': {'region': 'NY', 'open': True},
    'remote US, open': {'region': 'other', 'open': True},
}
CANNOT_BUY = {
    'NY, default regions': {'region': 'NY'},
    'other, default regions': {'region': 'other'},
    'NJ, not open': {'region': 'NJ', 'open': False},
    'remote, not open': {'region': 'other', 'open': False},
}
BILLING_JS = """(b) => {
  window.SP_DEMO = (function (o) { return function () { var d = o(); if (b === null) delete d.billing; else { delete d.billing.open; Object.assign(d.billing, b); } return d; }; })(window.SP_DEMO);
  load();
}"""


def with_files(page, files):
    """serve these repo files (path: text) from memory in place of the disk copy; everything else goes through the conftest"""
    def route(r):
        u = r.request.url
        if r.request.method != 'GET' or not u.startswith(page.base + '/'):
            return r.fallback()
        p = u[len(page.base) + 1:].split('?')[0].split('#')[0]
        p = p + 'index.html' if p == '' or p.endswith('/') else p
        if p not in files:
            return r.fallback()
        ct = 'text/html; charset=utf-8' if p.endswith('.html') else 'text/javascript' if p.endswith('.js') else 'application/octet-stream'
        r.fulfill(status=200, body=files[p], content_type=ct)
    page.route('**/*', route)


def portal(open_page, billing, extra='', files=None, view='billing'):
    page = open_page(None)
    if files:
        with_files(page, files)
    page.goto(page.base + '/portal/?demo=1&v=' + view + extra, wait_until='load')
    page.wait_for_timeout(900)
    page.evaluate('b => (%s)(b)' % BILLING_JS, billing)
    page.wait_for_timeout(500)
    return page


def all_text(page):
    """every text node (closed answers and hidden parts too) and the description tags, as test_pricing reads a page"""
    return page.evaluate("""() => { const b = document.body.cloneNode(true);
        b.querySelectorAll('script, style, template, noscript').forEach((e) => e.remove());
        const meta = [...document.querySelectorAll('meta[name=description], meta[property="og:description"], meta[name="twitter:description"]')].map((m) => m.content);
        return [b.textContent].concat(meta).join(' ').replace(/\\s+/g, ' '); }""")


def founding_lines(page):
    t = all_text(page)
    return [s for s in FOUND_LINES if s in t]


def closed_files(merge_live):
    """the repo as pricing.py would write it with the switch off (and, if asked, the live billing wording merged first)"""
    cfg = copy.deepcopy(CFG)
    if merge_live:
        with open(os.path.join(ROOT, '_tools/pricing.json'), encoding='utf-8') as f, \
             open(os.path.join(ROOT, '_tools/pricing.live-draft.json'), encoding='utf-8') as g:
            cfg = json.loads(pricing.merge(f.read(), json.load(g)))
    cfg['founding_open'] = False
    files, applied = pricing.load_files(ROOT), pricing.load_applied(ROOT)
    changed, new = pricing.apply(cfg, applied, files, stamp='sp-test')
    assert not pricing.problems(cfg, new, dict(files, **changed)), pricing.problems(cfg, new, dict(files, **changed))
    return dict(files, **changed), changed


# ---- 1. the founding lines follow the buy rule, for every region the backend opens ----
def test_founding_lines_appear_identically_wherever_the_client_can_buy(open_page):
    seen = {}
    for name, b in CAN_BUY.items():
        page = portal(open_page, b)
        assert page.locator('[data-billbuy]').count() > 0 and page.locator('#billAgree').count() == 1, '%s: no buy buttons' % name
        assert page.locator('.bl-ribbon').count() == 1 and page.locator('.bl-found').count() == 1, '%s: founding ribbon or line missing' % name
        seen[name] = founding_lines(page)
        no_post(page)
    first = list(seen.values())[0]
    assert first == FOUND_LINES, first
    assert all(v == first for v in seen.values()), seen


def test_no_founding_lines_where_the_client_cannot_buy(open_page):
    for name, b in CANNOT_BUY.items():
        page = portal(open_page, b)
        assert not page.locator('[data-billbuy], #billAgree').count(), '%s: buy buttons for a client who cannot buy' % name
        assert not founding_lines(page) and not page.locator('.bl-ribbon, .bl-found').count(), '%s: founding offer shown' % name
        assert page.locator('.bl-ny').count() == 1, '%s: the not-available line is missing' % name
        no_post(page)


def test_the_paused_screen_offers_a_plan_by_the_same_rule(open_page):
    for name, b in list(CAN_BUY.items()) + list(CANNOT_BUY.items()):
        page = portal(open_page, b, view='home')
        page.evaluate("S.data.pause = { reason: 'trial_ended', since: '2026-12-01', trialEnds: '2026-11-30' }; render()")
        page.wait_for_timeout(200)
        pick = page.locator('#app [data-go="billing"]').count()
        assert pick == (1 if name in CAN_BUY else 0), '%s: Pick a plan shown %d time(s)' % (name, pick)
        no_post(page)


# ---- 2. switch off: no founding price or wording on any page ----
@pytest.mark.parametrize('merge_live', [False, True], ids=['today', 'after the live billing wording'])
def test_switch_off_removes_every_founding_line(open_page, merge_live):
    files, changed = closed_files(merge_live)
    assert 'FOUNDING_OPEN: false' in changed['portal/index.html']
    served = {p: files[p] for p in changed if not p.startswith('_tools/')}
    for path in PAGES:
        page = open_page(None)
        with_files(page, served)
        page.goto(page.base + path, wait_until='load')
        page.wait_for_timeout(300)
        hit = FOUNDING.findall(all_text(page))
        assert not hit, '%s shows founding wording with the switch off: %s' % (path, hit)
        page.close()
    for name, b in list(CAN_BUY.items()) + list(CANNOT_BUY.items()):
        page = portal(open_page, b, files=served)
        text = all_text(page)
        assert not FOUNDING.findall(text) and not page.locator('.bl-ribbon, .bl-found').count(), '%s: founding shown with the switch off' % name
        if name in CAN_BUY:  # the regular plan stays on sale at the regular price
            assert page.locator('[data-billbuy="plan"]').count() == 1 and R['portal_continue'] in text and R['portal_pay_today'] in text, name
        no_post(page)


def test_switch_on_after_the_live_wording_shows_the_faq_founding_line():
    """control for the test above: with the switch on, the merged live wording does put the offer in both FAQs"""
    with open(os.path.join(ROOT, '_tools/pricing.json'), encoding='utf-8') as f, \
         open(os.path.join(ROOT, '_tools/pricing.live-draft.json'), encoding='utf-8') as g:
        cfg = json.loads(pricing.merge(f.read(), json.load(g)))
    assert cfg['founding_open'] is True
    files, applied = pricing.load_files(ROOT), pricing.load_applied(ROOT)
    changed, _ = pricing.apply(cfg, applied, files, stamp='sp-test')
    for f in ('index.html', 'questions/index.html'):
        assert FOUNDING.search(changed[f]), f
    _, off = closed_files(True)
    for f in ('index.html', 'questions/index.html'):
        assert not FOUNDING.search(off[f]) and pricing.render(dict(cfg, founding_open=False))['faq_not_open'] in off[f], f


def test_the_switch_is_one_value_and_the_check_guards_it():
    assert CFG['founding_open'] is True and R['portal_founding_switch'] == 'FOUNDING_OPEN: true'
    files, applied = pricing.load_files(ROOT), pricing.load_applied(ROOT)
    # the portal line edited by hand fails the check
    bad = dict(files, **{'portal/index.html': files['portal/index.html'].replace('FOUNDING_OPEN: true', 'FOUNDING_OPEN: false', 1)})
    assert any('portal_founding_switch' in p for p in pricing.problems(CFG, applied, bad))
    # a founding sentence with no closed text on a page outside the portal fails the check
    cfg = copy.deepcopy(CFG)
    bad = dict(files, **{'about/index.html': files['about/index.html'].replace('</main>', '<p>%s</p></main>' % R['portal_founding_offer'], 1)})
    assert any('portal_founding_offer names the founding offer' in p for p in pricing.problems(cfg, applied, bad))
    # a closed text that still names the offer, or a switch that is not true or false, fails the check
    cfg['founding_closed'] = {'faq_not_open': 'Code FOUNDING still works.'}
    cfg['founding_open'] = 'no'
    found = '\n'.join(pricing.problems(cfg, applied, files))
    assert 'closed text of faq_not_open still names' in found and 'founding_open must be true or false' in found, found


# ---- 3. from the app: nothing to buy, in both states ----
@pytest.mark.parametrize('switch', ['on', 'off'])
def test_from_app_shows_no_price_pitch_founding_or_purchase(open_page, switch):
    served = None
    if switch == 'off':
        files, changed = closed_files(False)
        served = {p: files[p] for p in changed if not p.startswith('_tools/')}
    for name, b in list(CAN_BUY.items()) + list(CANNOT_BUY.items()):
        page = portal(open_page, b, extra='&from=app', files=served)
        main = page.locator('main').inner_text()
        html = page.locator('#app').inner_html()
        assert not page.locator('[data-billbuy], #billAgree, .bl-ribbon, .bl-found, .bl-pass').count(), name
        assert not re.search(r'\$\d', main) and not FOUNDING.search(all_text(page)) and 'buy.stripe.com' not in html, name
        assert R['portal_one_plan'] not in main, name
        no_post(page)


# ---- 4. no billing object: the portal draws exactly what it drew before ----
def test_no_billing_object_renders_as_before(open_page):
    try:
        before = subprocess.run(['git', '-C', ROOT, 'show', BEFORE + ':portal/index.html'], capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip('commit %s is not in this checkout (a shallow clone)' % BEFORE)
    for view in ['home', 'jobs', 'more', 'billing', 'docs']:
        out = []
        for files in ({'portal/index.html': before}, None):
            page = portal(open_page, None, view=view, files=files)
            out.append(page.locator('#app').inner_html())
            no_post(page)
            page.close()
        assert out[0] == out[1], 'the %s view changed with no billing object' % view
