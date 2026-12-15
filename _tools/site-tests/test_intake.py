"""The intake form (/start/) opens, shows the honest price, and a person can move forward and back.
Nothing is ever submitted: the conftest blocks every POST, so no intake, funnel ping or "finish later" email can go out.

Dec 9, 2026, short intake: six screens. The reason for looking, education, a proudest win or numbers and the gap wording are no
longer asked at sign-up; they are asked at the first Yes in the portal (test_portal.py checks that sheet, and the two optional
fields). Answers an older draft holds for them are still kept and sent. Send checks every screen before it, so an older draft is
taken to the first answer it is missing. The payload carries version 4. The send checks run in the form's preview mode, which
never calls the backend. More short-intake checks: test_intake_short.py."""
import copy

from conftest import INTAKE_DONE, PRICES as V, backend_post, seed_intake, visible_text
from test_backend_switch import go as go_to, replies, with_backend


def screen_title(page):
    return (page.text_content('#i2q') or '').strip()


def test_welcome_screen(open_page):
    page = open_page('/start/')
    text = visible_text(page)
    assert 'Hi, welcome.' in text
    assert 'Free for %s days' % V['trial_days'] in text, 'trial length from _tools/pricing.json missing from the welcome card'
    assert '$%s a month' % V['plan_monthly'] in text, 'price from _tools/pricing.json missing from the welcome card'
    assert page.locator('#i2 [data-nav=next]').is_visible(), 'Build my search button missing'
    assert page.inner_text('#i2 [data-nav=next]').strip() == 'Build my search', 'the start button label changed'


def test_forward_back_and_required_answer(open_page):
    page = open_page('/start/')
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(400)
    assert screen_title(page) == 'Start with your resume', 'the resume screen did not follow "Build my search"'
    page.click('#i2 [data-nav=next]')  # Add it later: the resume is not required
    page.wait_for_timeout(400)
    first = screen_title(page)
    assert first == 'What jobs should we find?'

    page.click('#i2 [data-nav=next]')  # Continue with nothing picked
    page.wait_for_timeout(300)
    assert screen_title(page) == first, 'form moved on without an answer'
    assert page.locator('#i2 [role=alert]').count() and 'Please add at least 2 job titles.' in visible_text(page), 'no message asking for an answer'

    for t in ('Payroll Analyst', 'Payroll Specialist'):
        page.fill('#own_title', t)
        page.click('#i2 [data-add="title"]')
        page.wait_for_timeout(150)
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(400)
    assert screen_title(page) != first, 'form did not move on after an answer'

    page.click('#i2 [data-nav=back]')
    page.wait_for_timeout(400)
    assert screen_title(page) == first, 'Back did not return to the titles question'
    assert page.locator('#i2 [data-title]:checked').count() == 2, 'the answers were lost after Back'


def test_nothing_was_sent(open_page):
    """The form talks to the backend from its first screen. Prove the safety block caught it and nothing else got out."""
    page = open_page('/start/')
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(500)
    posts = [b for b in page.blocked if b.startswith('POST')]
    assert posts, 'expected the funnel ping to be blocked (has the form stopped calling the backend?)'
    assert all(backend_post(b) for b in posts), 'unexpected POST target (not the live backend in assets/backend.js): %s' % posts


def test_works_on_a_phone(open_page):
    page = open_page('/start/', width=390, height=844)
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(400)
    at(page, 'where')
    btn = page.locator('#i2 [data-card]').first.bounding_box()
    assert btn and btn['x'] >= 0 and btn['x'] + btn['width'] <= 390, 'answer cards run off a phone screen'


# ---------------- Dec 9, 2026: older drafts in the short intake ----------------
def old_draft():
    """answers saved before Dec 9, 2026 on the review screen: one title only, no shareable reason, no education, a private reason"""
    st = copy.deepcopy(INTAKE_DONE)
    del st['education']
    del st['v2']['whyShare']
    st['v2']['titles'] = ['Office Manager']
    st['v2']['whyLooking'] = 'My team is moving to another state.'
    st['_at'] = 35  # saved on the review screen (35 is its place in the order drafts are saved under, OLD_IDS in intake2.js)
    return st


def start(open_page, state=None, preview=False, path='/start/', width=1280):
    page = open_page(None, width=width)
    if state is not None:
        seed_intake(page, state)
    if preview:  # the form's preview mode: no backend call at all, and Send shows what would be sent
        def serve(r):
            resp = r.fetch(max_redirects=0)
            r.fulfill(response=resp, body=resp.text().replace(' data-preview="off"', ''))
        page.route(page.base + path, serve)
    page.goto(page.base + path, wait_until='load')
    page.wait_for_timeout(600)
    return page


