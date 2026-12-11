"""The app store buttons (r10, Dec 10, 2026). One switch file, _tools/app_badges.json, with two flags: play and appstore.
_tools/app_badges.py writes the home page block (between the app-badges markers) and the portal's APP_BADGES line from it.
Every check here passes whichever way the flags are set: it reads the switch for the pages as they are, and covers each state
(both off, Google Play only, App Store only, both on) by rendering a scratch copy of the two pages, served from memory.
1. The pages match the switch file; a page edited by hand fails the check.
2. Both off: no block, heading, empty box or store link on the home page or in the portal.
3. One on: only that button; both on: both, each linking to exactly its store address.
4. The block is never on /start/ or /start/v2/ (the intake), in any state.
5. Portal: the buttons sit in More, never from the phone app (from=app) and never while paused.
   The portal's add-to-home-screen links (More row, sign-in screen) say "No app store needed" exactly as before while both
   flags are off, and other words once a store button shows, so they never contradict the buttons.
6. The home block fits a 360 px phone in light and dark.
Demo mode only for the portal; every POST and outside host is blocked by the conftest."""
import copy
import os
import sys

import pytest

from conftest import ROOT
from test_founding import with_files
from test_portal import no_post

sys.path.insert(0, os.path.join(ROOT, '_tools'))
import app_badges  # noqa: E402

CFG = app_badges.load_config(ROOT)
PLAY = 'https://play.google.com/store/apps/details?id=com.steadypathcareers.app'
APPLE = 'https://apps.apple.com/app/id6838962504'
STATES = {'both off': (False, False), 'play only': (True, False), 'appstore only': (False, True), 'both on': (True, True)}
WANT = {'both off': [], 'play only': [PLAY], 'appstore only': [APPLE], 'both on': [PLAY, APPLE]}
BANNED = ['delve', 'tapestry', 'testament', 'realm', 'landscape', 'navigate', 'leverage', 'robust', 'seamless', 'pivotal',
          'crucial', 'elevate', 'unlock', 'foster', 'embark', 'journey', 'game-changer', 'myriad', 'underscore', 'showcase',
          'vibrant', 'bustling', 'meticulous']


def cfg_for(state):
    cfg = copy.deepcopy(CFG)
    cfg['play'], cfg['appstore'] = STATES[state]
    return cfg


def pages_for(state):
    """the two pages as app_badges.py would write them for this state (scratch copy, nothing written)"""
    files = app_badges.read(ROOT)
    out = dict(files, **app_badges.apply(cfg_for(state), files))
    assert not app_badges.problems(cfg_for(state), out), app_badges.problems(cfg_for(state), out)
    return out


def store_links(page, scope='body'):
    return page.eval_on_selector_all(scope + ' a[href*="play.google.com"], ' + scope + ' a[href*="apps.apple.com"]',
                                     'els => els.map(e => e.getAttribute("href"))')


# ---- 1. the switch file and the pages ----
def test_switch_file_holds_two_flags_and_the_two_addresses():
    assert isinstance(CFG['play'], bool) and isinstance(CFG['appstore'], bool)
    assert CFG['links'] == {'play': PLAY, 'appstore': APPLE}
    with open(os.path.join(ROOT, app_badges.CONFIG), encoding='utf-8') as f:
        lines = f.read().split('\n')
    # the owner note says line 2 is play and line 3 is appstore
    assert lines[1].strip().startswith('"play":') and lines[2].strip().startswith('"appstore":'), lines[:3]


def test_pages_match_the_switch_file():
    assert app_badges.problems(CFG, app_badges.read(ROOT)) == []


def test_a_page_edited_by_hand_fails_the_check():
    files = app_badges.read(ROOT)
    other = pages_for('both off' if CFG['play'] or CFG['appstore'] else 'both on')
    bad = dict(files, **{'index.html': other['index.html']})
    assert any('app-badges block does not match' in p for p in app_badges.problems(CFG, bad))
    bad = dict(files, **{'portal/index.html': files['portal/index.html'].replace(app_badges.render(CFG)[1], 'var APP_BADGES = "<p>x</p>";')})
    assert any('APP_BADGES line does not match' in p for p in app_badges.problems(CFG, bad))
    bad = dict(files, **{'portal/index.html': files['portal/index.html'].replace(app_badges.render(CFG)[2], 'var APP_PWA = ["a", "b", "c"];')})
    assert any('APP_PWA line does not match' in p for p in app_badges.problems(CFG, bad))
    cfg = copy.deepcopy(CFG)
    cfg['play'] = 'yes'
    assert any('must be true or false' in p for p in app_badges.problems(cfg, files))


