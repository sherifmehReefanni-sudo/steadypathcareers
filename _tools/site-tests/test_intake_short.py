"""The short intake (Dec 9, 2026; plan /home/claude/SHORT_INTAKE_PLAN_2026-12-09.md): six screens in place of 35.
Nothing is ever submitted: the conftest blocks every POST, the send checks run in the form's preview mode (no backend call at
all), and the finish-later and funnel checks use a mocked backend that answers inside the test.

Covered here: the six screens in order on every path; each required answer and its message; a minimal send has all 8 answer
groups app.intake refuses without; the two agreement boxes set three flags; the text-message box is on Contact and never
restored; the resume fills only blanks and never sends school, licenses or LinkedIn unseen; every saved place of the older
forms (37 OLD_IDS, and _at >= 100) opens on the right screen; a full older draft sends every answer exactly as the older form
did (the older script itself, from git, is the oracle); the emailed finish-later link opens and keeps the answers; the form
saves its place as an OLD_IDS index; the funnel ping never carries the field; no em dash and none of the banned words; at most
two Sams (welcome and done, short timing); no repeating timers; nothing off screen on a 390 px phone."""
import copy
import json
import os
import re
import subprocess

import pytest

from conftest import INTAKE_DONE, PRICES, ROOT, seed_intake, visible_text
from test_backend_switch import go as go_to, replies, with_backend
from test_intake import at, cont, screen_id, sign, start

ORDER = ['welcome', 'resume', 'titles', 'where', 'contact', 'confirmSend']
# the frozen saved places, written out again here so a change to intake2.js cannot change what the check expects
OLD_IDS = ['welcome', 'referred', 'contact', 'reach', 'where', 'resume', 'confirm', 'edu', 'linkedin', 'situation', 'urgency', 'auth',
           'field', 'mod0', 'mod1', 'mod2', 'mod3', 'titles', 'seniority', 'skills', 'software', 'pay', 'setting', 'commute', 'schedule',
           'standout', 'rank', 'companies', 'deal', 'style', 'strengths', 'win', 'why', 'know', 'docs', 'review', 'confirmSend']
R46_ORDER = ['welcome', 'situation', 'field', 'titles', 'seniority', 'pay', 'setting', 'contact', 'reach', 'where', 'commute', 'resume',
             'confirm', 'edu', 'linkedin', 'urgency', 'auth', 'mod0', 'mod1', 'mod2', 'mod3', 'skills', 'software', 'schedule', 'standout',
             'rank', 'companies', 'deal', 'style', 'strengths', 'win', 'why', 'know', 'docs', 'referred', 'review', 'confirmSend']
TO_NEW = dict({k: 'confirmSend' for k in OLD_IDS}, welcome='welcome', contact='contact', reach='contact', where='where', commute='where',
              pay='where', setting='where', seniority='where', situation='titles', field='titles', titles='titles', resume='resume', confirm='resume')
SHORTER = 'We made this form shorter. Your answers are kept.'

# every answer the older form could save, each one a value it accepts
FULL = {
    'referred': 'Ana Ruiz', 'name': 'Sam Sample', 'email': 'sam@example.com', 'phone': '732-555-0123', 'contactBy': 'Email',
    'city': 'Maplewood, NJ 07040', 'relocating': 'Yes, to New York', 'moveWhen': 'March 2027, Queens', 'jobNowTitle': 'Office Manager',
    'jobNowEmployer': 'Harbor Dental Group', 'stillThere': 'No', 'endedOn': 'September 2026', 'years': '9', 'licenses': 'NJ notary, active',
    'history': 'Harbor Dental Group, Office Manager, 2017 to 2026', 'education': "Bachelor's degree", 'school': 'Rutgers University, 2012',
    'linkedin': 'https://www.linkedin.com/in/sam-sample', 'start': 'Within 2 weeks', 'workAuth': 'Yes', 'sponsorship': 'No',
    'softwareOther': 'Dentrix', 'standOutOther': 'Free parking', 'notWantOther': 'Cold calls', 'numbers': 'Ran a 40-person office',
    'gaps': 'Yes', 'gapWords': 'Caring for a parent in 2024.', 'neverMention': 'My time at Acme', 'privateSearch': 'Yes',
    'anythingElse': 'Prefers mornings for calls', 'nycHybrid': 'Maybe', 'times': ['Mornings', 'Evenings'], '_at': 35,
    'v2': {'situation': 'Employed, but looking', 'urgency': 'Soon, within a month or two', 'field': 'office', 'seniority': 'Senior or lead',
           'payUnit': 'Yearly', 'payFloor': '65000', 'payTarget': '80000', 'currentPay': '70000', 'travel': 'Occasional', 'getThere': 'Driving',
           'relocateAreas': 'Astoria', 'proudestWin': 'Moved the office in one weekend.', 'whyShare': 'I want more room to grow.',
           'whyLooking': 'My team is moving.', 'accommodations': 'A standing desk', 'resumeStyle': 'Modern', 'coverTone': 'Warm',
           'commuteMin': 60, 'noResume': False, 'linkedinMakeover': True, 'alsoOpen': ['finance'], 'titles': ['Office Manager', 'Executive Assistant'],
           'settingsPick': ['Hybrid', 'On site'], 'empTypes': ['Full-time', 'Contract'], 'standOut': ['Health insurance', 'Flexible hours', 'Short commute'],
           'rank': ['Flexible hours', 'Health insurance'], 'companyTypes': ['Nonprofit'], 'dream': ['Northwell Health'], 'avoid': ['Acme Corp'],
           'strengths': ['Organization', 'Discretion'], 'strengthsOwn': ['Bilingual: Spanish'], 'shifts': ['Weekday days'], 'software': ['QuickBooks'],
           'skills': {'Scheduling': 'must', 'Data entry': 'nice'}, 'deal': {'Night shifts': 'no', 'Heavy travel': 'ok'},
           'style': {'0': 'Working on a team'}, 'mod': {'office': {'role': ['Office manager'], 'typing': 'Fast and accurate'}}},
}
RESUME = (b"Jordan Rivera\njordan@example.test | 732-555-0100\nlinkedin.com/in/jordan-rivera\nExperience\n"
          b"Account Executive, Acme Payroll, 2021 to present\nSales Representative, Brightline Telecom, 2017 - 2021\n"
          b"Education\nBachelor of Science, Rutgers University\nCertifications\nNJ Life and Health Producer License, active\n")


