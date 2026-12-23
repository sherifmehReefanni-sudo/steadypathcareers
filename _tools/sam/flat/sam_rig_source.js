/* Sam, rigged (Dec 9, 2026). A copy of the approved generator (approved/sam2_final_source.js, Nov 15, 2026) with one
   addition: sam2({ ..., rig: true }) emits the same drawing with every body part in a named group whose
   transform-origin sits at its joint, so CSS (site) or Reanimated (app) can move it. With rig off (the default) the
   output is byte for byte the approved generator's (node _tools/sam/flat/test_same_look.js).
   What rig mode adds, and nothing else:
   - <g class="s-..." transform-origin="x y"> wrappers (no ids, so several Sams can share a page);
   - an elbow: each sleeve, one quadratic curve, is split exactly in two at its midpoint (de Casteljau), the upper arm
     and the forearm, with a joint disc in the sleeve colours that is hidden inside the sleeve at rest;
   - eyelids (skin, with the closed-eye line), collapsed to zero height at rest, for the blink;
   - the two clipboard ticks as two separate paths (pathLength 1), so each can be drawn on and counted.
   Group names and pivots are listed in _tools/sam/flat/APP_PORT.md and written to _tools/sam/flat/live/sam-rig.json.
   Sides are the viewer's: armL is on the viewer's left (Sam's right arm), as in the POSES data.
   Original header: Sam v2: full-figure flat illustration, code-drawn. sam2({ option, pose }) -> SVG string.
   Anchors kept: gold beanie with coral pom, coral scarf, teal sneakers. Original design. */
const C = { plum: '#5A5F8E', plumD: '#474B73', navy: '#1F3A5F', navyD: '#162B47', midnight: '#10213A', gold: '#E3B23C', goldD: '#C9A227', coral: '#FF6B5B', coralD: '#E2554A',
  teal: '#14B8A6', tealD: '#0E8F82', cream: '#FBF7EF', shirt: '#F6EDD9', skin: '#C98E6B', skinD: '#B47A58', hair: '#2A2420', trouser: '#2E3442', trouserD: '#232833', sole: '#F3EEE3', coat: '#8A6A4A', coatD: '#735638' };
const OPT = {
  A: { name: 'Beanie, navy blazer', jacket: C.navy, jacketD: C.navyD, beanie: true, pom: 1, hair: false, coat: false },
  B: { name: 'No beanie, navy blazer', jacket: C.navy, jacketD: C.navyD, beanie: false, pom: 0, hair: true, coat: false },
  BTL: { name: 'Blazer (lighter navy)', jacket: '#2E4C78', jacketD: '#24406A', beanie: false, pom: 0, hair: true, comb: true, coat: false, bow: true, goldShoes: true },
  BTR: { name: 'Blazer, beard, glasses', jacket: '#2E4C78', jacketD: '#24406A', beanie: false, pom: 0, hair: true, comb: true, coat: false, bow: true, goldShoes: true, beard: true, glasses: true },
  BTG: { name: 'Blazer, beard, glasses, bigger head and eyes', jacket: '#2E4C78', jacketD: '#24406A', beanie: false, pom: 0, hair: true, comb: true, coat: false, bow: true, goldShoes: true, beard: true, glasses: true, head: 1.3, bigEyes: 1 },
  BTG2: { name: 'BTG with eyes about 12% bigger again', jacket: '#2E4C78', jacketD: '#24406A', beanie: false, pom: 0, hair: true, comb: true, coat: false, bow: true, goldShoes: true, beard: true, glasses: true, head: 1.3, bigEyes: 1.12 },
  SAM: { name: 'Sam final: polished, smartwatch', jacket: '#2E4C78', jacketD: '#24406A', beanie: false, pom: 0, hair: true, comb: true, coat: false, bow: true, goldShoes: true, beard: true, glasses: true, head: 1.3, bigEyes: 1.12, cuffs: true, watch: true, pocket: true, ears: true, fullHair: true, skin: '#D6A27F' },
  BT: { name: 'Blazer, gold bow tie', jacket: C.navy, jacketD: C.navyD, beanie: false, pom: 0, hair: true, comb: true, coat: false, bow: true, goldShoes: true },
  PF: { name: 'Puffer coat (plum), gold bow tie', jacket: C.plum, jacketD: C.plumD, hood: true, beanie: false, pom: 0, hair: true, coat: false, bow: true, goldShoes: true, puffer: true, comb: true },
  PFN: { name: 'Puffer coat (navy), gold bow tie', jacket: C.navy, jacketD: C.navyD, hood: true, beanie: false, pom: 0, hair: true, coat: false, bow: true, goldShoes: true, puffer: true, comb: true },
  N: { name: 'Neutral: softer face and cut', jacket: C.navy, jacketD: C.navyD, beanie: true, pom: 1, hair: false, coat: false, neutral: true },
  C: { name: 'Slim beanie, camel overcoat', jacket: C.coat, jacketD: C.coatD, beanie: true, pom: 0.7, hair: false, coat: true },
};
const POSES = {
  // [shoulder, elbow, hand] for left and right arm (viewer's left = Sam's right)
  wave:  { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [232, 168], [244, 110]], mouth: 'smile', brows: 'up' },
  point: { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [244, 200], [292, 188]], mouth: 'smile', brows: 'flat' },
  cheer: { L: [[128, 190], [92, 150], [84, 96]], R: [[192, 190], [228, 150], [236, 96]], mouth: 'open', brows: 'up' },
  hold:  { L: [[128, 190], [118, 246], [146, 262]], R: [[192, 190], [204, 246], [176, 262]], mouth: 'smile', brows: 'flat', item: 'clip' },
  holdT: { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [226, 242], [236, 286]], mouth: 'smile', brows: 'up', item: 'clipSide', tilt: 14 },
  holdD: { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [226, 242], [236, 286]], mouth: 'smile', brows: 'flat', item: 'clipSide', tilt: 14, look: [2.2, 3.4] },
  hold2: { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [226, 242], [236, 286]], mouth: 'smile', brows: 'up', item: 'clipSide' },
  think: { L: [[128, 190], [114, 250], [128, 286]], R: [[192, 190], [214, 238], [176, 158]], mouth: 'flat', brows: 'think' },
  check: { L: [[128, 190], [92, 176], [112, 138]], R: [[192, 190], [228, 176], [208, 138]], mouth: 'smile', brows: 'focus', item: 'bino' },
  check3: { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [244, 184], [210, 136]], mouth: 'smile', brows: 'focus', item: 'binoEye' },
  check2: { L: [[128, 190], [112, 252], [118, 308]], R: [[192, 190], [238, 214], [258, 252]], mouth: 'smile', brows: 'up', item: 'binoSide' },
  rest:  { L: [[128, 190], [126, 250], [146, 286]], R: [[192, 190], [194, 250], [174, 286]], mouth: 'soft', brows: 'soft', eyes: 'closed' },
};
function shade(hex, k) { const n = parseInt(hex.slice(1), 16); const c = [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(v * k)); return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join(''); }
/* rig helpers: a named group with its pivot; numbers to 2 places */
/* the pivot is set with the CSS transform-origin property in a style attribute (art units as px), the form every
   browser with CSS transforms on SVG supports; the SVG2 transform-origin presentation attribute is newer */
