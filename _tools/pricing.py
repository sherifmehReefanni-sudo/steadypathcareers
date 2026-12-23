#!/usr/bin/env python3
"""Keeps every price, trial length and billing sentence on the site in step with _tools/pricing.json (the one place for them).

    python3 _tools/pricing.py            apply: rewrite every page, script and page builder that says a changed phrase
    python3 _tools/pricing.py --check    report problems and exit 1 if there are any (the site check runs the same thing)
    python3 _tools/pricing.py --merge <draft.json>
                                         copy a draft's phrases into pricing.json (each phrase line in place), then apply
                                         (the live-payments draft was merged and removed on Dec 19, 2026)

How it works: _tools/pricing.applied.json records each phrase exactly as the pages say it now, and how many times each file
says it. When pricing.json changes, apply finds each old sentence (also in its &#39;, &#x27; and \\' forms) and writes the new
one in the same form, longest phrase first, in one pass; a changed script gets a new ?v= wherever it is loaded, and sw.js a
new V when it lists it (a stamp not used before: sp-YYYYMMDDprice, then b, c, d... on later runs). 'by_hand' phrases and
the text of 'by_hand_files' are left alone (only their ?v= stamps are bumped), and the check fails until a person updates them.

The check fails when:
  - pricing.json was edited but apply was not run;
  - a file states a trial length or one of our prices that is not inside a phrase from pricing.json (a hand edit, a new
    page, or a by-hand item that still says the old price);
  - a file has billing wording (see WORDS) outside the phrases and that file's 'not_ours' entries (comments are not read);
  - a phrase is not in the files, or not as many times, as recorded (a sentence edited by hand);
  - a phrase or value in pricing.json is no longer used anywhere (delete it, or put the sentence back);
  - a 'not_ours' entry's file is gone or no longer has that text;
  - one of our files is loaded with different ?v= stamps in different places;
  - the founding offer switch is not set up as FOUNDING_SWITCH below says.

The founding offer switch (FOUNDING_SWITCH): 'founding_open' (true or false) in pricing.json is the one switch for the founding
offer on every page. Phrases may use {founding_open}, which is written as true or false (the portal's FOUNDING_OPEN line is one,
and the portal shows its founding lines only while it is true). While it is false, each phrase listed in 'founding_closed' is
written with its closed text instead (for a static page whose sentence names the offer). A phrase that names the founding offer
and has no closed text may only be in portal/index.html, where FOUNDING_OPEN hides it."""
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG, APPLIED = '_tools/pricing.json', '_tools/pricing.applied.json'
# Files the tool never reads or writes: itself, the checks (they read pricing.json, and copy_test.js holds deliberately wrong
# lines to prove its own guard), third-party code, the billing copy snapshot (written by copy_test.js --update), and the dated
# promise records (_tools/PROMISES_*.md quote old and new sentences side by side, as a record, never served).
# assets/sam3d.js is built from three.js (third-party code with words like "subscribe" in it); our own part of it,
# _tools/sam/3d/sam3d.src.js, is still read.
SKIP = re.compile(r'^(_tools/pricing\.|_tools/PROMISES_|_tools/site-tests/|_tools/billing/|assets/vendor/|assets/sam3d\.js$|\.github/)')
TEXT = re.compile(r'\.(html|js|json|py|vtt|xml|webmanifest|txt|md|css|toml)$|^_redirects$')

# What counts as stating a trial length or one of our prices. Pay figures on job cards and guides ("$62,000 a year",
# "$905 a week", "$20 per hour") do not match these.
TRIAL = [r'(?i:\bfree for (\d+) days?\b)', r'(?i:\b(\d+) days?, no card\b)', r'(?i:\b(\d+)[- ]day (?:free )?(?:trial|pilot)\b)',
         r'(?i:\bfree (\d+)[- ]day\b)', r'(?i:\b(\d+) days? free\b)']
