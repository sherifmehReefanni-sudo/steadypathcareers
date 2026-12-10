/* Builds Sam live from one source. Run from anywhere:  node _tools/sam/build.js
   Writes:
   - img/sam/live/sam-<pose>.svg   the seven poses, rigged (named groups with pivots), from sam_rig_source.js
   - img/sam/live/sam-rig.json     group names, pivots per pose, moves and timings (for the app; see APP_PORT.md)
   - assets/sam-live.css           the moves as CSS keyframes, from moves.js
   - assets/sam-live.js            sam-live.src.js without its comments and indentation (the commented source is here)
   - _tools/sam/demo.html          the owner's preview page (not served: /_tools is hidden by _redirects)
   The approved stills (img/sam/sam-<pose>.svg) are never touched. */
const fs = require('fs');
const path = require('path');
const { sam2 } = require('./sam_rig_source.js');
const { MOVES, BLINKS, IDLE, EASE } = require('./moves.js');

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
const num = (v, p = 2) => String(+(+v).toFixed(p)).replace(/^(-?)0\./, '$1.');
/* groups hidden at rest (the extra mouths): their still opacity is 0 */
const HIDDEN = ['mSmile', 'mBig', 'mO', 'mSide'], MOUTHS = ['m0', ...HIDDEN];
const isT = (v) => ['r', 'x', 'y', 'sx', 'sy'].some((k) => v[k] != null);
/* one keyframe's declarations; a track that moves anything writes transform in every keyframe, a track that fades
   writes opacity in every keyframe, so nothing in between falls back to an unexpected value */
