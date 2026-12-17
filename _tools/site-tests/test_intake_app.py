"""Intake app mode (Dec 10, 2026). The mobile app opens the intake in an in-app browser sheet at /start/?app=1.

Contract (backend and app builders rely on it):
- app mode is on with ?app=1, and stays on for that browser tab's session (other steps, a reload, a finish-later restore);
  a finish-later link opened later in a normal browser (a new session) is not in app mode;
- in app mode the intake body has app: true; outside it the body is exactly what it was;
- Dec 17, 2026: the backend answers {ok: true} for every address, new or already a client's, signs nobody
  in from the form and emails the usual sign-in link itself. The done screen is one screen for everyone: neutral words that
  never say whether an account exists, "Open the app" to steadypath://signin?email=<email>, no session kept, no requestLink
  sent by the page. An answer from an older backend (clientId, token, a one-time key k) changes nothing on the screen: the
  token and k are never stored, never in a link, never logged;
- app mode keeps a smaller "Open my portal in the browser" link (the usual portal link), so every step on the screen has a target;
- the app passes s (16 to 64 of A-Z a-z 0-9 _ -) with ?app=1; it is added as &s= to every steadypath://signin link, kept for the
  tab session, never sent to the backend, and dropped when missing or malformed.
Nothing real is sent: every backend call is answered by the mock in test_backend_switch.py."""
import copy
import json
from urllib.parse import quote

from conftest import INTAKE_DONE, seed_intake, visible_text
from test_backend_switch import go, replies, with_backend
from test_intake import at, cont, sign

KEY = 'zqAppKey/One+Time=Key&x'  # characters that must be encoded in the link
TOKEN_NEW = 'tok_new_client_123'
EMAIL = INTAKE_DONE['email']
S = 'zqState_abc-0123456789XYZ'  # a well-formed state value from the app
APP_WORDS = ('Check your email on this phone for your sign-in link and code. Open the link, or tap Open the app and sign in there. '
             'Links are limited to 5 a day. We set up your search within 2 business days')
# what the backend may answer: today's one answer, and the two shapes an older backend gave (a new address, an address on file)
ANSWERS = ({'ok': True}, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY}, {'ok': True, 'clientId': '', 'token': ''})
EXISTS = ('already exists', 'already have an account', 'account exists', 'existing account', 'already a client', 'welcome back',
          'already signed up', 'already registered')


def send(page, path):
    go(page, path, 600)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(900)
    return page


def intake_bodies(page):
    return [c for m, u, c in page.calls if m == 'POST' and c.get('action') == 'intake']


def backend(open_page, intake, logs=None):
    """a page with the backend mocked; page.logs holds every console line"""
    page = with_backend(open_page, 'supabase', reply=replies(intake=intake, intakeDraftLoad={'ok': True, 'draft': draft()}, intakeDraftDone={'ok': True}))
    page.logs = logs if logs is not None else []
    page.on('console', lambda m: page.logs.append(m.text))
    return page


def draft():
    st = copy.deepcopy(INTAKE_DONE)
    st['_at'] = 0
    return st


def cta(page):
    a = page.locator('#i2 .i2-done .i2-ctas a.btn.gold')
    assert a.count() == 1
    return a.inner_text().strip(), a.get_attribute('href')


def app_link(k=None, email=None, s=None):
    return 'steadypath://signin?' + ('k=' + quote(k, safe='') if k else 'email=' + quote(email, safe='')) + ('&s=' + quote(s, safe='') if s else '')


def forms(v):
    """a secret as it could show up: raw, URL-encoded (both ways), HTML-escaped and JSON-escaped"""
    from html import escape
    from urllib.parse import quote_plus
    return {v, quote(v, safe=''), quote_plus(v), escape(v), json.dumps(v)[1:-1]}


def assert_no_leak(page, secret, allowed_href=None):
    """the secret (any form) is nowhere but in the one allowed steadypath:// href: not in another href or src (the /portal/ link
    included), the page address, storage, console, or any request the page made"""
    hrefs = page.evaluate("() => [...document.querySelectorAll('[href],[src]')].map(e => e.getAttribute('href') || e.getAttribute('src'))")
    where = {
        'hrefs': [u for u in hrefs if u != allowed_href],
        'url': [page.url],
        'storage': [storage_dump(page)],
        'console': page.logs,
        'calls': [u + ' ' + json.dumps(c) for m, u, c in page.calls],
        'blocked': page.blocked,
    }
    for f in forms(secret):
        for k, items in where.items():
            hit = [x for x in items if f in x]
            assert not hit, 'the secret leaked into %s: %s' % (k, hit)


