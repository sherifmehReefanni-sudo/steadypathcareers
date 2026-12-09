"""The intake form (/start/) opens, shows the honest price, and a person can move forward and back.
Nothing is ever submitted: the conftest blocks every POST, so no intake, funnel ping or "finish later" email can go out.

Dec 9, 2026 (plan C16, WP5): the "why" screen asks first for a short answer for applications and interviews (required, 300 characters at
most), then a private box (optional, never used on documents). Education, a proudest win OR numbers, and the gap wording when
there is a gap are required. Send checks every screen before it, so an older draft is taken to the first answer it is missing.
The payload carries v2.whyShare and version 3. The send checks run in the form's preview mode, which never calls the backend."""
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
    assert page.locator('#i2 [data-nav=next]').is_visible(), "Let's go button missing"


def test_forward_back_and_required_answer(open_page):
    page = open_page('/start/')
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(400)
    first = screen_title(page)
    choices = page.locator('#i2 [data-card]')
    assert first and choices.count() >= 3, 'first question did not appear after "Let\'s go"'

    page.click('#i2 [data-nav=next]')  # Continue with nothing picked
    page.wait_for_timeout(300)
    assert screen_title(page) == first, 'form moved on without an answer'
    assert page.locator('#i2 [role=alert]').count() or 'Please' in visible_text(page), 'no message asking for an answer'

    choices.first.click()
    page.wait_for_timeout(200)
    page.click('#i2 [data-nav=next]')
    page.wait_for_timeout(400)
    assert screen_title(page) != first, 'form did not move on after an answer'

    page.click('#i2 [data-nav=back]')
    page.wait_for_timeout(400)
    assert screen_title(page) == first, 'Back did not return to the first question'
    assert page.locator('#i2 [data-card][aria-checked=true]').count() == 1, 'the answer was lost after Back'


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
    btn = page.locator('#i2 [data-card]').first.bounding_box()
    assert btn and btn['x'] >= 0 and btn['x'] + btn['width'] <= 390, 'answer cards run off a phone screen'


# ---------------- Dec 9, 2026 (C16 WP5) ----------------
def old_draft():
    """answers saved before Dec 9, 2026: no shareable reason for looking and no education (a private reason is kept)"""
    st = copy.deepcopy(INTAKE_DONE)
    del st['education']
    del st['v2']['whyShare']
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
    for k in ('agreeAdult', 'agreeTrue', 'agreeTrial'):
        page.check('#i2 [data-b="%s"]' % k)
    page.fill('#i2 [data-k="signature"]', 'Pat Example')


def test_why_screen_public_answer_first_and_required(open_page):
    page = start(open_page, width=390)
    at(page, 'why')
    text = visible_text(page)
    assert screen_title(page) == 'Why are you looking for a new job?'
    assert 'Employers often ask this. Write one or two sentences we can use in your applications and interview prep. Keep it short and positive.' in text
    assert 'helps set the right tone' not in text, 'the old sentence that tied the private answer to cover letters is back'
    boxes = page.locator('#i2 textarea')
    assert boxes.count() == 2 and boxes.nth(0).get_attribute('data-k') == 'v2.whyShare' and boxes.nth(1).get_attribute('data-k') == 'v2.whyLooking', 'public question must come first'
    pub = page.locator('#i2 [data-k="v2.whyShare"]')
    assert page.inner_text('label[for="f_v2_whyShare"]').startswith('Your answer for applications and interviews')
    assert pub.get_attribute('aria-required') == 'true' and pub.get_attribute('maxlength') == '300'
    assert page.inner_text('label[for="f_v2_whyLooking"]') == 'Anything else about why you are looking? (private, optional)'
    assert 'Only Steady Path Careers sees this. It is never used on your documents or shared with employers.' in text
    count = page.locator('#f_v2_whyShare_n')
    assert count.inner_text() == '0 of 300 characters' and 'f_v2_whyShare_n' in (pub.get_attribute('aria-describedby') or '')
    box = pub.bounding_box()
    assert box and box['x'] >= 0 and box['x'] + box['width'] <= 390, 'the new box runs off a phone screen'

    cont(page)  # nothing typed: stays, with a message
    assert screen_id(page) == 'why' and 'Please add a sentence or two on why you are looking, for your applications and interviews.' in visible_text(page)
    assert pub.get_attribute('aria-invalid') == 'true'
    page.fill('#i2 [data-k="v2.whyShare"]', '   ')  # spaces are not an answer
    cont(page)
    assert screen_id(page) == 'why'

    page.fill('#i2 [data-k="v2.whyShare"]', 'x' * 350)  # capped at 300
    assert len(pub.input_value()) == 300 and count.inner_text() == '300 of 300 characters'
    page.fill('#i2 [data-k="v2.whyShare"]', 'I want a role with more room to grow.')
    cont(page)  # the private box left empty: optional
    assert screen_id(page) == 'know', 'the private box should be optional'
    v2 = page.evaluate('window.__i2payload().v2')
    assert v2['whyShare'] == 'I want a role with more room to grow.' and v2['whyLooking'] == '' and v2['version'] == '3', v2