function decl(v, g, hasT, hasO, hasD) {
  const out = [];
  if (hasD) out.push(`stroke-dasharray:1 1;stroke-dashoffset:${num(v.d != null ? v.d : 0)}`);
  if (hasT) {
    const t = [];
    if (v.x || v.y) t.push(v.x ? `translate(${num(v.x)}px,${num(v.y || 0)}px)` : `translateY(${num(v.y)}px)`);
    if (v.r) t.push(`rotate(${num(v.r)}deg)`);
    if ((v.sx != null && v.sx !== 1) || (v.sy != null && v.sy !== 1)) t.push(v.sx != null && v.sx !== 1 ? `scale(${num(v.sx, 3)},${num(v.sy != null ? v.sy : 1, 3)})` : `scaleY(${num(v.sy, 4)})`);
    out.push(`transform:${t.length ? t.join(' ') : g === 'lids' || g === 'squint' ? 'scaleY(0)' : 'none'}`);
  }
  if (hasO) out.push(`opacity:${num(v.o != null ? v.o : HIDDEN.includes(g) ? 0 : 1)}`);
  return out.join(';');
}
function keyframes(g, track, dur) {
  const hasT = track.some(([, v]) => isT(v)) || track.every(([, v]) => v.o == null && v.d == null);
  const hasO = track.some(([, v]) => v.o != null), hasD = track.some(([, v]) => v.d != null);
  const by = new Map();
  for (const [ms, v] of track) { const k = decl(v, g, hasT, hasO, hasD); by.set(k, (by.get(k) || []).concat(num((100 * ms) / dur, 1) + '%')); }
  return [...by].map(([k, ts]) => `${ts.join(',').replace(/^0%/, 'from').replace(/(^|,)100%/, '$1to')}{${k}}`).join('');
}
/* moves -> rules and @keyframes; identical keyframes are written once */
function moveCss(moves, prefix, kfName) {
  /* one rule per move sets the length and easing for everything inside; each track only names its keyframes. Ticks draw
     at an even speed and mouths cut (step-end: each holds until the next key, so one mouth shows at a time). Every track
     starts and ends on the still values, so no fill mode is needed. */
  let rules = '', kfs = '';
  const seen = new Map();
  for (const [m, def] of Object.entries(moves)) {
    rules += `.${prefix}${m}{animation:sam-k ${def.dur}ms linear}.${prefix}${m} *{animation-duration:${def.dur}ms;animation-timing-function:var(--sam-e)}`;
    for (const [g, track] of Object.entries(def.tracks)) {
      const body = keyframes(g, track, def.dur);
      let name = seen.get(body);
      if (!name) { name = kfName(seen.size); seen.set(body, name); kfs += `@keyframes ${name}{${body}}`; }
      rules += `.${prefix}${m} .s-${g}{animation-name:${name}}`;
    }
  }
  rules += '.sam-live .s-tick{animation-timing-function:linear}' + MOUTHS.map((g) => `.sam-live .s-${g}`).join(',') + '{animation-timing-function:step-end}';
  return { rules, kfs };
}
function css(moves = MOVES) {
  const { rules, kfs } = moveCss(moves, 'm-', (i) => 'sk' + i.toString(36));
  const moveList = Object.keys(moves).join(' ');
  /* focus timing (data-timing="focus"): the same keyframes, played at the move's full length */
  const focus = Object.entries(moves).filter(([, d]) => d.focusDur && d.focusDur !== d.dur)
    .map(([m, d]) => `.sam-live[data-timing=focus].m-${m},.sam-live[data-timing=focus].m-${m} *{animation-duration:${d.focusDur}ms}`).join('');
  const blinks = `.m-blinks{animation:sam-k calc(${BLINKS.cycle}ms * var(--sam-b,${BLINKS.default})) linear}.m-blinks .s-lids{animation:sam-bl ${BLINKS.cycle}ms linear var(--sam-b,${BLINKS.default})}` +
    `@keyframes sam-bl{${keyframes('lids', BLINKS.track, BLINKS.cycle)}}`;
  /* idle (optional, data-idle="on"): a breath on a 5 s cycle, 6 times, and blinks at irregular gaps, all inside 30 s */
  const iB = [[0, { sy: 0 }]];
  for (const t of IDLE.blinks) iB.push([t, { sy: 0 }], [t + 70, { sy: 1 }], [t + 180, { sy: 0 }]);
  iB.push([IDLE.dur, { sy: 0 }]);
  const idle = `.m-idle{animation:sam-k ${IDLE.dur}ms linear}.m-idle .s-upper{animation:sam-br ${IDLE.breath.cycle}ms ease-in-out ${IDLE.breath.count}}` +
    `.m-idle .s-armL,.m-idle .s-armR{animation:sam-sh ${IDLE.breath.cycle}ms ease-in-out ${IDLE.breath.count}}.m-idle .s-lids{animation:sam-ib ${IDLE.dur}ms linear}` +
    `@keyframes sam-br{${keyframes('upper', IDLE.breath.upper, IDLE.breath.cycle)}}@keyframes sam-sh{${keyframes('arm', IDLE.breath.arms, IDLE.breath.cycle)}}` +
    `@keyframes sam-ib{${keyframes('lids', iB, IDLE.dur).replace(/(\d+\.\d)%/g, (x) => x)}}`;
  /* the shipped file keeps a one-line header (comments cost bytes on every page); the explanation is in README.md */
  return '/* Sam live: built by _tools/sam/build.js, see _tools/sam/README.md */\n' +
    /* :where keeps these below any page rule. The span keeps Sam's 320 x 470 shape while empty, so the box is held
       before the SVG arrives. An SVG that took over a sized still (sam-own) keeps the still's own sizing. */
    ':where(.sam-live){display:inline-block;line-height:0;aspect-ratio:320/470;--sam-e:' + EASE + ';--sam-moves:' + moveList + '}' +
    '.sam-live.sam-c{display:contents}:where(.sam-live svg:not(.sam-own)){display:block;width:100%;height:auto}:where(.sam-live svg){overflow:visible}\n' +
    [0, 1, 2, 3, 4].map((n) => `.sam-live[data-ticks="${n}"] .s-tick:nth-child(n+${n + 1})`).join(',') + '{visibility:hidden}\n' +
    '.sam-hold,.sam-hold *{animation-play-state:paused!important}\n' +
    '@media (prefers-reduced-motion:no-preference){' + (rules + blinks.split('@keyframes')[0] + idle.split('@keyframes')[0]).replace(/\.m-/g, '.sam-live.m-') +
    focus + kfs + '@keyframes' + blinks.split('@keyframes')[1] + '@keyframes' + idle.split('@keyframes').slice(1).join('@keyframes') + '@keyframes sam-k{from,to{opacity:1}}}\n';
}