def payload(page):
    return page.evaluate('window.__i2payload()')


def walk(page):
    """Continue from the current screen to Send, recording the screens seen"""
    seen = [screen_id(page)]
    for _ in range(10):
        if screen_id(page) == 'confirmSend':
            break
        cont(page)
        seen.append(screen_id(page))
    return seen


def fill_minimal(page, resume=None, no_resume=False):
    """from the welcome screen: only the required answers, the way a person types them"""
    cont(page)
    assert screen_id(page) == 'resume'
    if resume:
        page.set_input_files('#i2file', files=[{'name': 'resume.txt', 'mimeType': 'text/plain', 'buffer': resume}])
        page.wait_for_timeout(800)
    if no_resume:
        page.click('#i2 [data-act="noresume"]')
        page.wait_for_timeout(200)
        page.fill('#f_jobNowTitle', 'Office Manager')
    cont(page)
    assert screen_id(page) == 'titles'
    for t in ('Office Manager', 'Executive Assistant'):
        page.fill('#own_title', t)
        page.click('#i2 [data-add="title"]')
        page.wait_for_timeout(120)
    cont(page)
    assert screen_id(page) == 'where'
    page.fill('#f_city', 'Edison')
    page.select_option('#f_locState', 'NJ')
    page.click('#i2 [data-card][data-v="Hybrid"]')
    page.fill('#f_v2_payFloor', '65000')
    cont(page)
    assert screen_id(page) == 'contact'
    page.fill('#f_name', 'Pat Example')
    page.fill('#f_email', 'pat@example.com')
    page.fill('#f_phone', '732-555-0100')
    cont(page)
    assert screen_id(page) == 'confirmSend'


def send(page):
    cont(page)
    if page.locator('#i2nores [data-act="sendnoresume"]').count():
        page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(500)
    return json.loads(page.inner_text('#i2 .i2-sent pre'))


# ---------------- the six screens ----------------
@pytest.mark.parametrize('path', ['file', 'no resume', 'later', 'saved answers'])
def test_six_screens_in_order_for_every_path(open_page, path):
    page = start(open_page, INTAKE_DONE if path == 'saved answers' else None, preview=True)
    assert page.evaluate("document.querySelector('#i2 [data-screen]').getAttribute('data-screen')") == 'welcome'
    if path == 'saved answers':
        assert walk(page) == ORDER
    else:
        fill_minimal(page, resume=RESUME if path == 'file' else None, no_resume=path == 'no resume')  # asserts each screen in turn
    for i in range(len(ORDER) - 1, 0, -1):  # Back walks the same screens in reverse
        assert screen_id(page) == ORDER[i]
        page.click('#i2 [data-nav=back]')
        page.wait_for_timeout(250)
    assert screen_id(page) == 'welcome'
    # a field browsed, moving soon, remote only: still the same six
    at(page, 'titles')
    page.click('#i2 [data-act="browse"]')
    page.click('#i2 [data-fld="clinical"]')
    at(page, 'where')
    page.click('#i2 [data-open="move"]')
    page.wait_for_timeout(100)
    page.locator('#i2 [data-c="relocating"][value="Yes, either one"]').check()
    page.evaluate("() => { document.querySelectorAll('#i2 .i2-opt.on').forEach(b => b.click()); }")
    page.click('#i2 [data-card][data-v="Remote"]')
    page.wait_for_timeout(100)
    at(page, 'welcome')
    assert walk(page) == ORDER
    assert page.evaluate('window.__i2payload().settings') == ['Remote']


