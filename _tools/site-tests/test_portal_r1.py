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
    assert 'new link' in page.locator('.sent').inner_text().lower() and 'on its way to' not in page.locator('.sent').inner_text()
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


# ---- 9. the title clears Sam (the road look, Dec 23, 2026: he stands on the road in the scene, .sp-head; no line of the title or
# subline runs over him, on any view, and he stands on the same spot on every view) ----
ART = """(() => { var f = document.querySelector('header.sky .sp-head .sp-fig');
    if (!f) return 'no art';
    var a = f.getBoundingClientRect(), art = { l: a.left, r: a.right, t: a.top, b: a.bottom };
    if (!a.width || !a.height) return 'no art';
    return [...document.querySelectorAll('.ptitle h1, .ptitle p')].map(e => { var range = document.createRange(); range.selectNodeContents(e);
        return [...range.getClientRects()].filter(q => q.width && q.right > art.l && q.left < art.r && q.bottom > art.t && q.top < art.b).length; }).reduce((a, b) => a + b, 0); })()"""


@pytest.mark.parametrize('width', [1024, 1280, 1440, 1920])
def test_desktop_jobs_header_clears_the_art(open_page, width):
    page = open_page('/portal/?demo=1&v=jobs', width=width, height=800, wait=1000)
    for view in ('jobs', 'home', 'docs', 'more', 'training'):
        page.evaluate('v => go(v)', view)
        hit = page.evaluate(ART)
        assert hit == 0, 'the %s header text runs under the illustration at %dpx (%s)' % (view, width, hit)


def test_desktop_header_sam_stands_in_one_place(open_page):
    page = open_page('/portal/?demo=1&v=home', width=1280, height=800, wait=1000)
    spots = {}
    for view in ('home', 'docs', 'apps', 'iv', 'more', 'practice', 'offer', 'training', 'feedback', 'prefs', 'fit'):  # Jobs has a narrower scene, for its list and job side by side
        page.evaluate('v => go(v)', view)
        spots[view] = page.evaluate("(() => { var r = document.querySelector('header.sky .sp-head .sp-fig').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width)]; })()")
    assert len(set(map(tuple, spots.values()))) == 1, spots
    # inside the scene, below the bar, with his feet on the road: the picture stands on the scene's bottom edge, the road 15% up from it
    sky, pic = page.evaluate("['header.sky', 'header.sky .place'].map(q => { var r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; })")
    nav = page.evaluate("Math.round(document.querySelector('.ptop').getBoundingClientRect().bottom)")
    foot = page.evaluate("document.querySelector('header.sky .sp-head .sp-fig').getBoundingClientRect().bottom")
    l, t, wd = spots['home']
    assert l >= sky[0] and l + wd <= sky[1] and t >= nav, (spots['home'], sky, nav)
    assert abs((pic[3] - foot) / (pic[3] - pic[2]) - .136) < .01, 'his feet are off the road: %s of %s' % (foot, pic)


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


# =================== r1 fix round 2 (Dec 9, 2026): independent review of 0cc7913 ===================
# A stand-in server for the demo: it keeps its own state, applies each write when the write arrives, and answers me with a
# snapshot taken when me arrives, after __meDelay ms. So a me sent before a write and answered after it is stale, as on the
# real backend. Each me answer is marked client.firstName = 'Gen<n>' (n counts me calls) so a test can tell which one landed.
FAKE = """(() => { var cl = x => JSON.parse(JSON.stringify(x)); window.__srv = SP_DEMO(); window.__meDelay = 0; window.__meCalls = 0;
  var o = demoApi; demoApi = function (b) {
    if (b.action === 'me') { S.demoLog.push(cl(b)); var snap = cl(__srv); __meCalls++; snap.client.firstName = 'Gen' + __meCalls;
      return new Promise(r => setTimeout(() => r(snap), __meDelay)); }
    if (b.action === 'docStatus') { var x = __srv.docs.filter(d => d.id === b.doc)[0]; if (x) x.status = b.status; }
    if (b.action === 'answer') { var j = __srv.jobs.filter(j => j.id === b.job)[0]; if (j) { j.answer = { yes: 'Yes', no: 'No', q: 'Question' }[b.a] || ''; if (b.note !== undefined) j.note = b.note; } }
    var r = o(b);
    if (b.action === 'docAnswers') r.then(x => { if (x && x.ok) { __srv.ready = x.ready; __srv.docAnswers = x.docAnswers; } });
    return r; }; return 0; })()"""


