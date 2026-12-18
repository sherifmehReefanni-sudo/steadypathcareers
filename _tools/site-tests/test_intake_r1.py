"""Intake bug-fix round r1 (Dec 9, 2026). Nothing is ever submitted: the conftest blocks every POST, and the Send checks run in the
form's preview mode, which never calls the backend.

1. Location: town AND state (or a ZIP) before moving on, sent in the one `city` field as "Town, ST" or "Town, ST 12345", the shape
   app.intake already splits (it reads the state from the first word after the comma). Old drafts with a town only are asked for
   the state when reopened, on this device and through a finish-later link.
2. The done screen ends on what happens next, with no profile strength percentage and no promised number of days.
3. No "Question N of M" counter (its total grew as people moved); the five named stops are the only progress shown.
4. Pay: "30/hr", "$30 an hour", "30 per hour", "65k", "$65,000", "65000/yr" are all read, and the understood value is shown back.
5. (The urgency screen was removed with the short intake, Dec 9, 2026.)
6. Enter in a field with more fields after it moves to the next field; Enter in the last one is Continue.
7. Resume parser: "Title, Employer, dates" on one line no longer puts the client's own name in Employer.
9. Mobile keyboard and autofill attributes on the text fields.
Short intake (Dec 9, 2026): the location fields are on the "Where, and what pay?" screen with the work settings and the lowest pay,
so the location checks start from saved answers that hold those two (NO_CITY), and Continue then depends on the location alone."""
import copy
import re

import pytest

from conftest import INTAKE_DONE, visible_text
from test_backend_switch import go as go_to, replies, with_backend
from test_intake import at, cont, screen_id, sign, start


def payload(page):
    return page.evaluate('window.__i2payload()')


# every other required answer on the where screen given (Remote, 65000), and no town yet
NO_CITY = dict(copy.deepcopy(INTAKE_DONE), city='')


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


AREAS_WHERE = ('We search on-site and hybrid jobs in New Jersey, New York City and Nassau, Suffolk, Westchester and Rockland '
               'counties, and remote jobs open to people in your state.')
AREAS_WELCOME = ('We search on-site and hybrid jobs in New Jersey, New York City and nearby counties (Nassau, Suffolk, Westchester, '
                 'Rockland), and remote jobs open to people in your state.')
NY_OUT_NOTE = 'For now, in your part of New York we send remote jobs only, not on-site or hybrid jobs near you.'
NY_ANY_NOTE = ('In New York, on-site and hybrid matches cover New York City and Nassau, Suffolk, Westchester and Rockland counties. '
               'Elsewhere in New York we send remote jobs only, not on-site or hybrid jobs.')


def test_where_screen_names_the_areas_the_matcher_covers(open_page):
    """the welcome and "Where, and what pay?" lines say only what the Job matcher does (SERVICE AREA: on site and hybrid jobs in
    New Jersey, the five New York City boroughs, and Nassau, Suffolk, Westchester or Rockland County; remote jobs only when
    they hire in the client's state, as the Questions page says). "Near you in New York" and "remote jobs anywhere in the US"
    overstated it (owner review, Dec 10, 2026)."""
    page = start(open_page)
    text = visible_text(page)
    assert AREAS_WELCOME in text, 'the welcome screen does not name the areas'
    at(page, 'where')
    text = visible_text(page)
    assert AREAS_WHERE in text
    for wrong in ('near you in New York', 'remote jobs anywhere in the US', 'We search jobs in New York and New Jersey'):
        assert wrong not in text, wrong


def _where(page, town, state, zip_='', settings=('On site',)):
    """fill the where screen: town, state, ZIP and exactly these work settings (the saved answers hold Remote)"""
    at(page, 'where')
    page.fill('#f_city', town)
    page.select_option('#f_locState', state)
    page.fill('#f_locZip', zip_)
    for v in ('On site', 'Hybrid', 'Remote', 'Open to all'):
        card = page.locator('#i2 [data-card][data-v="%s"]' % v)
        on = card.get_attribute('aria-pressed') == 'true' or card.get_attribute('aria-checked') == 'true' or 'on' in (card.get_attribute('class') or '').split()
        if on != (v in settings):
            card.click()
    cont(page)


