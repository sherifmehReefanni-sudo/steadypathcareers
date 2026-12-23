# Sam

Since Dec 22, 2026 the website shows Sam in 3D (owner, Dec 22: "I want to put live 3d Sam on all pages"). The phone apps still
draw the flat Sam; his source is kept in `flat/` for them only, and that folder goes when they move over.

## How it works

| File | What it is |
| --- | --- |
| `3d/sculpt.py` | Sculpts his shape and writes `assets/sam3d.bin`. Change his looks here. `DETAIL` is the share of triangles kept (.18 since Dec 23, 2026; .36 before: side by side at 640 px wide they look the same). |
| `3d/sam3d.src.js` | How he is drawn and moves: materials, skeleton, poses, moves, idle habits, and one WebGL view for every Sam on a page. Built into `assets/sam3d.js` with the parts of three.js it uses. |
| `3d/sam-live.src.js`, `3d/sam-live.src.css` | When he plays and for how long. Every page loads this small part (about 3 KB). Its first comment says how to place him. |
| `3d/build.mjs` | `cd _tools/sam/3d && npm install && node build.mjs` writes `assets/sam3d.js`, `assets/road.js`, `assets/sam-live.js`, `assets/sam-live.css`. |
| `3d/road.src.js`, `3d/digits.json` | The home page's road, and the numerals (Abril Fatface outlines) that stand in its hills. Built into `assets/road.js`; three.js and Sam come from `assets/sam3d.js` at run time, so both must carry the same `?v=`. |
| `3d/render_road.py` | Draws the still picture of each stop, `img/road/*.webp`. Run after changing the road, Sam, the plan price or the length of a stop's words. |
| `3d/render_stills.py` | Draws the still images in `img/sam/3d/` with the shipped engine. Run after either of the two above. |
| `3d/place.py` | The table of inner pages (pose, move, side). Puts him on them and stamps one version on every Sam file. **Give `VERSION` a new value whenever a Sam file changes**, then run it, and give `sw.js` a new `V`. |

Changing a script that places him (`assets/intake2.js`, `assets/portal-app.js`) also needs that script's own new `?v=`.

## What a visitor downloads

- Every page: `sam-live.js` and `sam-live.css`, about 3 KB, and a still of 14 to 16 KB (33 KB on About).
- Once, after the page has loaded and only when a Sam is near the screen: `sam3d.js` and `sam3d.bin`, about 400 KB. The browser
  and the service worker keep them for every other page. A release that changes `sw.js` V clears that copy, so it is fetched again.
- Never, and the still stays: reduced motion, no graphics chip, an old browser, no JavaScript; also data saver, a 3G or slower
  line, or 2 GB of memory or less where the browser says so (Chrome and Edge do; Safari and Firefox do not, so an iPhone on a
  slow line still fetches him, after the page itself). If the 3D view is lost later, the still comes back.

## The home page's road (owner, Dec 22, 2026)

One road from sunrise to daylight, and **what he does matches what the stop says**. It opens at the board that reads Your resume, The
jobs you want, Where, Your lowest pay (owner, Dec 23, 2026; the big $62,000 that stood here is gone). The first two sections are that
one place: he waves beside the empty board (start), and scrolling on steps closer while he ticks it (how it works). Then he walks on: stamps the posting or stops it (10 checks), points at the pay, hands over the resume, and opens the office door
(price). Below the road he gives a thumbs up (a good fit), shakes his head (not a fit), holds up the tool you point at, listens beside
the questions and nods when one opens, and waves at the end. One action per stop, then breathing and looking around.

- The page is complete without it: sections of words over still pictures (18 to 40 KB each, loaded as they come into view). That is
  what people get without JavaScript, with reduced motion, data saver, no graphics chip, a window under 540 px tall, or where the words
  of a stop would not fit above the scene. The choice is made in the page's `<head>` and in the short script right after the road
  (`SPLook`), before the first paint. If the live road ever has to stop later, the reader keeps their place in the page.
- Where it is live, `road.js` (about 19 KB) and the 3D files are fetched after the page has loaded; the still shows until then.
- The numbers at "No posted pay" and at the price stop are read from the page (`#samplePay`, `#pricing .then b`),
  so `pricing.json` stays the one place for the price.
