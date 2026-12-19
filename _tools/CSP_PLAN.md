# Content-Security-Policy plan (Dec 9, 2026; report-only shipped Dec 18, 2026)

## Where it stands (Dec 18, 2026)

`_headers` sends, on every page and file:
- `Content-Security-Policy: frame-ancestors 'none'` (enforced, as since Dec 9);
- `Content-Security-Policy-Report-Only:` the full policy below. It blocks nothing; the browser only reports what it would block.
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` (no preload).

/portal/ gets a narrower report-only policy (no analytics or job-board hosts). /answer/ keeps its own enforced meta CSP. The
two differ: the meta tag is stricter for scripts, styles and images, and the site-wide `connect-src` is narrower (it names
`/functions/v1/` and one exact Apps Script address; the meta tag allows the whole Supabase project host and all of
`https://script.google.com`). /answer/ calls only the functions address, which both allow, so nothing there changes. There is no report address yet (no `report-uri` or `report-to`):
reports show in the browser's console only, and the site checks catch them (below).

How it is checked:
- `_tools/site-tests/conftest.py`: every page in every browser context a check makes fails its test on a CSP violation
  (report-only or enforced), the same way a JavaScript error fails it. Checks that serve pages from memory without
  `_headers` get no policy, so nothing is checked there. A check that means to trigger one (the /answer/ half-flip check) asserts it and clears it.
- `_tools/site-tests/test_site_hygiene.py` (`test_security_headers_file`): the exact HSTS value; one report-only policy per path
  (never two joined); `default-src 'self'`, `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`,
  `form-action 'self'`, `worker-src 'self'`; no `'unsafe-eval'`, `*`, `https:` or `data:` scripts; `connect-src` holds both
  addresses in `assets/backend.js` exactly and no other backend; the portal policy has no analytics or job-board host.
- The checks block outside hosts, so Clarity's own follow-up loads are never fetched there. They were checked once on Dec 18 by
  loading every live page, with the new headers put on the responses, and letting the third-party scripts load (every POST
  stopped): zero reports on 55 pages, including the pdf.js worker reading a PDF.

## The policy (site-wide, as in `_headers`)

| Directive | Sources | Why |
|---|---|---|
| `default-src` | `'self'` | |
| `script-src` | `'self' 'unsafe-inline' https://static.cloudflareinsights.com https://www.clarity.ms https://scripts.clarity.ms` | Cloudflare Web Analytics beacon; Clarity's tag and the script it loads. `'unsafe-inline'` until the inline scripts below go. |
| `style-src` | `'self' 'unsafe-inline' https://fonts.googleapis.com` | 34 `<style>` blocks in 22 pages, about 270 `style="..."` attributes (section colors), and style elements made by site.js, home-r37.js and hairline.js. |
| `font-src` | `https://fonts.gstatic.com` | Manrope and Newsreader. |
| `img-src` | `'self' data: blob:` | SVG data URLs in CSS, the fit share image, portal previews and downloads. |
| `media-src` | `'self'` | /media/ welcome video and captions. |
| `connect-src` | `'self'`, `https://<ref>.supabase.co/functions/v1/`, the Apps Script `/exec` address exactly, `https://script.googleusercontent.com`, `https://boards-api.greenhouse.io https://api.lever.co`, `https://cloudflareinsights.com`, `https://*.clarity.ms` | The backend (both addresses in assets/backend.js; the Apps Script deployment was archived on Dec 18, 2026 and no longer answers, so its two entries are kept only until they leave every file together, step 2 below), Ghost Job Checker, beacon reports, Clarity uploads (it uses a.clarity.ms to z.clarity.ms). |
| `frame-src` | `https://docs.google.com` | Portal document preview. |
| `worker-src` / `manifest-src` | `'self'` | sw.js and the pdf.js worker; the web app manifest. |
| `form-action` | `'self'` | Forms submit through JS fetch; Stripe is reached by link. |
| `frame-ancestors` | `'none'` | |
| `base-uri` / `object-src` | `'none'` | |

The portal copy drops the Cloudflare, Clarity, Greenhouse and Lever hosts (`script-src 'self' 'unsafe-inline'`).

If the backend changes (a new Supabase project, a new Apps Script deployment), change `_headers` in the same commit;
`test_site_hygiene.py` fails until both match.

## What must move before scripts can drop 'unsafe-inline'