@pytest.mark.parametrize('width', [390, 1280])
def test_out_of_area_note_for_new_york(open_page, width):
    """the out-of-area note: upstate New York (ZIP 120 to 149) is told it gets remote jobs only; a New York ZIP that is
    surely in the area (NYC, Westchester 106-108, Long Island) gets no note; New York with no ZIP, or 105 and 109 (shared with
    Putnam and Orange counties), is told which areas get on-site and hybrid matches. Said once, never blocks, nothing saved
    changes."""
    page = start(open_page, NO_CITY, width=width)
    _where(page, 'Albany', 'NY', '12207')
    assert screen_id(page) == 'where'
    note = page.inner_text('#i2msg')
    assert note == NY_OUT_NOTE + ' Add Remote, or tap Continue to keep your answers.', note
    box = page.locator('#i2msg').bounding_box()
    assert box and box['x'] >= 0 and box['x'] + box['width'] <= width, 'the note runs off the screen'
    cont(page)
    assert screen_id(page) == 'contact', 'the note blocked'
    assert payload(page)['city'] == 'Albany, NY 12207'

    page = start(open_page, NO_CITY, width=width)
    _where(page, 'Ithaca', 'NY', '', ('Hybrid', 'Remote'))
    assert page.inner_text('#i2msg') == NY_ANY_NOTE + ' Tap Continue to keep your answers.'
    cont(page)
    assert screen_id(page) == 'contact'

    page = start(open_page, NO_CITY, width=width)
    _where(page, 'Carmel', 'NY', '10512')  # 105: Westchester and Putnam share it
    assert page.inner_text('#i2msg').startswith(NY_ANY_NOTE)

    for town, z in (('Brooklyn', '11201'), ('White Plains', '10601'), ('Riverhead', '11901')):
        page = start(open_page, NO_CITY, width=width)
        _where(page, town, 'NY', z)
        assert screen_id(page) == 'contact', '%s %s got a note: %s' % (town, z, page.inner_text('#i2msg'))

    page = start(open_page, NO_CITY, width=width)
    _where(page, 'Albany', 'NY', '12207', ('Remote',))  # remote only: nothing to say
    assert screen_id(page) == 'contact'

    page = start(open_page, NO_CITY, width=width)
    _where(page, 'Trenton', 'NJ', '', ('On site',))
    assert screen_id(page) == 'contact'


def test_town_without_state_asks_for_the_state(open_page):
    page = start(open_page, NO_CITY)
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


def fill_where(page, town, state='', zip_=''):
    page.fill('#f_locZip', zip_)
    page.select_option('#f_locState', state)
    page.fill('#f_city', town)
    page.wait_for_timeout(100)


# review blocker 1: the town field is never read for a state unless it has a comma; the select is the state
TOWNS = [('Port Washington', 'NY', '11050', 'Port Washington, NY 11050'), ('West New York', 'NJ', '07093', 'West New York, NJ 07093'),
         ('Fort Washington', 'PA', '', 'Fort Washington, PA'), ('New York', 'NY', '', 'New York, NY'), ('Washington', 'DC', '', 'Washington, DC'),
         ('Lake Oregon', 'WI', '', 'Lake Oregon, WI'), ('Indiana', 'PA', '', 'Indiana, PA'), ('Nevada', 'MO', '', 'Nevada, MO'),
         ('Kansas City', 'MO', '', 'Kansas City, MO'), ('St. Louis', 'MO', '', 'St. Louis, MO'), ('Washington', 'DC', '20001', 'Washington, DC 20001')]


