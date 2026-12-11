"""Intake app mode (Dec 10, 2026). The mobile app opens the intake in an in-app browser sheet at /start/?app=1.

Contract (backend and app builders rely on it):
- app mode is on with ?app=1, and stays on for that browser tab's session (other steps, a reload, a finish-later restore);
  a finish-later link opened later in a normal browser (a new session) is not in app mode;
- in app mode the intake body has app: true; outside it the body is exactly what it was;
- a new email: the backend answers with a one-time key k beside token; the done screen's "Open my portal" becomes "Open the app",
  a link to steadypath://signin?k=<k>. k is never stored, never in an https address, never logged. No k (older backend): the
  link is steadypath://signin?email=<email>;
- an email already on file (no token): a short line that an account exists, and "Open the app" to steadypath://signin?email=<email>;
  no web sign-in link is asked for (the app sends its own code).
Nothing real is sent: every backend call is answered by the mock in test_backend_switch.py."""
import copy
from urllib.parse import quote

from conftest import INTAKE_DONE, seed_intake, visible_text
from test_backend_switch import go, replies, with_backend
from test_intake import at, cont, sign

KEY = 'zqAppKey/One+Time=Key&x'  # characters that must be encoded in the link
TOKEN_NEW = 'tok_new_client_123'
EMAIL = INTAKE_DONE['email']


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
    page = with_backend(open_page, 'supabase', reply=replies(intake=intake, intakeDraftLoad={'ok': True, 'draft': draft()}, intakeDraftDone={'ok': True}))
    if logs is not None:
        page.on('console', lambda m: logs.append(m.text))
    return page


def draft():
    st = copy.deepcopy(INTAKE_DONE)
    st['_at'] = 0
    return st


def cta(page):
    a = page.locator('#i2 .i2-done .i2-ctas a.btn.gold')
    assert a.count() == 1
    return a.inner_text().strip(), a.get_attribute('href')


def storage_dump(page):
    return page.evaluate("""() => { const o = []; for (const s of [localStorage, sessionStorage]) for (let i = 0; i < s.length; i++) { const k = s.key(i); o.push(k + '=' + s.getItem(k)); } return o.join('\\n'); }""")


def test_app_body_and_new_account_link_with_k(open_page):
    logs = []
    page = send(seed_intake(backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY}, logs)), '/start/?app=1')
    bodies = intake_bodies(page)
    assert len(bodies) == 1 and bodies[0].get('app') is True, bodies
    label, href = cta(page)
    assert label == 'Open the app' and href == 'steadypath://signin?k=' + quote(KEY, safe=''), (label, href)
    assert 'Open my portal' not in visible_text(page)
    assert 'Your account is ready. Tap Open the app to sign in.' in visible_text(page)
    # k only in that one link: not stored, not in the address, not in any https link or call, not logged
    assert KEY not in storage_dump(page) and quote(KEY, safe='') not in storage_dump(page)
    assert KEY not in page.url and quote(KEY, safe='') not in page.url
    https = page.evaluate("() => [...document.querySelectorAll('[href],[src]')].map(e => e.getAttribute('href') || e.getAttribute('src')).filter(u => !u.startsWith('steadypath:'))")
    assert not [u for u in https if 'zqAppKey' in u], https
    assert not [c for c in page.calls if 'zqAppKey' in str(c)], page.calls
    assert not [line for line in logs if 'zqAppKey' in line], logs
    assert not [c for m, u, c in page.calls if c.get('action') == 'requestLink']


def test_app_new_account_without_k_falls_back_to_email(open_page):
    page = send(seed_intake(backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW})), '/start/?app=1')
    assert intake_bodies(page)[0].get('app') is True
    assert cta(page) == ('Open the app', 'steadypath://signin?email=' + quote(EMAIL, safe=''))


def test_app_existing_email_opens_the_app_and_sends_no_web_link(open_page):
    page = send(seed_intake(backend(open_page, {'ok': True, 'clientId': '', 'token': ''})), '/start/?app=1')
    assert intake_bodies(page)[0].get('app') is True
    text = visible_text(page)
    assert 'An account with this email already exists.' in text, text
    assert 'Check your email for your sign-in link' not in text and 'Open my portal' not in text
    assert cta(page) == ('Open the app', 'steadypath://signin?email=' + quote(EMAIL, safe=''))
    assert not [c for m, u, c in page.calls if c.get('action') == 'requestLink'], page.calls


def test_outside_app_mode_nothing_changes(open_page):
    """no app key in the body; a key k from the backend is ignored; the portal button and the usual words, as before"""
    for path in ('/start/', '/start/v2/'):
        page = send(seed_intake(backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY})), path)
        bodies = intake_bodies(page)
        assert len(bodies) == 1 and 'app' not in bodies[0], (path, bodies)
        label, href = cta(page)
        assert label == 'Open my portal' and href.startswith('/portal/'), (path, label, href)
        assert 'steadypath:' not in page.content() and KEY not in page.content(), path
        assert 'Check your email for your sign-in link.' in visible_text(page), path
        assert KEY not in storage_dump(page), path
    # an email already on file outside app mode still asks for the web sign-in link
    page = send(seed_intake(backend(open_page, {'ok': True, 'clientId': '', 'token': ''})), '/start/v2/')
    assert 'app' not in intake_bodies(page)[0]
    assert [c for m, u, c in page.calls if c.get('action') == 'requestLink'] == [{'action': 'requestLink', 'email': EMAIL}]
    assert cta(page)[0] == 'Open my portal'


def test_app_mode_stays_on_in_the_same_tab(open_page):
    """opened at ?app=1, then the form reloaded without it in the same tab (same session): still app mode"""
    page = seed_intake(backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY}))
    go(page, '/start/?app=1', 600)
    page = send(page, '/start/')
    assert intake_bodies(page)[0].get('app') is True
    assert cta(page)[0] == 'Open the app'


def test_app_mode_kept_across_a_finish_later_restore_in_the_same_tab(open_page):
    page = backend(open_page, {'ok': True, 'clientId': 'C-9', 'token': TOKEN_NEW, 'k': KEY})
    go(page, '/start/?app=1', 600)
    go(page, '/start/v2/?d=' + 'b' * 40, 600)
    page.click('#i2 [data-draft="use"]')
    page.wait_for_timeout(700)
    at(page, 'confirmSend')
    sign(page)
    cont(page)
    page.click('#i2nores [data-act="sendnoresume"]')
    page.wait_for_timeout(900)
    assert intake_bodies(page)[0].get('app') is True
    assert cta(page) == ('Open the app', 'steadypath://signin?k=' + quote(KEY, safe=''))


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
