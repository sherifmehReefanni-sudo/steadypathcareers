"""The portal's get-the-app prompts (r19, Dec 19, 2026). Same switch as the store buttons: _tools/app_badges.json (play, appstore).
_tools/app_badges.py writes one prompt per device into the portal's APP_BADGES object; assets/portal-app.js appDevice() picks it.
Every check passes whichever way the flags are set: each state is rendered on a scratch copy (test_app_badges.pages_for).
1. Device: iPhone, iPad and an iPad that reports a Mac with touch are 'ios'; Android is 'android', except Amazon Fire and
   HarmonyOS (no Google Play), which are 'other' and get no prompt; anything else 'computer'.
   Round 2 (review, Dec 19): the computer card is on the first screen of Home; a phone whose store app is on no longer gets the
   one-time add-to-home-screen card; the pop-up has a thin edge in dark.
2. iPhone and iPad: a pop-up after sign-in only while appstore is on, with exactly the App Store button. Android: only while
   play is on, with exactly the Google Play button. A computer: never a pop-up; a small card on Home with exactly the buttons
   that are on, none with both off. Phone pop-ups only on Home, and a milestone celebration comes first.
3. Never from the phone app (from=app), while paused, in the home-screen web app, before sign-in, or on /start/ and /start/v2/.
4. Not now, Escape, a tap outside and a store button hide it for 30 days on this device; after 30 days it can show again. With
   storage throwing, the portal still works and the prompt shows at most once per page load.
5. The pop-up is a real dialog: role, aria-modal, labelled and described, focus moves in and back, Tab stays inside, Escape
   closes, the page behind is inert, buttons are at least 44 px tall, and it fits a 360 px phone in light and dark.
6. The words keep the site's writing rules; nothing in the new code polls or uses an inline event handler.
Demo mode only; every POST and outside host is blocked by the conftest."""
import os
import re

import pytest

from conftest import ROOT
from test_app_badges import APPLE, BANNED, CFG, PLAY, STATES, WANT, app_badges, cfg_for, pages_for, store_links
from test_founding import with_files
from test_portal import no_post

UA = {
    'iphone': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1',
    'ipad': 'Mozilla/5.0 (iPad; CPU OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1',
    'ipadmac': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15',
    'android': 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36',
    'mac': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15',
    'windows': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    # round 2 (review #5): Android with no Google Play: Amazon Fire (Silk, or a KF... model name) and HarmonyOS phones
    'fire': 'Mozilla/5.0 (Linux; Android 9; KFTRWI) AppleWebKit/537.36 (KHTML, like Gecko) Silk/104.4.10 like Chrome/104.0.5112.105 Safari/537.36',
    'firemodel': 'Mozilla/5.0 (Linux; Android 11; KFRAWI Build/RS8332.2794N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'harmony': 'Mozilla/5.0 (Linux; Android 12; HarmonyOS; ANA-AN00; HMSCore 6.11.0.302) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/99.0.4844.88 HuaweiBrowser/14.0.2.300 Mobile Safari/537.36',
}
TOUCH = {'iphone': 5, 'ipad': 5, 'ipadmac': 5, 'android': 5, 'mac': 0, 'windows': 0, 'fire': 5, 'firemodel': 5, 'harmony': 5}
SIZE = {'iphone': (390, 844), 'ipad': (820, 1180), 'ipadmac': (820, 1180), 'android': (412, 915), 'mac': (1280, 800), 'windows': (1280, 800),
        'fire': (800, 1280), 'firemodel': (800, 1280), 'harmony': (412, 915)}
KIND = {'iphone': 'ios', 'ipad': 'ios', 'ipadmac': 'ios', 'android': 'android', 'mac': 'computer', 'windows': 'computer',
        'fire': 'other', 'firemodel': 'other', 'harmony': 'other'}