MONEY = [r'\$(\d+(?:\.\d\d)?)(?![\d,.])(?:</b>)?\s*(?:a|per|/)\s*(?:month|mo)\b', r'\$(\d+(?:\.\d\d)?)(?![\d,.]) (?:today|one time|with code)\b',
         r"\['\w+', '[^'<]+', '\$(\d+)'\]", r'<span class="n[vw]">(\d+)</span>']
# Billing wording: any of these in page text (comments aside) must be inside a sentence from pricing.json or in the file's 'not_ours'.
WORDS = re.compile(r"(?i)\brefund|\brenew(?:s|al|ed|ing)?\b|\bcharg(?:e|es|ed|ing)\b|\bcancel(?:l?ing|s)? (?:anytime|within|your|a paid|it|the plan|stops)"
                   r"|\bto cancel\b|confirm the cancel|\bbilling (?:stops|ends|is|has|stopped)|stop (?:your )?billing|\bpaid plans?\b"
                   r"|\bpayments? (?:received|page|did)|\bfree (?:pilot|days?|access)\b|\bno card\b|\bcard (?:is )?(?:on file|needed)|\bfounding\b"
                   r"|\bsubscri(?:be|ption)|\bfirst charge|\bfees?\b.{0,40}\bprice\b")
MENTION = re.compile('|'.join('(?:%s)' % p for p in TRIAL + MONEY))


def load_config(root=ROOT):
    with open(os.path.join(root, CONFIG), encoding='utf-8') as f:
        return json.load(f)


def founding_open(cfg):
    return cfg.get('founding_open') is True


def render(cfg):
    """{key: text} for every phrase, by-hand ones included. While the founding offer is closed, a phrase with a closed text in
    'founding_closed' is written with that text."""
    v = dict(cfg['values'], founding_open='true' if founding_open(cfg) else 'false')
    phrases = dict(cfg['phrases'])
    if not founding_open(cfg):
        phrases.update({k: t for k, t in cfg.get('founding_closed', {}).items() if k in phrases})
    out = {k: t.format(**v) for k, t in phrases.items()}
    out.update({k: x['text'].format(**v) for k, x in cfg['by_hand'].items()})
    return out


APOS = ["'", '&#39;', '&#x27;', "\\'"]  # the ways an apostrophe is written in the source: as is, in HTML, in JS strings


def encode(text, form):
    return text.replace("'", APOS[form])


def tokenizer(phrases):
    """One regex over every form of every phrase, longest first, so a sentence inside a longer one is matched once, as part of
    the longer one. Returns (regex, {matched text: (key, form)})."""
    table = {}
    for k, t in phrases.items():
        for i in range(len(APOS)):
            table.setdefault(encode(t, i), (k, i))
    rx = re.compile('|'.join(re.escape(s) for s in sorted(table, key=len, reverse=True)))
    return rx, table


def load_files(root=ROOT):
    names = subprocess.run(['git', '-C', root, 'ls-files'], capture_output=True, text=True, check=True).stdout.split('\n')
    out = {}
    for n in names:
        if not n or SKIP.search(n) or not TEXT.search(n):
            continue
        p = os.path.join(root, n)
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding='utf-8') as f:
                out[n] = f.read()
        except UnicodeDecodeError:
            pass
    return out


def load_applied(root=ROOT):
    p = os.path.join(root, APPLIED)
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def strip_comments(path, text):
    """Comments blanked out (same length, so positions and line numbers stay), so notes for developers are not read as page text."""
    blank = lambda m: re.sub(r'[^\n]', ' ', m.group(0))
    text = re.sub(r'/\*.*?\*/|<!--.*?-->', blank, text, flags=re.S)
    if path.endswith('.py'):
        return re.sub(r'(?m)^\s*#.*$', blank, text)
    return re.sub(r'(?m)(?<![:\'"\\])//.*$', blank, text) if path.endswith('.js') else text