/* ---- rig JSON for the app ---- */
const GROUPS = [
  ['shadow', 's-shadow', 'ground shadow (scales in the hop)'], ['fig', 's-fig', 'the whole figure except the shadow'],
  ['legL', 's-legL', 'left leg, hip pivot'], ['legR', 's-legR', 'right leg, hip pivot'],
  ['shoeL', 's-shoeL', 'left shoe'], ['shoeR', 's-shoeR', 'right shoe'],
  ['upper', 's-upper', 'everything above the legs: arms, torso, neck, bow tie, head, props'],
  ['armL', 's-armL', 'left upper arm (shoulder pivot); holds foreL'], ['foreL', 's-foreL', 'left forearm (elbow pivot); holds handL. A second group with classes s-foreL s-fd (the forearm outline, a back layer under the upper arm) moves with it'], ['handL', 's-handL', 'left hand (wrist pivot)'],
  ['torso', 's-torso', 'blazer, shirt, lapels, buttons, pocket square'], ['neck', 's-neck', 'neck'], ['bow', 's-bow', 'collar and gold bow tie'],
  ['head', 's-head', 'head (neck pivot); holds the parts below'], ['ears', 's-ears', 'ears'], ['face', 's-face', 'face shape'], ['hair', 's-hair', 'hair'],
  ['eyes', 's-eyes', 'eyes (eyeL and eyeR inside when open)'], ['eyeL', 's-eyeL', 'left eye'], ['eyeR', 's-eyeR', 'right eye'],
  ['lids', 's-lids', 'upper eyelids, zero height at rest (scale 1 0 about the top)'], ['squint', 's-squint', 'lower eyelids for the happy squint, zero height at rest'],
  ['brows', 's-brows', 'brows; browL and browR inside'], ['browL', 's-browL', 'left brow'], ['browR', 's-browR', 'right brow'], ['beard', 's-beard', 'beard and mustache'],
  ['nose', 's-nose', 'nose'], ['mouth', 's-mouth', 'mouth; holds m0 and the extra mouths'], ['m0', 's-m0', 'the approved mouth of the pose'],
  ['mSmile', 's-mSmile', 'soft smile, opacity 0 at rest'], ['mBig', 's-mBig', 'big open smile, opacity 0 at rest'], ['mO', 's-mO', 'small "o", opacity 0 at rest'],
  ['mSide', 's-mSide', 'thoughtful mouth to one side, opacity 0 at rest'], ['glasses', 's-glasses', 'glasses'],
  ['bino', 's-bino', 'binoculars (check pose), neck pivot'],
  ['armR', 's-armR', 'right upper arm (shoulder pivot); holds foreR'], ['foreR', 's-foreR', 'right forearm (elbow pivot); holds handR, the watch and the clipboard. Its outline is a second s-foreR s-fd group, as on the left'], ['handR', 's-handR', 'right hand (wrist pivot)'],
  ['clip', 's-clip', 'clipboard (hold pose), hand pivot; inside foreR'], ['ticks', 's-ticks', 'the ticks, in order'],
  ['tick1', 's-tick1', 'first tick (pathLength 1); s-tick2 and on: the next rows (2, or 5 in hold-5)'],
];
const IN_HEAD = ['ears', 'face', 'hair', 'eyes', 'eyeL', 'eyeR', 'lids', 'squint', 'brows', 'browL', 'browR', 'beard', 'nose', 'mouth', 'm0', 'mSmile', 'mBig', 'mO', 'mSide', 'glasses'];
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
  return { about: 'Sam rig, built by _tools/sam/build.js. moves: each move at short timing (dur, at most 1.6 s, the default everywhere); focusDur is its length at focus timing (up to 2.4 s), used only where the page marks a Sam data-timing="focus": scale every key time by focusDur / dur. Mouth tracks (m0, mSmile, mBig, mO, mSide) are hard cuts: hold each value until the next key. viewBox 0 0 320 470 for every pose. pivots: art units in each group\'s own space (what the SVG uses); head parts (inHead) are inside the head\'s scale(1.3) about 160 166. pivotsFigure: the same points in the figure\'s units (use these to place layers). r is degrees clockwise on screen; x, y are art units of the group\'s own space; t is 0..1 of dur.',
    viewBox: [0, 0, 320, 470], inHead: IN_HEAD, groups: GROUPS.map(([k, c, what]) => ({ key: k, cls: c, what })), poses, ease: EASE, moves: MOVES, blinks: BLINKS, idle: IDLE,
    atRest: { opacity0: HIDDEN, scaleY0: ['lids', 'squint'] } };
}