def test_town_names_are_never_read_as_states(open_page):
    page = start(open_page, NO_CITY)
    for town, st, z, sent in TOWNS:
        at(page, 'where')
        fill_where(page, town, st, z)
        cont(page)
        assert screen_id(page) != 'where', town
        assert payload(page)['city'] == sent, (town, payload(page)['city'])
        assert page.evaluate("JSON.parse(localStorage.getItem('sp_intake2')).city") is not None
        page.reload(wait_until='load')  # after a reload the fields show exactly what was typed and picked
        page.wait_for_timeout(500)
        at(page, 'where')
        assert (page.input_value('#f_city'), page.input_value('#f_locState'), page.input_value('#f_locZip')) == (town, st, z), town


def test_comma_in_the_town_box_only_prefills_the_state(open_page):
    page = start(open_page, NO_CITY)
    for typed, picked, town, st in (('Edison, NJ', '', 'Edison', 'NJ'), ('Edison, New Jersey', '', 'Edison', 'NJ')):
        at(page, 'where')
        fill_where(page, typed, picked)
        page.locator('#f_locZip').focus()  # leaving the town box
        page.wait_for_timeout(150)
        assert (page.input_value('#f_city'), page.input_value('#f_locState')) == (town, st), typed
        cont(page)
        assert payload(page)['city'] == town + ', ' + st
    at(page, 'where')
    fill_where(page, 'Edison, NJ', 'PA')  # a state that is not the one picked is never removed (review spec rule 3)
    cont(page)
    assert screen_id(page) == 'where' and 'That looks like a different state. Check the town and state.' in page.inner_text('#i2msg') and page.input_value('#f_city') == 'Edison, NJ'
    for typed, us, said in (('Hamilton, Mercer County', True, 'Please type just the town or city name.'), ('Toronto, ON M5V 2T6', False, 'Type the town or city you live in or want to work near.')):
        at(page, 'where')
        fill_where(page, typed)
        page.locator('#f_locZip').focus()
        page.wait_for_timeout(150)
        assert page.input_value('#f_city') == typed, 'text after a comma that is not a state was dropped'
        assert page.locator('#i2nonus').is_visible() != us, typed
        cont(page)
        assert screen_id(page) == 'where' and said in page.inner_text('#i2msg'), typed
    assert 'Steady Path Careers works with job seekers in the United States right now.' in page.inner_text('#i2nonus')
    at(page, 'where')
    fill_where(page, 'Edison nj')  # no comma: all of it is the town, and the state is asked for
    cont(page)
    assert screen_id(page) == 'where' and page.input_value('#f_city') == 'Edison nj' and 'your state' in page.inner_text('#i2msg')


def test_town_is_required_and_zip_is_kept(open_page):
    page = start(open_page, NO_CITY)
    at(page, 'where')
    assert 'or your ZIP' not in visible_text(page)
    assert page.get_attribute('#f_city', 'aria-required') == 'true' and page.get_attribute('#f_locState', 'aria-required') == 'true'
    fill_where(page, '', 'NJ', '08817')
    cont(page)
    assert screen_id(page) == 'where' and 'Type the town or city you live in or want to work near.' in page.inner_text('#i2msg'), 'a ZIP alone moved on'
    fill_where(page, 'Edison', 'NJ', '08817-1234')
    cont(page)
    assert screen_id(page) != 'where' and payload(page)['city'] == 'Edison, NJ 08817'
    at(page, 'where')
    fill_where(page, 'Edison', 'NJ', '0881')
    cont(page)
    assert screen_id(page) == 'where' and '5-digit ZIP' in page.inner_text('#i2msg')


def draft_with(city):
    st = copy.deepcopy(INTAKE_DONE)
    st['city'] = city
    st['_at'] = 35
    return st


