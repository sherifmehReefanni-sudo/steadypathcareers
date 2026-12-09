# Sam live: how the app uses the same rig

One Sam for the site and the app. The drawing, the joints and the moves all come from this folder; the app reads them and
does not keep its own copy of the timings. Nothing in the app repo was changed in this round.

## The source

| File | What it is |
| --- | --- |
| `_tools/sam/sam_rig_source.js` | The one source: the approved generator (Nov 15, 2026) with a `rig: true` option. With rig off it draws byte for byte what the approved generator draws (`node _tools/sam/test/test_same_look.js`). |
| `_tools/sam/moves.js` | Every move: duration, which groups move, keyframes. The one place timings live. |
| `_tools/sam/build.js` | Writes everything below. Run `node _tools/sam/build.js` after changing either file above. |
| `img/sam/live/sam-<pose>.svg` | The seven poses, rigged: wave, point, cheer, hold, think, check, rest, plus `sam-hold-5.svg` (5-row checklist, pending owner approval). viewBox `0 0 320 470` for all. Decorative by default (`aria-hidden`). |
| `img/sam/live/sam-rig.json` | Group names, pivots per pose, moves, blink timing and easing. This is what the app reads. |
| `_tools/sam/test/fixtures/` | The approved generator, runner and rest still, frozen as the test oracle (not a source). Never edit. |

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

## The moves

From `sam-rig.json` `moves` (also in `moves.js`). Each move: `dur` in ms, `for` (the pose it was made for; any pose can run
it) and `tracks`: group key to keyframes `[t, { r, x, y, sx, sy, d, o }]`, with `t` from 0 to 1 of `dur`, `r` in degrees
clockwise, `x` and `y` in art units, `sx` and `sy` scales, `d` stroke-dashoffset of a pathLength-1 path, `o` opacity. A
missing field is the still value. Every move starts and ends on the still pose. Easing between keyframes: `ease`
(`cubic-bezier(.45,0,.25,1)`; ticks are linear).

| Move | ms | Made for | What moves |
| --- | --- | --- | --- |
| wave | 1300 | wave | forearm rocks about the elbow, small upper arm lift, slight head tilt |
| blink | 400 | any | eyelids close and open once |
| tilt | 900 | any | head tilts 4 degrees and back |
| point | 1000 | point | right arm lifts and straightens toward the right, head turns toward it |
| point-left | 1300 | point | left arm rises to point left, head turns toward it |
| cheer | 1200 | cheer | two small hops (shadow narrows), both arms pump |
| tick | 1200 | hold | tick 1 then tick 2 draw on (only as many as `data-ticks`), board lifts slightly |
| scout | 1600 | check | head, binoculars and right arm sweep left, then right, then back, about the neck |
| think | 1200 | think | two taps of the hand at the chin, brows up, head tilt |
| settle | 900 | rest | upper body sinks and lifts once, small nod |

After a move: `blinks.default` (1) blink, up to `blinks.max` (3), one per `blinks.cycle` (1800 ms), then still.
After `blink` and `settle` no blinks follow.

## In the app (Reanimated 4.7.1 and react-native-svg 15.16.0, both already installed)

1. A small build script in the app (the `sync-site.mjs` pattern) copies `sam-rig.json` and the seven
   `img/sam/live/sam-<pose>.svg` from this repo and slices each pose into layers along the groups above (one SvgXml per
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
- `data-blinks` (0 to 3, default 1). `data-ticks` is clamped to 0..the rows of that clipboard (2, or 5 with
  `data-rows="5"`).
- Cost: one Sam is 2.5 KB gzip (inline or one fetch); five different poses inline on one page 4.0 KB gzip together,
  fetched 12.0 KB. Before this round one Sam cost 4.6 KB (the still and the live file both downloaded).
- When the site uses these files, add them to `sw.js` with a new version and bump `?v=`.
- The owner's preview of every pose and move: open `_tools/sam/demo.html` in a browser (it is not served by the site).
