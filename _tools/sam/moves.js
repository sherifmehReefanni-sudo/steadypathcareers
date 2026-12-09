/* Sam's moves: the one place their timing and size live. build.js turns this into assets/sam-live.css (site) and
   img/sam/live/sam-rig.json (app), so a wave is the same wave everywhere.

   Motion rule (owner decision, Dec 9, 2026): Sam moves when something happens or when he gives a direction; he is still
   while the person reads, types or decides. Each move lasts at most 1.6 s and starts and ends in the still pose, then at
   most 3 blinks, then he is still. Nothing loops.

   Each move: dur (ms), for (the pose it was designed on; any pose can run it), tracks: group -> keyframes.
   A keyframe is [t (0..1 of dur), { r: degrees about the group's pivot, x, y: offset in art units, sx, sy: scale,
   d: stroke-dashoffset of a pathLength-1 path, o: opacity }]. Missing fields are the still values (0, or 1 for scales and o).
   Positive r turns clockwise on screen. Sides are the viewer's (armR is on the viewer's right). */
const NECK = [160, 190];

/* rotate a group about another point than its own pivot: the same turn about its pivot plus an offset */
function about(pivot, centre, r) {
  const a = (r * Math.PI) / 180, vx = pivot[0] - centre[0], vy = pivot[1] - centre[1];
  return { r, x: +(vx * Math.cos(a) - vy * Math.sin(a) - vx).toFixed(2), y: +(vx * Math.sin(a) + vy * Math.cos(a) - vy).toFixed(2) };
}
const SHOULDER_R = [192, 190];
/* ticks k = 1..n draw on one after another: tick k starts at 0.1 s + 0.2 s per earlier tick and draws in 0.3 s (of a
   1.2 s move); ticks beyond data-ticks are hidden, so a 2-row board draws 2 and a 5-row board up to 5 */
function TICKS(n) {
  const t = {}, f = (ms) => +(ms / 1200).toFixed(4);
  for (let k = 1; k <= n; k++) {
    const a = 100 + (k - 1) * 200;
    t['tick' + k] = [[0, { d: 1, o: 0 }], [f(a), { d: 1, o: 0 }], [f(a + 10), { d: 1 }], [f(a + 300), { d: 0 }], [1, { d: 0 }]];
  }
  return t;
}

const MOVES = {
  wave: { dur: 1300, for: 'wave', tracks: {
    foreR: [[0, {}], [0.15, { r: -14 }], [0.32, { r: 10 }], [0.5, { r: -12 }], [0.68, { r: 8 }], [0.85, { r: -4 }], [1, {}]],
    armR: [[0, {}], [0.2, { r: -3 }], [0.8, { r: -2 }], [1, {}]],
    head: [[0, {}], [0.3, { r: -2 }], [0.8, { r: -2 }], [1, {}]] } },
  blink: { dur: 400, for: 'any', tracks: {
    lids: [[0, { sy: 0 }], [0.3, { sy: 0 }], [0.48, { sy: 1 }], [0.75, { sy: 0 }], [1, { sy: 0 }]] } },
  tilt: { dur: 900, for: 'any', tracks: {
    head: [[0, {}], [0.3, { r: -4 }], [0.7, { r: -4 }], [1, {}]] } },
  point: { dur: 1000, for: 'point', tracks: {
    armR: [[0, {}], [0.35, { r: -4 }], [0.55, { r: -4 }], [1, {}]],
    foreR: [[0, {}], [0.35, { r: 10 }], [0.55, { r: 10 }], [1, {}]],
    head: [[0, {}], [0.35, { r: 3 }], [0.8, { r: 3 }], [1, {}]] } },
  'point-left': { dur: 1300, for: 'point', tracks: {
    armL: [[0, {}], [0.35, { r: 70 }], [0.65, { r: 70 }], [1, {}]],
    foreL: [[0, {}], [0.35, { r: 18 }], [0.65, { r: 18 }], [1, {}]],
    head: [[0, {}], [0.35, { r: -3 }], [0.8, { r: -3 }], [1, {}]] } },
  cheer: { dur: 1200, for: 'cheer', tracks: {
    fig: [[0, {}], [0.2, { y: -8 }], [0.4, {}], [0.6, { y: -5 }], [0.8, {}], [1, {}]],
    shadow: [[0, {}], [0.2, { sx: 0.9 }], [0.4, {}], [0.6, { sx: 0.94 }], [0.8, {}], [1, {}]],
    armL: [[0, {}], [0.2, { r: 7 }], [0.4, {}], [0.6, { r: 5 }], [0.8, {}], [1, {}]],
    armR: [[0, {}], [0.2, { r: -7 }], [0.4, {}], [0.6, { r: -5 }], [0.8, {}], [1, {}]] } },
  tick: { dur: 1200, for: 'hold', tracks: Object.assign(TICKS(5), {
    armR: [[0, {}], [0.1, { r: -2 }], [0.9, { r: -2 }], [1, {}]],
    head: [[0, {}], [0.3, { r: 2 }], [0.9, { r: 2 }], [1, {}]] }) },
  scout: { dur: 1600, for: 'check', tracks: {
    head: [[0, {}], [0.3, { r: -5 }], [0.7, { r: 5 }], [1, {}]],
    bino: [[0, {}], [0.3, { r: -5 }], [0.7, { r: 5 }], [1, {}]],
    armR: [[0, {}], [0.3, about(SHOULDER_R, NECK, -5)], [0.7, about(SHOULDER_R, NECK, 5)], [1, {}]] } },
  think: { dur: 1200, for: 'think', tracks: {
    foreR: [[0, {}], [0.2, { r: -4 }], [0.35, {}], [0.5, { r: -4 }], [0.65, {}], [1, {}]],
    brows: [[0, {}], [0.2, { y: -2.5 }], [0.8, { y: -2.5 }], [1, {}]],
    head: [[0, {}], [0.3, { r: 3 }], [0.8, { r: 3 }], [1, {}]] } },
  settle: { dur: 900, for: 'rest', tracks: {
    upper: [[0, {}], [0.35, { y: 3 }], [0.65, { y: -1 }], [1, {}]],
    head: [[0, {}], [0.4, { r: 2 }], [1, {}]] } },
};

/* the idle blinks after a move: one blink per cycle near its end (0.07 s closing, 0.11 s opening, as in the
   Nov 15 animation layer), at most 3 cycles */
const BLINKS = { cycle: 1800, max: 3, default: 1, track: [[0, { sy: 0 }], [0.82, { sy: 0 }], [0.86, { sy: 1 }], [0.92, { sy: 0 }], [1, { sy: 0 }]] };
const EASE = 'cubic-bezier(.45,0,.25,1)';
const MAX_MOVE_MS = 1600;

module.exports = { MOVES, BLINKS, EASE, MAX_MOVE_MS };
