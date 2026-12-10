/* Proves the rig keeps the approved look and the built files are current. Run: node _tools/sam/test/test_same_look.js
   (the site checks run it too: _tools/site-tests/test_sam_live.py). Pixel checks of the rigged poses against the
   approved stills are in test_sam_live.py (they need a browser).
   1. With rig off, sam_rig_source.js draws byte for byte what the approved generator draws, for every option, pose,
      crop and look override (the idea of the Nov 15 test_same_look.js, kept).
   2. The shipped stills img/sam/sam-<pose>.svg are exactly the approved generator's output (fixtures/sam_final.js);
      the rest pose, which the site does not ship, is kept as fixtures/sam-rest.svg and checked the same way.
   fixtures/ holds the approved generator (Nov 15, 2026) frozen as the test oracle. It is not a second source: all
   drawing work happens in ../sam_rig_source.js.
   3. Rig on: well-formed (balanced groups, no ids, no NaN), every named group has a pivot, eyelids are collapsed at rest.
   4. img/sam/live/*, assets/sam-live.css and _tools/sam/demo.html are what build.js writes now (nobody edited them by hand). */
const fs = require('fs');
const path = require('path');
const approved = require('./fixtures/sam2_final_source.js');
const final = require('./fixtures/sam_final.js');
const rig = require('../sam_rig_source.js');
const { build, POSES, VARIANTS } = require('../build.js');
const ROOT = path.resolve(__dirname, '..', '..', '..');
const FINAL = { hairline2: true, hem: 318, hightop: true, mouthFix: true, hairTwo: true, roundEyes: true, bigEyes: 0.78, trouser: '#6E4D35', trouserD: '#573B28' };

let bad = 0, n = 0;
const check = (ok, msg) => { n++; if (!ok) { bad++; console.log('FAIL:', msg); } };

// 1
let combos = 0, diff = 0;
for (const option of Object.keys(approved.OPT)) for (const pose of Object.keys(approved.POSES)) for (const crop of ['full', 'bust']) for (const ov of [{}, FINAL]) {
  combos++;
  if (approved.sam2({ option, pose, crop, ov }) !== rig.sam2({ option, pose, crop, ov })) { diff++; if (diff < 4) console.log('  differs:', option, pose, crop); }
}
check(diff === 0, `rig off differs from the approved generator in ${diff} of ${combos} drawings`);

// 2
for (const p of final.POSES) {
  const f = p === 'rest' ? path.join(__dirname, 'fixtures', 'sam-rest.svg') : path.join(ROOT, 'img', 'sam', `sam-${p}.svg`);
  check(fs.existsSync(f) && fs.readFileSync(f, 'utf8') === final.sam(p), `${path.relative(ROOT, f)} is not the approved sam('${p}')`);
}

