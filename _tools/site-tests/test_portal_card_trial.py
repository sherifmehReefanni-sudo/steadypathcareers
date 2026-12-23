"""Free trial with a card, I got hired that keeps the plan, and Manage billing.
The backend is the one source of what a client is told about billing: me.billing.state, line (the whole sentence) and short, with
canCancel, canBuy and canManage for the buttons; the answers to hired and billingCancel carry state, line and canCancel. The page
shows the line word for word and derives nothing from a status. cardTrial, trialUsed and needsPlan say who starts a free trial at
checkout with a card and who is locked. An older backend sends none of these fields, and then the page keeps the rules it had.
The lines below are what the backend's billing_view writes; the tests only need them to be shown as they are.
Demo mode, or a page whose post() is answered here: every POST is blocked by the conftest and no test reaches Stripe (the two
Stripe hosts are answered with an empty page)."""
import re

import pytest

from conftest import ROOT, pricing
from test_portal import actions, no_post

R = pricing.render(pricing.load_config(ROOT))
TRIAL_LINK = 'https://buy.stripe.com/EXAMPLEtrial'
LINES = {  # state: (line, short, canCancel, canBuy)
    'none': ('You do not have a plan yet. When you start one, your first free days begin at checkout.', 'No plan yet', False, True),
    'checking': ('We are checking your plan with Stripe. This usually takes a few minutes. If you just started a plan, it runs as you agreed at checkout.', 'Checking your plan with Stripe', False, False),
    'trialing': ('You are in your free trial until January 5, 2027. Your first payment is on that day, at the price you agreed to at checkout, and your plan then renews every month until you cancel it.', 'Free trial, first payment January 5, 2027', True, False),
    'active': ('Your plan is active. It renews on January 21, 2027, at your current price, and then every month until you cancel it.', 'Your plan is active', True, False),
    'ending': ('Your plan ends on January 21, 2027 and will not renew. You will not be charged again. You keep full access until then.', 'Your plan ends on January 21, 2027', False, False),
    'ended': ('Your plan ended on December 19, 2026. You will not be charged again.', 'Your plan has ended', False, True),
    'past_due': ('Your last payment did not go through, and it may be tried again. Your plan keeps renewing until you cancel it. To keep it, please update your card in Manage billing.', 'Your last payment did not go through', True, False),
    'attention': ('We see more than one plan for you, and each of them can charge you. Our team is checking this.', 'You have more than one plan', True, False),
}


def sent(state, line=None, **more):
    """me.billing as the backend with its own line sends it"""
    ln, short, cancel, buy = LINES[state]
    return dict({'state': state, 'line': line or ln, 'short': short, 'canCancel': cancel, 'canBuy': buy, 'canManage': state != 'none',
                 'cardTrial': True, 'trialUsed': state != 'none', 'needsPlan': state in ('none', 'ended')}, **more)


def reply(state, line=None, can=None, stop='kept', **more):
    """the answer to hired or billingCancel"""
    ln, _, cancel, _ = LINES[state]
    return dict({'ok': True, 'billingStop': stop, 'billingNote': line or ln, 'state': state, 'line': line or ln, 'canCancel': cancel if can is None else can}, **more)


CARD, LOCKED, ACTIVE, TRIALING = sent('none'), sent('ended', status='canceled', paidThrough=-3), sent('active', status='active', paidThrough=20), sent('trialing', status='trialing')
NEW_FIELDS = ['state', 'line', 'short', 'canCancel', 'canBuy', 'canManage', 'nextCharge', 'trialing', 'cardTrial', 'trialUsed', 'needsPlan']
AMOUNT = re.compile(r'\$\s?(?:99|79)(?! one time)')  # the plan's amounts (an add-on also costs $99, one time)
# a sentence about this client's charges, plan or trial: with the backend's line on the page, only that line may be one
CHARGES = re.compile(r"\bcharg(?:e|ed|es)\b|\brenew|billing (?:has |is )?(?:stop|end)|stopping your billing|plan (?:is|stays|has|ends|ended|will)\b|free trial|free days|\bpayment (?:did|received|is|may)|a month\b", re.I)

SET_JS = """([b, drop, link]) => {
  if (link !== null) BILLING_LINKS.planTrial = link;
  window.__iso = function (n) { var x = new Date(); x.setDate(x.getDate() + n); return new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
  window.__b = b;
  window.SP_DEMO = (function (o) { return function () {
    var d = o(), b = JSON.parse(JSON.stringify(window.__b));
    ['nextCharge', 'paidThrough', 'hiredDate'].forEach(function (k) { if (typeof b[k] === 'number') b[k] = __iso(b[k]); });
    drop.forEach(function (k) { delete d.billing[k]; });
    Object.assign(d.billing, b);
    window.__jobText = []; d.jobs.forEach(function (j) { window.__jobText.push(j.company, j.title); });
    return d;
  }; })(window.SP_DEMO);
  load();
}"""


def portal(open_page, billing, view='home', link=TRIAL_LINK, drop=(), extra='', width=390):
    page = open_page('/portal/?demo=1&v=' + view + extra, width=width, height=844, wait=900)
    page.evaluate(SET_JS, [billing, list(drop), link])
    page.wait_for_timeout(500)
    return page


def answer(page, replies):
    """post() answered here: {action: reply, or 'fail' for a lost connection}. Every other action keeps the demo's answer."""
    page.evaluate("""r => { window.__sent = []; window.__body = []; var o = window.post; window.post = function (b) { if (!(b.action in r)) return o(b);
        window.__sent.push(b.action); window.__body.push(JSON.parse(JSON.stringify(b))); return r[b.action] === 'fail' ? Promise.reject(new Error('network')) : Promise.resolve(r[b.action]); }; }""", replies)


def text(page):
    return re.sub(r'\s+', ' ', page.locator('#app').inner_text())


def the_line(page):
    """what Plan & billing says about the plan: one line, in one place"""
    el = page.locator('.bl-status, #blHired')
    assert el.count() == 1, 'the line shows %d times' % el.count()
    return el.inner_text().strip()


def day(page, n):
    return page.evaluate('n => fmtY(__iso(n))', n)


def stripe_stub(page):
    for host in ('buy', 'billing'):
        page.route('https://%s.stripe.com/**' % host, lambda r: r.fulfill(status=200, content_type='text/html', body='<title>stub</title>'))


# ---- 1. a new client: the free trial offer, everything said before checkout ----
@pytest.mark.parametrize('width', [390, 1280])
@pytest.mark.parametrize('view', ['home', 'jobs', 'iv'])
def test_trial_start_screen_says_everything_before_checkout(open_page, view, width):
    page = portal(open_page, CARD, view, width=width)
    t, first = text(page), day(page, int(pricing.load_config(ROOT)['values']['trial_days']))
    assert page.locator('.ptitle h1').inner_text() == R['portal_offer_title']
    for s in [R['portal_offer_price'], R['portal_offer_nothing_today'], R['portal_offer_first_charge'] + ' ' + first + '.', R['portal_offer_not_charged'],
              'open Plan & billing once your free days have started, or email hello@steadypathcareers.com', R['portal_renews'],
              R['portal_offer_terms_cancel'] + ' ' + first + '.', R['portal_no_minimum_before'].replace('&amp;', '&'),
              R['portal_price_change'], 'within 3 business days of your first payment']:
        assert s in t, s
    assert R['portal_pay_today'] not in t and R['portal_free_continues'] not in t
    # the consent box and the button come after the terms, and the button waits for the box
    order = page.evaluate("[...document.querySelectorAll('.pz-price, .bl-notice, #billAgree, [data-billbuy]')].map(e => e.className || e.id)")
    assert len(order) == 4 and 'pz-price' in order[0] and 'bl-notice' in order[1] and 'bl-go' in order[3], order
    btn = page.locator('[data-billbuy="plan"]')
    assert btn.inner_text().strip() == R['start_button'] and btn.is_disabled()
    page.check('#billAgree'); page.wait_for_timeout(150)
    assert page.locator('[data-billbuy="plan"]').is_enabled()
    leaked = [x for x in page.evaluate('__jobText') if x and x in page.locator('#app').inner_html()]
    assert not leaked, 'the locked screen shows job text: %s' % leaked
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'the page scrolls sideways'
    assert '\u2014' not in t and '\u2013' not in t
    no_post(page)


