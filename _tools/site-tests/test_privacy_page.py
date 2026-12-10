"""The Privacy page describes what the intake form really sends (r7, Dec 10, 2026).

Every key of the form's payload (window.__i2payload(), top level and v2) must be listed in PAYLOAD_SAYS below with the words
on /privacy/ that describe it. A new payload key the page does not describe fails here: add the key, and the page wording
for it, before it ships. Keys that only carry answers from the earlier, longer form must stay blank when only the short form
is filled in, so the page's "earlier, longer intake form" item stays true. Also: the funnel note's claim, the welcome screen's
privacy note, the accepted resume file types and the business name. Nothing is sent: preview mode and the conftest blocks."""
import re

from conftest import ROOT, visible_text
from test_intake import start

# what the page says about each group of answers (exact words, as shown on the page)
SAY = {
    'contact': 'your name, email and phone',
    'town': 'your town, state and ZIP code',
    'titles': 'the job titles you want',
    'field': 'the field you picked if you browse by field',
    'where': 'where you want to work (remote, hybrid or on site)',
    'pay': 'the lowest pay you would accept',
    'job': 'your most recent job title and employer, whether you still work there, your years of experience and your highest education',
    'history': 'if you have no resume, a line about your work history',
    'move': 'whether you are moving to New Jersey or New York, and when and to what town or area',
    'commute': 'the longest commute you want',
    'skip': 'employers to skip',
    'texts': 'whether we may text you about your search at your phone number (if you say yes, we record that date and the date of the terms you were shown)',
    'referred': 'the name of a person who sent you our way',
    'agree': 'we record what the boxes you ticked say, the name you typed as your signature, the date and time, and the date of the terms you were shown',
    'resume': 'Your resume, if you upload one.',
    'older': 'Answers from our earlier, longer intake form:',
    'older_auth': 'It also asked, for example, whether you are authorized to work in the US, whether you need visa sponsorship, your licenses, software you\'ve used',
    'older_private': 'It also asked an optional, private question, "Anything we should plan around?" (such as schedule needs or a workplace '
                     'accommodation). Your answer is stored with your intake answers, marked private, and is kept out of the answers we use on your documents.',
    'not_info': None,  # not information about the person: the request name, the hidden spam trap, the payload version
}
PAYLOAD_SAYS = {
    'action': 'not_info', 'website': 'not_info', 'v2.version': 'not_info',
    'name': 'contact', 'email': 'contact', 'phone': 'contact', 'city': 'town',
    'titles': 'titles', 'v2.field': 'field', 'settings': 'where',
    'payFloor': 'pay', 'v2.payType': 'pay', 'v2.payFloorEntered': 'pay',
    'jobNow': 'job', 'stillThere': 'job', 'v2.yearsExperience': 'job', 'education': 'job', 'history': 'history',
    'relocating': 'move', 'moveWhen': 'move', 'commute': 'commute', 'v2.commuteMinutes': 'commute', 'excludeEmployers': 'skip',
    'v2.textOk': 'texts', 'referred': 'referred',
    'agreeAdult': 'agree', 'agreeTrue': 'agree', 'agreeTrial': 'agree', 'signature': 'agree', 'termsVersion': 'agree',
    'resume': 'resume', 'v2.resumePlan': 'resume', 'v2.needsResumeBuild': 'resume', 'v2.resumeAttached': 'resume',
    'workAuth': 'older_auth', 'sponsorship': 'older_auth', 'licenses': 'older_auth', 'software': 'older_auth', 'softwareOther': 'older_auth',
}
# answers only the earlier, longer form asked (kept from a saved draft or a finish-later link): described by the 'older' item
OLDER = ['linkedin', 'contactBy', 'times', 'types', 'notWant', 'notWantOther', 'getThere', 'nycHybrid', 'payAim', 'start', 'hours', 'shifts',
         'standOut', 'standOutTop', 'standOutOther', 'endedOn', 'numbers', 'school', 'gaps', 'gapWords', 'neverMention', 'privateSearch',
         'anythingElse', 'v2.situation', 'v2.urgency', 'v2.alsoOpen', 'v2.seniority', 'v2.mustSkills', 'v2.skills', 'v2.payTarget',
         'v2.currentPay', 'v2.travel', 'v2.employmentTypes', 'v2.topPriorities', 'v2.companyTypes', 'v2.dreamCompanies', 'v2.dealBreakers',
         'v2.workStyle', 'v2.strengths', 'v2.proudestWin', 'v2.whyShare', 'v2.whyLooking', 'v2.accommodations', 'v2.resumeStyle',
         'v2.coverTone', 'v2.linkedinMakeover', 'v2.fieldAnswers']
PAYLOAD_SAYS.update({k: 'older' for k in OLDER})
PAYLOAD_SAYS['v2.accommodations'] = 'older_private'  # r8: named on its own
# older answers the form fills in by itself from short-form answers (not asked of the person), with the reason
DERIVED = {
    'types': 'the kind of work, from the field picked on the titles screen',
    'hours': 'full-time or part-time, the older form\'s default when nothing was picked',
    'anythingElse': 'summary lines the form writes from the other answers',
}
# a filled-in short form and nothing from the older form
SHORT_ONLY = {
    'name': 'Sam Sample', 'email': 'sam@example.com', 'phone': '732-555-0123', 'city': 'Maplewood, NJ 07040', 'referred': 'Ana Ruiz',
    'relocating': 'Yes, to New York', 'moveWhen': 'March 2027, Queens', 'jobNowTitle': 'Office Manager', 'jobNowEmployer': 'Harbor Dental Group',
    'stillThere': 'Yes', 'years': '9', 'education': "Bachelor's degree", '_at': 0,
    'v2': {'field': 'office', 'titles': ['Office Manager', 'Executive Assistant'], 'payUnit': 'Yearly', 'payFloor': '65000',
           'settingsPick': ['Hybrid'], 'commuteMin': 60, 'avoid': ['Acme Corp']},
}


