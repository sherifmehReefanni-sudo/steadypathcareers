"""Portal fix round r1 (Dec 9, 2026), from the independent portal review: a Yes waiting on the client's answers says so,
screens refresh when they open or the tab comes back (never on a timer), documents that need the client come first, one
delete flow, a real "Send a new link", the No reason box shows when No is tapped, expired-session wording, the code step
survives a reload, the desktop Jobs header, and the first-visit welcome. Demo mode only: every POST is blocked by the
conftest and each test also checks none was tried."""
import re

import pytest

from test_portal import actions, no_post, say_yes, stub, toast_text

PREPARED = 'being prepared'


def close_sheet(page):
    if page.locator('.da-dlg').count():
        page.keyboard.press('Escape'); page.wait_for_timeout(200)


def show(page):
    """the tab comes back to the front"""
    page.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(400)


def card_text(page, job):
    return page.locator('[data-jc="%s"]' % job).inner_text()


# ---- 1. a Yes waiting on the client's answers ----
def test_yes_waiting_on_answers_says_so_everywhere(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    say_yes(page); close_sheet(page)
    t = card_text(page, 'J-101')
    assert 'Needs your answers' in t, t
    assert 'Your documents start once you answer 3 quick questions.' in t, t
    assert PREPARED not in t, 'the card still says the documents are being prepared'
    assert 'Writing' not in page.locator('[data-jc="J-101"] .stg').inner_text()
    btn = page.locator('[data-jc="J-101"] [data-daopen]')
    assert btn.count() == 1, 'no button that opens the answers sheet on the card'
    # the Jobs badge counts it and the next step leads with it
    assert page.evaluate("tabCount('jobs')") == page.evaluate('counts().wait') + 1
    assert page.get_attribute('.nx', 'data-nx') == 'answers'
    assert '3 quick questions' in page.locator('.nx').inner_text()
    btn.click(); page.wait_for_timeout(200)
    assert page.locator('.da-dlg').count() == 1, 'the card button did not open the sheet'
    close_sheet(page)
    page.evaluate("go('home')"); page.wait_for_timeout(400)
    assert page.get_attribute('[data-hnext]', 'data-hnext') == 'answers'
    assert 'quick' in page.locator('.ptitle h1').inner_text()
    assert page.locator('[data-hnext] [data-daopen]').count() == 1
    assert not page.locator('[data-dahome]').count(), 'Home asks twice (hero and the old card)'
    no_post(page)


def test_one_question_is_singular_and_ready_keeps_todays_words(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    stub(page, 'answer', {'ok': True, 'answer': 'Yes', 'ready': {'ok': False, 'needs': ['why'], 'waiting': ''}})
    say_yes(page); close_sheet(page)
    t = card_text(page, 'J-101')
    assert 'Your documents start once you answer 1 quick question.' in t, t
    page.evaluate("S.data.ready = { ok: true, needs: [], waiting: '' }; render()")
    t = card_text(page, 'J-101')
    assert PREPARED in t and 'Needs your answers' not in t, t
    assert page.evaluate("tabCount('jobs')") == page.evaluate('counts().wait')
    no_post(page)


# ---- 2. refresh on return and on opening a screen; never on a timer ----
def test_refresh_on_return_and_screen_open_keeps_typing(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    assert len(actions(page, 'me')) == 1
    show(page)
    assert len(actions(page, 'me')) == 1, 'a refresh right after loading (not throttled)'
    # a new job arrives on the server while the client types a question
    extra = page.evaluate("""(() => { var d = SP_DEMO(); var j = JSON.parse(JSON.stringify(d.jobs[0])); j.id = 'J-199'; j.title = 'Brand New Dentist';
        j.answer = ''; d.jobs.unshift(j); return d; })()""")
    stub(page, 'me', extra)
    page.click('[data-ans="q"][data-j="J-102"]'); page.wait_for_timeout(200)
    page.fill('#nt-J-102', 'Is parking free?')
    page.evaluate('S.lastMe = 0')  # time has passed
    show(page)
    assert len(actions(page, 'me')) == 2, 'coming back to the tab did not refresh'
    page.evaluate('document.activeElement.blur()'); page.wait_for_timeout(300)
    assert page.locator('[data-jc="J-199"]').count() == 1, 'the new job did not show after the refresh'
    assert page.input_value('#nt-J-102') == 'Is parking free?', 'the typed question was lost'
    # rapid tab switches: one request
    page.evaluate('S.lastMe = 0')
    page.evaluate("for (var i = 0; i < 5; i++) document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(400)
    assert len(actions(page, 'me')) == 3, 'rapid tab switches stacked requests'
    # opening a screen refreshes it
    page.evaluate("S.lastMe = 0; go('docs')"); page.wait_for_timeout(400)
    assert len(actions(page, 'me')) == 4, 'opening Documents did not refresh'
    page.wait_for_timeout(3000)
    assert len(actions(page, 'me')) == 4, 'the portal fetched on a timer'
    no_post(page)


def test_refresh_keeps_sheet_answers_and_hidden_tab_does_nothing(open_page):
    page = open_page('/portal/?demo=1&v=home', wait=1000)
    page.click('[data-daopen]'); page.wait_for_timeout(200)
    page.fill('#daq-why', 'typed in the sheet')
    page.evaluate('S.lastMe = 0'); show(page)
    assert page.input_value('#daq-why') == 'typed in the sheet'
    n = len(actions(page, 'me'))
    page.evaluate("S.lastMe = 0; Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(300)
    assert len(actions(page, 'me')) == n, 'a hidden tab fetched'
    no_post(page)


def test_refresh_merge_keeps_an_answer_in_its_undo_window(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    page.click('[data-ans="no"][data-j="J-102"]'); page.wait_for_timeout(300)
    page.evaluate('S.lastMe = 0'); show(page)
    assert page.evaluate("ansOf(jobById('J-102'))") == 'no', 'a refresh undid an answer the client just gave'
    no_post(page)


# ---- 3. documents that need the client come first ----
def test_documents_needing_the_client_come_first(open_page):
    page = open_page('/portal/?demo=1&v=docs', wait=1000)
    order = page.evaluate("""(() => { var d = S.data, out = []; document.querySelectorAll('section.dgrp').forEach(function (g) {
        out.push([...g.querySelectorAll('.dc[data-doc]')].map(function (e) { return e.getAttribute('data-doc'); })); }); return out; })()""")
    assert order and all(order), 'document cards carry no data-doc'
    act = page.evaluate("ids => ids.map(g => g.map(id => { var x = S.data.docs.filter(y => y.id === id)[0]; return needsOk(x) || /changes/i.test(x.status || ''); }))", order)
    assert act[0] and act[0][0], 'the first document shown does not need the client: %s' % order
    for g in act:
        assert g == sorted(g, reverse=True), 'inside a group a document that needs the client sits below one that does not: %s' % order
    seen_plain = False
    for g in act:
        if not any(g): seen_plain = True
        elif seen_plain: raise AssertionError('a group that needs the client sits below one that does not: %s' % order)
    no_post(page)


# ---- 4. one delete flow ----
def test_settings_link_to_the_one_delete_flow(open_page):
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    html = page.content()
    assert 'data-pfdel' not in html and 'data-pfdelyes' not in html, 'the old delete panel is still in Search settings'
    assert 'within 1 business day, and you' not in html
    assert page.evaluate("typeof S.pf.del") == 'undefined'
    link = page.locator('main.pf [data-go="delete"]')
    assert link.count() == 1, 'no link to Delete my account in Search settings'
    assert page.locator('main.pf a[href="/delete-account/"]').count() == 1
    link.click(); page.wait_for_timeout(300)
    assert page.evaluate('S.view') == 'delete' and page.locator('#delType').count() == 1
    src = page.evaluate("document.documentElement.outerHTML") + open(__file__.replace('_tools/site-tests/test_portal_r1.py', 'assets/portal-app.js')).read()
    assert 'pfdel' not in src, 'old delete handlers left behind'
    no_post(page)


# ---- 5. Send a new link sends one; 8. the code step survives a reload ----
def fake_backend(page):
    page.evaluate("""S.demo = false; window.__sent = []; post = function (b) { window.__sent.push(JSON.parse(JSON.stringify(b)));
        return Promise.resolve(b.action === 'requestLink' ? { ok: true } : { ok: false, error: 'bad code' }); }; 0""")


def test_send_a_new_link_really_sends_and_code_step_survives_reload(open_page):
    page = open_page('/portal/', wait=800)
    fake_backend(page)
    page.fill('#email', 'pat@example.com'); page.click('#linkBtn'); page.wait_for_timeout(300)
    assert page.locator('#code').count() == 1
    kept = page.evaluate("sessionStorage.getItem('sp_codewait')")
    import json
    assert kept and sorted(json.loads(kept)) == ['at', 'email'] and json.loads(kept)['email'] == 'pat@example.com', kept
    page.click('[data-newlink]'); page.wait_for_timeout(300)
    assert len(page.evaluate('__sent')) == 1 and 'wait a minute' in page.locator('.codebox').inner_text(), 'no pause right after the first link'
    page.evaluate('S.sentAt = Date.now() - 61000')  # a minute has passed
    page.click('[data-newlink]'); page.wait_for_timeout(300)
    assert [b['action'] for b in page.evaluate('__sent')] == ['requestLink', 'requestLink'], 'Send a new link did not send'
    assert page.evaluate('__sent')[1]['email'] == 'pat@example.com'
    assert page.locator('#code').count() == 1, 'Send a new link left the code step'
    assert 'new link' in page.locator('.sent').inner_text().lower()
    page.click('[data-newlink]'); page.wait_for_timeout(300)
    assert len(page.evaluate('__sent')) == 2, 'no pause between new links'
    page.fill('#code', '123456')
    page.reload(); page.wait_for_timeout(800)
    assert page.locator('#code').count() == 1, 'a reload lost the code step'
    assert 'pat@example.com' in page.locator('.sent').inner_text()
    assert '123456' not in page.evaluate("JSON.stringify(sessionStorage) + JSON.stringify(localStorage)")
    page.click('[data-changeemail]'); page.wait_for_timeout(200)
    assert page.locator('#email').count() == 1 and not page.evaluate("sessionStorage.getItem('sp_codewait')")
    no_post(page)


def test_code_step_expires_after_30_minutes(open_page):
    page = open_page('/portal/', wait=600)
    page.evaluate("sessionStorage.setItem('sp_codewait', JSON.stringify({ email: 'old@example.com', at: Date.now() - 31 * 60000 }))")
    page.reload(); page.wait_for_timeout(800)
    assert page.locator('#email').count() == 1 and not page.locator('#code').count()


# ---- 6. the No reason box is there when No is tapped ----
def test_no_reason_box_shows_at_the_moment_of_no(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    page.click('[data-ans="no"][data-j="J-102"]'); page.wait_for_timeout(600)
    box = page.locator('#nt-J-102')
    assert box.count() == 1 and box.is_visible(), 'the reason box is hidden after No'
    box.fill('Too far for me')
    page.click('[data-savenote="J-102"]'); page.wait_for_timeout(5800)
    sent = [a for a in actions(page, 'answer') if a['job'] == 'J-102']
    assert sent and sent[-1]['a'] == 'no' and sent[-1].get('note') == 'Too far for me', sent
    no_post(page)


# ---- 7. session expired while answering ----
def test_expired_session_says_the_answer_was_not_saved(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    stub(page, 'answer', {'ok': False, 'error': 'expired'})
    say_yes(page)
    t = card_text(page, 'J-101')
    assert 'was not saved' in t and 'Sign in again' in t, t
    no_post(page)


# ---- 9. desktop Jobs header clears the illustration (the art is the header's ::after) ----
@pytest.mark.parametrize('width', [1024, 1280, 1440, 1920])
def test_desktop_jobs_header_clears_the_art(open_page, width):
    page = open_page('/portal/?demo=1&v=jobs', width=width, height=800, wait=1000)
    hit = page.evaluate("""(() => { var sky = document.querySelector('header.sky'), cs = getComputedStyle(sky, '::after'), r = sky.getBoundingClientRect();
        if (cs.display === 'none' || cs.backgroundImage === 'none') return 'no art';
        var w = parseFloat(cs.width), h = parseFloat(cs.height), right = parseFloat(cs.right), top = parseFloat(cs.top);
        var art = { l: r.right - right - w, t: r.top + top, b: r.top + top + h };
        return [...document.querySelectorAll('.ptitle h1, .ptitle p')].map(e => { var range = document.createRange(); range.selectNodeContents(e);
            return [...range.getClientRects()].filter(q => q.width && q.right > art.l && q.bottom > art.t && q.top < art.b).length; }).reduce((a, b) => a + b, 0); })()""")
    assert hit == 0, 'the Jobs header text runs under the illustration at %dpx (%s)' % (width, hit)


# ---- 10. first visit ----
def first_visit(page):
    d = page.evaluate("(() => { var d = SP_DEMO(); d.jobs = []; d.docs = []; d.apps = []; d.week = undefined; return d; })()")
    stub(page, 'me', d)
    page.evaluate('load()'); page.wait_for_timeout(600)


def test_first_visit_welcome_is_honest_and_answers_first(open_page):
    page = open_page('/portal/?demo=1&v=home', width=390, height=844, wait=1000)
    first_visit(page)
    main = page.locator('main').inner_text()
    hero = page.locator('header .ptitle').inner_text()
    assert page.locator('[data-welcome]').count() == 1, 'no welcome panel on a first visit'
    w = page.locator('[data-welcome]').inner_text()
    assert 'We will email you when your first matches are ready.' in w + hero, w
    assert not re.search(r'\b(business day|hour|days?|within)\b', w + hero, re.I), 'the welcome promises a time: ' + w + hero
    assert '0 new matches' not in main and 'No documents waiting' not in main, 'a page of zeros on day one'
    assert page.get_attribute('[data-hnext]', 'data-hnext') == 'answers'
    assert page.locator('[data-hnext] [data-daopen]').count() == 1, 'the answers are not the first thing to do'
    assert 'quick' in hero
    assert page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 1
    # with every answer given, the welcome still says what happens next
    page.evaluate("S.data.ready = { ok: true, needs: [], waiting: '' }; render()")
    assert page.locator('[data-welcome]').count() == 1 and not page.locator('[data-daopen]').count()
    no_post(page)