@pytest.mark.parametrize('billing,want', [(CARD, 'trial'), (LOCKED, 'plan'), (sent('none', cardTrial=False, needsPlan=False), 'plan'), ({}, 'plan')], ids=['trial due', 'trial used', 'no card trial', 'older backend'])
def test_the_trial_link_only_for_a_client_due_a_trial(open_page, billing, want):
    page = portal(open_page, billing, 'billing')
    url = page.evaluate("billBuyUrl('plan')")
    link = TRIAL_LINK if want == 'trial' else page.evaluate('BILLING_LINKS.plan')
    assert url.startswith(link + '?client_reference_id='), url
    assert page.locator('[data-billbuy="plan"]').inner_text().strip() == (R['start_button'] if want == 'trial' else R['portal_continue'])
    no_post(page)


def test_starting_the_trial_records_consent_then_opens_the_trial_link(open_page):
    page = portal(open_page, CARD)
    stripe_stub(page)
    answer(page, {'billingConsent': {'ok': True}})
    page.evaluate('S.demo = false')
    page.check('#billAgree'); page.click('[data-billbuy="plan"]')
    page.wait_for_url(TRIAL_LINK + '**', timeout=5000)


def test_a_refused_consent_shows_on_the_trial_screen_and_opens_nothing(open_page):
    page = portal(open_page, CARD)
    answer(page, {'billingConsent': {'ok': False, 'error': 'busy'}})
    page.evaluate('S.demo = false')
    page.check('#billAgree'); page.click('[data-billbuy="plan"]'); page.wait_for_timeout(300)
    assert R['portal_consent_failed'] in page.locator('#blErr').inner_text() and '/portal/' in page.url


@pytest.mark.parametrize('view', ['home', 'billing'])
def test_without_a_trial_link_nothing_is_sold_and_the_plan_link_is_not_used(open_page, view):
    page = portal(open_page, CARD, view, link='')
    t = text(page)
    assert R['portal_offer_off'] in t and 'hello@steadypathcareers.com' in t
    box = page.evaluate("(() => { const g = document.querySelector('.bl-gate'), s = g.querySelector('span').getBoundingClientRect(); return [s.width, g.getBoundingClientRect().width]; })()")
    assert box[0] > 0.7 * box[1] - 30, 'the line is squeezed into a narrow column: %s' % box
    assert page.locator('[data-billbuy="plan"]').count() == 0 and R['portal_continue'] not in t
    assert page.evaluate("billBuyUrl('plan')") == ''
    page.evaluate("S.bill.agree = true; billBuy('plan')"); page.wait_for_timeout(200)
    assert not actions(page, 'billingConsent') and page.evaluate('BILLING_LINKS.plan') not in page.locator('#app').inner_html()
    # a client whose trial is used, and one with no card trial, still get the plan link
    page.evaluate("b => { window.__b = b; load(); go('billing'); }", LOCKED); page.wait_for_timeout(500)
    assert page.locator('[data-billbuy="plan"]').inner_text().strip() == R['portal_continue']
    no_post(page)


def test_back_from_the_trial_checkout_never_offers_a_second_one(open_page):
    page = portal(open_page, CARD, 'home', extra='&paid=trial')
    page.evaluate("go('home')"); page.wait_for_timeout(300)
    waiting = 'Your free days are being set up. It can take up to 30 minutes to show here.'
    assert waiting in text(page) and R['portal_paid_banner'] not in text(page) and page.locator('[data-billbuy]').count() == 0
    page.evaluate("go('billing')"); page.wait_for_timeout(200)
    assert page.locator('[data-billbuy="plan"]').count() == 0 and waiting not in text(page), 'Plan & billing: the line alone, and no second checkout'
    page.evaluate("S.billPaid = null; load(); go('home')"); page.wait_for_timeout(500)  # a reload: the address no longer says paid=trial
    assert page.locator('[data-billbuy]').count() == 0 and waiting in text(page)
    page.evaluate('b => { window.__b = b; }', TRIALING)
    page.click('[data-pzcheck]'); page.wait_for_timeout(500)
    t = text(page)
    assert page.locator('.pz').count() == 0 and waiting not in t and page.evaluate('billState().page') == TRIALING['line']
    no_post(page)


# ---- 2. locked: the plan or the trial is over ----
def test_locked_uses_the_paused_screen_and_keeps_documents(open_page):
    page = portal(open_page, LOCKED)
    t = text(page)
    assert page.locator('.ptitle h1').inner_text() == R['portal_paused_title'] and t.count(LOCKED['line']) == 1
    assert R['portal_paused_what'] in t and R['portal_second_plan'] in t and not page.locator('[data-billbuy], #billAgree').count()
    page.click('.pz [data-go="docs"]'); page.wait_for_timeout(300)
    hrefs = page.evaluate("[...document.querySelectorAll('[data-doc=\"D-3\"] .acts a')].map(a => a.href)")
    assert any('pdf' in h for h in hrefs) and any('docx' in h for h in hrefs), hrefs
    page.evaluate("go('home')"); page.wait_for_timeout(200)
    page.click('.pz [data-go="billing"]'); page.wait_for_timeout(300)
    t = text(page)
    assert R['portal_pay_today'] in t and R['portal_second_today'] in t and R['portal_offer_terms_day'] not in t
    no_post(page)


def test_locked_and_hired_points_to_us_not_to_an_empty_screen(open_page):
    page = portal(open_page, dict(LOCKED, status='hired, canceled', hiredDate=-10))
    assert 'To start your search again, email hello@steadypathcareers.com.' in text(page)
    assert page.locator('.pz [data-go="billing"]').count() == 0
    no_post(page)


START = re.compile(r'you start|start again|start one|free', re.I)


@pytest.mark.parametrize('billing', [CARD, sent('checking', needsPlan=True)], ids=['not started', 'checking'])
def test_from_the_app_the_plan_line_never_says_how_to_start_one(open_page, billing):
    said = dict(billing, line=billing['line'] + ' If you left without paying, you can start again here. When you start one, your first days are free.')
    page = portal(open_page, said, 'billing', extra='&from=app')
    assert the_line(page) == billing['short'] and not START.search(text(page).replace('Free days', '')), text(page)
    page = portal(open_page, said, 'billing', extra='')
    assert the_line(page) == said['line']


@pytest.mark.parametrize('billing', [CARD, LOCKED], ids=['not started', 'ended'])
def test_card_client_from_the_app_sees_no_price_or_purchase(open_page, billing):
    from test_portal_pause import BUY_WORDS
    page = portal(open_page, billing, extra='&from=app')
    assert not BUY_WORDS.findall(text(page)), text(page)
    assert not page.locator('[data-billbuy], #billAgree, .pz [data-go="billing"]').count()
    page.evaluate("go('billing')"); page.wait_for_timeout(300)
    assert not page.locator('[data-billbuy], #billAgree').count() and '$' not in text(page) and the_line(page) == billing['line' if billing is LOCKED else 'short']
    no_post(page)


# ---- 3. the backend's line, word for word, and only the buttons it allows ----
def buttons(page):
    return {'cancel': page.locator('[data-billcancel]').count() > 0, 'buy': page.locator('[data-billbuy="plan"]').count() > 0, 'manage': page.locator('.bl-manage [data-billmanage]').count() > 0}


def beside(page):
    """the text of Plan & billing without what is not about this client's charges: the backend's line (each time it shows), the terms
    of a purchase (agree box, plan card, how it works), add-ons, and the button names"""
    return page.evaluate("""l => { const m = document.querySelector('#app main.bl').cloneNode(true);
        m.querySelectorAll('.bl-agreec, .bl-pass, .bl-how, .bl-adds, .bl-addnote, button').forEach(e => e.remove());
        return m.textContent.replace(/\\s+/g, ' ').split(l).join(' | '); }""", page.evaluate('S.data.billing.line'))


@pytest.mark.parametrize('hired', [False, True], ids=['', 'hired'])
@pytest.mark.parametrize('state', sorted(LINES))
def test_the_page_shows_the_backends_line_and_the_buttons_it_allows(open_page, state, hired):
    # the older keys say something else on purpose: nothing on the page may come from them
    b = sent(state, needsPlan=False, status='hired, cancel pending' if hired else 'past_due', hiredDate=-2 if hired else '', paidThrough=9, nextCharge=9, trialing=True)
    page = portal(open_page, b, 'billing')
    assert the_line(page) == b['line']
    assert buttons(page) == {'cancel': b['canCancel'], 'buy': b['canBuy'] and not hired, 'manage': b['canManage']}
    left = beside(page)
    assert not CHARGES.search(left), 'another sentence about charges beside the line: %s' % left
    assert not AMOUNT.search(text(page)) or b['canBuy'], 'a price beside a plan the client holds'
    page.evaluate("go('jobs')"); page.wait_for_timeout(200)
    assert page.locator('.hello .hl-r > span').inner_text().strip() == b['short'] and b['line'] not in page.locator('.hello').inner_text()
    no_post(page)


