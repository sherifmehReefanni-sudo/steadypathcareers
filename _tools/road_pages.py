"""The shared parts of every public page except the home page: the files in <head>, the header, the footer, the place at the top
(a still picture of the road with Sam in it) and the scripts. The pages themselves are the source of their words; this tool only
writes the shared parts into them, so they are the same everywhere and the same as on the home page.
  python3 _tools/road_pages.py           write them (safe to run again)
  python3 _tools/road_pages.py --check   say which pages are out of step, and change nothing (test_road_pages.py runs the same check)
Run it after changing the header or footer of index.html, assets/road-pages.css or .js (give VERSION a new value), a Sam file
(VERSION in _tools/sam/3d/place.py), a picture in img/road/places (road-pages/render_places.py), or the table below."""
import importlib.util, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
VERSION = 'sp-20261223road'
_spec = importlib.util.spec_from_file_location('place', os.path.join(ROOT, '_tools', 'sam', '3d', 'place.py'))
SAM = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(SAM); SAM = SAM.VERSION
# page: (place on the road, still Sam starts from, move he plays once). Calm moves only on the pages people open on a hard day.
PAGES = {
    '404.html': ('fork', 'shrug', 'shrug'),
    'about/index.html': ('office', 'wave', 'wave'),
    'app/index.html': ('phone', 'wave', 'wave'),
    'delete-account/index.html': ('home', 'rest', 'settle'),
    'free/index.html': ('free', 'point', 'point'),
    'free/follow-up-scripts/index.html': ('mail', 'hold', 'tick'),
    'free/ghost-check/index.html': ('ghost', 'check', 'scout'),
    'free/laid-off-72-hours/index.html': ('hours', 'hold', 'tilt'),
    'free/tracker/index.html': ('tracker', 'hold', 'tick'),
    'guides/index.html': ('guides', 'point', 'point'),
    'guides/fake-job-postings/index.html': ('fake', 'shrug', 'no'),
    'guides/free-career-help/index.html': ('center', 'wave', 'wave'),
    'guides/laid-off/index.html': ('thisweek', 'hold', 'tilt'),
    'guides/numbers-on-your-resume/index.html': ('numbers', 'think', 'think'),
    'guides/pay-transparency/index.html': ('range', 'think', 'think'),
    'guides/reverse-recruiter/index.html': ('recruiter', 'shrug', 'listen'),
    'how-we-check/index.html': ('check', 'check', 'scout'),
    'level-up/index.html': ('levelup', 'cheer', 'cheer'),
    'pay/index.html': ('pay', 'point', 'point'),
    'privacy/index.html': ('home', 'rest', 'settle'),
    'questions/index.html': ('questions', 'think', 'listen'),
    'sample/index.html': ('week', 'hold', 'tick'),
    'services/index.html': ('docs', 'hold', 'tick'),
    'support/index.html': ('help', 'wave', 'wave'),
    'terms/index.html': ('home', 'hold', 'tilt'),
}
# words that a page's own script writes onto the picture (the pay lookup: the figure of the job that is picked)
ON_PICTURE = {'pay/index.html': '<span class="on-sign" id="onSign">$ ?</span>'}
# the hour of the day at each place, and the colour at the top of its sky: (by day, in the evening, colour of the words by day).
# The same hours and colours as road-pages/places.js; the band behind the picture carries on in that colour.
HOURS = {'night': ('#121a42', '#080d26', '#fff'), 'plum': ('#2f2c74', '#141640', '#fff'), 'pink': ('#f0a0ae', '#3a1838', '#17233f'), 'gold': ('#f3ab3e', '#3d1f10', '#17233f'), 'morning': ('#86c8f0', '#0d2742', '#17233f'), 'day': ('#58afe8', '#0a1c40', '#17233f')}
HOUR = dict(re.findall(r"(\w+): \['(\w+)', \(g", open(os.path.join(ROOT, '_tools', 'road-pages', 'places.js'), encoding='utf-8').read()))
# the home page's links, for the other pages: the ones with a page of their own go there
LINKS = {'#standards': '/how-we-check/', '#free-help': '/free/', '#faq': '/questions/'}


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