def test_required_answers_and_their_messages(open_page):
    page = start(open_page, preview=True)
    cont(page)
    # the resume is not required; with "I don't have a resume", a title or one line of history is
    page.click('#i2 [data-act="noresume"]')
    page.wait_for_timeout(200)
    cont(page)
    assert screen_id(page) == 'resume' and 'Please add your most recent job title, or one line of work history.' in page.inner_text('#i2msg')
    page.fill('#f_history', 'Ten years running a dental front office.')
    cont(page)
    assert screen_id(page) == 'titles'
    cont(page)
    assert 'Please add at least 2 job titles.' in page.inner_text('#i2msg')
    page.fill('#own_title', 'Office Manager')
    cont(page)  # a title typed but not added counts (r41 M4)
    assert screen_id(page) == 'titles' and page.locator('#i2 [data-title]:checked').count() == 1
    page.fill('#own_title', 'Practice Manager')
    cont(page)
    assert screen_id(page) == 'where'
    cont(page)
    m = page.inner_text('#i2msg')
    assert 'Type the town or city you live in or want to work near.' in m and 'your state' in m and 'where you want to work' in m and 'the lowest pay you would accept' in m, m
    for sel in ('#f_city', '#f_locState', '#g_f_v2_settingsPick', '#f_v2_payFloor'):
        assert page.get_attribute(sel, 'aria-invalid') == 'true', sel
    page.fill('#f_city', 'Philadelphia')
    page.select_option('#f_locState', 'PA')
    page.click('#i2 [data-card][data-v="On site"]')
    page.fill('#f_v2_payFloor', '30/hr')
    cont(page)  # outside New York and New Jersey without Remote: said once, never blocks
    assert screen_id(page) == 'where'
    assert page.inner_text('#i2msg') == 'Outside New York and New Jersey we search remote jobs. Add Remote, or tap Continue to keep your answers.'
    cont(page)
    assert screen_id(page) == 'contact'
    cont(page)
    m = page.inner_text('#i2msg')
    assert m == 'Please add your name, an email that works, a phone number (10 digits).', m
    page.fill('#f_name', 'Cher')
    page.fill('#f_email', 'cher@example')
    page.fill('#f_phone', '555-0100')
    cont(page)
    assert 'an email that works, a phone number (10 digits)' in page.inner_text('#i2msg') and 'your name' not in page.inner_text('#i2msg')
    page.fill('#f_email', 'cher@example.com')
    page.fill('#f_phone', '732-555-0100')
    cont(page)  # a one-word name: asked once, then kept
    assert screen_id(page) == 'contact' and page.inner_text('#i2msg') == 'Is that your full name? Tap Continue to keep it.'
    cont(page)
    assert screen_id(page) == 'confirmSend'
    cont(page)
    m = page.inner_text('#i2msg')
    assert m == 'Please add a tick in the box that starts "I\'m 18 or older", a tick in the box that starts "I understand", your typed name as a signature (at least 2 characters, with a letter).', m
    assert page.get_attribute('#a_agreeTrue', 'aria-invalid') == 'true' and page.get_attribute('#a_agreeTrial', 'aria-invalid') == 'true'
    assert not page.locator('#i2 .i2-sent').count()


def test_minimal_send_has_all_8_backend_groups(open_page):
    """app.intake refuses a send without: name, email, phone, city, 2 titles, settings, pay floor, and agreeTrue + agreeTrial +
    signature. Only the required answers typed, two boxes ticked: every one is there."""
    page = start(open_page, preview=True)
    fill_minimal(page)
    sign(page)
    b = send(page)
    assert b['name'] == 'Pat Example' and b['email'] == 'pat@example.com' and b['phone'] == '732-555-0100' and b['city'] == 'Edison, NJ'
    assert b['titles'] == 'Office Manager\nExecutive Assistant' and b['settings'] == ['Hybrid'] and b['payFloor'] == '65000'
    assert b['agreeAdult'] is True and b['agreeTrue'] is True and b['agreeTrial'] is True and b['signature'] == 'Pat Example'
    assert b['termsVersion'] == '2026-11-12' and b['v2']['version'] == '4' and 'profileStrength' not in b['v2']
    assert b['v2']['resumePlan'] == 'later' and b['v2']['textOk'] is False
    assert not [x for x in page.blocked if x.startswith('POST')], 'preview mode sent something'


def test_two_boxes_set_three_flags(open_page):
    page = start(open_page, INTAKE_DONE, preview=True)
    at(page, 'confirmSend')
    boxes = page.locator('#i2 input[type=checkbox]')
    assert boxes.count() == 2, 'Send has two boxes'
    a, t = page.inner_text('#a_agreeTrue'), page.inner_text('#a_agreeTrial')
    assert a == ("I'm 18 or older, and everything I entered is true. I understand nothing goes on a document unless I said it is true, "
                 "and that I approve every document before it is used."), a
    assert t == ('I understand it is free for %s days, that I submit all applications myself, and that no job, interview or pay is '
                 'promised. I agree to the Terms of Service and Privacy Policy.' % PRICES['trial_days']), t
    assert page.get_attribute('#a_agreeTrial a[href="/terms/"]', 'target') == '_blank' and page.locator('#a_agreeTrial a[href="/privacy/"]').count() == 1
    flags = lambda: page.evaluate('(p => [p.agreeAdult, p.agreeTrue, p.agreeTrial])(window.__i2payload())')
    assert flags() == [False, False, False]
    page.check('#i2 [data-b="agreeTrue"]')
    assert flags() == [True, True, False]
    page.check('#i2 [data-b="agreeTrial"]')
    assert flags() == [True, True, True]
    page.uncheck('#i2 [data-b="agreeTrue"]')
    assert flags() == [False, False, True]
    page.check('#i2 [data-b="agreeTrue"]')
    saved = page.evaluate("JSON.parse(localStorage.getItem('sp_intake2_preview'))")
    assert not any(k in saved for k in ('agreeAdult', 'agreeTrue', 'agreeTrial', 'signature')), 'an agreement was saved'


def test_text_ok_on_contact_and_never_restored(open_page):
    page = start(open_page, INTAKE_DONE, preview=True)
    at(page, 'contact')
    box = page.locator('#i2 [data-b2="textOk"]')
    assert box.count() == 1 and not box.is_checked()
    assert 'Optional: you may text me about my search at this number. Message and data rates may apply. Reply STOP anytime.' in visible_text(page)
    box.check()
    assert page.evaluate('window.__i2payload().v2.textOk') is True
    saved = page.evaluate("JSON.parse(localStorage.getItem('sp_intake2_preview'))")
    assert 'textOk' not in saved.get('v2', {}) and 'textOk' not in saved
    at(page, 'confirmSend')
    assert page.locator('#i2 [data-b2]').count() == 0, 'the text-message box is still on Send'
    assert 'Texts about your search: yes' in visible_text(page)
    page.reload(wait_until='load')
    page.wait_for_timeout(500)
    at(page, 'contact')
    assert not page.locator('#i2 [data-b2="textOk"]').is_checked() and page.evaluate('window.__i2payload().v2.textOk') is False


