"""The App Store review sample pages (Dec 9, 2026): /sample/review/. The review account's jobs and documents link here (backend
migration 20261211010000_r2_review_login.sql, app.review_build). If a page is missing, Apple's reviewer sees "page not found".
Each page opens (with and without the trailing slash), carries noindex, loads no analytics, has no form and no link off the page,
says nothing about buying or prices, has no em dash or banned word, fits a phone, reads with JavaScript off, and follows dark mode.
They are kept out of the sitemap and no other page links to them.
With SP_R2_MIGRATION set to the migration file, every /sample/review/ link in it must have a page here, and each job page must show
the company, title, location, work setting and pay exactly as the migration writes them."""
import os
import re

import pytest

from conftest import ROOT, html_files, sitemap_paths, visible_text

JOB_NOTE = 'Sample posting for app review. This company and job are invented.'
DOC_NOTE = 'Sample document for app review. This person, their employers and their school are invented.'
PAGES = {
    '/sample/review/jobs/1/': 'Operations Coordinator at Kestrel Bay Health Partners (sample posting)',
    '/sample/review/jobs/2/': 'Project Coordinator at Marlowe and Finch Logistics (sample posting)',
    '/sample/review/jobs/3/': 'Office Manager at Quillhaven Dental Studio (sample posting)',
    '/sample/review/jobs/4/': 'Leasing and Operations Assistant at Juniper Row Property Group (sample posting)',
    '/sample/review/jobs/5/': 'Operations Associate at Halcyon Ledger Analytics (sample posting)',
    '/sample/review/jobs/6/': 'Branch Operations Coordinator at Marrowfield Community Credit Union (sample posting)',
    '/sample/review/resume/': 'Tailored resume: Jordan Sample for Quillhaven Dental Studio (sample document)',
    '/sample/review/cover-letter/': 'Cover letter: Jordan Sample for Quillhaven Dental Studio (sample document)',
    '/sample/review/interview-prep/': 'Interview prep: Jordan Sample for Quillhaven Dental Studio (sample document)',
    '/sample/review/base-resume/': 'Base resume: Jordan Sample (sample document)',
}
PATHS = list(PAGES)
ANALYTICS = re.compile(r'clarity\.ms|cloudflareinsights|cf-beacon|googletagmanager|google-analytics|gtag\(|plausible|posthog|segment\.', re.I)
SELLING = re.compile(r'(?i)\bpric|\bbuy|purchas|subscri|checkout|upgrade|\btrial\b|\bplans?\b|\bcoupon|\bdiscount|\brefund|\brenew'
                     r'|\bcharg|\bfees?\b|a month\b|per month\b|/(?:pay|services|start|portal)/|\bpilot'
                     r'|\bfree (?:trial|pilot|for \d+|to start|access)|\btry (?:it |us )?(?:for )?free|\bstart (?:for )?free|\bget started free')
WORDS = re.compile(r'(?i)\bdelve|\bleverag|\brobust|\bseamless|\bcrucial|\bpivotal|\bnavigat|\bjourney|\blandscape')
DASH = re.compile('[—–]')


def file_of(path):
    return os.path.join(ROOT, path.strip('/'), 'index.html')


def raw(path):
    with open(file_of(path), encoding='utf-8') as f:
        return f.read()


@pytest.mark.parametrize('path', PATHS)
def test_page_opens_with_title_and_note(open_page, base_url, path):
    page = open_page(None)
    resp = page.goto(base_url + path, wait_until='load')
    assert resp and resp.status == 200, '%s answered %s' % (path, resp and resp.status)
    assert page.title() == PAGES[path]
    assert page.locator('h1').count() == 1
    text = visible_text(page)
    assert (JOB_NOTE if '/jobs/' in path else DOC_NOTE) in text
    assert page.locator('.sr-note').first.inner_text().strip() == (JOB_NOTE if '/jobs/' in path else DOC_NOTE), 'the sample line is not at the top'
    assert not page.blocked, '%s asked for %s' % (path, page.blocked)


@pytest.mark.parametrize('path', PATHS)
def test_without_trailing_slash_redirects(open_page, base_url, path):
    page = open_page(None)
    r = page.context.request.get(base_url + path.rstrip('/'), max_redirects=0, fail_on_status_code=False)
    assert r.status in (301, 308), '%s answered %s' % (path.rstrip('/'), r.status)
    assert r.headers.get('location', '').split('?')[0].endswith(path), r.headers.get('location')