def test_old_drafts_open_on_the_location_screen(open_page):
    for city, fields, ask in (('08817', ('', '', '08817'), 'type the town'), ('Edison NJ 08817', ('Edison', 'NJ', '08817'), 'check'),
                              ('Port Washington NY', ('Port Washington', 'NY', ''), 'check'), ('Edison', ('Edison', '', ''), 'your state'),
                              # no comma and not "Town ST" in capitals: all of it is the town, never a state
                              ('West New York', ('West New York', '', ''), 'your state'), ('Edison nj', ('Edison nj', '', ''), 'your state'),
                              ('Fort Washington Pennsylvania', ('Fort Washington Pennsylvania', '', ''), 'your state')):
        page = start(open_page, draft_with(city), preview=True)
        assert screen_id(page) == 'where', city
        assert (page.input_value('#f_city'), page.input_value('#f_locState'), page.input_value('#f_locZip')) == fields, city
        assert ask in visible_text(page).lower() or ask in (page.inner_text('#i2msg') if page.locator('#i2msg').count() else ''), (city, visible_text(page)[:300])
    # the split shapes are shown to confirm, then sent in the usual shape
    page = start(open_page, draft_with('Edison NJ 08817'), preview=True)
    cont(page)
    assert screen_id(page) != 'where' and payload(page)['city'] == 'Edison, NJ 08817'
    # a draft already in the usual shape does not stop there
    page = start(open_page, draft_with('Maplewood, NJ 07040'), preview=True)
    assert screen_id(page) == 'confirmSend'  # the review screen's answers are on Send now


def test_old_draft_with_a_town_only_is_asked_for_the_state(open_page):
    page = start(open_page, draft_with('Edison'), preview=True)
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


def test_finish_later_links_with_old_location_shapes(open_page):
    for city, fields in (('Edison', ('Edison', '', '')), ('08817', ('', '', '08817')), ('Edison NJ 08817', ('Edison', 'NJ', '08817'))):
        page = with_backend(open_page, 'supabase', reply=replies(intakeDraftLoad={'ok': True, 'draft': draft_with(city)}, intakeDraftDone={'ok': True}))
        go_to(page, '/start/v2/?d=' + 'b' * 40, 600)
        page.click('#i2 [data-draft="use"]')
        page.wait_for_timeout(600)
        assert screen_id(page) == 'where', city
        assert (page.input_value('#f_city'), page.input_value('#f_locState'), page.input_value('#f_locZip')) == fields, city
        p = payload(page)
        assert p['name'] == 'Sam Sample' and p['payFloor'] == '65000' and p['v2']['whyShare'] == INTAKE_DONE['v2']['whyShare'], p


# ---------------- 2. done screen ----------------
# Dec 9, 2026 (owner decision 2): the done screen says what happens next with the approved timing lines only
DONE = ('You are in. Check your email for your sign-in link. '
        'Links are limited to 5 a day. We set up your search within 2 business days and email you the job titles we suggest. '
        'We aim for 5 to 10 matches a week. When you say Yes to a job, we ask a few quick questions for your documents. Your resume, '
        'cover letter and interview prep usually arrive within 1 to 2 business days of your Yes.')
APPROVED_TIMES = ['within 2 business days', 'within 1 to 2 business days of your Yes']


def test_done_screen_says_what_happens_next_without_a_score(open_page):
    page = start(open_page, INTAKE_DONE, preview=True)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(500)
    done = ' '.join(page.inner_text('#i2 .i2-done').split('Preview: what this would send')[0].split())
    assert DONE in done, done
    assert '%' not in done and 'strength' not in done.lower(), done
    rest = done
    for ok in APPROVED_TIMES:
        rest = rest.replace(ok, '')
    assert not re.search(r'\b(business )?days?\b|\bhours?\b|\bminutes?\b', rest.replace('5 a day', '')), 'a timing promise that is not an approved line: ' + done
    assert not page.locator('#i2 [role=progressbar]').count()


