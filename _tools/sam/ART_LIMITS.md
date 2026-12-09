# What a code-drawn Sam can and cannot do

An honest note for the owner (Dec 9, 2026), after the acting pass.

## What this rig does well

- **One approved look, everywhere.** Every pose comes from one generator. The animated Sam at rest is the approved still,
  checked pixel by pixel. Nothing drifts off-model, because nothing is redrawn by hand.
- **Small, fast and safe.** About 6 KB of CSS and script for the whole library, and 2.5 KB per Sam. It runs only while
  he is in view, never in a hidden tab, and never for people who turn motion off.
- **Clear, short acting, within the 1.6 s rule.** Gestures with a wind-up, overshoot and settle, a hand that trails the arm, eyes that look
  first, a body that leans and gives at the knees. Brows, lids, a happy squint and five mouths that change with the
  gesture. That is enough for a guide who waves, points, cheers, checks things off and thinks.

## What it cannot do (and why)

- **He only faces front.** Each part is a flat shape seen from the front. He can tilt and lean a few degrees but cannot
  turn his head or body: there is no side or three-quarter drawing to turn into.
- **Hands are circles.** No fingers, so no real point, thumbs-up, open palm or grip. A "point" is the whole arm.
- **Faces change by swapping.** Mouths switch with a hard cut (timed on a moment of motion) rather than morphing; a
  fade would show two mouths at once. A drawn animator would shape the in-between mouths, so speech-like or subtle
  expressions are out of reach here.
- **Limbs bend at fixed joints.** Sleeves are stiff tubes with one elbow; there is no cloth, squash or stretch. Bends past
  about 25 degrees at the elbow stay clean (the outline sits under the upper sleeve), but large poses look rigid.
- **No walking, sitting or props changing hands.** Legs only give at the knees. He cannot walk across a screen, sit down,
  pick something up or swap the clipboard for something else.
- **Timing is hand-entered numbers.** Every keyframe was typed. It reads as natural at these short lengths, but nobody
  drew the frames, and long or complex acting would show that.

## What a commissioned 2D character animator would add

A Rive or After Effects (Lottie) rig built by a character animator from the approved model sheet would add:

- turnarounds (front, three-quarter, side, back) so he can turn and look around;
- a hand set (open, point, thumbs-up, wave, grip, relaxed) swapped or deformed per gesture;
- full facial controls: mouth shapes with drawn in-betweens, eye and brow shapes, eye direction, blinks, emotions;
- bone or mesh deformation (bending sleeves, cloth, squash and stretch) instead of rigid parts;
- a walk cycle, a sit, a look-around, small idles, and reactions drawn frame by frame where it matters;
- in Rive, a state machine: the site or app sets "happy", "pointing", "thinking" and Rive blends between them.

Cost of that route: a player runtime on every page (Rive's web runtime or a Lottie player is far larger than this
6 KB), a new source of truth outside this repo, and the art must still be checked against the approved look.

## A brief the owner could hand to an animator

> **Character:** Sam, Steady Path's guide. Keep the approved look exactly: swept-back dark hair with two points, small
> round eyes, glasses, trimmed beard joined to the mustache, short navy blazer (#2E4C78), gold bow tie and pocket square,
> white cuffs, plain black watch on the bare left wrist, brown trousers (#6E4D35), blue, gold and white high-tops, skin
> #D6A27F. Flat shapes, 2 to 3 unit outlines, no gradients. Reference: `img/sam/sam-*.svg` and `_tools/sam/README.md`.
>
> **Deliver:** a Rive file (preferred) or After Effects project with Lottie export: a model sheet (front, three-quarter,
> side), a hand set (6 shapes), mouth set (8 shapes plus in-betweens), eye and brow controls, and these clips: wave,
> point (left and right), cheer, check a list item, scan with binoculars, think, blink, a 3-second calm idle, a short walk.
> A state machine with inputs for each clip and an emotion input (neutral, happy, curious, thinking, proud).
>
> **Rules:** every clip starts and ends on the approved still pose; nothing loops forever; a reduced-motion still for
> each state; total runtime file under 150 KB. He never holds money, an offer letter or a contract, never talks, and
> never looks worried about a client's bad news.
>
> **Hand over:** source files, exported files, and the right for Steady Path to edit and use them everywhere.