@pytest.mark.parametrize('state', list(STATES))
def test_render_writes_only_what_is_on(state):
    home, portal, pwa = app_badges.render(cfg_for(state))
    if state == 'both off':
        assert home == app_badges.START + app_badges.END and portal == 'var APP_BADGES = "";'
        assert pwa == 'var APP_PWA = ["Get the app", "For your phone. No app store needed.", ' \
                      '"<a href=\\"/app/\\">Get the app<\\/a> for your phone. No app store needed."];'
        return
    assert 'store' not in pwa.lower() and '\u2014' not in pwa and not [w for w in BANNED if w in pwa.lower()]
    for h in (home, portal):
        assert ('play.google.com' in h) == STATES[state][0] and ('apps.apple.com' in h) == STATES[state][1], h
        assert '\u2014' not in h and '\u2013' not in h
        low = h.lower()
        assert not [w for w in BANNED if w in low], [w for w in BANNED if w in low]
        # only the site's own fonts and no outside files: the block loads nothing
        assert 'fonts.' not in h and 'src=' not in h and '@import' not in h and 'url(' not in h
    assert '</script' not in portal


# ---- 2 and 3. the home page in each state ----
@pytest.mark.parametrize('state', list(STATES))
def test_home_page_shows_only_the_buttons_that_are_on(open_page, state):
    page = open_page(None)
    with_files(page, pages_for(state))
    page.goto(page.base + '/', wait_until='load')
    assert store_links(page) == WANT[state]
    block = page.locator('#get-the-app')
    if not WANT[state]:
        assert block.count() == 0 and page.locator('.sbadges, .sbadge, .getapp').count() == 0
        assert 'Already a client? Get the app' not in page.inner_text('body')
        return
    assert block.count() == 1 and block.is_visible()
    assert block.locator('h2').inner_text() == 'Already a client? Get the app'
    assert block.locator('.sbadge').count() == len(WANT[state])
    names = [t.replace('\n', ' ') for t in block.locator('.sbadge').all_inner_texts()]
    assert names == [{PLAY: 'Get it on Google Play', APPLE: 'Download on the App Store'}[u] for u in WANT[state]], names
    for a in block.locator('.sbadge').all():
        assert a.get_attribute('rel') == 'noopener' and a.bounding_box()['height'] >= 44


def test_home_page_as_published_follows_the_switch(open_page):
    page = open_page('/')
    want = ([PLAY] if CFG['play'] else []) + ([APPLE] if CFG['appstore'] else [])
    assert store_links(page) == want
    assert page.locator('#get-the-app').count() == (1 if want else 0)


@pytest.mark.parametrize('scheme', ['light', 'dark'])
@pytest.mark.parametrize('state', ['play only', 'both on'])
def test_home_block_fits_a_phone(open_page, state, scheme):
    page = open_page(None, width=360, height=780)
    page.emulate_media(color_scheme=scheme)
    with_files(page, pages_for(state))
    page.goto(page.base + '/', wait_until='load')
    block = page.locator('#get-the-app')
    block.scroll_into_view_if_needed()
    assert page.evaluate('document.documentElement.scrollWidth') <= 360
    box = block.bounding_box()
    for a in block.locator('.sbadge').all():
        b = a.bounding_box()
        assert b['x'] >= box['x'] and b['x'] + b['width'] <= box['x'] + box['width'] + 0.5, (b, box)
    # the button stands out from the page in both themes (its text and its fill are not the same color)
    fg, bg = page.eval_on_selector('#get-the-app .sbadge', 'e => [getComputedStyle(e).color, getComputedStyle(e).backgroundColor]')
    assert fg != bg and 'rgba(0, 0, 0, 0)' not in bg, (fg, bg)


# ---- 4. never on the intake ----
@pytest.mark.parametrize('path', ['/start/', '/start/v2/'])
@pytest.mark.parametrize('state', ['both on', 'both off'])
def test_never_on_the_intake(open_page, path, state):
    page = open_page(None)
    with_files(page, pages_for(state))
    page.goto(page.base + path, wait_until='load')
    page.wait_for_timeout(300)
    assert store_links(page) == [] and page.locator('#get-the-app, .sbadges, .sbadge').count() == 0
    assert 'Already a client? Get the app' not in page.inner_text('body')