def test_done_screen_for_a_returning_client(open_page):
    """Dec 17, 2026: app.intake answers {ok: true} for every address and the backend emails the usual sign-in
    link to it, new or already a client's. The screen says the same thing for every answer (it never tells a stranger the email
    is a client's), the page asks for no sign-in link itself, and an older backend's answer (clientId, token) changes nothing."""
    said = DONE
    for ans in ({'ok': True}, {'ok': True, 'clientId': '', 'token': ''}, {'ok': True, 'clientId': 'C-123', 'token': 'tok_x_123'}):
        page = with_backend(open_page, 'supabase', reply=replies(intake=ans))
        seed = __import__('conftest').seed_intake
        seed(page)
        go_to(page, '/start/', 600)
        at(page, 'confirmSend')
        sign(page)
        cont(page)
        page.click('#i2nores [data-act="sendnoresume"]')
        page.wait_for_timeout(800)
        text = ' '.join(page.inner_text('#i2 .i2-done').split())
        assert said in text and 'Sign in to your portal' not in text, (ans, text)
        links = [c for m, u, c in page.calls if m == 'POST' and c.get('action') == 'requestLink']
        assert links == [], (ans, links)
        assert page.evaluate("localStorage.getItem('sp_token')") is None, ans
        assert page.locator('#i2 .i2-done .i2-ctas a.btn.gold').get_attribute('href') == '/portal/', ans



def test_a_name_refused_as_a_link_goes_back_to_the_contact_step(open_page):
    """Dec 17, 2026: app.intake refuses a name that reads as a web address, an email address or a phone number
    ({ok: false, error: 'no links', fields: ['name']}). The form says so plainly and opens the contact step with the name marked."""
    page = with_backend(open_page, 'supabase', reply=replies(intake={'ok': False, 'error': 'no links', 'fields': ['name']}))
    __import__('conftest').seed_intake(page)
    go_to(page, '/start/', 600)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(800)
    assert screen_id(page) == 'contact', screen_id(page)
    assert 'Please type your name without a web address, an email address or a phone number in it.' in visible_text(page)
    assert not page.locator('#i2 .i2-done').count()


def test_a_first_name_over_40_characters_goes_back_to_the_contact_step(open_page):
    """Dec 17, 2026: a first word over 40 characters has its own answer ({ok: false, error: 'name too long',
    fields: ['name']}), not the "no links" one. The form says so plainly and opens the contact step with the name marked."""
    page = with_backend(open_page, 'supabase', reply=replies(intake={'ok': False, 'error': 'name too long', 'fields': ['name']}))
    __import__('conftest').seed_intake(page)
    go_to(page, '/start/', 600)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(800)
    assert screen_id(page) == 'contact', screen_id(page)
    text = visible_text(page)
    assert 'Your first name is too long. Please keep it to 40 characters or fewer.' in text, text
    assert 'web address' not in text
    assert not page.locator('#i2 .i2-done').count()

# ---------------- 3. progress ----------------
def test_no_question_counter_only_named_stops(open_page):
    page = start(open_page, INTAKE_DONE)
    want = {'resume': 'Stop 2 of 5: Your resume', 'titles': 'Stop 3 of 5: Your search', 'where': 'Stop 3 of 5: Your search',
            'contact': 'Stop 4 of 5: You', 'confirmSend': 'Stop 5 of 5: Send'}
    cont(page)  # welcome -> resume
    for sid in ('resume', 'titles', 'where', 'contact', 'confirmSend'):
        assert screen_id(page) == sid
        text = visible_text(page)
        assert not re.search(r'Question \d+ of \d+', text), 'a question counter is back: ' + text[:200]
        assert page.inner_text('#i2title').lower() == want[sid].lower(), (sid, page.inner_text('#i2title'))
        if sid != 'confirmSend':
            cont(page)
    assert page.evaluate("[...document.querySelectorAll('.i2-stops li')].map(e => e.textContent)") == ['Start', 'Resume', 'Search', 'You', 'Send']


