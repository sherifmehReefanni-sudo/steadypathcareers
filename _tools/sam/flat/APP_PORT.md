# Sam live: how the app uses the same rig

**Dec 22, 2026: the website now uses the 3D Sam (`../README.md`). The apps still draw this flat one, so its source stays here until they move too.**

Written for the time when the site and the app shared one flat Sam. The drawing, the joints and the moves all come from this folder; the app reads them and
does not keep its own copy of the timings. Nothing in the app repo was changed in this round.

## The source

| File | What it is |
| --- | --- |
| `_tools/sam/flat/sam_rig_source.js` | The one source: the approved generator (Nov 15, 2026) with a `rig: true` option. With rig off it draws byte for byte what the approved generator draws (`node _tools/sam/flat/test/test_same_look.js`). |
| `_tools/sam/flat/moves.js` | Every move: duration, which groups move, keyframes, expression tracks, the idle. The one place timings live. |
| `_tools/sam/flat/build.js` | Writes everything below. Run `node _tools/sam/flat/build.js` after changing either file above. |
| `_tools/sam/flat/live/sam-<pose>.svg` | The seven poses, rigged: wave, point, cheer, hold, think, check, rest, plus `sam-hold-5.svg` (5-row checklist, pending owner approval). viewBox `0 0 320 470` for all. Decorative by default (`aria-hidden`). |
| `_tools/sam/flat/live/sam-rig.json` | Group names, pivots per pose, moves, blink timing and easing. This is what the app reads. |
| `_tools/sam/flat/test/fixtures/` | The approved generator, runner and rest still, frozen as the test oracle (not a source). Never edit. |

At rest, each rigged pose renders like the approved still (headless Chrome): at 2x 0.12 to 0.19% of pixels differ, at
3x 0.06 to 0.11%, at 1x 0.24 to 0.52% (0.65% for a freshly inserted SVG); all anti-aliasing along the sleeve edges and
the hidden elbow discs (`_tools/site-tests/test_sam_live.py`).

## The groups

Class names, no ids (several Sams can share a screen). Sides are the viewer's: `armL` is on the viewer's left. Each group
has its pivot as `style="transform-origin:Xpx Ypx"` (art units), in its own untransformed space. That is the CSS
property, supported for SVG wherever CSS transforms are; the newer SVG2 `transform-origin` attribute was not used
because its Safari and Firefox support could not be checked offline.

```
s-shadow                       ground shadow
s-fig                          everything except the shadow (the hop)
  s-legL, s-legR               hip pivots 138 330 and 182 330
  s-shoeL, s-shoeR             134 452 and 186 452
  s-upper                      everything above the legs (the settle), pivot 160 330
    s-armL > s-foreL > s-handL     shoulder 128 190 > elbow (per pose) > wrist (per pose)
    s-torso                    blazer, shirt, lapels, buttons, pocket square
    s-neck, s-bow              160 190
    s-head                     160 190 (neck); inside the approved scale(1.3) about 160 166:
      s-ears, s-face, s-hair, s-eyes (> s-eyeL, s-eyeR), s-lids, s-brows, s-beard, s-nose, s-mouth, s-glasses
    s-bino                     binoculars, check pose only, pivot 160 190 (turns with the head in the scout)
    s-armR > s-foreR > s-handR     shoulder 192 190 > elbow > wrist; the watch and the clipboard ride in s-foreR
      s-clip > s-ticks > s-tick1, s-tick2 (to s-tick5 in hold-5)    hold pose only; ticks are paths with pathLength 1
```

- The left arm is drawn before the torso in every pose except rest, where it is drawn over it (after the head). Keep
  that order: the order is part of the look.
- `s-lids` (eyelids) are collapsed at rest with `transform="scale(1 0)"` about their top edge; a blink scales them to 1
  and back. The rest pose has no lids (his eyes are closed).
- The elbow: each sleeve is one quadratic curve in the approved drawing. The rig splits it exactly in two at its middle,
  so the elbow pivot is the curve's midpoint. A turn of the forearm of up to about 20 degrees looks clean; past that a
  small crease shows on the inside of the bend.

Exact pivots for every pose are in `sam-rig.json`: `poses.<pose>.pivots` in each group's own space (what the SVG
uses), and `poses.<pose>.pivotsFigure` in the figure's 320 x 470 space. They differ only for the head parts listed in
`inHead` (ears, face, hair, eyes, eyeL, eyeR, lids, brows, beard, nose, mouth, glasses), which sit inside the head's
`scale(1.3)` about 160 166: figure = 160 + (x - 160) x 1.3, 166 + (y - 166) x 1.3. Use `pivotsFigure` to place layers.