@pytest.mark.parametrize('path', PATHS)
def test_file_rules(path):
    html = raw(path)
    assert '<meta name="robots" content="noindex,nofollow">' in html
    assert not ANALYTICS.search(html), '%s loads analytics' % path
    assert not re.search(r'<(form|input|textarea|select|button|iframe)\b', html, re.I), '%s has a form control or frame' % path
    assert not DASH.search(html), '%s has an em or en dash' % path
    # scripts: only the one-line theme reader every page has, no file loaded
    scripts = re.findall(r'<script\b[^>]*>(.*?)</script>', html, re.S | re.I)
    assert len(scripts) == 1 and 'sp-theme' in scripts[0] and 'fetch' not in scripts[0], '%s has other scripts' % path
    assert not re.search(r'<script\b[^>]*\bsrc=', html, re.I)
    # no links at all, and every file it loads is on this site
    assert '<a ' not in html.lower(), '%s links somewhere' % path
    for ref in re.findall(r'\b(?:href|src)="([^"]*)"', html):
        assert ref.startswith('/') and not ref.startswith('//'), '%s loads %s from another place' % (path, ref)


@pytest.mark.parametrize('path', PATHS)
def test_wording(open_page, path):
    page = open_page(path)
    text = visible_text(page) + ' ' + page.title()
    assert not SELLING.search(text), '%s says "%s"' % (path, SELLING.search(text).group(0))
    assert not WORDS.search(text), '%s uses "%s"' % (path, WORDS.search(text).group(0))
    assert not DASH.search(text)
    for m in re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', text):
        assert m.endswith('@example.com'), '%s shows the address %s' % (path, m)
    for m in re.findall(r'\b\d{3}-\d{4}\b', text):
        assert m.startswith('555-'), '%s shows the phone number %s' % (path, m)


@pytest.mark.parametrize('path', PATHS)
def test_fits_a_phone(open_page, path):
    page = open_page(path, width=390, height=844)
    over = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    assert over <= 1, '%s scrolls sideways on a phone by %dpx' % (path, over)


def test_reads_with_javascript_off_and_in_dark(browser, base_url):
    def ctx(**kw):
        c = browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', **kw)
        c.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base_url) and r.request.method == 'GET' else r.abort())
        return c
    off, light, dark = ctx(java_script_enabled=False), ctx(color_scheme='light'), ctx(color_scheme='dark')
    try:
        for path, title in PAGES.items():
            p = off.new_page()
            p.goto(base_url + path, wait_until='load')
            assert p.title() == title and p.locator('h1').is_visible(), '%s does not read with JavaScript off' % path
            bg = {}
            for name, c in (('light', light), ('dark', dark)):
                q = c.new_page()
                q.goto(base_url + path, wait_until='load')
                bg[name] = q.evaluate("getComputedStyle(document.querySelector('.sr-paper')).backgroundColor")
            assert bg['light'] != bg['dark'], '%s does not follow dark mode' % path
    finally:
        for c in (off, light, dark):
            c.close()


def test_not_in_sitemap_and_not_linked():
    assert not [p for p in sitemap_paths() if p.startswith('/sample/review')], 'sitemap.xml lists a review sample page'
    own = {os.path.abspath(file_of(p)) for p in PATHS}
    linked = [os.path.relpath(f, ROOT) for f in html_files() if os.path.abspath(f) not in own
              and '/sample/review' in open(f, encoding='utf-8').read()]
    assert not linked, 'these pages link to the review sample pages: %s' % linked
    with open(os.path.join(ROOT, 'sw.js'), encoding='utf-8') as f:
        assert '/sample/review' not in f.read(), 'sw.js precaches a review sample page'


def test_selling_words_rule():
    for bad in ['Start free', 'free trial', 'our pilot', 'free for 14 days', 'try it free', 'See pricing', 'Buy now']:
        assert SELLING.search(bad), bad
    for ok in ['Free parking on site', 'free dental care for you and your family', 'Pay', 'Paid time off']:
        assert not SELLING.search(ok), ok