# ---------------- 4. pay ----------------
PAY = [('30/hr', 'Hourly', 62400, 'Understood: $30 an hour'), ('$30 an hour', 'Hourly', 62400, 'Understood: $30 an hour'),
       ('30 per hour', 'Hourly', 62400, 'Understood: $30 an hour'), ('65k', 'Yearly', 65000, 'Understood: $65,000 a year'),
       ('$65,000', 'Yearly', 65000, 'Understood: $65,000 a year'), ('65000/yr', 'Yearly', 65000, 'Understood: $65,000 a year')]


def test_pay_accepts_common_forms_and_shows_what_it_read(open_page):
    page = start(open_page, INTAKE_DONE)
    for typed, unit, year, said in PAY:
        at(page, 'where')
        page.click('#i2 [data-unit="Yearly"]')
        page.fill('#f_v2_payFloor', typed)
        page.wait_for_timeout(150)
        assert said in page.inner_text('#i2payok'), (typed, page.inner_text('#i2payok'))
        p = payload(page)
        assert p['payFloor'] == str(year) and p['v2']['payType'] == unit and p['v2']['payFloorEntered'] == typed, (typed, p['payFloor'], p['v2']['payType'])
        cont(page)
        assert screen_id(page) != 'where', typed


def test_unreadable_pay_shows_an_example(open_page):
    page = start(open_page, INTAKE_DONE)
    at(page, 'where')
    page.fill('#f_v2_payFloor', 'sixty-five-ish')
    cont(page)
    assert screen_id(page) == 'where'
    m = page.inner_text('#i2msg')
    assert '65000' in m and '30/hr' in m and 'Please add the lowest pay' not in m, m
    page.fill('#f_v2_payFloor', '')
    cont(page)
    assert 'the lowest pay you would accept' in page.inner_text('#i2msg')


def test_pay_hints_and_units(open_page):
    page = start(open_page)
    at(page, 'where')
    page.click('#i2 [data-unit="Yearly"]')
    page.fill('#f_v2_payFloor', '30')
    page.wait_for_timeout(150)
    assert 'Did you mean $30 an hour?' in page.inner_text('#i2payok')
    page.fill('#f_v2_payFloor', '15.50/hr')
    page.wait_for_timeout(150)
    assert 'Understood: $15.50 an hour' in page.inner_text('#i2payok')
    for typed in ('65k', '65000'):
        at(page, 'where')
        page.click('#i2 [data-unit="Hourly"]')
        page.fill('#f_v2_payFloor', typed)
        page.wait_for_timeout(200)
        assert 'Understood: $65,000 a year' in page.inner_text('#i2payok') and 'an hour' not in page.inner_text('#i2payok'), typed
        assert page.get_attribute('#i2 [data-unit="Yearly"]', 'aria-checked') == 'true', typed
        p = payload(page)
        assert p['payFloor'] == '65000' and p['v2']['payType'] == 'Yearly', p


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


def test_parser_job_header_table(open_page):
    """fixtures/job_headers.json: 27 job-header shapes. 23 were read right by the parser before r1 and must stay right; the 4
    one-line "Title, Employer, dates" shapes it got wrong are now right. Run in the page, the way the intake and portal read."""
    import json, os
    rows = json.load(open(os.path.join(os.path.dirname(__file__), 'fixtures', 'job_headers.json'), encoding='utf-8'))
    assert len(rows) >= 25
    page = start(open_page)
    got = page.evaluate('rs => rs.map(r => { const j = window.SPResume.parseFull(r.text).jobs[0] || {}; return [j.title || "", j.employer || ""]; })', rows)
    bad = [(r['case'], g) for r, g in zip(rows, got) if g != [r['title'], r['employer']]]
    assert not bad, bad