- A slow device gets fewer pixels first (if that does not help, they come back), then the plain page. After 30 seconds with nothing happening, off screen, or in a hidden tab,
  nothing is drawn.
- Dark mode is the same road in the evening. The words are always light there.
- Fonts: Overpass and Abril Fatface, SIL Open Font License 1.1, served from `assets/fonts/`.
- Checks: `_tools/site-tests/test_road.py`.

### What it may cost on a phone (owner, Dec 23, 2026: "on the phone it runs a little slow")

`test_road.py` holds these at 430 by 820, three pixels a point, over the whole walk, shadows included.

| In any one frame | Before | Now | Limit |
| --- | --- | --- | --- |
| Draw calls | 286 | 79 | 90 |
| Triangles (thousand) | 434 | 99 | 120 |
| Pixels drawn | 1.41 million (2 a point) | 0.79 million (1.5 a point) | 1.5 a point |
| Layout reads while scrolling | one or more a frame | 0 | 0 |

How it stays there, for whoever adds something to the road:

- `pack(group, keep)` turns everything of one place that never moves on its own into one mesh; colours and finish ride on the vertices
  (`fuse` in `sam3d.src.js` does the same for Sam's clothes, shoes, glasses and clipboard). Call it last, and name what still moves.
- Things with a round outline get `lightShadow(mesh, cell)`: the shadow is drawn from a coarse copy inside the same mesh.
- Shadows are drawn again only while something that throws one moves. Set `busy = true` in a frame that moves something.
- The ground and the trees are cut into stretches (`strips`), and each place has a distance past which it is not drawn (`places`).
- `warm()` sends every material, picture and shape to the graphics chip before the live road shows. Anything made later stalls a frame.
- `W.y` is where the page is scrolled to, noted by the scroll listener. A frame must not ask the page for sizes or places.

## Rules (owner)

- **Short** (the default): a move is within 1.6 s, then he eases back. **Focus** (`data-timing="focus"`): up to 2.4 s, only where
  Sam is the focus, never beside body text.
- He plays once per page view. The portal's Sam plays each time his view comes to the front, never on a redraw.
- Nothing loops. `data-idle="on"` (breathing, looking around, small habits) runs at most 30 s of on-screen time per appearance or
  move. It is on in the page scenes, below the road on the home page and on About. It is off beside "Not a fit", in the
  intake and the portal, where people are reading or working.
- A Sam 90 px or wider looks toward the mouse while it moves, at any time (not on touch screens, not under reduced motion).
- Nothing is drawn while he is still, off screen, or in a hidden tab. A device that cannot keep up gets fewer pixels first, then
  no idle.
- Calm moves only (settle, tilt) on Privacy, Terms, Delete my account and the two "laid off" pages.
- No Sam on the email-answer page (its own strict policy), the offline page (nothing to fetch him with) and `sample/review`
  (documents, shown as documents).

## The client portal's moves (Dec 23, 2026)

`SamLive.play(el, name)`, or `data-move`. Each is one clear action, then calm. Meant for the moment it names, once, on a Sam about 90 px
or wider: smaller than that the props are too small to read. They run past the 1.6 s rule because there the move is the point.

| Move | When | What he does | Clock |
| --- | --- | --- | --- |
| `yes` | the client said Yes to a job | pumps his fist twice, glad | 1.9 s |
| `drop` | the client passed on a job | holds the posting over a small red bin and lets it go, calm, then smiles | 2.4 s |
| `approve` | a document was approved | stamps the page on his clipboard and holds up the green check | 2.4 s |
| `tie` | an interview is coming | straightens his bow tie, then offers a handshake | 2.7 s |
| `relax` | all caught up | a deep breath, hand on his hip, a content smile | 2.7 s |

The bin, the posting and the stamp's mark show only during their move, inside his own box (the bin stands at the lower left of it).

## Left in place on purpose

`img/sam/sam-*.svg` (six flat stills): no page uses them now. Pages saved on people's devices may ask for them during the release,
and `flat/test` checks the apps' source against them. Remove them together with `flat/`.

## Where he differs from the flat Sam

He has fingers. He always holds the clipboard. The "check" pose reads the clipboard; the flat one used binoculars.

Checks: `_tools/site-tests/test_sam_live.py` (behavior), `test_sam_placements.py` (pages), `test_portal_sam.py` (portal).