Inline `<script>` blocks (JSON-LD blocks are not run and need nothing):
- The theme line in every page head (40 pages; two versions: the home page also adds the `js` class). Hash it, or move it to a
  small shared file loaded first.
- The Clarity loader (20 public pages, one version). Hash it.
- portal/index.html: 5 blocks, about 320 KB (demo data at line 817, the main app at 926, Round 4 at 3204, Round 6a at 3441,
  Round 25 at 3767). Move them into versioned files under assets/ (the portal shell split).
- pay/index.html: 2 blocks (the lookup at 165, Offer Check at 285, about 27 KB). Move to a file.
- Small ones (hash or move): app/ (install steps), free/follow-up-scripts/ (copy buttons), free/laid-off-72-hours/ (print
  button), services/ (module that lazy-loads hairline.js), start/ (two: the first-address line and the Cloudflare beacon loader).

Inline event handlers (need `'unsafe-hashes'` or, better, a listener in a script):
- offline.html: `onclick="location.reload()"`.
- assets/portal-app.js lines 1605, 1727, 1873: `onsubmit="return false"` inside built HTML. Replace with one submit listener.

Styles keep `'unsafe-inline'` in the enforced policy: style attributes cannot be hashed without `'unsafe-hashes'`, and the risk
from injected styles is far lower than from scripts.

## Switching from report-only to enforced

1. Now: report-only is live. Keep it for at least a week. The site checks run on every push and daily against the live site and
   fail on any report. Optional: add a report address (a small endpoint that stores reports) to see real visitors' browsers and
   extensions too; if added, allow it in `connect-src` and never store page addresses with keys in them.
2. Stage 1, enforce as is: rename `Content-Security-Policy-Report-Only` to `Content-Security-Policy` in both policies and drop
   the frame-ancestors-only line (the full policy includes it). Scripts still allow `'unsafe-inline'`, but outside scripts,
   fetch and other connections, images, frames, form posts, plugins and `<base>` are then limited to the lists above. That
   makes it harder for an injected script to send data away, but it does not close it: CSP does not govern top-level
   navigation (`location = ...`), `window.open` or prefetch hints, and an allowed analytics host can carry data too. A
   shorter session with an idle limit, and the portal on its own subdomain (so other pages' scripts never share its storage),
   are still needed.
   Conditions before this step:
   - Remove the Apps Script entries from `_headers`, assets/backend.js (APPS_SCRIPT and the 'apps-script' kind), the /answer/
     meta CSP and the backend-switch rollback checks, in one change. Editing `_headers` alone fails the rollback checks.
   - Check Clarity after a real upload: open a public page in one ordinary browser session with nothing blocked, wait for
     Clarity to upload and answer, and confirm the console shows no report-only warnings (the automated checks stop Clarity's
     uploads, so what it loads after its server answers is not covered). Or add a report address first (step 1).
   - Confirm no Cloudflare dashboard feature injects code (Rocket Loader, Zaraz, bot-check scripts; the email-protection
     decoder loads from /cdn-cgi/ on this site and is allowed by `'self'`), and run the live-page check again.
   Update this file and `test_security_headers_file` in the same commit.
3. Stage 2, strict scripts: after the moves above, replace `'unsafe-inline'` in `script-src` with the hashes of what is left
   (the theme line and the Clarity loader), and add a check that recomputes every inline script's hash on every page and finds
   it in the policy that page gets. The enforced site-wide policy is then:
   `default-src 'self'; script-src 'self' 'sha256-<theme>' 'sha256-<home theme>' 'sha256-<clarity loader>' https://static.cloudflareinsights.com https://www.clarity.ms https://scripts.clarity.ms; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data: blob:; media-src 'self'; connect-src (as now, without the Apps Script entries); frame-src https://docs.google.com; worker-src 'self'; manifest-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; upgrade-insecure-requests`
   and the portal's is the same without the analytics and job-board hosts and with `script-src 'self' 'sha256-<theme>'`.

## HSTS

`max-age=31536000; includeSubDomains`. Every subdomain in use on Dec 18, 2026 serves https (www redirects to the main
domain). Any new subdomain must serve https before it gets a DNS record (a mail link-tracking domain on plain
http would stop working). HSTS is sticky: browsers that saw it keep using https for a year, and undoing it means sending
`max-age=0` until those visitors have been back. Preload (`; preload` plus submitting the domain to hstspreload.org) is a
later, harder-to-undo step; consider it after a few months with no problems.