const RG = (cls, piv, inner, extra = '') => `<g class="${cls}"${piv ? ` style="transform-origin:${piv.split(' ').map((v) => v + 'px').join(' ')}"` : ''}${extra}>${inner}</g>`;
const n2 = (v) => +(+v).toFixed(2), pt = (q) => `${n2(q[0])} ${n2(q[1])}`;
function arm(p, o, SK, SKD, left = false, rig = null) {
  const [s0, e, h] = p;
  const dx = h[0] - e[0], dy = h[1] - e[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, ang = Math.atan2(uy, ux) * 180 / Math.PI;
  const at = (k) => [h[0] - ux * k, h[1] - uy * k], f = (q) => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`;
  if (rig) return rigArm(p, o, SK, SKD, left, rig, at, f, ang);
  const end = o.cuffs ? at(34) : h, d = `M${s0[0]} ${s0[1]} Q${e[0]} ${e[1]} ${f(end)}`, cap = o.cuffs ? 'butt' : 'round';
  let x = (o.rim ? `<path d="${d}" fill="none" stroke="#9AACCD" stroke-opacity=".55" stroke-width="33" stroke-linecap="${cap}"/>` : '');
  if (o.cuffs) {
    /* sleeve ends square at the cuff; the shoulder end stays round */
    x += `<circle cx="${s0[0]}" cy="${s0[1]}" r="15" fill="${o.jacketD}"/><circle cx="${s0[0]}" cy="${s0[1]}" r="13" fill="${o.jacket}"/>`;
    x += `<path d="M${f(at(10))} L${f(at(30))}" stroke="${SK}" stroke-width="14" stroke-linecap="round"/>`; /* bare wrist */
    x += `<path d="M${f(at(35))} L${f(at(28))}" stroke="${C.shirt}" stroke-width="22" stroke-linecap="butt"/><path d="M${f(at(28.6))} L${f(at(28))}" stroke="#E2D6BD" stroke-width="22" stroke-linecap="butt"/>`; /* shirt cuff */
  }
  x += `<path d="${d}" fill="none" stroke="${o.jacketD}" stroke-width="30" stroke-linecap="${cap}"/>` +
    `<path d="${d}" fill="none" stroke="${o.jacket}" stroke-width="26" stroke-linecap="${cap}"/>` + (o.check ? `<path d="${d}" fill="none" stroke="url(#samCheck)" stroke-width="26" stroke-linecap="${cap}"/>` : '');
  if (o.cuffs) x += `<path d="M${f(at(34))} L${f(at(35.2))}" stroke="${o.jacketD}" stroke-width="30" stroke-linecap="butt"/>`;
  x += `<circle cx="${h[0]}" cy="${h[1]}" r="13.5" fill="${SK}"/><circle cx="${h[0] - 3}" cy="${h[1] - 3}" r="4.5" fill="${SKD}" opacity=".35"/>`;
  if (o.watch && left) {
    /* plain watch on the bare wrist: black band, black face, nothing on it, no brand */
    const w = at(21);
    x += `<g transform="translate(${f(w)}) rotate(${(ang + 90).toFixed(1)})">` +
      `<rect x="-9.5" y="-3.4" width="19" height="6.8" rx="3" fill="#161616"/>` +
      `<rect x="-6.2" y="-7.2" width="12.4" height="14.4" rx="4" fill="#0B0B0B" stroke="#3A3A3A" stroke-width="1.3"/></g>`;
  }
  return x;
}
/* The same arm with a shoulder, an elbow and a wrist. The sleeve curve M s Q e end is split at t = 0.5 into two
   quadratics that trace exactly the same curve: s Q (s+e)/2 to m, and m Q (e+end)/2 to end. Both halves keep butt caps,
   so at rest they meet on one line; a dark disc (r 15, under the upper arm's light stroke) and a light disc (r 13, over
   the forearm) sit at the elbow inside the sleeve, invisible at rest, and fill the joint when the forearm turns.
   The wrist and shirt cuff are drawn first inside the forearm, as before (under the sleeve). */
function rigArm(p, o, SK, SKD, left, rig, at, f, ang) {
  const [s0, e, h] = p, S = rig.side, cap = o.cuffs ? 'butt' : 'round';
  const end = (o.cuffs ? at(34) : h).map((v) => +v.toFixed(1));
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], m1 = mid(s0, e), m2 = mid(e, end), m = mid(m1, m2);
  const dU = `M${s0[0]} ${s0[1]} Q${pt(m1)} ${pt(m)}`, dF = `M${pt(m)} Q${pt(m2)} ${pt(end)}`;
  const st = (d, c, w) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="${cap}"/>`;
  let up = '', fo = '', back = '';
  if (o.cuffs) {
    up += `<circle cx="${s0[0]}" cy="${s0[1]}" r="15" fill="${o.jacketD}"/><circle cx="${s0[0]}" cy="${s0[1]}" r="13" fill="${o.jacket}"/>`;
    /* wrist and shirt cuff: in the forearm's back layer, under its outline, in the approved order */
    back += `<path d="M${f(at(10))} L${f(at(30))}" stroke="${SK}" stroke-width="14" stroke-linecap="round"/>`;
    back += `<path d="M${f(at(35))} L${f(at(28))}" stroke="${C.shirt}" stroke-width="22" stroke-linecap="butt"/><path d="M${f(at(28.6))} L${f(at(28))}" stroke="#E2D6BD" stroke-width="22" stroke-linecap="butt"/>`;
  }
  /* the forearm's dark outline sits in a back layer (s-fore? s-fd: same class, so it moves with the forearm) drawn
     before the upper arm's fill, so at rest the order is the approved one (both outlines, then both fills) and in a bend
     the upper sleeve's fill covers the forearm's outline: no crease inside the elbow at any angle. The discs fill the
     outer side of the joint. */
  up += st(dU, o.jacketD, 30) + `<circle cx="${n2(m[0])}" cy="${n2(m[1])}" r="15" fill="${o.jacketD}"/>` +
    RG(`s-fore${S} s-fd`, pt(m), back + st(dF, o.jacketD, 30)) + st(dU, o.jacket, 26);
  fo += st(dF, o.jacket, 26) + `<circle cx="${n2(m[0])}" cy="${n2(m[1])}" r="13" fill="${o.jacket}"/>`;
  if (o.cuffs) fo += `<path d="M${f(at(34))} L${f(at(35.2))}" stroke="${o.jacketD}" stroke-width="30" stroke-linecap="butt"/>`;
  fo += RG(`s-hand${S}`, pt(at(20)), `<circle cx="${h[0]}" cy="${h[1]}" r="13.5" fill="${SK}"/><circle cx="${h[0] - 3}" cy="${h[1] - 3}" r="4.5" fill="${SKD}" opacity=".35"/>`);
  if (o.watch && left) {
    const w = at(21);
    fo += `<g transform="translate(${f(w)}) rotate(${(ang + 90).toFixed(1)})">` +
      `<rect x="-9.5" y="-3.4" width="19" height="6.8" rx="3" fill="#161616"/>` +
      `<rect x="-6.2" y="-7.2" width="12.4" height="14.4" rx="4" fill="#0B0B0B" stroke="#3A3A3A" stroke-width="1.3"/></g>`;
  }
  fo += rig.prop || '';
  rig.out = { shoulder: [s0[0], s0[1]], elbow: [n2(m[0]), n2(m[1])], wrist: at(20).map(n2), hand: [h[0], h[1]] };
  return RG(`s-arm${S}`, `${s0[0]} ${s0[1]}`, up + RG(`s-fore${S}`, pt(m), fo));
}
function sam2({ option = 'A', pose = 'wave', size = 320, crop = 'full', skin, sep = true, dark = '', ov = {}, rig = false, rows = 2 } = {}) {
  const SK = skin || ov.skin || OPT[option].skin || C.skin, SKD = shade(SK, 0.86);
  const o0 = Object.assign({}, OPT[option], ov), o = dark === 'lift' ? Object.assign({}, o0, { jacket: '#2E4C78', jacketD: '#24406A' }) : dark === 'rim' ? Object.assign({}, o0, { rim: true }) : o0; P = POSES[pose], cx = 160, vb = crop === 'bust' ? (o0.head ? '70 14 180 180' : '70 30 180 180') : '0 0 320 480', ar = crop === 'bust' ? 1 : 1.5;
  /* rig mode: decorative by default (sam-live.js gives role and name only when the page sets data-label) */
  let s = `<svg xmlns="http://www.w3.org/2000/svg"${rig ? ' class="sam-rig"' : ''} viewBox="${vb}" width="${size}" height="${size * ar}"${rig ? ' aria-hidden="true" focusable="false"' : ' role="img" aria-label="Sam, the Steady Path character"'}>`;
  /* rig mode: wrap everything drawn since mark i in a named group with its pivot (no-op when rig is off) */
  const W = (i, cls, piv) => { if (rig) s = s.slice(0, i) + RG(cls, piv, s.slice(i)); };
  const RIG = rig ? {} : null;
  if (o.check) s += `<defs><pattern id="samCheck" patternUnits="userSpaceOnUse" width="17" height="17"><path d="M0 0.6 H17 M0.6 0 V17" stroke="${o.checkColor || '#E8853A'}" stroke-opacity="${o.checkOp || 0.38}" stroke-width="1.2" fill="none"/><path d="M0 8.9 H17" stroke="${o.checkColor || '#E8853A'}" stroke-opacity="${(o.checkOp || 0.38) * 0.5}" stroke-width=".8"/></pattern></defs>`;
  let i0 = s.length;
  s += `<ellipse cx="${cx}" cy="458" rx="78" ry="11" fill="${C.midnight}" opacity=".12"/>`;
  W(i0, 's-shadow', '160 458');
  const iFig = s.length;
  // legs
  i0 = s.length;
  s += `<path d="M138 330 L134 432" stroke="${o.trouserD || C.trouserD}" stroke-width="32" stroke-linecap="round"/><path d="M138 330 L134 432" stroke="${o.trouser || C.trouser}" stroke-width="28" stroke-linecap="round"/>`;
  W(i0, 's-legL', '138 330'); i0 = s.length;
  s += `<path d="M182 330 L186 432" stroke="${o.trouserD || C.trouserD}" stroke-width="32" stroke-linecap="round"/><path d="M182 330 L186 432" stroke="${o.trouser || C.trouser}" stroke-width="28" stroke-linecap="round"/>`;
  W(i0, 's-legR', '182 330');
  // sneakers
  if (o.hightop) {
    const shoe = (x, dir) => `<g transform="translate(${x} 430) scale(${dir * 1.12} 1.12)">` +
      `<path d="M-15 -20 Q-15 -27 -8 -27 L5 -27 Q8 -13 14 -5 Q28 1 31 10 L31 13 L-15 13 Z" fill="#FBFAF6" stroke="${C.midnight}" stroke-width="2" stroke-linejoin="round"/>` +
      `<path d="M17 -1 Q29 3 31 10 L31 13 L15 13 Q13 5 17 -1 Z" fill="${C.navy}"/>` +
      `<path d="M-15 -8 L-5 -8 Q0 2 -3 13 L-15 13 Z" fill="${C.navy}"/>` +
      `<path d="M-1 6 L13 -4 L17 1 L3 10 Z" fill="${C.gold}" stroke="${C.midnight}" stroke-width="1.2" stroke-linejoin="round"/>` +
      `<path d="M-15 -20 Q-15 -27 -8 -27 L5 -27 L5.6 -22 L-15 -16 Z" fill="${C.gold}"/>` +
      `<path d="M2 -20 L8 -18 M4 -14 L10 -12 M7 -8 L13 -6.5" stroke="${C.goldD}" stroke-width="2" stroke-linecap="round"/>` +
      `<path d="M-15 -20 Q-15 -27 -8 -27 L5 -27 Q8 -13 14 -5 Q28 1 31 10 L31 13 L-15 13 Z" fill="none" stroke="${C.midnight}" stroke-width="2" stroke-linejoin="round"/>` +
      `<rect x="-17" y="11" width="50" height="8" rx="3.5" fill="#FBFAF6" stroke="${C.midnight}" stroke-width="1.6"/>` +
      `<rect x="-17" y="18" width="50" height="3.6" rx="1.8" fill="${C.navy}"/></g>`;
    i0 = s.length; s += shoe(134, -1); W(i0, 's-shoeL', '134 452');
    i0 = s.length; s += shoe(186, 1); W(i0, 's-shoeR', '186 452');
  } else if (o.sporty) {
    const shoe = (x, dir) => `<g transform="translate(${x} 431) scale(${dir * 1.12} 1.12)">` +
      `<path d="M-15 -3 Q-15 -10 -8 -10 L3 -10 Q9 -4 17 -1 Q29 3 31 11 L31 13 L-15 13 Z" fill="${C.gold}" stroke="${C.midnight}" stroke-width="2" stroke-linejoin="round"/>` +
      `<path d="M19 1 Q29 4 31 11 L31 13 L18 13 Q16 6 19 1 Z" fill="#F0CC6A" stroke="${C.midnight}" stroke-width="1.6" stroke-linejoin="round"/>` +
      `<path d="M-15 -3 L-10 -3 L-10 11 L-15 11 Z" fill="${C.navy}"/>` +
      `<path d="M-13 8 Q6 5 24 9" stroke="${C.navy}" stroke-width="2.2" fill="none" stroke-linecap="round"/>` +
      `<path d="M1 -8 L5 -2 M5 -9 L9 -3 M9 -7 L13 -1.5" stroke="${C.midnight}" stroke-width="1.6" stroke-linecap="round"/>` +
      `<rect x="-17" y="12" width="50" height="7" rx="3.5" fill="#F7F3EA" stroke="${C.midnight}" stroke-width="1.6"/>` +
      `<path d="M-14 19.5 L30 19.5" stroke="#CDBFA6" stroke-width="2" stroke-linecap="round"/></g>`;
    s += shoe(134, -1) + shoe(186, 1);
  } else {
  for (const [x, dir] of [[130, -1], [190, 1]]) {
    s += `<path d="M${x - 18} 446 q0 -16 ${18} -18 q${22 * dir > 0 ? 24 : 6} 2 ${30 * (dir > 0 ? 1 : 0.4)} 14 q2 6 -6 6 Z" fill="${o.goldShoes ? C.gold : C.teal}"${o.goldShoes ? ` stroke="${C.midnight}" stroke-width="2"` : ''}/>`;
  }
  s += `<rect x="110" y="444" width="44" height="7" rx="3.5" fill="${C.sole}"/><rect x="166" y="444" width="46" height="7" rx="3.5" fill="${C.sole}"/>`;
  s += `<path d="M114 438 q20 -8 36 0" stroke="${o.goldShoes ? C.goldD : C.tealD}" stroke-width="3" fill="none" opacity=".6"/><path d="M170 438 q20 -8 36 0" stroke="${o.goldShoes ? C.goldD : C.tealD}" stroke-width="3" fill="none" opacity=".6"/>`;
  }
  if (o.hood) s += `<path d="M108 204 Q98 150 128 128 Q160 112 192 128 Q222 150 212 204 Q160 190 108 204 Z" fill="${o.jacketD}"/><path d="M116 200 Q108 156 134 138 Q160 124 186 138 Q212 156 204 200" fill="none" stroke="${o.jacket}" stroke-width="7"/>`;
  const iUp = s.length;
  // back arm first when it crosses the body
  const behind = pose === 'hold' || pose === 'rest';
  if (!behind) s += arm(P.L, o, SK, SKD, false, RIG && (RIG.L = { side: 'L' }));
  i0 = s.length;
  // torso / jacket
  const hem = o.hem || (o.coat ? 372 : 338);
  if (o.puffer) {
    s += `<path d="M112 196 Q160 172 208 196 Q220 210 218 240 L220 ${hem + 6} Q160 ${hem + 18} 100 ${hem + 6} L102 240 Q100 210 112 196 Z" fill="${o.jacket}"/>`;
    for (const y of [222, 252, 282, 312]) s += `<path d="M104 ${y} Q160 ${y + 9} 216 ${y}" stroke="${o.jacketD}" stroke-width="3" fill="none"/>`;
    s += `<path d="M160 196 L160 ${hem + 14}" stroke="${C.midnight}" stroke-width="2.5" opacity=".5"/>`;
    s += `<path d="M138 186 Q160 200 182 186 L184 200 Q160 214 136 200 Z" fill="${o.jacketD}"/>`;
  } else if (o.neutral) s += `<path d="M122 192 Q160 180 198 192 Q210 200 208 226 L214 ${hem} Q160 ${hem + 12} 106 ${hem} L112 226 Q110 200 122 192 Z" fill="${o.jacket}"/>`;
  else s += `<path d="M118 196 Q160 176 202 196 L210 ${hem} Q160 ${hem + 10} 110 ${hem} Z" fill="${o.jacket}"${o.rim ? ' stroke="#9AACCD" stroke-opacity=".55" stroke-width="3"' : ''}/>` + (o.check ? `<path d="M118 196 Q160 176 202 196 L210 ${hem} Q160 ${hem + 10} 110 ${hem} Z" fill="url(#samCheck)"/>` : '');
  s += `<path d="M160 190 L160 ${hem + 4}" stroke="${o.jacketD}" stroke-width="2.5"/>`;
  // shirt V and lapels
  s += `<path d="M146 190 L160 238 L174 190 Z" fill="${C.shirt}"/>`;
  if (o.puffer) {} else if (o.neutral) s += `<path d="M146 190 Q150 222 160 240 L156 250 Q140 226 140 196 Z" fill="${o.jacketD}"/><path d="M174 190 Q170 222 160 240 L164 250 Q180 226 180 196 Z" fill="${o.jacketD}"/>`;
  else s += `<path d="M144 190 L160 240 L150 262 L134 214 Z" fill="${o.jacketD}"/><path d="M176 190 L160 240 L170 262 L186 214 Z" fill="${o.jacketD}"/>`;
  if (o.pocket) s += `<path d="M178 232 L198 230" stroke="${o.jacketD}" stroke-width="3" stroke-linecap="round"/><path d="M181 232 L184 223 L188 229 L191 222 L195 231 Z" fill="${C.gold}" stroke="${C.goldD}" stroke-width="1.2" stroke-linejoin="round"/>`;
  if (!o.puffer) s += `<circle cx="160" cy="276" r="3.2" fill="${C.goldD}"/><circle cx="160" cy="300" r="3.2" fill="${C.goldD}"/>`;
  if (o.puffer) {} else if (o.coat) s += `<path d="M118 300 L136 300 M184 300 L202 300" stroke="${o.jacketD}" stroke-width="3" stroke-linecap="round"/>`;
  else s += `<path d="M126 286 L144 286 M176 286 L194 286" stroke="${o.jacketD}" stroke-width="3" stroke-linecap="round"/>`;
  W(i0, 's-torso', '160 318');
  // neck
  i0 = s.length;
  s += `<rect x="150" y="160" width="20" height="30" rx="8" fill="${SKD}"/>`;
  W(i0, 's-neck', '160 190'); i0 = s.length;
  // scarf (wrap + tail)
  if (o.bow) {
    s += `<path d="M146 178 L160 192 L174 178 L176 188 L160 200 L144 188 Z" fill="${C.shirt}"/>`;
    s += `<path d="M160 190 L142 180 L142 200 Z" fill="${C.gold}" stroke="${C.midnight}" stroke-width="2.2" stroke-linejoin="round"/><path d="M160 190 L178 180 L178 200 Z" fill="${C.gold}" stroke="${C.midnight}" stroke-width="2.2" stroke-linejoin="round"/><rect x="155" y="185" width="10" height="10" rx="3" fill="${C.goldD}" stroke="${C.midnight}" stroke-width="2"/>`;
  } else {
  s += `<path d="M132 186 Q160 204 188 186 Q190 174 182 170 Q160 184 138 170 Q130 174 132 186 Z" fill="${C.coral}"/>`;
  s += `<path d="M172 190 q8 26 -2 52 l14 2 q10 -28 0 -54 Z" fill="${C.coralD}"/><path d="M170 240 l14 2" stroke="${C.coral}" stroke-width="4"/>`;
  }
  W(i0, 's-bow', '160 190');
  // head (scaled up for readability at small sizes)
  const iHead = s.length;
  s += `<g transform="translate(160 166) scale(${o.head || 1.18}) translate(-160 -166)">`;
  i0 = s.length;
  s += `<ellipse cx="117" cy="124" rx="7" ry="10" fill="${SKD}"/><ellipse cx="203" cy="124" rx="7" ry="10" fill="${SKD}"/>`;
  if (o.ears) s += `<path d="M118 118 q-3 6 0 12" stroke="${shade(SK, 0.74)}" stroke-width="2.2" fill="none" stroke-linecap="round"/><path d="M202 118 q3 6 0 12" stroke="${shade(SK, 0.74)}" stroke-width="2.2" fill="none" stroke-linecap="round"/>`;
  W(i0, 's-ears', '160 124'); i0 = s.length;
  if (o.neutral) s += `<path d="M160 70 C 198 70 205 98 204 124 C 203 150 184 166 160 166 C 136 166 117 150 116 124 C 115 98 122 70 160 70 Z" fill="${SK}"/>`;
  else s += `<path d="M160 70 C 196 70 204 96 204 122 C 204 150 186 168 160 168 C 134 168 116 150 116 122 C 116 96 124 70 160 70 Z" fill="${SK}"/>`;
  W(i0, 's-face', '160 124'); i0 = s.length;
  if (o.comb && o.hairTwo) {
    s += `<path d="M117 120 C 110 90 117 64 138 54 C 156 45 184 44 199 53 L 216 55 L 205 64 L 221 70 L 207 78 C 209 88 207 100 206 112 C 201 99 194 92 183 92 C 170 93 158 99 147 97 C 140 96 136 92 138 88 C 130 96 123 107 117 120 Z" fill="${C.hair}"/>`;
    s += `<path d="M138 62 C 156 52 182 51 197 58" stroke="#4A4038" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M146 72 C 166 63 188 64 202 72" stroke="#3E352E" stroke-width="2.2" fill="none" stroke-linecap="round"/><path d="M150 84 C 166 78 184 79 196 85" stroke="#3E352E" stroke-width="2" fill="none" stroke-linecap="round"/>`;
  } else if (o.comb && o.hairLow) {
    s += `<path d="M117 120 C 110 90 117 64 138 54 C 156 45 184 44 199 53 C 208 58 210 72 208 82 L 219 90 L 206 95 L 206 112 C 201 99 194 92 183 92 C 170 93 158 99 147 97 C 140 96 136 92 138 88 C 130 96 123 107 117 120 Z" fill="${C.hair}"/>`;
    s += `<path d="M138 62 C 156 52 182 51 197 58" stroke="#4A4038" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M146 72 C 166 63 188 64 202 72" stroke="#3E352E" stroke-width="2.2" fill="none" stroke-linecap="round"/><path d="M150 84 C 166 78 184 79 196 85" stroke="#3E352E" stroke-width="2" fill="none" stroke-linecap="round"/>`;
  } else if (o.comb && o.hairOne) {
    s += `<path d="M117 120 C 110 90 117 64 138 54 C 158 44 188 42 204 50 C 213 54 219 52 223 45 C 225 58 217 67 207 69 C 210 81 208 98 206 112 C 201 99 194 92 183 92 C 170 93 158 99 147 97 C 140 96 136 92 138 88 C 130 96 123 107 117 120 Z" fill="${C.hair}"/>`;
    s += `<path d="M138 62 C 158 51 186 50 203 58" stroke="#4A4038" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M146 74 C 168 65 190 66 204 76" stroke="#3E352E" stroke-width="2.2" fill="none" stroke-linecap="round"/>`;
  } else if (o.comb && o.hairFlick) {
    s += `<path d="M117 120 C 110 90 117 64 138 54 C 156 45 184 44 199 53 L 216 55 L 205 64 L 221 70 L 207 78 L 218 89 L 205 94 L 206 112 C 201 99 194 92 183 92 C 170 93 158 99 147 97 C 140 96 136 92 138 88 C 130 96 123 107 117 120 Z" fill="${C.hair}"/>`;
    s += `<path d="M138 62 C 156 52 182 51 197 58" stroke="#4A4038" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M146 72 C 166 63 188 64 202 72" stroke="#3E352E" stroke-width="2.2" fill="none" stroke-linecap="round"/><path d="M150 84 C 166 78 184 79 196 85" stroke="#3E352E" stroke-width="2" fill="none" stroke-linecap="round"/>`;
  } else if (o.comb && o.hairSwoosh) {
    s += `<path d="M117 119 C 111 86 126 60 152 56 C 178 52 202 62 207 86 C 209 96 207 106 204 113 C 201 100 195 93 185 94 C 168 97 152 91 140 89 C 131 96 124 107 117 119 Z" fill="${C.hair}"/>`;
    s += `<path d="M143 66 C 162 57 186 59 199 72 C 185 65 163 64 146 72 Z" fill="#3A322C"/>`;
    s += `<path d="M140 68 Q136 79 138 88" stroke="${SKD}" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
  } else if (o.comb && o.fullHair) {
    s += o.hairline2 ? `<path d="M117 119 C 111 88 122 66 138 58 C 148 44 172 38 190 46 C 206 54 212 80 204 112 C 200 98 192 88 178 84 C 162 80 147 83 139 90 C 131 97 124 107 117 119 Z" fill="${C.hair}"/>`
      : `<path d="M118 116 C 113 88 122 66 138 58 C 148 44 172 38 190 46 C 206 54 212 80 204 112 C 200 98 192 88 178 84 C 160 80 142 84 134 94 L 132 110 C 126 104 121 108 118 116 Z" fill="${C.hair}"/>`;
    s += `<path d="M144 58 C 158 46 182 44 196 56 C 182 52 162 54 148 64 Z" fill="#3A322C"/><path d="M156 52 C 170 46 186 48 194 58" stroke="#4A4038" stroke-width="2" fill="none" stroke-linecap="round"/><path d="M150 62 C 166 56 184 58 198 70" stroke="#3A322C" stroke-width="2" fill="none" stroke-linecap="round"/>`;
    s += `<path d="${o.hairline2 ? 'M140 68 Q136 79 137 88' : 'M139 68 Q134 88 133 106'}" stroke="${SKD}" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
  } else if (o.comb) {
    s += `<path d="M118 116 C 114 84 134 64 162 64 C 192 64 208 84 203 114 C 200 100 192 90 178 86 C 160 82 142 86 134 96 L 132 110 C 126 104 121 108 118 116 Z" fill="${C.hair}"/>`;
    s += `<path d="M136 72 C 156 66 186 70 200 92 C 186 80 164 76 140 82 Z" fill="#3A322C"/>`;
    s += `<path d="M138 80 Q134 92 133 106" stroke="${SKD}" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
  } else if (o.hair) s += `<path d="M118 112 C 116 80 136 64 162 64 C 190 64 206 82 202 112 C 196 96 184 88 166 90 C 150 92 136 88 128 98 C 124 102 120 106 118 112 Z" fill="${C.hair}"/>`;
  W(i0, 's-hair', '160 90'); i0 = s.length;
  // eyes
  if (P.look) s += `<g transform="translate(${P.look[0]} ${P.look[1]})">`;
  if (P.eyes === 'closed' && o.bigEyes) s += `<path d="M137 125 q9 7 18 0 M165 125 q9 7 18 0" stroke="${C.midnight}" stroke-width="3.8" fill="none" stroke-linecap="round"/>`;
  else if (P.eyes === 'closed') s += `<path d="M138 124 q8 6 16 0 M166 124 q8 6 16 0" stroke="${C.midnight}" stroke-width="3.6" fill="none" stroke-linecap="round"/>`;
  else if (o.bigEyes && rig) {
    /* the same six shapes, grouped per eye (they do not overlap, so the order change draws the same pixels) */
    const eye = (x) => `<ellipse cx="${x}" cy="124" rx="${o.bigEyes * (o.roundEyes ? 7.5 : 6.6)}" ry="${o.bigEyes * (o.roundEyes ? 7.5 : 8.6)}" fill="${C.midnight}"/><circle cx="${x + o.bigEyes * 2.2}" cy="${124 - o.bigEyes * 3.4}" r="${o.bigEyes * 2.6}" fill="#fff"/><circle cx="${x - o.bigEyes * 1.6}" cy="${124 + o.bigEyes * 3.6}" r="1.1" fill="#fff" opacity=".7"/>`;
    s += RG('s-eyeL', '146 124', eye(146)) + RG('s-eyeR', '174 124', eye(174));
  }
  else if (o.bigEyes) s += `<ellipse cx="146" cy="124" rx="${o.bigEyes * (o.roundEyes ? 7.5 : 6.6)}" ry="${o.bigEyes * (o.roundEyes ? 7.5 : 8.6)}" fill="${C.midnight}"/><ellipse cx="174" cy="124" rx="${o.bigEyes * (o.roundEyes ? 7.5 : 6.6)}" ry="${o.bigEyes * (o.roundEyes ? 7.5 : 8.6)}" fill="${C.midnight}"/><circle cx="${146 + o.bigEyes * 2.2}" cy="${124 - o.bigEyes * 3.4}" r="${o.bigEyes * 2.6}" fill="#fff"/><circle cx="${174 + o.bigEyes * 2.2}" cy="${124 - o.bigEyes * 3.4}" r="${o.bigEyes * 2.6}" fill="#fff"/><circle cx="${146 - o.bigEyes * 1.6}" cy="${124 + o.bigEyes * 3.6}" r="1.1" fill="#fff" opacity=".7"/><circle cx="${174 - o.bigEyes * 1.6}" cy="${124 + o.bigEyes * 3.6}" r="1.1" fill="#fff" opacity=".7"/>`;
  else s += `<ellipse cx="146" cy="124" rx="5" ry="6.5" fill="${C.midnight}"/><ellipse cx="174" cy="124" rx="5" ry="6.5" fill="${C.midnight}"/><circle cx="147.6" cy="121.6" r="1.7" fill="#fff"/><circle cx="175.6" cy="121.6" r="1.7" fill="#fff"/>`;
  if (P.look) s += `</g>`;
  W(i0, 's-eyes', '160 124');
  if (rig && P.eyes !== 'closed' && o.bigEyes) {
    /* eyelids: skin over each eye with the closed-eye line at the lower edge; zero height at rest (scale 1 0 about the top) */
    const r = n2(o.bigEyes * (o.roundEyes ? 7.5 : 6.6) + 2.6), top = n2(124 - r);
    const lid = (x) => `<ellipse cx="${x}" cy="124" rx="${r}" ry="${r}" fill="${SK}"/><path d="M${x - 8} 125 q8 6 16 0" stroke="${C.midnight}" stroke-width="3.4" fill="none" stroke-linecap="round"/>`;
    s += RG('s-lids', `160 ${top}`, lid(146) + lid(174), ' transform="scale(1 0)"');
    /* happy squint: the lower lids rise (skin from below, its top edge an upward curve); zero height at rest */
    s += RG('s-squint', '160 136.8', [146, 174].map((x) => `<ellipse cx="${x}" cy="130" rx="9" ry="6.8" fill="${SK}"/>`).join(''), ' transform="scale(1 0)"');
  }
  i0 = s.length;
  // brows
  const B = { up: ['M137 109 q9 -5 18 -1', 'M165 108 q9 -4 18 1'], flat: ['M137 111 l18 -2', 'M165 109 l18 2'], think: ['M137 112 l18 -4', 'M165 106 q9 -3 18 2'],
    focus: ['M137 111 l18 2', 'M165 113 l18 -2'], soft: ['M138 112 q8 -3 16 0', 'M166 112 q8 -3 16 0'] }[P.brows];
  const brow = (d) => `<path${o.bigEyes ? ` transform="translate(0 ${-3 - Math.max(0, o.bigEyes - 1) * 12})"` : ''} d="${d}" stroke="${C.hair}" stroke-width="${o.neutral ? 3.2 : 4}" fill="none" stroke-linecap="round"/>`;
  /* rig: each brow its own group (they do not touch, so two paths draw the same pixels as one) */
  s += rig ? RG('s-browL', '146 106', brow(B[0])) + RG('s-browR', '174 106', brow(B[1])) : brow(`${B[0]} ${B[1]}`);
  W(i0, 's-brows', '160 106'); i0 = s.length;
  if (o.beard) {
    /* short trimmed beard: a band along the jaw and chin, mouth fully clear */
    s += `<path fill="${C.hair}" opacity=".92" d="M117 128 C 118 152 136 168 160 168 C 184 168 202 152 203 128 C 200 136 196 146 188 152 C 180 159 170 161 160 161 C 150 161 140 159 132 152 C 124 146 120 136 117 128 Z"/>`;
    s += `<path d="${o.mouthFix ? 'M147 143.3 Q160 138.6 173 143.3' : 'M149 143.5 Q160 139 171 143.5'}" stroke="${C.hair}" stroke-width="3.6" fill="none" stroke-linecap="round"/>`;
    /* mustache joined to the beard around the outside of the mouth corners (circle beard); the mouth itself stays clear */
    s += o.mouthFix ? `<path d="M146 141.6 Q136.5 143.5 135 157 L140.5 156.2 Q141.6 147.4 147.2 145.4 Z" fill="${C.hair}" opacity=".92"/><path d="M174 141.6 Q183.5 143.5 185 157 L179.5 156.2 Q178.4 147.4 172.8 145.4 Z" fill="${C.hair}" opacity=".92"/>`
      : `<path d="M150 141.6 Q140.5 143.5 139 157 L144.5 156.2 Q145.6 147.4 151.2 145.4 Z" fill="${C.hair}" opacity=".92"/><path d="M170 141.6 Q179.5 143.5 181 157 L175.5 156.2 Q174.4 147.4 168.8 145.4 Z" fill="${C.hair}" opacity=".92"/>`;
  }
  W(i0, 's-beard', '160 150'); i0 = s.length;
  // cheeks, nose, mouth
  if (!o.beard) s += `<circle cx="136" cy="140" r="7" fill="${C.coral}" opacity=".22"/><circle cx="184" cy="140" r="7" fill="${C.coral}" opacity=".22"/>`;
  s += `<path d="M160 128 q-4 10 2 12" stroke="${SKD}" stroke-width="2.6" fill="none" stroke-linecap="round"/>`;
  W(i0, 's-nose', '160 134'); i0 = s.length;
  const MF = { smile: `<path d="M151 149 q9 8 18 0" stroke="${C.midnight}" stroke-width="3.2" fill="none" stroke-linecap="round"/>`,
    open: `<path d="M150 147 q10 14 20 0 Z" fill="${C.midnight}"/><path d="M154 152 q6 4 12 0" fill="${C.coral}"/>`,
    flat: `<path d="M152 150 q8 2.5 16 -1" stroke="${C.midnight}" stroke-width="3" fill="none" stroke-linecap="round"/>`,
    soft: `<path d="M153 149 q7 5 14 0" stroke="${C.midnight}" stroke-width="2.8" fill="none" stroke-linecap="round"/>` };
  const M = o.mouthFix ? MF : { smile: `<path d="M148 147 q12 10 24 0" stroke="${C.midnight}" stroke-width="3.4" fill="none" stroke-linecap="round"/>`,
    open: `<path d="M147 145 q13 16 26 0 Z" fill="${C.midnight}"/><path d="M152 151 q8 5 16 0" fill="${C.coral}"/>`,
    flat: `<path d="M150 149 q10 3 20 -1" stroke="${C.midnight}" stroke-width="3.2" fill="none" stroke-linecap="round"/>`,
    soft: `<path d="M151 148 q9 6 18 0" stroke="${C.midnight}" stroke-width="3" fill="none" stroke-linecap="round"/>` }[P.mouth];
  s += M[P.mouth] || M;
  if (rig) {
    /* the approved mouth (s-m0) and four more, hidden at rest (opacity 0), for expression during a move */
    W(i0, 's-m0', '160 149');
    const ln = (d, w) => `<path d="${d}" stroke="${C.midnight}" stroke-width="${w}" fill="none" stroke-linecap="round"/>`;
    s += RG('s-mSmile', '160 150', ln('M150.5 148 q9.5 9.5 19 0', 3.2), ' opacity="0"') +
      RG('s-mBig', '160 150', `<path d="M148.5 146.5 q11.5 17 23 0 Z" fill="${C.midnight}"/><path d="M153.5 153 q6.5 4.6 13 0" fill="${C.coral}"/>`, ' opacity="0"') +
      RG('s-mO', '160 151', `<ellipse cx="160" cy="151" rx="3.4" ry="4.2" fill="${C.midnight}"/>`, ' opacity="0"') +
      RG('s-mSide', '160 150', ln('M153 151.5 q6 -0.6 13.5 -3.4', 3), ' opacity="0"');
  }
  W(i0, 's-mouth', '160 149'); i0 = s.length;
  if (o.glasses && o.bigEyes && P.item !== 'bino') s += `<rect x="132.5" y="${124 - 11.5 * Math.max(1, o.bigEyes)}" width="27" height="${23 * Math.max(1, o.bigEyes)}" rx="8" fill="#DCE8FB" fill-opacity=".18" stroke="${C.midnight}" stroke-width="2.8"/><rect x="160.5" y="${124 - 11.5 * Math.max(1, o.bigEyes)}" width="27" height="${23 * Math.max(1, o.bigEyes)}" rx="8" fill="#DCE8FB" fill-opacity=".18" stroke="${C.midnight}" stroke-width="2.8"/><path d="M158.5 120 q1.5 -3 3 0" stroke="${C.midnight}" stroke-width="2.6" fill="none"/><path d="M132.5 119 L118 115 M187.5 119 L202 115" stroke="${C.midnight}" stroke-width="2.6" stroke-linecap="round"/>`;
  else if (o.glasses && P.item !== 'bino') s += `<rect x="134" y="114" width="24" height="19" rx="7" fill="#DCE8FB" fill-opacity=".18" stroke="${C.midnight}" stroke-width="2.8"/><rect x="162" y="114" width="24" height="19" rx="7" fill="#DCE8FB" fill-opacity=".18" stroke="${C.midnight}" stroke-width="2.8"/><path d="M158 121 q2 -3 4 0" stroke="${C.midnight}" stroke-width="2.6" fill="none"/><path d="M134 120 L118 116 M186 120 L202 116" stroke="${C.midnight}" stroke-width="2.6" stroke-linecap="round"/>`;
  W(i0, 's-glasses', '160 124');
  // beanie
  if (o.beanie) {
    const top = option === 'C' ? 76 : 62;
    s += `<path d="M118 106 C 116 ${top + 6} 136 ${top - 4} 160 ${top - 4} C 184 ${top - 4} 204 ${top + 6} 202 106 Z" fill="${C.gold}"${sep ? ` stroke="${C.midnight}" stroke-width="2.2"` : ''}/>`;
    if (sep) s += `<path d="M118 110 Q160 122 202 110 L202 106 L118 106 Z" fill="${C.hair}"/>`;
    if (o.neutral) s += `<path d="M117 106 Q114 124 122 136 Q124 120 128 110 Z" fill="${C.hair}"/><path d="M203 106 Q206 124 198 136 Q196 120 192 110 Z" fill="${C.hair}"/>`;
    s += `<rect x="114" y="96" width="92" height="16" rx="8" fill="${C.goldD}"${sep ? ` stroke="${C.midnight}" stroke-width="2.2"` : ''}/>`;
    for (let x = 122; x <= 198; x += 8) s += `<line x1="${x}" y1="99" x2="${x}" y2="109" stroke="${C.gold}" stroke-width="2.2" opacity=".7"/>`;
    s += `<circle cx="166" cy="${top - 10}" r="${13 * o.pom}" fill="${C.coral}"/><circle cx="162" cy="${top - 14}" r="${4 * o.pom}" fill="#fff" opacity=".35"/>`;
  }
  s += `</g>`;
  W(iHead, 's-head', '160 190');
  if (behind) s += arm(P.L, o, SK, SKD, false, RIG && (RIG.L = { side: 'L' }));
  // items held
  if (P.item === 'clip') s += `<rect x="134" y="226" width="54" height="68" rx="6" fill="${C.cream}" stroke="${C.midnight}" stroke-width="3"/><rect x="150" y="220" width="22" height="10" rx="3" fill="${C.goldD}"/><path d="M144 248 l6 6 10 -12 M144 270 l6 6 10 -12" stroke="#1F7A46" stroke-width="3.4" fill="none" stroke-linecap="round"/><path d="M164 250 h16 M164 272 h16" stroke="${C.navy}" stroke-width="3" stroke-linecap="round"/>`;
  if (P.item === 'bino') s += `<g transform="translate(160 124)"><rect x="-40" y="-14" width="34" height="30" rx="10" fill="${C.midnight}"/><rect x="6" y="-14" width="34" height="30" rx="10" fill="${C.midnight}"/><rect x="-8" y="-6" width="16" height="12" rx="4" fill="${C.midnight}"/><circle cx="-23" cy="1" r="9" fill="#9DBDF0"/><circle cx="23" cy="1" r="9" fill="#9DBDF0"/><circle cx="-26" cy="-2" r="3" fill="#fff" opacity=".7"/><circle cx="20" cy="-2" r="3" fill="#fff" opacity=".7"/></g>`;
  i0 = s.length;
  if (P.item === 'binoEye') s += `<g transform="translate(178 111) rotate(-10) translate(23 -1)"><rect x="-40" y="-14" width="34" height="30" rx="10" fill="${C.midnight}"/><rect x="6" y="-14" width="34" height="30" rx="10" fill="${C.midnight}"/><rect x="-8" y="-6" width="16" height="12" rx="4" fill="${C.midnight}"/><circle cx="-23" cy="1" r="9" fill="#9DBDF0"/><circle cx="23" cy="1" r="9" fill="#9DBDF0"/><circle cx="-26" cy="-2" r="3" fill="#fff" opacity=".7"/><circle cx="20" cy="-2" r="3" fill="#fff" opacity=".7"/></g>`;
  if (P.item === 'binoSide') s += `<g transform="translate(${P.R[2][0] + 2} ${P.R[2][1] + 16}) rotate(-6) scale(1.05)"><rect x="-40" y="-14" width="34" height="30" rx="10" fill="${C.midnight}"/><rect x="6" y="-14" width="34" height="30" rx="10" fill="${C.midnight}"/><rect x="-8" y="-6" width="16" height="12" rx="4" fill="${C.midnight}"/><circle cx="-23" cy="1" r="9" fill="#9DBDF0"/><circle cx="23" cy="1" r="9" fill="#9DBDF0"/><circle cx="-26" cy="-2" r="3" fill="#fff" opacity=".7"/><circle cx="20" cy="-2" r="3" fill="#fff" opacity=".7"/></g>`;
  if (P.item === 'mag') s += `<circle cx="276" cy="176" r="18" fill="#DCE8FB" fill-opacity=".6" stroke="${C.midnight}" stroke-width="5"/><path d="M263 190 L250 204" stroke="${C.midnight}" stroke-width="7" stroke-linecap="round"/>`;
  if (P.item === 'binoEye') W(i0, 's-bino', '160 190');
  let clip = '';
  if (P.item === 'clipSide') {
    /* hand on the outer edge, board toward his body, thumb over the front of that edge */
    const [hx, hy] = P.R[2];
    /* rig: the ticks as separate paths (pathLength 1) in one group, so each can draw on and be counted. rows 5 (the
       intake checklist variant, pending owner approval): the same board, five rows evenly spaced, ticks and lines at
       0.62 of the 2-row size. rows 2 is the approved drawing. */
    const tk = (x, y, k, sc) => `<path class="s-tick s-tick${k}" pathLength="1" d="M${x} ${y} l${n2(6 * sc)} ${n2(6 * sc)} ${n2(10 * sc)} ${n2(-12 * sc)}" stroke="#1F7A46" stroke-width="${n2(3.4 * (sc < 1 ? 0.8 : 1))}" fill="none" stroke-linecap="round"/>`;
    const R5 = [0, 1, 2, 3, 4].map((k) => n2(hy - 38 + k * 11.2));
    const ticks = !rig ? `<path d="M${hx - 34} ${hy - 30} l6 6 10 -12 M${hx - 34} ${hy - 8} l6 6 10 -12" stroke="#1F7A46" stroke-width="3.4" fill="none" stroke-linecap="round"/>`
      : RG('s-ticks', '', rows === 5 ? R5.map((c, k) => tk(hx - 34, n2(c - 0.6), k + 1, 0.62)).join('') : [hy - 30, hy - 8].map((y, k) => tk(hx - 34, y, k + 1, 1)).join(''));
    const lines = rig && rows === 5 ? `<path d="${R5.map((c) => `M${hx - 14} ${n2(c + 0.6)} h12`).join(' ')}" stroke="${C.navy}" stroke-width="2.4" stroke-linecap="round"/>`
      : `<path d="M${hx - 14} ${hy - 28} h12 M${hx - 14} ${hy - 6} h12" stroke="${C.navy}" stroke-width="3" stroke-linecap="round"/>`;
    clip = `<g transform="rotate(${P.tilt != null ? P.tilt : -5} ${hx} ${hy})"><rect x="${hx - 44}" y="${hy - 50}" width="50" height="66" rx="6" fill="${C.cream}" stroke="${C.midnight}" stroke-width="3"/><rect x="${hx - 29}" y="${hy - 56}" width="20" height="10" rx="3" fill="${C.goldD}"/>` +
      ticks + lines +
      `<rect x="${hx - 3}" y="${hy - 9}" width="12" height="17" rx="6" fill="${SK}" stroke="${SKD}" stroke-width="1.4"/></g>`;
    if (rig) clip = RG('s-clip', `${hx} ${hy}`, clip);
  }
  if (rig) s += arm(P.R, o, SK, SKD, true, RIG.R = { side: 'R', prop: clip });
  else s += arm(P.R, o, SK, SKD, true) + clip;
  W(iUp, 's-upper', '160 330');
  W(iFig, 's-fig', '160 452');
  if (rig) sam2.lastRig = { L: RIG.L && RIG.L.out, R: RIG.R.out };
  return s + '</svg>';
}
module.exports = { sam2, OPT, POSES };
