# Content-Security-Policy plan (Dec 9, 2026)

`_headers` sets only `frame-ancestors 'none'` today. A full policy waits until the inline code below is moved out or hashed, because
a wrong policy would stop the portal or the intake form for every client. /answer/ already has its own meta CSP (kept as is).

## What the pages actually load (from the repo, Dec 9, 2026)

| Directive | Must allow | Why |
|---|---|---|
| `default-src` | `'self'` | |
| `script-src` | `'self'`, `https://static.cloudflareinsights.com`, `https://www.clarity.ms`, `https://scripts.clarity.ms` (Clarity's tag loads a second script; confirm the host in a browser), plus hashes or nonces for inline scripts | 62 inline `<script>` blocks: the theme line in every page head, the Clarity loader, the Cloudflare-off switch on /start/, the services module that lazy-loads hairline.js, and 6 large blocks in portal/index.html (about 2,900 lines). JSON-LD blocks (`application/ld+json`) are not run and need nothing. |
| `style-src` | `'self'`, `https://fonts.googleapis.com`, and `'unsafe-inline'` until inline styles go | Every page has `<style>` blocks and many `style="..."` attributes (section colors `--a`/`--b`); hairline.js and the portal insert style elements. |
| `font-src` | `https://fonts.gstatic.com` | Manrope and Newsreader. |
| `img-src` | `'self' data: blob:` | Inline SVG data URLs in CSS; portal previews and downloads use blob: URLs. |
| `media-src` | `'self'` | /media/ welcome video and captions. |
| `connect-src` | `'self'`, the live backend (`https://<ref>.supabase.co`, and `https://script.google.com https://script.googleusercontent.com` while Apps Script can still be switched back in assets/backend.js), `https://boards-api.greenhouse.io https://api.lever.co` (Ghost check), `https://cloudflareinsights.com` (beacon reports), `https://*.clarity.ms` (Clarity uploads) | |
| `frame-src` | `https://docs.google.com` | Portal document preview iframe (portal/index.html, Docs `/preview`). |
| `form-action` | `'self'` | The forms submit through JS fetch; nothing posts to another site. Stripe is reached by link (`buy.stripe.com`), not a form post. |
| `frame-ancestors` | `'none'` | Already live in `_headers`. |
| `base-uri` / `object-src` | `'none'` | |
| `worker-src` | `'self'` | sw.js. |

Inline event handlers: `offline.html` has `onclick="location.reload()"`; move it into a script before turning on a policy without
`'unsafe-inline'` for scripts.

## Order of work
1. Move the portal's inline blocks into versioned files (the portal shell split from review D, win 1), and the head theme line into
   a small shared file or a hash.
2. Ship the policy above as `Content-Security-Policy-Report-Only` in `_headers` for a week and read the browser reports.
3. Switch to the enforcing header once the reports are clean. Update this file and the `_headers` check in
   `_tools/site-tests/test_site_hygiene.py` in the same commit.
