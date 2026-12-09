/* Builds Sam live from one source. Run from anywhere:  node _tools/sam/build.js
   Writes:
   - img/sam/live/sam-<pose>.svg   the seven poses, rigged (named groups with pivots), from sam_rig_source.js
   - img/sam/live/sam-rig.json     group names, pivots per pose, moves and timings (for the app; see APP_PORT.md)
   - assets/sam-live.css           the moves as CSS keyframes, from moves.js
   - _tools/sam/demo.html          the owner's preview page (not served: /_tools is hidden by _redirects)
   The approved stills (img/sam/sam-<pose>.svg) are never touched. */
const fs = require('fs');
const path = require('path');
const { sam2 } = require('./sam_rig_source.js');
const { MOVES, BLINKS, EASE } = require('./moves.js');

const ROOT = path.resolve(__dirname, '..', '..');
/* the approved look (same values as test/fixtures/sam_final.js) */
const FINAL = { hairline2: true, hem: 318, hightop: true, mouthFix: true, hairTwo: true, roundEyes: true, bigEyes: 0.78, trouser: '#6E4D35', trouserD: '#573B28' };
const POSES = { wave: 'wave', point: 'point', cheer: 'cheer', hold: 'holdT', think: 'think', check: 'check3', rest: 'rest' };
/* variants: new art built on a pose, each its own file (sam-<pose>-<rows>.svg). hold-5: the intake checklist with five
   rows, PENDING OWNER APPROVAL (see README.md) */
const VARIANTS = { 'hold-5': { pose: 'holdT', rows: 5 } };
const frame = (s) => s.replace('viewBox="0 0 320 480" width="320" height="480"', 'viewBox="0 0 320 470" width="320" height="470"');

function live(pose) {
  const v = VARIANTS[pose] || { pose: POSES[pose], rows: 2 };
  const svg = frame(sam2({ option: 'SAM', pose: v.pose, ov: FINAL, rig: true, rows: v.rows }));
  return { svg, arms: sam2.lastRig };
}

/* ---- CSS from moves.js ---- */
const num = (v) => String(+(+v).toFixed(3)).replace(/^0\./, '.').replace(/^-0\./, '-.');
function kf(v) {
  const t = [];
  if (v.x || v.y) t.push(`translate(${num(v.x || 0)}px,${num(v.y || 0)}px)`);
  if (v.r) t.push(`rotate(${num(v.r)}deg)`);
  if (v.sx != null || v.sy != null) t.push(`scale(${num(v.sx != null ? v.sx : 1)},${num(v.sy != null ? v.sy : 1)})`);
  const out = [];
  if (v.d != null) out.push(`stroke-dasharray:1 1;stroke-dashoffset:${num(v.d)}`);
  if (v.o != null) out.push(`opacity:${num(v.o)}`);
  if (v.d == null && v.o == null) out.push(`transform:${t.length ? t.join(' ') : 'none'}`);
  else if (v.d != null && v.o == null) out.push('opacity:1');
  return out.join(';');
}
const sel = (g) => (/^tick\d$/.test(g) ? '.s-' + g : '.s-' + g);
function keyframes(name, track) {
  /* keyframes that share a value are merged: 0%,100%{...} */
  const by = new Map();
  for (const [t, v] of track) { const k = kf(v); by.set(k, (by.get(k) || []).concat(num(t * 100) + '%')); }
  return `@keyframes ${name}{` + [...by].map(([k, ts]) => `${ts.join(',').replace(/^0%/, 'from').replace(/,0%/, ',from').replace(/100%/, 'to')}{${k}}`).join('') + '}';
}
function css() {
  let rules = '', kfs = '', n = 0;
  for (const [m, def] of Object.entries(MOVES)) {
    rules += `.m-${m}{animation:sam-k ${def.dur}ms linear}`;
    for (const [g, track] of Object.entries(def.tracks)) {
      const name = 'sk' + (n++).toString(36);
      rules += `.m-${m} ${sel(g)}{animation:${name} ${def.dur}ms ${/^tick/.test(g) ? 'linear' : 'var(--sam-e)'} both}`;
      kfs += keyframes(name, track);
    }
  }
  const moveList = Object.keys(MOVES).join(' ');
  rules += `.m-blinks{animation:sam-k calc(${BLINKS.cycle}ms * var(--sam-b,${BLINKS.default})) linear}.m-blinks .s-lids{animation:sam-bl ${BLINKS.cycle}ms linear var(--sam-b,${BLINKS.default})}`;
  kfs += keyframes('sam-bl', BLINKS.track) + '@keyframes sam-k{from,to{opacity:1}}';
  return '/* Sam live: built by _tools/sam/build.js from _tools/sam/moves.js; do not edit by hand. Still by default; a move runs only\n' +
    '   while sam-live.js sets its m- class, and only when the visitor allows motion. */\n' +
    /* :where keeps these below any page rule. The span keeps Sam's 320 x 470 shape while empty, so the box is held
       before the SVG arrives. An SVG that took over a sized still (sam-own) keeps the still's own sizing. */
    ':where(.sam-live){display:inline-block;line-height:0;aspect-ratio:320/470;--sam-e:' + EASE + ';--sam-moves:' + moveList + '}' +
    ':where(.sam-live svg:not(.sam-own)){display:block;width:100%;height:auto}:where(.sam-live svg){overflow:visible}.sam-live g{transform-box:view-box}\n' +
    [0, 1, 2, 3, 4].map((n) => `.sam-live[data-ticks="${n}"] .s-tick:nth-child(n+${n + 1})`).join(',') + '{visibility:hidden}\n' +
    '.sam-hold,.sam-hold *{animation-play-state:paused!important}\n' +
    '@media (prefers-reduced-motion:no-preference){' + rules.replace(/\.m-/g, '.sam-live.m-') + kfs + '}\n';
}