def test_placeholders_kept(open_page):
    page = start(open_page)
    at(page, 'contact')
    assert page.get_attribute('#f_phone', 'placeholder') == '732-555-0123'
    page.click('#i2 [data-open="ref"]')
    page.wait_for_timeout(200)
    assert page.get_attribute('#f_referred', 'placeholder') == 'First and last name'
    at(page, 'resume')
    page.click('#i2 [data-act="noresume"]')
    page.wait_for_timeout(300)
    assert page.get_attribute('#f_jobNowTitle', 'placeholder') == 'Business Operations Analyst'
    page.set_input_files('#i2file', files=[{'name': 'resume.txt', 'mimeType': 'text/plain', 'buffer': b'Paralegal, Smith Law\nJan 2019 to Present\n'}])
    page.wait_for_timeout(800)
    page.click('#i2 [data-act="fix"]')
    page.wait_for_timeout(200)
    assert page.get_attribute('#f_jobNowTitle', 'placeholder') == 'Business Operations Analyst'
    assert page.get_attribute('#f_jobNowEmployer', 'placeholder') == 'AT&T'
    assert page.get_attribute('#f_years', 'placeholder') == '8'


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
    at(page, 'where')  # town, state, ZIP, then the lowest pay: the last one-line field says Go
    assert attrs(page, '#f_city')['ekh'] == 'next' and attrs(page, '#f_locZip')['ekh'] == 'next'
    a = attrs(page, '#f_v2_payFloor')
    assert a['ac'] == 'off' and a['cap'] == 'off' and a['ekh'] == 'go' and a['im'] == 'text', a  # text: "30/hr" and "65k" must be typable
    at(page, 'confirmSend')
    a = attrs(page, '#f_signature')
    assert a['cap'] == 'words' and a['ekh'] == 'send', a


# ---------------- release review: town cleaning and refusals ----------------
# confirmation review spec: every input, for NJ and for NY picked. A string is what is sent; BAD, MIS and COMMA are the message shown.
BAD, MIS, COMMA = 'Type the town or city you live in or want to work near.', 'That looks like a different state. Check the town and state.', 'Please type just the town or city name.'
TABLE = [
    ('East New York', 'East New York, NJ', 'East New York, NY'), ('West New York', 'West New York, NJ', 'West New York, NY'),
    ('New York', BAD, 'New York, NY'),  # another state's name as the whole town is refused (rule 5); New York with NY is the exception
    ('East New York NY', MIS, 'East New York, NY'), ('West New York NJ', 'West New York, NJ', MIS), ('New York NY', MIS, 'New York, NY'),
    ('New York, NY', MIS, 'New York, NY'), ('Edison NJ', 'Edison, NJ', MIS), ('Edison, NJ', 'Edison, NJ', MIS), ('Edison N.J.', 'Edison, NJ', MIS),
    ('Edison, New Jersey', 'Edison, NJ', MIS),
    ('Edison New Jersey', 'Edison New Jersey, NJ', 'Edison New Jersey, NY'),  # a state name with no comma is never removed (rule 2d)
    ('Edison NJ 08817', 'Edison, NJ 08817', MIS), ('Edison, NJ 08817-1234', 'Edison, NJ 08817', MIS), ('08817', BAD, BAD),
    ('PO Box 5', BAD, BAD), ('Remote work', BAD, BAD), ('Anywhere', BAD, BAD), ('Nationwide', BAD, BAD), ('Newark DE', MIS, MIS),
    ('Port Washington', 'Port Washington, NJ', 'Port Washington, NY'), ('Fort Lee', 'Fort Lee, NJ', 'Fort Lee, NY'),
    ('Mount Laurel', 'Mount Laurel, NJ', 'Mount Laurel, NY'), ('Saint Louis', 'Saint Louis, NJ', 'Saint Louis, NY'),
    ("O'Fallon", "O'Fallon, NJ", "O'Fallon, NY"), ('Hamilton, Mercer County', COMMA, COMMA), ('Edison, NJ, USA', 'Edison, NJ', MIS),
]
OTHER = [('Indiana', 'PA', 'Indiana, PA'), ('Wyoming', 'PA', 'Wyoming, PA'), ('Delaware', 'OH', 'Delaware, OH'), ('Washington', 'PA', 'Washington, PA'),
         ('Nevada', 'MO', 'Nevada, MO'), ('Kansas', 'OK', 'Kansas, OK'), ('Washington', 'DC', 'Washington, DC'), ('D.C.', 'DC', BAD),
         ('Delaware Water Gap', 'PA', 'Delaware Water Gap, PA'), ('Washington Township', 'NJ', 'Washington Township, NJ'), ('St. Louis', 'MO', 'St. Louis, MO'),
         ('Remote', 'NJ', BAD), ('NJ', 'NJ', BAD), ('New Jersey', 'NJ', BAD), ('123', 'NJ', BAD), ('-', 'NJ', BAD), ('PO Box 5, Edison', 'NJ', BAD)]


