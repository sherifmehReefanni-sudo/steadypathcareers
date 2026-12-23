"""The client portal: the sign-in screen works, and every screen opens in demo mode (?demo=1, sample client "Jordan").
Demo mode never calls the backend or opens Stripe, and the conftest blocks both anyway. No sign-in email is ever requested."""
import re

import pytest

VIEWS = ['home', 'jobs', 'apps', 'docs', 'practice', 'training', 'fit', 'feedback', 'billing']


def test_sign_in_screen(open_page):
    page = open_page('/portal/', wait=1200)
    assert page.locator('#email').is_visible(), 'email box missing on the sign-in screen'
    assert page.locator('#linkBtn').is_visible(), '"Email me a sign-in link" button missing'
    assert not [b for b in page.blocked if b.startswith('POST')], 'the sign-in screen sent something on its own'


def test_demo_views_open(open_page):
    """Each screen opens with its own heading (a screen that fails falls back to Home or an error and repeats a heading)."""
    page = open_page(None)
    heads = {}
    for view in VIEWS:
        page.goto(page.base + '/portal/?demo=1&v=' + view, wait_until='load')
        page.wait_for_timeout(900)
        h = page.evaluate("[...document.querySelectorAll('h1')].filter(e => e.offsetParent).map(e => e.textContent.trim())")
        assert h and h[0], '%s screen has no heading' % view
        heads[view] = h[0]
    dup = {v: t for v, t in heads.items() if list(heads.values()).count(t) > 1}
    assert not dup, 'screens share a heading (one did not open): %s' % dup


@pytest.mark.parametrize('view', ['home', 'jobs', 'billing'])
def test_demo_view_fits_a_phone(open_page, view):
    page = open_page('/portal/?demo=1&v=' + view, width=390, height=844, wait=1000)
    over = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    assert over <= 1, 'portal %s screen scrolls sideways on a phone by %dpx' % (view, over)


def test_jobs_show_posted_pay(open_page):
    """Rule from Nov 9: no job reaches a client without posted pay."""
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    cards = page.evaluate("[...document.querySelectorAll('article.jc')].map(e => e.textContent.replace(/\\s+/g, ' '))")
    assert cards, 'no job cards on the Jobs screen'
    no_pay = [c[:80] for c in cards if not re.search(r'\$\d', c)]
    assert not no_pay, 'job cards without posted pay: %s' % no_pay


def test_billing_links(open_page):
    page = open_page('/portal/?demo=1&v=billing', wait=1000)
    links = page.evaluate('BILLING_LINKS')
    urls = {k: v for k, v in links.items() if isinstance(v, str)}
    # planTrial may be empty; test_portal_card_trial.py covers both states
    assert 'planTrial' in urls and urls['planTrial'] != urls['plan'], 'the free trial needs its own Stripe link'
    if not urls['planTrial']:
        del urls['planTrial']
    assert set(urls) >= {'plan', 'linkedin', 'salary', 'call', 'portal'}, 'a billing link is missing: %s' % sorted(urls)
    for k, u in urls.items():
        assert u.startswith(('https://buy.stripe.com/', 'https://billing.stripe.com/')), '%s link is not a Stripe link: %s' % (k, u)
    modes = {('test' if '/test_' in u else 'live') for u in urls.values()}
    assert len(modes) == 1, 'billing links mix Stripe test and live mode: %s' % urls
    assert page.locator('a[href^="https://billing.stripe.com/"]').count(), 'Manage billing link missing'
    assert page.locator('[data-billhired]').count(), '"I got hired" button missing'


# ---------------- C16 (Dec 9, 2026): answers for documents ----------------
# The demo stands in for the API: by default it sends ready and docAnswers as the C16 backend will (three answers missing:
# why, start, win); &c16=0 is the demo exactly as before, as with a backend that does not send them yet. Every POST is blocked
# by the conftest, and each test also checks that none was even tried.
import os  # noqa: E402

DA_TITLE = 'A few answers for your documents'
OLD_YES_TOAST = 'Saved. Your documents are being prepared.'
NEW_YES_TOAST = 'Saved. A few answers are needed for your documents.'
# the apply kit's line reader exactly as it was before C16, to prove that text without markers reads the same
OLD_QALINES = ("function (t) { return String(t || '').split(/\\r?\\n/).map(function (l) { var m = l.match(/^\\s*([^:]{1,60}?):\\s+(.+?)\\s*$/);"
               " return m ? [m[1].trim(), m[2]] : null; }).filter(Boolean).slice(0, 12); }")


