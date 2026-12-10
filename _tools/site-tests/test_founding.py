"""The founding offer (r7, Dec 10, 2026). One switch, founding_open in _tools/pricing.json, decides on every page whether the
founding price and wording show (see _tools/FOUNDING_SWITCH.md and the FOUNDING_SWITCH note in _tools/pricing.py).
Every check here passes whichever way the switch is set: it reads the switch, and covers both states by rendering a scratch copy
of the site (pricing.apply on a copy of the config, served from memory, no file written) with the switch on and with it off.
1. In the portal the founding lines follow the same rule as the buy buttons (billOpen: the backend's billing.open when it sends
   one, else region NJ), so NJ, NY and remote clients the backend lets buy see the same founding lines while the switch is on.
2. With the switch off, no page (every sitemap page, /start/, /start/v2/ and the portal plan screen for every region) shows a
   founding price or founding wording, today and after the live billing wording is merged; the regular plan price stays.
3. Opened from the app (from=app): no price, plan pitch, founding wording or purchase link, with the switch on or off.
4. A client who holds a plan but cannot buy here (r5: "open": false while BILLING is test) sees their plan and Manage billing,
   with no buy area and no "not available" line. A buy is refused in the page when billOpen() is false.
5. With no billing object, or one without "open", the portal draws exactly what the NJ-only rule drew before this change.
Demo mode only. Every POST is blocked by the conftest and each portal test checks none was tried."""
import copy
import json
import os
import re

import pytest

from conftest import ROOT, pricing, sitemap_paths
from test_portal import actions, no_post

CFG = pricing.load_config(ROOT)
V = CFG['values']
R = pricing.render(CFG)
FOUNDING = re.compile(r'(?i)\bfounding\b|\$%s\b|\bwith code\b' % V['founding_monthly'])
FOUND_LINES = [R['portal_founding_ribbon'], R['portal_founding_offer'], R['portal_founding_code_hint'], R['portal_founding_today'],
               R['portal_founding_stays']]
NOT_HERE = [R['portal_not_ny'], R['portal_not_area'], R['portal_free_continues']]
PAGES = sorted(set(sitemap_paths() + ['/start/', '/start/v2/']))
STATES = ['on', 'off']

# billing objects as the backend sends them (app.billing_for): "open" only once BILLING_REGIONS is changed from NJ (r2b), and
# "open": false for a client shown billing only because they hold a live plan while BILLING is test (r5)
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
OLD_RULE = "billOpen = function () { return billOn() && S.data.billing.region === 'NJ'; }"  # the deleted billNJ(), as it was


def site_with(on, merge_live=False):
    """(every file as pricing.py would write it with the switch set to on, files that differ from the repo). A scratch copy."""
    cfg = copy.deepcopy(CFG)
    if merge_live:
        with open(os.path.join(ROOT, '_tools/pricing.json'), encoding='utf-8') as f, \
             open(os.path.join(ROOT, '_tools/pricing.live-draft.json'), encoding='utf-8') as g:
            cfg = json.loads(pricing.merge(f.read(), json.load(g)))
    cfg['founding_open'] = on
    files, applied = pricing.load_files(ROOT), pricing.load_applied(ROOT)
    changed, new = pricing.apply(cfg, applied, files, stamp='sp-test')
    after = dict(files, **changed)
    assert not pricing.problems(cfg, new, after), pricing.problems(cfg, new, after)
    return after, {p: t for p, t in changed.items() if not p.startswith('_tools/')}


def served(state):
    return site_with(state == 'on')[1]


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


def portal(open_page, billing, extra='', files=None, view='billing', before=None):
    page = open_page(None)
    if files:
        with_files(page, files)
    page.goto(page.base + '/portal/?demo=1&v=' + view + extra, wait_until='load')
    page.wait_for_timeout(900)
    if before:
        page.evaluate(before)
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