def fake_server(page, delay=0):
    page.evaluate(FAKE)
    page.evaluate('d => { __meDelay = d; }', delay)


def start_refresh(page):
    page.evaluate('S.lastMe = 0; refreshData()')


def test_late_refresh_does_not_undo_an_approve(open_page):
    page = open_page('/portal/?demo=1&v=docs', width=390, height=844, wait=1000)
    fake_server(page, 1500)
    page.evaluate("S.lastMe = 0; go('docs')")  # opening Documents starts a refresh
    page.evaluate("docStatus('D-6', 'Approved')")  # and the client approves at once
    page.wait_for_timeout(2600)
    assert page.evaluate("S.data.docs.filter(x => x.id === 'D-6')[0].status") == 'Approved', 'the late refresh undid the approve'
    page.wait_for_timeout(1800)  # the follow-up refresh, sent after the write settled
    assert page.evaluate('__meCalls') == 2 and page.evaluate('S.data.client.firstName') == 'Gen2', 'no fresh refresh after the write'
    assert page.evaluate("S.data.docs.filter(x => x.id === 'D-6')[0].status") == 'Approved'
    no_post(page)


def test_late_refresh_does_not_undo_a_question(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    fake_server(page, 1500); start_refresh(page)
    page.evaluate("answer('J-102', 'q', 'Is parking free?')")
    page.wait_for_timeout(3600)
    assert page.evaluate("ansOf(jobById('J-102'))") == 'q' and page.evaluate("jobById('J-102').note") == 'Is parking free?'
    no_post(page)


def test_late_refresh_does_not_undo_a_list_yes(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    fake_server(page, 6000); start_refresh(page)
    page.click('[data-ans="yes"][data-j="J-101"]'); page.wait_for_timeout(400); close_sheet(page)
    page.wait_for_timeout(6400)
    assert page.evaluate("ansOf(jobById('J-101'))") == 'yes', 'a refresh slower than 5 seconds undid the Yes'
    no_post(page)


def test_late_refresh_does_not_bring_back_answers_already_given(open_page):
    page = open_page('/portal/?demo=1&v=home', width=390, height=844, wait=1000)
    fake_server(page, 1500); start_refresh(page)
    page.evaluate("daOpen('home'); S.da.dq = { why: 'Growth', start: 'Immediately', win: 'Grew it 30%' }; daSave('q')")
    page.wait_for_timeout(3600)
    assert page.evaluate('S.data.ready.needs') == [], 'stale ready from a late refresh said the answers are needed again'
    no_post(page)


READS = {'me', 'track', 'redeem', 'requestLink', 'signout', 'billingPortal'}
WRITES = ['answer', 'app', 'billingCancel', 'billingConsent', 'board', 'docAnswers', 'docStatus', 'feedback', 'fitDeep', 'fitPrefs', 'fitSubmit',
          'fitTitle', 'hired', 'matchCheck', 'milestoneSeen', 'planCheck', 'prefs', 'resumeUpload']


def test_every_write_action_drops_an_earlier_refresh(open_page):
    """The generation rule lives in post(): any action that is not a read is a write. Every action the portal sends is listed
    here, so a new one fails this check until it is sorted into reads or writes."""
    import os
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    src = open(os.path.join(root, 'portal/index.html')).read() + open(os.path.join(root, 'assets/portal-app.js')).read()
    sent = set(re.findall(r"action: '(\w+)'", src)) | set(re.findall(r"action: \w+ \? '(\w+)' : '(\w+)'", src)[0] if re.findall(r"action: \w+ \? '(\w+)' : '(\w+)'", src) else ())
    assert sent <= READS | set(WRITES), 'an API action that is neither a read nor a listed write: %s' % sorted(sent - READS - set(WRITES))
    assert page_reads(open_page) == sorted(READS)
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    fake_server(page, 600)
    start_refresh(page); page.wait_for_timeout(900)
    assert page.evaluate('S.data.client.firstName') == 'Gen1', 'a refresh with no write in between was not taken'
    for i, a in enumerate(WRITES):
        before = page.evaluate('__meCalls')
        start_refresh(page)
        page.evaluate("a => { post({ action: a, t: 'demo' }).catch(function () {}); }", a)
        page.wait_for_timeout(1800)
        after = page.evaluate('__meCalls')
        assert after == before + 2, '%s: expected the refresh to be dropped and one fresh one sent (%d me calls)' % (a, after - before)
        assert page.evaluate('S.data.client.firstName') == 'Gen%d' % after, '%s: a refresh sent before the write was used' % a


def page_reads(open_page):
    page = open_page('/portal/?demo=1&v=home', wait=800)
    return sorted(page.evaluate('Object.keys(READ_ACTIONS)'))


# ---- 2. no lost click when a held-back redraw is waiting ----
def test_send_click_is_not_lost_after_a_held_back_redraw(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    fake_server(page, 0)
    page.click('[data-ans="q"][data-j="J-102"]'); page.wait_for_timeout(200)
    page.fill('#nt-J-102', 'Is parking free?')
    start_refresh(page); page.wait_for_timeout(300)  # new data arrives while typing: the redraw is held back
    assert page.evaluate('S.refDraw') is True
    box = page.locator('[data-savenote="J-102"]').bounding_box()
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.mouse.down(); page.wait_for_timeout(120); page.mouse.up()
    page.wait_for_timeout(600)
    sent = [a for a in actions(page, 'answer') if a['job'] == 'J-102']
    assert sent and sent[-1]['a'] == 'q' and sent[-1]['note'] == 'Is parking free?', 'the Send click was lost: %s' % sent
    no_post(page)


# ---- 3. one stage function: waiting on answers everywhere ----
def test_waiting_stage_on_desktop_list_board_and_tracker(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=1280, height=900, wait=1000)
    say_yes(page); close_sheet(page)
    pill = page.locator('[data-jsel="J-101"]').inner_text()
    assert 'Needs your answers' in pill and 'Writing' not in pill, pill
    cols = page.evaluate("[...document.querySelectorAll('.jm-st')].map(c => [c.querySelector('.jm-l').textContent, [...c.querySelectorAll('[data-jmgo]')].map(m => m.dataset.jmgo)])")
    names = [c[0] for c in cols]
    assert 'Needs your answers' in names and names.index('Needs your answers') < names.index('Writing'), names
    where = [c[0] for c in cols if 'J-101' in c[1]]
    assert where == ['Needs your answers'], 'the board places the job under %s' % where
    assert page.evaluate("jobStage(jobById('J-101')).key") == 'need'
    page.evaluate("S.open['J-101'] = true; jlOn = function () { return false; }; render()")
    assert 'Needs your answers' in page.locator('[data-jc="J-101"] .trk [aria-current="step"]').inner_text()
    no_post(page)


# ---- 4. requestLink never claims a link that may not come ----
def test_link_request_wording_is_honest_and_errors_show(open_page):
    page = open_page('/portal/', wait=800)
    fake_backend(page)
    page.fill('#email', 'pat@example.com'); page.click('#linkBtn'); page.wait_for_timeout(300)
    t = page.locator('.sent').inner_text()
    assert 'If that address is on file, a link and code are on the way. Check spam too.' in t, t
    assert 'on its way to' not in t
    page.click('[data-changeemail]'); page.wait_for_timeout(200)
    page.evaluate("post = function (b) { window.__sent.push(b); return Promise.resolve({ ok: false, error: 'server error' }); }; 0")
    page.fill('#email', 'pat@example.com'); page.click('#linkBtn'); page.wait_for_timeout(300)
    assert not page.locator('#code').count(), 'a server error still showed the code step'
    assert "couldn't send" in page.locator('.warn').inner_text()


# ---- 5. resume only ----
def test_resume_only_button_says_upload_resume(open_page):
    page = open_page('/portal/?demo=1&v=jobs', width=390, height=844, wait=1000)
    stub(page, 'answer', {'ok': True, 'answer': 'Yes', 'ready': {'ok': False, 'needs': ['resume'], 'waiting': ''}})
    say_yes(page); close_sheet(page)
    assert page.locator('[data-jc="J-101"] [data-daopen]').inner_text().strip() == 'Upload resume'
    assert 'Upload resume' in page.locator('.nx [data-daopen]').inner_text()
    no_post(page)


# ---- 6. the first-visit step is true while answers are owed ----
def test_first_visit_yes_step_is_true_while_answers_are_owed(open_page):
    page = open_page('/portal/?demo=1&v=home', width=390, height=844, wait=1000)
    first_visit(page)
    w = page.locator('[data-welcome]').inner_text()
    assert 'Say Yes to a job you like. Once we have your answers, we write your resume and cover letter for it.' in w.replace('\n', ' '), w
    assert 'Each Yes starts' not in w
    no_post(page)


# ---- 7. delete links in one type size ----
def test_settings_delete_links_same_size(open_page):
    page = open_page('/portal/?demo=1&v=prefs', wait=1000)
    a = page.evaluate("getComputedStyle(document.querySelector('main.pf [data-go=\"delete\"]')).fontSize")
    b = page.evaluate("getComputedStyle(document.querySelector('main.pf a[href=\"/delete-account/\"]')).fontSize")
    assert a == b, (a, b)


# ---- 8. opened from the app: no purchase prompts on that visit ----
def test_from_app_hides_purchase_prompts_not_status(open_page):
    page = open_page('/portal/?demo=1&v=billing&region=nj', wait=1200)
    assert page.locator('[data-billbuy]').count() > 0 and re.search(r'\$\d', page.locator('main').inner_text()), 'control: the web visit shows prices'
    page = open_page('/portal/?demo=1&v=billing&region=nj&from=app', wait=1200)
    main = page.locator('main').inner_text()
    assert not page.locator('[data-billbuy], #billAgree').count(), 'buy buttons shown to a visitor from the app'
    assert not re.search(r'\$\d', main), 'a price shown to a visitor from the app'
    assert page.locator('.bl-status').count() == 1 and page.locator('a[href^="https://billing.stripe.com/"]').count() == 1, 'billing status or Manage billing hidden'
    assert 'from=' not in page.url, page.url
    kept = page.evaluate("JSON.stringify(Object.assign({}, localStorage, { sp_fromapp: undefined })) + JSON.stringify(sessionStorage) + JSON.stringify(history.state)")
    assert 'from' not in kept and 'fromApp' not in kept, kept  # only the sp_fromapp time flag (checked below) is kept
    page.evaluate("go('home')"); page.wait_for_timeout(400)  # Home has no purchase prompt today; this keeps it that way
    home = page.locator('main').inner_text()
    assert not page.locator('[data-billbuy]').count() and not re.search(r'\$\d+ (a month|one time)|\bBuy\b|Continue for', home), home
    no_post(page)


# ---- from=app holds for 24 hours in that browser (one non-personal timestamp, sp_fromapp) ----
def hidden(page):
    return not page.locator('[data-billbuy], #billAgree').count() and not re.search(r'\$\d', page.locator('main').inner_text())


def test_from_app_flag_holds_across_reload_and_new_loads(open_page):
    page = open_page('/portal/?demo=1&v=billing&region=nj&from=app', wait=1200)
    assert hidden(page)
    kept = page.evaluate("localStorage.getItem('sp_fromapp')")
    assert kept and re.fullmatch(r'\d{13}', kept), 'the flag is not the time alone: %r' % kept
    keys = page.evaluate('Object.keys(localStorage)')
    assert [k for k in keys if 'fromapp' in k] == ['sp_fromapp'], keys
    page.reload(); page.wait_for_timeout(1200)
    assert hidden(page), 'a reload showed purchase prompts again'
    page.goto(page.base + '/portal/?demo=1&v=billing&region=nj'); page.wait_for_timeout(1200)
    assert hidden(page), 'a fresh load without the parameter showed purchase prompts'
    assert page.locator('.bl-status').count() == 1 and page.locator('a[href^="https://billing.stripe.com/"]').count() == 1
    assert page.locator('[data-billhired]').count() == 1
    assert 'steadypathcareers.com in your browser' not in page.content()
    # an expired flag is removed and the prompts come back
    page.evaluate("localStorage.setItem('sp_fromapp', String(Date.now() - 25 * 3600000))")
    page.reload(); page.wait_for_timeout(1200)
    assert not hidden(page), 'an expired flag still hid the prompts'
    assert page.evaluate("localStorage.getItem('sp_fromapp')") is None, 'the expired flag was not removed'


def test_from_app_without_storage_falls_back_to_memory(open_page, browser, base_url):
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block', reduced_motion='reduce')
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base_url) and r.request.method == 'GET' else r.abort())
    ctx.add_init_script("""(() => { var t = Storage.prototype; var no = function () { throw new Error('blocked'); };
        t.setItem = no; t.getItem = no; t.removeItem = no; })()""")
    page = ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(base_url + '/portal/?demo=1&v=billing&region=nj&from=app'); page.wait_for_timeout(1200)
    try:
        assert hidden(page), 'with storage blocked the guard did not hold for the visit'
        assert not [e for e in errs if 'blocked' in e], errs
    finally:
        ctx.close()


# =================== r1 re-review (Dec 9, 2026): from-app visitors never reach a price, plan or sign-up ===================
SAFE_OUT = {'/privacy/', '/terms/'}  # checked: neither page shows a price (they carry the site header, see the report)
OUT_JS = """(() => [...document.querySelectorAll('#app a[href]')].map(a => new URL(a.getAttribute('href'), location.href))
    .filter(u => u.origin === location.origin && !u.pathname.startsWith('/portal/')).map(u => u.pathname))()"""
VIEWS_ALL = ['home', 'jobs', 'docs', 'apps', 'iv', 'more', 'prefs', 'practice', 'fu', 'offer', 'training', 'feedback', 'billing', 'delete', 'fit']


def test_from_app_no_link_leaves_the_portal_but_privacy_and_terms(open_page):
    page = open_page('/portal/?demo=1&v=home&from=app', wait=1200)
    bad = {}
    for v in VIEWS_ALL:
        page.evaluate('v => go(v)', v); page.wait_for_timeout(250)
        out = set(page.evaluate(OUT_JS)) - SAFE_OUT
        if out: bad[v] = sorted(out)
    page.evaluate("S.status = 'error'; S.errKind = 'network'; render()")
    out = set(page.evaluate(OUT_JS)) - SAFE_OUT
    if out: bad['error'] = sorted(out)
    page.evaluate("S.errKind = 'offline'; render()")
    out = set(page.evaluate(OUT_JS)) - SAFE_OUT
    if out: bad['offline'] = sorted(out)
    assert not bad, 'links out of the portal for a visitor from the app: %s' % bad
    no_post(page)


@pytest.mark.parametrize('path', sorted(SAFE_OUT))
def test_safe_out_pages_show_no_price(open_page, path):
    """Dec 19, 2026: the Terms now explain payments, renewals and refunds. A visitor from the app may open them (and the privacy
    policy), so they state no price or founding code: the price is shown only in Plan & billing on the website."""
    page = open_page(path, wait=600)
    text = page.evaluate("() => document.body.innerText + ' ' + [...document.querySelectorAll('meta[name=description], meta[property=\"og:description\"]')].map(m => m.content).join(' ')")
    assert not re.search(r'\$\s?\d', text), '%s shows a price' % path
    assert 'FOUNDING' not in text and 'with code' not in text, '%s names the founding code' % path


def test_from_app_sign_in_screen_has_no_join_or_app_or_home_link(open_page):
    page = open_page('/portal/?from=app', wait=900)
    out = set(page.evaluate(OUT_JS)) - SAFE_OUT
    assert not out, out
    assert 'Start your free' not in page.locator('#app').inner_text()
    assert 'Get the app' not in page.locator('#app').inner_text()
    page = open_page('/portal/', wait=900)  # a normal visitor is unchanged
    assert '/start/' in page.evaluate(OUT_JS) and '/' in page.evaluate(OUT_JS)


def test_from_app_more_hides_get_the_app_only_for_app_visitors(open_page):
    # the row's title follows _tools/app_badges.json (APP_PWA, r10): "Get the app" while both store flags are off, "Add to home
    # screen" once a store button shows (Dec 19, 2026: Google Play is on). Either way it is for web visitors only, as are the buttons.
    page = open_page('/portal/?demo=1&v=more', wait=1000)
    row = page.evaluate('APP_PWA[0]')
    assert row in ('Get the app', 'Add to home screen')
    assert row in page.locator('main').inner_text()
    page = open_page('/portal/?demo=1&v=more&from=app', wait=1000)
    text = page.locator('main').inner_text()
    assert row not in text and 'Get the app' not in text and 'Get it on' not in text and 'Download on the' not in text


def set_flag_and_load(open_page, value_js):
    page = open_page('/portal/?demo=1&v=billing&region=nj', wait=800)
    page.evaluate("v => localStorage.setItem('sp_fromapp', v)", page.evaluate(value_js))
    page.reload(); page.wait_for_timeout(1200)
    return page


def test_from_app_flag_fails_closed(open_page):
    # clock moved back (the stored time is in the future) and a garbage value: hidden, restamped now
    for js in ("String(Date.now() + 5 * 3600000)", "'not a time'", "'1e99'"):
        page = set_flag_and_load(open_page, js)
        assert hidden(page), 'prompts shown for a stored value of %s' % js
        v = page.evaluate("localStorage.getItem('sp_fromapp')")
        assert v and re.fullmatch(r'\d{13}', v) and abs(int(v) - page.evaluate('Date.now()')) < 60000, v
    # clock moved forward but under 24 hours: still hidden
    page = set_flag_and_load(open_page, "String(Date.now() - 23 * 3600000)")
    assert hidden(page)


def test_from_app_storage_blocked_survives_reload(open_page, browser, base_url):
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block', reduced_motion='reduce')
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base_url) and r.request.method == 'GET' else r.abort())
    ctx.add_init_script("""(() => { var t = Storage.prototype; var no = function () { throw new Error('blocked'); };
        t.setItem = no; t.getItem = no; t.removeItem = no; })()""")
    page = ctx.new_page()
    try:
        page.goto(base_url + '/portal/?demo=1&v=billing&region=nj&from=app'); page.wait_for_timeout(1200)
        assert hidden(page)
        page.reload(); page.wait_for_timeout(1200)
        assert hidden(page), 'with storage blocked a reload showed purchase prompts'
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        assert 'from=app' in page.url, 'with storage blocked the guard is not kept in the portal address'
        hrefs = page.evaluate("[...document.querySelectorAll('a[data-r44go]')].map(a => a.getAttribute('href'))")
        assert hrefs and all('from=app' in h for h in hrefs), hrefs
    finally:
        ctx.close()