/* ---- demo page ---- */
function demo(svgs) {
  const moves = Object.keys(MOVES);
  /* the first build's moves (demo_v1_moves.js, frozen) for wave, cheer and point, on the same rig */
  const V1 = require('./demo_v1_moves.js').MOVES, v1 = {};
  for (const m of ['wave', 'cheer', 'point']) v1[m] = { dur: V1[m].dur, tracks: Object.fromEntries(Object.entries(V1[m].tracks).map(([g, tr]) => [g, tr.map(([t, v]) => [t * V1[m].dur, v])])) };
  const old = moveCss(v1, 'v1-', (i) => 'sv1' + i.toString(36));
  const poseFor = (m) => (svgs[MOVES[m].for] ? MOVES[m].for : 'wave');
  const fig = (pose, cls, cap, extra = '') => `<figure class="${cls}"><span class="sam-live${cls === 'first' ? ' v1' : ''}" data-pose="${pose}"${pose === 'hold' ? ' data-ticks="2"' : ''}${extra}>${svgs[pose].svg}</span><figcaption>${cap}</figcaption></figure>`;
  const pairs = moves.map((m) => {
    const pose = poseFor(m), d = MOVES[m].dur / 1000, x = MOVES[m].focusDur / 1000;
    return `<section class="card pair"><h2>${m}</h2><div class="two">` + (v1[m] ? fig(pose, 'first', 'first build') : '') +
      fig(pose, 'def', `short, ${d.toFixed(1)} s`) + fig(pose, 'exp', `focus, ${x.toFixed(1)} s`, ' data-timing="focus"') + `</div>` +
      `<button class="own" data-pair="${m}">Play ${v1[m] ? 'all three' : 'both'}</button></section>`;
  }).join('\n');
  const cards = Object.entries(svgs).map(([p, { svg }]) => {
    const base = p.split('-')[0], rows = VARIANTS[p] ? VARIANTS[p].rows : base === 'hold' ? 2 : 0;
    return `<section class="card"><h2>${p === 'hold-5' ? 'hold, 5-row checklist (pending owner approval)' : p}</h2><span class="sam-live" data-pose="${base}"${rows ? ` data-ticks="${rows}"` : ''}${VARIANTS[p] ? ` data-rows="${rows}"` : ''}>${svg}</span>` +
      `<div class="btns">${moves.map((m) => `<button data-m="${m}"${MOVES[m].for === base ? ' class="own"' : ''}>${m} <small>${(MOVES[m].dur / 1000).toFixed(1)} s</small></button>`).join('')}</div>` +
      (rows ? `<label>Ticks shown <select class="ticks">${Array.from({ length: rows + 1 }, (_, k) => `<option${k === rows ? ' selected' : ''}>${k}</option>`).join('')}</select></label>` : '') + `</section>`;
  }).join('\n');
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sam live: every pose and move</title><link rel="stylesheet" href="../../assets/sam-live.css">
<style>body{font:15px/1.45 system-ui,Segoe UI,Arial,sans-serif;background:#FBF7EF;color:#17233A;margin:0;padding:20px}h1{font-size:22px;margin:0 0 4px}
p{margin:0 0 12px;color:#55647C;max-width:78ch}.bar{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin:0 0 16px}h3{font-size:17px;margin:22px 0 8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}.pairs{grid-template-columns:repeat(auto-fill,minmax(340px,1fr))}
.card{background:#fff;border:1px solid #ECE4D2;border-radius:14px;padding:12px;text-align:center}.card h2{font-size:15px;margin:0 0 6px;text-transform:capitalize}
.card .sam-live{width:150px}.pair .two{display:flex;justify-content:center;gap:6px}.pair figure{margin:0}.pair .sam-live{width:100px}
figcaption{font-size:12px;color:#55647C}.exp figcaption{color:#8A5A00}.first figcaption{color:#999}.btns{display:flex;flex-wrap:wrap;gap:5px;justify-content:center;margin-top:8px}small{opacity:.7}
button{font:inherit;font-size:13px;padding:5px 9px;border-radius:8px;border:1px solid #C9BFA8;background:#FBF7EF;cursor:pointer;margin-top:6px}button.own{background:#2E4C78;color:#fff;border-color:#2E4C78}
label{font-size:13px;display:block;margin-top:8px}.bar label{display:inline;margin:0}.state{font-size:13px;color:#55647C}
@media (prefers-reduced-motion:no-preference){${old.rules.replace(/\.v1-/g, '.sam-live.v1-')}${old.kfs}}</style></head><body>
<h1>Sam live: every pose and move</h1>
<p>Each move ends in the approved still pose, then one blink, then Sam is still. <b>Short</b> timing (at most 1.6 seconds) is the default, for any Sam beside text someone is reading. <b>Focus</b> timing (up to 2.4 seconds, <code>data-timing="focus"</code>) is the same acting with more time, only where Sam is the focus of the moment: a welcome, a finished step, a cheer.</p>
<div class="bar"><label><input type="checkbox" id="calm"> Preview reduced motion (Sam stays still, as for visitors who turn motion off)</label>
<label><input type="checkbox" id="idle"> Idle on (optional, off on the site: a faint breath and a few blinks for at most 30 seconds on screen, then still)</label><span class="state" id="sys"></span></div>
<h3>Short and focus timing, side by side</h3>
<div class="grid pairs">${pairs}</div>
<h3>Every pose, every move (short timing)</h3>
<div class="grid">
${cards}
</div>
<script src="../../assets/sam-live.js"></script>
<script>
document.getElementById('sys').textContent = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'This computer has reduced motion turned on, so nothing will move here.' : '';
function v1(el, m) {
  if (SamLive.calm || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  el.className = 'sam-live v1'; void el.offsetWidth; el.classList.add('v1-' + m);
  el.onanimationend = function (e) { if (e.target === el) el.className = 'sam-live v1'; };
}
document.addEventListener('click', function (e) {
  var b = e.target.closest('button[data-m]'), p = e.target.closest('button[data-pair]');
  if (b) SamLive.play(b.closest('.card').querySelector('.sam-live:not(.v1)'), b.getAttribute('data-m'));
  if (p) {
    var c = p.closest('.card'), m = p.getAttribute('data-pair'), f = c.querySelector('.v1');
    if (f) v1(f, m);
    c.querySelectorAll('.sam-live:not(.v1)').forEach(function (el) { SamLive.play(el, m); });
  }
});
document.addEventListener('change', function (e) {
  if (e.target.id === 'calm') { SamLive.calm = e.target.checked; if (SamLive.calm) document.querySelectorAll('.sam-live').forEach(SamLive.stop); }
  if (e.target.id === 'idle') document.querySelectorAll('.sam-live:not(.v1)').forEach(function (el) {
    if (e.target.checked) { el.setAttribute('data-idle', 'on'); SamLive.play(el, 'blink'); } else { el.removeAttribute('data-idle'); SamLive.stop(el); }
  });
  if (e.target.classList.contains('ticks')) e.target.closest('.card').querySelector('.sam-live').setAttribute('data-ticks', e.target.value);
});
</script></body></html>
`;
}

function build() {
  const svgs = {};
  for (const p of [...Object.keys(POSES), ...Object.keys(VARIANTS)]) svgs[p] = live(p);
  const src = fs.readFileSync(path.join(__dirname, 'sam-live.src.js'), 'utf8');
  const out = {
    'assets/sam-live.css': css(),
    /* comments out, lines trimmed; nothing else changes (no renaming), so the shipped script reads like its source */
    'assets/sam-live.js': '/* Sam live: built by _tools/sam/build.js from _tools/sam/sam-live.src.js (read that for how it works). */\n' +
      src.replace(/\/\*[\s\S]*?\*\//g, '').split('\n').map((l) => l.trim()).filter(Boolean).join('\n') + '\n',
    'img/sam/live/sam-rig.json': JSON.stringify(rigJson(svgs), null, 1) + '\n',
    '_tools/sam/demo.html': demo(svgs),
  };
  for (const [p, { svg }] of Object.entries(svgs)) out[`img/sam/live/sam-${p}.svg`] = svg;
  return out;
}

module.exports = { build, css, POSES, VARIANTS, FINAL, live };
if (require.main === module) {
  const out = build();
  for (const [rel, text] of Object.entries(out)) { fs.mkdirSync(path.dirname(path.join(ROOT, rel)), { recursive: true }); fs.writeFileSync(path.join(ROOT, rel), text); }
  console.log('wrote', Object.keys(out).length, 'files');
}