def where(phrases, files):
    """{key: {path: how many times}} for every phrase, matched longest first."""
    rx, table = tokenizer(phrases)
    out = {k: {} for k in phrases}
    for path, text in files.items():
        for m in rx.finditer(text):
            k = table[m.group(0)][0]
            out[k][path] = out[k].get(path, 0) + 1
    return {k: dict(sorted(v.items())) for k, v in out.items()}


def next_stamp(current, base):
    """A ?v= or V value that no earlier run today used: the base stamp, then base + b, c ... z, zb, zc ... on later runs."""
    if not current.startswith(base):
        return base
    tail = current[len(base):]
    if not tail or not re.fullmatch('[a-z]+', tail):
        return base + 'b'
    return base + (tail[:-1] + chr(ord(tail[-1]) + 1) if tail[-1] < 'z' else tail + 'b')


VREF = re.compile(r'/((?:assets|img)/[\w./-]+?)\?v=([\w.-]+)')  # a cache-stamped reference to one of our files


def bump_versions(changed, files, base):
    """A changed script or stylesheet gets one new ?v= wherever it is loaded (by-hand files too: a stamp is not their text),
    and sw.js a new V when it lists the file, so no browser or service worker keeps the old copy."""
    out = dict(changed)
    listed = False
    for path in [p for p in changed if p.startswith('assets/')]:
        ref = re.compile(r'(/' + re.escape(path) + r'\?v=)([\w.-]+)')
        now = dict(files, **out)
        olds = {m.group(2) for text in now.values() for m in ref.finditer(text)}
        new = max((next_stamp(v, base) for v in olds), key=lambda v: (len(v), v), default=base)
        for f, text in now.items():
            t = ref.sub(lambda m: m.group(1) + new, text)
            if t != text:
                out[f] = t
                listed = listed or f == 'sw.js'
    if listed:
        out['sw.js'] = re.sub(r"^var V = '([^']+)';", lambda m: "var V = '%s';" % next_stamp(m.group(1), base), out['sw.js'], count=1, flags=re.M)
    return out


def apply(cfg, applied, files, stamp=None):
    """Returns ({path: new text} for changed files, record to save as pricing.applied.json)."""
    new = render(cfg)
    old = new if applied is None else {k: t for k, t in applied['phrases'].items() if k in new}
    by_hand = set(cfg['by_hand'])
    rx, table = tokenizer(old)

    def swap(m):
        k, form = table[m.group(0)]
        if k in by_hand or old[k] == new[k]:
            return m.group(0)
        return encode(new[k], form)
    changed = {}
    for path, text in files.items():
        if path in cfg['by_hand_files']:
            continue
        t = rx.sub(swap, text)
        if t != text:
            changed[path] = t
    changed = bump_versions(changed, files, stamp or 'sp-' + datetime.date.today().strftime('%Y%m%d') + 'price')
    before, after = where(old, files), where(new, dict(files, **changed))
    # a by-hand sentence that changed is expected where the old one is, once a person has rewritten it
    seen = {k: (before.get(k, {}) if k in by_hand and k in old and old[k] != new[k] else after[k]) for k in new}
    return changed, {'phrases': new, 'where': seen}