def test_one_invented_history_across_documents():
    docs = ['/sample/review/resume/', '/sample/review/cover-letter/', '/sample/review/interview-prep/', '/sample/review/base-resume/']
    texts = {p: raw(p) for p in docs}
    for p, t in texts.items():
        assert 'Jordan Sample' in t, p
    for p in ['/sample/review/resume/', '/sample/review/base-resume/']:
        for fact in ['Harbor Lantern Physical Therapy', 'Gullwing Freight Services', 'Copperleaf Family Dental', 'Pinebarrow Community College',
                     'March 2021 to present', 'June 2018 to February 2021', 'August 2015 to May 2018', 'jordan.sample@example.com', '555-0100']:
            assert fact in texts[p], '%s is missing %s' % (p, fact)
    for p in ['/sample/review/resume/', '/sample/review/cover-letter/', '/sample/review/interview-prep/']:
        assert 'Quillhaven Dental Studio' in texts[p], p
    # nothing in the tailored resume goes beyond the base resume: every bullet and every job line is in it word for word,
    # and the jobs are newest first in both
    lines = lambda t: re.findall(r'<(?:li|h3|p class="sr-when")>(.*?)</', t)
    base = set(lines(texts['/sample/review/base-resume/']))
    extra = [l for l in lines(texts['/sample/review/resume/']) if l not in base]
    assert not extra, 'the tailored resume says things the base resume does not: %s' % extra
    for p in ['/sample/review/resume/', '/sample/review/base-resume/']:
        t = texts[p]
        assert t.index('March 2021 to present') < t.index('June 2018 to February 2021') < t.index('August 2015 to May 2018'), '%s is not newest first' % p


# ---- against the backend migration that writes the review account (path in SP_R2_MIGRATION; skipped when absent) ----
MIGRATION = os.environ.get('SP_R2_MIGRATION', '')
# Dec 9, 2026 review: three invented names were too close to real ones and were renamed on the pages first. The migration's own
# builder renames them after its review; until then the migration may still hold the old name. Pay, title, location and setting
# stay strict.
RENAMED = {'Brightwater Dental Studio': 'Quillhaven Dental Studio', 'Tidewell Community Credit Union': 'Marrowfield Community Credit Union',
           'Seabright Home Health': 'Lanternbrook Home Health'}
need_migration = pytest.mark.skipif(not (MIGRATION and os.path.isfile(MIGRATION)), reason='set SP_R2_MIGRATION to the r2 migration file')


def migration_text():
    with open(MIGRATION, encoding='utf-8') as f:
        return f.read()


@need_migration
def test_every_migration_link_has_a_page():
    sql = migration_text()
    base = re.search(r"S constant text := 'https://steadypathcareers\.com(/sample/review)';", sql)
    assert base, 'the migration no longer sets S to https://steadypathcareers.com/sample/review'
    links = set(base.group(1) + m for m in re.findall(r"\bS \|\| '([^']*)'", sql))
    links |= set(re.findall(r'https://steadypathcareers\.com(/sample/review/[^\s\'"]*)', sql))
    assert links, 'no /sample/review/ links found in the migration'
    missing = [l for l in sorted(links) if not os.path.isfile(file_of(l))]
    assert not missing, 'the migration links to pages that do not exist: %s' % missing
    assert links == set(PATHS), 'the migration links %s; this check lists %s' % (sorted(links), sorted(PATHS))


@need_migration
def test_job_pages_match_the_migration():
    sql = migration_text()
    rows = re.findall(r"\(K \+ (\d), v_ref, d - \d+, '([^']*)', '([^']*)', '([^']*)', '([^']*)', '([^']*)', \d+,\s*'posting'.*?S \|\| '([^']*)'", sql, re.S)
    assert len(rows) == 6, 'expected six jobs in the migration, found %d' % len(rows)
    for n, co, title, loc, setting, pay, link in rows:
        co = RENAMED.get(co, co)
        path = '/sample/review' + link
        assert path == '/sample/review/jobs/%s/' % n
        t = re.sub(r'<[^>]+>', ' ', raw(path)).replace('&amp;', '&')
        for want in (co, title, loc, setting, pay):
            assert want in t, '%s does not show "%s" as the migration writes it' % (path, want)
        assert PAGES[path] == '%s at %s (sample posting)' % (title, co)