# what each device's prompt may show: its own store only on a phone, every store that is on for a computer
STORE_OF = {'ios': [APPLE], 'android': [PLAY], 'computer': [PLAY, APPLE], 'other': []}
PAUSE = "d.pause = { reason: 'trial_ended', since: '2026-12-08', trialEnds: '2026-12-07' };"
MILESTONE = "d.milestones = { on: true, reached: [], unseen: ['match'] };"
NO_STORAGE = """(function () { var no = function () { throw new Error('storage blocked'); };
  Storage.prototype.getItem = no; Storage.prototype.setItem = no; Storage.prototype.removeItem = no; })();"""


def device_script(dev):
    """the browser reports this device: its user agent and touch points (all the portal reads)"""
    return ("Object.defineProperty(Navigator.prototype, 'userAgent', { get: function () { return %r; } });"
            "Object.defineProperty(Navigator.prototype, 'maxTouchPoints', { get: function () { return %d; } });" % (UA[dev], TOUCH[dev]))


def demo_patch(js):
    """changes the demo's sample data before the portal first reads it (window.SP_DEMO is set by the portal's head script)"""
    return ("(function () { Object.defineProperty(window, 'SP_DEMO', { configurable: true, get: function () { return undefined; },"
            " set: function (f) { Object.defineProperty(window, 'SP_DEMO', { configurable: true, writable: true, value: function () {"
            " var d = f(); %s return d; } }); } }); })();" % js)


def open_as(open_page, dev, state=None, path='/portal/?demo=1', scheme=None, init=(), wait=1300, size=None):
    w, h = size or SIZE[dev]
    page = open_page(None, width=w, height=h)
    if scheme:
        page.emulate_media(color_scheme=scheme)
    page.context.add_init_script(device_script(dev))
    for js in init:
        page.context.add_init_script(js)
    if state:
        with_files(page, pages_for(state))
    page.goto(page.base + path, wait_until='load')
    page.wait_for_timeout(wait)
    return page


def popup(page):
    return page.locator('.apn-wrap')


def want_popup(dev, state):
    kind = KIND[dev]
    return kind != 'computer' and [u for u in WANT[state] if u in STORE_OF[kind]]


def stop_store_links(page):
    """a store tap must not leave the test browser: the link's own navigation is stopped before the portal sees the click"""
    page.evaluate("document.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('a.sbadge')) e.preventDefault(); }, true)")


# ---- 1. the device ----
@pytest.mark.parametrize('dev', list(UA))
def test_device_detection(open_page, dev):
    page = open_as(open_page, dev, 'both off', wait=600)
    assert page.evaluate('appDevice()') == KIND[dev]


def test_the_switch_writes_one_prompt_per_device():
    for state in STATES:
        line = app_badges.render(cfg_for(state))[1]
        got = __import__('json').loads(line[len('var APP_BADGES = '):-1])
        assert sorted(got) == ['android', 'computer', 'ios', 'more'], got
        for kind in ('ios', 'android', 'computer'):
            links = re.findall(r'href="(https://[^"]+)"', got[kind])
            assert links == [u for u in WANT[state] if u in STORE_OF[kind]], (state, kind, links)
        if state == 'both off':
            assert not any(got.values())


@pytest.mark.parametrize('state', list(STATES))
def test_prompt_words_keep_the_writing_rules(state):
    cfg = cfg_for(state)
    for kind, stores in app_badges.PROMPTS:
        h = app_badges.prompt(cfg, kind, stores)
        low = h.lower()
        assert '\u2014' not in h and '\u2013' not in h
        assert not [w for w in BANNED if w in low], [w for w in BANNED if w in low]
        assert 'no app store' not in low and 'onclick' not in low and ' on' + 'load=' not in low
        assert 'fonts.' not in h and 'src=' not in h and '@import' not in h and 'url(' not in h and '</script' not in h
        hosts = set(re.findall(r'https?://([^/"]+)', h))
        assert hosts <= {'play.google.com', 'apps.apple.com', 'www.w3.org'}, hosts


def test_new_code_has_no_timers_or_inline_handlers():
    with open(os.path.join(ROOT, 'assets/portal-app.js'), encoding='utf-8') as f:
        src = f.read()
    part = src[src.index('/* ---- r19 (Dec 19, 2026): the device'):src.index('/* ---- one-time "Add to home screen" card')]
    assert 'setTimeout' not in part and 'setInterval' not in part and 'requestAnimationFrame' not in part
    assert 'onclick' not in part.lower()
    assert 'r18IsIOS' not in src, 'the old iPhone check is replaced by appDevice()'