def test_the_line_is_escaped_and_no_button_shows_without_its_word(open_page):
    page = portal(open_page, sent('active', line='Your plan <img src=x onerror="window.__x=1"> & <b>more</b>', canCancel='yes', canManage=None, short=''), 'billing')
    assert the_line(page) == 'Your plan <img src=x onerror="window.__x=1"> & <b>more</b>'
    assert page.evaluate('window.__x') is None and buttons(page) == {'cancel': False, 'buy': False, 'manage': False}
    page.evaluate("go('jobs')"); page.wait_for_timeout(200)
    assert page.locator('.hello .hl-r img').count() == 0 and '<img' in page.locator('.hello').inner_text()


# ---- 4. I got hired and Cancel my plan: the answer's line at once, then a fresh me ----
def hire(page):
    page.click('[data-billhired="ask"]'); page.wait_for_timeout(150)
    ask = page.locator('#blHireQ').inner_text()
    page.click('[data-billhired="yes"]'); page.wait_for_timeout(400)
    return ask


def cancel(page):
    page.click('[data-billcancel="ask"]'); page.wait_for_timeout(150)
    assert page.evaluate('document.activeElement.id') == 'blCanQ' and page.locator('#blCanQ').inner_text() == R['portal_cancel_ask']
    page.click('[data-billcancel="yes"]'); page.wait_for_timeout(400)


@pytest.mark.parametrize('state', ['active', 'trialing', 'past_due'])
def test_hired_keeps_the_plan_and_shows_the_line_with_its_two_buttons(open_page, state):
    said = LINES[state][0] + ' Telling us you were hired did not cancel it.'
    page = portal(open_page, sent(state), 'billing')
    answer(page, {'hired': reply(state, said)})
    n = len(actions(page, 'me'))
    page.evaluate('b => { window.__b = b; }', sent(state, said, hiredDate=0))
    ask = hire(page)
    assert ask == R['portal_hired_confirm_new'] + ' ' + R['portal_hired_confirm_plan']
    assert the_line(page) == said
    assert page.locator('.bl-cheer').inner_text() == 'Congratulations on the new job. We are so glad for you. New job matches have stopped.'
    assert page.locator('[data-billmanage]').count() == 1 and page.locator('[data-billcancel="ask"]').inner_text() == R['portal_cancel_button']
    assert not CHARGES.search(beside(page)) and page.evaluate('__sent') == ['hired']
    assert len(actions(page, 'me')) == n + 1, 'one fresh me after the answer'


def test_cancel_has_its_own_confirm_step_and_can_be_kept(open_page):
    page = portal(open_page, ACTIVE, 'billing')
    assert page.locator('[data-billcancel="ask"]').inner_text() == R['portal_cancel_button_short']
    answer(page, {'billingCancel': reply('ending', stop='done')})
    page.click('[data-billcancel="ask"]'); page.wait_for_timeout(150)
    page.click('[data-billcancel="no"]'); page.wait_for_timeout(150)
    assert page.evaluate('__sent') == [] and page.locator('[data-billcancel="ask"]').count() == 1, 'Keep my plan canceled it'
    page.evaluate('b => { window.__b = b; }', sent('ending'))
    cancel(page)
    assert page.evaluate('__sent') == ['billingCancel'] and the_line(page) == LINES['ending'][0]
    assert page.locator('[data-billcancel]').count() == 0


UNKNOWN = {'ok': False, 'error': 'unknown action'}


@pytest.mark.parametrize('said,want', [(UNKNOWN, 'portal_cancel_failed'), ({'ok': False, 'error': 'busy'}, 'portal_cancel_failed'), ({'ok': False, 'error': 'expired'}, None), ('fail', 'portal_cancel_network')])
def test_a_cancel_that_failed_says_so_and_can_be_tried_again(open_page, said, want):
    page = portal(open_page, dict(ACTIVE, hiredDate=-1), 'billing')
    answer(page, {'billingCancel': said})
    cancel(page)
    warn = page.locator('.bl-confirm .warn').inner_text()
    assert (R[want] in warn) if want else ('expired' in warn and page.locator('.bl-confirm [data-reauth]').count() == 1), warn
    assert page.locator('[data-billcancel="yes"]').is_enabled() and the_line(page) == ACTIVE['line']


# cases in which the status word and the backend's line do not say the same: (me before, action, answer, me after). The page must
# say the backend's line and nothing else.
NOW = "Your plan is set to end and will not renew. Your last free or paid day was December 21, 2026."
LATE = ' Your last payment did not go through, and that one payment may still be tried again.'
TAKING = ' Your current month has just started, so its payment may still be taken.'
CHECK = LINES['checking'][0]
ROWS = {
    '1 cancel just after the trial ended': (sent('trialing', status='trialing'), 'billingCancel', reply('ending', NOW + TAKING, stop='done', endsOn='2027-01-21'), sent('ending', NOW + TAKING, status='trialing', trialing=True)),
    '2 failed payment, plan already canceled': (sent('ending', NOW + LATE, status='hired, past_due', hiredDate=-3), None, None, None),
    '3 hired before Stripe told us about a new trial': (sent('checking', status=''), 'hired', reply('checking'), sent('checking', status='hired', hiredDate=0)),
    '4 a returning client, status still canceled': (sent('checking', status='canceled', paidThrough=-9), 'hired', reply('checking'), sent('checking', status='hired, canceled', hiredDate=0, paidThrough=-9)),
    '5 canceled with the end already past': (sent('past_due', status='past_due', paidThrough=-2), 'billingCancel', reply('ending', NOW + LATE, stop='done', endsOn='2026-12-20'), sent('ending', NOW + LATE, status='unconfirmed', paidThrough=-2)),
    '6 canceled within hours of a renewal': (sent('active', status='active', paidThrough=30), 'billingCancel', reply('ending', 'Your plan ends on January 21, 2027 and will not renew.' + TAKING, stop='done'), sent('ending', 'Your plan ends on January 21, 2027 and will not renew.' + TAKING, status='canceling', paidThrough=30)),
    '7 locked while the plan is ending': (sent('ending', NOW + LATE, status='past_due', needsPlan=True), None, None, None),
}
FALSE = re.compile(r"your free trial ends on|is not canceled|no paid plan to stop|billing has stopped|won't be charged|does not renew|please update your card|stays active|plan is active|pick a plan", re.I)


@pytest.mark.parametrize('name', sorted(ROWS))
def test_rows_say_only_the_backends_line(open_page, name):
    before, action, said, after = ROWS[name]
    page = portal(open_page, before, 'billing')
    if action:
        answer(page, {action: said})
        (hire if action == 'hired' else cancel)(page)  # the answer's line first, the old me still behind it
        for _ in range(2):
            t = beside(page)
            assert the_line(page) == said['line'], name
            assert not CHARGES.search(t) and not FALSE.search(t), t
            assert page.locator('[data-billcancel="ask"]').count() == (1 if said['canCancel'] else 0)
            page.evaluate("b => { window.__b = b; S.lastMe = 0; refreshData(true); }", after); page.wait_for_timeout(400)  # and again with the fresh me
    page.evaluate("b => { window.__b = b; load(); }", after or before); page.wait_for_timeout(500)  # a later visit
    now = after or before
    assert the_line(page) == now['line']
    assert not FALSE.search(beside(page)) and page.locator('[data-billcancel], [data-billbuy="plan"]').count() == 0
    if now['needsPlan']:  # row 7: locked, with nothing to buy: no button that leads nowhere
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        t = text(page)
        assert page.locator('.ptitle h1').inner_text() == R['portal_paused_app_title'] and now['line'] in t and not FALSE.search(t.replace(now['line'], '')), t
        assert page.locator('.pz [data-go="billing"]').inner_text() == 'Plan & billing' and page.locator('.pz [data-go="docs"]').count() == 1