# ---- 5. the portal ----
def portal_more(open_page, state, extra='', pause=False):
    page = open_page(None)
    with_files(page, pages_for(state))
    page.goto(page.base + '/portal/?demo=1&v=more' + extra, wait_until='load')
    page.wait_for_timeout(900)
    if pause:
        page.evaluate("""() => { window.SP_DEMO = (function (o) { return function () { var d = o();
            d.pause = { reason: 'trial_ended', since: '2026-12-08', trialEnds: '2026-12-07' }; return d; }; })(window.SP_DEMO); load(); }""")
        page.wait_for_timeout(600)
    return page


@pytest.mark.parametrize('state', list(STATES))
def test_portal_more_shows_only_the_buttons_that_are_on(open_page, state):
    page = portal_more(open_page, state)
    assert page.locator('.m-main').count() == 1
    assert store_links(page) == WANT[state]
    assert page.locator('.getapp-p').count() == (1 if WANT[state] else 0)
    if WANT[state]:
        assert page.locator('#mAppH').text_content() == 'Phone app'
    no_post(page)


@pytest.mark.parametrize('extra,pause', [('&from=app', False), ('', True)], ids=['from the app', 'paused'])
def test_portal_buttons_not_from_the_app_or_while_paused(open_page, extra, pause):
    page = portal_more(open_page, 'both on', extra, pause)
    assert page.locator('.m-main').count() == 1, 'the More view did not draw'
    assert store_links(page) == [] and page.locator('.getapp-p').count() == 0
    no_post(page)


@pytest.mark.parametrize('view', ['home', 'jobs', 'docs', 'billing'])
def test_portal_buttons_only_in_more(open_page, view):
    page = open_page(None)
    with_files(page, pages_for('both on'))
    page.goto(page.base + '/portal/?demo=1&v=' + view, wait_until='load')
    page.wait_for_timeout(900)
    assert store_links(page) == []
    no_post(page)


def test_portal_more_fits_a_phone_in_dark(open_page):
    page = open_page(None, width=360, height=780)
    page.emulate_media(color_scheme='dark')
    with_files(page, pages_for('both on'))
    page.goto(page.base + '/portal/?demo=1&v=more', wait_until='load')
    page.wait_for_timeout(900)
    assert page.evaluate('document.documentElement.scrollWidth') <= 360
    fg, bg = page.eval_on_selector('.getapp-p .sbadge', 'e => [getComputedStyle(e).color, getComputedStyle(e).backgroundColor]')
    assert fg != bg and 'rgba(0, 0, 0, 0)' not in bg, (fg, bg)
    no_post(page)


# ---- the add-to-home-screen links in the portal follow the switch ----
OFF_ROW = 'Get the app For your phone. No app store needed.'
ON_ROW = 'Add to home screen Use the website like an app, no download.'
OFF_SIGNIN = 'Get the app for your phone. No app store needed.'
ON_SIGNIN = 'Add Steady Path to your home screen to use the website like an app, no download.'


def home_screen_row(page):
    a = page.locator('.m-main a[href="/app/"]')
    assert a.count() == 1, 'the add-to-home-screen row is missing from More'
    return ' '.join(a.inner_text().split())


@pytest.mark.parametrize('state', list(STATES))
def test_more_row_words_follow_the_switch(open_page, state):
    page = portal_more(open_page, state)
    assert home_screen_row(page) == (OFF_ROW if state == 'both off' else ON_ROW)
    no_post(page)


@pytest.mark.parametrize('state', ['both off', 'play only', 'both on'])
def test_sign_in_line_follows_the_switch(open_page, state):
    page = open_page(None)
    with_files(page, pages_for(state))
    page.goto(page.base + '/portal/', wait_until='load')
    page.wait_for_selector('#email')
    line = page.locator('p.fine', has=page.locator('a[href="/app/"]'))
    assert line.count() == 1
    assert ' '.join(line.inner_text().split()) == (OFF_SIGNIN if state == 'both off' else ON_SIGNIN)
    assert (OFF_SIGNIN in page.inner_text('body')) == (state == 'both off')
    no_post(page)


def test_published_portal_words_follow_the_switch(open_page):
    page = open_page('/portal/', wait=1200)
    page.wait_for_selector('#email')
    on = CFG['play'] or CFG['appstore']
    assert (ON_SIGNIN if on else OFF_SIGNIN) in ' '.join(page.inner_text('body').split())