# ---- 2. who sees what ----
@pytest.mark.parametrize('state', list(STATES))
@pytest.mark.parametrize('dev', ['iphone', 'ipadmac', 'android'])
def test_phone_popup_only_for_its_own_store(open_page, dev, state):
    page = open_as(open_page, dev, state)
    want = want_popup(dev, state)
    assert page.locator('.m-main, .h44-main').count() == 1, 'the portal did not draw'
    if not want:
        assert popup(page).count() == 0 and page.locator('[data-apn]').count() == 0
        no_post(page)
        return
    assert popup(page).count() == 1 and popup(page).is_visible()
    assert store_links(page, '.apn-wrap') == want
    assert page.locator('.apn-card').count() == 0, 'a phone gets the pop-up, never the computer card'
    assert page.locator('#apnH').inner_text() == 'Get the Steady Path app'
    name = 'the App Store' if KIND[dev] == 'ios' else 'Google Play'
    assert page.locator('#apnP').inner_text() == 'The Steady Path app is on %s. Sign in with the same email.' % name
    assert [b.inner_text() for b in page.locator('.apn-wrap button').all()] == ['Not now']
    no_post(page)


def test_ipad_reports_its_own_name_too(open_page):
    page = open_as(open_page, 'ipad', 'appstore only')
    assert store_links(page, '.apn-wrap') == [APPLE]


@pytest.mark.parametrize('state', list(STATES))
@pytest.mark.parametrize('dev', ['windows', 'mac'])
def test_computer_gets_a_home_card_never_a_popup(open_page, dev, state):
    page = open_as(open_page, dev, state)
    assert page.locator('.h44-main').count() == 1
    assert popup(page).count() == 0
    card = page.locator('.apn-card')
    assert card.count() == (1 if WANT[state] else 0)
    assert store_links(page, '.apn-card') == WANT[state]
    if WANT[state]:
        assert card.locator('h2').inner_text().lower() == 'get the app on your phone'
        where = ' and '.join({PLAY: 'Google Play', APPLE: 'the App Store'}[u] for u in WANT[state])
        assert card.locator('p').inner_text() == 'The Steady Path app is on %s. Sign in with the same email.' % where
        for a in card.locator('.sbadge').all():
            assert a.get_attribute('target') == '_blank' and a.get_attribute('rel') == 'noopener'
            assert a.bounding_box()['height'] >= 44
        assert card.locator('[data-apnclose]').bounding_box()['height'] >= 44
    no_post(page)


@pytest.mark.parametrize('view', ['jobs', 'docs', 'more'])
def test_phone_popup_only_on_home(open_page, view):
    page = open_as(open_page, 'android', 'both on', path='/portal/?demo=1&v=' + view)
    assert popup(page).count() == 0 and page.locator('.apn-card').count() == 0
    no_post(page)


@pytest.mark.parametrize('view', ['jobs', 'docs', 'billing'])
def test_computer_card_only_on_home(open_page, view):
    page = open_as(open_page, 'windows', 'both on', path='/portal/?demo=1&v=' + view)
    assert page.locator('.apn-card, .apn-wrap').count() == 0 and store_links(page) == []
    no_post(page)


def test_a_milestone_comes_first(open_page):
    page = open_as(open_page, 'android', 'both on', init=[demo_patch(MILESTONE)])
    assert page.locator('.ms-wrap').count() == 1 and popup(page).count() == 0
    page.keyboard.press('Escape')
    page.wait_for_timeout(300)
    assert page.locator('.ms-wrap').count() == 0 and popup(page).count() == 0, 'at most one dialog per page load'