# the same seven with an older backend (no new field in me or in the answer): the sentences and buttons of before, nothing new
OLD_ROWS = {
    '1': ({'status': 'trialing', 'paidThrough': '2099-01-21'}, None, 'Your plan is active.'),
    '2': ({'status': 'hired, past_due', 'hiredDate': -3}, None, 'You told us you were hired. Congratulations. We are stopping your billing, and no more charges will be made.'),
    '3': ({'status': ''}, {'ok': True, 'billingStop': 'none'}, 'You told us you were hired. Congratulations.'),
    '4': ({'status': 'canceled', 'paidThrough': '2026-12-01'}, {'ok': True, 'billingStop': 'done'}, 'Billing stopped: you told us you were hired. Congratulations.'),
    '5': ({'status': 'past_due', 'paidThrough': '2026-12-20'}, {'ok': True, 'billingStop': 'manual'}, 'You told us you were hired. Congratulations. We are stopping your billing, and no more charges will be made.'),
    '6': ({'status': 'active', 'paidThrough': '2099-01-21'}, {'ok': True, 'billingStop': 'working'}, 'You told us you were hired. Congratulations. We are stopping your billing, and no more charges will be made.'),
    '7': ({'status': 'past_due'}, None, 'Your last payment did not go through. Please update your card in Manage billing.'),
}


@pytest.mark.parametrize('name', sorted(OLD_ROWS))
def test_rows_with_an_older_backend_are_as_before(open_page, name):
    b, said, want = OLD_ROWS[name]
    page = portal(open_page, b, 'billing', drop=NEW_FIELDS)
    if said:
        answer(page, {'hired': said})
        assert hire(page) == 'Congratulations. ' + R['portal_hired_confirm']
    assert page.locator('.bl-status').inner_text().strip() == want
    assert page.locator('[data-billcancel], [data-billmanage]').count() == 0 and page.locator('a.bl-link[target="_blank"]').count() == 1
    assert R['portal_hired_step'] in text(page) and R['portal_hired_step_new'] not in text(page)


# ---- 5. Manage billing ----
def test_manage_billing_opens_the_clients_own_page_in_this_tab(open_page):
    page = portal(open_page, ACTIVE, 'billing')
    stripe_stub(page)
    opened = []
    page.context.on('page', lambda p: opened.append(p))
    answer(page, {'billingPortal': {'ok': True, 'url': 'https://billing.stripe.com/p/session/EXAMPLE'}})
    page.evaluate('S.demo = false')
    page.click('a[data-billmanage]')
    page.wait_for_url('https://billing.stripe.com/p/session/EXAMPLE', timeout=5000)
    assert not opened, 'a new window, which a browser may block'


BAD_PORTAL = [{'ok': True, 'url': u} for u in ('https://billing.stripe.com.example.com/x', 'http://billing.stripe.com/x', 'https://example.com/https://billing.stripe.com/',
                                                'javascript:alert(1)', '', None)] + [{'ok': False, 'error': e} for e in ('unknown action', 'no customer', 'not available', 'limit')] + ['fail', None]


@pytest.mark.parametrize('i', range(len(BAD_PORTAL)))
def test_manage_billing_falls_back_to_the_stripe_sign_in_page(open_page, i):
    page = portal(open_page, ACTIVE, 'billing')
    answer(page, {'billingPortal': BAD_PORTAL[i]})
    page.evaluate('S.demo = false')
    page.click('a[data-billmanage]'); page.wait_for_timeout(300)
    assert '/portal/' in page.url and R['portal_manage_failed'] in page.locator('#blMgErr').inner_text()
    a = page.locator('.bl-manage a.bl-link')
    assert a.count() == 1 and a.get_attribute('href').startswith(page.evaluate('BILLING_LINKS.portal')) and a.get_attribute('target') == '_blank'
    assert a.get_attribute('data-billmanage') is None, 'the fallback link asks the backend again'


def test_manage_billing_with_an_ended_sign_in_or_a_client_who_left(open_page):
    page = portal(open_page, ACTIVE, 'billing')
    answer(page, {'billingPortal': {'ok': False, 'error': 'expired'}})
    page.click('a[data-billmanage]'); page.wait_for_timeout(300)
    assert page.locator('#blMgErr [data-reauth]').count() == 1
    page = portal(open_page, ACTIVE, 'billing')
    page.evaluate("""() => { S.demo = false; window.post = function () { return new Promise(function (ok) { setTimeout(function () { ok({ ok: true, url: 'https://billing.stripe.com/x' }); }, 400); }); }; }""")
    page.click('a[data-billmanage]'); page.evaluate("S.view = 'more'; render()"); page.wait_for_timeout(800)
    assert '/portal/' in page.url, 'the client was pulled away from another screen'


# ---- back from Manage billing: what was changed on Stripe's page is asked for, the old line is not shown ----
def show_again(page, hide=True):
    page.evaluate("h => { if (h) { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }"
                  " Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange')); }", hide)


def leave_by_manage(page, how):
    """how the client goes to Stripe: in this tab (the page is then loaded again, or restored by Back) or, after a failed answer, the
    sign-in link in a new tab"""
    page.evaluate('() => { S.demo = false; }')
    if how == 'new tab':
        page.click('a[data-billmanage]'); page.wait_for_timeout(300)
        page.evaluate("document.addEventListener('click', e => e.preventDefault())")  # seen by the page, not opened
        page.click('.bl-manage a.bl-link[target="_blank"]')
    else:
        page.route('https://billing.stripe.com/**', lambda r: r.fulfill(status=204))  # leaving is what counts: with no content the page stays, for the test
        page.click('a[data-billmanage]')
    page.wait_for_timeout(300)
    # the demo has its own keys on the device: the mark made outside it is moved there
    page.evaluate("() => { const k = r44Key() + '_left', v = localStorage.getItem(k); localStorage.removeItem(k); S.demo = true; if (v) lsSet(k, v); __sent.length = 0; }")


