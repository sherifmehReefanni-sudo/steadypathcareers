# Live payments: website release notes (Dec 19, 2026)

Done and live since Dec 20, 2026.

Branch `live-pay-site`. The site side of the release that turns on live Stripe payments. The backend release (trial length for
new sign-ups, pause for new sign-ups from TRIAL7_FROM (TERMS_EFFECTIVE stays blank, so no earlier sign-up is paused), regions, the hired stop, the renewal-terms email) ships with it.

## What changes

- New sign-ups get the trial length in `_tools/pricing.json` values (7 days). Clients who signed up earlier keep theirs.
- No client-facing "pilot" wording is left.
- Plans can be bought by every client the backend sends `billing.open: true` (NJ, NY and remote: the backend's BILLING_REGIONS).
  A `me` without `open` sells nothing.
- I got hired: the portal reads the answer's `billingStop` (done, working, manual, none) and the statuses the backend sets
  (`hired, canceled`, `hired, cancel pending`, plain `hired`).
- The box above the pay button carries the NY GBL 527-a items, and the Terms have the new section on payments, renewals,
  refunds and cancelling (held for owner approval until the release).

## The release step: fill in the dates, swap the Stripe links, then check with SP_RELEASE=1

The Terms and Privacy pages hold one placeholder until the release:

- `[RELEASE DATE]`: the day new sign-ups get the new trial and the new Terms. The backend's TRIAL7_FROM is 00:00 New York time on
  that day.
- No `[EFFECTIVE DATE]` (owner decision, Dec 20, 2026): no notice email is sent. Clients who signed up before the release
  are bound by the new Terms only when they start a plan, and are never paused, so the backend's TERMS_EFFECTIVE stays
  blank. Pausing them later needs a Terms change with 14 days' notice by email first.

Steps:

1. Replace every `[RELEASE DATE]` in `terms/index.html` and `privacy/index.html` with the real date
   (for example December 22, 2026). Write the same date in the matching `by_hand` phrases in `_tools/pricing.json`
   (terms_trial, terms_earlier_trials, terms_days_end), then run `python3 _tools/pricing.py` and `python3 _tools/pricing.py --check`.
2. Swap the five Stripe links in `BILLING_LINKS` (portal/index.html) for live ones: `plan`, `linkedin`, `salary` and `call`
   (live Payment Links, buy.stripe.com/...) and `portal` (the live customer portal login link, billing.stripe.com/p/login/...).
   The live `plan` Payment Link must allow promotion codes, so a buyer can enter FOUNDING. Each Payment Link sends the buyer back to
   /portal/?v=billing&paid=plan (or linkedin, salary, call). Then bump `sw.js` V.
3. Set the backend's TERMS_DATE to the release date and TRIAL7_FROM to that day at 00:00 New York time. Leave TERMS_EFFECTIVE
   blank and queue no notice email.
4. Run the site checks with the release flag:  `cd _tools/site-tests && SP_RELEASE=1 python3 -m pytest`
   The check `test_release_has_no_date_placeholders` (test_site_hygiene.py) fails while any served page still holds a date
   placeholder or a Stripe test link (buy.stripe.com/test_ or billing.stripe.com/p/login/test_). Without the flag it is skipped;
   `test_date_placeholders_only_on_the_held_legal_pages` and `test_stripe_test_links_only_in_the_portal` always run.
5. Bump `sw.js` V and publish together with the backend release.

## Not in this repo

Stripe live prices, Payment Links and customer portal settings (cancel at period end, no retention step), the FOUNDING coupon and
its promotion code, the renewal-terms email, and the store listings. No notice email to existing clients (owner decision, Dec 20, 2026).
