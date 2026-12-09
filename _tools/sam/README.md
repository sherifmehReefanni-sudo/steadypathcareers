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
| `demo_v1_moves.js` | The first build's moves, frozen, only for the before/after in `demo.html`. Delete both together. |
| `test/test_same_look.js` | `node _tools/sam/test/test_same_look.js`: rig off equals the approved generator; the shipped stills are the approved output; the built files are current. The site checks run it too (`_tools/site-tests/test_sam_live.py`), with the pixel comparisons at 1x, 2x and 3x. |
| `make_previews.py` | `previews/v2-<move>.gif` (30 fps) and the 5-row checklist images, in `previews/`. |
| `ART_LIMITS.md` | What this code-drawn rig can and cannot do, and a brief for a character animator. |
| `demo.html` | Every pose and move on one page. Open it from disk; the site does not serve `/_tools`. |
| `APP_PORT.md` | How the app reads the same rig. |

## Owner choices

- **Move length.** The site ships the default set, every move within 1.6 s (the owner's rule). An expressive set (the
  same acting at up to 2.4 s) is built only with `SAM_TIMING=expressive node _tools/sam/build.js` and is pending the
  owner's answer. `demo.html` shows both side by side.
- **Idle** (`data-idle="on"`) is **off by default** and is the owner's choice to turn on for a given place. When on, it
  starts when Sam appears, with no event, which departs from the rule that he is still while the person reads; it runs
  at most 30 s of on-screen time per appearance or move (paused, never restarted, while off screen), then he is still.

## Pending owner approval

- **5-row checklist**, pending owner approval (`img/sam/live/sam-hold-5.svg`, `data-pose="hold" data-rows="5"`): new art for intake progress.
  The same clipboard outline and proportions as the approved hold pose, five evenly spaced rows, ticks and lines at
  0.62 of the 2-row size. The approved 2-row hold pose is unchanged. Look at `previews/hold-rows5-320.png` and
  `previews/hold-rows5-104.png` (the approved 2-row board beside the new one). Not to be used on a page until the owner approves it.
