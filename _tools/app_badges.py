"""The app store buttons (r10, Dec 10, 2026): one switch file, _tools/app_badges.json, two flags (play, appstore).

Run  python3 _tools/app_badges.py  from the site root after changing a flag. It writes:
  - index.html: the block between the two app-badges markers (nothing between them while both flags are off);
  - portal/index.html: the APP_BADGES line (an empty string while both flags are off), which the More view in
    assets/portal-app.js shows under Your account, and the APP_PWA line: the words of the portal's two add-to-home-screen links
    (More row and sign-in screen), which change only once a store button shows;
  - app/index.html (the add-to-home-screen page): with both flags off it is exactly as _tools/build-app.py wrote it, saying
    "No app store needed". Once a store button shows, the lines in APP_SWAPS below say what the page really is (the website on
    your home screen, no download) and the hero gets one short line with the same store buttons.
python3 _tools/app_badges.py --check  lists what does not match the switch file and changes nothing (the site check does the same).

The buttons are the site's own (a phone glyph and the words), not Google's or Apple's badge artwork."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = '_tools/app_badges.json'
HOME = 'index.html'
PORTAL = 'portal/index.html'
APP = 'app/index.html'
START = '<!-- app-badges: written by _tools/app_badges.py from _tools/app_badges.json; never edit by hand -->'
END = '<!-- /app-badges -->'
HOME_RX = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)
PORTAL_RX = re.compile(r'^var APP_BADGES = .*;$', re.M)
PWA_RX = re.compile(r'^var APP_PWA = .*;$', re.M)
# The add-to-home-screen links in the portal (the More row and the sign-in screen line, both to /app/). While both store flags are
# off they keep their words from before r10 ("No app store needed"); once a store button shows, they say what /app/ really is, so
# they never contradict the store buttons. [More row title, More row line, sign-in screen line (HTML)].
PWA_OFF = ['Get the app', 'For your phone. No app store needed.', '<a href="/app/">Get the app</a> for your phone. No app store needed.']
PWA_ON = ['Add to home screen', 'Use the website like an app, no download.',
          '<a href="/app/">Add Steady Path to your home screen</a> to use the website like an app, no download.']
# /app/: each pair is [words while both flags are off (as build-app.py writes them), words once a store button shows]. The off
# words are the page's own, so with both flags off the page is byte for byte what build-app.py made. The last pair's on side
# also carries the store buttons ({badges}), so it differs per flag state. app_off_line / app_on_line give each side.
APP_TITLE = ['Steady Path Careers App for iPhone and Android', 'Add Steady Path Careers to Your Phone Home Screen']
APP_DESC = ['Add Steady Path Careers to your phone home screen: job matches, documents, questions and your application tracker. No app store needed.',
            'Add the Steady Path Careers website to your phone home screen: job matches, documents, questions and your application tracker, with no download.']
APP_SWAPS = [
    ['<title>%s</title>' % APP_TITLE[0], '<title>%s</title>' % APP_TITLE[1]],
    ['<meta name="description" content="%s">' % APP_DESC[0], '<meta name="description" content="%s">' % APP_DESC[1]],
    ['<meta property="og:title" content="%s">' % APP_TITLE[0], '<meta property="og:title" content="%s">' % APP_TITLE[1]],
    ['<meta property="og:description" content="%s">' % APP_DESC[0], '<meta property="og:description" content="%s">' % APP_DESC[1]],
    ['<p class="lead" data-reveal>It takes about a minute. No app store and no download to search for.</p>',
     '<p class="lead" data-reveal>It takes about a minute, straight from your phone&#39;s browser, with no download.</p>'],
    ['<p class="sub">Your portal, one tap from your home screen. It is free with the service, and there is no app store to visit: '
     'you add it straight from your phone&#39;s browser.</p>',
     '<p class="sub">Your portal, one tap from your home screen. It is free with the service and works without a download: '
     'you add the website straight from your phone&#39;s browser.</p>'],
    ['<p class="fine ap-have" role="note">You&#39;re already using the app. Nothing else to install.</p></div><div class="phero-art">',
     '<p class="fine ap-have" role="note">You&#39;re already using the app. Nothing else to install.</p>'
     '<div class="ap-store" style="margin-top:18px">{style}<p class="fine" style="margin:0 0 10px">Prefer an app from the store? '
     'You can get that instead.</p>{badges}</div></div><div class="phero-art">'],
]
ORDER = [('play', 'Get it on', 'Google Play'), ('appstore', 'Download on the', 'App Store')]
# a plain phone with a down arrow; drawn for this site, not a store logo
GLYPH = ('<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="6" y="2.5" width="12" height="19" rx="2.5"/>'
         '<path d="M12 7v7M9 11l3 3 3-3M10.5 18.5h3"/></svg>')
# scoped to the block, so with both flags off nothing of it is left on the page. Colors come from each page's own tokens
# (home: --paper, --ink-2, --focus; portal: --surface, --muted, --navy), so light and dark both follow the page.
STYLE = ('<style>'
         '.sbadges{display:flex;flex-wrap:wrap;gap:12px}'
         '.sbadge{display:inline-flex;align-items:center;gap:10px;min-height:52px;padding:8px 20px 8px 14px;border-radius:14px;'
         'background:var(--ink);color:var(--page);text-decoration:none;line-height:1.15;font-family:inherit;'
         'transition:transform .15s ease}'
         '.sbadge:hover{transform:translateY(-1px)}'
         '.sbadge:focus-visible{outline:3px solid var(--focus,var(--navy));outline-offset:3px}'
         '.sbadge svg{flex:none}'
         '.sbadge small{display:block;font-size:.75rem;font-weight:600}'
         '.sbadge b{display:block;font-size:1.05rem;font-weight:800;letter-spacing:-.01em}'
         '.getapp{padding:clamp(40px,6vw,64px) 0;border-top:1px solid var(--line)}'
         '.getapp-in{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:20px 32px}'
         '.getapp h2{font-size:clamp(1.5rem,3vw,2rem)}'
         '.getapp-tx p{margin-top:8px;color:var(--ink-2,var(--muted));max-width:34em}'
         '@media (max-width:480px){.getapp .sbadges{width:100%}.getapp .sbadge{flex:1 1 100%;justify-content:center}}'
         '@media (prefers-reduced-motion:reduce){.sbadge{transition:none}.sbadge:hover{transform:none}}'
         '</style>')


def load_config(root=ROOT):
    with open(os.path.join(root, CONFIG), encoding='utf-8') as f:
        return json.load(f)


def badge(cfg, key, small, big):
    return ('<a class="sbadge" data-store="%s" href="%s" target="_blank" rel="noopener">%s<span><small>%s </small><b>%s</b></span></a>'
            % (key, cfg['links'][key], GLYPH, small, big))


def badges(cfg):
    on = [badge(cfg, k, s, b) for k, s, b in ORDER if cfg.get(k) is True]
    return '<div class="sbadges">' + ''.join(on) + '</div>' if on else ''


def render(cfg):
    """(the home block with its markers, the portal APP_BADGES line, the portal APP_PWA line)"""
    b = badges(cfg)
    home = START + ('\n<section class="getapp" id="get-the-app" aria-labelledby="getappH">' + STYLE +
                    '<div class="wrap getapp-in"><div class="getapp-tx"><h2 id="getappH">Already a client? Get the app</h2>'
                    '<p>New here? You sign up on this website, not in the app, so start here first.</p></div>' + b + '</div></section>\n'
                    if b else '') + END
    portal = ('<section class="m-grp getapp-p" aria-labelledby="mAppH">' + STYLE + '<h2 class="sec-h" id="mAppH">Phone app</h2>'
              + b + '</section>') if b else ''
    pwa = PWA_ON if b else PWA_OFF
    return home, 'var APP_BADGES = %s;' % json.dumps(portal).replace('</', '<\\/'), 'var APP_PWA = %s;' % json.dumps(pwa).replace('</', '<\\/')


def app_lines(cfg):
    """the /app/ lines this flag state wants, in APP_SWAPS order"""
    b = badges(cfg)
    if not b:
        return [off for off, on in APP_SWAPS]
    return [on.replace('{style}', STYLE).replace('{badges}', b) for off, on in APP_SWAPS]


def app_candidates(cfg, i):
    """every form line i of APP_SWAPS can take, in any flag state"""
    seen = []
    for p in (False, True):
        for a in (False, True):
            line = app_lines({'play': p, 'appstore': a, 'links': cfg['links']})[i]
            if line not in seen:
                seen.append(line)
    return seen


def app_problems(cfg, text):
    out = []
    want = app_lines(cfg)
    for i, line in enumerate(want):
        found = [c for c in app_candidates(cfg, i) if c in text]
        if text.count(line) != 1 or found != [line]:
            if not found:
                out.append('%s: line %d of APP_SWAPS is missing (rebuilt by hand or by build-app.py?)' % (APP, i + 1))
            else:
                out.append('%s: line %d of APP_SWAPS does not match %s; run python3 _tools/app_badges.py' % (APP, i + 1, CONFIG))
    return out


def app_apply(cfg, text):
    for i, line in enumerate(app_lines(cfg)):
        for c in app_candidates(cfg, i):
            if c != line and c in text:
                text = text.replace(c, line)
    return text


def problems(cfg, files):
    out = []
    for k in ('play', 'appstore'):
        if not isinstance(cfg.get(k), bool):
            out.append('%s: "%s" must be true or false' % (CONFIG, k))
    home, portal, pwa = render(cfg)
    if len(HOME_RX.findall(files[HOME])) != 1:
        out.append('%s: the app-badges markers are missing or doubled' % HOME)
    elif HOME_RX.search(files[HOME]).group(0) != home:
        out.append('%s: the app-badges block does not match %s; run python3 _tools/app_badges.py' % (HOME, CONFIG))
    found = PORTAL_RX.findall(files[PORTAL])
    if len(found) != 1:
        out.append('%s: the APP_BADGES line is missing or doubled' % PORTAL)
    elif found[0] != portal:
        out.append('%s: the APP_BADGES line does not match %s; run python3 _tools/app_badges.py' % (PORTAL, CONFIG))
    found = PWA_RX.findall(files[PORTAL])
    if len(found) != 1:
        out.append('%s: the APP_PWA line is missing or doubled' % PORTAL)
    elif found[0] != pwa:
        out.append('%s: the APP_PWA line does not match %s; run python3 _tools/app_badges.py' % (PORTAL, CONFIG))
    out += app_problems(cfg, files[APP])
    return out


def apply(cfg, files):
    """{path: new text} for the pages that change (home, portal, /app/)"""
    home, portal, pwa = render(cfg)
    new = {HOME: HOME_RX.sub(lambda m: home, files[HOME], count=1),
           PORTAL: PWA_RX.sub(lambda m: pwa, PORTAL_RX.sub(lambda m: portal, files[PORTAL], count=1), count=1),
           APP: app_apply(cfg, files[APP])}
    return {p: t for p, t in new.items() if t != files[p]}


def read(root=ROOT):
    out = {}
    for p in (HOME, PORTAL, APP):
        with open(os.path.join(root, p), encoding='utf-8') as f:
            out[p] = f.read()
    return out


def main(argv):
    cfg, files = load_config(), read()
    bad = [p for p in problems(cfg, files) if 'must be true or false' in p or 'missing' in p]
    if bad:
        print('\n'.join(bad))
        return 1
    if '--check' in argv:
        left = problems(cfg, files)
        print('\n'.join(left) if left else 'app badges match %s' % CONFIG)
        return 1 if left else 0
    changed = apply(cfg, files)
    for p, t in changed.items():
        with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
            f.write(t)
    print('play %s, appstore %s: %s' % ('on' if cfg['play'] else 'off', 'on' if cfg['appstore'] else 'off',
                                        'rewrote ' + ', '.join(sorted(changed)) if changed else 'pages already match'))
    if changed:
        print('Next: run the site checks, bump V in sw.js, get the review, publish.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
