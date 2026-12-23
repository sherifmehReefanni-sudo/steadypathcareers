"""The table of inner pages and what Sam does on each (read by _tools/road_pages.py, which places him), and the one version on every Sam file.
Run it after changing VERSION
(a new VERSION is needed whenever assets/sam3d.js, sam3d.bin, sam-live.js, sam-live.css or a still in img/sam/3d changes).
Run: python3 _tools/sam/3d/place.py          Checked by _tools/site-tests/test_sam_placements.py"""
import os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
VERSION = 'sp-20261223road'
# page: (still he starts from, move he plays once, side of the scene). Calm moves only on the pages people open on a hard day.
PAGES = {
    '404.html': ('shrug', 'shrug', 'left'),
    'app/index.html': ('wave', 'wave', 'left'),
    'delete-account/index.html': ('rest', 'settle', 'right'),
    'free/index.html': ('point', 'point', 'right'),
    'free/follow-up-scripts/index.html': ('hold', 'tick', 'right'),
    'free/ghost-check/index.html': ('check', 'scout', 'right'),
    'free/laid-off-72-hours/index.html': ('hold', 'tilt', 'right'),
    'free/tracker/index.html': ('hold', 'tick', 'right'),
    'guides/index.html': ('point', 'point', 'right'),
    'guides/fake-job-postings/index.html': ('check', 'scout', 'right'),
    'guides/free-career-help/index.html': ('wave', 'wave', 'right'),
    'guides/laid-off/index.html': ('hold', 'tilt', 'right'),
    'guides/numbers-on-your-resume/index.html': ('think', 'think', 'right'),
    'guides/pay-transparency/index.html': ('think', 'think', 'right'),
    'guides/reverse-recruiter/index.html': ('hold', 'tick', 'right'),
    'how-we-check/index.html': ('check', 'scout', 'right'),
    'level-up/index.html': ('cheer', 'cheer', 'right'),
    'pay/index.html': ('think', 'think', 'right'),
    'privacy/index.html': ('rest', 'settle', 'right'),
    'questions/index.html': ('think', 'think', 'right'),
    'sample/index.html': ('hold', 'tick', 'right'),
    'services/index.html': ('hold', 'tick', 'right'),
    'support/index.html': ('wave', 'wave', 'right'),
    'terms/index.html': ('hold', 'tilt', 'right'),
}
CSS = '<link rel="stylesheet" href="/assets/sam-live.css?v=%s">\n' % VERSION
JS = '<script defer src="/assets/sam-live.js?v=%s"></script>\n' % VERSION


def span(pose, move, side):
    return ('<span class="sam-live sam-c" data-pose="%s" data-move="%s" data-once="hero" data-idle="on"><img class="hero-sam%s" src="/img/sam/3d/sam-%s.webp?v=%s" '
            'alt="" width="190" height="279" decoding="async"></span>') % (pose, move, ' at-left' if side == 'left' else '', pose, VERSION)


def files():
    for d, dirs, names in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        for n in names:
            if n.endswith(('.html', '.js')) and not n.startswith('sam3d'):
                yield os.path.join(d, n)


def main():
    n = 0
    for p in files():
        s = open(p, encoding='utf-8').read()
        t = re.sub(r'((?:sam-live\.(?:css|js)|img/sam/3d/sam-(?:[a-z0-9-]+|\' \+ pose \+ \')\.webp)\?v=)[A-Za-z0-9-]+', lambda m: m.group(1) + VERSION, s)
        if t != s:
            open(p, 'w', encoding='utf-8').write(t); n += 1
    print('%d files restamped to %s' % (n, VERSION))


if __name__ == '__main__':
    main()