def test_education_win_and_gap_wording_are_required(open_page):
    page = start(open_page)
    at(page, 'edu')
    # the same required marker and group label as the other required questions (fix round item 12)
    assert page.locator('#l_f_education .req').count() == 1, 'education has no required marker'
    assert page.get_attribute('#g_f_education', 'aria-labelledby') == 'l_f_education'
    assert 'We added a question since you started.' not in visible_text(page), 'a fresh form says a question was added'
    cont(page)
    assert screen_id(page) == 'edu' and 'Prefer not to show' in page.inner_text('#i2msg')
    page.locator('#i2 [data-c="education"][value="Prefer not to show"]').check()
    page.wait_for_timeout(150)
    cont(page)
    assert screen_id(page) != 'edu', 'an education answer did not let the form move on'

    at(page, 'win')
    cont(page)
    assert screen_id(page) == 'win' and 'a proudest win or a few numbers from your work (either one is fine)' in page.inner_text('#i2msg')
    page.fill('#i2 [data-k="numbers"]', 'Payroll for about 3,000 employees')  # numbers alone are enough
    cont(page)
    assert screen_id(page) == 'why'
    at(page, 'win')
    page.fill('#i2 [data-k="numbers"]', '')
    page.fill('#i2 [data-k="v2.proudestWin"]', 'Trained 12 new hires.')  # a win alone is enough
    cont(page)
    assert screen_id(page) == 'why'

    at(page, 'know')
    cont(page)
    assert screen_id(page) == 'docs', 'no gap answered: nothing on this screen is required'
    at(page, 'know')
    page.locator('#i2 [data-c="gaps"][value="Yes"]').check()
    page.wait_for_timeout(200)
    assert page.locator('#i2 [data-k="gapWords"]').get_attribute('aria-required') == 'true'
    cont(page)
    assert screen_id(page) == 'know' and 'how you want the gap described, in your own words' in page.inner_text('#i2msg')
    page.fill('#i2 [data-k="gapWords"]', 'Caring for a family member, now ready to return.')
    cont(page)
    assert screen_id(page) == 'docs'
    at(page, 'know')
    page.locator('#i2 [data-c="gaps"][value="No"]').check()
    page.wait_for_timeout(200)
    cont(page)
    assert screen_id(page) == 'docs'


