"""The road look of the sign-up form (Dec 23, 2026), on every step with every optional part open, the resume read, an error showing and the
last screen, in light and dark, at 320, 390 and 1366 wide: every word is readable (contrast), every control is 44 px tall or more, and the
page never scrolls sideways. The form runs in its preview mode, which sends nothing."""
import pytest

from conftest import INTAKE_DONE
from test_intake_short import ORDER, RESUME, at, sign, start
from test_portal_road import LOOK


@pytest.mark.parametrize('scheme', ['light', 'dark'])
@pytest.mark.parametrize('width', [320, 390, 1366])
def test_every_step_reads_and_fits(open_page, width, scheme):
    page = start(open_page, INTAKE_DONE, preview=True, width=width)
    page.emulate_media(color_scheme=scheme, reduced_motion='reduce')
    page.wait_for_timeout(200)
    bad = []

    def look(name):
        page.wait_for_timeout(200)
        bad.extend('%s: %s' % (name, x) for x in page.evaluate(LOOK))
    for sid in ORDER:
        at(page, sid)
        look(sid)
        for sel in ('[data-open][aria-expanded="false"]', '[data-act="browse"][aria-expanded="false"]', '[data-act="later"][aria-expanded="false"]'):
            for _ in range(6):
                if not page.locator('#i2 ' + sel).count():
                    break
                page.locator('#i2 ' + sel).first.click()
                page.wait_for_timeout(120)
        look(sid + ', everything open')
        if sid == 'resume':
            page.click('#i2 [data-act="noresume"]')
            look('no resume')
            page.set_input_files('#i2file', files=[{'name': 'resume.txt', 'mimeType': 'text/plain', 'buffer': RESUME}])
            page.wait_for_timeout(800)
            look('resume, read')
        if sid == 'confirmSend':
            page.click('#i2 [data-nav=next]')
            look('confirmSend, not agreed yet')
    sign(page)
    page.click('#i2 [data-nav=next]')
    look('sent')
    assert not bad, '%d faults at %dpx, %s:\n%s' % (len(bad), width, scheme, '\n'.join(bad[:60]))


@pytest.mark.parametrize('path', ['/start/', '/start/v2/'])
def test_one_stylesheet_and_nothing_from_outside(open_page, path):
    page = open_page(path, width=390, height=844)
    sheets = page.evaluate("[...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href').split('?')[0].split('/').pop())")
    assert sheets == ['sam-live.css', 'start.css'], sheets
    assert page.evaluate("document.querySelectorAll('style').length") == 0
    assert page.evaluate("document.fonts.check('800 20px Overpass')"), 'the page does not use its own fonts'
