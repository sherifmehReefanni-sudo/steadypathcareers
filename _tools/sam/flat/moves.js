/* Sam's moves (v3, Dec 9, 2026): the one place their timing, size and expression live. build.js turns this into
   assets/sam-live.css (site) and _tools/sam/flat/live/sam-rig.json (app), so a wave is the same wave everywhere.

   Motion rule (owner decision, DECISIONS_2026-12-09 item 4): Sam moves when something happens or when he gives a
   direction; he is still while the person reads, types or decides. Each move lasts at most 1.6 s, then at most 3 blinks
   (one by default), then he is still. Never an endless loop.

   TWO TIMINGS PER MOVE (owner decision, Dec 9, 2026, after seeing both): each move is written once, at its full length
   (focusDur, up to 2.4 s). Each Sam on a page picks one:
   - short, the default: every move within 1.6 s, for any Sam beside text someone is reading. A move written longer is
     played faster: every key time is scaled by the same factor, so the keyframes are the same and only the length differs.
   - focus (data-timing="focus"): the full length, only where Sam is the focus of the moment (a welcome, a finished step,
     a cheer), never inside or beside a paragraph of body text.
   The optional idle (data-idle="on") is off by default and stops itself.

   Acting (the owner asked for more life): the whole body takes part. Each gesture has an anticipation (a small opposite
   move, 80 to 200 ms), the main action, an overshoot and settle, and follow-through: the hand lags the forearm and the
   forearm the upper arm by about 60 ms, the hair and bow tie lag the head. The eyes lead (they move 100 to 150 ms before
   the head and return last). The torso leans toward the gesture and the knees give a little (the upper body dips while
   the legs shorten from the hips, feet planted). The face acts with the body: brows, mouth (cross-fades between drawn
   shapes switched with a hard cut, never two at once, at moments hidden by motion), lids (half, closed, blinks at
   natural points) and the happy squint (lower lids rise).

   Tracks are written in milliseconds: group -> [[ms, { r, x, y, sx, sy, d, o }], ...], first at 0 and last at dur, both
   the still pose. r: degrees clockwise about the group's pivot; x, y: art units in the group's own space (head parts
   are inside the head's 1.3 scale); sx, sy: scale; d: stroke-dashoffset of a pathLength-1 path; o: opacity. A missing
   field is the still value (opacity: 1, or 0 for the extra mouths). Sides are the viewer's. */
const NECK = [160, 190];
const SHOULDER_R = [192, 190];
const MAX_MOVE_MS = 1600; /* short timing: the owner's rule */
const FOCUS_MAX_MS = 2400; /* focus timing (data-timing="focus") */

/* turn a group about another point than its own pivot: the same turn about its pivot plus an offset */
function about(pivot, centre, r, extra = {}) {
  const a = (r * Math.PI) / 180, vx = pivot[0] - centre[0], vy = pivot[1] - centre[1];
  return Object.assign({ r, x: +(vx * Math.cos(a) - vy * Math.sin(a) - vx).toFixed(2), y: +(vx * Math.sin(a) + vy * Math.cos(a) - vy).toFixed(2) }, extra);
}
/* mouth changes: seq [[ms, state], ...] from the approved mouth (m0) and back to it. Each change is a hard cut (the
   build gives mouth tracks step-end timing), so exactly one mouth shows at every moment: no overlap, no grey half-mouth */
function mouth(seq, dur) {
  const tr = {}, states = new Set(['m0', ...seq.map((s) => s[1])]);
  for (const S of states) {
    const pts = [[0, { o: S === 'm0' ? 1 : 0 }]];
    for (const [t, st] of seq) pts.push([t, { o: st === S ? 1 : 0 }]);
    pts.push([dur, { o: S === 'm0' ? 1 : 0 }]);
    tr[S] = pts;
  }
  return tr;
}
/* lids: blinks (close 70 ms, open 110 ms, as in the Nov 15 animation layer) and held states, in time order.
   items: ms (a blink) or [ms, sy, holdUntil, back] for a half or slow close */