/* ---- rig JSON for the app ---- */
const GROUPS = [
  ['shadow', 's-shadow', 'ground shadow (scales in the hop)'], ['fig', 's-fig', 'the whole figure except the shadow'],
  ['legL', 's-legL', 'left leg, hip pivot'], ['legR', 's-legR', 'right leg, hip pivot'],
  ['shoeL', 's-shoeL', 'left shoe'], ['shoeR', 's-shoeR', 'right shoe'],
  ['upper', 's-upper', 'everything above the legs: arms, torso, neck, bow tie, head, props'],
  ['armL', 's-armL', 'left upper arm (shoulder pivot); holds foreL'], ['foreL', 's-foreL', 'left forearm (elbow pivot); holds handL'], ['handL', 's-handL', 'left hand (wrist pivot)'],
  ['torso', 's-torso', 'blazer, shirt, lapels, buttons, pocket square'], ['neck', 's-neck', 'neck'], ['bow', 's-bow', 'collar and gold bow tie'],
  ['head', 's-head', 'head (neck pivot); holds the parts below'], ['ears', 's-ears', 'ears'], ['face', 's-face', 'face shape'], ['hair', 's-hair', 'hair'],
  ['eyes', 's-eyes', 'eyes (eyeL and eyeR inside when open)'], ['eyeL', 's-eyeL', 'left eye'], ['eyeR', 's-eyeR', 'right eye'],
  ['lids', 's-lids', 'eyelids, zero height at rest (scale 1 0 about the top)'], ['brows', 's-brows', 'brows'], ['beard', 's-beard', 'beard and mustache'],
  ['nose', 's-nose', 'nose'], ['mouth', 's-mouth', 'mouth'], ['glasses', 's-glasses', 'glasses'],
  ['bino', 's-bino', 'binoculars (check pose), neck pivot'],
  ['armR', 's-armR', 'right upper arm (shoulder pivot); holds foreR'], ['foreR', 's-foreR', 'right forearm (elbow pivot); holds handR, the watch and the clipboard'], ['handR', 's-handR', 'right hand (wrist pivot)'],
  ['clip', 's-clip', 'clipboard (hold pose), hand pivot; inside foreR'], ['ticks', 's-ticks', 'the ticks, in order'],
  ['tick1', 's-tick1', 'first tick (pathLength 1); s-tick2 and on: the next rows (2, or 5 in hold-5)'],
];
const IN_HEAD = ['ears', 'face', 'hair', 'eyes', 'eyeL', 'eyeR', 'lids', 'brows', 'beard', 'nose', 'mouth', 'glasses'];
function rigJson(svgs) {
  const poses = {};
  for (const [p, { svg }] of Object.entries(svgs)) {
    const piv = {};
    for (const m of svg.matchAll(/<g class="s-([A-Za-z0-9]+)" style="transform-origin:([-\d.]+)px ([-\d.]+)px"/g)) piv[m[1]] = [+m[2], +m[3]];
    /* the same pivots in the figure's own units: head parts sit inside the head's scale(1.3) about 160 166 */
    const fig = {};
    for (const [g, [x, y]] of Object.entries(piv)) fig[g] = IN_HEAD.includes(g) ? [+(160 + (x - 160) * 1.3).toFixed(2), +(166 + (y - 166) * 1.3).toFixed(2)] : [x, y];
    poses[p] = { file: `img/sam/live/sam-${p}.svg`, pivots: piv, pivotsFigure: fig };
  }
  return { about: 'Sam rig, built by _tools/sam/build.js. viewBox 0 0 320 470 for every pose. pivots: art units in each group\'s own space (what the SVG uses); head parts (inHead) are inside the head\'s scale(1.3) about 160 166. pivotsFigure: the same points in the figure\'s units (use these to place layers). r is degrees clockwise on screen; x, y are art units of the group\'s own space; t is 0..1 of dur.',
    viewBox: [0, 0, 320, 470], inHead: IN_HEAD, groups: GROUPS.map(([k, c, what]) => ({ key: k, cls: c, what })), poses, ease: EASE, moves: MOVES, blinks: BLINKS };
}