def test_resume_fills_only_blanks_and_sends_nothing_unseen(open_page):
    st = copy.deepcopy(INTAKE_DONE)
    st.update({'name': 'Typed Name', 'email': '', 'phone': '', 'jobNowTitle': 'My Own Title', 'education': ''})
    page = start(open_page, st, preview=True)
    at(page, 'resume')
    page.set_input_files('#i2file', files=[{'name': 'resume.txt', 'mimeType': 'text/plain', 'buffer': RESUME}])
    page.wait_for_timeout(900)
    said = page.inner_text('#i2readsay')
    assert said.startswith('We read: My Own Title at Acme Payroll, your current job, about ') and said.endswith(", Bachelor's degree."), said
    p = payload(page)
    assert p['jobNow'] == 'Acme Payroll, My Own Title' and p['stillThere'] == 'Yes' and p['education'] == "Bachelor's degree", p
    assert p['name'] == 'Typed Name' and p['email'] == 'jordan@example.test' and p['phone'] == '732-555-0100', 'blanks only'
    assert p['school'] == '' and p['licenses'] == '' and p['linkedin'] == '', 'the resume sent an answer the client never saw'
    page.click('#i2 [data-act="fix"]')
    page.wait_for_timeout(200)
    page.fill('#f_jobNowEmployer', 'Acme Payroll Inc')
    assert page.inner_text('#i2readsay').startswith('We read: My Own Title at Acme Payroll Inc,'), 'the line does not say what is in the boxes'
    at(page, 'titles')
    assert page.evaluate("[...document.querySelectorAll('#i2 [data-title]')].map(e => [e.getAttribute('data-title'), e.checked])")[:2] == [
        ['Account Executive', False], ['Sales Representative', False]], 'titles from the resume should be offered unticked'
    assert 'From your resume' in visible_text(page)
    at(page, 'contact')
    assert 'We filled these in from your resume. Please check them.' in visible_text(page)
    assert page.input_value('#f_name') == 'Typed Name' and page.input_value('#f_email') == 'jordan@example.test'
    at(page, 'confirmSend')
    text = visible_text(page)
    assert "Education: Bachelor's degree (from your resume)" in text and 'My Own Title at Acme Payroll Inc' in text


def test_unreadable_resume_is_attached_and_said_kindly(open_page):
    page = start(open_page, preview=True)
    at(page, 'resume')
    page.set_input_files('#i2file', files=[{'name': 'resume.rtf', 'mimeType': 'application/rtf', 'buffer': b'{\\rtf1 x}'}])
    page.wait_for_timeout(600)
    assert 'Your file is attached. We could not read it here, and that is fine. We read it ourselves.' in visible_text(page)
    assert page.evaluate('window.__i2payload().v2.resumePlan') == 'attached'


# ---------------- older drafts and links ----------------
def open_saved(page, state):
    page.evaluate("s => { s._saved = Date.now(); localStorage.setItem('sp_intake2_preview', JSON.stringify(s)); }", state)
    page.reload(wait_until='load')
    page.wait_for_timeout(350)


def test_every_old_saved_place_opens_on_its_screen(open_page):
    page = start(open_page, preview=True)
    for i, old in enumerate(OLD_IDS):
        open_saved(page, dict(copy.deepcopy(INTAKE_DONE), _at=i))
        assert screen_id(page) == TO_NEW[old], (i, old, screen_id(page))
        assert (SHORTER in visible_text(page)) == (old not in ORDER), (i, old)
    for at_, old in ((101, 'situation'), (109, 'where'), (135, 'review'), (199, 'confirmSend')):  # 100 + R46_ORDER (199: past its end)
        assert R46_ORDER[min(len(R46_ORDER) - 1, at_ - 100)] == old
        open_saved(page, dict(copy.deepcopy(INTAKE_DONE), _at=at_))
        assert screen_id(page) == TO_NEW[old], (at_, old, screen_id(page))
    for bad in (-1, 37, 99, 'x', None):
        st = dict(copy.deepcopy(INTAKE_DONE), _at=bad)
        open_saved(page, st)
        assert screen_id(page) == 'welcome', bad


def test_the_form_saves_its_place_as_an_old_ids_index(open_page):
    """each screen's place is written as its index in OLD_IDS (welcome 0, resume 5, titles 17, where 4, contact 2, Send 36), so a
    draft saved here opens on the same screen in a page still running the older script, and the other way round"""
    page = start(open_page, INTAKE_DONE, preview=True)
    saved = lambda: page.evaluate("JSON.parse(localStorage.getItem('sp_intake2_preview'))._at")
    for sid in ORDER[1:]:
        cont(page)
        assert screen_id(page) == sid and saved() == OLD_IDS.index(sid), (sid, saved())
    assert [OLD_IDS.index(s) for s in ORDER] == [0, 5, 17, 4, 2, 36]
    # the older script opens a draft saved on the short form's where screen on its own where screen
    at(page, 'titles')
    cont(page)
    assert screen_id(page) == 'where' and saved() == 4
    page.route('**/assets/intake2.js*', lambda r: r.fulfill(status=200, content_type='text/javascript', body=old_script()))
    page.reload(wait_until='load')
    page.wait_for_timeout(400)
    assert screen_id(page) == 'where'


def old_script():
    return subprocess.run(['git', '-C', ROOT, 'show', 'bf55758:assets/intake2.js'], capture_output=True, text=True, check=True).stdout


