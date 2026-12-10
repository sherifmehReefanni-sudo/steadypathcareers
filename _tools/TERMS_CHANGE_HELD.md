# Terms change, held (drafted Dec 9, 2026). NOT for release until the owner says yes.

Branch `r4-terms-update`, cut from live main bf55758. It carries the earlier held answer-wording change (first held on
`r2-terms-held`) plus the billing draft: the free days, day 15, how billing starts, how to cancel and when it takes
effect, refunds, no promise of a result, and how clients are told about changes. The page keeps its URL, sections and style.

## Why it is held

1. The Terms say: "If a change affects clients, we will email you before it takes effect." Sending that email needs the
   owner's yes, and it must go out before this page is published.
2. The effective date is the day paid billing goes live, not yet set. It is the one "OWNER TO CONFIRM" left on the page
   (the "Last updated" line). Fill it at publish.
3. The consent the intake records names a Terms version, so the date has to change everywhere in the same release (below).

## Where the wording lives

Every billing sentence on the page is a `by_hand` phrase (`terms_*`) in `_tools/pricing.json`, so the site check knows it.
To change one, edit the page and the phrase together, then run `python3 _tools/pricing.py` twice (the first run records the
old place, the second the new one) and `python3 _tools/pricing.py --check`.

## Things that must ship together

0. HARD DEPENDENCY: the page must not publish before the paused portal view exists in the product (after day 14 with no
   plan: no new matches or documents, job list hidden; the client can still sign in, download documents already made,
   choose a plan and delete their account). The draft Terms promise exactly that.
1. `terms/index.html`: replace "Last updated OWNER TO CONFIRM" with the effective date, and set the sitemap `lastmod` for
   /terms/ to that date (left at 2026-11-09 on this branch).
2. `assets/intake2.js` line 14: `var TERMS_VERSION = '2026-11-12';` becomes the effective date (owned by the intake builder).
3. The backend: TERMS_DATE, `CONSENT_RECORD` in the Supabase intake function ("Terms of Service (updated November 10,
   2026)") and the billing consent record ("terms November 10, 2026") all name the effective date.
4. `sw.js`: a new `V` stamp not used on any branch before.

Note: today these disagree (page and intake November 12, backend November 10).

## Before release

- Owner approves the text and the client email (draft kept outside the repo; do not send without his yes).
- Email current clients at least 14 days before the effective date (the Terms promise 14 days notice), then publish on
  that date, together with live Stripe billing.