/* ---- demo page ---- */
function demo(svgs) {
  const moves = Object.keys(MOVES);
  const cards = Object.entries(svgs).map(([p, { svg }]) => {
    const base = p.split('-')[0], rows = VARIANTS[p] ? VARIANTS[p].rows : base === 'hold' ? 2 : 0;
    return `<section class="card"><h2>${p === 'hold-5' ? 'hold, 5-row checklist (pending owner approval)' : p}</h2><span class="sam-live" data-pose="${base}"${rows ? ` data-ticks="${rows}"` : ''}${VARIANTS[p] ? ` data-rows="${rows}"` : ''}>${svg}</span>` +
      `<div class="btns">${moves.map((m) => `<button data-m="${m}"${MOVES[m].for === base ? ' class="own"' : ''}>${m}</button>`).join('')}</div>` +
      (rows ? `<label>Ticks shown <select class="ticks">${Array.from({ length: rows + 1 }, (_, k) => `<option${k === rows ? ' selected' : ''}>${k}</option>`).join('')}</select></label>` : '') + `</section>`;
  }).join('\n');
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sam live: every pose and move</title><link rel="stylesheet" href="../../assets/sam-live.css">
<style>body{font:15px/1.45 system-ui,Segoe UI,Arial,sans-serif;background:#FBF7EF;color:#17233A;margin:0;padding:20px}h1{font-size:22px;margin:0 0 4px}
p{margin:0 0 12px;color:#55647C;max-width:70ch}.bar{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:0 0 16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}.card{background:#fff;border:1px solid #ECE4D2;border-radius:14px;padding:12px;text-align:center}
.card h2{font-size:15px;margin:0 0 6px;text-transform:capitalize}.card .sam-live{width:150px}.btns{display:flex;flex-wrap:wrap;gap:5px;justify-content:center;margin-top:8px}
button{font:inherit;font-size:13px;padding:5px 9px;border-radius:8px;border:1px solid #C9BFA8;background:#FBF7EF;cursor:pointer}button.own{background:#2E4C78;color:#fff;border-color:#2E4C78}
label{font-size:13px;display:block;margin-top:8px}.state{font-size:13px;color:#55647C}</style></head><body>
<h1>Sam live: every pose and move</h1>
<p>Each card is one pose. The dark button is the move made for that pose; every other move also works on it. A move lasts at most 1.6 seconds and ends in the approved still pose, then a couple of blinks, then Sam is still. On the site a move plays once when Sam scrolls into view, or when something real happens.</p>
<div class="bar"><label><input type="checkbox" id="calm"> Preview reduced motion (Sam stays still, as for visitors who turn motion off)</label><span class="state" id="sys"></span></div>
<div class="grid">
${cards}
</div>
<script src="../../assets/sam-live.js"></script>
<script>
document.getElementById('sys').textContent = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'This computer has reduced motion turned on, so nothing will move here.' : '';
document.addEventListener('click', function (e) { var b = e.target.closest('button[data-m]'); if (b) SamLive.play(b.closest('.card').querySelector('.sam-live'), b.getAttribute('data-m')); });
document.addEventListener('change', function (e) {
  if (e.target.id === 'calm') { SamLive.calm = e.target.checked; if (SamLive.calm) document.querySelectorAll('.sam-live').forEach(SamLive.stop); }
  if (e.target.classList.contains('ticks')) e.target.closest('.card').querySelector('.sam-live').setAttribute('data-ticks', e.target.value);
});
</script></body></html>
`;
}

function build() {
  const svgs = {};
  for (const p of [...Object.keys(POSES), ...Object.keys(VARIANTS)]) svgs[p] = live(p);
  const out = {
    'assets/sam-live.css': css(),
    'img/sam/live/sam-rig.json': JSON.stringify(rigJson(svgs), null, 1) + '\n',
    '_tools/sam/demo.html': demo(svgs),
  };
  for (const [p, { svg }] of Object.entries(svgs)) out[`img/sam/live/sam-${p}.svg`] = svg;
  return out;
}

module.exports = { build, POSES, VARIANTS, FINAL, live };
if (require.main === module) {
  const out = build();
  for (const [rel, text] of Object.entries(out)) { fs.mkdirSync(path.dirname(path.join(ROOT, rel)), { recursive: true }); fs.writeFileSync(path.join(ROOT, rel), text); }
  console.log('wrote', Object.keys(out).length, 'files');
}