def come_back(page, how):
    if how == 'loaded again':
        page.evaluate("() => { S.bill = billFresh(); load(); }")
    elif how == 'back button':
        page.evaluate("() => window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
    else:
        show_again(page)


OPENED = {'ok': True, 'url': 'https://billing.stripe.com/p/session/EXAMPLE'}


def told(billing, checking=False):
    """the backend's answer to planCheck after Manage billing: the whole new me.billing"""
    return {'ok': True, 'checking': checking, 'until': '2099-01-01T00:00:00Z', 'billing': billing}


AFTER_BILLING, AFTER_CHECKOUT = {'action': 'planCheck', 't': 'demo', 'after': 'billing'}, {'action': 'planCheck', 't': 'demo'}
ENDING = sent('ending', cardTrial=True)


@pytest.mark.parametrize('how', ['loaded again', 'back button', 'new tab'])
def test_back_from_manage_billing_asks_once_and_shows_the_answer(open_page, how):
    page = portal(open_page, TRIALING, 'billing')
    answer(page, {'billingPortal': {'ok': False, 'error': 'no customer'} if how == 'new tab' else OPENED, 'planCheck': told(ENDING)})
    leave_by_manage(page, how)
    page.evaluate('() => { __body.length = 0; }')
    n = len(actions(page, 'me'))
    come_back(page, how); page.wait_for_timeout(600)
    assert page.evaluate('__body') == [AFTER_BILLING], page.evaluate('__body')
    assert len(actions(page, 'me')) - n == (1 if how == 'loaded again' else 0), 'the answer holds the new billing: no me beside the page load'
    assert the_line(page) == ENDING['line'] and TRIALING['line'] not in text(page)
    assert page.locator('[data-billcancel], [data-pzcheck]').count() == 0
    show_again(page); page.wait_for_timeout(300)
    assert len(page.evaluate('__body')) == 1, 'a later return of the tab asked again'


@pytest.mark.parametrize('after', ['billing', 'checkout'])
def test_no_older_line_shows_until_the_check_answers(open_page, after):
    page = portal(open_page, TRIALING, 'billing')
    page.evaluate("""() => { window.__sent = []; var o = window.post; window.post = function (b) { if (b.action !== 'planCheck') return o(b);
        window.__sent.push(JSON.parse(JSON.stringify(b))); return new Promise(function (ok) { window.__say = ok; }); }; }""")
    if after == 'billing':
        page.evaluate('() => { billLeave(); }'); show_again(page)
    else:
        page.evaluate("() => { S.billPaid = 'plan'; S.planAsked = false; load(); }")
    page.wait_for_timeout(500)
    assert page.evaluate('__sent') == [AFTER_BILLING if after == 'billing' else AFTER_CHECKOUT], page.evaluate('__sent')
    for v in ('billing', 'jobs', 'billing'):
        page.evaluate('v => go(v)', v); page.wait_for_timeout(150)
        t = text(page)
        assert R['portal_check_ask'] in t and TRIALING['line'] not in t and TRIALING['short'] not in t, '%s: %s' % (v, t)
    assert page.locator('[data-billcancel], [data-billbuy="plan"], [data-pzcheck]').count() == 0
    page.evaluate('b => { window.__b = b; }', ENDING)
    page.evaluate('r => __say(r)', told(ENDING) if after == 'billing' else {'ok': True, 'checking': False, 'until': '2099-01-01T00:00:00Z'})
    page.wait_for_timeout(500)
    assert the_line(page) == ENDING['line'] and R['portal_check_ask'] not in text(page)


def test_an_answer_that_is_still_checking_is_shown_and_nothing_polls(open_page):
    page = open_page(None, width=390)
    page.clock.install()
    page.goto(page.base + '/portal/?demo=1&v=billing', wait_until='load'); page.clock.run_for(1500)
    page.evaluate(SET_JS, [ACTIVE, [], TRIAL_LINK]); page.clock.run_for(800)
    checking = sent('checking', canCancel=True, needsPlan=False)  # over the limit, or Stripe did not answer: the cancel button stays
    answer(page, {'planCheck': told(checking, True)})
    page.evaluate('() => { billLeave(); }'); show_again(page); page.clock.run_for(800)
    n = len(actions(page, 'me'))
    assert the_line(page) == CHECK and page.locator('[data-billcancel="ask"]').count() == 1
    page.clock.run_for(75000)
    assert len(actions(page, 'me')) == n and page.evaluate('__body') == [AFTER_BILLING], 'polled on a timer'
    page.evaluate('b => { window.__b = b; }', ENDING); show_again(page); page.clock.run_for(800)  # the next return reads a me, as always
    assert len(actions(page, 'me')) == n + 1 and page.evaluate('__sent') == ['planCheck'] and the_line(page) == ENDING['line']


def test_a_locked_client_whose_plan_is_on_again_gets_their_list_back(open_page):
    page = portal(open_page, LOCKED, 'billing')
    page.evaluate("() => { S.data.pause = { reason: 'plan_ended' }; }")
    answer(page, {'planCheck': told(ACTIVE)})
    page.evaluate('b => { window.__b = b; }', ACTIVE)
    n = len(actions(page, 'me'))
    page.evaluate('() => { billLeave(); }'); show_again(page); page.wait_for_timeout(600)
    assert len(actions(page, 'me')) == n + 1 and not page.evaluate('paused()')
    page.evaluate("go('jobs')"); page.wait_for_timeout(200)
    assert page.locator('[data-jc]').count() > 0


def test_a_plan_turned_back_on_at_stripe_is_not_said_to_end(open_page):
    """a plan set to end and then turned back on at Stripe: the new line and its cancel button show"""
    page = portal(open_page, sent('ending', hiredDate=-1), 'billing')
    assert page.locator('[data-billcancel]').count() == 0
    answer(page, {'planCheck': told(sent('active', hiredDate='2026-12-20'))})
    page.evaluate('() => { billLeave(); }'); show_again(page); page.wait_for_timeout(500)
    assert page.evaluate('__body') == [AFTER_BILLING]
    assert the_line(page) == ACTIVE['line']
    assert page.locator('[data-billcancel="ask"]').count() == 1 and 'will not renew' not in text(page)
    page.evaluate("go('jobs')"); page.wait_for_timeout(200)
    assert ACTIVE['short'] in page.locator('.hello').inner_text() and ENDING['short'] not in text(page)


@pytest.mark.parametrize('item', ['linkedin', 'salary', 'call'])
@pytest.mark.parametrize('old', [False, True], ids=['', 'older backend'])
def test_an_add_on_is_not_said_to_show_here(open_page, item, old):
    """bought add-ons are in no field of me, so the portal never lists them"""
    b, drop = ({'status': 'active'}, NEW_FIELDS) if old else (ACTIVE, [])
    page = portal(open_page, b, 'billing', drop=drop, extra='&paid=' + item)
    t = text(page)
    assert R['portal_addon_banner'] in t and 'shows here' not in t and 'to show here' not in t and R['portal_paid_banner'] not in t, t
    assert page.locator('[data-pzcheck]').count() == 0 and not actions(page, 'planCheck')
    page = portal(open_page, b if old else LOCKED, 'home', drop=drop, extra='&paid=' + item)
    if not old:
        t = text(page)
        assert R['portal_addon_banner'] in t and page.locator('[data-pzcheck]').count() == 0 and 'show here' not in t


def test_a_real_visit_to_stripe_and_back_asks_once_and_a_reload_does_not(open_page):
    page = portal(open_page, ACTIVE, 'billing')
    stripe_stub(page)
    answer(page, {'billingPortal': OPENED})
    page.evaluate('() => { S.demo = false; }')
    page.evaluate("() => { billLeave = (o => function () { S.demo = true; o(); })(billLeave); }")  # the demo keeps its own store on the device
    page.click('a[data-billmanage]'); page.wait_for_url(OPENED['url'], timeout=5000)
    for want in (1, 0):  # Stripe's return address, then a reload
        page.goto(page.base + '/portal/?demo=1&v=billing', wait_until='load'); page.wait_for_timeout(1000)
        assert len(actions(page, 'planCheck')) == want


@pytest.mark.parametrize('reply', [{'ok': False, 'error': 'server error'}, {'ok': True, 'checking': False}, UNKNOWN, 'fail'])
def test_back_from_manage_billing_without_a_check(open_page, reply):
    page = portal(open_page, ACTIVE, 'billing')
    answer(page, {'planCheck': reply})
    n = len(actions(page, 'me'))
    page.evaluate('() => { billLeave(); }'); show_again(page); page.wait_for_timeout(600)
    assert len(actions(page, 'me')) == n + 1 and page.evaluate('__sent') == ['planCheck']
    t = text(page)
    assert R['portal_check_ask'] not in t and R['portal_back_later'] in t and the_line(page) == ACTIVE['line']
    page.click('[data-pzcheck]'); page.wait_for_timeout(500)
    assert page.evaluate('__body') == [AFTER_BILLING, AFTER_BILLING] and R['portal_back_later'] in text(page)


def test_back_from_manage_billing_with_an_older_backend_reads_a_fresh_me(open_page):
    page = portal(open_page, {'status': 'active', 'paidThrough': '2099-01-31'}, 'billing', drop=NEW_FIELDS)
    answer(page, {'planCheck': UNKNOWN})
    page.evaluate("document.addEventListener('click', e => e.preventDefault())")
    n = len(actions(page, 'me'))
    page.click('.bl-manage a.bl-link'); page.wait_for_timeout(100)
    page.evaluate("b => { window.__b = b; }", {'status': 'canceling', 'paidThrough': '2099-01-31'})
    show_again(page); page.wait_for_timeout(600)
    assert len(actions(page, 'me')) == n + 1, 'no fresh me, although the last one was read moments ago'
    t = text(page)
    assert page.locator('.bl-status').inner_text().strip().startswith('Your plan ends on ') and page.evaluate('__body') == [AFTER_BILLING] and R['portal_check_ask'] not in t and R['portal_back_later'] not in t
    assert page.locator('[data-pzcheck]').count() == 0


def test_a_tab_that_returns_without_a_visit_asks_for_no_check(open_page):
    page = portal(open_page, ACTIVE, 'billing')
    answer(page, {'planCheck': {'ok': True, 'checking': True}})
    page.evaluate('() => { S.lastMe = 0; }'); show_again(page); page.wait_for_timeout(500)
    assert page.evaluate('__sent') == [] and the_line(page) == ACTIVE['line']


# ---- no sentence points to a button that is not on the page ----
REFUND = 'You may cancel within 3 business days of your first payment and get a full refund.'


@pytest.mark.parametrize('manage', [True, False])
@pytest.mark.parametrize('state', sorted(LINES))
def test_no_sentence_points_to_a_button_that_is_not_there(open_page, state, manage):
    page = portal(open_page, sent(state, line='<LINE>', canManage=manage, canCancel=False, needsPlan=state in ('none', 'ended')), 'billing')
    t = text(page)
    assert t.count(REFUND) == 1, 'the refund right is missing or was changed'
    assert (page.locator('.bl-manage [data-billmanage]').count() > 0) == manage
    if manage:
        assert REFUND + ' To cancel, use Manage billing below or email hello@steadypathcareers.com.' in t
    else:
        assert 'Manage billing' not in t and REFUND + ' To cancel, email hello@steadypathcareers.com.' in t, t
    assert 'separate button' not in t and ('Enter it on the next page' in t) == (page.locator('[data-billbuy="plan"]').count() == 1 and pricing.founding_open(pricing.load_config(ROOT)))
    page.evaluate("go('delete')"); page.wait_for_timeout(200)
    d = page.locator('.del-plan')
    if d.count():
        assert ('To cancel, use Plan & billing.' in d.first.inner_text()) == manage and ('To cancel, email hello@' in d.first.inner_text()) == (not manage)
    page.evaluate("go('home')"); page.wait_for_timeout(200)
    assert 'Manage billing' not in text(page), 'the home or locked screen has no such link'


# ---- 6. an older backend: Manage billing falls back, nothing asks for a card ----
def test_old_backend_has_no_card_trial_and_the_manage_link_of_before(open_page):
    page = portal(open_page, {'status': 'active', 'paidThrough': '2099-01-31'}, 'billing', drop=NEW_FIELDS)
    assert page.evaluate('[billSent(), billCard(), billTrialOffer(), paused()]') == [False, False, False, False]
    a = page.locator('.bl-manage a.bl-link')
    assert a.get_attribute('href').startswith(page.evaluate('BILLING_LINKS.portal')) and a.get_attribute('target') == '_blank'
    assert a.get_attribute('data-billmanage') is None, 'it asks a backend that has no billing page'
    page.evaluate("document.addEventListener('click', e => e.preventDefault())")  # the click is seen by the page, the new tab is not opened
    a.click(); page.wait_for_timeout(300)
    assert not actions(page, 'billingPortal') and R['portal_manage_failed'] not in text(page)


def test_old_backend_locked_and_hired_is_as_before(open_page):
    page = portal(open_page, {'status': 'hired, canceled', 'hiredDate': -40}, 'home', drop=NEW_FIELDS)
    page.evaluate("S.data.pause = { reason: 'trial_ended', since: '2026-12-01', trialEnds: '2026-11-30' }; render()"); page.wait_for_timeout(200)
    assert page.locator('.pz [data-go="billing"]').inner_text() == 'Pick a plan' and 'To start your search again' not in text(page)


# ---- the payment check after checkout (planCheck): asked once, no timer, true for an older backend ----
WHERE = {'plan_needed': dict(CARD), 'plan_ended': dict(LOCKED), 'trial_ended': {}}  # trial_ended: an older backend's shape


def from_checkout(open_page, reason, replies, paid, **pause):
    page = open_page(None, width=390)
    page.clock.install()
    page.goto(page.base + '/portal/?demo=1&v=home&paid=' + paid, wait_until='load'); page.clock.run_for(1500)
    page.evaluate('() => { S.planAsked = false; S.planTill = 0; }')
    answer(page, replies)
    page.evaluate(SET_JS.replace('    return d;\n', "    if (window.__pause) { d.pause = JSON.parse(JSON.stringify(window.__pause)); d.jobs = []; d.apps = []; }\n    return d;\n").replace('  load();\n', ''),
                  [WHERE[reason], [], TRIAL_LINK])
    page.me0 = len(actions(page, 'me'))
    page.evaluate("p => { window.__pause = p; load(); go('home'); }", dict({'reason': reason, 'since': '2026-12-20', 'trialEnds': '2026-12-19' if reason == 'trial_ended' else ''}, **pause))
    page.clock.run_for(1500)
    return page


@pytest.mark.parametrize('reason,paid', [('plan_needed', 'trial'), ('plan_ended', 'plan'), ('trial_ended', 'plan')])
def test_back_from_checkout_asks_for_a_payment_check_once_and_never_on_a_timer(open_page, reason, paid):
    page = from_checkout(open_page, reason, {'planCheck': {'ok': True, 'checking': True}}, paid)
    assert page.evaluate('__body') == [AFTER_CHECKOUT], page.evaluate('__body')
    assert R['portal_check_now'] in text(page) and page.locator('[data-pzcheck]').count() == 1
    n = len(actions(page, 'me'))
    assert n - page.me0 == 2, 'the page load and one fresh me after the check was asked for, no more: %d' % (n - page.me0)
    page.clock.run_for(75000)
    assert page.evaluate('__sent') == ['planCheck'] and len(actions(page, 'me')) == n, 'polled on a timer'
    page.click('[data-pzcheck]'); page.clock.run_for(800)  # the check is still under way: only the me is read again
    assert page.evaluate('__sent') == ['planCheck'] and len(actions(page, 'me')) == n + 1
    assert 'free days ended' not in text(page) or reason == 'trial_ended'
    # the backend says that check is over and found nothing: say so, and Check again asks for a new one
    page.evaluate("() => { delete window.__pause.checking; window.__pause.paymentNotFound = true; S.lastMe = 0; refreshData(true); }"); page.clock.run_for(800)
    assert R['portal_check_none'] in text(page) and R['portal_check_now'] not in text(page) and page.locator('[data-billbuy]').count() == 0
    page.click('[data-pzcheck]'); page.clock.run_for(800)
    assert page.evaluate('__sent') == ['planCheck', 'planCheck']


def test_back_from_checkout_during_the_free_days_asks_too_and_sells_nothing_twice(open_page):
    """a client who is not locked paid; the line may still say there is no plan until Stripe is read"""
    line = "You do not have a paid plan, and nothing is charged unless you choose one. If you just paid on Stripe's page, it can take a few minutes to show here."
    none, active = sent('none', line, cardTrial=False, needsPlan=False), dict(ACTIVE, cardTrial=False)
    page = open_page(None, width=390)
    page.goto(page.base + '/portal/?demo=1&v=billing&paid=plan', wait_until='load'); page.wait_for_timeout(700)
    page.evaluate('() => { S.planAsked = false; }')
    answer(page, {'planCheck': {'ok': True, 'checking': True}})
    page.evaluate(SET_JS, [none, [], TRIAL_LINK]); page.wait_for_timeout(600)
    t = text(page)
    assert page.evaluate('__sent') == ['planCheck'] and R['portal_back_banner'] in t and R['portal_paid_banner'] not in t, t
    assert the_line(page) == line and page.locator('[data-billbuy="plan"]').count() == 0
    page.evaluate("b => { window.__b = b; S.lastMe = 0; refreshData(true); }", sent('checking', cardTrial=False)); page.wait_for_timeout(400)
    assert the_line(page) == CHECK
    page.evaluate("b => { window.__b = b; S.lastMe = 0; refreshData(true); }", active); page.wait_for_timeout(400)
    assert the_line(page) == ACTIVE['line'] and page.evaluate('__sent') == ['planCheck'] and not CHARGES.search(beside(page))
    # Continue is back for a client who was not at a checkout
    page = portal(open_page, none, 'billing')
    assert page.locator('[data-billbuy="plan"]').count() == 1 and not page.evaluate("S.demoLog.some(x => x.action === 'planCheck')")


@pytest.mark.parametrize('reply', [{'ok': False, 'error': 'unknown action'}, {'ok': False, 'error': 'limit'}, 'fail'])
def test_without_a_payment_check_the_thirty_minutes_line_stands(open_page, reply):
    page = from_checkout(open_page, 'trial_ended', {'planCheck': reply}, 'plan')
    assert R['portal_paid_banner'] in text(page) and R['portal_check_now'] not in text(page)


def test_a_check_already_under_way_shows_after_a_reload_and_sells_no_second_trial(open_page):
    page = from_checkout(open_page, 'plan_needed', {}, 'linkedin', checking=True)
    assert R['portal_check_now'] in text(page) and page.locator('[data-billbuy]').count() == 0


@pytest.mark.parametrize('used', [False, True])
def test_while_the_backend_checks_its_line_stands_alone(open_page, used):
    page = portal(open_page, sent('checking', needsPlan=True, trialUsed=used), 'home')
    t = text(page)
    assert t.count(CHECK) == 1 and page.locator('[data-pzcheck]').count() == 1 and not page.locator('[data-billbuy], #billAgree').count(), t
    assert R['portal_paid_banner'] not in t and R['portal_check_now'] not in t and R['portal_paused_what'] not in t


# ---- 7. a client without a card trial: no words about a card ----
def test_client_without_card_trial_sees_no_card_words(open_page):
    old = portal(open_page, {}, 'billing', drop=NEW_FIELDS)
    line = 'Your free days run until December 26, 2026. You do not have a paid plan, and nothing is charged unless you choose one.'
    new = portal(open_page, sent('none', line, short='4 days left in your free trial', cardTrial=False, needsPlan=False, canManage=True), 'billing')
    for page in (old, new):
        b = text(page)
        for s in [R['portal_how_free'], R['portal_how_plan'], R['portal_continue'], R['portal_pay_today'], 'free days left. Starting your plan now ends them, and your first charge is today.']:
            assert s in b, s
        for s in [R['start_button'], R['portal_card_how'], R['portal_offer_terms_day'], R['portal_second_today'], R['portal_offer_off']]:
            assert s not in b, s
    # every other screen is the same with both backends
    for v in ('home', 'jobs', 'docs', 'iv', 'more', 'delete', 'feedback'):
        got = []
        for page in (old, new):
            page.evaluate('v => go(v)', v); page.wait_for_timeout(200)
            got.append(text(page))
        assert got[0] == got[1], v
    no_post(old); no_post(new)


# ---- 8. a founding member (or anyone with a plan) is never shown an amount for it ----
@pytest.mark.parametrize('state', ['active', 'trialing', 'past_due', 'ending', 'checking', 'attention'])
def test_a_plan_holder_is_never_shown_a_plan_price(open_page, state):
    for card in (True, False):
        page = portal(open_page, sent(state, cardTrial=card), 'billing')
        for v in ('billing', 'home', 'jobs', 'more', 'delete'):
            page.evaluate('v => go(v)', v); page.wait_for_timeout(120)
            hit = AMOUNT.findall(page.locator('#app').inner_text() + ' ' + ' '.join(page.locator('#app .sr').all_text_contents()))
            assert not hit, '%s, %s: %s' % (state, v, hit)
        no_post(page)


def test_the_delete_screen_repeats_the_line_and_says_a_request_cancels_nothing(open_page):
    page = portal(open_page, ACTIVE, 'delete')
    assert ACTIVE['line'] + ' ' + R['portal_delete_not_cancel'] in text(page)
    page = portal(open_page, LOCKED, 'delete')
    assert R['portal_delete_not_cancel'] not in text(page)


# ---- 8. a checkout that was left without paying: nothing was started, and nothing says so ----
@pytest.mark.parametrize('store', ['', 'finished'])
def test_only_a_finished_checkout_says_the_free_days_are_being_set_up(open_page, store):
    page = portal(open_page, sent('checking', needsPlan=True, trialUsed=False), 'home')
    if store:
        page.evaluate("() => { billMark('trial', Date.now()); render(); }")
    t = text(page)
    assert page.locator('.ptitle h1').inner_text() == R['portal_offer_wait' if store else 'portal_offer_checking']
    assert (R['portal_offer_wait'] in t) == bool(store) and CHECK in t and R['portal_offer_wait_list'] in t
    assert page.locator('[data-billbuy]').count() == 0 and page.locator('[data-pzcheck]').count() == 1
    no_post(page)


def test_a_check_that_found_nothing_does_not_say_the_free_days_are_on_their_way(open_page):
    page = from_checkout(open_page, 'plan_needed', {'planCheck': {'ok': True, 'checking': False}}, 'trial', paymentNotFound=True)
    t = text(page)
    assert R['portal_check_none'] in t and R['portal_offer_wait'] not in t, t


# ---- 9. the free trial is offered in words only to a client who is due one ----
def test_a_client_who_used_the_trial_is_not_offered_it_again(open_page):
    page = portal(open_page, LOCKED, 'billing')
    t = text(page)
    assert R['portal_second_today'] in t and R['portal_card_used'] in t and R['portal_card_how'] not in t and R['portal_offer_first'] not in t, t
    page = portal(open_page, CARD, 'billing')
    assert R['portal_card_how'] in text(page) and R['portal_card_used'] not in text(page)


# ---- 10. a client where the plan is not sold: nothing to start, no price ----
@pytest.mark.parametrize('app', [False, True], ids=['', 'from the app'])
def test_where_no_plan_is_sold_nothing_is_offered(open_page, app):
    page = portal(open_page, sent('none', 'You do not have a plan.', canBuy=False, open=False), 'home', extra='&from=app' if app else '')
    for v in ('home', 'billing'):
        page.evaluate('v => go(v)', v); page.wait_for_timeout(250)
        t = text(page)
        assert '$' not in t and not re.search(r'\bfree\b|start your|help you start', t.replace(R['portal_not_sold'], ''), re.I), t
        assert (R['portal_not_sold'] in t) != app and page.locator('[data-billbuy], #billAgree, .bl-how, .bl-price').count() == 0
        assert v == 'billing' or page.locator('.ptitle h1').inner_text() == 'Your search has not started yet'
    no_post(page)


def test_a_client_whose_plan_ended_where_none_is_sold_sees_no_price(open_page):
    page = portal(open_page, dict(LOCKED, canBuy=False, open=False), 'billing')
    assert the_line(page) == LOCKED['line'] and '$' not in text(page) and page.locator('[data-billbuy], .bl-how, .bl-price').count() == 0


# ---- 11. smaller ones ----
def test_the_back_from_payment_banner_goes_when_the_plan_shows(open_page):
    page = portal(open_page, sent('checking', needsPlan=True, trialUsed=False), 'billing', extra='&paid=trial')
    assert R['portal_back_banner'] in text(page)
    for b in (TRIALING, ACTIVE):
        page.evaluate("b => { window.__b = b; S.lastMe = 0; refreshData(true); }", b); page.wait_for_timeout(400)
        assert the_line(page) == b['line'] and R['portal_back_banner'] not in text(page)


@pytest.mark.parametrize('mark', ['left', 'trial'])
def test_a_second_tab_that_saves_does_not_forget_the_visit_to_stripe(open_page, mark):
    page = portal(open_page, ACTIVE if mark == 'left' else CARD, 'billing')
    page.evaluate('() => { r44Store(); }')  # this tab has read its store before the other one leaves
    keys = page.evaluate("""m => { const other = JSON.parse(JSON.stringify(r44Store())); if (m === 'left') billLeave(); else billMark('trial', Date.now());
        localStorage.setItem(lsKey(r44Key()), JSON.stringify(other)); S.r44Mem = null; return Object.keys(localStorage).filter(k => /_(left|trial)$/.test(k)); }""", mark)
    assert len(keys) == 1
    answer(page, {'planCheck': told(ENDING)})
    if mark == 'left':
        show_again(page); page.wait_for_timeout(400)
        assert page.evaluate('__body') == [AFTER_BILLING] and the_line(page) == ENDING['line']
    else:
        page.evaluate('() => render()')
        assert page.locator('[data-billbuy="plan"]').count() == 0, 'a second checkout is offered'
    page.evaluate("() => { billMark('left', 5); r44Wipe(); }")
    assert page.evaluate("Object.keys(localStorage).filter(k => /_(left|trial)$/.test(k))") == [], 'left on the device after sign out'


@pytest.mark.parametrize('state', sorted(LINES))
def test_delete_my_account_never_says_cancel_here(open_page, state):
    page = portal(open_page, sent(state, line=LINES[state][0] + ' To stop them all, cancel here.' if state in ('attention', 'checking') else None, needsPlan=False), 'delete')
    t = text(page)
    assert 'cancel here' not in t and page.locator('.del-acts [data-go="more"]').inner_text() == 'Go back'
    n = page.locator('.del-plan')
    assert n.count() == (0 if state in ('none', 'ended') else 1)
    if n.count():
        assert R['portal_delete_not_cancel'] in n.inner_text() and (LINES[state][0] in t) == (state not in ('attention', 'checking'))


@pytest.mark.parametrize('action,ask,yes,err', [('billingCancel', '[data-billcancel="ask"]', '[data-billcancel="yes"]', 'blCanErr'), ('hired', '[data-billhired="ask"]', '[data-billhired="yes"]', 'blHireErr')])
@pytest.mark.parametrize('said', [UNKNOWN, 'fail'], ids=['refused', 'no connection'])
def test_after_a_failed_answer_the_error_has_the_focus(open_page, action, ask, yes, err, said):
    page = portal(open_page, ACTIVE, 'billing')
    answer(page, {action: said})
    page.click(ask); page.wait_for_timeout(150); page.click(yes); page.wait_for_timeout(400)
    assert page.evaluate('document.activeElement.id') == err


def test_a_locked_client_whose_plan_is_ending_asks_once_when_the_page_opens(open_page):
    page = portal(open_page, sent('ending', NOW + LATE, needsPlan=True), 'home')
    assert [x for x in page.evaluate('S.demoLog.map(x => x.action)') if x == 'planCheck'] == ['planCheck'] and page.evaluate("S.demoLog.find(x => x.action === 'planCheck').after") == 'billing'
    assert NOW in text(page), 'the line stands while it asks'
    page.evaluate("go('billing')"); page.evaluate("go('home')"); page.evaluate("() => load()"); page.wait_for_timeout(500)
    assert len(actions(page, 'planCheck')) == 1, 'asked again in the same visit'
    page = portal(open_page, ACTIVE, 'home')
    answer(page, {'planCheck': told(dict(ACTIVE, needsPlan=False))})
    page.evaluate("b => { window.__b = b; S.planAsked = false; load(); }", sent('ending', NOW + LATE, needsPlan=True)); page.evaluate('b => { window.__b = b; }', ACTIVE); page.wait_for_timeout(700)
    assert page.evaluate('__body') == [AFTER_BILLING] and not page.evaluate('paused()'), 'the job list did not open'


@pytest.mark.parametrize('billing', [sent('ending', needsPlan=False), LOCKED, CARD, sent('checking', needsPlan=True)], ids=['ending, not locked', 'ended', 'none', 'checking'])
def test_no_other_client_asks_when_the_page_opens(open_page, billing):
    page = portal(open_page, billing, 'home')
    assert not actions(page, 'planCheck')


@pytest.mark.parametrize('width', [320, 390])
def test_the_help_address_fits_at_twice_the_text_size(open_page, width):
    page = portal(open_page, ACTIVE, 'billing', width=width)
    page.evaluate("() => { const all = [...document.querySelectorAll('footer.help, footer.help *')], px = all.map(e => parseFloat(getComputedStyle(e).fontSize)); all.forEach((e, i) => { e.style.fontSize = px[i] * 2 + 'px'; }); }")
    right = page.evaluate("Math.max(...[...document.querySelectorAll('footer.help a')].flatMap(e => [...e.getClientRects()].map(r => r.right)))")
    assert right <= width, 'the address ends at %d of %d px' % (right, width)


# ---- round 8 (Dec 23, 2026): left Stripe's page without paying (me.billing.recheck), a refused second start, no empty box ----
RECHECK = {'action': 'planCheck', 't': 'demo', 'after': 'checkout'}
WHOLE = dict(CARD, open=True)  # the whole me.billing of a client who may start
STARTS = '.pz-card [data-billbuy="plan"], main.bl [data-billbuy="plan"]'


def recheck_page(open_page, replies, billing, view='home'):
    """the page opens with this me, and the replies are in place before it does"""
    page = open_page(None, width=390)
    page.clock.install()
    page.goto(page.base + '/portal/?demo=1&v=' + view, wait_until='load'); page.clock.run_for(1500)
    answer(page, replies)
    page.me0 = len(actions(page, 'me'))
    page.evaluate(SET_JS, [billing, [], TRIAL_LINK]); page.clock.run_for(1500)
    return page


@pytest.mark.parametrize('view', ['home', 'billing'])
def test_left_the_checkout_unpaid_is_asked_once_and_the_start_button_comes_back(open_page, view):
    page = recheck_page(open_page, {'planCheck': told(WHOLE)}, sent('checking', recheck=True, needsPlan=True), view)
    assert page.evaluate('__body') == [RECHECK], page.evaluate('__body')
    assert page.locator(STARTS).count() == 1 and CHECK not in text(page), text(page)
    page.evaluate('b => { window.__b = b; }', CARD)
    page.clock.run_for(3600000)
    assert page.evaluate('__body') == [RECHECK], 'asked on a timer'


def test_an_answer_that_says_recheck_again_never_makes_a_loop(open_page):
    again = sent('checking', recheck=True, needsPlan=True)
    page = recheck_page(open_page, {'planCheck': told(again, True)}, again)
    page.clock.run_for(600000)
    assert page.evaluate('__body') == [RECHECK] and len(actions(page, 'me')) - page.me0 <= 2, 'it asks itself again and again'
    # the tab comes back later: a new me, which still says it, is asked for once more
    for _ in range(2):
        page.evaluate("() => { S.lastMe = 0; document.dispatchEvent(new Event('visibilitychange')); }"); page.clock.run_for(800)
    assert page.evaluate('__body') == [RECHECK, RECHECK]


def test_check_again_asks_the_same_question_after_a_lost_connection(open_page):
    page = recheck_page(open_page, {'planCheck': 'fail'}, sent('checking', recheck=True, needsPlan=True))
    assert page.evaluate('__body') == [RECHECK] and CHECK in text(page)
    answer(page, {'planCheck': told(WHOLE)})
    page.evaluate('b => { window.__b = b; }', CARD)
    page.click('[data-pzcheck]'); page.clock.run_for(800)
    assert page.evaluate('__body') == [RECHECK] and page.locator(STARTS).count() == 1


@pytest.mark.parametrize('word', [None, False, 'true', 1])
def test_without_recheck_nothing_is_asked(open_page, word):
    page = recheck_page(open_page, {'planCheck': told(CARD)}, sent('checking', needsPlan=True, **({} if word is None else {'recheck': word})))
    page.evaluate("() => { S.lastMe = 0; document.dispatchEvent(new Event('visibilitychange')); }"); page.clock.run_for(800)
    assert not page.evaluate('__body')


@pytest.mark.parametrize('error', ['checking', 'not now', 'limit', 'try again'])
@pytest.mark.parametrize('view', ['home', 'billing'])
def test_a_refused_start_shows_the_backends_line_and_never_opens_stripe(open_page, view, error):
    page = portal(open_page, CARD, view)
    said = sent('checking', needsPlan=True)
    answer(page, {'billingConsent': {'ok': False, 'error': error, 'billing': said}})
    page.evaluate('b => { S.demo = false; window.__b = b; }', said)
    page.check('#billAgree'); page.click('[data-billbuy="plan"]'); page.wait_for_timeout(500)
    assert CHECK in text(page) and page.locator('[data-billbuy="plan"]').count() == 0 and '/portal/' in page.url, text(page)
    assert R['portal_consent_failed'] not in text(page) and page.evaluate("document.activeElement.tagName") == 'H1'


@pytest.mark.parametrize('error', ['checking', 'not now', 'limit', 'try again'])
@pytest.mark.parametrize('extra', [{}, {'billing': None}, {'billing': {'open': True}}, {'billing': WHOLE}], ids=['none', 'null', 'not a billing', 'the button stays'])
def test_a_refused_start_without_a_new_line_says_todays_sentence(open_page, error, extra):
    page = portal(open_page, CARD, 'billing')
    answer(page, {'billingConsent': dict({'ok': False, 'error': error}, **extra)})
    page.evaluate('S.demo = false')
    page.check('#billAgree'); page.click('[data-billbuy="plan"]'); page.wait_for_timeout(400)
    assert R['portal_consent_failed'] in page.locator('#blErr').inner_text() and '/portal/' in page.url
    assert page.locator('#blErr').get_attribute('role') == 'alert' and page.locator('[data-billbuy="plan"]').is_enabled()


def test_no_empty_box_for_a_client_hired_earlier_with_nothing_to_cancel(open_page):
    page = portal(open_page, sent('ended', hiredDate='2026-12-01', status='hired, canceled', needsPlan=False), 'billing')
    assert page.locator('#blCel').count() == 0 and page.locator('.bl-manage').count() == 1
    # with a plan still to cancel the button is there, and right after "I got hired" the thanks are
    page = portal(open_page, dict(ACTIVE, hiredDate='2026-12-01', status='hired, active'), 'billing')
    assert page.locator('#blCel [data-billcancel="ask"]').count() == 1

