# Turning off the founding offer (owner note)

The founding offer is the $79 founding price with code FOUNDING, limited to 10 members by the Stripe coupon. One switch turns
it on or off on every page of the site: `founding_open` in `_tools/pricing.json`. The site never checks Stripe by itself, so
the switch is flipped by hand.

## When to flip it

Every time Stripe emails you a successful plan charge, open the Founding Member coupon in the live Stripe Dashboard and look
at its redemptions. When redemptions reach 10 (or the limit you set when you made the coupon), flip the switch that same day.
Until it is flipped, a buyer who types FOUNDING is refused by Stripe and pays the regular price, while the site still shows the
offer. Keep that window short.

## Exactly what to change

1. In `_tools/pricing.json`, change the line `"founding_open": true,` to `"founding_open": false,` (nothing else).
2. From the site folder, run `python3 _tools/pricing.py`. It rewrites the portal's `FOUNDING_OPEN` line to `false` and, once
   the live billing wording is in, the FAQ sentence on the home page and the Questions page.
3. Run the site checks (`cd _tools/site-tests && python -m pytest`), get the usual independent review, bump `V` in `sw.js`,
   and publish. After publishing, search the live site for the word FOUNDING: it should appear nowhere.

Do not edit `FOUNDING_OPEN` in `portal/index.html` by hand: the site check fails if it does not match `pricing.json`. To bring
the offer back (for example a new coupon), set it to `true` and do steps 2 and 3 again.

## What the site shows

| Where | While `founding_open` is true | After it is false |
|---|---|---|
| Portal, Plan & billing, for a client who can buy (NJ, NY or remote US, as the backend's billing regions allow) | The gold founding ribbon, the line "First 10 members pay ... with code FOUNDING." with the code hint, and in the renewal box "(... with code FOUNDING)" and "The founding member price stays ... for as long as you keep the plan." | None of these. The plan card, the regular monthly price, the renewal box and the buy buttons stay as they are. |
| Portal, for a client who cannot buy yet | No founding wording (the "not available yet" line) | Same |
| Portal opened from the phone app (from=app) | No prices, plan pitch or purchase links at all | Same |
| FAQ on the home page and the Questions page, the cost question (only after the live billing wording is merged) | "If you continue, your plan renews every month until you cancel." followed by the founding sentence | Only "If you continue, your plan renews every month until you cancel." The regular price is already stated in the same answer. |
| Every other page | No founding wording | Same |

Clients who already have the founding price keep it: the coupon lasts forever on their plan in Stripe. Flipping the switch only
stops the site from offering it to new buyers.
