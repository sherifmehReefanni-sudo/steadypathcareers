/* The road on the home page (Dec 22, 2026): one road from sunrise to daylight. Scrolling walks it with Sam, and at each stop he does
   what that section is about. It opens at the board he fills in (owner, Dec 23, 2026: the $62,000 that stood here before "doesn't really
   say anything"). The first two sections are that one place: scrolling on steps closer, and he starts to tick the board. Built into assets/road.js by build.mjs. The drawing engine and Sam himself come from assets/sam3d.js, so
   the page loads one copy of each.
   THE PAGE WORKS WITHOUT THIS FILE. Every section is ordinary text over a still picture of its stop (img/road/, made by
   render_road.py). The small script in the page's <head> adds the class "road" to <html> only where the device can draw 3D with its
   graphics chip and the visitor has not asked for less motion, less data or a short window; this file then takes over and adds
   "road-on" once the first frame is drawn. If the 3D view ever fails, both classes go and the page is the plain one again.
   ONE ACTION PER STOP, then he breathes and looks around. After 30 seconds with nothing happening nothing is drawn at all, nor while
   the road is off screen or the tab is hidden. No timers and no polling: one requestAnimationFrame loop that ends itself.
   LIGHT ENOUGH FOR A PHONE (Dec 23, 2026; the README has the numbers, test_road.py holds them): still things that share a place are one
   mesh (pack), shadows are drawn from coarse copies and only when something moves, places far down the road are not drawn, everything is
   sent to the graphics chip before the live road shows (warm), and nothing on the page is measured while it scrolls.
   assets/home.js talks to it through window.SPRoad: check(posting), verdict(ok, then), sample(job), answer(yes).
   window.SAM_SOFT lets the site checks draw without a graphics chip; window.SP_ROAD_HOLD lets them step it by hand. */
import DG from './digits.json';
const me = import.meta.url, q0 = me.split('?')[1] ? '?' + me.split('?')[1] : '', base = me.replace(/[^/]*$/, '');
const html = document.documentElement, $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
/* back to the plain page, at the same place in it (SPLook is in the page itself), with any answer he was about to stamp */
let gone = false, owed = null; const look = window.SPLook, quit = (at) => { if (gone) return; gone = true; window.SPRoad = null; look.plain(at); const o = owed; owed = null; o?.(); };

