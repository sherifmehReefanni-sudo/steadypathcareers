# Short intake: release note (branch r3-short-intake, Dec 9, 2026)

## Release dependency: read first

The consent wording changes in this branch (owner decision D2). The intake's box B now reads (pricing.json phrase
`intake_consent_trial`): "I understand it is free for {trial_days} days, that I submit all applications myself, and that no
job, interview or pay is promised. I agree to the Terms of Service and Privacy Policy." Box A is "I'm 18 or older, and
everything I entered is true..." and sets both agreeAdult and agreeTrue.

The backend's consent record (app.intake CONSENT_RECORD, r2b line 161) still says "pilot is free". A matching backend change
(B1: CONSENT_RECORD to the "free for {trial_days} days" wording, a new migration that recreates app.intake from the newest
applied body and changes only that constant) is built separately. The two must go live within the same hour, so the record
kept for each sign-up matches the box the person ticked.

## Release order

1. Backend B1 (consent record): dev, independent review, then production.
2. This site branch, right after B1 (same hour). It carries the portal answers-sheet change (gap wording and "never mention",
   both optional, owner decision D1), so the portal gate (plan section 0, item 2) ships with it.
3. Walk /start/ at 390 and 1280 wide: a fresh form, an old localStorage draft, an old emailed `?d=` link.
4. Watch sign-ups for a week (funnel screens are now welcome, resume, titles, where, contact, confirmSend).

The backend accepts this form's sends without B1 (no field changed); only the stored consent text would be out of step.

## Rollback

Revert the site commit. Drafts written by the short form use the same storage keys and OLD_IDS places, so they open in the
long form. Recreate the previous app.intake body if B1 shipped. The portal sheet change reverts with the site commit.

## Owner items left open (not in this branch)

- B2 (welcome email wording, needs the owner's yes on the text): the email still says documents arrive "usually within about
  an hour"; the site now says "usually arrive within 1 to 2 business days of your Yes".
- TERMS_DATE backend setting reads November 10, 2026; the Terms page says November 12, 2026 (TERMS_VERSION stays 2026-11-12).
- The recorded welcome video and its captions still say the form takes about fifteen minutes (pricing.json by_hand
  `video_no_card`); the pages now say about 3 minutes.
- With the Terms release: privacy/index.html's sentence on what the intake sends before Send (screen notes) says slightly more
  than the short form sends now (only the screen and its stop; the field is always empty). Not changed here.
- For the portal branch (r6-paused-portal or later): the comment above DA_START in assets/portal-app.js says the lists are copied
  from intake2.js O.start; the short intake no longer has O.start (nothing used it). The site check now pins DA_START to the
  list the backend accepts. Portal files were left alone in this branch on purpose.

## Review fixes (Dec 10, 2026)

- The recorded welcome video, its captions (media/welcome-r55.vtt) and the home page transcript keep the recording's words
  ("It takes about fifteen minutes"). The home page now says, inside the video section and inside the video dialog beside
  the transcript, that the form was made shorter since the recording and now takes about 3 minutes (pricing.json phrase
  video_shorter_form). Only index.html embeds the video. When the video is re-recorded, remove that phrase.
- Continue while the resume is being read waits, says "Still reading your resume. One moment.", and moves on by itself once
  reading ends (Back, a new file or "I don't have a resume" cancels that).