def keys_of(p):
    out = set(k for k in p if k != 'v2') | set('v2.' + k for k in p['v2'])
    with open(f'{ROOT}/assets/intake2.js', encoding='utf-8') as f:
        if 'b.resume = {' in f.read():
            out.add('resume')  # added at Send, when a file is attached
    return out


def blank(v):
    return v in ('', None, False) or v == [] or v == {}


def test_every_payload_key_is_described_on_the_privacy_page(open_page):
    form = start(open_page, SHORT_ONLY, preview=True)
    keys = keys_of(form.evaluate('window.__i2payload()'))
    new = sorted(keys - set(PAYLOAD_SAYS))
    assert not new, ('the intake now sends %s, which the Privacy page does not describe. Describe it on /privacy/ (What we collect) '
                     'and add it to PAYLOAD_SAYS here.' % new)
    text = visible_text(open_page('/privacy/'))
    for k in sorted(keys):
        say = SAY[PAYLOAD_SAYS[k]]
        assert say is None or say in text, 'Privacy page no longer says %r (describes payload key %s)' % (say, k)


def test_older_form_answers_are_not_asked_by_the_short_form(open_page):
    """the page says these come only from the earlier, longer form: with only short-form answers they must be blank"""
    form = start(open_page, SHORT_ONLY, preview=True)
    p = form.evaluate('window.__i2payload()')
    val = lambda k: p['v2'][k[3:]] if k.startswith('v2.') else p[k]
    asked = [k for k, s in PAYLOAD_SAYS.items() if s.startswith('older') and k in keys_of(p) and k not in DERIVED and not blank(val(k))]
    assert not asked, ('the short form now sends %s without an older answer. Describe it on /privacy/ as asked on the intake form '
                       'and move it out of OLDER here.' % asked)


def test_privacy_page_says_what_the_form_says_before_send(open_page):
    form = start(open_page, None)
    note = 'Until you tap Send or ask for a finish-later link, we only see which step you are on. No name, no answers.'
    assert note in visible_text(form), 'the intake welcome note changed: update this check and the Privacy page together'
    text = visible_text(open_page('/privacy/'))
    assert note in text
    assert 'once you pick one, the kind of work you chose' not in text  # the funnel note sends an empty field
    assert 'It does not include the kind of work you chose, your name, your contact details or any other answer.' in text


def test_privacy_page_lists_every_resume_file_type_the_forms_accept():
    with open(f'{ROOT}/privacy/index.html', encoding='utf-8') as f:
        page = f.read()
    with open(f'{ROOT}/assets/intake2.js', encoding='utf-8') as f:
        intake = f.read()
    with open(f'{ROOT}/assets/portal-app.js', encoding='utf-8') as f:
        portal = f.read()
    accepts = set(re.findall(r'accept="([^"]+)"', intake)) | set(re.findall(r'accept="([^"]+)"', portal))
    assert accepts == {'.pdf,.doc,.docx,.rtf,.txt'}, 'a resume picker accepts other file types now (%s): update the Privacy page' % accepts
    assert 'accept a PDF, Word (.docx or .doc), .rtf or .txt file.' in page
    assert 'Steady Path Careers LLC is a job search service' in page


# r8: the IP address. The backend reads it only for answerLook and answerSave (api/handler.ts clientIp, ipHash: a keyed hash
# in a rate_counters bucket name, deleted by the daily app.cleanup_run once unused for 2 days; the platform's own logs record IPs). Only the /answer/ page calls those.
IP_SAY = "Like any host, Supabase's own systems log basic request details, including your IP address, for a short time. When you use the page our emails' Yes and No buttons open, our backend reads your IP address only to limit how many requests one address can make. Our own code does not store or log it; it keeps only a scrambled code made from it (a keyed hash), deleted in a daily cleanup once it has gone unused for 2 days."
HOST_SAY = 'Like any web host, Cloudflare receives your IP address and basic browser information when you open a page of this site.'


def test_privacy_page_says_who_reads_your_ip_address(open_page):
    import os
    callers = []
    for d, _, fs in os.walk(ROOT):
        if '/_tools' in d or '/.git' in d or '/graphify-out' in d:
            continue
        for n in fs:
            if n.endswith(('.js', '.html')):
                with open(os.path.join(d, n), encoding='utf-8', errors='ignore') as f:
                    if re.search(r'answer(Look|Save)', f.read()):
                        callers.append(os.path.relpath(os.path.join(d, n), ROOT))
    assert callers == ['assets/answer.js'], ('the actions whose IP address the backend reads (answerLook, answerSave) are now called '
                                             'from %s: update the IP sentence on /privacy/' % callers)
    text = visible_text(open_page('/privacy/'))
    assert IP_SAY in text and HOST_SAY in text