function lids(dur, ...items) {
  const p = [[0, { sy: 0 }]];
  for (const it of items) {
    if (typeof it === 'number') p.push([it, { sy: 0 }], [it + 70, { sy: 1 }], [it + 180, { sy: 0 }]);
    else { const [a, sy, hold, back] = it; p.push([a, { sy: 0 }], [a + 150, { sy }], [hold, { sy }], [hold + back, { sy: 0 }]); }
  }
  p.push([dur, { sy: 0 }]);
  return p;
}
/* knees give: the upper body dips by y while the legs shorten from the hips (feet stay planted) */
function knees(pts) {
  const leg = pts.map(([t, v]) => [t, v.y ? { y: v.y, sy: +(1 - v.y / 102).toFixed(4) } : {}]);
  return { legL: leg, legR: leg };
}
function move(dur, forPose, tracks) {
  for (const [g, tr] of Object.entries(tracks)) {
    if (tr[0][0] !== 0 || tr[tr.length - 1][0] !== dur) throw new Error(`moves.js: ${g} must run from 0 to ${dur} ms`);
  }
  return { dur, for: forPose, tracks };
}
/* ticks k = 1..5 draw on one after another inside the tick move (2.2 s): tick k starts at 0.6 s + 0.3 s per earlier
   tick and draws in 0.22 s; ticks beyond data-ticks are hidden, so a 2-row board draws 2 and a 5-row board up to 5 */
function TICKS(n) {
  const t = {};
  for (let k = 1; k <= n; k++) {
    const a = 600 + (k - 1) * 300;
    t['tick' + k] = [[0, { d: 1, o: 0 }], [a, { d: 1, o: 0 }], [a + 10, { d: 1 }], [a + 230, { d: 0 }], [2200, { d: 0 }]];
  }
  return t;
}