# ---- 0. the switch is one value, the portal line follows it, and the check guards it ----
def test_the_switch_is_one_value_and_the_check_guards_it():
    on = CFG['founding_open']
    assert isinstance(on, bool) and R['portal_founding_switch'] == 'FOUNDING_OPEN: %s' % ('true' if on else 'false')
    files, applied = pricing.load_files(ROOT), pricing.load_applied(ROOT)
    assert R['portal_founding_switch'] in files['portal/index.html']
    # the portal line edited by hand to the other value fails the check
    other = 'FOUNDING_OPEN: %s' % ('false' if on else 'true')
    bad = dict(files, **{'portal/index.html': files['portal/index.html'].replace(R['portal_founding_switch'], other, 1)})
    assert any('portal_founding_switch' in p for p in pricing.problems(CFG, applied, bad))
    # a founding sentence with no closed text on a page outside the portal fails the check
    bad = dict(files, **{'about/index.html': files['about/index.html'].replace('</main>', '<p>%s</p></main>' % R['portal_founding_offer'], 1)})
    assert any('portal_founding_offer names the founding offer' in p for p in pricing.problems(CFG, applied, bad))
    # a closed text that still names the offer, or a switch that is not true or false, fails the check
    cfg = copy.deepcopy(CFG)
    cfg['founding_closed'] = {'faq_not_open': 'Code FOUNDING still works.'}
    cfg['founding_open'] = 'no'
    found = '\n'.join(pricing.problems(cfg, applied, files))
    assert 'closed text of faq_not_open still names' in found and 'founding_open must be true or false' in found, found


@pytest.mark.parametrize('merge_live', [False, True], ids=['today', 'after the live billing wording'])
def test_flipping_the_switch_rewrites_only_the_founding_lines(merge_live):
    """the documented flip (the value, then pricing.py) in both directions: the portal line follows it, the FAQ founding sentence
    (once the live wording is in) comes and goes, and flipping back gives the same files as before"""
    on_files, _ = site_with(True, merge_live)
    off_files, _ = site_with(False, merge_live)
    assert 'FOUNDING_OPEN: true' in on_files['portal/index.html'] and 'FOUNDING_OPEN: false' in off_files['portal/index.html']
    for f in ('index.html', 'questions/index.html'):
        assert not FOUNDING.search(off_files[f]), f
        assert bool(FOUNDING.search(on_files[f])) == merge_live, f
    diff = sorted(p for p in on_files if on_files[p] != off_files[p] and not p.startswith('_tools/'))
    assert diff == (['index.html', 'portal/index.html', 'questions/index.html'] if merge_live else ['portal/index.html']), diff


# ---- 1. the founding lines follow the buy rule, for every region the backend opens ----
@pytest.mark.parametrize('state', STATES)
def test_founding_lines_appear_identically_wherever_the_client_can_buy(open_page, state):
    seen = {}
    for name, b in CAN_BUY.items():
        page = portal(open_page, b, files=served(state))
        assert page.locator('[data-billbuy]').count() > 0 and page.locator('#billAgree').count() == 1, '%s: no buy buttons' % name
        assert page.locator('.bl-ribbon').count() == page.locator('.bl-found').count() == (1 if state == 'on' else 0), name
        seen[name] = founding_lines(page)
        no_post(page)
    assert all(v == (FOUND_LINES if state == 'on' else []) for v in seen.values()), seen


@pytest.mark.parametrize('state', STATES)
def test_no_founding_lines_where_the_client_cannot_buy(open_page, state):
    for name, b in CANNOT_BUY.items():
        page = portal(open_page, b, files=served(state))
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
    files, changed = site_with(False, merge_live)
    assert 'FOUNDING_OPEN: false' in files['portal/index.html']
    for path in PAGES:
        page = open_page(None)
        with_files(page, changed)
        page.goto(page.base + path, wait_until='load')
        page.wait_for_timeout(300)
        hit = FOUNDING.findall(all_text(page))
        assert not hit, '%s shows founding wording with the switch off: %s' % (path, hit)
        page.close()
    for name, b in list(CAN_BUY.items()) + list(CANNOT_BUY.items()):
        page = portal(open_page, b, files=changed)
        text = all_text(page)
        assert not FOUNDING.findall(text) and not page.locator('.bl-ribbon, .bl-found').count(), '%s: founding shown with the switch off' % name
        if name in CAN_BUY:  # the regular plan stays on sale at the regular price
            assert page.locator('[data-billbuy="plan"]').count() == 1 and R['portal_continue'] in text and R['portal_pay_today'] in text, name
        no_post(page)