def storage_dump(page):
    return page.evaluate("""() => { const o = []; for (const s of [localStorage, sessionStorage]) for (let i = 0; i < s.length; i++) { const k = s.key(i); o.push(k + '=' + s.getItem(k)); } return o.join('\\n'); }""")


def test_app_one_screen_for_every_answer(open_page):
    """app mode: the same screen, words and links whatever the backend answered; no secret from an older answer goes anywhere"""
    for ans in ANSWERS:
        page = send(seed_intake(backend(open_page, ans)), '/start/?app=1&s=' + S)
        bodies = intake_bodies(page)
        assert len(bodies) == 1 and bodies[0].get('app') is True, bodies
        assert cta(page) == ('Open the app', app_link(email=EMAIL, s=S)), ans
        text = visible_text(page)
        assert APP_WORDS in text, text
        assert not [w for w in EXISTS if w in text.lower()], text
        alt = page.locator('#i2alt a')
        assert alt.count() == 1 and alt.inner_text().strip() == 'Open my portal in the browser' and alt.get_attribute('href') == '/portal/'
        assert not page.locator('#i2 [data-act="applink"], #i2altmsg').count(), 'the backend sends the sign-in email; the page has nothing to ask for'
        page.wait_for_timeout(500)
        assert not [c for m, u, c in page.calls if c.get('action') == 'requestLink'], ans
        assert not [c for c in page.calls if S in json.dumps(c)], 's must never be sent to the backend'
        assert_no_leak(page, KEY)
        assert_no_leak(page, TOKEN_NEW)


def test_malformed_or_missing_state_is_dropped(open_page):
    for q in ('', '&s=', '&s=short', '&s=has%20space1234567890', '&s=bad!chars1234567890', '&s=' + 'a' * 65, '&s=%3Cb%3E1234567890123456'):
        page = send(seed_intake(backend(open_page, {'ok': True})), '/start/?app=1' + q)
        label, href = cta(page)
        assert (label, href) == ('Open the app', app_link(email=EMAIL)), (q, href)
        assert '&s=' not in href and 'sp_i2_app_s' not in storage_dump(page), q
    page = send(seed_intake(backend(open_page, {'ok': True, 'clientId': '', 'token': ''})), '/start/?app=1&s=x')
    assert cta(page) == ('Open the app', app_link(email=EMAIL))


def test_outside_app_mode_nothing_changes(open_page):
    """no app key in the body; a key k, a token (or an s) from anywhere is ignored; the plain portal button and the one set of
    words for every answer; the page asks for no sign-in link (the backend emails it)"""
    from test_intake_r1 import DONE
    for path in ('/start/', '/start/v2/', '/start/?s=' + S):
        for ans in ANSWERS:
            page = send(seed_intake(backend(open_page, ans)), path)
            bodies = intake_bodies(page)
            assert len(bodies) == 1 and 'app' not in bodies[0], (path, bodies)
            assert cta(page) == ('Open my portal', '/portal/'), (path, ans)
            assert 'steadypath:' not in page.content(), path
            assert not page.locator('#i2alt, #i2altmsg, [data-act="applink"]').count(), path
            assert DONE in visible_text(page), path
            page.wait_for_timeout(400)
            assert not [c for m, u, c in page.calls if c.get('action') == 'requestLink'], (path, ans)
            assert_no_leak(page, KEY)
            assert_no_leak(page, TOKEN_NEW)


def test_app_mode_and_state_stay_on_in_the_same_tab(open_page):
    """opened at ?app=1&s=..., then the form reloaded without them in the same tab (same session): still app mode, same s"""
    page = seed_intake(backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY}))
    go(page, '/start/?app=1&s=' + S, 600)
    page = send(page, '/start/')
    assert intake_bodies(page)[0].get('app') is True
    assert cta(page) == ('Open the app', app_link(email=EMAIL, s=S))
    assert_no_leak(page, KEY)


def test_app_mode_kept_across_a_finish_later_restore_in_the_same_tab(open_page):
    page = backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY})
    go(page, '/start/?app=1&s=' + S, 600)
    go(page, '/start/v2/?d=' + 'b' * 40, 600)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(700)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(900)
    assert intake_bodies(page)[0].get('app') is True
    assert cta(page) == ('Open the app', app_link(email=EMAIL, s=S))
    assert not [c for c in page.calls if S in json.dumps(c)]


def test_finish_later_link_in_a_normal_browser_is_not_app_mode(open_page):
    """a new browser (new session) opening the emailed link: the form as today"""
    page = backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY})
    go(page, '/start/v2/?d=' + 'b' * 40, 600)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(700)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(900)
    assert 'app' not in intake_bodies(page)[0]
    assert cta(page)[0] == 'Open my portal'
    assert_no_leak(page, KEY)
