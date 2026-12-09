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
    'within about an hour': r'about an hour|within an hour|within the hour|within minutes|within 24 hours|in 24 hours',
    'same day': r'same[- ]day',
    'instantly': r'\binstantly\b|\binstant (?:answers?|repl\w+|results?|matches|documents?|access)\b',
    'runs every day': r'every day|including weekends|weekends and holidays|seven days a week|24/7|around the clock'
                      r'|(?:search|service|system)\w*[^.]{0,30}\bruns? daily|\bruns daily',
    'automated answer': r'automated answer|answered automatically|holding reply',
    'documents within 1 business day at most': r'business day at most',
    'setup within 1 business day': r'(?:set ?up|go through your answers|review your answers)[^.]{0,80}within (?:1|one) business day'
                                   r'|within (?:1|one) business day[^.]{0,60}(?:set ?up|your search|search starts|first matches)',
    'number of matches a week': r'(?<!aim for )(?<!to )(?<![$\d,.])\b(?:\d+ (?:to \d+ )?(?:matches|jobs|new jobs|openings|postings)|\d+ to \d+)'
                                r' (?:a|per|each|every) week',
    'guarantee': r'guarantee',
}

# An exception covers one exact sentence (as sentence() cuts it) in one file, for one rule.
# (file, rule, exact sentence)
ALLOWED = [
    ('index.html', 'runs every day', 'Checked again every day'),                 # h3 of the daily posting recheck (owner wording)
    ('index.html', 'guarantee', 'Need a guaranteed job or a guaranteed salary'),  # "Not a fit if you" list
    ('index.html', 'guarantee', 'Can you guarantee me a job?'),                  # FAQ question; the answer says no one can
    ('questions/index.html', 'guarantee', 'Can you guarantee me a job?'),
    ('guides/fake-job-postings/index.html', 'guarantee', 'They guarantee you the job'),  # a scam sign, not our promise
    ('services/index.html', 'same day', 'Result: auth approved the same day, patient kept the appointment.'),  # invented example
    ('sample/review/base-resume/index.html', 'runs every day',
     'Updated shipments in the logistics tracking software every day during the final year in the role.'),  # sample resume line
    ('sample/review/interview-prep/index.html', 'runs every day',
     'At Gullwing Freight Services you used the logistics tracking software every day during your final year there.'),
    ('sample/review/jobs/2/index.html', 'runs every day',
     'Update our logistics software with shipment and project status every day.'),  # sample job duty
    # follow-up advice (free tool, its builder, the portal copy): when the client should send a thank-you note
    ('free/follow-up-scripts/index.html', 'same day', 'Same-day thank-you after an interview'),
    ('free/follow-up-scripts/index.html', 'same day', 'The same day, within a few hours.'),
    ('_tools/build-free.py', 'same day', 'Same-day thank-you after an interview'),
    ('_tools/build-free.py', 'same day', 'The same day, within a few hours.'),
    ('assets/data/followup-scripts.json', 'same day', 'Same-day thank-you after an interview'),
    ('assets/data/followup-scripts.json', 'same day', 'The same day, within a few hours.'),
    ('assets/portal-app.js', 'same day', 'Send it the same day.'),
    ('assets/portal-app.js', 'same day', 'Practice the questions they are likely to ask, and send a thank-you note the same day.'),
    ('assets/portal-app.js', 'same day', 'follow-up a week, a thank-you the same day as an interview, a nudge five business days after it.'),
    # answer choices about the client's own job wishes and schedule
    ('assets/intake2.js', 'runs every day', 'Weekends and holidays'),
    ('assets/intake2.js', 'guarantee', 'Guaranteed base pay (not commission or production only)'),
    ('assets/intake2.js', 'guarantee', 'A mentor, free parking, a guaranteed daily rate'),
    ('assets/portal-app.js', 'guarantee', 'Guaranteed base pay (not commission or production only)'),
    # sentences that say nothing is guaranteed
    ('level-up/index.html', 'guarantee', 'No credential guarantees a job.'),
    ('_tools/build-levelup.py', 'guarantee', 'No credential guarantees a job.'),
    ('assets/data/training-finder.json', 'guarantee', 'Eligibility does not guarantee acceptance...\\'),
    ('guides/reverse-recruiter/index.html', 'guarantee', 'And one rule from the FTC that applies to every kind of job help: be wary of '
                                                         'anyone who promises you a job or guarantees results.'),
    ('portal/index.html', 'guarantee', 'No job, interview or pay is guaranteed.'),
    ('questions/index.html', 'guarantee', "There's no guarantee an employer will move, and the decision is always yours."),
    ('services/index.html', 'guarantee', "The decision is always yours, and there's no guarantee an employer will move."),
]
# Old wording in files this branch does not own, or held on another branch. TODO: delete each entry when the branch named lands.
# (file, rule, exact sentence, TODO)
KNOWN = [
    ('portal/index.html', 'within about an hour', 'For each Yes, a resume and cover letter for that job are drafted automatically, '
     'usually within about an hour, and within 1 business day at most, and checked against your own resume.',
     'portal builder: use "usually arrive within 1 to 2 business days of your Yes"'),
    ('portal/index.html', 'documents within 1 business day at most', 'For each Yes, a resume and cover letter for that job are drafted '
     'automatically, usually within about an hour, and within 1 business day at most, and checked against your own resume.',
     'portal builder, same line'),
    ('assets/intake2.js', 'setup within 1 business day',
     'What happens next: we go through your answers within 1 business day and email you.',
     'intake builder: setup is "within 2 business days"'),
    ('assets/intake2.js', 'setup within 1 business day',
     "We go through your answers' : 'We go through your answers and resume') + '</b> within 1 business day.",
     'intake builder, done screen'),
    ('terms/index.html', 'automated answer', 'Questions about pay numbers, accepting or declining an offer, legal matters, immigration, '
     'benefits, unemployment or tax rules, discrimination, complaints, billing, health or personal matters get a holding reply, and a '
     'person answers within 1 business day.',
     "branch r2-terms-held (needs the owner's yes and a client email first)"),
]
TEXT = re.compile(r'\.(html|js|json|vtt)$')
SKIP = re.compile(r'^(_tools/(?!build-)|assets/vendor/|\.github/|pay/data\.json|testimonials\.json|manifest\.webmanifest)')


