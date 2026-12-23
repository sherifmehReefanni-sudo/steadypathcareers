"""The road look of the client portal (Dec 23, 2026), on every screen, state and dialog the demo can show, in light and dark, at 320,
390 and 1366 wide:
  - the page never scrolls sideways;
  - every word stands out from what is behind it: 4.5 to 1, or 3 to 1 at 24 px and larger (18.66 px bold). Words in the scene are checked
    against the flat sky they stand on;
  - every button, link and field is at least 44 px tall (a link inside a sentence is exempt, as WCAG has it);
  - no font, stylesheet or picture comes from another host, and the old site-wide stylesheets are gone from the page.
Demo portal only (made-up data, nothing is sent)."""
import pytest

# name: script that opens it from a freshly loaded demo portal
SCREENS = {
    'home': "go('home')",
    'home, first visit': "S.data.jobs = []; S.data.docs = []; S.data.apps = []; S.data.week = undefined; go('home')",
    'home, answers needed': "S.data.docs.forEach(d => { d.status = 'Approved'; }); S.data.jobs.forEach(j => { if (!ansOf(j)) j.answer = 'Yes'; }); go('home')",
    'home, all done': "S.data.jobs.forEach(j => { if (!ansOf(j)) j.answer = 'No'; }); S.data.docs.forEach(d => { d.status = 'Approved'; }); S.data.apps = []; S.data.fit = null; S.data.ready = null; go('home')",
    'account menu': "go('home'); document.querySelector('[data-menu]').click()",
    'answers sheet': "go('home'); document.querySelector('[data-daopen]').click()",
    'jobs': "go('jobs')",
    'jobs, everything open': "go('jobs'); S.data.jobs.forEach(j => { S.open[j.id] = true; }); S.passedOpen = S.closedOpen = S.tweekOpen = true; S.chgOpen = { 'J-103': true }; S.dueAll = true; render()",
    'jobs, a Yes with its kit': "go('jobs'); S.jsel = 'J-103'; S.open['J-103'] = true; render()",
    'jobs, a question': "go('jobs'); S.jsel = 'J-102'; document.querySelector('[data-ans=q]') ? (S.qOpen['J-102'] = true, S.notes['J-102'] = '') : 0; render()",
    'jobs, a No': "go('jobs'); S.jsel = 'J-102'; render(); tapNo('J-102')",
    'jobs, not saved': "go('jobs'); S.jsel = 'J-102'; S.jobErr['J-102'] = { msg: errText('expired', 'job'), re: true }; render()",
    'jobs, search with no match': "go('jobs'); jf().q = 'zzz'; render()",
    'deck': "go('jobs'); S.deck = { ids: ['J-101', 'J-102'], i: 0, more: true, qFor: null, y: 0, tried: {} }; render()",
    'deck, a question': "go('jobs'); S.deck = { ids: ['J-101', 'J-102'], i: 0, more: false, qFor: 'J-101', y: 0, tried: {} }; render()",
    'deck, done': "S.data.jobs.forEach(j => { if (!ansOf(j)) j.answer = 'No'; }); go('jobs'); S.deck = { ids: ['J-101'], i: 1, more: false, qFor: null, y: 0, tried: {} }; render()",
    'documents': "go('docs')",
    'documents, ask for changes': "go('docs'); document.querySelector('[data-changes]').click()",
    'documents, none': "S.data.docs = []; go('docs')",
    'review': "go('docs'); openFlow('review', 'J-104')",
    'review, a change': "go('docs'); openFlow('review', 'J-104'); document.querySelector('[data-rvchange]').click()",
    'apply': "go('jobs'); openFlow('apply', 'J-103')",
    'apply, done': "go('jobs'); openFlow('apply', 'J-104')",
    'interviews': "go('iv')",
    'interviews, none': "S.data.apps = []; go('iv')",
    'applications': "go('apps')",
    'log an application': "go('apps'); document.querySelector('[data-logopen]').click()",
    'update an application': "go('apps'); document.querySelector('[data-upd]').click()",
    'prep': "openPrep('A-1')",
    'prep, after the interview': "S.data.apps[0].interview = S.data.apps[0].applied; openPrep('A-1')",
    'practice': "go('practice')",
    'practice, a list': "go('practice'); r44PrGo('list', 'g:any'); render()",
    'practice, a question': "go('practice'); r44PrGo('list', 'g:any'); r44PrGo('q'); render()",
    'practice, stories': "go('practice'); r44PrGo('stories'); render()",
    'practice, write a story': "go('practice'); r44PrGo('stories'); r44Pr().edit = 'new'; render()",
    'follow-up note': "r44FuOpen('apply', 'A-1')",
    'offer check': "go('offer'); S.of.amount = '200000'; S.of.hours = '40'; S.of.days = '4'; S.of.cost = '12'; S.of.job = document.querySelector('#ofJob option:nth-child(2)').value; render()",
    'training': "go('training')",
    'Find Your Fit': "go('fit')",
    'Find Your Fit, a question': "go('fit'); document.querySelector('[data-fxstart]').click()",
    'Find Your Fit, what matters': "S.data.fit = fitDemoData(true); go('fit'); fpStart(); S.fx.step = 'prefs'; render()",
    'Find Your Fit, results': "S.data.fit = fitDemoData(true); go('fit')",
    'more': "go('more')",
    'search settings': "go('prefs')",
    'search settings, a request': "go('prefs'); document.querySelector('[data-pfedit]').click()",
    'help': "go('feedback', true); document.querySelector('[data-urg=open]').click()",
    'feedback': "go('feedback'); document.querySelector('.fbmore').open = true",
    'delete my account': "go('delete')",
    'plan and billing': "go('billing')",
    'plan and billing, agreed': "go('billing'); document.querySelector('#billAgree').click()",
    'plan and billing, hired': "go('billing'); document.querySelector('[data-billhired]').click()",
    'paused': "S.data.pause = { trialEnds: todayISO(), emailed: true }; go('home')",
    'a milestone': "r18Celebrate('offer')",
    'sign in': "S.status = 'signin'; render()",
    'sign in, the code': "S.status = 'signin'; S.sent = 'pat@example.com'; S.codeErr = 'That code did not match.'; render()",
    'the emailed link': "S.status = 'link'; render()",
    'an error': "S.status = 'error'; S.errKind = 'net'; render()",
    'offline': "S.status = 'error'; S.errKind = 'offline'; render()",
    'opening': "S.status = 'loading'; render()",
}