# ---- 3. never ----
@pytest.mark.parametrize('dev', ['iphone', 'android', 'windows'])
@pytest.mark.parametrize('case', ['from the app', 'paused', 'home-screen web app'])
def test_never_from_the_app_paused_or_installed(open_page, dev, case):
    extra, init = {'from the app': ('&from=app', []), 'paused': ('', [demo_patch(PAUSE)]),
                   'home-screen web app': ('', ["Object.defineProperty(Navigator.prototype, 'standalone', { get: function () { return true; } });"])}[case]
    page = open_as(open_page, dev, 'both on', path='/portal/?demo=1' + extra, init=init)
    assert page.locator('#app header').count() >= 1, 'the portal did not draw'
    if case == 'paused':
        assert page.evaluate('paused()') is True
    assert page.locator('.apn-wrap, .apn-card, [data-apn]').count() == 0
    no_post(page)


@pytest.mark.parametrize('dev', ['iphone', 'android', 'windows'])
def test_never_before_sign_in(open_page, dev):
    page = open_as(open_page, dev, 'both on', path='/portal/')
    page.wait_for_selector('#email')
    assert page.locator('.apn-wrap, .apn-card, [data-apn]').count() == 0 and store_links(page) == []
    no_post(page)


@pytest.mark.parametrize('path', ['/start/', '/start/v2/'])
@pytest.mark.parametrize('dev', ['iphone', 'android', 'windows'])
def test_never_on_the_intake(open_page, dev, path):
    page = open_as(open_page, dev, 'both on', path=path, wait=900)
    assert page.locator('.apn-wrap, .apn-card, [data-apn], .sbadge').count() == 0 and store_links(page) == []
    assert 'Get the Steady Path app' not in page.inner_text('body')


# ---- 4. Not now, and the 30-day memory ----
def test_not_now_hides_the_popup_on_reload(open_page):
    page = open_as(open_page, 'android', 'both on')
    page.locator('.apn-wrap [data-apnclose]').click()
    assert popup(page).count() == 0
    t = page.evaluate("+localStorage.getItem('spdemo_sp_appnudge')")
    assert abs(t - page.evaluate('Date.now()')) < 60000, 'the time it was hidden, nothing else'
    page.reload(wait_until='load')
    page.wait_for_timeout(1300)
    assert page.locator('.h44-main').count() == 1 and popup(page).count() == 0
    no_post(page)


def test_not_now_hides_the_computer_card_on_reload(open_page):
    page = open_as(open_page, 'windows', 'both on')
    page.locator('.apn-card [data-apnclose]').click()
    page.wait_for_timeout(200)
    assert page.locator('.apn-card').count() == 0
    assert page.evaluate('document.activeElement && document.activeElement.matches(".ptitle h1")')
    page.reload(wait_until='load')
    page.wait_for_timeout(1300)
    assert page.locator('.h44-main').count() == 1 and page.locator('.apn-card').count() == 0
    no_post(page)


@pytest.mark.parametrize('dev,sel', [('android', '.apn-wrap'), ('windows', '.apn-card')])
def test_a_store_tap_counts_as_dismissed(open_page, dev, sel):
    page = open_as(open_page, dev, 'both on')
    stop_store_links(page)
    page.locator(sel + ' a.sbadge').first.click()
    page.wait_for_timeout(200)
    assert page.locator(sel).count() == 0
    assert page.evaluate("localStorage.getItem('spdemo_sp_appnudge')")
    no_post(page)


def test_after_30_days_it_can_show_again(open_page):
    old = "localStorage.setItem('spdemo_sp_appnudge', String(Date.now() - 31 * 86400000));"
    page = open_as(open_page, 'android', 'both on', init=[old])
    assert popup(page).count() == 1
    fresh = "localStorage.setItem('spdemo_sp_appnudge', String(Date.now() - 29 * 86400000));"
    page = open_as(open_page, 'android', 'both on', init=[fresh])
    assert popup(page).count() == 0
    junk = "localStorage.setItem('spdemo_sp_appnudge', 'yes');"
    page = open_as(open_page, 'android', 'both on', init=[junk])
    assert popup(page).count() == 1, 'a value that is not a time does not hide it'