def url(rel):
    return '/' + re.sub(r'index\.html$', '', rel)


HOME = read('index.html')
HOME_CSS = re.search(r'/assets/home\.css\?v=[\w.-]+', HOME).group(0)


def link(m):
    return 'href="%s"' % LINKS.get(m.group(1), '/' + m.group(1))


def header(rel):
    h = re.sub(r'href="(#[\w-]+)"', link, re.search(r'<header class="top">.*?</header>', HOME, re.S).group(0))
    return h.replace('<a href="%s">' % url(rel), '<a href="%s" aria-current="page">' % url(rel))


def footer(rel):
    return re.search(r'<footer>.*?</footer>', HOME, re.S).group(0).replace('<a href="%s">' % url(rel), '<a href="%s" aria-current="page">' % url(rel))


def head(rel):
    return ''.join('<link rel="preload" href="/assets/fonts/overpass-%d.woff2" as="font" type="font/woff2" crossorigin>\n' % w for w in (800, 600)) + ''.join(
        '<link rel="stylesheet" href="%s">\n' % h for h in (HOME_CSS, '/assets/road-pages.css?v=' + VERSION, '/assets/sam-live.css?v=' + SAM))


def scripts(rel):
    return ''.join('<script defer src="%s"></script>\n' % s for s in ('/assets/road-pages.js?v=' + VERSION, '/assets/sam-live.js?v=' + SAM))


def body(rel):
    top, evening, ink = HOURS[HOUR[PAGES[rel][0]]]
    return '<body class="rp" style="--l:url(/img/road/places/{0}.webp?v={1});--d:url(/img/road/places/{0}-dark.webp?v={1});--lt:{2};--dt:{3};--lc:{4};--lb:{5};--lbc:{6}">'.format(PAGES[rel][0], VERSION, top, evening, ink, *(('#f7b84a', '#17233f') if ink == '#fff' else ('#17233f', '#fff')))


def span(place, pose, move):
    return ('<span class="sam-live sam-c" data-pose="%s" data-move="%s" data-once="hero" data-idle="on"><img class="hero-sam" src="/img/sam/3d/sam-%s.webp?v=%s" '
            'alt="" width="190" height="279" decoding="async"></span>') % (pose, move, pose, SAM)


def place(rel):
    return '<div class="place" aria-hidden="true">%s%s</div>' % (span(*PAGES[rel]), ON_PICTURE.get(rel, ''))


# (what to find in a page, what to put there)
PARTS = [(r'(?:<link [^>]*(?:overpass-\d+\.woff2|/assets/(?:home|road-pages|sam-live)\.css)[^>]*>\n)+', head), (r'<body class="rp"[^>]*>', body), (r'<header class="top">.*?</header>', header),
         (r'<div class="place" aria-hidden="true">.*?</div>', place), (r'<footer>.*?</footer>', footer), (r'(?:<script defer src="/assets/(?:road-pages|sam-live)\.js[^>]*></script>\n)+', scripts)]


def stamped(rel, s):
    for find, make in PARTS:
        s, n = re.subn(find, lambda m: make(rel), s, flags=re.S)
        assert n == 1, '%s: %d places for %s' % (rel, n, make.__name__)
    return s


def problems():
    return [rel for rel in PAGES if stamped(rel, read(rel)) != read(rel)]


if __name__ == '__main__':
    out = problems()
    if '--check' in sys.argv:
        print('\n'.join('out of step: ' + p for p in out) or 'all %d pages are in step' % len(PAGES)); sys.exit(bool(out))
    for rel in out:
        s = stamped(rel, read(rel)); open(os.path.join(ROOT, rel), 'w', encoding='utf-8').write(s)
    print('%d of %d pages written' % (len(out), len(PAGES)))