def at(page, screen):
    page.evaluate('id => window.__i2go(id)', screen)
    page.wait_for_timeout(250)


def cont(page):
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(350)


def screen_id(page):
    return page.get_attribute('#i2 [data-screen]', 'data-screen')


def sign(page):
    """the two boxes (box A is "18 or older" and "everything is true") and the typed signature"""
    for k in ('agreeTrue', 'agreeTrial'):
        page.check('#i2 [data-b="%s"]' % k)
    page.fill('#i2 [data-k="signature"]', 'Pat Example')


def test_old_draft_is_walked_back_on_send(open_page):
    """an old draft opens at the first answer the short form needs (a second title), never sends without it, and sends every
    old answer it holds (the private reason for looking) once it is complete"""
    page = start(open_page, old_draft(), preview=True)
    assert screen_id(page) == 'titles', 'an old draft should open at the first answer it is missing'
    assert visible_text(page).count('We made this form shorter. Your answers are kept.') == 1
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    assert screen_id(page) == 'titles' and 'Please add at least 2 job titles.' in page.inner_text('#i2msg')
    assert not page.locator('#i2 .i2-sent').count(), 'an incomplete old draft was sent'
    page.fill('#own_title', 'Executive Assistant')
    page.click('#i2 [data-add="title"]')
    page.wait_for_timeout(150)
    at(page, 'confirmSend')
    assert 'We also kept the other answers you gave earlier.' in visible_text(page)
    cont(page)  # the agreement boxes and signature ticked before are still there
    page.click('#i2nores [data-act="sendnoresume"]')  # no resume file in this test
    page.wait_for_timeout(500)
    sent = page.inner_text('#i2 .i2-sent pre')
    assert '"version": "4"' in sent and '"whyLooking": "My team is moving to another state."' in sent and '"whyShare": ""' in sent, sent
    assert '"titles": "Office Manager\\nExecutive Assistant"' in sent and '"name": "Sam Sample"' in sent and '"workAuth": "Yes"' in sent, sent
    assert '"agreeAdult": true' in sent and '"agreeTrue": true' in sent and '"agreeTrial": true' in sent
    assert not [b for b in page.blocked if b.startswith('POST')], 'preview mode sent something'


def test_finish_later_link_with_an_old_draft_opens_and_keeps_the_answers(open_page):
    """/start/v2/?d= (mocked backend: nothing leaves the test): the old draft opens, keeps every answer, and asks for what is missing"""
    page = with_backend(open_page, 'supabase', reply=replies(intakeDraftLoad={'ok': True, 'draft': old_draft()}, intakeDraftDone={'ok': True}))
    go_to(page, '/start/v2/?d=' + 'a' * 40, 600)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(600)
    assert 'Your emailed answers are here' in visible_text(page)
    assert screen_id(page) == 'titles', 'the old draft did not open at the first missing answer'
    assert 'We made this form shorter. Your answers are kept.' in visible_text(page)
    p = page.evaluate('window.__i2payload()')
    assert p['name'] == 'Sam Sample' and p['titles'] == 'Office Manager' and p['payFloor'] == '65000' and p['workAuth'] == 'Yes', p
    assert p['v2']['whyLooking'] == 'My team is moving to another state.' and p['v2']['whyShare'] == '' and p['v2']['version'] == '4'
    assert [c.get('action') for m, u, c in page.calls if m == 'POST' and c.get('action') != 'ievent'] == ['intakeDraftLoad', 'intakeDraftDone'], page.calls


def test_whyshare_is_kept_in_drafts_and_payload(open_page):
    page = start(open_page, INTAKE_DONE)
    saved = page.evaluate("JSON.parse(localStorage.getItem('sp_intake2'))")
    assert saved['v2']['whyShare'] == INTAKE_DONE['v2']['whyShare'], 'whyShare dropped from the saved answers (cleanState allow-list)'
    st = copy.deepcopy(INTAKE_DONE)
    st['v2']['whyShare'] = 'y' * 500  # a longer value saved somewhere else is cut to the old screen's limit
    page = start(open_page, st)
    assert len(page.evaluate('window.__i2payload().v2.whyShare')) == 300


def test_welcome_and_contact_say_who_sends_to_employers(open_page):
    """fix round items 2 and 3: no screen says answers are never shared with employers"""
    page = start(open_page)
    text = visible_text(page)
    assert 'We never sell your answers. Nothing goes to an employer unless you send it yourself.' in text
    assert 'never sold or shared with employers' not in text
    at(page, 'contact')
    assert 'share them with employers' not in visible_text(page)