def test_old_draft_is_walked_back_on_send(open_page):
    """answers saved before the new questions: Send goes to the first missing answer (education, then the reason), never sends"""
    page = start(open_page, old_draft(), preview=True)
    assert screen_id(page) == 'edu', 'an old draft should open at the first answer it is missing'
    assert visible_text(page).count('We added a question since you started.') == 1, 'no line saying the question is new'
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    assert screen_id(page) == 'edu' and 'Please add your highest education' in page.inner_text('#i2msg')
    assert not page.locator('#i2 .i2-sent').count(), 'an incomplete old draft was sent'
    page.locator('#i2 [data-c="education"][value="Some college"]').check()
    page.wait_for_timeout(150)
    at(page, 'confirmSend')
    cont(page)  # the agreement boxes and signature typed before are still there
    assert screen_id(page) == 'why' and 'Please add a sentence or two' in page.inner_text('#i2msg')
    assert not page.locator('#i2 .i2-sent').count()
    page.fill('#i2 [data-k="v2.whyShare"]', 'I want a shorter commute.')
    at(page, 'confirmSend')
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')  # no resume file in this test
    page.wait_for_timeout(500)
    sent = page.inner_text('#i2 .i2-sent pre')
    assert '"whyShare": "I want a shorter commute."' in sent and '"version": "3"' in sent and '"whyLooking": "My team is moving to another state."' in sent, sent
    assert '"education": "Some college"' in sent and '"name": "Sam Sample"' in sent
    assert not [b for b in page.blocked if b.startswith('POST')], 'preview mode sent something'


def test_finish_later_link_with_an_old_draft_opens_and_asks_for_the_new_answers(open_page):
    """/start/v2/?d= (mocked backend: nothing leaves the test): the old draft opens, keeps every answer, and asks for what is new"""
    page = with_backend(open_page, 'supabase', reply=replies(intakeDraftLoad={'ok': True, 'draft': old_draft()}, intakeDraftDone={'ok': True}))
    go_to(page, '/start/v2/?d=' + 'a' * 40, 600)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(600)
    assert 'Your emailed answers are here' in visible_text(page)
    assert screen_id(page) == 'edu', 'the old draft did not open at the first new required answer'
    assert 'We added a question since you started.' in visible_text(page)
    p = page.evaluate('window.__i2payload()')
    assert p['name'] == 'Sam Sample' and p['titles'] == 'Office Manager\nExecutive Assistant' and p['payFloor'] == '65000', p
    assert p['v2']['whyLooking'] == 'My team is moving to another state.' and p['v2']['whyShare'] == '' and p['v2']['version'] == '3'
    assert [c.get('action') for m, u, c in page.calls if m == 'POST' and c.get('action') != 'ievent'] == ['intakeDraftLoad', 'intakeDraftDone'], page.calls


def test_whyshare_is_kept_in_drafts_and_payload(open_page):
    page = start(open_page, INTAKE_DONE)
    saved = page.evaluate("JSON.parse(localStorage.getItem('sp_intake2'))")
    assert saved['v2']['whyShare'] == INTAKE_DONE['v2']['whyShare'], 'whyShare dropped from the saved answers (cleanState allow-list)'
    st = copy.deepcopy(INTAKE_DONE)
    st['v2']['whyShare'] = 'y' * 500  # a longer value saved somewhere else is cut to the screen's limit
    page = start(open_page, st)
    assert len(page.evaluate('window.__i2payload().v2.whyShare')) == 300


def test_know_screen_says_truthfully_who_sees_each_answer(open_page):
    page = start(open_page)
    at(page, 'know')
    page.locator('#i2 [data-c="gaps"][value="Yes"]').check()
    page.wait_for_timeout(200)
    text = visible_text(page)
    assert 'Employers never see these' not in text, 'the gap wording is used on documents, so the screen must not say employers never see these answers'
    assert 'Steady Path Careers uses your words in your documents and suggested answers when a gap comes up.' in text
    assert page.inner_text('label[for="f_v2_accommodations"]') == 'Anything we should plan around? (private, optional)'
    assert 'it is never used on your documents or shared with employers' in text


def test_welcome_and_contact_say_who_sends_to_employers(open_page):
    """fix round items 2 and 3: no screen says answers are never shared with employers while one answer is written for them"""
    page = start(open_page)
    text = visible_text(page)
    assert 'We never sell your answers. Nothing goes to an employer unless you send it yourself.' in text
    assert 'never sold or shared with employers' not in text
    at(page, 'contact')
    assert 'share them with employers' not in visible_text(page)
    at(page, 'know')
    page.locator('#i2 [data-c="gaps"][value="Yes"]').check()
    page.wait_for_timeout(200)
    assert 'Steady Path Careers uses your words in your documents and suggested answers when a gap comes up. We use your words, not ours.' in visible_text(page)