## The moves (v3)

From `sam-rig.json` `moves` (also in `moves.js`). Each move: `dur` in ms, `for` (the pose it was made for; any pose can run
it) and `tracks`: group key to keyframes `[ms, { r, x, y, sx, sy, d, o }]`, from 0 to `dur`, both ends the still pose.
`r` degrees clockwise about the group's pivot, `x` and `y` in the group's own units (head parts: inside the head's
1.3 scale), `sx` and `sy` scales, `d` stroke-dashoffset of a pathLength-1 path, `o` opacity. A missing field is the still
value. Easing between keyframes: `ease` (`cubic-bezier(.45,0,.25,1)`; ticks are linear; mouth tracks are hard cuts:
hold each value until the next key, so exactly one mouth shows at any moment).

Timing, one source: each move in `moves` is stored once, at **short** timing (`dur`, at most 1.6 s, the default
everywhere), with `focusDur`, its full length (up to 2.4 s). The app picks per placement, as the site does with
`data-timing="focus"`: short beside any text someone reads; focus only where Sam is the focus of the moment (a welcome,
a finished step, a cheer). For focus, multiply every key time by `focusDur / dur`; the keyframes are otherwise the same.
There is no second list of moves to pick up by mistake.

| Move | ms (short / focus) | Made for | Body | Face |
| --- | --- | --- | --- | --- |
| wave | 1600 / 2000 | wave | knees give, arm draws in then rises with the shoulder, forearm rocks outward with the hand trailing, lean in, head tilts away | eyes lead toward the hand, brows lift, smile grows, a blink at the top |
| blink | 400 / 400 | any | none | one blink |
| tilt | 1400 / 1400 | any | counter-tilt, then a 5 degree tilt with overshoot; hair and bow tie lag | eyes lead, one brow up, a blink on the turn |
| point | 1600 / 1700 | point | knees give, arm draws back then extends past the mark and settles, hand trails, lean toward it, a nod at the end | eyes find the target first, one brow up, smile, a blink |
| point-left | 1600 / 1900 | point | the same with the other arm, to the viewer's left | the same, mirrored |
| cheer | 1600 / 2200 | cheer | crouch, jump (shadow narrows), arms pump, landing gives at the knees, a second smaller hop | small "o" in the crouch, big open smile, happy squint and raised brows at the peak, settling through a soft smile, a blink |
| tick | 1600 / 2200 | hold | looks down at the board, board lifts, ticks draw one by one (up to data-ticks) with a small nod | eyes lead down, half-closed lids, satisfied smile, eyes return last |
| scout | 1600 / 2400 | check | head, binoculars and arm sweep left then right about the neck (the forearm and hand counter so the hand stays under the binoculars), a stop, a little bounce at "found it" | brows knit while searching, then brows up, a blink, a smile |
| think | 1600 / 2400 | think | head tilt, two taps at the chin, then a small nod | eyes up and aside, mouth flat to one side, one brow up and one knit, a slow blink |
| settle | 1600 / 1600 | rest | a breath out and in, shoulders drop and lift, a small nod | soft smile (his eyes are closed in this pose) |

### Expression tracks

Face states are drawn in the rig and invisible at rest, so the still never changes:

| Group | State | At rest | How a move uses it |
| --- | --- | --- | --- |
| `m0` | the approved mouth of the pose | opacity 1 | hidden (hard cut) while another mouth shows |
| `mSmile` | soft smile | opacity 0 | hard cut in and out, timed on a moment of motion |
| `mBig` | big open smile | opacity 0 | hard cut |
| `mO` | small "o" | opacity 0 | hard cut |
| `mSide` | thoughtful, flat to one side | opacity 0 | hard cut |
| `lids` | upper lids | `scale(1 0)` | `sy` 0.32 half-lid, 1 closed (blinks: 70 ms close, 110 ms open) |
| `squint` | lower lids (happy squint) | `scale(1 0)` | `sy` 1 at the cheer's peak |
| `browL`, `browR` | each brow | still | `y` raises or lowers, `r` tilts (one raised, knit) |
| `eyes` | both eyes | still | `x`, `y` shift up to 1.8 units: the eyes lead and return last |

In the app, a mouth state is its own layer shown or hidden at the `o` keys (no fade, never two at once); lids and squint are layers scaled in
y about their pivot (`pivotsFigure`).

### After a move, and the optional idle