@pytest.mark.parametrize('dev', ['android', 'windows'])
def test_storage_that_throws_does_not_break_the_portal(open_page, dev):
    page = open_as(open_page, dev, 'both on', init=[NO_STORAGE])
    assert page.locator('.h44-main').count() == 1, 'the portal did not draw'
    sel = '.apn-wrap' if dev == 'android' else '.apn-card'
    assert page.locator(sel).count() == 1
    page.locator(sel + ' [data-apnclose]').click()
    page.wait_for_timeout(200)
    assert page.locator('.apn-wrap, .apn-card').count() == 0
    # the rest of this page load: Home again, and a fresh load of the data, show nothing
    page.evaluate("go('jobs')")
    page.wait_for_timeout(200)
    page.evaluate("go('home')")
    page.wait_for_timeout(200)
    page.evaluate('load()')
    page.wait_for_timeout(1300)
    assert page.locator('.h44-main').count() == 1 and page.locator('.apn-wrap, .apn-card').count() == 0
    no_post(page)


def test_popup_at_most_once_per_page_load(open_page):
    page = open_as(open_page, 'android', 'both on', init=[NO_STORAGE])
    assert popup(page).count() == 1
    page.keyboard.press('Escape')
    page.evaluate('load()')
    page.wait_for_timeout(1300)
    assert popup(page).count() == 0
    no_post(page)


# ---- 5. the dialog ----
def test_popup_is_an_accessible_dialog(open_page):
    page = open_as(open_page, 'android', 'both on')
    dlg = page.locator('.apn-wrap [role="dialog"]')
    assert dlg.count() == 1 and dlg.get_attribute('aria-modal') == 'true'
    assert page.locator('#' + dlg.get_attribute('aria-labelledby')).inner_text() == 'Get the Steady Path app'
    assert page.locator('#' + dlg.get_attribute('aria-describedby')).count() == 1
    assert page.evaluate('document.activeElement.id') == 'apnH', 'focus moves into the dialog'
    assert page.evaluate("document.getElementById('app').hasAttribute('inert')"), 'the page behind is inert'
    for el in dlg.locator('a, button').all():
        assert el.bounding_box()['height'] >= 44
    # Tab stays inside
    seen = set()
    for _ in range(5):
        page.keyboard.press('Tab')
        seen.add(page.evaluate("document.activeElement.closest('.apn-wrap') ? 'in' : 'out'"))
    assert seen == {'in'}
    page.keyboard.press('Shift+Tab')
    assert page.evaluate("!!document.activeElement.closest('.apn-wrap')")
    # Escape closes it, remembers it, and gives the page back
    page.keyboard.press('Escape')
    assert popup(page).count() == 0
    assert not page.evaluate("document.getElementById('app').hasAttribute('inert')")
    assert page.evaluate("!!localStorage.getItem('spdemo_sp_appnudge')")
    assert page.evaluate("document.activeElement !== document.body && !!document.activeElement.closest('#app')"), 'focus goes back to the page'
    no_post(page)


def test_a_tap_outside_the_card_closes_it(open_page):
    page = open_as(open_page, 'android', 'both on')
    page.mouse.click(200, 40)
    page.wait_for_timeout(200)
    assert popup(page).count() == 0
    no_post(page)


@pytest.mark.parametrize('scheme', ['light', 'dark'])
@pytest.mark.parametrize('dev,state', [('iphone', 'appstore only'), ('android', 'play only')])
def test_popup_fits_a_360_px_phone(open_page, dev, state, scheme):
    page = open_as(open_page, dev, state, scheme=scheme, size=(360, 740))
    assert popup(page).count() == 1
    assert page.evaluate('document.documentElement.scrollWidth') <= 360
    box = page.locator('.apn').bounding_box()
    assert box['x'] >= 0 and box['x'] + box['width'] <= 360 and box['y'] >= 0 and box['y'] + box['height'] <= 740, box
    for el in page.locator('.apn a, .apn button').all():
        b = el.bounding_box()
        assert b['x'] >= box['x'] and b['x'] + b['width'] <= box['x'] + box['width'] + 0.5 and b['height'] >= 44, (b, box)
    # the card stands apart from its words and the store button from its card, in both themes
    card_bg, ink = page.eval_on_selector('.apn', 'e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]')
    fg, bg = page.eval_on_selector('.apn .sbadge', 'e => [getComputedStyle(e).color, getComputedStyle(e).backgroundColor]')
    assert card_bg != ink and 'rgba(0, 0, 0, 0)' not in card_bg, (card_bg, ink)
    assert fg != bg and bg != card_bg, (fg, bg, card_bg)
    if scheme == 'dark':
        assert page.evaluate("getComputedStyle(document.querySelector('.apn')).backgroundColor") != 'rgb(255, 255, 255)'
    no_post(page)