// 3
const out = build();
for (const p of [...Object.keys(POSES), ...Object.keys(VARIANTS)]) {
  const svg = out[`img/sam/live/sam-${p}.svg`];
  check((svg.match(/<g[\s>]/g) || []).length === (svg.match(/<\/g>/g) || []).length, `${p}: unbalanced groups`);
  check(!/\sid=|NaN|undefined/.test(svg), `${p}: has an id, NaN or undefined`);
  const named = [...svg.matchAll(/<g class="s-[^"]*"([^>]*)>/g)];
  check(named.length > 20 && named.every((m) => /^ style="transform-origin:-?[\d.]+px -?[\d.]+px"/.test(m[1]) || /^s-ticks"/.test(m[0].slice(10))), `${p}: a named group has no pivot`);
  check(/^<svg [^>]*aria-hidden="true" focusable="false">/.test(svg) && !/^<svg [^>]*role=/.test(svg), `${p}: the file is not decorative by default`);
  for (const g of ['s-shadow', 's-fig', 's-legL', 's-legR', 's-shoeL', 's-shoeR', 's-upper', 's-armL', 's-foreL', 's-handL', 's-torso', 's-neck', 's-bow', 's-head', 's-ears', 's-face', 's-hair', 's-eyes', 's-brows', 's-beard', 's-nose', 's-mouth', 's-glasses', 's-armR', 's-foreR', 's-handR'])
    check(svg.includes(`class="${g}"`), `${p}: no ${g}`);
  if (p === 'rest') check(!svg.includes('s-lids'), 'rest has eyelids (his eyes are already closed)');
  else check(/<g class="s-lids" style="[^"]+" transform="scale\(1 0\)">/.test(svg), `${p}: eyelids missing or not collapsed at rest`);
  if (p === 'hold') check(/s-foreR[\s\S]*s-clip[\s\S]*s-ticks[\s\S]*s-tick1[\s\S]*s-tick2/.test(svg) && (svg.match(/class="s-tick /g) || []).length === 2, 'hold: the clipboard and its two ticks are not inside the right forearm');
  if (p === 'hold-5') {
    check((svg.match(/class="s-tick /g) || []).length === 5, 'hold-5: not five ticks');
    /* the 5-row board is the 2-row board with other rows: everything outside the ticks group and the row lines is the same */
    const strip = (x) => x.replace(/<g class="s-ticks">[\s\S]*?<\/g>/, '').replace(/<path d="M[^"]*h12[^"]*"[^>]*\/>/, '');
    check(strip(svg) === strip(out['img/sam/live/sam-hold.svg']), 'hold-5: changed more than the rows');
  }
  if (p === 'check') check(svg.includes('class="s-bino"'), 'check: no binoculars group');
}

// 4
for (const [rel, text] of Object.entries(out)) {
  const f = path.join(ROOT, rel);
  check(fs.existsSync(f) && fs.readFileSync(f, 'utf8') === text, `${rel} is not what build.js writes (run node _tools/sam/build.js)`);
}

// 5. timing: short (the default, at most 1.6 s, the owner's rule) and focus (data-timing="focus", up to 2.4 s), one
//    source: each move's keyframes are the same at both timings (only the length differs)
const M = require('../moves.js');
check(M.MAX_MOVE_MS === 1600 && M.FOCUS_MAX_MS === 2400, 'the timing limits are not 1.6 s and 2.4 s');
check(Object.values(M.MOVES).every((d) => d.dur <= 1600 && d.focusDur <= 2400 && d.focusDur >= d.dur), 'a move is too long at short or focus timing');
const B = require('../build.js'), cssNow = out['assets/sam-live.css'];
const clocks = [...cssNow.matchAll(/\.m-([a-z-]+)\{animation:sam-k (\d+)ms/g)].filter((x) => x[1] !== 'idle');
check(clocks.length === Object.keys(M.MOVES).length && clocks.every((x) => +x[2] <= 1600), 'shipped CSS: a short move over 1.6 s');
const foc = [...cssNow.matchAll(/data-timing=focus\]\.m-([a-z-]+) \*\{animation-duration:(\d+)ms\}/g)];
check(foc.length && foc.every((x) => +x[2] <= 2400 && +x[2] === M.MOVES[x[1]].focusDur), 'shipped CSS: a focus move over 2.4 s or not its focusDur');
// no two keyframes of one animation land on the same offset (the offsets are rounded to 0.1%)
for (const k of cssNow.matchAll(/@keyframes ([\w-]+)\{(.*?\})\}/g)) {
  const offs = [...k[2].matchAll(/(?:^|\})([^{}]+)\{/g)].flatMap((x) => x[1].split(','));
  check(new Set(offs).size === offs.length, `@keyframes ${k[1]}: two keyframes at one offset`);
}
console.log(bad ? `FAIL: ${bad} of ${n} checks failed` : `PASS: all ${n} checks (rig off identical to the approved generator in ${combos} drawings; built files current)`);
process.exit(bad ? 1 : 0);