def test_a_full_old_draft_sends_every_old_answer_unchanged(open_page):
    """the oracle is the older form itself (assets/intake2.js at bf55758, live before the short intake): the same saved answers
    must send the same body, apart from v2.version (3 to 4) and v2.profileStrength (no longer computed)"""
    old = start(open_page, None, preview=True)
    old.route('**/assets/intake2.js*', lambda r: r.fulfill(status=200, content_type='text/javascript', body=old_script()))
    open_saved(old, FULL)
    assert old.evaluate('typeof window.__i2payload') == 'function'
    before = payload(old)
    page = start(open_page, None, preview=True)
    open_saved(page, FULL)
    after = payload(page)
    assert before['v2'].pop('version') == '3' and after['v2'].pop('version') == '4'
    assert 'profileStrength' in before['v2'] and 'profileStrength' not in after['v2']
    before['v2'].pop('profileStrength')
    diff = sorted(set(k for k in set(before) | set(after) if before.get(k) != after.get(k)) |
                  set('v2.' + k for k in set(before['v2']) | set(after['v2']) if before['v2'].get(k) != after['v2'].get(k)))
    assert before == after, diff
    # a sample of what that means: answers to screens the short form no longer has are all still sent
    assert after['workAuth'] == 'Yes' and after['school'] == 'Rutgers University, 2012' and after['gapWords'] == 'Caring for a parent in 2024.'
    assert after['v2']['whyShare'] == 'I want more room to grow.' and after['v2']['dealBreakers'] == ['Night shifts'] and after['excludeEmployers'] == 'Acme Corp'
    assert screen_id(page) == 'confirmSend' and SHORTER in visible_text(page) and 'We also kept the other answers you gave earlier.' in visible_text(page)


def test_finish_later_link_opens_and_keeps_every_answer(open_page):
    local = start(open_page, None, preview=True)
    open_saved(local, FULL)
    want = payload(local)
    page = with_backend(open_page, 'supabase', reply=replies(intakeDraftLoad={'ok': True, 'draft': FULL}, intakeDraftDone={'ok': True}, intakeDraftSave={'ok': True}))
    go_to(page, '/start/v2/?d=' + 'c' * 40, 600)
    assert 'Your saved answers are ready' in visible_text(page)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(600)
    assert 'Your emailed answers are here' in visible_text(page) and screen_id(page) == 'confirmSend'
    assert payload(page) == want
    assert 'd=' not in page.evaluate('location.search')
    assert [c.get('action') for m, u, c in page.calls if m == 'POST' and c.get('action') != 'ievent'] == ['intakeDraftLoad', 'intakeDraftDone']
    # the short form's own finish-later draft keeps the place as an OLD_IDS index
    at(page, 'resume')
    page.click('#i2 [data-act="later"]')
    page.wait_for_timeout(200)
    page.fill('#i2lateremail', 'sam@example.com')
    page.click('#i2 [data-act="latersend"]')
    page.wait_for_timeout(600)
    saves = [c for m, u, c in page.calls if c.get('action') == 'intakeDraftSave']
    assert len(saves) == 1 and saves[0]['draft']['_at'] == OLD_IDS.index('resume'), saves
    assert not any(k in saves[0]['draft'] for k in ('agreeAdult', 'agreeTrue', 'agreeTrial', 'signature', 'textOk'))


def test_old_links_and_paths_still_work(open_page):
    page = open_page('/start/v2/')
    assert screen_id(page) == 'welcome'
    page = open_page('/start/classic')
    assert page.url.rstrip('/').endswith('/start') and screen_id(page) == 'welcome'
    page = open_page('/intake/', wait=1200)
    assert page.url.rstrip('/').endswith('/start') and screen_id(page) == 'welcome'


# ---------------- what leaves the device, and how the page behaves ----------------
def test_funnel_ping_never_carries_the_field(open_page):
    page = with_backend(open_page, 'supabase')
    go_to(page, '/start/', 600)
    cont(page)
    cont(page)
    page.click('#i2 [data-act="browse"]')
    page.wait_for_timeout(150)
    page.click('#i2 [data-fld="insurance"]')
    page.wait_for_timeout(150)
    at(page, 'where')
    at(page, 'contact')
    evs = [c for m, u, c in page.calls if c.get('action') == 'ievent']
    assert [e['screen'] for e in evs] == ['welcome', 'resume', 'titles', 'where', 'contact'], evs
    assert all(e['field'] == '' and set(e) == {'action', 'sid', 'screen', 'stop', 'field'} for e in evs), evs
    assert [e['stop'] for e in evs] == [0, 1, 2, 2, 3]


BANNED = re.compile(r'\b(delve|leverage|robust|seamless|crucial|pivotal|navigat\w*|landscape|journey)\b', re.I)


def test_wording_no_em_dash_and_no_banned_words(open_page):
    src = open(os.path.join(ROOT, 'assets', 'intake2.js'), encoding='utf-8').read()
    assert '—' not in src and '&mdash;' not in src, 'an em dash in the intake script'
    for p in ('start/index.html', 'start/v2/index.html'):
        assert '—' not in open(os.path.join(ROOT, p), encoding='utf-8').read(), p
    page = start(open_page, INTAKE_DONE, preview=True)
    texts = []
    for sid in ORDER:
        at(page, sid)
        for k in ('move', 'commute', 'skip', 'ref'):
            if page.locator('#i2 [data-open="%s"][aria-expanded="false"]' % k).count():
                page.click('#i2 [data-open="%s"]' % k)
                page.wait_for_timeout(120)
        texts.append(visible_text(page))
    sign(page)
    send(page)
    texts.append(page.inner_text('#i2 .i2-done').split('Preview: what this would send')[0])
    for t in texts:
        assert '—' not in t, t[:200]
        assert not BANNED.search(t), BANNED.search(t).group(0)