def problems(cfg, applied, files):
    out = []
    phrases = render(cfg)
    dash = [k for k, t in phrases.items() if '\u2014' in t or '\u2013' in t]
    if dash:
        out.append('pricing.json: no em or en dashes in phrases: ' + ', '.join(dash))
    seen = {}
    for k, t in phrases.items():
        if t in seen:
            out.append('pricing.json: phrases %s and %s say the same thing; keep one' % (seen[t], k))
        seen[t] = k
    out += founding_problems(cfg)
    if applied is None or applied['phrases'] != phrases:
        out.append('pricing.json was changed but the pages were not updated: run  python3 _tools/pricing.py')
    used_vals = set(re.findall(r'\{(\w+)\}', json.dumps([cfg['phrases'], cfg['by_hand']])))
    for v in cfg['values']:
        if v not in used_vals:
            out.append('pricing.json: value %s is not used by any phrase; delete it' % v)
    rx, table = tokenizer(phrases)
    for path, text in sorted(files.items()):
        spans = [(m.start(), m.end()) for m in rx.finditer(text)]
        for s in cfg['not_ours'].get(path, []):
            spans += [(m.start(), m.end()) for m in re.finditer(re.escape(s), text)]
        inside = lambda m: any(a <= m.start() and m.end() <= b for a, b in spans)
        hint = cfg['by_hand_files'].get(path, 'Use a phrase from _tools/pricing.json (add one if needed) and run python3 _tools/pricing.py.')
        for m in MENTION.finditer(text):
            if not inside(m):
                out.append('%s:%d says "%s", which is not a price or trial length from pricing.json. %s' % (path, text.count('\n', 0, m.start()) + 1, m.group(0), hint))
        if not path.endswith(('.css', '.md')):
            for m in WORDS.finditer(strip_comments(path, text)):
                if not inside(m):
                    out.append('%s:%d has billing wording ("%s") that is not a sentence in pricing.json. %s' % (path, text.count('\n', 0, m.start()) + 1, m.group(0), hint))
    for path, texts in sorted(cfg['not_ours'].items()):
        for s in texts:
            if s not in files.get(path, ''):
                out.append('pricing.json: not_ours entry "%s" is not in %s (%s); delete it or fix its file' % (s, path, 'no such file' if path not in files else 'text not found'))
    stamps = {}
    for path, text in sorted(files.items()):
        for m in VREF.finditer(text):
            stamps.setdefault(m.group(1), {}).setdefault(m.group(2), []).append(path)
    for ref, vals in sorted(stamps.items()):
        if len(vals) > 1:
            out.append('%s is loaded with different ?v= stamps: %s. Give every reference the same one.' % (
                ref, '; '.join('?v=%s in %s' % (v, ', '.join(sorted(set(fs)))) for v, fs in sorted(vals.items()))))
    now = where(phrases, files)
    gated = founding_gated(cfg)
    for k in sorted(gated):
        outside = sorted(f for f in now.get(k, {}) if f != PORTAL)
        if outside:
            out.append('%s names the founding offer and has no closed text, but is in %s, where FOUNDING_OPEN cannot hide it. Give it a '
                       'closed text in founding_closed in pricing.json.' % (k, ', '.join(outside)))
    for k in phrases:
        if not now[k]:
            if k in cfg['by_hand']:
                out.append('by hand: "%s" (%s) is not on any page yet. %s' % (phrases[k], k, cfg['by_hand'][k]['why']))
            else:
                out.append('pricing.json: phrase %s ("%s") is not on any page; delete it or put the sentence back' % (k, phrases[k]))
        elif applied is not None and now[k] != applied.get('where', {}).get(k):
            want = applied.get('where', {}).get(k, {})
            for f in sorted(set(now[k]) | set(want)):
                if now[k].get(f, 0) != want.get(f, 0):
                    out.append('%s: "%s" (%s) is there %d time(s), %d expected. If a page was edited by hand, make the change in pricing.json '
                               'instead; if a page was added or removed on purpose, run python3 _tools/pricing.py to record it.' % (f, phrases[k], k, now[k].get(f, 0), want.get(f, 0)))
    return out


PORTAL = 'portal/index.html'
NAMES_FOUNDING = re.compile(r'(?i)\bfounding\b|\{founding_(?:monthly|seats|code)\}')


def founding_gated(cfg):
    """phrase keys that name the founding offer and have no closed text: only the portal may hold them"""
    closed = cfg.get('founding_closed', {})
    return {k for k, t in cfg['phrases'].items() if NAMES_FOUNDING.search(t) and k not in closed}