async function start() {
  const next = () => new Promise((f) => { const c = new MessageChannel(); c.port1.onmessage = f; c.port2.postMessage(0); }); // lets the page answer a tap between two pieces of the setup
  const canvas = $('#roadView'), [E, res] = await Promise.all([import(base + 'sam3d.js' + q0), fetch(base + 'sam3d.bin' + q0), document.fonts ? Promise.all(['800 20px Overpass', '600 20px Overpass', "400 20px 'Abril Fatface'"].map((f) => document.fonts.load(f, '$0Aa'))).catch(() => 0) : 0]); if (!res.ok) throw 0;
  const T = E.T, L = T.MathUtils, { slab } = E, C = (c) => new T.Color(c), V = (...a) => new T.Vector3(...a), ease = (x) => x * x * (3 - 2 * x), damp = (a, b, r, dt) => L.lerp(a, b, 1 - Math.exp(-r * dt)), clamp = L.clamp;
  const D = await E.readParts(res);

  /* ---------- the view ---------- */
  const r = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !window.SAM_SOFT }); r.toneMapping = T.NeutralToneMapping; r.toneMappingExposure = 1.06; r.shadowMap.enabled = true; r.shadowMap.type = T.PCFShadowMap;
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); quit(); });
  const sc = new T.Scene(), pm = new T.PMREMGenerator(r); sc.environment = pm.fromScene(new T.RoomEnvironment(), .05).texture; pm.dispose();
  const key = new T.DirectionalLight('#fff5ea', 2.4), rim = new T.DirectionalLight('#ffb199', 2.2), sky = new T.HemisphereLight('#fff', '#5a5a58', .7), cam = new T.PerspectiveCamera(27, 1, 60, 30000); key.castShadow = true; key.shadow.autoUpdate = false; key.shadow.bias = -.0008; key.shadow.normalBias = 1.6; key.shadow.radius = 5; sc.add(key, key.target, rim, rim.target, sky);
  await next(); const S = E.buildSam(D), hold = new T.Group(), a = new E.Actor(S); hold.add(S.root); sc.add(hold);
  const stops = $$('.stop'), box = $('#road'), W = { w: 1, h: 1, svh: 1, q: 1, tall: false, mx: 0, my: 0, y: scrollY, end: 0 }; let mids = [];
  const dark = () => { const t = html.getAttribute('data-theme'); return t === 'dark' || t !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches; };
  /* the words must fit the window; the page itself checked that before the first paint, and it is checked again with the real letters
     and at every new size. Where they do not fit (a phone on its side, very large text), the page is the plain one */
  const dots = () => { r.setPixelRatio(Math.min(devicePixelRatio || 1, W.w < 700 ? 1.5 : 1.75) * W.q); r.setSize(W.w, W.h, false); };
  function size(at) {
    const f = look.fits(.03); W.w = canvas.clientWidth; W.h = canvas.clientHeight; W.svh = f.svh; W.tall = f.tall; W.foot = f.foot; if (!f.ok) { quit(at); return; }
    const ms = W.w < 700 ? 1024 : 2048; if (key.shadow.mapSize.x !== ms) { key.shadow.mapSize.setScalar(ms); key.shadow.map?.dispose(); key.shadow.map = null; } key.shadow.needsUpdate = true; dots(); cam.aspect = W.w / W.h; cam.updateProjectionMatrix();
    mids = stops.map((s) => s.offsetTop + s.offsetHeight / 2); W.y = scrollY; W.end = box.getBoundingClientRect().bottom + W.y; }
  const reader = () => { const y = W.y + W.svh / 2; // W.y is noted as the page scrolls, so no frame has to ask the page for it
    if (y <= mids[0]) return 0; for (let i = 0; i < mids.length - 1; i++) if (y < mids[i + 1]) return i + (y - mids[i]) / (mids[i + 1] - mids[i]); return mids.length - 1; };

  /* ---------- small helpers ---------- */
  const FINE = innerWidth < 700 ? 2 : 3; // dots per road unit in what is written on things
  const std = (color, o = {}) => new T.MeshStandardMaterial({ color, roughness: .85, ...o });
  const mesh = (p, g, m, pos, o = {}) => { const x = new T.Mesh(g, m); if (pos) x.position.set(...pos); x.castShadow = o.cast ?? true; x.receiveShadow = o.recv ?? true; p.add(x); return x; };
  function print(w, h, draw, k = FINE) { const c = document.createElement('canvas'); c.width = w * k; c.height = h * k; const g = c.getContext('2d'); g.scale(k, k); draw(g, w, h); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; t.redraw = (f) => { g.clearRect(0, 0, w, h); f(g, w, h); t.needsUpdate = true; }; return t; }
  const text = (g, s, x, y, font, fill, align = 'left', max) => { g.font = font; g.fillStyle = fill; g.textAlign = align; g.fillText(s, x, y, max); }, round = (g, x, y, w, h, q) => { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, q) : g.rect(x, y, w, h); };
  const F = (s, w = 800) => `${w} ${s}px Overpass, sans-serif`, P = (s) => `400 ${s}px 'Abril Fatface', serif`, INK = '#17233f', GREEN = '#14713f', RED = '#b52b1a', paper = (w, h, draw) => new T.MeshStandardMaterial({ map: print(w, h, draw), roughness: .78 });
  const X = { cream: std('#fff4de', { roughness: .55 }), navy: std('#1f3358', { roughness: .6 }), red: std('#e5412f', { roughness: .5 }), green: std('#17884f', { roughness: .5 }), steel: std('#cfd6e2', { metalness: .55, roughness: .35 }), wood: std('#8a5a3c') };

  /* everything of one place that never moves on its own, as one mesh; keep: what still moves, glows or changes */
  const solid = E.mat('#fff', { plain: true, fused: true }), pack = (g, keep = [], o) => { const l = [], walk = (x) => { if (keep.includes(x)) return; const m = x.material; if (x.isMesh && m.isMeshStandardMaterial && m !== solid && !m.map && !m.vertexColors && m.side === T.FrontSide) l.push(x); x.children.forEach(walk); }; walk(g); return E.fuse(g, l, solid, o); };

  /* ---------- the hours. Dark mode keeps the road in the evening: the same six stops, each a deeper colour ---------- */
  const H0 = (top, mid, low, sun, key, ki, hemi, env, stars, ink, win) => ({ top: C(top), mid: C(mid), low: C(low), sun: C(sun), key: C(key), ki, hemi, env, stars, ink, win: C(win) });
  const LIGHT = [H0('#1b2158', '#48397c', '#a94f62', '#ffb27a', '#e2c8ee', 1.6, 1.05, .24, .85, 0, '#ffd98a'), H0('#43307c', '#8a3f72', '#b9525a', '#ffc58c', '#ffd9d0', 1.8, 1, .28, .12, 0, '#ffd98a'), H0('#f0a0ae', '#f7bcb8', '#ffe2cd', '#fff0dc', '#ffeade', 2.1, .98, .34, 0, 1, '#ffe2a8'),
    H0('#f3ab3e', '#fcc668', '#ffedbd', '#fff6d8', '#fff0d2', 2.4, .92, .38, 0, 1, '#ffeab8'), H0('#86c8f0', '#bfe4f6', '#fff3d6', '#fff0b8', '#fff3e0', 2.5, .9, .42, 0, 1, '#8fb2cf'), H0('#58afe8', '#a4d9f6', '#eaf8ff', '#fff6cf', '#fff5e6', 2.5, .9, .42, 0, 1, '#8fb2cf')];
  const DARK = [H0('#0b1030', '#262456', '#8a4a66', '#ffa87a', '#c0b8f4', 1.15, .95, .18, 1, 0, '#ffd98a'), H0('#1f1a4a', '#512c5c', '#a4545a', '#ffb884', '#dcc0e4', 1.3, .9, .2, .5, 0, '#ffd98a'), H0('#3a1838', '#6d2f50', '#95464f', '#ffd0a8', '#ffc9bd', 1.3, .9, .2, .5, 0, '#ffd98a'),
    H0('#3d1f10', '#7a4514', '#a5631f', '#ffe2a0', '#ffdca8', 1.4, .9, .2, .4, 0, '#ffd98a'), H0('#0d2742', '#1d4f70', '#467a80', '#f4ead0', '#cfe2ff', 1.3, .95, .2, .5, 0, '#ffd98a'), H0('#0a1c40', '#16427a', '#3f6c9c', '#f4f0dc', '#cddcff', 1.35, .95, .2, .8, 0, '#ffd98a')];
  let HOURS = dark() ? DARK : LIGHT;

  /* ---------- where things stand along the road (his stop, in road units) ---------- */
  const PAY = 10000, GATE = 6000, STAY = 240, AT = [3532, 3464, GATE + (STAY + 158) * .9, PAY, 13150, 16900], END = 17600, OFF = [-52, -52, -274, 0, 0, -214]; // OFF: how far he steps off the road to reach what he works on
  const FLAT = [[3300, 620], [GATE, 1500], [13300, 750], [16700, 1200]], CLEAR = [[-1500, 2100, 2500], [1900, 3950, 2300], [GATE - 2300, GATE + 250, 3400], [GATE + 250, GATE + 1500, 1300], [8000, 11600, 2500], [11900, 14400, 2000], [15000, 18200, 2300]];
  const noise = (x, z) => { const h = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return s - Math.floor(s); }, i = Math.floor(x), j = Math.floor(z), u = ease(x - i), v = ease(z - j); return L.lerp(L.lerp(h(i, j), h(i + 1, j), u), L.lerp(h(i, j + 1), h(i + 1, j + 1), u), v); };
  const level = (x, f) => { let y = f(x); for (const [s, q] of FLAT) { const k = 1 - L.smoothstep(Math.abs(x - s), q, q + 700); if (k > 0) y = L.lerp(y, f(s), k); } return y; };
  const ry = (x) => level(x, (x) => 70 * Math.sin(x * .0009 + .4) + 28 * Math.sin(x * .0023)), rz = (x) => level(x, (x) => 80 * Math.sin(x * .0012));
  const ground = (x, z) => { const d = z - rz(x), b = Math.abs(d), far = L.smoothstep(-d, 520, 1700), fr = L.smoothstep(d, 160, 700); return ry(x) * Math.exp(-((b / 1700) ** 2)) - 5 + far * (noise(x / 900, z / 800) * 330 - 40) + far * noise(x / 330, z / 300) * 60 - fr * 130 + fr * noise(x / 260, z / 260) * 60; };
  const X0 = -1500, X1 = END + 3600, strips = []; await next(); // strips: [mesh, middle, half its length, how far back it goes]
  /* the ground: one sheet, finest where it is seen from close by, drawn in stretches so only the ones in view count */
  { const zs = [3400]; while (zs.at(-1) > -4300) { const z = zs.at(-1); zs.push(z - (z > 1200 ? 240 : z > -900 ? 88 : 130)); } const step = 95, nx = Math.round((X1 - X0) / step), w = nx + 1, n = w * zs.length, P = new Float32Array(n * 3), col = new Float32Array(n * 3), c1 = C('#7f9a4e'), c2 = C('#a8b765'), c3 = C('#5f8054'), c = C('#fff'), g = new T.BufferGeometry(), m = std('#fff', { vertexColors: true, roughness: 1 });
    zs.forEach((z, j) => { for (let i = 0; i < w; i++) { const k = (j * w + i) * 3, x = X0 + i * step, q = noise(x / 420, z / 380); P[k] = x; P[k + 1] = ground(x, z); P[k + 2] = z; c.copy(c1).lerp(q > .5 ? c2 : c3, Math.abs(q - .5) * 1.7); col[k] = c.r; col[k + 1] = c.g; col[k + 2] = c.b; } });
    const quads = (i0, i1) => { const I = []; for (let j = 0; j < zs.length - 1; j++) for (let i = i0; i < i1; i++) { const a = j * w + i; I.push(a, a + 1, a + w, a + 1, a + w + 1, a + w); } return I; }; g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setIndex(quads(0, nx)); g.computeVertexNormals(); const N = g.attributes.normal, pa = g.attributes.position, ca = new T.BufferAttribute(col, 3);
    for (let i = 0; i < nx; i += 12) { const q = new T.BufferGeometry(); q.setAttribute('position', pa); q.setAttribute('normal', N); q.setAttribute('color', ca); q.setIndex(quads(i, Math.min(nx, i + 12))); const x = mesh(sc, q, m, null, { cast: false }); x.frustumCulled = false; strips.push([x, X0 + (i + 6) * step, 6 * step, 4300]); } }
  { const I = [], Q = [], ribbon = (a, b, x0, x1, lift, m) => { const n = Math.max(2, Math.round((x1 - x0) / 40)), Q = [], I = []; for (let i = 0; i <= n; i++) { const x = L.lerp(x0, x1, i / n), dz = (rz(x + 5) - rz(x - 5)) / 10; for (const w of [a, b]) Q.push(x - w * dz, ry(x) + lift - (Math.abs(w) > 80 ? 3 : 0), rz(x) + w); if (i < n) { const k = i * 2; I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } } return [Q, I]; }, put = ([Q, I], m) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(Q, 3)); g.setIndex(I); g.computeVertexNormals(); mesh(sc, g, m, null, { cast: false }).frustumCulled = false; };
    put(ribbon(-112, 104, X0, X1, 4), std('#f3e6cc', { roughness: .95, side: T.DoubleSide })); for (let x = X0; x < X1; x += 190) { const [q, i] = ribbon(-9, 5, x, x + 96, 6), n = Q.length / 3; Q.push(...q); I.push(...i.map((k) => k + n)); } put([Q, I], std('#e6b440', { side: T.DoubleSide })); }
  const rnd = (() => { let s = 11; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
  /* trees, in stretches of road, each one mesh; rounder where they stand near the road */
  { const N = 210, was0 = -3600, stem = new T.CylinderGeometry(.5, .8, 1, 7, 1, true), bark = std('#6b4a35'), cols = ['#5b8a4a', '#7da04c', '#3f7450', '#d98b6a', '#e2a84f'].map((c) => std(c, { roughness: 1 })), part = {}; let i = 0, g = 0;
    const ball = (detail) => { const s = new T.IcosahedronGeometry(1, detail).attributes.position, at = new Map(), P = [], I = []; for (let i = 0; i < s.count; i++) { const v = [s.getX(i), s.getY(i), s.getZ(i)], k = v.map((n) => Math.round(n * 1e4)).join(); if (!at.has(k)) { at.set(k, P.length / 3); P.push(...v); } I.push(at.get(k)); } const b = new T.BufferGeometry(); b.setAttribute('position', new T.Float32BufferAttribute(P, 3)); b.setAttribute('normal', new T.Float32BufferAttribute(P, 3)); b.setIndex(I); return b; }, fine = ball(2), far = ball(1);
    while (i < N && g++ < N * 40) { const fr = i < N * .07, x = L.lerp(was0 + 200, X1 - 200, rnd()), z = fr ? 330 + rnd() * 200 : rz(x) - 300 - rnd() ** 1.4 * 2700; if (!fr && CLEAR.some(([a, b, back]) => x > a && x < b && z > -back)) continue; const s = fr ? .5 : .85 + rnd() * .9, h = fr ? 10 : 90 * s, y = ground(x, z), P = part[Math.floor(x / 1900)] ||= new T.Group(), b = z > -1250 ? fine : far, put = (g, m, ...p) => { const q = new T.Mesh(g, m); q.position.set(p[0], p[1], p[2]); q.scale.set(p[3], p[4] ?? p[3], p[3]); P.add(q); }; if (!fr) put(stem, bark, x, y + h / 2, z, 14 * s, h); const c = cols[rnd() < .72 ? Math.floor(rnd() * 3) : 3 + Math.floor(rnd() * 2)]; for (const [dx, dy, R] of [[0, 78, 74], [-38, 40, 56], [36, 44, 58]]) put(b, c, x + dx * s, y + h + dy * s * .8, z + (rnd() - .5) * 30 * s, R * s); i++; }
    for (const k in part) if ((+k + 1) * 1900 > X0) { sc.add(part[k]); const x = E.lightShadow(pack(part[k]), 52); x.frustumCulled = false; strips.push([x, (+k + .5) * 1900, 1080, 3000]); } }
  const win = new T.MeshBasicMaterial({ color: '#ffd98a' });
  const town = new T.Group(); sc.add(town); [[2300, -1150, 1, .3], [7650, -1150, 1.05, .15], [12250, -1500, 1.2, .3], [14650, -1050, 1, -.25], [14900, -1650, 1.2, .2]].forEach(([x, z, s, q], i) => { const g = new T.Group(); g.position.set(x, ground(x, z) - 14, z); g.rotation.y = q; g.scale.setScalar(s); town.add(g); mesh(g, new T.BoxGeometry(230, 150, 170), std('#f1e4d2'), [0, 75, 0]); const rf = new T.CylinderGeometry(0, 1, 1, 4, 1); rf.rotateY(Math.PI / 4); mesh(g, rf, std(['#8c4b4b', '#33507c', '#6f5a7e'][i % 3]), [0, 205, 0]).scale.set(196, 112, 150); for (const wx of [-66, 0, 66]) mesh(g, new T.PlaneGeometry(34, 44), win, [wx, 82, 86], { cast: false, recv: false }); }); pack(town);
  const city = (() => { const N = 46, m = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), std('#6d7a9c', { roughness: 1 }), N), q = new T.Object3D(); for (let i = 0; i < N; i++) { const h = 420 + rnd() ** 2 * 1000 * Math.exp(-(((i - 22) / 14) ** 2)) + 160; q.position.set(13800 + i * 100 + rnd() * 40, 160 + h / 2, -4000 - rnd() * 260); q.scale.set(90 + rnd() * 60, h, 90); q.updateMatrix(); m.setMatrixAt(i, q.matrix); } m.frustumCulled = false; sc.add(m); return m; })();
  const place = (x, dz, turn = 0, s = 1) => { const g = new T.Group(); g.position.set(x, ry(x) - 5, rz(x) + dz); g.rotation.y = turn; g.scale.setScalar(s); sc.add(g); g.updateMatrixWorld(true); return g; };

  /* the sky: the next hour opens out of the sun */
  const c3 = () => [C('#000'), C('#000'), C('#000')], dome = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { a: { value: c3() }, b: { value: c3() }, st: { value: new T.Vector2() }, h: { value: .4 }, r: { value: 1.6 }, o: { value: 0 }, k: { value: 0 }, c: { value: new T.Vector2(.5, .5) } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,1.,1.);}', fragmentShader: `varying vec2 u;uniform vec3 a[3],b[3];uniform vec2 st,c;uniform float h,r,o,k;float H(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