def test_one_sam_on_every_step_each_with_his_own_move_and_short_timing(open_page):
    """the road look (Dec 23, 2026): one Sam in the scene above the form, on every step: a wave, a tick at each new stop, a cheer at the
    end (each once per page view: test_sam_placements.py). He is never redrawn while the same stop is on screen."""
    src = open(os.path.join(ROOT, 'assets', 'intake2.js'), encoding='utf-8').read()
    assert len(re.findall(r'<span class="sam-live[^>]*>', src)) == 1 and 'data-timing' not in src
    page = start(open_page, INTAKE_DONE, preview=True)
    want = {'welcome': ('intake-hi', 'wave'), 'resume': ('intake-stop2', 'tick'), 'titles': ('intake-stop3', 'tick'), 'where': ('intake-stop3', 'tick'),
            'contact': ('intake-stop4', 'tick'), 'confirmSend': ('intake-stop5', 'tick')}
    look = "[...document.querySelectorAll('#i2 .sam-live')].map(s => [s.dataset.once, s.dataset.move])"
    for sid in ORDER:
        at(page, sid)
        assert page.evaluate(look) == [list(want[sid])], sid
    at(page, 'titles')
    page.evaluate("document.querySelector('#i2 .sam-live').__same = 1")
    at(page, 'where')
    assert page.evaluate("document.querySelector('#i2 .sam-live').__same") == 1, 'Sam was drawn again on the same stop'
    at(page, 'confirmSend')
    sign(page)
    send(page)
    assert page.evaluate(look) == [['intake-done', 'cheer']]
    # reduced motion (the checks' default): the still image stays, nothing is fetched for a moving Sam
    assert page.locator('#i2 .sam-live img[src^="/img/sam/3d/sam-cheer.webp"]').count() == 1


def test_no_repeating_timers(open_page):
    src = open(os.path.join(ROOT, 'assets', 'intake2.js'), encoding='utf-8').read()
    assert 'setInterval' not in src and 'requestAnimationFrame' not in src
    # two one-shot timers only: the request time limit and the 20-second resume-reading limit, each cleared when done
    assert len(re.findall(r'setTimeout\(', src)) == 2 and src.count('clearTimeout(') >= 3
    page = open_page(None)
    page.add_init_script("window.__iv = 0; const si = window.setInterval; window.setInterval = function () { window.__iv++; return si.apply(this, arguments); };")
    seed_intake(page)
    page.goto(page.base + '/start/', wait_until='load')
    page.wait_for_timeout(500)
    for sid in ORDER:
        at(page, sid)
    page.wait_for_timeout(2500)
    assert page.evaluate('window.__iv') == 0, 'a repeating timer was started'


@pytest.mark.parametrize('width', [390, 320])
def test_nothing_off_screen_on_a_phone(open_page, width):
    page = start(open_page, INTAKE_DONE, preview=True, width=width)
    page.set_viewport_size({'width': width, 'height': 844})
    off = '''w => [...document.querySelectorAll('#i2 *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height &&
      !e.closest('.hp, .vh') && getComputedStyle(e).position !== 'absolute' && (r.left < -0.5 || r.right > w + 0.5); }).map(e => e.outerHTML.slice(0, 80))'''
    for sid in ORDER:
        at(page, sid)
        for sel in ('[data-open][aria-expanded="false"]', '[data-act="browse"][aria-expanded="false"]', '[data-act="later"]'):
            while page.locator('#i2 ' + sel).count():
                page.locator('#i2 ' + sel).first.click()
                page.wait_for_timeout(120)
                if sel.endswith('later"]'):
                    break
        if sid == 'resume':
            page.set_input_files('#i2file', files=[{'name': 'resume.txt', 'mimeType': 'text/plain', 'buffer': RESUME}])
            page.wait_for_timeout(800)
            page.click('#i2 [data-act="fix"]')
            page.wait_for_timeout(150)
        bad = page.evaluate(off, width)
        assert not bad, (sid, bad[:5])
        assert page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 1, (sid, 'scrolls sideways')
    sign(page)
    send(page)
    assert not page.evaluate(off, width) and page.evaluate('document.documentElement.scrollWidth - innerWidth') <= 1


def test_optional_parts_never_block_and_stay_open_while_they_hold_an_answer(open_page):
    page = start(open_page, INTAKE_DONE, preview=True)
    at(page, 'where')
    page.click('#i2 [data-card][data-v="Hybrid"]')  # Remote and Hybrid: the commute link shows
    page.wait_for_timeout(120)
    for k in ('move', 'commute', 'skip'):
        page.click('#i2 [data-open="%s"]' % k)
        page.wait_for_timeout(120)
    page.locator('#i2 [data-c="relocating"][value="Yes, to New York"]').check()
    page.wait_for_timeout(150)
    page.fill('#own_avoid', 'Acme Corp')
    page.click('#i2 [data-add="avoid"]')
    page.wait_for_timeout(150)
    page.click('#i2 [data-open="move"]')  # tapping the link again does not hide an answer that will be sent
    page.wait_for_timeout(150)
    assert page.locator('#i2 [data-c="relocating"]:checked').count() == 1
    cont(page)
    assert screen_id(page) == 'contact', 'an optional part blocked'
    p = payload(page)
    assert p['relocating'] == 'Yes, to New York' and p['excludeEmployers'] == 'Acme Corp'
    at(page, 'where')
    assert page.get_attribute('#i2 [data-open="skip"]', 'aria-expanded') == 'true' and 'Acme Corp' in visible_text(page)
    # remote only: the commute link goes, and no commute is sent
    assert page.locator('#i2 [data-open="commute"]').count() == 1
    page.click('#i2 [data-card][data-v="Hybrid"]')  # Remote alone again
    page.wait_for_timeout(150)
    assert page.locator('#i2 [data-open="commute"]').count() == 0 and payload(page)['commute'] == ''