# ---- 3. from the app: nothing to buy, in both states ----
@pytest.mark.parametrize('state', STATES)
def test_from_app_shows_no_price_pitch_founding_or_purchase(open_page, state):
    for name, b in list(CAN_BUY.items()) + list(CANNOT_BUY.items()):
        page = portal(open_page, b, extra='&from=app', files=served(state))
        main = page.locator('main').inner_text()
        html = page.locator('#app').inner_html()
        assert not page.locator('[data-billbuy], #billAgree, .bl-ribbon, .bl-found, .bl-pass').count(), name
        assert not re.search(r'\$\d', main) and not FOUNDING.search(all_text(page)) and 'buy.stripe.com' not in html, name
        assert R['portal_one_plan'] not in main, name
        no_post(page)


# ---- 4. a client who holds a plan but cannot buy here; a buy refused in the page ----
@pytest.mark.parametrize('region', ['NJ', 'NY'])
@pytest.mark.parametrize('status', ['active', 'past_due', 'canceling', 'hired, cancel pending'])
def test_plan_holder_who_cannot_buy_sees_their_plan_not_a_not_available_line(open_page, region, status):
    # r5 app.billing_for: billing shown only because the client holds a live plan while BILLING is test, so "open": false
    page = portal(open_page, {'region': region, 'open': False, 'status': status, 'paidThrough': '2099-01-31'})
    text = page.locator('main').inner_text()
    assert page.locator('.bl-status').count() == 1 and page.locator('.bl-status').inner_text().strip(), 'no plan status line'
    assert page.locator('a[href^="https://billing.stripe.com/"]').count() == 1, 'Manage billing is missing'
    assert not page.locator('[data-billbuy], #billAgree, .bl-agreec, .bl-ny').count(), 'a buy area or the not-available line'
    assert not any(s in text for s in NOT_HERE), text
    no_post(page)


def test_a_buy_is_refused_in_the_page_when_billopen_is_false(open_page):
    for name, b in CANNOT_BUY.items():
        page = portal(open_page, b)
        assert page.evaluate('billOpen()') is False, name
        page.evaluate("S.bill.agree = true; billBuy('plan'); billBuy('linkedin')")
        page.wait_for_timeout(300)
        assert page.evaluate('S.bill.busy') == '' and not actions(page, 'billingConsent'), '%s: a buy went ahead' % name
        no_post(page)
    page = portal(open_page, CAN_BUY['NJ, default regions'])  # control: the same call goes ahead for a client who can buy
    page.evaluate("window.open = function () { return null; }; S.bill.agree = true; billBuy('plan')")
    page.wait_for_timeout(300)
    assert actions(page, 'billingConsent'), 'control: the buy did not start for a client who can buy'


# ---- 5. no billing object, or one without "open": exactly what the NJ-only rule drew ----
@pytest.mark.parametrize('billing', [None, {'region': 'NJ'}, {'region': 'NY'}, {'region': 'other'}], ids=['none', 'NJ', 'NY', 'other'])
def test_without_open_the_portal_draws_what_the_nj_rule_drew(open_page, billing):
    """both rules rendered in the same page: billOpen() as built, and billOpen() swapped for the deleted billNJ() body"""
    for view in ['home', 'jobs', 'more', 'billing', 'docs']:
        out = []
        for before in (OLD_RULE, None):
            page = portal(open_page, billing, view=view, before=before)
            out.append(page.locator('#app').inner_html())
            no_post(page)
            page.close()
        assert out[0] == out[1], 'the %s view changed (billing %r)' % (view, billing)