def check_town(page, town, st, want):
    at(page, 'where')
    fill_where(page, town, st)
    page.locator('#f_locZip').focus()  # leave the town box, as a person does before Continue
    page.wait_for_timeout(120)
    said = page.inner_text('#i2locsay')
    cont(page)
    if want in (BAD, MIS, COMMA):
        assert screen_id(page) == 'where' and want in page.inner_text('#i2msg'), (town, st, page.inner_text('#i2msg') if page.locator('#i2msg').count() else screen_id(page))
        assert page.input_value('#f_city') == town, (town, 'the box was changed on a refusal')
        assert said == '', (town, said)
        return
    assert screen_id(page) != 'where', (town, st)
    assert payload(page)['city'] == want, (town, st, payload(page)['city'])
    assert said == 'We will search: ' + want, (town, st, said)  # shown is sent


def test_town_table_for_nj_and_ny(open_page):
    page = start(open_page, NO_CITY)
    for town, nj, ny in TABLE:
        check_town(page, town, 'NJ', nj)
        check_town(page, town, 'NY', ny)


def test_towns_named_like_states_and_not_towns(open_page):
    page = start(open_page, NO_CITY)
    for town, st, want in OTHER:
        check_town(page, town, st, want)


def test_shown_equals_sent_when_typing_and_on_an_old_draft(open_page):
    page = start(open_page, NO_CITY)
    at(page, 'where')
    fill_where(page, 'Edison NJ 08817', 'NJ')
    page.locator('#f_locState').focus()
    page.wait_for_timeout(150)
    assert (page.input_value('#f_city'), page.input_value('#f_locZip')) == ('Edison', '08817'), 'the cleaned town was not written back'
    assert page.inner_text('#i2locsay') == 'We will search: Edison, NJ 08817' == 'We will search: ' + payload(page)['city']
    page = start(open_page, draft_with('Edison NJ 08817'), preview=True)  # cleaned on load and shown, never silently on Continue
    assert screen_id(page) == 'where'
    assert (page.input_value('#f_city'), page.input_value('#f_locState'), page.input_value('#f_locZip')) == ('Edison', 'NJ', '08817')
    assert page.inner_text('#i2locsay') == 'We will search: ' + payload(page)['city'] == 'We will search: Edison, NJ 08817'


def test_old_draft_with_a_comma_in_the_town_opens_on_the_location_screen(open_page):
    page = start(open_page, draft_with('Hamilton, Mercer County, NJ 08690'), preview=True)
    assert screen_id(page) == 'where'
    assert (page.input_value('#f_city'), page.input_value('#f_locState'), page.input_value('#f_locZip')) == ('Hamilton, Mercer County', 'NJ', '08690')
    assert 'Please type just the town or city name.' in visible_text(page)


def test_welcome_says_setup_within_2_business_days(open_page):
    """owner decision Dec 9, 2026: setup is promised within 2 business days (the done screen promises no number of days)"""
    page = start(open_page)
    text = visible_text(page)
    assert 'What happens next: we go through your answers within 2 business days and email you. Matches show up in your portal.' in text
    assert '1 business day' not in text