def test_send_shows_what_is_sent(open_page):
    page = start(open_page, INTAKE_DONE, preview=True)
    at(page, 'confirmSend')
    text = visible_text(page)
    p = payload(page)
    for v in (p['city'], ', '.join(p['titles'].split('\n')), '$65,000 a year', p['name'], p['email'], p['phone'], 'Work settings: Remote'):
        assert v in text, v
    for row in ('Resume', 'Looking for', 'Where', 'Lowest pay', 'Contact'):
        assert page.locator('#i2 .i2-revh', has_text=row).locator('[data-jump]').count() == 1, row
    page.locator('#i2 .i2-revh', has_text='Lowest pay').locator('[data-jump]').click()
    page.wait_for_timeout(250)
    assert screen_id(page) == 'where'


# ---------------- Continue while the resume is being read ----------------
# each read waits until the test releases it: __release() the latest, __rels[i]() the i-th
SLOW_READER = ("\n;(function () { var f = window.SPResume.fileText; window.__rels = []; window.SPResume.fileText = function (x) {"
               " return new Promise(function (ok) { var go = function () { ok(f(x)); }; window.__rels.push(go); window.__release = go; }); }; })();\n")
# every 20-second reading limit started is also cleared
TIMER_LOG = """window.__long = []; window.__cleared = [];
(function () { var st = window.setTimeout, ct = window.clearTimeout;
  window.setTimeout = function (fn, ms) { var id = st.apply(this, arguments); if (ms === 20000) window.__long.push(id); return id; };
  window.clearTimeout = function (id) { window.__cleared.push(id); return ct.apply(this, arguments); }; })();"""


def slow_page(open_page, state=None):
    page = open_page(None, width=390)
    page.add_init_script(TIMER_LOG)
    if state is not None:
        seed_intake(page, state)

    def reader(r):
        resp = r.fetch(max_redirects=0)
        r.fulfill(response=resp, body=resp.text() + SLOW_READER)
    page.route('**/assets/resume-read.js*', reader)
    page.route(page.base + '/start/', lambda r: r.fulfill(response=r.fetch(max_redirects=0), body=r.fetch(max_redirects=0).text().replace(' data-preview="off"', '')))
    page.goto(page.base + '/start/', wait_until='load')
    page.wait_for_timeout(500)
    at(page, 'resume')
    page.set_input_files('#i2file', files=[{'name': 'resume.txt', 'mimeType': 'text/plain', 'buffer': RESUME}])
    page.wait_for_timeout(300)
    assert page.evaluate('typeof window.__release') == 'function', 'the slow reader is not in place'
    return page


def test_continue_waits_while_the_resume_is_read_then_moves_on_by_itself(open_page):
    page = slow_page(open_page)
    assert 'Reading your resume' in page.inner_text('#i2')
    cont(page)
    assert screen_id(page) == 'resume', 'Continue left the resume screen while the resume was still being read'
    assert page.inner_text('#i2msg') == 'Still reading your resume. One moment.'
    page.wait_for_timeout(600)
    assert screen_id(page) == 'resume' and not [b for b in page.blocked if b.startswith('POST')], 'something was sent'
    page.evaluate('window.__release()')
    page.wait_for_timeout(600)
    # reading ended: the form moves on by itself, with everything the resume filled in already in place
    assert screen_id(page) == 'titles', 'the form did not move on once the resume was read'
    assert not page.locator('#i2msg').count()
    assert page.evaluate('document.activeElement && document.activeElement.id') == 'i2q', 'focus is not on the new question'
    assert 'From your resume' in visible_text(page) and page.locator('#i2 [data-title="Account Executive"]').count() == 1
    assert page.evaluate('window.__i2payload().email') == 'jordan@example.test'
    assert page.evaluate('window.__long.length') == 1 and page.evaluate('window.__long.every(id => window.__cleared.includes(id))'), 'the reading limit was left running'
    page.wait_for_timeout(500)
    assert screen_id(page) == 'titles', 'it moved on more than once'
    assert not [b for b in page.blocked if b.startswith('POST')]


def test_going_back_while_the_resume_is_read_cancels_the_move(open_page):
    page = slow_page(open_page)
    cont(page)
    assert screen_id(page) == 'resume'
    page.click('#i2 [data-nav=back]')
    page.wait_for_timeout(300)
    assert screen_id(page) == 'welcome'
    page.evaluate('window.__release()')
    page.wait_for_timeout(600)
    assert screen_id(page) == 'welcome', 'the form jumped ahead after the person went back'
    at(page, 'resume')
    assert page.inner_text('#i2readsay').startswith('We read: Account Executive at Acme Payroll')


def test_typing_in_the_finish_later_box_during_a_read_cancels_the_move(open_page):
    page = slow_page(open_page)
    cont(page)
    assert page.inner_text('#i2msg') == 'Still reading your resume. One moment.'
    page.click('#i2 [data-act="later"]')
    page.wait_for_timeout(200)
    page.fill('#i2lateremail', '')
    page.type('#i2lateremail', 'half@exam')
    page.evaluate('window.__release()')
    page.wait_for_timeout(700)
    assert screen_id(page) == 'resume', 'the form jumped away while the visitor was typing'
    assert page.input_value('#i2lateremail') == 'half@exam', 'the half-typed email was lost'
    assert page.evaluate('document.activeElement && document.activeElement.id') == 'i2lateremail', 'focus was pulled away'
    assert page.inner_text('#i2readsay').startswith('We read: Account Executive at Acme Payroll')
    assert page.evaluate('window.__long.every(id => window.__cleared.includes(id))')
    assert not [b for b in page.blocked if b.startswith('POST')]