def no_post(page):
    assert not [b for b in page.blocked if not b.startswith('GET')], 'something tried to leave the browser: %s' % page.blocked


def toast_text(page):
    return page.evaluate("[...document.querySelectorAll('.toast')].map(e => e.textContent).join('|')")


def actions(page, name):
    return page.evaluate('n => S.demoLog.filter(x => x.action === n)', name)


def say_yes(page, job='J-101'):
    page.evaluate('j => answer(j, "yes")', job)
    page.wait_for_timeout(500)


def stub(page, action, reply):
    """the demo API answers `action` with `reply` (still local: nothing is sent)"""
    page.evaluate("""([a, r]) => { var o = demoApi; demoApi = function (b) { if (b.action === a) { S.demoLog.push(JSON.parse(JSON.stringify(b)));
        var x = JSON.parse(JSON.stringify(r)); if (a === 'answer') { x.job = b.job; } return Promise.resolve(x); } return o(b); }; }""", [action, reply])


def test_c16_absent_keys_behave_as_before(open_page):
    """Item 6: with no ready and no docAnswers (today's backend) nothing new shows, nothing extra is fetched, the Yes toast is
    today's, and the apply kit reads the old Standard answers exactly as before."""
    page = open_page('/portal/?demo=1&c16=0&v=home', wait=1200)
    keys = page.evaluate('Object.keys(SP_DEMO())')
    assert 'ready' not in keys and 'docAnswers' not in keys
    assert not page.locator('[data-dahome]').count(), 'Home asks for answers without ready from the API'
    page.evaluate("go('prefs')"); page.wait_for_timeout(300)
    assert not page.locator('#daSH').count(), 'the settings card shows without docAnswers from the API'
    page.evaluate("go('jobs')"); say_yes(page)
    assert OLD_YES_TOAST in toast_text(page)
    assert not page.locator('.da-dlg').count(), 'a sheet opened without ready from the API'
    page.evaluate("go('home')"); page.wait_for_timeout(400)
    assert len(actions(page, 'me')) == 1, 'Home fetched again without ready from the API'
    assert not actions(page, 'docAnswers')
    kit = page.evaluate("kitAnswers(jobById('J-103')).map(a => a[0])")
    assert kit[-3:] == ['Authorized to work in the US', 'Need visa sponsorship', 'NY dental license']
    no_post(page)


def test_c16_old_standard_answers_read_the_same(open_page):
    page = open_page('/portal/?demo=1&c16=0', wait=800)
    samples = ['Authorized to work in the US: Yes\nNeed visa sponsorship: No\nNY dental license: Yes, active',
               'Start: 4:30 start is fine\n  Label with spaces :  x \nno colon here\n[a note in brackets]\n' + '\n'.join('L%d: v' % i for i in range(20)),
               '', 'A very long label that is far more than sixty characters long, so it is not a label: x\r\nOK: y']
    for t in samples:
        assert page.evaluate('t => JSON.stringify(qaLines(t))', t) == page.evaluate('([f, t]) => JSON.stringify((0, eval)("(" + f + ")")(t))', [OLD_QALINES, t])
    no_post(page)


def test_c16_qalines_stop_at_background(open_page):
    page = open_page('/portal/?demo=1', wait=800)
    t = ('Operator line: kept\n[Intake answers, updated 2026-12-10]\nAuthorized to work in the US: Yes\nEarliest start date: Within 2 weeks\n'
         '[Background for documents]\nProudest win: Grew sales 30%\nNever mention: my old boss\n[End of intake answers]\nAfter the block: kept too')
    got = page.evaluate('t => qaLines(t).map(a => a[0])', t)
    assert got == ['Operator line', 'Authorized to work in the US', 'Earliest start date', 'After the block']
    kit = page.evaluate("kitAnswers(jobById('J-103')).map(a => a[0])")
    assert 'Highest education' in kit and 'NY dental license' in kit
    assert not [k for k in kit if k in ('Licenses and certifications', 'Software') or k.startswith('[')], 'background lines reached the apply kit: %s' % kit
    no_post(page)


def test_c16_option_lists_match_the_intake(open_page):
    """The backend accepts only the intake form's values for start and education; the portal's copies must match them. The short
    intake (Dec 9, 2026) no longer asks the start date, so its list (the one the backend accepts) is written out here."""
    page = open_page('/portal/?demo=1', wait=600)
    assert page.evaluate('DA_START') == ['Immediately', 'Within 2 weeks', 'Within a month', '1 to 3 months'], 'start options changed'
    js = open(os.path.join(conftest_root(), 'assets', 'intake2.js'), encoding='utf-8').read()
    m = re.search(r'^\s+education: (\[[^\]]*\]),', js, re.M)
    assert m, 'intake2.js has no education list'
    assert page.evaluate('DA_EDU') == page.evaluate('s => (0, eval)(s)', m.group(1)), 'education options differ from the intake form'
    no_post(page)


