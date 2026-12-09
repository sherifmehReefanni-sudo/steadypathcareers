"""Intake bug-fix round r1 (Dec 9, 2026). Nothing is ever submitted: the conftest blocks every POST, and the Send checks run in the
form's preview mode, which never calls the backend.

1. Location: town AND state (or a ZIP) before moving on, sent in the one `city` field as "Town, ST" or "Town, ST 12345", the shape
   app.intake already splits (it reads the state from the first word after the comma). Old drafts with a town only are asked for
   the state when reopened, on this device and through a finish-later link.
2. The done screen ends on what happens next, with no profile strength percentage and no promised number of days.
3. No "Question N of M" counter (its total grew as people moved); the five named stops are the only progress shown.
4. Pay: "30/hr", "$30 an hour", "30 per hour", "65k", "$65,000", "65000/yr" are all read, and the understood value is shown back.
5. The urgency screen is optional and does not block.
6. Enter in a field with more fields after it moves to the next field; Enter in the last one is Continue.
7. Resume parser: "Title, Employer, dates" on one line no longer puts the client's own name in Employer.
9. Mobile keyboard and autofill attributes on the text fields."""
import copy
import re

from conftest import INTAKE_DONE, visible_text
from test_backend_switch import go as go_to, replies, with_backend
from test_intake import at, cont, screen_id, sign, start


def payload(page):
    return page.evaluate('window.__i2payload()')


# ---------------- 1. location ----------------
def test_where_screen_has_town_state_and_zip_with_autofill(open_page):
    page = start(open_page, width=390)
    at(page, 'where')
    town, state, zip_ = page.locator('#f_city'), page.locator('#f_locState'), page.locator('#f_locZip')
    assert town.get_attribute('autocomplete') == 'address-level2' and town.get_attribute('autocapitalize') == 'words'
    assert state.evaluate('e => e.tagName') == 'SELECT' and state.get_attribute('autocomplete') == 'address-level1'
    codes = state.evaluate('e => [...e.options].map(o => o.value).filter(Boolean)')
    assert len(codes) == 51 and 'NJ' in codes and 'DC' in codes, codes
    assert zip_.get_attribute('autocomplete') == 'postal-code' and zip_.get_attribute('inputmode') == 'numeric'
    for el in (town, state, zip_):
        box = el.bounding_box()
        assert box and box['x'] >= 0 and box['x'] + box['width'] <= 390, 'a location field runs off a phone screen'


def test_town_without_state_asks_for_the_state(open_page):
    page = start(open_page)
    at(page, 'where')
    page.fill('#f_city', 'Edison')
    cont(page)
    assert screen_id(page) == 'where', 'a town with no state moved on'
    assert 'your state' in page.inner_text('#i2msg')
    assert page.get_attribute('#f_locState', 'aria-invalid') == 'true'
    page.select_option('#f_locState', 'NJ')
    cont(page)
    assert screen_id(page) != 'where'
    assert payload(page)['city'] == 'Edison, NJ'


def test_typed_and_zip_forms_are_read(open_page):
    page = start(open_page)
    for typed, sent in (('Edison NJ 08817', 'Edison, NJ 08817'), ('Edison, NJ', 'Edison, NJ'), ('Edison nj', 'Edison, NJ'),
                        ('Brooklyn, New York', 'Brooklyn, NY'), ('Maplewood, NJ 07040', 'Maplewood, NJ 07040')):
        at(page, 'where')
        page.select_option('#f_locState', '')
        page.fill('#f_locZip', '')
        page.fill('#f_city', typed)
        cont(page)
        assert screen_id(page) != 'where', typed
        assert payload(page)['city'] == sent, (typed, payload(page)['city'])
    # a ZIP alone: the state is filled in from it and shown
    at(page, 'where')
    page.fill('#f_city', '')
    page.select_option('#f_locState', '')
    page.fill('#f_locZip', '08817')
    page.wait_for_timeout(150)
    assert page.input_value('#f_locState') == 'NJ'
    cont(page)
    assert screen_id(page) != 'where' and payload(page)['city'] == '08817, NJ'
    # a short ZIP is not read
    at(page, 'where')
    page.fill('#f_locZip', '0881')
    cont(page)
    assert screen_id(page) == 'where' and '5-digit ZIP' in page.inner_text('#i2msg')