def founding_problems(cfg):
    out = []
    if not isinstance(cfg.get('founding_open'), bool):
        out.append('pricing.json: founding_open must be true or false (the founding offer switch)')
    closed = cfg.get('founding_closed')
    if not isinstance(closed, dict):
        return out + ['pricing.json: founding_closed must be a map of phrase key to the text shown while the founding offer is closed']
    for k, t in sorted(closed.items()):
        if k not in cfg['phrases']:
            out.append('pricing.json: founding_closed names %s, which is not a phrase' % k)
        elif NAMES_FOUNDING.search(t) or '{founding_open}' in t:
            out.append('pricing.json: the closed text of %s still names the founding offer' % k)
    if not any('{founding_open}' in t for t in cfg['phrases'].values()):
        out.append('pricing.json: no phrase uses {founding_open}, so the portal cannot follow the founding offer switch')
    return out


def merge(config_text, draft):
    """pricing.json text with each phrase in draft['phrases'] put in place of the line that holds that phrase now, and the
    draft's 'founding_closed' texts added to that map (on its one line); the rest of the file (values, by-hand items, layout) is
    left as it is. A draft key that pricing.json does not have is an error."""
    for k, v in draft.get('phrases', {}).items():
        rx = re.compile(r'^(\s*"%s": )"(?:[^"\\]|\\.)*"' % re.escape(k), re.M)
        if len(rx.findall(config_text)) != 1:
            raise SystemExit('pricing.json has no single phrase line for %s; add the phrase there first' % k)
        config_text = rx.sub(lambda m: m.group(1) + json.dumps(v, ensure_ascii=False), config_text)
    if draft.get('founding_closed'):
        # the draft's closed texts join pricing.json's founding_closed map, written back on its one line
        m = re.search(r'^(\s*"founding_closed": )', config_text, re.M)
        if not m:
            raise SystemExit('pricing.json has no founding_closed line; add "founding_closed": {} there first')
        old, end = json.JSONDecoder().raw_decode(config_text, m.end())
        new = dict(old, **draft['founding_closed'])
        config_text = config_text[:m.end()] + json.dumps(new, ensure_ascii=False) + config_text[end:]
    json.loads(config_text)
    return config_text


def main(argv):
    if '--merge' in argv:
        with open(os.path.join(ROOT, argv[argv.index('--merge') + 1]), encoding='utf-8') as f:
            draft = json.load(f)
        with open(os.path.join(ROOT, CONFIG), encoding='utf-8') as f:
            text = merge(f.read(), draft)
        with open(os.path.join(ROOT, CONFIG), 'w', encoding='utf-8') as f:
            f.write(text)
        print('Merged %d phrase(s) into %s.' % (len(draft.get('phrases', {})), CONFIG))
    cfg, files = load_config(), load_files()
    applied = load_applied()
    if '--check' in argv:
        p = problems(cfg, applied, files)
        print('\n'.join(p) if p else 'Prices, trial length and billing wording all match _tools/pricing.json.')
        return 1 if p else 0
    changed, record = apply(cfg, applied, files)
    for path, text in changed.items():
        with open(os.path.join(ROOT, path), 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    with open(os.path.join(ROOT, APPLIED), 'w', encoding='utf-8') as f:
        json.dump(dict({'_read_me': 'Written by _tools/pricing.py: each phrase as the pages say it now, and where. Do not edit by hand.'}, **record),
                  f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('Updated %d file(s): %s' % (len(changed), ', '.join(sorted(changed)) or 'none'))
    left = problems(cfg, record, load_files())
    if left:
        print('\nStill to do by hand (the site check fails until these are done):\n  ' + '\n  '.join(left))
    print('\nAlso outside this repo: Stripe prices and the FOUNDING coupon, the renewal-terms email in the backend, and the app '
          'store listings. If the portal billing text changed, run  node _tools/billing/copy_test.js --update  and review the diff.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