def conftest_root():
    import server
    return server.ROOT


def test_c16_yes_opens_one_sheet_with_only_missing_fields(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    say_yes(page)
    assert NEW_YES_TOAST not in toast_text(page), 'a toast repeats what the sheet says (fix round item 11)'
    dlg = page.locator('.da-dlg[role="dialog"][aria-modal="true"]')
    assert dlg.count() == 1
    assert DA_TITLE in dlg.inner_text()
    assert 'Your Yes is saved. To tailor your resume and cover letter, Steady Path Careers needs a few more answers.' in dlg.inner_text()
    ids = page.evaluate("[...document.querySelectorAll('.da-dlg [data-dak]')].map(e => e.id)")
    # the missing required answers, then (short intake, Dec 9, 2026) the two optional ones while both are blank
    assert ids == ['daq-why', 'daq-start', 'daq-win', 'daq-numbers', 'daq-gapWords', 'daq-neverMention'], ids
    assert page.evaluate('document.activeElement.id') == 'daH'
    assert page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 1, 'the sheet scrolls sideways on a phone'
    assert page.evaluate("[...document.querySelectorAll('#app > :not(.da-dlg):not(.fx-dlgbg)')].every(e => e.inert)"), 'the screen behind the sheet can still be reached'
    # keyboard only: Tab stays inside the sheet and the focus is visible
    for _ in range(12):
        page.keyboard.press('Tab')
        assert page.evaluate("!!document.activeElement.closest('.da-dlg')"), 'Tab left the sheet'
        assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") != 'none', 'no visible focus on %s' % page.evaluate('document.activeElement.outerHTML.slice(0, 80)')
    say_yes(page, 'J-102')
    assert page.locator('.da-dlg').count() == 1, 'a second sheet opened'
    no_post(page)


def test_c16_win_by_either_field_and_home_card_goes(open_page):
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    assert page.locator('[data-dahome]').count() == 1, 'Home does not ask for the missing answers'
    assert DA_TITLE in page.locator('[data-dahome]').inner_text()
    page.click('[data-daopen]'); page.wait_for_timeout(200)
    page.fill('#daq-why', 'I want a practice where I can grow into implant work.')
    page.select_option('#daq-start', 'Within a month')
    assert page.locator('#daq-numbers-n').inner_text() == '0 of 600'
    page.fill('#daq-numbers', 'About 30 children a week')
    assert page.locator('#daq-numbers-n').inner_text() == '24 of 600', 'the counter does not follow typing'
    page.click('[data-dasave="q"]'); page.wait_for_timeout(500)
    sent = actions(page, 'docAnswers')
    assert len(sent) == 1 and sent[0]['answers'] == {'why': 'I want a practice where I can grow into implant work.', 'start': 'Within a month', 'numbers': 'About 30 children a week'}
    assert page.evaluate('S.data.ready.needs') == [], 'numbers alone did not satisfy win'
    assert not page.locator('.da-dlg').count(), 'the sheet did not close after saving'
    assert 'your answers are saved' in toast_text(page)
    assert not page.locator('[data-dahome]').count(), 'the Home card stayed after nothing was missing'
    say_yes(page, 'J-102')
    assert OLD_YES_TOAST in toast_text(page) and not page.locator('.da-dlg').count()
    no_post(page)


def test_c16_closing_the_sheet_keeps_the_yes(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    say_yes(page)
    page.fill('#daq-why', 'half typed')
    page.keyboard.press('Escape'); page.wait_for_timeout(200)
    assert not page.locator('.da-dlg').count()
    assert page.evaluate("ansOf(jobById('J-101'))") == 'yes'
    assert [a['a'] for a in actions(page, 'answer')] == ['yes'] and not actions(page, 'docAnswers')
    say_yes(page, 'J-102')
    assert not page.locator('.da-dlg').count(), 'the sheet popped up again after the client closed it'
    page.evaluate("go('home')"); page.wait_for_timeout(400)
    # r1: a Yes held up by the answers makes them Home's next step (the hero asks, so the side card is not repeated)
    assert page.locator('[data-hnext] [data-daopen]').count() == 1, 'Home stopped asking after the sheet was closed'
    page.click('[data-hnext] [data-daopen]'); page.wait_for_timeout(200)
    assert page.locator('.da-dlg').count() == 1
    page.click('.da-dlg [data-daclose]'); page.wait_for_timeout(200)
    assert page.evaluate('document.activeElement.hasAttribute("data-daopen")'), 'focus did not go back to Answer now'
    no_post(page)


def test_c16_waiting_on_us_keeps_todays_toast(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    stub(page, 'answer', {'ok': True, 'answer': 'Yes', 'ready': {'ok': False, 'needs': [], 'waiting': 'us'}})
    say_yes(page)
    assert OLD_YES_TOAST in toast_text(page) and not page.locator('.da-dlg').count()
    page.evaluate("go('home')"); page.wait_for_timeout(300)
    stub(page, 'me', dict(page.evaluate('SP_DEMO()'), ready={'ok': False, 'needs': [], 'waiting': 'us'}))
    page.evaluate("go('jobs')"); page.evaluate("go('home')"); page.wait_for_timeout(300)
    assert not page.locator('[data-dahome]').count()
    no_post(page)


def test_c16_resume_need_reuses_the_resume_card(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    stub(page, 'answer', {'ok': True, 'answer': 'Yes', 'ready': {'ok': False, 'needs': ['resume'], 'waiting': ''}})
    say_yes(page)
    dlg = page.locator('.da-dlg')
    assert dlg.count() == 1 and not dlg.locator('[data-dak], [data-dasave], input[type=file]').count()
    dlg.locator('[data-ruopen]').click(); page.wait_for_timeout(300)
    assert not page.locator('.da-dlg').count()
    assert page.evaluate('S.view') == 'prefs' and page.evaluate('document.activeElement.id') == 'ruH'
    assert page.locator('input[type=file]').count() == 1, 'a second uploader'
    no_post(page)


def test_c16_deck_yes_waits_for_the_deck_to_close(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    page.evaluate('deckOpen()'); page.wait_for_timeout(200)
    page.evaluate("deckDecide('yes')")
    page.wait_for_timeout(5600)  # the undo window ends and the Yes is saved while the deck is still open
    assert [a['a'] for a in actions(page, 'answer')] == ['yes']
    assert not page.locator('.da-dlg').count(), 'the sheet opened over the deck'
    page.evaluate('deckClose()'); page.wait_for_timeout(300)
    assert page.locator('.da-dlg').count() == 1, 'the sheet did not open after the deck closed'
    no_post(page)


def test_c16_settings_card_edits_and_errors(open_page):
    page = open_page('/portal/?demo=1&v=prefs', width=390, height=844, wait=1000)
    card = page.locator('section.da')
    assert 'Your answers for documents' in card.inner_text()
    ids = page.evaluate("[...document.querySelectorAll('section.da [data-dak]')].map(e => e.dataset.dak)")
    assert ids == ['why', 'workAuth', 'sponsorship', 'start', 'education', 'school', 'win', 'numbers', 'gapWords', 'neverMention', 'licenses', 'software']
    assert page.input_value('#das-licenses') == 'NY dental license, active' and page.input_value('#das-education') == 'Doctorate'
    assert page.evaluate("[...document.querySelectorAll('section.da [data-dak]')].map(e => e.maxLength).filter(n => n > 0)") == [300, 200, 600, 600, 400, 400, 600, 300]
    assert page.evaluate("[...document.querySelectorAll('#das-education option')].map(o => o.value).slice(1)") == page.evaluate('DA_EDU')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(200)
    assert 'Nothing has changed yet.' in page.locator('#dasErr').inner_text()
    page.fill('#das-why', 'Looking for a longer-term home.')
    page.fill('#das-licenses', '')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(500)
    assert actions(page, 'docAnswers')[-1]['answers'] == {'why': 'Looking for a longer-term home.', 'licenses': ''}, 'not only the changed keys, or a clear was not sent'
    assert 'Saved.' in page.locator('#daSMsg').inner_text()
    assert page.input_value('#das-licenses') == '' and 'licenses' not in page.evaluate('S.data.docAnswers')
    # the server's errors: a bad field lands on that field; limit and expired are calm messages
    stub(page, 'docAnswers', {'ok': False, 'error': 'bad answers', 'field': 'software'})
    page.fill('#das-software', 'Dentrix, Eaglesoft, CEREC')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(300)
    assert page.locator('#das-software-e').is_visible() and page.get_attribute('#das-software', 'aria-invalid') == 'true'
    assert page.evaluate('document.activeElement.id') == 'das-software'
    assert page.input_value('#das-software') == 'Dentrix, Eaglesoft, CEREC', 'the typed answer was lost'
    for err, words in (('limit', 'a lot of saves in one hour'), ('expired', 'Your sign-in has expired. Nothing was saved.')):
        stub(page, 'docAnswers', {'ok': False, 'error': err})
        page.click('[data-dasave="s"]'); page.wait_for_timeout(300)
        assert words in page.locator('#dasErr').inner_text()
        assert not page.locator('#das-software-e').count()
    assert page.locator('#dasErr [data-reauth]').count() == 1, 'no Sign in again after expired'
    assert page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 1
    no_post(page)


def test_c16_home_refreshes_on_open_and_return_never_on_a_timer(open_page):
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    assert len(actions(page, 'me')) == 1
    page.wait_for_timeout(3000)
    assert len(actions(page, 'me')) == 1, 'Home fetched on its own'
    page.evaluate("go('jobs')"); page.evaluate("go('home')"); page.wait_for_timeout(300)
    assert len(actions(page, 'me')) == 1, 'opening screens right after loading stacked requests (r1: refreshes are throttled)'
    page.evaluate("S.lastMe = 0; go('jobs')"); page.evaluate("go('home')"); page.wait_for_timeout(300)  # time has passed
    assert len(actions(page, 'me')) == 2, 'opening Home did not refresh the card'
    page.evaluate("DA_DEMO.why = 'x'; DA_DEMO.start = 'Immediately'; DA_DEMO.win = 'y'; S.lastMe = 0")  # answered elsewhere (the app)
    page.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(300)
    assert len(actions(page, 'me')) == 3, 'coming back to the tab did not refresh the card'
    assert not page.locator('[data-dahome]').count(), 'the card stayed after the answers came in'
    no_post(page)


# ---------------- C16 fix round (Dec 9, 2026): review findings ----------------
def open_sheet_from_home(page):
    page.evaluate("go('home')"); page.wait_for_timeout(300)
    page.click('[data-daopen]'); page.wait_for_timeout(200)
    assert page.locator('.da-dlg').count() == 1


def test_c16_typed_answers_survive_closing_the_sheet(open_page):
    """Finding 1: Not now, Escape and a tap on the backdrop keep what was typed (in memory only) until a save succeeds."""
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    ls_before = page.evaluate('JSON.stringify(Object.keys(localStorage).sort())')
    open_sheet_from_home(page)
    page.fill('#daq-why', 'typed before Not now')
    page.select_option('#daq-start', 'Within 2 weeks')
    page.click('.da-dlg [data-daclose]'); page.wait_for_timeout(200)
    assert not page.locator('.da-dlg').count()
    open_sheet_from_home(page)
    assert page.input_value('#daq-why') == 'typed before Not now', 'Not now threw the typed answer away'
    assert page.input_value('#daq-start') == 'Within 2 weeks'
    page.fill('#daq-why', 'typed before Escape')
    page.keyboard.press('Escape'); page.wait_for_timeout(200)
    open_sheet_from_home(page)
    assert page.input_value('#daq-why') == 'typed before Escape', 'Escape threw the typed answer away'
    page.fill('#daq-why', 'typed before the backdrop')
    page.mouse.click(4, 4); page.wait_for_timeout(200)  # the backdrop, outside the sheet
    assert not page.locator('.da-dlg').count(), 'a tap on the backdrop did not close the sheet'
    open_sheet_from_home(page)
    assert page.input_value('#daq-why') == 'typed before the backdrop', 'a tap on the backdrop threw the typed answer away'
    assert page.evaluate('JSON.stringify(Object.keys(localStorage).sort())') == ls_before, 'typed answers went to localStorage'
    assert 'typed before' not in page.evaluate('location.href')
    # a successful save clears them
    page.click('[data-dasave="q"]'); page.wait_for_timeout(500)
    assert not page.locator('.da-dlg').count()
    assert page.evaluate('JSON.stringify(S.da.dq)') == '{}', 'typed answers kept after a successful save'
    no_post(page)


def test_c16_sheet_waits_until_the_yes_is_saved(open_page):
    """Finding 8: while the Yes request is still pending there is no sheet; it opens once the Yes is confirmed."""
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    page.evaluate("""() => { var o = demoApi; window.__rel = null; demoApi = function (b) { if (b.action === 'answer') { S.demoLog.push(JSON.parse(JSON.stringify(b)));
        return new Promise(function (res) { window.__rel = function () { res({ ok: true, job: b.job, answer: 'Yes', ready: daDemoReady() }); }; }); } return o(b); }; }""")
    page.evaluate('answer("J-101", "yes")'); page.wait_for_timeout(600)
    assert page.evaluate('typeof window.__rel') == 'function', 'the Yes was not sent'
    page.evaluate('render()'); page.wait_for_timeout(100)  # any redraw while the Yes is pending (a tab change, a toast) must not show it
    assert not page.locator('.da-dlg').count() and not page.evaluate('S.da.open'), 'the sheet showed before the Yes was saved'
    page.evaluate('window.__rel()'); page.wait_for_timeout(300)
    assert page.locator('.da-dlg').count() == 1, 'the sheet did not open after the Yes was saved'
    no_post(page)


PWN = '</textarea><i id="pwn1">x</i>"><i id="pwn2">y</i> 5 < 6 & 7'


def test_c16_answers_from_the_api_show_as_text(open_page):
    """Finding 8: a < (or a closing tag, or a quote) in a docAnswers value is text in every box, never markup."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    page.evaluate("""v => { ['why', 'school', 'win', 'software'].forEach(function (k) { S.data.docAnswers[k] = v; }); render(); }""", PWN)
    page.wait_for_timeout(200)
    assert not page.locator('#pwn1, #pwn2').count(), 'a docAnswers value was drawn as markup'
    for k in ('why', 'school', 'win', 'software'):
        assert page.input_value('#das-' + k) == PWN, k
    no_post(page)


def test_c16_stored_value_outside_the_options_is_kept(open_page):
    """Finding 9: a stored answer that is not one of today's options shows as the chosen value, not Not answered, and is kept."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    odd = "Bachelor's <in progress>"
    page.evaluate("v => { S.data.docAnswers.education = v; render(); }", odd)
    page.wait_for_timeout(200)
    assert page.input_value('#das-education') == odd, 'the stored value is not shown as chosen'
    assert page.evaluate("document.querySelector('#das-education').selectedOptions[0].textContent") == odd
    page.fill('#das-why', 'A new reason.')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(500)
    assert actions(page, 'docAnswers')[-1]['answers'] == {'why': 'A new reason.'}, 'the unknown stored value was sent or cleared'
    no_post(page)


def test_c16_overridden_fields_get_one_quiet_line(open_page):
    """Finding 7: keys in overridden get one line under the field; nothing else from that list is ever shown."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    line = 'Steady Path Careers set this answer for your documents. Your change is saved, and we will review it.'
    reply = page.evaluate('daDemoApi({ answers: {} })')
    reply['overridden'] = ['why', '<i id="pwn3">z</i>', 'notAField', 'why']
    stub(page, 'docAnswers', reply)
    page.fill('#das-why', 'Changed by me.')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(400)
    assert page.locator('section.da').inner_text().count(line) == 1
    assert page.locator('#das-why-o').inner_text() == line
    assert 'das-why-o' in (page.get_attribute('#das-why', 'aria-describedby') or '')
    assert not page.locator('#pwn3').count() and 'notAField' not in page.locator('section.da').inner_text()
    no_post(page)


def test_c16_yes_line_only_after_a_yes_and_one_toast(open_page):
    """Findings 10 and 11: the sheet says the Yes is saved only when a Yes opened it; no second toast when it opens."""
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    say_yes(page)
    assert 'Your Yes is saved.' in page.locator('.da-dlg').inner_text()
    assert NEW_YES_TOAST not in toast_text(page), 'a toast repeats what the sheet says'
    page.click('.da-dlg [data-daclose]'); page.wait_for_timeout(200)
    open_sheet_from_home(page)
    assert 'Your Yes is saved.' not in page.locator('.da-dlg').inner_text(), 'the Yes line shows when Home opened the sheet'
    no_post(page)


def test_c16_one_or_a_few_answers(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    stub(page, 'answer', {'ok': True, 'answer': 'Yes', 'ready': {'ok': False, 'needs': ['why'], 'waiting': ''}})
    say_yes(page)
    assert 'Steady Path Careers needs one more answer.' in page.locator('.da-dlg').inner_text()
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    say_yes(page)
    assert 'Steady Path Careers needs a few more answers.' in page.locator('.da-dlg').inner_text()
    no_post(page)


def test_c16_bad_answers_names_the_field(open_page):
    """Finding 12: a bad answers error points at the field to fill, never at trying again in a minute."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    stub(page, 'docAnswers', {'ok': False, 'error': 'bad answers', 'field': 'workAuth'})
    page.select_option('#das-workAuth', '')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(300)
    err = page.locator('#das-workAuth-e').inner_text()
    assert 'try again in a minute' not in err and 'Please' in err
    # the sheet: the server names a field the sheet did not ask for; one calm line points to Search settings (fix round 2 item b)
    open_sheet_from_home(page)
    stub(page, 'docAnswers', {'ok': False, 'error': 'bad answers', 'field': 'workAuth'})
    page.fill('#daq-why', 'A reason.')
    page.click('[data-dasave="q"]'); page.wait_for_timeout(300)
    assert not page.locator('#daq-workAuth, #daq-workAuth-e').count(), 'a field the sheet did not ask for was added'
    assert page.locator('#daqErr').inner_text() == 'One answer could not be saved. Open Search settings to review it.'
    assert page.evaluate('document.activeElement.id') == 'daqErr'
    assert 'characters' not in page.locator('.da-dlg').inner_text() and 'try again in a minute' not in page.locator('.da-dlg').inner_text()
    no_post(page)


def test_c16_old_over_limit_value_is_marked(open_page):
    """Finding 12: a stored answer over the limit shows whole, is marked, and asks to be shortened; the counter never says 350 of 300."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    page.evaluate("v => { S.data.docAnswers.why = v; render(); }", 'x' * 350)
    page.wait_for_timeout(200)
    assert page.input_value('#das-why') == 'x' * 350
    n = page.locator('#das-why-n').inner_text()
    assert '350 of 300' not in n and 'shorten' in n, n
    assert page.get_attribute('#das-why', 'aria-invalid') == 'true'
    page.fill('#das-why', 'x' * 280)
    assert page.locator('#das-why-n').inner_text() == '280 of 300'
    no_post(page)


# ---------------- C16 fix round 2 (Dec 9, 2026) ----------------
SAVED_USE = 'Saved. Steady Path Careers will use these for your next documents.'
SAVED_REVIEW = 'Saved. Steady Path Careers will review this before it is used.'


def test_c16_overridden_save_never_claims_the_answer_is_used(open_page):
    """Item a: a save that changed an answer the server lists in overridden says it will be reviewed, not used."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    reply = page.evaluate('daDemoApi({ answers: {} })')
    reply['overridden'] = ['why']
    stub(page, 'docAnswers', reply)
    page.fill('#das-why', 'Changed by me.')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(400)
    msg = page.locator('#daSMsg').inner_text()
    assert SAVED_REVIEW in msg and 'will use these' not in msg, msg
    # a save of other keys only, with why still overridden: the answers saved are used
    page.fill('#das-licenses', 'NY dental license, active until 2028')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(400)
    assert SAVED_USE in page.locator('#daSMsg').inner_text()
    # one overridden key among several saved is enough for the review line
    page.fill('#das-why', 'Changed again.')
    page.fill('#das-software', 'Dentrix')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(400)
    assert SAVED_REVIEW in page.locator('#daSMsg').inner_text()
    reply['overridden'] = []
    stub(page, 'docAnswers', reply)
    page.fill('#das-why', 'And once more.')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(400)
    assert SAVED_USE in page.locator('#daSMsg').inner_text()
    no_post(page)


def test_c16_length_message_only_when_over_the_real_limit(open_page):
    """Item b: a server rejection of a field within its limit never shows a length line; one over its limit names that
    field and its own limit."""
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    stub(page, 'docAnswers', {'ok': False, 'error': 'bad answers', 'field': 'software'})
    page.fill('#das-software', 'Dentrix, Eaglesoft, CEREC')
    page.click('[data-dasave="s"]'); page.wait_for_timeout(300)
    err = page.locator('#das-software-e').inner_text()
    assert 'characters' not in err and 'Please' in err, err
    assert page.evaluate('document.activeElement.id') == 'das-software'
    # over its limit (an answer typed elsewhere and changed here): the line is on school and says 200
    page.evaluate("v => { S.da.ds.school = v; render(); }", 'y' * 250)
    page.click('[data-dasave="s"]'); page.wait_for_timeout(300)
    assert page.locator('section.da .err[id$="-e"]').count() == 1
    err = page.locator('#das-school-e').inner_text()
    assert '200 characters' in err, err
    no_post(page)


# ---------------- short intake (Dec 9, 2026, owner decision D1): gap wording and "never mention" at the first Yes ----------------
GAP_Q = 'Any gap of 3 months or more? How should it be described, in your words? Leave empty if none. (optional)'
NEVER_Q = 'Anything you do NOT want mentioned anywhere (optional)'


def test_short_intake_sheet_offers_gap_and_never_mention_when_both_blank(open_page):
    """the sign-up form no longer asks these two, so the first-Yes sheet offers them, optional, after the required answers"""
    page = open_page('/portal/?demo=1&v=home', width=390, height=844, wait=1000)
    open_sheet_from_home(page)
    dlg = page.locator('.da-dlg')
    assert page.inner_text('label[for="daq-gapWords"]') == GAP_Q
    assert page.inner_text('label[for="daq-neverMention"]') == NEVER_Q
    hint = page.locator('.da-dlg .da-opt')
    assert hint.count() == 1 and hint.inner_text() == 'Optional, and read every time we write for you.'
    order = page.evaluate("[...document.querySelectorAll('.da-dlg .da-opt, .da-dlg [data-dak]')].map(e => e.id || 'hint')")
    assert order[-3:] == ['hint', 'daq-gapWords', 'daq-neverMention'], order
    assert page.locator('#daq-gapWords').get_attribute('aria-required') is None and page.locator('#daq-gapWords').get_attribute('maxlength') == '400'
    assert 'Search settings' not in GAP_Q and page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 1, 'the sheet scrolls sideways on a phone'
    # the request still counts only the required answers
    assert 'needs a few more answers' in dlg.inner_text()
    no_post(page)


@pytest.mark.parametrize('answered', ['gapWords', 'neverMention'])
def test_short_intake_sheet_hides_both_when_either_is_answered(open_page, answered):
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    page.evaluate("k => { DA_DEMO[k] = 'Something the client said before'; S.data.docAnswers = Object.assign({}, DA_DEMO); }", answered)
    open_sheet_from_home(page)
    assert not page.locator('#daq-gapWords, #daq-neverMention, .da-dlg .da-opt').count(), 'an optional field showed although one was answered'
    ids = page.evaluate("[...document.querySelectorAll('.da-dlg [data-dak]')].map(e => e.id)")
    assert ids == ['daq-why', 'daq-start', 'daq-win', 'daq-numbers'], ids
    no_post(page)


def test_short_intake_sheet_sends_the_optional_answers_only_when_typed(open_page):
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    open_sheet_from_home(page)
    page.fill('#daq-why', 'I want a practice where I can grow.')
    page.select_option('#daq-start', 'Within a month')
    page.fill('#daq-win', 'Grew new patients 30% in a year.')
    page.fill('#daq-gapWords', '  Caring for a family member in 2024.  ')
    page.fill('#daq-neverMention', '   ')  # spaces only: not an answer
    page.click('[data-dasave="q"]'); page.wait_for_timeout(500)
    sent = actions(page, 'docAnswers')
    assert len(sent) == 1 and sent[0]['answers'] == {'why': 'I want a practice where I can grow.', 'start': 'Within a month',
                                                     'win': 'Grew new patients 30% in a year.', 'gapWords': 'Caring for a family member in 2024.'}, sent
    assert 'Thank you, your answers are saved. Your resume, cover letter and interview prep usually arrive within 1 to 2 business days of your Yes.' in toast_text(page)
    # answered now: the next sheet does not offer them again, and Search settings shows the answer with its usual label
    assert page.evaluate('S.data.docAnswers.gapWords') == 'Caring for a family member in 2024.'
    page.evaluate("go('prefs')"); page.wait_for_timeout(400)
    assert page.inner_text('label[for="das-gapWords"]') == 'If you have a gap in your work history, how should it be described? (your words)'
    assert page.input_value('#das-gapWords') == 'Caring for a family member in 2024.'
    no_post(page)


def test_short_intake_sheet_optional_only_save_keeps_the_needs(open_page):
    """typing only an optional answer saves it; the required answers are still needed and Home keeps asking"""
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    open_sheet_from_home(page)
    page.fill('#daq-neverMention', 'My time at Acme Dental.')
    page.click('[data-dasave="q"]'); page.wait_for_timeout(500)
    sent = actions(page, 'docAnswers')
    assert len(sent) == 1 and sent[0]['answers'] == {'neverMention': 'My time at Acme Dental.'}, sent
    assert page.evaluate('S.data.ready.needs.length') > 0 and page.locator('[data-dahome]').count() == 1
    no_post(page)


def test_short_intake_sheet_for_the_resume_alone_stays_the_resume_card(open_page):
    """a sheet that asks only for the resume does not add the two optional questions (test_c16_resume_need_reuses_the_resume_card)"""
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    stub(page, 'answer', {'ok': True, 'answer': 'Yes', 'ready': {'ok': False, 'needs': ['resume'], 'waiting': ''}})
    say_yes(page)
    assert page.locator('.da-dlg').count() == 1 and not page.locator('#daq-gapWords, #daq-neverMention').count()
    no_post(page)