vec3 g(vec3 t,vec3 m,vec3 l,float y){return y<0.?l:y<.42?mix(l,m,smoothstep(0.,.42,y)):mix(m,t,smoothstep(.42,1.,y));}
void main(){float y=(u.y-h)/(1.-h),d=length((u-c)*vec2(r,1.)),w=1.-smoothstep(k-.0025,k+.0025,d);vec3 q=mix(g(a[0],a[1],a[2],y),g(b[0],b[1],b[2],y),w);vec2 s=vec2(u.x*r+o,u.y)*46.;vec2 i=floor(s),f=fract(s)-.5;float n=H(i),t=step(.93,n)*smoothstep(.09,.0,length(f-(vec2(H(i+3.),H(i+7.))-.5)*.6))*smoothstep(.15,.7,y);q+=t*mix(st.x,st.y,w)*(.4+.6*H(i+1.));gl_FragColor=vec4(q,1.);
#include <colorspace_fragment>
}` })); dome.frustumCulled = false; dome.renderOrder = -10; sc.add(dome);
  const sun = new T.Group(), disc = new T.Mesh(new T.CircleGeometry(1, 64), new T.MeshBasicMaterial({ fog: false, toneMapped: false })), rays = new T.MeshBasicMaterial({ fog: false, transparent: true, opacity: .8, toneMapped: false }); sun.add(disc); sc.add(sun);
  { const P = []; for (let i = 0; i < 7; i++) { const t = i % 2 ? 1.95 : 2.3, q = (i - 3) * -.42, c = Math.cos(q), n = Math.sin(q); for (const [x, y] of [[-.08, 1.27], [.08, 1.27], [.026, t], [-.08, 1.27], [.026, t], [-.026, t]]) P.push(x * c - y * n, x * n + y * c, 0); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); sun.add(new T.Mesh(g, rays)); }
  sc.fog = new T.Fog('#000', 1900, 6400);
  const f3 = V(), r3 = V(), u3 = V(), TAN = Math.tan(L.degToRad(13.5)), U = dome.material.uniforms, tint = C('#000');
  /* at the board the light comes from his other side, so his shadow falls away from what is written there */
  /* v: { d distance, x, look, camy, hz }   s: [x, y, size] of the sun on screen   k: how far from hour i to hour j */
  const SKY = ['top', 'mid', 'low'];
  function light(i, j, k, v, s, sx) {
    const A = HOURS[i], B = HOURS[j], e = ease(k), vh = 2 * v.d * TAN, y = ry(v.x), ln = (n) => L.lerp(A[n], B[n], e); cam.position.set(v.x + W.mx * 26, y + v.camy * vh - W.my * 14, rz(v.x) + v.d); cam.lookAt(v.x, y + v.look * vh, rz(v.x)); cam.updateMatrixWorld();
    cam.getWorldDirection(f3); r3.setFromMatrixColumn(cam.matrixWorld, 0); u3.setFromMatrixColumn(cam.matrixWorld, 1); const D = v.d + 6500, sh = D * TAN; sun.position.copy(cam.position).addScaledVector(f3, D).addScaledVector(r3, s[0] * sh * cam.aspect).addScaledVector(u3, s[1] * sh); sun.quaternion.copy(cam.quaternion); sun.scale.setScalar(sh * s[2] * (W.tall ? .62 : 1));
    for (let m = 0; m < 3; m++) { U.a.value[m].copy(A[SKY[m]]); U.b.value[m].copy(B[SKY[m]]); } U.st.value.set(A.stars, B.stars); U.r.value = cam.aspect; U.o.value = v.x * .00004; U.c.value.set(s[0] / 2 + .5, s[1] / 2 + .5); U.k.value = k <= 0 ? -1 : k >= 1 ? 9 : k * Math.hypot(cam.aspect, 1) * 1.15; U.h.value = v.hz;
    sc.fog.color.lerpColors(A.low, B.low, e).lerp(tint.lerpColors(A.mid, B.mid, e), .35); sc.fog.near = v.d; sc.fog.far = v.d + 4700; disc.material.color.lerpColors(A.sun, B.sun, e); rays.color.copy(disc.material.color);
    key.position.set(sx + L.lerp(i < 2 ? -460 : 520, j < 2 ? -460 : 520, e), y + 900, rz(sx) + 900); key.target.position.set(v.x * .6 + sx * .4, y + 180, rz(sx) - 100); const x = clamp(vh * cam.aspect * .62, 950, 2300), sh2 = key.shadow.camera; if (sh2.right !== x) { sh2.left = -x; sh2.right = x; sh2.top = x * .85; sh2.bottom = -x * .75; sh2.near = 10; sh2.far = 5200; sh2.updateProjectionMatrix(); } key.color.lerpColors(A.key, B.key, e); key.intensity = ln('ki'); rim.position.set(sx + 900, y + 420, -1500); rim.target.position.copy(key.target.position); rim.color.copy(disc.material.color); rim.intensity = i ? 2.4 : L.lerp(2.9, 2.4, e); sky.color.copy(tint); sky.intensity = ln('hemi'); sc.environmentIntensity = ln('env'); win.color.lerpColors(A.win, B.win, e); return (k < .5 ? A : B).ink;
  }

  /* ---------- salaries standing in the hills, cut from the same typeface as the pay on the page ---------- */
  const SC = .66, geo = {}, glyph = (c) => { if (geo[c]) return geo[c]; const s = new T.ShapePath(); let x = 0, y = 0; (DG[c][1].match(/[MLHVQZ][^MLHVQZ]*/g) || []).forEach((m) => { const n = (m.slice(1).match(/-?[\d.]+/g) || []).map(Number), t = m[0]; if (t === 'M') { [x, y] = n; s.moveTo(x, y); for (let i = 2; i < n.length; i += 2) s.lineTo(x = n[i], y = n[i + 1]); } else if (t === 'L') for (let i = 0; i < n.length; i += 2) s.lineTo(x = n[i], y = n[i + 1]); else if (t === 'H') n.forEach((q) => s.lineTo(x = q, y)); else if (t === 'V') n.forEach((q) => s.lineTo(x, y = q)); else if (t === 'Q') for (let i = 0; i < n.length; i += 4) { s.quadraticCurveTo(n[i], n[i + 1], x = n[i + 2], y = n[i + 3]); } });
    const g = new T.ExtrudeGeometry(s.toShapes(), { depth: 120, bevelThickness: 9, bevelSize: 6, bevelOffset: -4, bevelSegments: 2, curveSegments: 6 }); g.translate(-DG[c][0] / 2, 0, -60); g.setIndex(Array.from({ length: g.attributes.position.count }, (_, i) => i)); return geo[c] = g; };
  /* x is where Sam stands: in the comma's place, or just right of a number that has none */
  const paint = {}; // one material a place, kept, so a new number never waits for the graphics chip
  function price(str, x, dz, color, glow = 0, gap = 130) {
    const cut = W.tall && str.includes(',') ? str.indexOf(',') : -1, rows = (cut > 0 ? [str.slice(0, cut), str.slice(cut)] : [str]).map((s) => [...s].filter((c) => DG[c])), wd = rows.map((q) => q.map((c) => DG[c][0] * SC * (c === ',' ? 1.05 : 1.02))), Wd = wd.map((q) => q.reduce((m, n) => m + n, 0)), g = new T.Group(), parts = [], m = paint[x] ||= new T.MeshPhysicalMaterial({ roughness: .4, clearcoat: .3, clearcoatRoughness: .4 }); m.color.set(color); m.emissive.set(color); m.emissiveIntensity = glow; sc.add(g); let cx = null;
    rows.forEach((q, j) => { let u = -Wd[j] / 2; q.forEach((c, i) => { if (c === ',') cx = u + wd[j][i] / 2; u += wd[j][i]; }); }); const mid = cx == null ? x - Math.max(...Wd) / 2 - gap : x - cx + (W.tall ? -44 : -8);
    rows.forEach((q, j) => { let u = -Wd[j] / 2; q.forEach((c, i) => { const p = new T.Group(), px = mid + u + wd[j][i] / 2; p.position.set(px, ry(rows.length > 1 ? x + 600 : px) - 3 + (rows.length - 1 - j) * 700 * SC * 1.12, rz(px) + dz); E.lightShadow(mesh(p, glyph(c), m), 24).scale.setScalar(SC); g.add(p); parts.push([p, p.position.z]); u += wd[j][i]; }); });
    const o = { str, g, m, mid, w: Math.max(...Wd), rows: rows.length, t: 0, up: true, drop() { sc.remove(g); }, step(dt) { const t0 = o.t; o.t = clamp(o.t + (o.up ? dt : -dt * 1.9), 0, 1.3); if (o.t !== t0) busy = true; else if (o.up && o.t === 1.3 && dt) return true; parts.forEach(([p, z], i) => { const u = clamp((o.t - i * .06) / .75, 0, 1), e = 1 - (1 - u) ** 3, b = 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2; p.visible = u > 0; p.rotation.x = (1 - b) * -1.5; p.position.z = z - (1 - e) * 60; }); return o.up || o.t > 0; } }; o.step(0); return o;
  }
  const planPrice = ($('#pricing .then b')?.textContent.match(/\$[\d,]+/) || ['$0'])[0], lowPay = (s) => (s.match(/\$[\d,]+/) || ['$0'])[0];
  const TONE = () => HOURS === DARK ? ['#ffd9a0', '#ff8a70'] : ['#3d1d42', '#e8573f']; let mark, plan, old = [], sample = lowPay($('#samplePay')?.textContent || '');
  let busy = false; /* something that throws a shadow moved in this frame */ const stand = () => { [mark, plan, ...old].forEach((p) => p?.drop()); old = []; const c = TONE(); mark = price(sample, AT[3], -215, c[0], HOURS === DARK ? .12 : 0); plan = price(planPrice, AT[5], -250, c[1], 0, W.tall ? 330 : 660); };

  /* ---------- the first two stops: the board he fills in ---------- */
  const board = place(3270, -170, .04, .92), LINES = ['Your resume', 'The jobs you want', 'Where', 'Your lowest pay'], bt = print(330, 236, () => {}); let wrote = -1;
  for (const x of [-120, 120]) mesh(board, new T.CylinderGeometry(8, 9, 350, 12), X.wood, [x, 165, -10]); mesh(board, slab(342, 248, 12, 14, 2), std('#1f4a3f', { roughness: .6 }), [0, 292, 0]); mesh(board, new T.PlaneGeometry(330, 236), new T.MeshStandardMaterial({ map: bt, roughness: .78 }), [0, 292, 7.6], { cast: false }); pack(board);
  const tickAt = (i) => [118, 292 + 118 - 62 - i * 46]; // where each tick goes, in the board's own space
  const drawBoard = (k) => { if (Math.abs(k - wrote) < .004) return; wrote = k; bt.redraw((c, w, h) => { c.fillStyle = '#fffaf0'; round(c, 0, 0, w, h, 10); c.fill(); LINES.forEach((s, i) => { const q = clamp(k - i, 0, 1), y = 70 + i * 46; text(c, s, 20, y, F(28), q > 0 ? INK : '#4a5570'); c.lineCap = c.lineJoin = 'round'; c.lineWidth = 2.5; c.strokeStyle = '#aab3c5'; round(c, w / 2 + 118 - 16, y - 24, 32, 32, 7); c.stroke(); if (q > 0) { c.lineWidth = 7; c.strokeStyle = '#17884f'; const A = [w / 2 + 108, y - 9], B = [w / 2 + 116, y], D = [w / 2 + 134, y - 26], p = q * 1.35; c.beginPath(); c.moveTo(...A); c.lineTo(L.lerp(A[0], B[0], clamp(p / .35, 0, 1)), L.lerp(A[1], B[1], clamp(p / .35, 0, 1))); if (p > .35) c.lineTo(L.lerp(B[0], D[0], clamp(p - .35, 0, 1)), L.lerp(B[1], D[1], clamp(p - .35, 0, 1))); c.stroke(); } }); }); }; drawBoard(0);

  /* ---------- stop 3: the checkpoint ---------- */
  await next(); const cp = (() => {
    const g = place(GATE, -430, 0, .9), BY = 150, half = 1450; mesh(g, slab(half * 2, 44, 22, 250, 8), X.cream, [0, BY - 24, 0]); const strip = print(256, 64, (c, w, h) => { c.fillStyle = '#26365c'; c.fillRect(0, 0, w, h); c.fillStyle = '#334875'; for (let i = 0; i < 4; i++) c.fillRect(i * 64, 0, 10, h); }, 1), rep = half * 2 / 250; strip.wrapS = strip.wrapT = T.RepeatWrapping; strip.repeat.set(rep, 1); mesh(g, new T.PlaneGeometry(half * 2 - 30, 200).rotateX(-Math.PI / 2), new T.MeshStandardMaterial({ map: strip, roughness: .8 }), [0, BY + 1, 0], { cast: false });
    for (let x = 100 - half; x < half; x += 350) { for (const z of [70, -70]) mesh(g, new T.CylinderGeometry(15, 19, BY - 20, 16), X.navy, [x, (BY - 60) / 2, z]); mesh(g, new T.CylinderGeometry(13, 13, 262, 20).rotateX(Math.PI / 2), X.steel, [x + 175, BY - 24, 0]); }
    { const s = new T.Shape(), w = 330, h = 560, q = 150; s.moveTo(-w / 2 - 70, -20); s.lineTo(-w / 2 - 70, h - q); s.absarc(-w / 2 - 70 + q, h - q, q, Math.PI, Math.PI / 2, true); s.lineTo(w / 2 + 70 - q, h); s.absarc(w / 2 + 70 - q, h - q, q, Math.PI / 2, 0, true); s.lineTo(w / 2 + 70, -20); s.lineTo(w / 2, -20); s.lineTo(w / 2, h - 190); s.absarc(w / 2 - 80, h - 190, 80, 0, Math.PI / 2, false); s.lineTo(-w / 2 + 80, h - 110); s.absarc(-w / 2 + 80, h - 190, 80, Math.PI / 2, Math.PI, false); s.lineTo(-w / 2, -20); const e = new T.ExtrudeGeometry(s, { depth: 150, bevelThickness: 12, bevelSize: 12, bevelSegments: 3, curveSegments: 12 }); e.translate(0, 0, -75); e.rotateY(Math.PI / 2); mesh(g, e, X.cream, [0, 0, 0]); }
    const lamp = std('#17884f', { roughness: .25, emissive: C('#17884f'), emissiveIntensity: .7 }), lc = C('#f2b632'), disp = print(134, 76, () => {}); const bulb = mesh(g, new T.SphereGeometry(42, 28, 16, 0, 6.3, 0, 1.6), lamp, [0, 570, 0]); mesh(g, new T.CylinderGeometry(50, 54, 18, 28), X.navy, [0, 572, 0]); mesh(g, slab(150, 92, 16, 14, 4), X.navy, [0, 430, 246]); mesh(g, new T.PlaneGeometry(134, 76), new T.MeshBasicMaterial({ map: disp, toneMapped: false }), [0, 430, 254], { cast: false, recv: false }); let shown = ''; const show = (t, c) => { if (shown === t) return; shown = t; disp.redraw((q, w, h) => { q.fillStyle = '#0f1a33'; q.fillRect(0, 0, w, h); text(q, t, w / 2, 48, F(t.length > 6 ? 25 : 31), c, 'center'); }); };
    const CW = 232, CH = 292, wrap = (c, s, x, y, w, lh, font, fill) => { c.font = font; let l = '', n = 0; s.split(' ').forEach((t) => { const q = l ? l + ' ' + t : t; if (l && c.measureText(q).width > w) { text(c, l, x, y + n++ * lh, font, fill); l = t; } else l = q; }); text(c, l, x, y + n * lh, font, fill, 'left', w); };
    const face = (j) => (c, w, h) => { c.fillStyle = '#fffdf7'; c.fillRect(0, 0, w, h); c.fillStyle = j.has ? '#ffe08a' : '#dfe3ea'; c.fillRect(0, 0, w, 50); text(c, 'Job posting', 18, 34, F(19, 600), INK); wrap(c, j.t, 18, 90, 200, 31, F(28), INK); if (j.has) { const m = j.pay.split(' to '); text(c, m[0], 18, 206, P(38), GREEN, 'left', 200); text(c, 'to ' + (m[1] || ''), 18, 232, F(19, 600), GREEN, 'left', 200); } else text(c, j.pay, 18, 200, F(23), RED, 'left', 200); text(c, j.co, 18, 268, F(16.5, 600), '#5a657c', 'left', 200); };
    const stampMark = (ok) => { const k = new T.Group(); mesh(k, new T.CylinderGeometry(42, 42, 10, 36).rotateX(Math.PI / 2), ok ? X.green : X.red, [0, 0, 0]); const bar = (x, y, l, q) => { mesh(k, new T.CapsuleGeometry(5.5, l, 4, 10), X.cream, [x, y, 6], { cast: false }).rotation.z = q; }; if (ok) { bar(-13, -5, 18, .8); bar(8, 2, 40, -.65); } else { bar(0, 0, 38, .785); bar(0, 0, 38, -.785); } pack(k, [], { cast: false }); k.scale.setScalar(.001); return k; }, MARK = [66, 172];
    const card = (j) => { const c = new T.Group(), n = new T.Group(), t = print(CW - 8, CH - 8, face(j)), y = stampMark(true), x = stampMark(false); c.add(n); mesh(n, slab(CW, CH, 14, 12, 3), std('#fffdf7'), [0, CH / 2, 0]); mesh(n, new T.PlaneGeometry(CW - 8, CH - 8), new T.MeshStandardMaterial({ map: t, roughness: .78 }), [0, CH / 2, 6.6], { cast: false }); for (const k of [y, x]) { k.position.set(MARK[0], MARK[1], 12); n.add(k); } mesh(n, slab(120, 26, 8, 70, 4), X.navy, [0, 10, 0]); pack(n, [y, x]); g.add(c); return { c, n, t, y, x, j }; };
    const POOL = [['Office Manager', '$62,000 to $72,000', 'Example Co., Red Bank', 1], ['Sales Associate', 'No pay posted', 'Sample Retail Group', 0], ['Registered Nurse', '$92,000 to $108,000', 'Example Health', 1], ['Operations Analyst', 'Closed', 'Demo Partners', 0], ['Payroll Specialist', '$58,000 to $66,000', 'Example Co., Queens', 1], ['Data Entry', 'Asks for a fee first', 'Unknown sender', 0]].map((j, i) => ({ ...card({ t: j[0], pay: j[1], co: j[2], ok: j[3], has: j[3] }), i, px: -9e3 }));
    const bin = new T.Group(); bin.position.set(830, 0, 290); g.add(bin); mesh(bin, new T.CylinderGeometry(150, 118, 200, 64, 1, true), std('#e5412f', { side: T.DoubleSide, roughness: .55 }), [0, 100, 0]); mesh(bin, new T.TorusGeometry(151, 9, 10, 44).rotateX(Math.PI / 2), std('#c43324'), [0, 200, 0]); mesh(bin, new T.CircleGeometry(119, 36).rotateX(-Math.PI / 2), std('#8d2318'), [0, 6, 0]); mesh(bin, new T.CylinderGeometry(146, 137.7, 52, 32, 1, true, -.62, 1.24), paper(170, 52, (c, w, h) => { c.fillStyle = '#fff4de'; c.fillRect(0, 0, w, h); text(c, 'Not for you', w / 2, 35, F(24), '#b52b1a', 'center'); }), [0, 116, 0], { cast: false });
    pack(g, [bulb, ...POOL.map((c) => c.c)]);
    const grow = (m, on, dt) => { m.scale.setScalar(Math.max(.001, damp(m.scale.x, on ? 1 : 0, on ? 26 : 14, dt))); m.visible = m.scale.x > .01; };
    /* the tumble: along the belt, over the edge, into the bin */
    const fall = (c, x, dt) => { const u = clamp((x - 530) / 260, 0, 1), e = u * u; c.c.position.set(L.lerp(Math.min(x, 530), 820, u), BY + 2 + Math.sin(u * Math.PI * .8) * 210 - e * 190, L.lerp(0, 288, u)); c.n.rotation.set(-.1 + u * 2.2, 0, -u * .5); return 1 - L.smoothstep(u, .84, 1); };
    const one = card({ t: '', pay: '', co: '', has: 0 }), next = card({ t: '', pay: '', co: '', has: 0 }); let cur = null, gonec = null, run = 250; const LAMP = ['#17a65c', '#e5412f', '#f2b632'].map(C), pair = [one, next]; const SPAN = 430 * POOL.length;
    return { g, bin, MARK, get cur() { return cur; },
      /* a posting to check: it rides in and waits in front of Sam */
      bring(j) { const had = cur && !cur.fell ? cur : null; if (had) gonec = had; const c = had && had.card === one ? next : one; c.t.redraw(face(j)); c.y.scale.setScalar(.001); c.x.scale.setScalar(.001); cur = { card: c, x: -330, j, res: null }; },
      result(ok) { if (cur) { cur.res = ok; cur.at = 0; } },
      worldMark() { return g.localToWorld(V(STAY + MARK[0], BY + 2 + MARK[1], 90)); },
      step(dt, read) {
        const moving = read < .5 || !cur || cur.x < STAY - 4 || cur.res === false && !cur.fell || gonec, v = moving ? 330 : 0; run += (read > .5 ? v : 190) * dt; if (v || cur.at < 1) busy = true; strip.offset.x = -run / (half * 2 - 30) * rep;
        POOL.forEach((c) => { const x = ((run + c.i * 430) % SPAN + SPAN) % SPAN - 1330, by = x > 30; let s = L.smoothstep(x, -1330, -1210) * (1 - read); c.c.position.set(x, BY + 2, 0); c.n.rotation.set(-.1, 0, 0); if (!c.j.ok && x > 530) s *= fall(c, x, dt); if (c.j.ok) s *= 1 - L.smoothstep(x, 1150, 1210); grow(c.y, by && c.j.ok, dt); grow(c.x, by && !c.j.ok, dt); c.c.visible = s > .002; c.c.scale.setScalar(Math.max(s, .001)); });
        pair.forEach((c) => { if (c !== cur?.card && c !== gonec?.card) c.c.visible = false; });
        if (cur) { const c = cur.card; if (cur.x < STAY) cur.x = Math.min(STAY, cur.x + 620 * dt * clamp((STAY - cur.x) / 120, .25, 1)); let pz = 74 * L.smoothstep(cur.x, 90, STAY), s = read * L.smoothstep(cur.x, -330, -230); c.c.position.set(cur.x, BY + 2, pz); c.n.rotation.set(-.1, 0, 0); if (cur.res != null) { grow(cur.res ? c.y : c.x, 1, dt); cur.at += dt; const w = 1 + .06 * Math.exp(-cur.at * 9) * Math.sin(cur.at * 40); s *= w; if (!cur.res && cur.at > 1.05) { cur.x += 430 * dt; pz = 74 * (1 - L.smoothstep(cur.x, STAY, STAY + 120)); c.c.position.set(cur.x, BY + 2, pz); if (cur.x > 530) s *= fall(c, cur.x, dt); if (cur.x > 790) cur.fell = true; } } c.c.visible = s > .002; c.c.scale.setScalar(Math.max(s, .001)); }
        if (gonec) { const c = gonec.card; gonec.x += 900 * dt; const s = read * (1 - L.smoothstep(gonec.x, STAY + 60, STAY + 420)); c.c.position.set(gonec.x, BY + 2, 0); c.c.visible = s > .002; c.c.scale.setScalar(Math.max(s, .001)); if (s < .003) gonec = null; }
        const pass = cur?.res; lc.lerp(read > .5 && pass === true ? LAMP[0] : read > .5 && pass === false ? LAMP[1] : LAMP[2], 1 - Math.exp(-12 * dt)); lamp.color.copy(lc); lamp.emissive.copy(lc); if (read > .5 && pass != null) show(pass ? 'Pass' : 'Stop', pass ? '#6ff0a8' : '#ff8d7e'); else show('Checking', '#ffd45c');
      } };
  })();

  /* ---------- stop 5: the documents, and the phone they arrive on ---------- */
  const sheet = (t, bg) => (c, w, h) => { c.fillStyle = bg; c.fillRect(0, 0, w, h); text(c, t, w * .08, h * .17, F(w * .125), INK); c.fillStyle = '#a9b4c8'; for (let k = 0; k < 11; k++) c.fillRect(w * .08, h * (.26 + k * .062), w * (k % 4 === 3 ? .46 : .84), h * .028); };
  await next(); const desk = (() => { const g = place(13150 + 520, -290, -.06, .9), BY = 150, w = 980; mesh(g, slab(w, 40, 18, 380, 8), X.cream, [0, BY - 24, 0]); for (const x of [-w / 2 + 90, w / 2 - 90]) mesh(g, new T.CylinderGeometry(40, 54, BY - 20, 28), X.navy, [x, (BY - 60) / 2, 0]);
    const docs = [['Resume', '#fffdf7'], ['Cover letter', '#fff0c4'], ['Interview prep', '#d9e8fb']].map(([t, bg]) => { const d = new T.Group(); const s = slab(190, 250, 10, 8, 2), p = s.attributes.position, uv = s.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / 190 + .5, p.getY(i) / 250 + .5); mesh(d, s, paper(190, 250, (c, w, h) => { c.fillStyle = '#fffdf7'; c.fillRect(0, 0, w, h); c.translate(3, 3); sheet(t, bg)(c, w - 6, h - 6); c.setTransform(1, 0, 0, 1, 0, 0); }), [0, 125, 0]); g.add(d); return d; }), p = new T.Group(); p.position.set(w / 2 - 130, BY - 4, 20); p.rotation.set(-.12, -.14, 0); g.add(p); mesh(p, slab(196, 392, 32, 18, 5), std('#17233f', { roughness: .35 }), [0, 196, 0]);
    mesh(p, new T.PlaneGeometry(180, 376), new T.MeshBasicMaterial({ toneMapped: false, transparent: true, map: print(180, 376, (c, w, h) => { round(c, 0, 0, w, h, 25); c.clip(); c.fillStyle = '#f7b84a'; c.fillRect(0, 0, w, h); c.fillStyle = '#ffedbd'; c.fillRect(0, 0, w, 56); text(c, 'Your portal', 16, 38, F(20), INK); text(c, '$62,000', 14, 124, P(42), INK, 'left', 154); text(c, 'to $72,000', 16, 148, F(16.5, 600), INK); text(c, 'Office Manager', 16, 186, F(20), INK); text(c, 'Example Co., Red Bank', 16, 207, F(14, 600), INK); c.fillStyle = INK; round(c, 14, 302, 152, 50, 12); c.fill(); text(c, 'Yes', w / 2, 335, F(22), '#fff', 'center'); c.strokeStyle = INK; c.lineWidth = 2.5; round(c, 15, 242, 150, 48, 12); c.stroke(); text(c, 'No', w / 2, 273, F(20), INK, 'center'); }) }), [0, 196, 9.6], { cast: false });
    pack(g, [p]); let fan = 0; return { g, step(dt, open) { if (Math.abs(open - fan) < .002) return; busy = true; fan = damp(fan, open, 6, dt); docs.forEach((d, i) => { const q = i - 1, e = ease(clamp(fan * 1.6 - i * .28, 0, 1)); d.position.set(-208 + q * 160 * e, BY - 4 + (1 - e) * 40, 20 + q * -14); d.rotation.set(-.12, 0, -q * .09 * e); d.scale.setScalar(Math.max(.001, e)); d.visible = e > .002; }); } }; })();
  S.page.material.map = print(114, 150, sheet('Resume', '#fffdf7')); S.page.visible = true;

  /* ---------- stop 6: the office, with a door that opens ---------- */
  const office = (() => { const g = place(16900 - 60, -330, -.02, .92); mesh(g, new T.BoxGeometry(620, 640, 260), std('#e9d9c4'), [40, 312, -140]); mesh(g, new T.BoxGeometry(650, 34, 290), std('#c9b397'), [40, 650, -140]); mesh(g, new T.BoxGeometry(170, 300, 16), std('#234a7c'), [-60, 146, -6]);
    mesh(g, new T.PlaneGeometry(142, 272), new T.MeshBasicMaterial({ toneMapped: false, map: print(142, 272, (c, w, h) => { const q = c.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#ffd27a'); q.addColorStop(1, '#fff0c4'); c.fillStyle = q; c.fillRect(0, 0, w, h); c.fillStyle = '#e9b964'; c.fillRect(0, h - 52, w, 52); c.fillStyle = '#fffaf0'; c.fillRect(74, 60, 50, 64); c.fillStyle = '#9fd0ee'; c.fillRect(78, 64, 42, 56); c.fillStyle = '#8a5a3c'; c.fillRect(16, h - 104, 76, 9); c.fillRect(22, h - 96, 7, 46); c.fillRect(80, h - 96, 7, 46); c.fillStyle = '#17884f'; c.beginPath(); c.arc(40, h - 122, 15, 0, 7); c.fill(); c.fillStyle = '#e07a5a'; c.fillRect(33, h - 118, 14, 14); }, 2) }), [-60, 143, 3], { cast: false, recv: false });
    const hinge = new T.Group(); hinge.position.set(-130, 143, 6); g.add(hinge); mesh(hinge, new T.BoxGeometry(142, 272, 7), std('#2f63a3', { roughness: .5 }), [71, 0, 3]); mesh(hinge, new T.BoxGeometry(100, 92, 3), std('#3d76bb', { roughness: .5 }), [71, 62, 7]); mesh(hinge, new T.BoxGeometry(100, 92, 3), std('#3d76bb', { roughness: .5 }), [71, -52, 7]); mesh(hinge, new T.SphereGeometry(7, 18, 12), std('#d4a72c', { metalness: .7, roughness: .3 }), [128, 2, 15]);
    mesh(g, new T.BoxGeometry(260, 12, 120), std('#e07a5a'), [-60, 336, 50]).rotation.x = .3; for (const [x, y] of [[180, 180], [280, 180], [-60, 480], [60, 480], [170, 480], [280, 480], [-180, 480]]) mesh(g, new T.PlaneGeometry(70, 100), win, [x, y, -9], { cast: false, recv: false });
    pack(g, [hinge]); pack(hinge); let k = 0; return { g, open: 0, knob: () => hinge.localToWorld(V(128, 2, 22)), step(dt) { if (Math.abs(this.open - k) < .002) return; busy = true; k = damp(k, this.open, 4.2, dt); hinge.rotation.y = -k * 1.85; } }; })();

  { const l = []; sc.traverse((x) => { if (x.material === win) l.push(x); }); E.fuse(sc, l, win, { cast: false, recv: false }); } // every lit window
  /* what is far down the road is not drawn: [what, where, how near he must be] */
  const places = [[board, 3300, 3700], [cp.g, GATE + 300, 4300], [desk.g, 13670, 3900], [office.g, 16840, 4300], [city, 16100, 6500]];
  sc.updateMatrixWorld(true); [sc, town, ...sc.children.filter((x) => x.isMesh && x !== dome || places.some((p) => p[0] === x))].forEach((x) => { x.matrixAutoUpdate = false; }); for (const x of [board, cp.g, desk.g, office.g]) x.children.forEach((m) => { if (m.isMesh) m.matrixAutoUpdate = false; });

  /* ---------- framing: what each stop must show, in road units. w and h: the space it needs; ox: its middle, from where Sam stands ---------- */
  const NUM = (p, at) => ({ w: p.w + (p.rows > 1 ? 170 : p.str.includes(',') ? 230 : 640), h: p.rows * 470 + (p.rows > 1 ? 30 : 105), ox: p.mid - at + (p.rows > 1 ? -30 : p.str.includes(',') ? 0 : 150) });
  const SUNW = [[.4, -.42, .34], [.42, -.3, .3], [.86, .12, .2], [.66, .3, .24], [.2, .26, .2], [.84, .4, .16]], SUNT = [[.1, -.42, .3], [.5, -.12, .24], [.62, .02, .18], [.5, .1, .2], [.55, .16, .2], [.5, .12, .2]];
  function frame(i) {
    const t = W.tall, foot = W.foot[i] / W.svh, bot = i === 0 ? (t ? .93 : .86) : t ? .93 : .91, asp = W.w / W.svh; let n;
    if (i === 3) n = NUM(mark, AT[3]); else n = [t ? { w: 650, h: 460, ox: -152 } : { w: 1640, h: 690, ox: -500 }, t ? { w: 505, h: 470, ox: -122 } : { w: 1340, h: 560, ox: -275 }, t ? { w: 640, h: 640, ox: -155 } : { w: 1620, h: 650, ox: -465 }, 0, t ? { w: 1130, h: 560, ox: 440 } : { w: 1700, h: 620, ox: 150 }, t ? { w: 1930, h: 660, ox: -600 } : { w: 2560, h: 700, ox: -640 }][i];
    const room = Math.max(.28, bot - (t || i === 3 || i === 5 ? foot + (t ? .03 : .06) : .2)), d = clamp(Math.max(n.w / (.48 * asp), n.h / (.48 * room)), 1500, 9000), s = W.svh / W.h; // d is for the part of the canvas the browser's bars never cover
    return { d: d / s, ox: n.ox, sy: t ? Math.min(SUNT[i][1], 1 - 2 * (foot + SUNT[i][2] * .74 + .01) * s) : SUNW[i][1], // on a phone the sun stays below the words
       look: bot * s - .5, camy: t ? .2 : .27, hz: clamp(1 - (bot - (t ? 200 : 280) / (.48 * d)) * s, .2, .5) };
  }
  let Vs = []; const refit = () => { stand(); Vs = AT.map((_, i) => frame(i)); };

  /* ---------- Sam: walking, and one action per stop ---------- */
  let sx = AT[0], closer = 0, vel = 0, yaw = 0, act = null, was = -1, c0 = null, idleT = 0, ink = -1, done = {}, tw = null, lookAt = null; const TURN = [-.08, -.12, -.2, .04, .1, -.1];
  let shown = -1, calm = 0, odd = false; const KEYS = ['d', 'ox', 'look', 'camy', 'hz'], glance = [0, 0], sunAt = [0, 0, 0], spot = (q) => { const i = Math.floor(q), f = q - i; return i >= AT.length - 1 ? AT.at(-1) : L.lerp(AT[i], AT[i + 1], ease(clamp((f - .2) / .6, 0, 1))); };
  const local = (p, turn) => { const x = AT[was] ?? sx, dx = p.x - x, dz = p.z - (rz(x) - 4 + OFF[was]), c = Math.cos(-turn), s = Math.sin(-turn); return [dx * c + dz * s, p.y - ry(x) - 5, -dx * s + dz * c]; }; // a spot in the world, in his own space once he has turned
  /* turn to the work, do it, turn back */
  const doIt = (n, turn, pin, o = {}) => { act = { n, turn, pin, wait: o.wait ?? (turn == null ? .05 : .42), t: 0, on: false, beat: o.beat }; idleT = 0; };
  a.onBeat = () => { act?.beat?.(); };
  const pen = { w: [-90, 280, 40], p: [-.8, -1, -.3], f: [-.86, .36, .34], n: [.3, -.55, .78], c: [.62, .5, .62, .95, 1], k: 30, z: .7 };
  let wt = -1; const write = () => { wt = 0; doIt('write', -.85, { pen, len: 4.3 }); };
  const penTo = (k) => { const i = clamp(Math.floor(k), 0, 3), q = clamp(k - i, 0, 1), [tx, ty] = tickAt(i), p = board.localToWorld(V(tx + L.lerp(-10, 14, q), ty + (q < .3 ? L.lerp(2, -8, q / .3) : L.lerp(-8, 18, (q - .3) / .7)), 12)), l = local(p, -.85); pen.w = [l[0] + 30, l[1] - 16, l[2] - 4]; };
  const arrive = (i) => {
    if (i === 0) a.play('wave');
    else if (i === 1) { if (!done.board) write(); else a.play('nod'); }
    else if (i === 2) dispatchEvent(new Event('sp-gate'));
    else if (i === 3) a.play('point');
    else if (i === 4) doIt('give', .04, {}, { wait: .15 });
    else if (!done.door) { const k = office.knob(), l = local(k, -.95); doIt('open', -.95, { to: [l[0] + 17, l[1] - 4, l[2] - 3] }, { beat: () => { office.open = 1; done.door = 1; } }); } else a.play('wave');
  };
  window.SPRoad = {
    get at() { return was; },
    /* a posting to check at the gate */
    check(j) { owed = null; if (act?.must) { act = null; if (a.move && !a.move.own) a.move = null; } cp.bring(j); lookAt = 1; idleT = 0; },
    /* the checks are done: he stamps it, and then() runs as the stamp lands */
    verdict(ok, then) { if (was !== 2) { cp.result(ok); then?.(); return; } S.props.stamp.children.at(-1).material = ok ? X.green : X.red; let ran = false; const go = () => { if (ran) return; ran = true; owed = null; cp.result(ok); then?.(); if (!ok && act) act.after = 'no'; }; const l = local(cp.worldMark(), -.9); doIt('stamp', -.9, { to: [l[0] + 34, l[1] - 6, l[2] - 8] }, { beat: go, wait: .25 }); act.must = owed = go; },
    sample(j) { const s = lowPay(j.pay); sample = s; if (s === mark.str) return; mark.up = false; old.push(mark); mark = price(s, AT[3], -215, TONE()[0], HOURS === DARK ? .12 : 0); mark.t = -.35; Vs[3] = frame(3); idleT = 0; },
    answer(yes) { if (was === 3) doIt(yes ? 'fist_pump' : 'no', null, {}); idleT = 0; },
    /* for the site checks: how many frames were drawn, whether the loop is running, and what each number in the hills says */
    stats: () => ({ frames, running: !!raf, numbers: [mark.str, plan.str], stop: was, doing: act?.n || a.move?.n || '' }),
  };

  /* ---------- one frame ---------- */
  function step(dt) {
    if (tw !== W.tall) { tw = W.tall; refit(); c0 = null; sx = spot(reader()); closer = clamp(reader(), 0, 1); vel = 0; }
    const q = reader(), n = Math.round(q), goal = spot(q), want = clamp((goal - sx) * 3.2, -2100, 2100); vel = damp(vel, want, 9, dt); sx += vel * dt; const sp = Math.abs(vel), k0 = a.walk.amt; busy = sp > 1; if (sp > 8) idleT = 0; else idleT += dt;
    const now = Math.abs(q - n) < .36 ? n : -1; if (now !== shown) { stops[shown]?.classList.remove('in'); stops[now]?.classList.add('in'); shown = now; } // only when it changes
    /* between the first two stops he stays at the board and the view steps closer; from there on it follows him down the road */
    closer = damp(closer, sx > AT[0] + 4 ? 1 : clamp((q - .15) / .6, 0, 1), sx > AT[0] + 4 ? 9 : 4.5, dt); if (closer > .003 && closer < .997) busy = true; let ip = closer < .985 ? 0 : 1; while (ip && ip < AT.length - 2 && sx >= AT[ip + 1]) ip++; const jp = ip + 1, f = ip ? clamp((sx - AT[ip]) / (AT[jp] - AT[ip]), 0, 1) : closer, near = f < .5 ? ip : jp;
    a.walk.amt = damp(k0, L.smoothstep(sp, 25, 190), 10, dt); a.walk.ph += Math.min(sp / 147, 2.15) * Math.PI * 2 * dt;
    if (was >= 0 && (Math.abs(AT[was] - sx) > 260 || was < 2 && n < 2 && n !== was)) { if (act?.must) act.must(); if (was === 2) cp.cur && (cp.cur.res ??= null); was = -1; act = null; wt = -1; if (a.move && !a.move.own) a.move = null; } if (was < 0 && Math.abs(AT[n] - sx) < 46 && sp < 60 && Math.abs(q - n) < .42) { was = n; arrive(n); }
    /* his action: turn first, then do it */
    if (act) { act.t += dt; if (!act.on && act.t > act.wait) { act.on = true; a.play(act.n, act.pin); act.end = act.t + a.move.m.t / a.move.sp - .55; } if (act.on && act.t > act.end) { const nx = act.after; if (act.must) act.must(); act = null; if (nx) doIt(nx, null, {}, { wait: .3 }); } }
    if (wt >= 0) { wt += dt; const k = clamp((wt - .95) / .72, 0, 4); penTo(Math.min(k, 3.999)); drawBoard(k); if (k >= 4) { wt = -1; done.board = 1; } } else if (sx > AT[1] + 500 && !done.board) { done.board = 1; drawBoard(4); }
    const walking = a.walk.amt > .3, dir = vel < 0 ? -1 : 1, face = walking ? dir * 1.12 : act?.turn ?? TURN[near]; yaw = damp(yaw, face, walking ? 7 : 6, dt); const off = OFF[near] * (1 - L.smoothstep(Math.abs(AT[near] - sx), 90, 330)); hold.position.set(sx, ry(sx) + 5, rz(sx) - 4 + off); hold.rotation.y = yaw;
    a.idle = !act && !walking; a.mood = near === 5 || near === 0 ? 'happy' : 'neutral'; { const out = near === 2 && lookAt && !act && cp.cur?.res == null; glance[0] = a.walk.amt > .5 ? -dir * .5 : out ? -1.15 : -yaw * 1.7 + W.mx * .3; glance[1] = a.walk.amt > .5 ? .1 : out ? .05 : .1 - W.my * .2; a.viewer = glance; } a.step(dt);
    /* the camera */
    const A = Vs[ip], B = Vs[jp], e = ease(f); if (!c0) c0 = { ...A }; for (const k of KEYS) c0[k] = damp(c0[k], L.lerp(A[k], B[k], e), 7, dt); const s0 = (W.tall ? SUNT : SUNW)[ip], s1 = (W.tall ? SUNT : SUNW)[jp];
    c0.x = sx + c0.ox; for (let k = 0; k < 3; k++) sunAt[k] = k === 1 ? L.lerp(A.sy, B.sy, e) : L.lerp(s0[k], s1[k], e);
    const i2 = light(ip, jp, ip ? clamp((f - .18) / .64, 0, 1) : f > .985 ? 1 : f, c0, sunAt, sx); for (const [x, at, half, back] of strips) x.visible = Math.abs(at - c0.x) < half + (c0.d + back) * TAN * cam.aspect; for (const p of places) p[0].visible = Math.abs(sx - p[1]) < p[2]; mark.g.visible = Math.abs(sx - AT[3]) < 3600; plan.g.visible = Math.abs(sx - AT[5]) < 3600;
    if (Math.abs(sx - AT[2]) < 2600) cp.step(dt, 1 - L.smoothstep(Math.abs(sx - AT[2]), 60, 500)); desk.step(dt, L.smoothstep(sx, AT[4] - 900, AT[4] - 250)); office.step(dt); mark.step(Math.abs(sx - AT[3]) < 2300 ? dt : 0); plan.step(Math.abs(sx - AT[5]) < 2300 ? dt : 0); if (old.length) old = old.filter((p) => { const on = p.step(dt); if (!on) p.drop(); return on; });
    if (ink !== i2) { ink = i2; html.classList.toggle('ink', !!i2); }
    /* the shadows are drawn again only while something that throws one moves (every other frame for his small habits), not as he breathes */
    if (act || wt >= 0 || a.move && !a.move.own) busy = true; calm = busy ? 0 : a.move ? .5 : calm + dt; odd = !odd; if (calm < .9 && (busy || odd)) key.shadow.needsUpdate = true;
  }
  const themed = () => { const h = dark() ? DARK : LIGHT; if (h !== HOURS) { HOURS = h; const t = [mark, plan].map((p) => p.t); stand(); mark.t = t[0]; plan.t = t[1]; ink = -1; idleT = calm = 0; kick(); } };
  document.addEventListener('sp-theme', themed); matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', themed);

  /* ---------- drawing only when there is something to see ---------- */
  let raf = 0, frames = 0, last = 0, seen = true; new IntersectionObserver((es) => { seen = es.at(-1).isIntersecting; kick(); }).observe(box);
  const rest = () => document.hidden || !seen || gone || idleT > 30 || W.end - W.y < 60; // past the road: the page below covers it
  /* late frames: fewer pixels first. If that does not help, the graphics chip is not what holds it up (a phone in low power mode shows 30
     frames a second whatever is drawn), so the pixels come back and it stays. Only a device far too slow for it gets the plain page.
     Six smooth seconds may bring one step back, once. */
  let n45 = 0, sum = 0, before = 0, capped = false, smooth = 0, ups = 0; const pixels = (q) => { W.q = q; dots(); };
  function pace(d) {
    n45++; sum += d; if (n45 < 45) return; const mean = sum / n45; n45 = sum = 0; if (window.SAM_SOFT) return;
    if (mean < .0185) { smooth++; before = 0; if (smooth > 7 && W.q < 1 && !ups) { ups = 1; smooth = 0; pixels(Math.min(1, W.q / .82)); } return; } smooth = 0; if (mean < .0215 || capped && mean < .045) return;
    if (before && mean > before * .92 && mean < .045) { capped = true; pixels(Math.min(1, W.q / .82)); return; }
    if (W.q > .55) { before = mean; pixels(W.q * .82); } else if (mean > .045) quit();
  }
  function loop(t) { raf = 0; if (rest()) { last = 0; return; } const quiet = idleT > 1.5 && !act && !a.move; if (quiet && last && t - last < 30) { raf = requestAnimationFrame(loop); return; } // breathing needs half the frames
    const d = last ? (t - last) / 1000 : .016; if (last && d < .25 && !quiet) pace(d); last = t; if (gone) return; step(clamp(d, 0, .05)); r.render(sc, cam); frames++; raf = requestAnimationFrame(loop); }
  let ready = false; const kick = () => { if (ready && !raf && !gone && !window.SP_ROAD_HOLD) raf = requestAnimationFrame(loop); }, stir = () => { idleT = 0; kick(); };
  addEventListener('scroll', () => { W.y = scrollY; stir(); }, { passive: true }); addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && seen) { W.mx = e.clientX / W.w * 2 - 1; W.my = e.clientY / W.h * 2 - 1; stir(); } }, { passive: true }); ['pointerdown', 'keydown', 'focusin'].forEach((n) => addEventListener(n, stir, { passive: true })); document.addEventListener('visibilitychange', kick);
  let rt = 0, was0 = null; addEventListener('resize', () => { if (gone) return; was0 ||= look.at(); cancelAnimationFrame(rt); rt = requestAnimationFrame(() => { const w = W.w, h = W.h, at = was0; was0 = null; if (gone) return; if (canvas.clientWidth === w && canvas.clientHeight === h) { look.note(); return; } size(at); if (gone) return; look.back(at); W.y = scrollY; if (tw === W.tall) Vs = AT.map((_, i) => frame(i)); idleT = calm = 0; kick(); }); });
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener?.('change', (e) => { if (e.matches) quit(); });
  /* keyboard focus inside a stop that is not showing brings that stop into view */
  addEventListener('focusin', (e) => { const s = e.target.closest?.('.stop'), i = stops.indexOf(s); if (i >= 0 && !gone && Math.round(reader()) !== i) scrollTo(0, mids[i] - W.svh / 2); });

  /* before anyone sees it: every material made ready, every picture and shape sent to the graphics chip, in small pieces, so nothing has to
     be prepared when a new stop comes into view. The last piece draws the whole road once into a corner of the hidden view */
  async function warm() {
    const hidden = [], loose = [], maps = new Set(); sc.traverse((x) => { if (!x.visible) { hidden.push(x); x.visible = true; } if (x.isMesh) { if (x.frustumCulled) { loose.push(x); x.frustumCulled = false; } if (x.material.map) maps.add(x.material.map); } });
    await r.compileAsync(sc, cam); for (const m of maps) { r.initTexture(m); await next(); } if (gone) return;
    step(0); sc.traverse((x) => { x.visible = true; }); key.shadow.needsUpdate = true; r.setViewport(0, 0, 8, 8); r.render(sc, cam); r.setViewport(0, 0, W.w, W.h); hidden.forEach((x) => { x.visible = false; }); loose.forEach((x) => { x.frustumCulled = true; });
  }
  size(); if (gone) return; look.note(); tw = W.tall; refit(); sx = spot(reader()); closer = clamp(reader(), 0, 1); await warm(); if (gone) return; themed(); W.y = scrollY; closer = clamp(reader(), 0, 1); sx = spot(reader()); c0 = null; step(0); r.render(sc, cam); if (gone) return; ready = true; html.classList.add('road-on'); dispatchEvent(new Event('sp-road'));
  if (window.SP_ROAD_HOLD) window.SPRoad.debug = { step(dt, draw = true) { W.y = scrollY; step(dt); if (draw) r.render(sc, cam); }, go(i) { scrollTo(0, L.lerp(mids[Math.floor(i)], mids[Math.ceil(i)], i % 1) - W.svh / 2); }, jump(i) { sx = spot(i); closer = clamp(i, 0, 1); vel = 0; c0 = null; was = -1; act = null; [mark, plan].forEach((p) => { p.t = 1.3; }); }, still(dots, bare) { r.setPixelRatio(dots); r.setSize(W.w, W.h, false); if (bare) mark.g.visible = false; r.render(sc, cam); const u = canvas.toDataURL('image/png'); mark.g.visible = true; return u; }, state: () => ({ sx, was, idleT, act: act?.n, move: a.move?.n, W, closer }),
    /* where the board and Sam stand in the window, in CSS pixels: [left, top, right, bottom] */
    boxes() { const p = V(), box = (o, L) => { const b = [1e9, 1e9, -1e9, -1e9]; for (const q of L) { o.localToWorld(p.set(...q)).project(cam); const x = (p.x + 1) / 2 * W.w, y = (1 - p.y) / 2 * W.h; b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); } return b; }; hold.updateMatrixWorld(true); return { board: box(board, [[-171, 0, 0], [171, 0, 0], [-171, 416, 0], [171, 416, 0]]), sam: box(hold, [[-62, 0, 0], [62, 0, 0], [-62, 446, 0], [62, 446, 0]]) }; } };
  else { kick(); }
}
start().catch((e) => { if (window.SAM_SOFT) console.warn('road', e); quit(); });