def test_from_app_billing_keeps_status_and_never_hints_at_paying_elsewhere(open_page):
    page = open_page('/portal/?demo=1&v=billing&region=nj&from=app', wait=1200)
    main = page.locator('main').inner_text()
    assert page.locator('.bl-status').is_visible() and page.locator('a[href^="https://billing.stripe.com/"]').is_visible()
    assert page.locator('[data-billhired]').is_visible()
    assert not re.search(r'browser|website|steadypathcareers\.com/|online|\bbuy\b|purchase|\$\d|a month|sign up', main, re.I), main
    assert page.locator('.bl-hero h2').is_visible(), 'the billing screen starts with a blank'


def test_document_timing_wording(open_page):
    page = open_page('/portal/?demo=1&v=jobs', wait=1000)
    page.evaluate("S.data.jobs.forEach(j => { if (j.id === 'J-105') j.reply = ''; }); render()")
    t = page.locator('.nx').inner_text()
    assert 'Your resume, cover letter and interview prep usually arrive within 1 to 2 business days of your Yes.' in t, t
    src = page.content()
    assert 'about an hour' not in src and 'within 1 business day at most' not in src


# =================== the hired answer from the backend before Dec 2026, which canceled on "hired": its words still read true ===================
HIRED_STOP = {
    'done': 'Billing has stopped.',
    'working': 'We are stopping your billing. No more charges will be made.',
    'manual': "We will stop your billing by hand today. You won't be charged again.",
    'none': 'There is no paid plan to stop, so nothing will be charged.',
}