def test_old_draft_with_a_town_only_is_asked_for_the_state(open_page):
    st = copy.deepcopy(INTAKE_DONE)
    st['city'] = 'Edison'
    st['_at'] = 35
    page = start(open_page, st, preview=True)
    assert screen_id(page) == 'where', 'an old draft with no state should open on the location screen'
    assert page.input_value('#f_city') == 'Edison', 'the town typed before was lost'
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    assert screen_id(page) == 'where' and 'your state' in page.inner_text('#i2msg'), 'Send went out with no state'
    page.select_option('#f_locState', 'NJ')
    at(page, 'confirmSend')
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(500)
    assert '"city": "Edison, NJ"' in page.inner_text('#i2 .i2-sent pre')
    assert not [b for b in page.blocked if b.startswith('POST')]


def test_finish_later_link_with_a_town_only_asks_for_the_state(open_page):
    st = copy.deepcopy(INTAKE_DONE)
    st['city'] = 'Edison'
    st['_at'] = 35
    page = with_backend(open_page, 'supabase', reply=replies(intakeDraftLoad={'ok': True, 'draft': st}, intakeDraftDone={'ok': True}))
    go_to(page, '/start/v2/?d=' + 'b' * 40, 600)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(600)
    assert screen_id(page) == 'where' and page.input_value('#f_city') == 'Edison'
    p = payload(page)
    assert p['name'] == 'Sam Sample' and p['payFloor'] == '65000' and p['v2']['whyShare'] == INTAKE_DONE['v2']['whyShare'], p


# ---------------- 2. done screen ----------------
def test_done_screen_says_what_happens_next_without_a_score(open_page):
    page = start(open_page, INTAKE_DONE, preview=True)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(500)
    done = ' '.join(page.inner_text('#i2 .i2-done').split('Preview: what this would send')[0].split())
    assert 'You are in. We will email you a sign-in link now, and again when your first matches are ready.' in done, done
    assert '%' not in done and 'strength' not in done.lower(), done
    assert not re.search(r'\b(business )?days?\b', done), 'the done screen promises a number of days: ' + done
    assert not page.locator('#i2 [role=progressbar]').count()


# ---------------- 3. progress ----------------
def test_no_question_counter_only_named_stops(open_page):
    page = start(open_page)
    cont(page)  # welcome -> first question
    seen = []
    for step in range(2):  # the first question, then (one tap) the field question
        text = visible_text(page)
        assert not re.search(r'Question \d+ of \d+', text), 'a question counter is back: ' + text[:200]
        seen.append(page.inner_text('#i2title'))
        page.locator('#i2 [data-card]').first.click() if step == 0 else None
        page.wait_for_timeout(600)
    page.locator('#i2 [data-tile="clinical"]').click()  # a field with 4 more screens: nothing on screen may grow
    page.wait_for_timeout(300)
    assert not re.search(r'Question \d+ of \d+', visible_text(page))
    assert all(re.match(r'Stop [1-5] of 5: \w', s, re.I) for s in seen), seen
    for sid in ('field', 'mod0', 'titles', 'confirmSend'):
        at(page, sid)
        assert not re.search(r'Question \d+ of \d+', visible_text(page)), sid


# ---------------- 4. pay ----------------
PAY = [('30/hr', 'Hourly', 62400, 'Understood: $30 an hour'), ('$30 an hour', 'Hourly', 62400, 'Understood: $30 an hour'),
       ('30 per hour', 'Hourly', 62400, 'Understood: $30 an hour'), ('65k', 'Yearly', 65000, 'Understood: $65,000 a year'),
       ('$65,000', 'Yearly', 65000, 'Understood: $65,000 a year'), ('65000/yr', 'Yearly', 65000, 'Understood: $65,000 a year')]


def test_pay_accepts_common_forms_and_shows_what_it_read(open_page):
    page = start(open_page)
    for typed, unit, year, said in PAY:
        at(page, 'pay')
        page.click('#i2 [data-unit="Yearly"]')
        page.fill('#f_v2_payFloor', typed)
        page.wait_for_timeout(150)
        assert said in page.inner_text('#i2payok'), (typed, page.inner_text('#i2payok'))
        p = payload(page)
        assert p['payFloor'] == str(year) and p['v2']['payType'] == unit and p['v2']['payFloorEntered'] == typed, (typed, p['payFloor'], p['v2']['payType'])
        cont(page)
        assert screen_id(page) != 'pay', typed


