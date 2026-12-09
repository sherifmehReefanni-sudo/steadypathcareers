# Terms change, held (Dec 9, 2026). NOT for release until the owner says yes.

Branch `r2-terms-held`, cut from live main 1539e3b. Only `terms/index.html` changes. It was taken out of `r2-truth-about`
so that branch leaves the Terms byte-identical to main.

## Why it is held

1. The Terms say: "We may update these terms. If a change affects clients, we will email you before it takes effect." and
   "If a change is significant, we'll tell current clients by email before it takes effect." Sending that email needs the
   owner's yes (no message goes to a client without it), and the email must go out before this page is published.
2. The consent the intake records names a Terms version, so the version has to change everywhere in the same release (below).

## The exact text change

Date line:
- Before: "Last updated November 12, 2026"
- After: "Last updated December 9, 2026"

Section "Documents, AI use and automated checks":
- Before: "This work is automated: a person does not review each job, document or answer before you see it."
- After: "This work is automated: a person does not review each job or document before you see it."
- Before: "Questions about pay numbers, accepting or declining an offer, legal matters, immigration, benefits, unemployment or
  tax rules, discrimination, complaints, billing, health or personal matters get a holding reply, and a person answers within
  1 business day."
- After: "A person answers your questions within 1 business day, including questions about pay numbers, accepting or
  declining an offer, legal matters, immigration, benefits, unemployment or tax rules, discrimination, complaints, billing,
  health or personal matters."

Why: the Answer desk writes no holding reply, and every answer draft is held until the owner approves it (review G section 3,
review H section 3), so the current text is false on both points. Owner wording from DECISIONS_2026-12-09 item 2.

## Three things that must ship together

1. `terms/index.html`: this change (and the sitemap `lastmod` for /terms/ set to the release date).
2. `assets/intake2.js` line 14: `var TERMS_VERSION = '2026-11-12';` becomes `'2026-12-09'` (owned by the intake builder).
3. The backend consent record: `CONSENT_RECORD` in the Supabase intake function (latest copy
   `wt-c16/supabase/migrations/20261210120000_c16a_std_answers.sql:468`, earlier copies in 20261117055523 and 20261117064121)
   says "Terms of Service (updated November 10, 2026)"; it must name December 9, 2026. The billing consent record
   (`20261117063809_actions_apps_billing_fit.sql:16`, "terms November 10, 2026") must change too.

Note: today the three already disagree (page November 12, intake 2026-11-12, backend November 10). Fix all three in this release.

## Before release

- Owner approves the text and the client email (draft it; do not send without his yes).
- Email current clients, then publish.