@pytest.mark.parametrize('stop', sorted(HIRED_STOP))
def test_hired_answer_billing_stop_shows_its_line(open_page, stop):
    """the backend answers hired with {ok, billingStop, billingNote}; the portal keys on billingStop and never shows billingNote"""
    page = open_page('/portal/?demo=1&v=billing', wait=1000)
    page.evaluate("""s => { S.data.billing.status = s === 'none' ? '' : 'active'; S.data.billing.paidThrough = s === 'none' ? '' : '2099-01-31';
        var o = demoApi; demoApi = function (b) { return b.action === 'hired' ? Promise.resolve({ ok: true, billingStop: s, billingNote: 'NOTE-FOR-OWNER' }) : o(b); };
        render(); }""", stop)
    page.click('[data-billhired="ask"]'); page.wait_for_timeout(200)
    page.click('[data-billhired="yes"]'); page.wait_for_timeout(500)
    got = page.locator('#blHired').inner_text().strip()
    # done: the plan was paid through a future date, so the line also says when it ends (access runs to the end of the paid month)
    assert got == HIRED_STOP[stop] or (stop == 'done' and got.startswith(HIRED_STOP[stop] + ' Your plan ends on ')), got
    assert 'NOTE-FOR-OWNER' not in page.locator('#app').inner_text()
    status = page.evaluate('S.data.billing.status')
    assert status == {'done': 'hired, canceled', 'none': 'hired'}.get(stop, 'hired, cancel pending'), status
    no_post(page)


