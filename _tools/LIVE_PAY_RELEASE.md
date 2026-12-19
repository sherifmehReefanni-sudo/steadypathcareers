# Live payments: website release notes (Dec 19, 2026)

Branch `live-pay-site`. The site side of the release that turns on live Stripe payments. The backend release (trial length for
new sign-ups, pause from TERMS_EFFECTIVE, regions, the hired stop, the renewal-terms email) ships with it.

## What changes

- New sign-ups get the trial length in `_tools/pricing.json` values (7 days). Clients who signed up earlier keep theirs.
- No client-facing "pilot" wording is left.
- Plans can be bought by every client the backend sends `billing.open: true` (NJ, NY and remote: the backend's BILLING_REGIONS).
  A `me` without `open` sells nothing.
- I got hired: the portal reads the answer's `billingStop` (done, working, manual, none) and the statuses the backend sets
  (`hired, canceled`, `hired, cancel pending`, plain `hired`).
- The box above the pay button carries the NY GBL 527-a items, and the Terms have the new section on payments, renewals,
  refunds and cancelling (held for owner approval until the release).

## The release step: fill in the dates, then check with SP_RELEASE=1

The Terms and Privacy pages hold two placeholders until the release:

- `[RELEASE DATE]`: the day new sign-ups get the new trial and the new Terms. The backend's TRIAL7_FROM is 00:00 New York time on
  that day.
- `[EFFECTIVE DATE]`: the day the new Terms take effect for existing clients, at least 14 days after the notice email. It must
  equal the backend's TERMS_EFFECTIVE.

Steps:

1. Replace every `[RELEASE DATE]` and `[EFFECTIVE DATE]` in `terms/index.html` and `privacy/index.html` with the real dates
   (for example December 22, 2026). Write the same dates in the matching `by_hand` phrases in `_tools/pricing.json`
   (terms_trial, terms_earlier_trials, terms_days_end), then run `python3 _tools/pricing.py` and `python3 _tools/pricing.py --check`.
2. Set the backend's TERMS_DATE to the release date, TRIAL7_FROM to that day at 00:00 New York time, and TERMS_EFFECTIVE to the
   effective date.
3. Run the site checks with the release flag:  `cd _tools/site-tests && SP_RELEASE=1 python3 -m pytest`
   The check `test_release_has_no_date_placeholders` (test_site_hygiene.py) fails while any served page still holds a placeholder.
   Without the flag it is skipped, and `test_date_placeholders_only_on_the_held_legal_pages` keeps the placeholders to those two pages.
4. Bump `sw.js` V and publish together with the backend release.

## Not in this repo

Stripe live links and prices (BILLING_LINKS in portal/index.html still point at TEST links), the FOUNDING coupon, the renewal-terms
email, the notice email to existing clients, and the store listings.
