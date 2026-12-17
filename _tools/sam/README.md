# Sam: source, rig and moves

**One source going forward: `sam_rig_source.js`.** It draws every pose. With `rig: true` it adds named groups with
pivots, the elbows, eyelids and the separate clipboard ticks; with rig off it draws byte for byte what the approved
generator (Nov 15, 2026) draws. Make every change to Sam here.

`test/fixtures/` holds the approved generator, its runner and the approved rest still, frozen. They are the test oracle
only, never a second source: do not edit them and do not draw from them.

| File | What it is |
| --- | --- |
| `sam_rig_source.js` | The generator (the one source). |
| `moves.js` | Every move: length, groups, keyframes, expression tracks, the optional idle. The one place timings live. |
| `sam-live.src.js` | The page script, with its comments. The build writes it to `assets/sam-live.js` without comments. |
| `build.js` | `node _tools/sam/build.js` writes `img/sam/live/*`, `assets/sam-live.css`, `assets/sam-live.js` and `demo.html`. |
| `demo_v1_moves.js` | The first build's moves, frozen, only for the first-build column in `demo.html`. Delete both together. |
| `test/test_same_look.js` | `node _tools/sam/test/test_same_look.js`: rig off equals the approved generator; the shipped stills are the approved output; the built files are current. The site checks run it too (`_tools/site-tests/test_sam_live.py`), with the pixel comparisons at 1x, 2x and 3x. |
| `make_previews.py` | `previews/v3-short-<move>.gif` and `v3-focus-<move>.gif` (30 fps), and the 5-row checklist images. |
| `ART_LIMITS.md` | What this code-drawn rig can and cannot do, and a brief for a character animator. |
| `demo.html` | Every pose and move on one page. Open it from disk; the site does not serve `/_tools`. |
| `APP_PORT.md` | How the app reads the same rig. |

## Timing: short and focus (owner decision, Dec 9, 2026)

- **Short** (the default): every move within 1.6 s. Use it for any Sam beside text someone is reading.
- **Focus** (`data-timing="focus"`): the same move at its full length, up to 2.4 s. Only where Sam is the focus of the
  moment: a welcome, a finished step, a cheer.
- **Rule: a focus Sam is never placed inside or beside a paragraph of body text.** `_tools/site-tests/test_sam_placements.py`
  fails if a focus Sam's step, card or section holds a text block longer than 120 characters, and if any script builds
  a focus Sam.
- Both timings ship in one CSS file. Each move is written once at its full length; short timing plays the same
  keyframes faster.

## On the site now

All of these replace a still Sam that was already there, wrapped in `<span class="sam-live sam-c" ...>` so the page's
sizing of the image applies unchanged:

| Where | Pose | Move | Timing |
| --- | --- | --- | --- |
| Home, "How it works" (#how), four steps (`index.html`) | think, check, point, hold | tick | short |
| Home, closing "Ready when you are." (`index.html`) | cheer | wave | focus |
| Portal (r20, Dec 17, 2026): one Sam per view, in the header's art slot, plus sign-in, opening, error, the done deck and below the interview prep details (`assets/portal-app.js` `SP_SAM`, `spSamHtml`) | per view, as the app's `samPlaces.ts` | per view (the app's read is tick, nod is tilt); a cheer on a win | short |

The home page Sams play once per page view (`data-once`); a portal Sam plays each time his view comes to the front, never on a redraw. Each is decorative, and is the exact old still image without JavaScript or
under reduced motion. No Sam on Privacy, Terms, pricing or any sample or review page. The intake has no still Sam, so
none was added there.

## Owner choices

- **Idle** (`data-idle="on"`) is **off by default** and is the owner's choice to turn on for a given place. When on, it
  starts when Sam appears, with no event, which departs from the rule that he is still while the person reads; it runs
  at most 30 s of on-screen time per appearance or move (paused, never restarted, while off screen), then he is still.

## Pending owner approval

- **5-row checklist**, pending owner approval (`img/sam/live/sam-hold-5.svg`, `data-pose="hold" data-rows="5"`): new art for intake progress.
  The same clipboard outline and proportions as the approved hold pose, five evenly spaced rows, ticks and lines at
  0.62 of the 2-row size. The approved 2-row hold pose is unchanged. Look at `previews/hold-rows5-320.png` and
  `previews/hold-rows5-104.png` (the approved 2-row board beside the new one). Not to be used on a page until the owner approves it.