const WRITTEN = {
  /* a friendly wave: dips, the arm rises with the shoulder, the forearm rocks with the hand trailing, he leans in,
     brows lift, the smile grows, a blink at the top of the wave */
  wave: move(2000, 'wave', Object.assign({
    eyes: [[0, {}], [110, { x: 1.2, y: -0.5 }], [1720, { x: 1.2, y: -0.5 }], [1960, {}], [2000, {}]],
    head: [[0, {}], [120, { r: 1 }], [400, { r: -3.2 }], [560, { r: -2.6 }], [1560, { r: -2.6 }], [1840, { r: 0.5 }], [2000, {}]],
    hair: [[0, {}], [440, { r: 1.6 }], [660, { r: -0.7 }], [860, {}], [1880, { r: -0.9 }], [2000, {}]],
    bow: [[0, {}], [470, { r: 2.2 }], [720, { r: -1 }], [920, {}], [1900, { r: -0.8 }], [2000, {}]],
    upper: [[0, {}], [130, { y: 2.6 }], [380, { y: -0.8, r: 1.7 }], [580, { r: 1.4 }], [1600, { r: 1.4 }], [1860, { r: -0.3, y: 0.6 }], [2000, {}]],
    armL: [[0, {}], [420, { r: -2 }], [1700, { r: -1.5 }], [2000, {}]],
    armR: [[0, {}], [140, { r: -2.5, y: 1 }], [430, { r: 5, y: -2.4 }], [580, { r: 3.6, y: -2 }], [1520, { r: 3.4, y: -2 }], [1820, { r: -0.8 }], [2000, {}]],
    foreR: [[0, {}], [200, { r: -5 }], [490, { r: 24 }], [770, { r: -4 }], [1050, { r: 20 }], [1310, { r: -3 }], [1570, { r: 9 }], [1870, { r: -1 }], [2000, {}]],
    handR: [[0, {}], [260, { r: -4 }], [550, { r: 10 }], [830, { r: -6 }], [1110, { r: 9 }], [1370, { r: -4 }], [1630, { r: 3 }], [2000, {}]],
    browL: [[0, {}], [210, { y: -2.6 }], [1660, { y: -2.6 }], [1900, {}], [2000, {}]],
    browR: [[0, {}], [250, { y: -3, r: -3 }], [1700, { y: -3, r: -3 }], [1940, {}], [2000, {}]],
    lids: lids(2000, 770),
  }, knees([[0, {}], [130, { y: 2.6 }], [380, { y: -0.8 }], [580, {}], [1860, { y: 0.6 }], [2000, {}]]),
  mouth([[230, 'mSmile'], [1690, 'm0']], 2000))),

  /* one blink */
  blink: move(400, 'any', { lids: lids(400, 120) }),

  /* curious: the eyes go first, a small counter-tilt, then the head tilts with an overshoot, one brow up, a blink on the turn */
  tilt: move(1400, 'any', {
    eyes: [[0, {}], [100, { x: -1.2, y: -0.4 }], [1180, { x: -1.2, y: -0.4 }], [1380, {}], [1400, {}]],
    head: [[0, {}], [130, { r: 1 }], [470, { r: -5.6 }], [620, { r: -5 }], [1060, { r: -5 }], [1300, { r: 0.5 }], [1400, {}]],
    hair: [[0, {}], [520, { r: 1.6 }], [760, { r: -0.6 }], [960, {}], [1360, { r: -0.6 }], [1400, {}]],
    bow: [[0, {}], [540, { r: 1.8 }], [800, { r: -0.6 }], [1000, {}], [1400, {}]],
    upper: [[0, {}], [500, { r: -1 }], [1100, { r: -1 }], [1400, {}]],
    browR: [[0, {}], [330, { y: -3.4, r: -5 }], [1080, { y: -3.4, r: -5 }], [1320, {}], [1400, {}]],
    lids: lids(1400, 150),
  }),

  /* a direction: the eyes find the target first, the head follows, the arm draws back and then extends past the mark and
     settles, the hand trails; one brow up, a smile, a small nod at the end */
  point: move(1700, 'point', Object.assign({
    eyes: [[0, {}], [110, { x: 1.6 }], [1520, { x: 1.6 }], [1690, {}], [1700, {}]],
    head: [[0, {}], [260, { r: 3.4 }], [400, { r: 3 }], [1120, { r: 3 }], [1260, { r: 3, y: 2 }], [1400, { r: 2.4 }], [1650, {}], [1700, {}]],
    hair: [[0, {}], [320, { r: -1.4 }], [520, { r: 0.6 }], [700, {}], [1320, { r: -0.8 }], [1500, {}], [1700, {}]],
    bow: [[0, {}], [340, { r: -1.6 }], [560, { r: 0.6 }], [740, {}], [1700, {}]],
    upper: [[0, {}], [200, { y: 1.6, r: -0.6 }], [560, { r: 1.8 }], [700, { r: 1.5 }], [1350, { r: 1.5 }], [1650, {}], [1700, {}]],
    armR: [[0, {}], [220, { r: 7 }], [530, { r: -8, y: -1.6 }], [620, { r: -8.8, y: -1.6 }], [780, { r: -7.2, y: -1.2 }], [1300, { r: -7.2, y: -1.2 }], [1620, {}], [1700, {}]],
    foreR: [[0, {}], [280, { r: -9 }], [590, { r: 14 }], [680, { r: 16 }], [840, { r: 13 }], [1330, { r: 13 }], [1660, {}], [1700, {}]],
    handR: [[0, {}], [340, { r: -5 }], [650, { r: 6 }], [900, { r: 4 }], [1360, { r: 4 }], [1700, {}]],
    browR: [[0, {}], [300, { y: -3.6, r: -4 }], [1250, { y: -3.6, r: -4 }], [1500, {}], [1700, {}]],
    browL: [[0, {}], [340, { y: -1 }], [1280, { y: -1 }], [1520, {}], [1700, {}]],
    lids: lids(1700, 190),
  }, knees([[0, {}], [200, { y: 1.6 }], [560, {}], [1700, {}]]), mouth([[320, 'mSmile'], [1450, 'm0']], 1700))),

  /* the same toward the viewer's left, with the other arm */
  'point-left': move(1900, 'point', Object.assign({
    eyes: [[0, {}], [110, { x: -1.6 }], [1700, { x: -1.6 }], [1880, {}], [1900, {}]],
    head: [[0, {}], [270, { r: -3.6 }], [420, { r: -3 }], [1300, { r: -3 }], [1440, { r: -3, y: 2 }], [1580, { r: -2.4 }], [1850, {}], [1900, {}]],
    hair: [[0, {}], [330, { r: 1.4 }], [540, { r: -0.6 }], [720, {}], [1900, {}]],
    bow: [[0, {}], [350, { r: 1.6 }], [580, { r: -0.6 }], [760, {}], [1900, {}]],
    upper: [[0, {}], [200, { y: 1.6, r: 0.6 }], [600, { r: -1.8 }], [740, { r: -1.5 }], [1500, { r: -1.5 }], [1850, {}], [1900, {}]],
    armL: [[0, {}], [220, { r: -6 }], [660, { r: 75, y: -1.6 }], [800, { r: 70, y: -1.6 }], [1400, { r: 70, y: -1.6 }], [1820, {}], [1900, {}]],
    foreL: [[0, {}], [280, { r: -8 }], [720, { r: 21 }], [880, { r: 18 }], [1430, { r: 18 }], [1860, {}], [1900, {}]],
    handL: [[0, {}], [340, { r: -6 }], [780, { r: 8 }], [960, { r: 5 }], [1460, { r: 5 }], [1900, {}]],
    armR: [[0, {}], [600, { r: -1.5 }], [1500, { r: -1.5 }], [1900, {}]],
    browL: [[0, {}], [300, { y: -3.6, r: 4 }], [1400, { y: -3.6, r: 4 }], [1650, {}], [1900, {}]],
    browR: [[0, {}], [340, { y: -1 }], [1420, { y: -1 }], [1660, {}], [1900, {}]],
    lids: lids(1900, 190),
  }, knees([[0, {}], [200, { y: 1.6 }], [600, {}], [1900, {}]]), mouth([[320, 'mSmile'], [1620, 'm0']], 1900))),

  /* a win: a crouch with a small "o", a jump with the arms pumping and the big open smile, happy squint and raised brows
     at the peak, a landing that gives at the knees, a second smaller hop, then settling through a soft smile */
  cheer: move(2200, 'cheer', Object.assign({
    fig: [[0, {}], [200, {}], [470, { y: -11 }], [560, { y: -10 }], [720, {}], [1000, {}], [1150, { y: -5 }], [1300, {}], [2200, {}]],
    shadow: [[0, {}], [200, { sx: 1.03 }], [470, { sx: 0.86 }], [720, { sx: 1.04 }], [900, {}], [1150, { sx: 0.93 }], [1300, {}], [2200, {}]],
    upper: [[0, {}], [190, { y: 4 }], [430, { y: -1 }], [720, { y: 0.5 }], [800, { y: 3.2 }], [1000, {}], [1300, {}], [1380, { y: 1.6 }], [1520, {}], [2200, {}]],
    armL: [[0, {}], [190, { r: -9, y: 1 }], [460, { r: 9, y: -2 }], [600, { r: 7, y: -1.5 }], [800, { r: 2 }], [1150, { r: 7 }], [1380, { r: 3 }], [1900, {}], [2200, {}]],
    armR: [[0, {}], [210, { r: 9, y: 1 }], [480, { r: -9, y: -2 }], [620, { r: -7, y: -1.5 }], [820, { r: -2 }], [1170, { r: -7 }], [1400, { r: -3 }], [1940, {}], [2200, {}]],
    foreL: [[0, {}], [250, { r: 6 }], [530, { r: -7 }], [700, { r: -4 }], [900, {}], [1220, { r: -5 }], [1480, {}], [2200, {}]],
    foreR: [[0, {}], [270, { r: -6 }], [550, { r: 7 }], [720, { r: 4 }], [920, {}], [1240, { r: 5 }], [1500, {}], [2200, {}]],
    head: [[0, {}], [200, { y: 2 }], [480, { y: -1.5, r: -1 }], [760, { y: 1.5 }], [1000, {}], [1400, { r: 2 }], [1900, {}], [2200, {}]],
    hair: [[0, {}], [260, { y: -1 }], [540, { r: 1.8, y: 1 }], [820, { r: -1.4, y: -0.8 }], [1060, {}], [1240, { y: 0.6 }], [1460, {}], [2200, {}]],
    bow: [[0, {}], [280, { y: -1.2 }], [560, { r: 2.4, y: 1.2 }], [840, { r: -1.6, y: -0.6 }], [1080, {}], [2200, {}]],
    browL: [[0, {}], [160, { y: -1 }], [420, { y: -3.4 }], [1500, { y: -3.4 }], [1760, {}], [2200, {}]],
    browR: [[0, {}], [180, { y: -1 }], [440, { y: -3.4 }], [1520, { y: -3.4 }], [1790, {}], [2200, {}]],
    squint: [[0, { sy: 0 }], [380, { sy: 0 }], [520, { sy: 1 }], [1420, { sy: 1 }], [1640, { sy: 0 }], [2200, { sy: 0 }]],
    lids: lids(2200, 1720),
  }, knees([[0, {}], [190, { y: 4 }], [430, { y: -1 }], [720, { y: 0.5 }], [800, { y: 3.2 }], [1000, {}], [1380, { y: 1.6 }], [1520, {}], [2200, {}]]),
  mouth([[40, 'mO'], [330, 'mBig'], [1500, 'mSmile'], [1980, 'm0']], 2200))),

  /* progress: he looks down at the board (eyes first), ticks draw on one after another with a small nod and a satisfied
     half smile, then he looks back up (eyes last) */
  tick: move(2200, 'hold', Object.assign(TICKS(5), {
    eyes: [[0, {}], [120, { x: 1.4, y: 1.8 }], [1900, { x: 1.4, y: 1.8 }], [2140, {}], [2200, {}]],
    head: [[0, {}], [330, { r: 3.4, y: 1 }], [480, { r: 3, y: 1 }], [560, { r: 3, y: 2.6 }], [700, { r: 3, y: 1 }], [860, { r: 3, y: 2.6 }], [1000, { r: 3, y: 1 }], [1900, { r: 3, y: 1 }], [2120, {}], [2200, {}]],
    hair: [[0, {}], [400, { r: -1.2 }], [620, { r: 0.4 }], [2200, {}]],
    upper: [[0, {}], [380, { r: 1 }], [1950, { r: 1 }], [2200, {}]],
    armR: [[0, {}], [140, { r: 1.5 }], [380, { r: -2.4, y: -1 }], [1950, { r: -2, y: -1 }], [2200, {}]],
    foreR: [[0, {}], [200, { r: 1.5 }], [440, { r: -2 }], [1980, { r: -1.5 }], [2200, {}]],
    browL: [[0, {}], [300, { y: 1 }], [1800, { y: 1 }], [2050, {}], [2200, {}]],
    browR: [[0, {}], [320, { y: 0.6 }], [1820, { y: 0.6 }], [2070, {}], [2200, {}]],
    lids: lids(2200, [130, 0.32, 1880, 180]),
  }, mouth([[500, 'mSmile'], [1950, 'm0']], 2200))),

  /* searching: brows knit while the head, binoculars and arm sweep left then right about the neck; a stop, and on
     "found it" the brows go up, a blink, a smile */
  scout: move(2400, 'check', Object.assign({
    head: [[0, {}], [160, { r: 1.5 }], [720, { r: -5 }], [1360, { r: 5 }], [1480, { r: 4.4 }], [1560, { r: 4.8 }], [1950, { r: 4.6 }], [2360, {}], [2400, {}]],
    bino: [[0, {}], [160, { r: 1.5 }], [720, { r: -5 }], [1360, { r: 5 }], [1480, { r: 4.4 }], [1560, { r: 4.8 }], [1950, { r: 4.6 }], [2360, {}], [2400, {}]],
    armR: [[0, {}], [160, about(SHOULDER_R, NECK, 1.5)], [720, about(SHOULDER_R, NECK, -5)], [1360, about(SHOULDER_R, NECK, 5)], [1480, about(SHOULDER_R, NECK, 4.4)], [1560, about(SHOULDER_R, NECK, 4.8)], [1950, about(SHOULDER_R, NECK, 4.6)], [2360, {}], [2400, {}]],
    /* the whole assembly turns about the neck, which swings the hand sideways under the barrel by about 4 units at the
       widest points; the forearm turns back a little so the hand stays under the binoculars on screen */
    foreR: [[0, {}], [160, { r: 1 }], [720, { r: -3.8 }], [1360, { r: 4.4 }], [1480, { r: 3.8 }], [1560, { r: 4.2 }], [1950, { r: 4 }], [2360, {}], [2400, {}]],
    /* what a turn cannot cancel (about 2.5 units along the arm) the hand takes up by sliding over the wrist */
    handR: [[0, {}], [160, { y: 0.6 }], [720, { x: -0.8, y: -2.8 }], [1360, { x: -0.1, y: 2.5 }], [1480, { y: 2.2 }], [1560, { y: 2.4 }], [1950, { y: 2.3 }], [2360, {}], [2400, {}]],
    hair: [[0, {}], [780, { r: 1.4 }], [1420, { r: -1.4 }], [1640, { r: 0.4 }], [2400, {}]],
    bow: [[0, {}], [800, { r: 1.6 }], [1440, { r: -1.6 }], [1660, { r: 0.4 }], [2400, {}]],
    upper: [[0, {}], [720, { r: -1 }], [1360, { r: 1.2 }], [1480, { r: 1.2, y: 1.2 }], [1620, { r: 1 }], [2350, {}], [2400, {}]],
    armL: [[0, {}], [740, { r: 1.5 }], [1380, { r: -1.5 }], [2300, {}], [2400, {}]],
    browL: [[0, {}], [240, { r: 7, y: 1.4 }], [1360, { r: 7, y: 1.4 }], [1500, { y: -3.2 }], [2050, { y: -3.2 }], [2300, {}], [2400, {}]],
    browR: [[0, {}], [260, { r: -7, y: 1.4 }], [1380, { r: -7, y: 1.4 }], [1520, { y: -3.2 }], [2070, { y: -3.2 }], [2320, {}], [2400, {}]],
    lids: lids(2400, 1440),
  }, knees([[0, {}], [1480, { y: 1.2 }], [1620, {}], [2400, {}]]), mouth([[1500, 'mSmile'], [2150, 'm0']], 2400))),

  /* thinking: the eyes go up and aside, the mouth goes flat to one side, one brow up and one knit, the hand taps the chin,
     a slow blink, then a small nod (decided) */
  think: move(2400, 'think', Object.assign({
    eyes: [[0, {}], [140, { x: -1.6, y: -1.8 }], [1450, { x: -1.6, y: -1.8 }], [1900, {}], [2400, {}]],
    head: [[0, {}], [300, { r: 3.4 }], [440, { r: 3 }], [1500, { r: 3 }], [1800, { r: 0.6 }], [1950, { r: 0.6, y: 2.2 }], [2120, { y: -0.4 }], [2360, {}], [2400, {}]],
    hair: [[0, {}], [360, { r: -1.4 }], [580, { r: 0.4 }], [1880, { r: 0.8 }], [2050, { y: 0.8 }], [2400, {}]],
    upper: [[0, {}], [400, { r: -1 }], [1600, { r: -1 }], [1980, { y: 1 }], [2300, {}], [2400, {}]],
    foreR: [[0, {}], [460, { r: -4.5 }], [600, { r: 0.5 }], [760, { r: -4.5 }], [900, { r: 0.5 }], [1040, {}], [2400, {}]],
    handR: [[0, {}], [500, { r: -3 }], [650, { r: 1 }], [800, { r: -3 }], [950, { r: 1 }], [1100, {}], [2400, {}]],
    browL: [[0, {}], [260, { y: 1.2, r: 5 }], [1500, { y: 1.2, r: 5 }], [1760, {}], [2400, {}]],
    browR: [[0, {}], [280, { y: -3.2, r: -3 }], [1520, { y: -3.2, r: -3 }], [1780, {}], [2400, {}]],
    lids: lids(2400, [1450, 1, 1620, 240]),
  }, mouth([[240, 'mSide'], [1880, 'm0']], 2400))),

  /* rest: a breath out and in, the shoulders drop and lift, a small nod, a soft smile (eyes stay closed) */
  settle: move(1600, 'rest', Object.assign({
    upper: [[0, {}], [500, { y: 3 }], [1000, { y: -1 }], [1500, {}], [1600, {}]],
    head: [[0, {}], [600, { r: 2, y: 1 }], [1150, { r: 0.3 }], [1500, {}], [1600, {}]],
    hair: [[0, {}], [680, { r: -0.8 }], [1250, { r: 0.4 }], [1600, {}]],
    armL: [[0, {}], [520, { r: 1.5 }], [1050, { r: -0.5 }], [1600, {}]],
    armR: [[0, {}], [540, { r: -1.5 }], [1070, { r: 0.5 }], [1600, {}]],
  }, knees([[0, {}], [500, { y: 1.5 }], [1000, {}], [1600, {}]]), mouth([[380, 'mSmile'], [1300, 'm0']], 1600))),
};