LOOK = r'''() => {
  const lin = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }, lum = c => .2126 * lin(c[0]) + .7152 * lin(c[1]) + .0722 * lin(c[2]);
  const cv = document.createElement('canvas'); cv.width = cv.height = 1; const g = cv.getContext('2d', { willReadFrequently: true });
  const rgba = s => { g.clearRect(0, 0, 1, 1); g.fillStyle = s; g.fillRect(0, 0, 1, 1); const d = g.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  /* what is behind an element: every background up the tree, the first solid one last. The scene's picture counts as its flat sky. */
  const behind = el => { const st = []; for (let e = el; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0) st.push(c); if (c[3] > .99) break; } let b = [255, 255, 255, 1]; st.reverse().forEach(c => { b = over(c, b); }); return b; };
  const shown = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.opacity !== '0' && !el.closest('.sr, [aria-hidden="true"], svg, [inert], .p44-print') && (!el.checkVisibility || el.checkVisibility()); };
  const out = [], seen = new Set(), tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = tw.nextNode())) { const el = n.parentElement; if (!n.textContent.trim() || seen.has(el) || /^(SCRIPT|STYLE|OPTION)$/.test(el.tagName) || !shown(el)) continue; seen.add(el);
    if (el.closest('[disabled], [aria-disabled="true"]')) continue;
    const s = getComputedStyle(el), bg = behind(el), fg = over(rgba(s.color), bg), a = lum(fg), b = lum(bg), k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), px = parseFloat(s.fontSize), big = px >= 24 || px >= 18.66 && +s.fontWeight >= 700;
    if (k < (big ? 3 : 4.5) - .005) out.push('low contrast ' + k.toFixed(2) + ' "' + n.textContent.trim().slice(0, 40) + '" .' + el.className); }
  document.querySelectorAll('a[href], button, input, select, textarea, summary').forEach(el => { if (!shown(el)) return; const r = el.getBoundingClientRect(), t = el.matches('input[type=checkbox], input[type=radio]') ? el.closest('label') : el;
    const p = el.tagName === 'A' && el.parentElement, inline = p && getComputedStyle(el).display.startsWith('inline') && p.textContent.trim().length > el.textContent.trim().length + 3 && /^(P|SPAN|LI|LABEL)$/.test(p.tagName);
    if (!inline && t && t.getBoundingClientRect().height < 43.5) out.push('small target ' + Math.round(r.height) + 'px "' + (el.textContent || el.getAttribute('aria-label') || el.id).trim().slice(0, 40) + '"'); });
  const over_ = document.documentElement.scrollWidth - window.innerWidth; if (over_ > 0) out.push('scrolls sideways by ' + over_ + 'px');
  return out; }'''


