"""Promise guard: no served page or page builder may state a timing, volume, automation or guarantee promise the service
does not keep. The approved wording is the owner's (/home/claude/DECISIONS_2026-12-09.md, item 2):
  setup "within 2 business days"; "We aim for 5 to 10 matches a week. Most clients see their first matches within the first
  week."; documents "usually arrive within 1 to 2 business days of your Yes"; questions "A person answers within 1 business
  day."; "Your search runs twice a week and we recheck open postings daily."; "we stop your billing within 1 business day".
Each rule below is a wording the service cannot keep. ALLOWED lists text that matches a rule but is true (advice in the free
tools, examples, the daily posting recheck, a no-guarantee line). KNOWN lists old wording in files other builders own; it is
allowed only until that branch lands (then delete the entry, and the guard is strict there too)."""
import html
import os
import re
import subprocess

from conftest import ROOT

RULES = {
    'within about an hour': r'about an hour|within an hour|within the hour',
    'same day': r'same[- ]day',
    'runs every day': r'every day|including weekends|weekends and holidays|seven days a week|24/7|around the clock',
    'automated answer': r'automated answer|answered automatically|instant(?:ly)? (?:answer|reply)|holding reply',
    'documents within 1 business day at most': r'business day at most',
    'setup within 1 business day': r'(?:set ?up|go through your answers|review your answers)[^.]{0,80}within (?:1|one) business day'
                                   r'|within (?:1|one) business day[^.]{0,60}(?:set ?up|your search|search starts|first matches)',
    'matches without "aim for"': r'(?<!aim for )\b5 to 10 (?:matches |jobs |new jobs )?(?:a|per|each) week',
    'guarantee': r'guarantee',
}
NEGATION = re.compile(r"\b(?:no|not|never|can't|cannot|doesn't|don't|isn't|no one|wary|nothing)\b", re.I)

# (file, rule, text that must be in the matched sentence)
ALLOWED = [
    ('index.html', 'runs every day', 'Checked again every day'),             # the daily posting recheck (owner wording)
    ('index.html', 'guarantee', 'Need a guaranteed job or a guaranteed salary'),  # "Not a fit if you" list
    ('index.html', 'guarantee', 'Can you guarantee me a job?'),              # FAQ question; the answer says no one can
    ('questions/index.html', 'guarantee', 'Can you guarantee me a job?'),
    ('guides/fake-job-postings/index.html', 'guarantee', 'They guarantee you the job'),  # a scam sign, not our promise
    ('services/index.html', 'same day', 'auth approved the same day'),       # invented example interview story
    ('free/follow-up-scripts/index.html', 'same day', ''),                   # advice: send a thank-you the same day
    ('_tools/build-free.py', 'same day', ''),                                # builds the follow-up scripts page
    ('assets/data/followup-scripts.json', 'same day', ''),                   # portal copy of the same advice
    ('assets/portal-app.js', 'same day', 'thank-you'),                       # follow-up advice in the portal
    ('assets/intake2.js', 'runs every day', 'Weekends and holidays'),       # intake question about the client's own schedule
    ('assets/intake2.js', 'guarantee', 'Guaranteed base pay'),               # intake answer choices: what the client wants in a job
    ('assets/intake2.js', 'guarantee', 'a guaranteed daily rate'),
    ('assets/portal-app.js', 'same day', 'Send it the same day. Swap in the interviewer'),  # thank-you note advice
]
# Old wording in files this branch does not own. TODO: delete each entry when the branch named fixes it.
KNOWN = [
    ('portal/index.html', 'within about an hour', 'usually within about an hour, and within 1 business day at most',
     'portal builder: documents wording to "usually arrive within 1 to 2 business days of your Yes"'),
    ('portal/index.html', 'documents within 1 business day at most', 'usually within about an hour, and within 1 business day at most',
     'portal builder, same line'),
    ('assets/intake2.js', 'setup within 1 business day', 'we go through your answers within 1 business day',
     'intake builder: setup is "within 2 business days"'),
    ('assets/intake2.js', 'setup within 1 business day', "We go through your answers and resume') + '</b> within 1 business day",
     'intake builder, done screen'),
    ('terms/index.html', 'automated answer', 'get a holding reply, and a person answers within 1 business day',
     'branch r2-terms-held (needs the owner\'s yes and a client email first)'),
]
TEXT = re.compile(r'\.(html|js|json)$')
SKIP = re.compile(r'^(_tools/(?!build-)|assets/vendor/|\.github/|pay/data\.json|testimonials\.json|manifest\.webmanifest)')