# ---- the portal as published follows the switch (served with _headers, so its Content-Security-Policy is checked too) ----
@pytest.mark.parametrize('dev', ['iphone', 'android', 'windows'])
def test_published_portal_follows_the_switch(open_page, dev):
    page = open_as(open_page, dev)
    on = [u for u in (([PLAY] if CFG['play'] else []) + ([APPLE] if CFG['appstore'] else [])) if u in STORE_OF[KIND[dev]]]
    if KIND[dev] == 'computer':
        assert popup(page).count() == 0 and store_links(page, '.apn-card') == on
    else:
        assert page.locator('.apn-card').count() == 0 and store_links(page, '.apn-wrap') == on
    no_post(page)


# ---- round 2 (review, Dec 19) ----
@pytest.mark.parametrize('dev', ['fire', 'firemodel', 'harmony'])
def test_no_store_android_gets_nothing(open_page, dev):
    """Amazon Fire and HarmonyOS phones have no Google Play: no pop-up and no Home card, even with both stores on"""
    page = open_as(open_page, dev, 'both on')
    assert page.locator('.h44-main').count() == 1, 'the portal did not draw'
    assert page.evaluate('appDevice()') == 'other'
    assert page.locator('.apn-wrap, .apn-card, [data-apn]').count() == 0
    no_post(page)


@pytest.mark.parametrize('size', [(1280, 800), (1920, 1080)])
def test_computer_card_is_on_the_first_screen(open_page, size):
    page = open_as(open_page, 'windows', 'both on', size=size)
    assert page.evaluate('window.scrollY') == 0
    box = page.locator('.apn-card').bounding_box()
    assert 0 <= box['y'] < size[1], box
    # the next step stays above it, and the heading's rule runs the card's width like the other Home cards
    assert page.locator('.h44-next').bounding_box()['y'] < box['y']
    head = page.locator('.apn-card .sec-h').bounding_box()
    assert head['width'] >= box['width'] - 60, (head, box)
    no_post(page)


def install_card(page):
    page.evaluate("go('jobs')")
    page.wait_for_timeout(400)
    return page.locator('.a2once').count()


@pytest.mark.parametrize('dev,state,want', [
    ('android', 'play only', 0), ('android', 'both on', 0), ('android', 'appstore only', 1), ('android', 'both off', 1),
    ('iphone', 'appstore only', 0), ('iphone', 'play only', 1), ('iphone', 'both off', 1),
    ('fire', 'both on', 1), ('harmony', 'both on', 1)])
def test_home_screen_card_only_where_no_store_app_is_on(open_page, dev, state, want):
    """the one-time "Add Steady Path to your home screen" card: gone on a phone whose own store app is on (the pop-up offers
    the app instead), exactly as before everywhere else"""
    page = open_as(open_page, dev, state)
    if popup(page).count():
        page.keyboard.press('Escape')
    assert install_card(page) == want
    if want:
        assert 'Add Steady Path to your home screen' in page.locator('.a2once').inner_text()
    no_post(page)


def test_popup_has_an_edge_in_dark(open_page):
    page = open_as(open_page, 'android', 'play only', scheme='dark')
    w, color, bg = page.eval_on_selector('.apn', 'e => { var c = getComputedStyle(e); return [c.borderTopWidth, c.borderTopColor, c.backgroundColor]; }')
    assert w == '1px' and color != bg, (w, color, bg)
    no_post(page)
