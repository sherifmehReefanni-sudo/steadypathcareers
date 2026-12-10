# Paused portal after the free days: website release notes (r6, Dec 9, 2026)

Branch `r6-paused-portal`, built on site main `4ed96d4` (the live short intake). Spec: PAUSED_PORTAL_PLAN_2026-12-09.md, sections 5 and 9.

## What changed

- `portal/index.html`: one rule in `drawView`. When the backend's `me` answer has `pause`, every view except Documents, More,
  Plan & billing, Feedback, Delete my account and Search settings draws the paused screen (`vPaused`). `load()` drops job deep
  links (`?ask=`, `?review=`) while paused and moves focus to the screen's heading. Documents hides "Ask for changes" while paused
  (the backend refuses it). The paid banner text is one constant shared by Plan & billing and the paused screen.
- `assets/portal-app.js`: More hides the "Your tools" group while paused.
- A job action refused with `plan needed` shows "Not saved. Your job list is paused." and fetches `me` once (no timer, no
  loop: once per paused spell), so the paused screen appears with focus on its heading.
- `assets/answer.js`: the answer page explains the backend's `plan needed` refusal.
- `_tools/pricing.json`: 8 new phrases (`portal_paused_*`), recorded with `python3 _tools/pricing.py`.
- Without `pause` in `me` nothing on screen changes.

## The paused screen

- Heading: "Pick a plan to continue". Under it: "Your free days ended on <date>."
- "New job matches and new documents are paused, and your job list is hidden until you pick a plan."
- "Nothing is lost. When your plan starts, your job list, your answers and your applications come back as you left them."
- Then exactly one of:
  - a "Pick a plan" button to the existing Plan & billing screen, only when that screen would offer a purchase today (a billing
    object with region NJ) and the visit is not from the app;
  - (the web copy above; a visit from the app gets the neutral screen below);
  - no billing object, or a region that cannot buy: "Plans cannot be picked in your portal yet."
- "Your documents are still here to download." with an Open Documents button.

From the app (`from=app`, 24 hours; store rules) the screen has no plan, price or purchase direction in any state:
heading "Your job list is paused"; "Your free days ended on <date>."; "New job matches and new documents are on hold for
now, and your job list is hidden."; "Nothing is lost. Your job list, your answers and your applications are kept as you
left them."; "We emailed you how to continue." only when the backend sends `pause.emailed` true; the documents line; help
email, Delete my account, Sign out, Privacy policy and Terms. No paid banner or Check again.
- Need help (email), Delete my account, Sign out, Privacy policy and Terms.
- Back from Stripe (`?paid=plan`): the existing "Payment received..." line and a Check again button (one `me`).
- No timer. The screen refreshes when a screen opens, the tab comes back, or Check again is tapped.

## Release order

1. Backend r6, switches missing (inert). Old site and app see no change.
2. This site. Inert until a `me` carries `pause`. At publish set `sw.js` `V` to a new stamp (live is `sp-20261210r3short4`;
   use for example `sp-20261210r6`). The `?v=` stamps for `assets/portal-app.js` and `assets/answer.js` are already new
   (`sp-20261209r6`). No new asset joins the `sw.js` cache list.
3. App build (store review takes time).
4. Only then, and only after live Stripe, BILLING on, the TRIAL_ENDED_EMAIL ready and the Terms line, the owner switches
   `PAUSE_AFTER_TRIAL` on. The backend sends `pause.emailed` only once the free-days-ended email exists and went out.

## Mixed states

| Backend | Site | What a paused client sees on the website |
|---|---|---|
| old (no pause) | old or new | Today's portal. Nothing pauses. |
| r6, switch off | old or new | Today's portal. `me` never has `pause`. |
| r6, switch on | old (not released) | Home and Jobs show no matches, the "From Steady Path" note with the paused text, "Free pilot ended <date>" with the Plan & billing button. Documents work. Ask for changes answers "Not saved. Please try again in a minute." |
| r6, switch on | new | The paused screen above. Documents, More, Plan & billing, Delete my account work. |
| r6, plan paid | new | `pause` is gone from the next `me` (screen open, tab back, or Check again): the full portal returns. |

Production today: BILLING is off, so there is no billing object. If a `me` with `pause` arrived anyway, the screen would show
the heading, the ended date, the two body lines, "Plans cannot be picked in your portal yet.", the documents line and help. No
price, no plan button, no purchase link. (The backend never pauses a client who cannot buy, so this is a fallback only.)

## Known

- `node _tools/billing/copy_test.js` times out waiting for `.bl-status` on this branch and on its base (ba08f12) alike; it is
  not part of the pytest suite. Not caused by this change.
- If r3-short-intake gets a fix commit that bumps `assets/portal-app.js?v=`, the rebase conflicts on that one stamp in
  `portal/index.html` and `sw.js`; keep the newer stamp.