- After a move: `blinks.default` (1) blink, up to `blinks.max` (3), one per `blinks.cycle` (1800 ms), then still.
- Idle (`idle` in the JSON; off unless `data-idle="on"`): a breath (upper body up 1.2, arms 0.4, on a 5000 ms cycle, 6
  times) and blinks at 3.4, 9.1, 13.2, 19.8, 24.1 and 28.6 s. At most 30 s of on-screen time per appearance or move: it
  pauses while off screen or hidden and resumes where it was (never restarts on re-entry), then he is still until the
  next move. Off by default, an owner choice: when on, it starts when he appears with no event, which departs from
  "still while reading". Only for calm places (home hero, a wait screen), never beside a form or a decision. In the
  app, run it only while the screen is focused and the app is active, and stop it on the next gesture.

## In the app (Reanimated 4.7.1 and react-native-svg 15.16.0, both already installed)

1. A small build script in the app (the `sync-site.mjs` pattern) copies `sam-rig.json` and the seven
   `_tools/sam/flat/live/sam-<pose>.svg` from this repo and slices each pose into layers along the groups above (one SvgXml per
   moving group, each keeping the full `0 0 320 470` viewBox so layers stack with no offsets). The drawing order inside
   the SVG is the layer order.
2. `Sam` gets a `gesture` prop (extend the existing component; do not add a second one). Each moving layer sits in an
   `Animated.View` filling the box; nesting follows the groups (armR holds foreR holds handR), so the parent's turn
   carries the child. A turn about a pivot `(px, py)` at a scale of `k = height / 470` px per art unit is
   `translateX(px*k - w/2), translateY(py*k - h/2), rotate(r), translateX(-(px*k - w/2)), translateY(-(py*k - h/2))`
   (the view's own origin is its centre).
3. Each track becomes `withSequence` of `withTiming` steps between the keyframes, `Easing.bezier(.45, 0, .25, 1)`,
   `reduceMotion: ReduceMotion.System`. No `withRepeat(..., -1)`. Blinks: `withRepeat` with the finite count.
4. Same rules as the site: still when `useReducedMotion()` is on, when the screen is not focused (`useIsFocused`), or
   when `AppState` is not `active`; `cancelAnimation` returns every value to 0 (the still pose). With no gesture, render
   today's single `SvgXml` of the approved still.
5. The app's own stills (`samXml.ts`) carry a content-credentials block and are pinned by hash in `__tests__/sam.test.tsx`;
   keep them as the still and use the rigged layers only while a gesture runs, or update the pinned hashes with the
   owner's OK. The app has no point pose today; the rig has all seven.

## The site (for the next round)

Hero or any page built at publish time: put the rigged SVG inside the span (no download, works without JavaScript):

```html
<span class="sam-live" data-pose="wave" data-move="wave" style="width:150px"><svg class="sam-rig" ...>...</svg></span>
```

A screen built by script (portal, intake): one download per pose, the still only for visitors without JavaScript:

```html
<span class="sam-live" data-pose="hold" data-ticks="1" style="width:64px">
  <noscript><img src="/img/sam/sam-hold.svg" alt="" width="64" height="94"></noscript></span>
```
then `SamLive.scan(screenElement)` once after building the screen (cheap and safe to repeat; no MutationObserver).

- Load `/assets/sam-live.css` and `/assets/sam-live.js` (defer). The span holds Sam's 320 x 470 shape while empty, so
  nothing moves when the SVG arrives. A span holding a sized still `<img>` also works: the SVG takes over its class,
  style, width and height (no layout shift).
- Decorative by default (hidden from screen readers, not focusable). `data-label="..."` makes him an image with that name.
- `data-move` plays once when he is at least half in view. `SamLive.play(el, 'cheer')` plays a move when something
  real happens: it upgrades the span first if needed, waits while he is off screen or the tab is hidden, and returns
  false for an unknown move. `SamLive.stop(el)` returns him to the still pose.
- `data-blinks` (0 to 3, default 1). `data-idle="on"`: the optional idle (see above). `data-ticks` is clamped to 0..the rows of that clipboard (2, or 5 with
  `data-rows="5"`).
- Place Sam only where a still Sam already stands: wrap the img in `<span class="sam-live sam-c" data-pose data-move
  data-once>` (see `sam-live.src.js`). `data-timing="focus"` only where Sam is the focus of the moment.
- Cost, gzip, per live SVG (inline or one fetch): rest 2,358 B, cheer 2,551, wave 2,582, point 2,574, think 2,596,
  check 2,679, hold 2,740, hold-5 2,789 (hold-5 is pending owner approval: not on any page). Five different poses
  inline on one page: 4,226 B together; fetched: 13,043 B. Shared CSS and script, both timings: 6,131 B (limit 6,144 B). Before the
  review round one Sam cost 4.6 KB (the still and the live file both downloaded).
- When the site uses these files, add them to `sw.js` with a new version and bump `?v=`.