def test_typing_in_a_resume_field_during_a_read_cancels_the_move(open_page):
    page = slow_page(open_page)
    cont(page)
    page.locator('#i2file').focus()  # any field on the resume screen
    page.evaluate('window.__release()')
    page.wait_for_timeout(600)
    assert screen_id(page) == 'resume'


def test_a_new_file_during_a_read_is_read_and_nothing_moves(open_page):
    page = slow_page(open_page)
    cont(page)
    page.set_input_files('#i2file', files=[{'name': 'second.txt', 'mimeType': 'text/plain',
                                             'buffer': b'Casey Morgan\ncasey@example.test\nExperience\nBarista, Starbucks, Jan 2022 - Present\n'}])
    page.wait_for_timeout(300)
    assert page.evaluate('window.__rels.length') == 2
    page.evaluate('window.__rels[0]()')  # the first file's read ends late: ignored
    page.wait_for_timeout(400)
    assert screen_id(page) == 'resume' and 'Reading your resume' in page.inner_text('#i2')
    page.evaluate('window.__rels[1]()')
    page.wait_for_timeout(600)
    assert screen_id(page) == 'resume', 'a new file was read and the form moved on by itself'
    assert page.inner_text('#i2readsay').startswith('We read: Barista at Starbucks'), page.inner_text('#i2readsay')
    assert page.evaluate('window.__long.length') == 2 and page.evaluate('window.__long.every(id => window.__cleared.includes(id))')


def test_back_and_return_during_a_read_moves_on_once_and_only_when_asked(open_page):
    page = slow_page(open_page)
    cont(page)
    page.click('#i2 [data-nav=back]')
    page.wait_for_timeout(250)
    cont(page)  # welcome -> resume again, still reading
    assert screen_id(page) == 'resume' and 'Reading your resume' in page.inner_text('#i2')
    page.evaluate('window.__release()')
    page.wait_for_timeout(600)
    assert screen_id(page) == 'resume', 'a Continue from before going Back moved the form on'
    cont(page)
    assert screen_id(page) == 'titles'
    # Back, return, Continue again while reading: exactly one move, to titles
    page = slow_page(open_page)
    cont(page)
    page.click('#i2 [data-nav=back]')
    page.wait_for_timeout(250)
    cont(page)
    cont(page)
    assert screen_id(page) == 'resume' and page.inner_text('#i2msg') == 'Still reading your resume. One moment.'
    page.evaluate('window.__release()')
    page.wait_for_timeout(800)
    assert screen_id(page) == 'titles', 'expected exactly one move to titles'


def test_no_resume_during_a_read_stops_the_reading_timer(open_page):
    page = slow_page(open_page)
    cont(page)
    page.click('#i2 [data-act="noresume"]')
    page.wait_for_timeout(300)
    assert page.evaluate('window.__long.length') == 1 and page.evaluate('window.__long.every(id => window.__cleared.includes(id))'), 'the 20-second reading limit was left running'
    page.evaluate('window.__release()')
    page.wait_for_timeout(500)
    assert screen_id(page) == 'resume' and page.locator('#f_history').count() == 1
    assert page.evaluate('window.__i2payload().v2.resumePlan') == 'build'


def _variant(**kw):
    st = copy.deepcopy(FULL)
    v2 = kw.pop('v2', {})
    st.update(kw)
    st['v2'].update(v2)
    return st


ORACLE_DRAFTS = {
    'required only': dict(copy.deepcopy(INTAKE_DONE), _at=35),
    'no resume, hourly pay, remote only': _variant(_at=6, history='Front desk at a clinic, 2019 to 2024', jobNowTitle='',
                                                   v2={'noResume': True, 'payUnit': 'Hourly', 'payFloor': '28/hr', 'settingsPick': ['Remote'], 'commuteMin': 30}),
    'clinical field, open to all, town in an old shape': _variant(_at=120, city='Edison NJ 08817',
                                                                  v2={'field': 'clinical', 'alsoOpen': [], 'settingsPick': ['Open to all'],
                                                                      'mod': {'clinical': {'specialty': 'Physical therapy'}}}),
    'flat module answers, legal field': _variant(_at=13, v2={'field': 'legal', 'alsoOpen': ['office'], 'mod': {'role': ['Attorney', 'Paralegal']}}),
    'old r46 place, no gap': _variant(_at=133, gaps='No', gapWords='', v2={'titles': ['Office Manager', 'Practice Manager', 'Office Administrator']}),
}


@pytest.mark.parametrize('name', sorted(ORACLE_DRAFTS))
def test_more_old_drafts_send_what_the_older_form_sent(open_page, name):
    """re-proof on five more drafts saved by the older form (bf55758 is the oracle): the same body, apart from version and profileStrength"""
    draft = ORACLE_DRAFTS[name]
    old = start(open_page, None, preview=True)
    old.route('**/assets/intake2.js*', lambda r: r.fulfill(status=200, content_type='text/javascript', body=old_script()))
    open_saved(old, draft)
    before = payload(old)
    page = start(open_page, None, preview=True)
    open_saved(page, draft)
    after = payload(page)
    assert before['v2'].pop('version') == '3' and after['v2'].pop('version') == '4'
    before['v2'].pop('profileStrength')
    assert before == after, name