def files():
    names = subprocess.run(['git', '-C', ROOT, 'ls-files'], capture_output=True, text=True, check=True).stdout.split('\n')
    out = {}
    for n in names:
        if n and (TEXT.search(n) or re.match(r'_tools/build-.*\.py$', n)) and not SKIP.search(n):
            with open(os.path.join(ROOT, n), encoding='utf-8') as f:
                out[n] = f.read()
    return out


def sentence(text, a, b):
    s = max(text.rfind('. ', 0, a), text.rfind('>', 0, a))
    e = min([x for x in (text.find('. ', b), text.find('<', b), b + 200) if x != -1])
    return text[s + 1:e + 1]


def problems(found_files):
    out = []
    for path, raw in sorted(found_files.items()):
        text = html.unescape(raw)
        for rule, rx in RULES.items():
            for m in re.finditer(rx, text, re.I):
                around = text[max(0, m.start() - 200):m.end() + 200]
                sent = sentence(text, m.start(), m.end())
                if rule == 'guarantee' and NEGATION.search(sent):
                    continue
                if any(f == path and r == rule and t in around for f, r, t in ALLOWED):
                    continue
                if any(f == path and r == rule and t in around for f, r, t, _ in KNOWN):
                    continue
                out.append('%s:%d [%s] %r' % (path, raw.count('\n', 0, m.start()) + 1, rule, sent.strip()[:160]))
    return out


def test_no_promise_the_service_cannot_keep():
    found = problems(files())
    assert not found, ('Promise wording the service does not keep (use the owner-approved wording in the module docstring, '
                       'or add a true exception to ALLOWED):\n' + '\n'.join(found))


MUTATIONS = [
    'Your documents are ready within about an hour of your Yes.',
    'We send your matches the same day.',
    'Your search runs every day, including weekends.',
    'We guarantee 5 to 10 matches a week.',
    'Usually 5 to 10 a week, once you agree your titles.',
    'We set up your search within 1 business day.',
    'Within 1 business day</p><h3>We build your search</h3>',
    '<p class="when">Within 1 business day</p><h3>We set up your search</h3>',
    'Questions in your portal get an automated answer.',
    'Documents arrive within 1 business day at most.',
]


def test_guard_catches_each_bad_promise():
    base = files()
    for bad in MUTATIONS:
        for page in ('index.html', 'about/index.html', 'questions/index.html'):
            mutated = dict(base, **{page: base[page].replace('</main>', '<p>%s</p></main>' % bad, 1)})
            assert mutated[page] != base[page]
            found = '\n'.join(problems(mutated))
            assert page + ':' in found, 'not caught on %s: %s' % (page, bad)


VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}


def unbalanced(markup):
    from html.parser import HTMLParser

    class P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack, self.errors = [], []

        def handle_starttag(self, tag, attrs):
            if tag not in VOID:
                self.stack.append(tag)

        def handle_endtag(self, tag):
            if tag in VOID:
                return
            if self.stack and self.stack[-1] == tag:
                self.stack.pop()
            else:
                self.errors.append('line %d: </%s> while <%s> is open' % (self.getpos()[0], tag, self.stack[-1] if self.stack else ''))
    p = P()
    p.feed(markup)
    return p.errors + (['unclosed: ' + ', '.join(p.stack[-3:])] if p.stack else [])


def test_pages_have_balanced_tags():
    """every element closes in order (no stray </div> closing a hero early, as about/index.html once had)"""
    bad = {}
    for path, text in files().items():
        if path.endswith('.html'):
            errs = unbalanced(text)
            if errs:
                bad[path] = errs[:3]
    assert not bad, bad
    assert unbalanced('<div><div></div></div></div>'), 'the balance check misses a stray closing tag'