def files():
    names = subprocess.run(['git', '-C', ROOT, 'ls-files'], capture_output=True, text=True, check=True).stdout.split('\n')
    out = {}
    for n in names:
        if n and (TEXT.search(n) or re.match(r'_tools/build-.*\.py$', n)) and not SKIP.search(n):
            with open(os.path.join(ROOT, n), encoding='utf-8') as f:
                out[n] = f.read()
    return out


# a sentence ends at . ? ! followed by a space, a tag, a line break, a double quote, or a single quote that is not an apostrophe
BOUND = re.compile(r"[.?!](?= )|[<>\n\"]|(?<![A-Za-z])'|'(?![A-Za-z])")


def sentence(text, a, b):
    """the sentence around text[a:b], cut at the nearest sentence end, tag, line break or quote on each side"""
    s = 0
    for m in BOUND.finditer(text, max(0, a - 600), a):
        s = m.end()
    m = BOUND.search(text, b)
    e = m.start() + (1 if m and text[m.start()] in '.?!' else 0) if m else len(text)
    return text[s:e].strip()


def problems(found_files):
    out = []
    for path, raw in sorted(found_files.items()):
        text = html.unescape(raw)
        for rule, rx in RULES.items():
            for m in re.finditer(rx, text, re.I):
                sent = sentence(text, m.start(), m.end())
                if (path, rule, sent) in {(f, r, t) for f, r, t in ALLOWED} | {(f, r, t) for f, r, t, _ in KNOWN}:
                    continue
                out.append('%s:%d [%s] %r' % (path, raw.count('\n', 0, m.start()) + 1, rule, sent[:200]))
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
    'Your documents arrive within minutes.',
    'A person replies within 24 hours.',
    'Matches arrive instantly.',
    'Your search runs daily.',
    'You get 8 matches every week.',
    'No stale postings, guaranteed.',
    'Checked again every day, so your search never stops.',
    'There is no catch: we guarantee interviews.',
]


def test_guard_catches_each_bad_promise():
    base = files()
    before = len(problems(base))
    for bad in MUTATIONS:
        for page in ('index.html', 'about/index.html', 'questions/index.html'):
            mutated = dict(base, **{page: base[page].replace('</main>', '<p>%s</p></main>' % bad, 1)})
            assert mutated[page] != base[page]
            assert len(problems(mutated)) > before, 'not caught on %s: %s' % (page, bad)
    # the captions of the recorded welcome video are read too
    vtt = 'media/welcome-r55.vtt'
    assert vtt in base
    mutated = dict(base, **{vtt: base[vtt] + '\n00:01:10.000 --> 00:01:12.000\nYour documents arrive within about an hour.\n'})
    assert len(problems(mutated)) > before
    # an exception covers its exact sentence only: the same words inside a longer sentence are caught
    mutated = dict(base, **{'index.html': base['index.html'].replace('Checked again every day', 'Checked again every day, all year', 1)})
    assert len(problems(mutated)) > before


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