@pytest.mark.parametrize('scheme', ['light', 'dark'])
@pytest.mark.parametrize('width', [320, 390, 1366])
def test_every_screen_reads_and_fits(open_page, width, scheme):
    page = open_page('/portal/?demo=1', width=width, height=700 if width > 1000 else 740)
    page.emulate_media(color_scheme=scheme, reduced_motion='reduce')
    bad = []
    for name, js in SCREENS.items():
        page.goto(page.base + '/portal/?demo=1', wait_until='load')
        for _ in range(60):   # not wait_for_function: it uses eval, which the page's security policy reports
            if page.evaluate("typeof S !== 'undefined' && S.status === 'ready'"):
                break
            page.wait_for_timeout(50)
        page.evaluate("() => { const a = document.querySelector('.apn-wrap'); if (a) a.remove(); lsSet('sp_appnudge', String(Date.now())); r44Need('bank', R44_URL.bank); }")
        page.wait_for_timeout(120)
        page.evaluate('() => { %s }' % js)
        page.wait_for_timeout(260)
        bad += ['%s: %s' % (name, x) for x in page.evaluate(LOOK)]
    assert not bad, '%d faults at %dpx, %s:\n%s' % (len(bad), width, scheme, '\n'.join(bad[:60]))


def test_one_stylesheet_and_nothing_from_outside(open_page):
    page = open_page('/portal/?demo=1', width=390, height=844)
    sheets = page.evaluate("[...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href').split('?')[0].split('/').pop())")
    assert sheets == ['sam-live.css', 'portal-app.css'], sheets
    assert not [b for b in page.blocked if b.startswith('GET')], page.blocked
    assert page.evaluate("document.fonts.check('800 20px Overpass') && document.fonts.check(\"40px 'Abril Fatface'\")"), 'the page does not use its own fonts'


def test_pay_is_the_biggest_thing_on_a_job(open_page):
    """the first pay figure is larger than every other word on the card, on a phone and on a computer"""
    for width in (390, 1366):
        page = open_page('/portal/?demo=1&v=jobs', width=width)
        sizes = page.evaluate("""() => { const c = document.querySelector('.jc:not(.s-yes):not(.s-no)'), px = e => parseFloat(getComputedStyle(e).fontSize);
          return [px(c.querySelector('.pay .lo')), Math.max(...[...c.querySelectorAll('*')].filter(e => !e.closest('.pay, .sl') && e.textContent.trim()).map(px)), getComputedStyle(c.querySelector('.pay .lo')).fontFamily]; }""")
        assert sizes[0] >= 1.6 * sizes[1] and 'Abril' in sizes[2], sizes
