"""Portal paused after the free days (r6, Dec 9, 2026). When the free days ended and no plan was picked, the backend's me answer
carries pause: { since, trialEnds } with no jobs and no applications (spec: PAUSED_PORTAL_PLAN_2026-12-09.md section 4 and 5).
The portal then draws the paused screen in place of Home, Jobs and Interviews; Documents, More, Plan & billing, Feedback, Delete
my account and Search settings keep working. Without pause the portal is as before. Demo mode only (?demo=1): the demo API is made
to answer me as the paused backend would; every POST is blocked by the conftest and each test checks none was tried."""
import re

import pytest

from test_portal import actions, no_post
from test_portal_r1 import OUT_JS, SAFE_OUT, show

TITLE = 'Pick a plan to continue'
WHAT = 'New job matches and new documents are paused, and your job list is hidden until you pick a plan.'
BACK = 'Nothing is lost. When your plan starts, your job list, your answers and your applications come back as you left them.'
DOCS = 'Your documents are still here to download.'
FROM_APP = 'We emailed you how to continue.'
CLOSED = 'Plans cannot be picked in your portal yet.'
NOTE = 'Your free days have ended, so your job list is paused. The documents we already made are still here.'
PLAN_NEEDED = 'Not saved. Your job list is paused.'
JOB_VIEWS = ['home', 'jobs', 'apps', 'iv', 'practice', 'fu', 'offer', 'training', 'fit']
PRICE = re.compile(r'\$\d')

# the demo me, as the paused backend sends it (app.me_paused): same keys and types, no jobs, no applications, docs as today
PAUSE_JS = """(billing, emailed) => {
  window.__paid = false;
  window.SP_DEMO = (function (o) { return function () {
    var d = o(); if (window.__paid) return d;
    var iso = function (n) { var x = new Date(); x.setDate(x.getDate() + n); return new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
    window.__jobText = []; d.jobs.forEach(function (j) { window.__jobText.push(j.company, j.title, j.link); });
    d.apps.forEach(function (a) { window.__jobText.push(a.company, a.ivWhere); });
    d.jobs = []; d.apps = []; d.notify = false; d.lastMatchCheck = '';
    ['fit', 'profile', 'messages', 'week', 'caps', 'ready', 'docAnswers'].forEach(function (k) { delete d[k]; });
    d.milestones = { on: false, reached: [], unseen: [] };
    var c = d.client; c.trialEnds = iso(-3); c.payFloor = ''; c.weeklyNote = %s; c.lastTouch = ''; c.lastFeedback = ''; c.home = ''; c.std = '';
    if (billing === 'off') delete d.billing; else if (billing === 'closed') d.billing.open = false; else if (billing === 'nj') d.billing.region = 'NJ';
    d.pause = { reason: 'trial_ended', since: iso(-2), trialEnds: iso(-3) }; if (emailed) d.pause.emailed = true;
    return d;
  }; })(window.SP_DEMO);
  load();
}""" % repr(NOTE)


def paused_portal(open_page, view='home', billing='nj', width=390, extra='', emailed=False):
    page = open_page('/portal/?demo=1&v=' + view + extra, width=width, height=844 if width < 500 else 900, wait=1000)
    page.evaluate('([b, e]) => (%s)(b, e)' % PAUSE_JS, [billing, emailed])
    page.wait_for_timeout(600)
    return page


def main_text(page):
    return page.locator('#app').inner_text()


def job_text(page):
    return [t for t in page.evaluate('window.__jobText') if t]


def no_purchase(page, where):
    html = page.locator('#app').inner_html()
    assert not page.locator('[data-billbuy], #billAgree').count(), '%s: a buy button' % where
    assert 'buy.stripe.com' not in html, '%s: a purchase link' % where
    assert not PRICE.search(main_text(page)), '%s: a price' % where