@pytest.mark.parametrize('status,paid,want', [
    ('hired, canceled', '2026-12-01', 'Billing has stopped.'),
    ('hired, cancelled', '2026-12-01', 'Billing has stopped.'),
    ('hired, canceled', '2099-01-31', 'Billing has stopped. Your plan ends on '),
    ('hired, cancel pending', '2099-01-31', 'We are stopping your billing. No more charges will be made.'),
    ('hired, cancel pending', '', 'We are stopping your billing. No more charges will be made.'),
    ('hired', '', 'There is no paid plan to stop, so nothing will be charged.'),
])
def test_hired_status_on_a_later_visit(open_page, status, paid, want):
    """me.billing.status as the backend leaves it after hired (round 4): "hired, canceled" (older rows "cancelled"; the plan runs
    to its paid-through date), "hired, cancel pending" (a plan being stopped, never read as no plan), plain "hired" (no plan)"""
    page = open_page('/portal/?demo=1&v=billing', wait=1000)
    page.evaluate("([s, p]) => { S.data.billing.status = s; S.data.billing.paidThrough = p; S.data.billing.hiredDate = '2026-12-18'; render(); }", [status, paid])
    page.wait_for_timeout(300)
    got = page.locator('#blHired').inner_text().strip()
    assert got == want or (want.endswith(' on ') and got.startswith(want) and got.endswith('.')), got
    no_post(page)