def test_unreadable_pay_shows_an_example(open_page):
    page = start(open_page)
    at(page, 'pay')
    page.fill('#f_v2_payFloor', 'sixty-five-ish')
    cont(page)
    assert screen_id(page) == 'pay'
    m = page.inner_text('#i2msg')
    assert '65000' in m and '30/hr' in m and 'Please add the lowest pay' not in m, m
    page.fill('#f_v2_payFloor', '')
    cont(page)
    assert 'the lowest pay you would accept' in page.inner_text('#i2msg')


# ---------------- 5. urgency ----------------
def test_urgency_screen_is_optional_and_does_not_block(open_page):
    page = start(open_page)
    at(page, 'urgency')
    assert 'ptional' in visible_text(page)
    assert not page.locator('#i2 .req').count(), 'an optional screen shows a required marker'
    cont(page)
    assert screen_id(page) == 'auth', 'the optional urgency screen blocked'


# ---------------- 6. Enter key ----------------
def test_enter_in_name_moves_to_the_next_field(open_page):
    page = start(open_page)
    at(page, 'contact')
    page.fill('#f_name', 'Pat Example')
    page.press('#f_name', 'Enter')
    page.wait_for_timeout(250)
    assert screen_id(page) == 'contact' and not page.locator('#i2msg').count(), 'Enter on the name field showed an error'
    assert page.evaluate('document.activeElement.id') == 'f_email'
    page.fill('#f_email', 'pat@example.com')
    page.press('#f_email', 'Enter')
    page.wait_for_timeout(250)
    assert page.evaluate('document.activeElement.id') == 'f_phone'
    page.fill('#f_phone', '732-555-0100')
    page.press('#f_phone', 'Enter')  # the last field: Continue, with the usual checks
    page.wait_for_timeout(400)
    assert screen_id(page) != 'contact'


# ---------------- 7. resume parser ----------------
SAMPLES = [
    ("Jordan Rivera\njordan@example.test | 732-555-0100\nAccount Executive, Acme Payroll, 2021 to present\n- Grew territory 30%\n"
     "Sales Representative, Brightline Telecom, 2017 - 2021\nEducation\nBachelor of Science, Rutgers University",
     'Account Executive', 'Acme Payroll'),
    ("Casey Morgan\nNewark, NJ 07102 | casey.m@example.test\nExperience\nBarista, Starbucks, Jan 2022 - Present\nCashier, ShopRite, 2019 - 2021",
     'Barista', 'Starbucks'),
    ("Dana Whitfield\n(201) 555-0147\ndana.w@example.test\nWORK HISTORY\nOffice Manager, Harbor Dental Group, Newark, NJ, 03/2020 - present\n"
     "Receptionist, Lakeview Clinic, 2016 - 2020", 'Office Manager', 'Harbor Dental Group'),
]


def test_parser_reads_title_employer_dates_on_one_line(open_page):
    page = start(open_page)
    for text, title, employer in SAMPLES:
        p = page.evaluate('t => window.__i2parse(t)', text)
        name = text.split('\n')[0]
        assert p['title'] == title and p['employer'] == employer, (title, p)
        assert name not in p['employers'], ('the client\'s own name read as an employer', p)


# ---------------- 9. keyboards and autofill ----------------
def attrs(page, sel):
    return page.evaluate("""s => { const e = document.querySelector(s); return e && { im: e.getAttribute('inputmode'), ac: e.getAttribute('autocomplete'),
        cap: e.getAttribute('autocapitalize'), ekh: e.getAttribute('enterkeyhint'), type: e.type }; }""", sel)


def test_keyboard_and_autofill_attributes(open_page):
    page = start(open_page)
    at(page, 'contact')
    assert attrs(page, '#f_name') == {'im': None, 'ac': 'name', 'cap': 'words', 'ekh': 'next', 'type': 'text'}
    assert attrs(page, '#f_email') == {'im': 'email', 'ac': 'email', 'cap': 'off', 'ekh': 'next', 'type': 'email'}
    assert attrs(page, '#f_phone') == {'im': 'tel', 'ac': 'tel', 'cap': 'off', 'ekh': 'go', 'type': 'tel'}
    at(page, 'where')
    assert attrs(page, '#f_city')['ekh'] == 'next' and attrs(page, '#f_locZip')['ekh'] == 'go'
    at(page, 'pay')
    a = attrs(page, '#f_v2_payFloor')
    assert a['ac'] == 'off' and a['cap'] == 'off' and a['ekh'] == 'next' and a['im'] == 'text', a  # text: "30/hr" and "65k" must be typable
    at(page, 'confirmSend')
    a = attrs(page, '#f_signature')
    assert a['cap'] == 'words' and a['ekh'] == 'send', a