/* MOVES: each move at short timing (within MAX_MOVE_MS), with focusDur, its full written length for focus timing.
   Key times are scaled exactly (not rounded), so both timings share the same keyframes in proportion. */
function fit(def, max) {
  const k = Math.min(1, max / def.dur), tracks = {};
  for (const [g, tr] of Object.entries(def.tracks)) tracks[g] = tr.map(([ms, v]) => [+(ms * k).toFixed(3), v]);
  return { dur: Math.min(def.dur, max), focusDur: def.dur, for: def.for, tracks };
}
const MOVES = Object.fromEntries(Object.entries(WRITTEN).map(([m, d]) => [m, fit(d, MAX_MOVE_MS)]));

/* the blink after a move: one by default, at most 3, one per cycle near its end */
const BLINKS = { cycle: 1800, max: 3, default: 1, track: [[0, { sy: 0 }], [1476, { sy: 0 }], [1548, { sy: 1 }], [1656, { sy: 0 }], [1800, { sy: 0 }]] };

/* IDLE, optional and off by default: data-idle="on". A very small breath (chest and shoulders rise about 1.2 px on a 5 s
   cycle) and blinks at irregular gaps of 3 to 7 s, for 30 s, then he is still until the next move. CSS only; paused off
   screen and in a hidden tab, never under reduced motion. Meant for a few calm places only (home hero, a wait screen),
   never beside a form or a decision. To drop it: delete IDLE here, its rules in build.js and the idle lines in sam-live.js. */
const IDLE = {
  dur: 30000,
  breath: { cycle: 5000, count: 6, upper: [[0, {}], [2250, { y: -1.2 }], [5000, {}]], arms: [[0, {}], [2400, { y: -0.4 }], [5000, {}]] },
  blinks: [3400, 9100, 13200, 19800, 24100, 28600],
};

const EASE = 'cubic-bezier(.45,0,.25,1)';

module.exports = { MOVES, BLINKS, IDLE, EASE, MAX_MOVE_MS, FOCUS_MAX_MS };