# ---- 1. the old response (no pause) is unchanged ----
def test_old_response_without_pause_is_unchanged(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    assert page.evaluate('paused()') is False
    assert page.locator('.pz').count() == 0 and 'Sample Smiles Dental' in main_text(page), 'the job list is missing without pause'
    assert TITLE not in main_text(page)
    page.evaluate("go('iv')"); page.wait_for_timeout(300)
    assert page.locator('[data-ivrow]').count() >= 1 and page.locator('.pz').count() == 0
    page.evaluate("go('home')"); page.wait_for_timeout(300)
    assert page.locator('.h44-main').count() == 1 and page.locator('.pz').count() == 0
    page.evaluate("go('docs')"); page.wait_for_timeout(300)
    assert page.locator('[data-changes]').count() > 0, 'Ask for changes is gone without pause'
    page.evaluate("go('more')"); page.wait_for_timeout(300)
    assert page.locator('#mToolsH').count() == 1, 'the tools left More without pause'
    no_post(page)


# ---- 2. paused: every job element hidden, the paused screen in its place ----
@pytest.mark.parametrize('width', [390, 1280])
def test_paused_hides_every_job_element_and_shows_the_paused_screen(open_page, width):
    page = paused_portal(open_page, 'jobs', width=width)
    jt = job_text(page)
    assert len(jt) > 10, 'the fixture job text was not collected'
    for v in JOB_VIEWS:
        page.evaluate('v => go(v)', v); page.wait_for_timeout(250)
        t = main_text(page)
        assert page.locator('.ptitle h1').inner_text() == TITLE, '%s: %s' % (v, page.locator('.ptitle h1').inner_text())
        assert WHAT in t and BACK in t and DOCS in t, v
        assert page.evaluate("document.activeElement === document.querySelector('.ptitle h1')"), '%s: focus is not on the heading' % v
        html = page.locator('#app').inner_html()
        leaked = [x for x in jt if x in html]
        assert not leaked, '%s shows job text: %s' % (v, leaked)
        assert not page.locator('[data-jc], [data-ivrow], [data-app], .deck, [data-ans]').count(), '%s shows a job element' % v
        assert NOTE not in t, '%s shows the note meant for old builds' % v
    # deep links from emails open nothing about a job
    page.evaluate("S.askJob = 'J-101'; S.wantReview = 'J-103'; load()"); page.wait_for_timeout(500)
    assert page.evaluate('S.flow') is None and page.locator('.ptitle h1').inner_text() == TITLE
    assert 'find that job' not in main_text(page)
    no_post(page)


def test_paused_on_first_load_focuses_the_heading(open_page):
    page = paused_portal(open_page, 'home')
    assert page.evaluate("document.activeElement === document.querySelector('.ptitle h1')")
    ends = page.locator('.ptitle p').inner_text()
    assert re.fullmatch(r'Your free days ended on \S.+\.', ends), ends
    no_post(page)


# ---- 3. documents stay downloadable ----
def test_paused_documents_still_download_and_approve(open_page):
    page = paused_portal(open_page, 'home')
    page.click('.pz [data-go="docs"]'); page.wait_for_timeout(300)
    hrefs = page.evaluate("[...document.querySelectorAll('[data-doc=\"D-3\"] .acts a')].map(a => a.href)")
    assert any('demo-cover-103-pdf' in h for h in hrefs) and any('demo-cover-103-docx' in h for h in hrefs), hrefs
    assert page.locator('[data-doc="D-6"] [data-approve]').count() == 1, 'Approve is gone while paused'
    assert page.locator('[data-changes]').count() == 0, 'Ask for changes shows while paused (the backend refuses it)'
    assert page.locator('.ptitle h1').inner_text() != TITLE
    no_post(page)


# ---- 4. delete account, help, privacy and terms stay reachable ----
def test_paused_delete_account_help_and_legal_reachable(open_page):
    page = paused_portal(open_page, 'home')
    assert page.locator('.pz a[href="/privacy/"]').count() == 1 and page.locator('.pz a[href="/terms/"]').count() == 1
    assert page.locator('.pz a[href^="mailto:"]').count() >= 1
    page.click('.pz [data-go="delete"]'); page.wait_for_timeout(300)
    assert page.locator('.ptitle h1').inner_text() == 'Delete my account' and page.locator('#delType').count() == 1
    page.click('[data-go="prefs"]'); page.wait_for_timeout(300)  # the delete screen's "Want a copy first?" link
    assert page.locator('[data-export="json"]').count() == 1, 'the data copy is not reachable while paused'
    page.evaluate("go('more')"); page.wait_for_timeout(300)
    t = main_text(page)
    assert 'Delete my account' in t and 'Help' in t and 'Sign out' in t, t
    assert page.locator('#mToolsH').count() == 0 and 'Interview practice' not in t, 'the job tools show while paused'
    assert page.locator('a[href="/privacy/"]').count() and page.locator('a[href="/terms/"]').count()
    no_post(page)


# ---- 5. from the app: neutral words, no plan, price or purchase direction in any state ----
APP_TITLE = 'Your job list is paused'
APP_WHAT = 'New job matches and new documents are on hold for now, and your job list is hidden.'
APP_KEPT = 'Nothing is lost. Your job list, your answers and your applications are kept as you left them.'
BUY_WORDS = re.compile(r'\b(?:plans?|pick(?:ed|ing)?|prices?|billing|pay(?:s|ing|ment)?|paid|buy(?:ing)?|purchase|subscri\w*|upgrade)\b|[$\u20ac\u00a3]', re.I)


@pytest.mark.parametrize('state', ['can buy', 'cannot buy', 'emailed'])
def test_paused_from_app_is_neutral(open_page, state):
    billing = 'off' if state == 'cannot buy' else 'nj'
    page = paused_portal(open_page, 'home', billing=billing, extra='&from=app&paid=plan', emailed=state == 'emailed')
    t = main_text(page)
    assert page.locator('.ptitle h1').inner_text() == APP_TITLE
    assert re.search(r'Your free days ended on \S.+\.', t) and APP_WHAT in t and APP_KEPT in t and DOCS in t, t
    assert (FROM_APP in t) == (state == 'emailed'), t
    assert page.locator('.pz [data-go="docs"]').count() == 1 and page.locator('.pz [data-go="delete"]').count() == 1
    assert page.locator('.pz [data-signout]').count() == 1 and page.locator('.pz footer a[href^="mailto:"]').count() == 1
    assert page.locator('.pz a[href="/privacy/"]').count() == 1 and page.locator('.pz a[href="/terms/"]').count() == 1
    bad = BUY_WORDS.findall(t)
    assert not bad, 'purchase words on the from-app paused screen (%s): %s' % (state, bad)
    assert page.locator('.pz [data-go="billing"], .pz [data-pzcheck]').count() == 0
    no_purchase(page, 'paused screen from the app')
    assert not set(page.evaluate(OUT_JS)) - SAFE_OUT
    for v in JOB_VIEWS:  # every view that draws the paused screen
        page.evaluate('v => go(v)', v); page.wait_for_timeout(200)
        assert not BUY_WORDS.findall(main_text(page)), v
    page.evaluate("go('billing')"); page.wait_for_timeout(400)
    no_purchase(page, 'Plan & billing from the app')
    no_post(page)


def test_paused_web_visit_keeps_its_copy(open_page):
    page = paused_portal(open_page, 'home')
    t = main_text(page)
    assert page.locator('.ptitle h1').inner_text() == TITLE and WHAT in t and BACK in t and APP_WHAT not in t
    no_post(page)


# ---- 6. billing off (production today) or not buyable: no purchase links ----
@pytest.mark.parametrize('billing', ['off', 'closed'])
def test_paused_billing_off_or_closed_shows_no_purchase(open_page, billing):
    page = paused_portal(open_page, 'home', billing=billing)
    t = main_text(page)
    assert page.locator('.ptitle h1').inner_text() == TITLE and CLOSED in t, t
    assert page.locator('.pz [data-go="billing"]').count() == 0 and FROM_APP not in t
    no_purchase(page, 'paused screen, billing %s' % billing)
    assert 'stripe.com' not in page.locator('#app').inner_html()
    no_post(page)


def test_paused_with_billing_open_offers_only_the_existing_plan_screen(open_page):
    page = paused_portal(open_page, 'home', billing='nj')
    assert CLOSED not in main_text(page)
    no_purchase(page, 'paused screen')  # the screen itself never holds a price or a purchase link
    btn = page.locator('.pz [data-go="billing"]')
    assert btn.inner_text() == 'Pick a plan'
    btn.click(); page.wait_for_timeout(500)
    assert page.locator('.ptitle h1').inner_text() == 'Plan & billing' and page.locator('[data-billbuy="plan"]').count() == 1
    no_post(page)


# ---- 7. paying (the marker gone) restores the list ----
def test_paying_restores_the_job_list(open_page):
    page = paused_portal(open_page, 'jobs', extra='&region=nj&paid=plan')
    page.evaluate("go('jobs')"); page.wait_for_timeout(300)
    assert 'Payment received. It can take up to 30 minutes to show here.' in main_text(page)
    n = len(actions(page, 'me'))
    page.click('[data-pzcheck]'); page.wait_for_timeout(500)
    assert len(actions(page, 'me')) == n + 1, 'Check again did not send exactly one me'
    assert page.locator('.ptitle h1').inner_text() == TITLE, 'still paused on the server, still paused here'
    page.evaluate('window.__paid = true')
    page.click('[data-pzcheck]'); page.wait_for_timeout(500)
    assert len(actions(page, 'me')) == n + 2
    assert page.locator('.pz').count() == 0 and 'Sample Smiles Dental' in main_text(page), 'the job list did not come back'
    page.evaluate("go('iv')"); page.wait_for_timeout(300)
    assert page.locator('[data-ivrow]').count() >= 1
    no_post(page)


def test_paused_restores_when_the_tab_returns(open_page):
    page = paused_portal(open_page, 'jobs')
    page.evaluate('window.__paid = true; S.lastMe = 0'); show(page)
    page.wait_for_timeout(300)
    assert page.locator('.pz').count() == 0 and 'Sample Smiles Dental' in main_text(page)
    no_post(page)


def test_paused_screen_never_fetches_on_a_timer(open_page):
    page = open_page(None, width=390)
    page.clock.install()
    page.goto(page.base + '/portal/?demo=1&v=home', wait_until='load')
    page.clock.run_for(2000)
    page.evaluate('([b, e]) => (%s)(b, e)' % PAUSE_JS, ['nj', False])
    page.clock.run_for(2000)
    assert page.locator('.ptitle h1').inner_text() == TITLE
    n = len(actions(page, 'me'))
    page.clock.run_for(75000)
    assert len(actions(page, 'me')) == n, 'the paused screen fetched on a timer'
    no_post(page)


# ---- layout and controls ----
@pytest.mark.parametrize('width', [390, 1280])
def test_paused_screen_controls_are_labelled_and_large(open_page, width):
    page = paused_portal(open_page, 'home', width=width)
    small = page.evaluate("""[...document.querySelectorAll('.pz a, .pz button')].filter(e => e.offsetParent)
        .map(e => [e.textContent.trim() || e.getAttribute('aria-label') || '', e.getBoundingClientRect().height]).filter(x => !x[0] || x[1] < 44)""")
    assert not small, 'unlabelled or under 44 px: %s' % small
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'the page scrolls sideways'
    assert '—' not in main_text(page) and '–' not in main_text(page)
    no_post(page)


# ---- the email answer page ----
def test_answer_page_says_plan_needed(open_page):
    page = open_page(None)
    page.add_init_script("window.__spAnswerPost = function () { return { ok: false, error: 'plan needed' }; };")
    page.goto(page.base + '/answer/#k=' + 'a' * 40, wait_until='load')
    page.wait_for_timeout(500)
    t = page.inner_text('main')
    assert 'Your job list is paused, so nothing was saved. Open your portal to see your options.' in t, t


# ---- a job action refused with "plan needed" ----
def test_plan_needed_says_so_and_reloads_once(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, wait=1000)
    # the server paused the client after this page loaded: job actions answer "plan needed", me answers paused
    page.evaluate("""(js) => { (new Function('return ' + js))()('nj', false); }""", PAUSE_JS.replace('  load();\n', ''))
    page.evaluate("""() => { var o = demoApi; demoApi = function (b) { if (b.action === 'answer') { S.demoLog.push(JSON.parse(JSON.stringify(b)));
        return Promise.resolve({ ok: false, error: 'plan needed' }); } return o(b); }; }""")
    n = len(actions(page, 'me'))
    page.evaluate("answer('J-101', 'yes')"); page.wait_for_timeout(800)
    assert len(actions(page, 'me')) == n + 1, 'the portal did not fetch me exactly once'
    assert page.locator('.ptitle h1').inner_text() == TITLE, 'the paused screen did not appear'
    assert page.evaluate("document.activeElement === document.querySelector('.ptitle h1')")
    assert PLAN_NEEDED in main_text(page) and 'Please try again in a minute' not in main_text(page)
    # a second refused action (another tab) asks for no more me while still paused
    page.evaluate("post({ action: 'answer', t: 'demo', job: 'J-102', a: 'no' })"); page.wait_for_timeout(600)
    assert len(actions(page, 'me')) == n + 1, 'a second plan needed fetched me again'
    page.wait_for_timeout(2500)
    assert len(actions(page, 'me')) == n + 1, 'the portal fetched on a timer'
    assert page.evaluate("errText('plan needed', 'job')") == PLAN_NEEDED
    no_post(page)


# ---- deep links from emails leave nothing behind while paused (not even a note shown once the list is back) ----
def test_paused_deep_links_leave_no_note_after_restore(open_page):
    page = paused_portal(open_page, 'jobs')
    page.evaluate("S.askJob = 'J-101'; S.wantReview = 'J-103'; load()"); page.wait_for_timeout(600)
    assert page.evaluate('[S.askJob, S.wantReview, S.flash || ""]') == [None, None, '']
    page.evaluate('window.__paid = true'); page.click('[data-pzcheck]') if page.locator('[data-pzcheck]').count() else page.evaluate('refreshData(true)')
    page.wait_for_timeout(600)
    t = main_text(page)
    assert 'Sample Smiles Dental' in t and 'find that job' not in t and 'not ready yet' not in t, t
    no_post(page)


# ---- a deck or review screen opened while a me was on its way, and that me says paused ----
@pytest.mark.parametrize('screen', ['deck', 'review'])
def test_paused_me_arriving_under_a_deck_or_review_closes_it(open_page, screen):
    page = open_page('/portal/?demo=1&v=jobs', width=390, wait=1000)
    page.evaluate('([b, e]) => { (new Function("return " + %r))()(b, e); }' % PAUSE_JS.replace('  load();\n', ''), ['nj', False])
    # the refresh leaves first; the screen opens while it is out (demo answers after 120 ms)
    page.evaluate("S.lastMe = 0; refreshData(true); " + ("deckOpen()" if screen == 'deck' else "openFlow('review', 'J-103')"))
    page.wait_for_timeout(50)
    assert page.evaluate('!!(S.deck || S.flow)'), 'control: the screen did not open'
    page.wait_for_timeout(500)
    assert page.evaluate('paused()'), 'the paused me did not arrive'
    page.evaluate('render()'); page.wait_for_timeout(200)  # any redraw (an answer, a tap) after it arrived
    assert page.evaluate('S.deck === null && S.flow === null') and not page.evaluate("document.body.classList.contains('deck-lock')")
    assert page.locator('.ptitle h1').inner_text() == TITLE and page.locator('.deck, .rv').count() == 0
    no_post(page)


# ---- paused, unpaused by a screen refresh, paused again: the second "plan needed" gets its own refresh ----
def test_plan_needed_again_after_an_unpause_refreshes_once(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, wait=1000)
    page.evaluate("""(js) => { (new Function('return ' + js))()('nj', false); }""", PAUSE_JS.replace('  load();\n', ''))
    page.evaluate("""() => { var o = demoApi; demoApi = function (b) { if (b.action === 'answer' && !window.__paid) { S.demoLog.push(JSON.parse(JSON.stringify(b)));
        return Promise.resolve({ ok: false, error: 'plan needed' }); } return o(b); }; }""")
    me = lambda: len(actions(page, 'me'))
    n = me()
    page.evaluate("answer('J-101', 'yes')"); page.wait_for_timeout(800)
    assert me() == n + 1 and page.locator('.ptitle h1').inner_text() == TITLE, 'first pause'
    # paid: a screen that opens refreshes, and the list is back
    page.evaluate("window.__paid = true; S.lastMe = 0; go('docs')"); page.wait_for_timeout(600)
    page.evaluate("go('jobs')"); page.wait_for_timeout(400)
    assert not page.evaluate('paused()') and 'Demo Dental Partners' in main_text(page), 'not unpaused'
    # paused again on the server
    page.evaluate('window.__paid = false'); n = me()
    page.evaluate("answer('J-102', 'no')"); page.wait_for_timeout(800)
    assert me() == n + 1, 'the second plan needed sent %d me' % (me() - n)
    assert page.locator('.ptitle h1').inner_text() == TITLE and PLAN_NEEDED in main_text(page)
    no_post(page)
