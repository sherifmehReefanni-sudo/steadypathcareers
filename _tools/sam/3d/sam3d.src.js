/* Sam in 3D (Dec 22, 2026): the drawing, the rig and the moves. assets/sam-live.js decides when he plays and for how long; this
   file only draws. Built into assets/sam3d.js by build.mjs (with the parts of three.js it uses). One WebGL renderer and one rig
   draw every Sam on the page: each keeps its own pose, is drawn in turn, and is copied to its own small canvas.
   Nothing is drawn unless a Sam on screen is moving. No timers: one requestAnimationFrame loop that ends itself. */
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion, v = (a) => new V3(...a);
const clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, smooth = THREE.MathUtils.smoothstep;
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ---------- materials: soft surfaces with a fine grain ---------- */
function mat(color, o = {}) {
  const { grain = 0, freq = [1, 1, 1], blush = false, mottle = 0, fused = false, plain = false, ...p } = o; if (fused) p.vertexColors = true; // fused: colour and finish come from the vertices (see fuse)
  const m = new (plain ? THREE.MeshStandardMaterial : THREE.MeshPhysicalMaterial)({ color, roughness: .7, ...p });
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 np;attribute float ao;varying vec3 vNp;varying float vAo;' + (fused ? 'attribute vec4 fin;varying vec4 vFin;' : ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvNp=np;vAo=ao;' + (fused ? 'vFin=fin;' : ''));
    if (fused) for (const [a, b] of [['roughnessmap', 'roughnessFactor=vFin.x;'], ['metalnessmap', 'metalnessFactor=vFin.y;'], ['emissivemap', 'totalEmissiveRadiance+=diffuseColor.rgb*vFin.w*2.;'], ['lights_physical', '\n#ifdef USE_CLEARCOAT\nmaterial.clearcoat*=vFin.z;\n#endif\n']]) s.fragmentShader = s.fragmentShader.replace(`#include <${a}_fragment>`, `#include <${a}_fragment>\n${b}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vNp;varying float vAo;${fused ? 'varying vec4 vFin;' : ''}
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
${blush ? `vec3 q=vec3(abs(vNp.x),vNp.y,vNp.z);
float b=exp(-dot(q-vec3(25.,27.,34.),q-vec3(25.,27.,34.))/130.)*.5+exp(-dot(q-vec3(0.,31.,52.),q-vec3(0.,31.,52.))/45.)*.42+smoothstep(43.5,49.,q.x)*.45;
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.72,.23,.14),b*.42);` : ''}
${mottle ? `diffuseColor.rgb*=1.+(n3(vNp*vec3(${freq.map((f) => (f * .5).toFixed(3))}))-.5)*${mottle.toFixed(3)};` : ''}
diffuseColor.rgb*=mix(${blush ? 'vec3(.58,.42,.37)' : 'vec3(.34,.35,.42)'},vec3(1.),smoothstep(.12,.95,vAo));`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
${grain ? `{vec3 gp=vNp*vec3(${freq.map((f) => f.toFixed(3))}),gx=dFdx(gp),gy=dFdy(gp);float am=${grain.toFixed(3)}*(1.-smoothstep(.3,1.,length(abs(gx)+abs(gy)))),h=n3(gp);
vec3 sp=-vViewPosition,sx=dFdx(sp),sy=dFdy(sp),R1=cross(sy,normal),R2=cross(normal,sx);float dt=dot(sx,R1);
if(am>0.)normal=normalize(abs(dt)*normal-sign(dt)*am*((n3(gp+gx)-h)*R1+(n3(gp+gy)-h)*R2));}` : ''}`);
  };
  m.customProgramCacheKey = () => JSON.stringify([grain, freq, blush, mottle, fused]);
  return m;
}
const wool = { roughness: .86, sheen: .28, sheenRoughness: .6, grain: .2, freq: [1.7, 1.7, 1.7], mottle: .16 };
const M = {
  skin: mat('#D8A583', { roughness: .52, sheen: .25, sheenRoughness: .5, sheenColor: '#ffb090', clearcoat: .06, clearcoatRoughness: .5, blush: true }),
  skinHand: mat('#D8A583', { roughness: .55, sheen: .25, sheenRoughness: .5, sheenColor: '#ffb090' }),
  hair: mat('#2A2420', { roughness: .54, sheen: .25, sheenRoughness: .4, sheenColor: '#6b5344', grain: .5, freq: [.045, .85, .85], mottle: .35 }),
  brow: mat('#2A2420', { roughness: .7, grain: .3, freq: [.8, .06, .8] }),
  beard: mat('#33291f', { roughness: .8, sheen: .5, sheenRoughness: .6, sheenColor: '#7a5c46', grain: .45, freq: [1.3, .5, 1.3], mottle: .5 }),
  navy: mat('#294368', { ...wool, sheenColor: '#7f9cc8' }), navyDk: mat('#1d3355', { ...wool, sheenColor: '#6b86b5', roughness: .72 }),
  pants: mat('#6E4D35', { ...wool, sheenColor: '#d0a888', grain: .22 }), cream: mat('#F6EDD9', { roughness: .8, grain: .15, freq: [2.4, 2.4, 2.4] }),
  gold: mat('#E3B23C', { roughness: .42, sheen: .8, sheenRoughness: .3, sheenColor: '#fff0b8', grain: .1, freq: [.5, 3.2, .5] }),
  brass: mat('#D4A72C', { roughness: .28, metalness: .75 }), white: mat('#FBFAF6', { roughness: .5, clearcoat: .15, clearcoatRoughness: .5 }),
  blue: mat('#1F3A5F', { roughness: .5, clearcoat: .2, clearcoatRoughness: .4 }), strap: mat('#E3B23C', { roughness: .45, clearcoat: .2 }),
  frame: mat('#10213A', { roughness: .22, clearcoat: 1, clearcoatRoughness: .12 }), eye: mat('#0d1a30', { roughness: .1, clearcoat: 1, clearcoatRoughness: .04 }),
  ink: mat('#1a1a26', { roughness: .6 }), coral: mat('#FF6B5B', { roughness: .45 }), black: mat('#0b0b0d', { roughness: .25, clearcoat: 1, clearcoatRoughness: .1 }),
  paper: mat('#FBF7EF', { roughness: .85 }), green: mat('#1F7A46', { roughness: .6 }), lash: mat('#2a1c18', { roughness: .7 }), wood: mat('#7a4a2e', { roughness: .42, clearcoat: .4, clearcoatRoughness: .3 }),
};
M.skin.name = 'skin';
const COAT = { ...wool, sheenColor: '#7f9cc8', fused: true }; M.coat = mat('#fff', COAT); M.limb = mat('#fff', COAT); M.gear = mat('#fff', { clearcoat: 1, clearcoatRoughness: .12, fused: true }); // his clothes, his arms, and everything small and hard, each drawn in one go
const glint = new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff', emissiveIntensity: .9 });
const lensMat = new THREE.MeshPhysicalMaterial({ color: '#DCE8FB', transparent: true, opacity: .13, roughness: .04, clearcoat: 1, clearcoatRoughness: .02, depthWrite: false, side: THREE.DoubleSide });

/* ---------- geometry helpers ---------- */
/* assets/sam3d.bin (packed by sculpt.py): a header, then arrays stored as differences from the vertex before */
export async function readParts(res) {
  const b = await new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), u = new Uint8Array(b), n = new DataView(b).getUint32(0, true), D = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + n))), at = 4 + n;
  const get = ([o, len, k], T) => { const N = len * k, two = T.BYTES_PER_ELEMENT === 2, r = new T(N), lo = at + o; for (let c = 0; c < k; c++) { let v = 0; for (let i = 0; i < len; i++) { const q = c * len + i; v += two ? u[lo + q] | u[lo + N + q] << 8 : u[lo + q]; r[i * k + c] = v; } } return r; };
  for (const k in D) if (k[0] !== '_') { const d = D[k]; d.p = get(d.p, Uint16Array); d.n = get(d.n, Int8Array); d.a = get(d.a, Uint8Array); d.i = get(d.i, Uint16Array); if (d.s) d.s = get(d.s, Int16Array); }
  return D;
}
function unpack(d) {
  const q = d.p, P = new Float32Array(q.length), g = new THREE.BufferGeometry();
  for (let i = 0; i < q.length; i++) P[i] = d.lo[i % 3] + q[i] / 65535 * (d.hi[i % 3] - d.lo[i % 3]);
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(d.n, 3, true));
  g.setAttribute('ao', new THREE.BufferAttribute(d.a, 1, true)); g.setIndex(new THREE.BufferAttribute(d.i, 1)); return dress(g);
}
function dress(g) { // every material wants np (a fixed grain position) and ao
  if (!g.attributes.np) g.setAttribute('np', g.attributes.position.clone());
  if (!g.attributes.ao) g.setAttribute('ao', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(1), 1)); return g;
}
function add(parent, g, m, pos, o = {}) {
  const x = new THREE.Mesh(dress(g), m); if (pos) x.position.set(...pos); x.castShadow = o.cast ?? true; x.receiveShadow = o.recv ?? true; parent.add(x); return x;
}
/* parts that move together become one mesh (one draw call instead of many). Their colours and finish go onto the vertices, unless every
   part already has the material m. list: meshes under "to", or skinned to the same bones. */
function fuse(to, list, m, o = {}) {
  to.updateWorldMatrix(true, true); const inv = to.matrixWorld.clone().invert(), n = list.reduce((a, x) => a + x.geometry.attributes.position.count, 0), bones = list[0].skeleton, A = { position: 3, normal: 3, np: 3, ao: 1, ...(m.vertexColors ? { color: 3, fin: 4 } : {}), ...(bones ? { skinIndex: 4, skinWeight: 4 } : {}) }, B = {}, I = [], p = new V3(), M4 = new THREE.Matrix4(), N3 = new THREE.Matrix3(); let at = 0;
  for (const k in A) B[k] = new THREE.BufferAttribute(k === 'skinIndex' ? new Uint16Array(n * 4) : new Float32Array(n * A[k]), A[k]);
  for (const x of list) {
    const g = x.geometry, c = g.attributes.position.count, q = g.attributes, f = x.material; M4.multiplyMatrices(inv, x.matrixWorld); N3.getNormalMatrix(M4); const flip = M4.determinant() < 0;
    for (let i = 0; i < c; i++) { const j = at + i; p.fromBufferAttribute(q.position, i).applyMatrix4(M4); B.position.setXYZ(j, p.x, p.y, p.z); p.fromBufferAttribute(q.normal, i).applyMatrix3(N3).normalize(); B.normal.setXYZ(j, p.x, p.y, p.z); p.fromBufferAttribute(q.np || q.position, i); B.np.setXYZ(j, p.x, p.y, p.z); B.ao.setX(j, q.ao ? q.ao.getX(i) : 1);
      if (B.color) { B.color.setXYZ(j, f.color.r, f.color.g, f.color.b); B.fin.setXYZW(j, f.roughness, f.metalness, f.clearcoat || 0, f.emissiveIntensity > 0 && f.emissive.r > 0 ? f.emissiveIntensity / 2 : 0); }
      if (bones) for (const k of ['skinIndex', 'skinWeight']) B[k].setXYZW(j, q[k].getX(i), q[k].getY(i), q[k].getZ(i), q[k].getW(i)); }
    const ix = g.index, e = ix ? ix.count : c; for (let i = 0; i < e; i += 3) { const a = ix ? ix.getX(i) : i, b = ix ? ix.getX(i + 1) : i + 1, d = ix ? ix.getX(i + 2) : i + 2; I.push(at + a, at + (flip ? d : b), at + (flip ? b : d)); }
    at += c; x.parent.remove(x);
  }
  const g = new THREE.BufferGeometry(); for (const k in B) g.setAttribute(k, B[k]); g.setIndex(I); const x = bones ? new THREE.SkinnedMesh(g, m) : new THREE.Mesh(g, m); x.castShadow = o.cast ?? true; x.receiveShadow = o.recv ?? true; to.add(x); if (bones) { x.frustumCulled = false; x.updateWorldMatrix(true, false); x.bind(bones, x.matrixWorld); } return x;
}
/* a shadow needs only the outline: the second half of the index draws the same mesh with its vertices gathered in cells of this size */
const shadowPart = (x, n) => { const g = x.geometry, all = g.index.count - n; g.setDrawRange(0, n); x.onBeforeShadow = () => g.setDrawRange(n, all); x.onAfterShadow = () => g.setDrawRange(0, n); return x; };
function lightShadow(x, cell) {
  if (x.geometry.userData.outline) return shadowPart(x, x.geometry.userData.outline); // a shape used twice
  const g = x.geometry, p = g.attributes.position, ix = g.index, seen = new Map(), to = new Uint32Array(p.count), I = Array.from(ix.array), n = I.length;
  for (let i = 0; i < p.count; i++) { const k = Math.round(p.getX(i) / cell) * 4096 * 4096 + Math.round(p.getY(i) / cell) * 4096 + Math.round(p.getZ(i) / cell); if (!seen.has(k)) seen.set(k, i); to[i] = seen.get(k); }
  const had = new Set(); for (let i = 0; i < n; i += 3) { const a = to[I[i]], b = to[I[i + 1]], c = to[I[i + 2]]; if (a === b || b === c || a === c) continue; const k = [a, b, c].sort((p, q) => p - q).join(); if (!had.has(k)) { had.add(k); I.push(a, b, c); } } g.setIndex(I); g.userData.outline = n; return shadowPart(x, n);
}
/* a tube that can be re-bent every frame; rings = [[t along curve, radius, push along, piece]]; pieces
   ([colour, roughness] each) lie on one curve and are drawn together, as a sleeve, its cuff and the wrist are */
const TC = new V3(), TD = new V3(), TT = new V3(), TU = new V3(), TB = new V3(), T2 = new V3();
class Tube {
  constructor(parent, m, rings, seg = 28, ao, pieces) { seg = Math.round(seg * .6); // light enough for a phone
    this.r = rings; this.s = seg; const w = seg + 1, L = rings.length, n = L * w, g = this.g = new THREE.BufferGeometry(), I = [], J = [], piece = (i) => rings[i]?.[3] || 0;
    this.P = new Float32Array(n * 3); this.N = new Float32Array(n * 3); this.cs = Float32Array.from({ length: w }, (_, j) => Math.cos(j / seg * Math.PI * 2)); this.sn = Float32Array.from({ length: w }, (_, j) => Math.sin(j / seg * Math.PI * 2)); const np = new Float32Array(n * 3), A = new Float32Array(n).fill(1);
    /* the rings before and after each one, in its own piece: they give the slope there */
    this.a = rings.map((_, i) => i && piece(i - 1) === piece(i) ? i - 1 : i); this.b = rings.map((_, i) => i < L - 1 && piece(i + 1) === piece(i) ? i + 1 : i);
    rings.forEach((r, i) => { for (let j = 0; j < w; j++) { const k = i * w + j; np.set([this.cs[j] * 14, r[0] * 90, this.sn[j] * 14], k * 3); if (ao) A[k] = ao(r[0]); if (this.b[i] > i && j < seg) I.push(k, k + w, k + 1, k + 1, k + w, k + w + 1); } });
    /* the shadow's share: every third ring and every second side */
    for (let i = 0, e; i < L - 1; i = e) { e = i; do e++; while (this.b[e] > e && e < i + 3); if (this.b[i] > i) for (let j = 0; j < seg; j += 2) { const k = i * w + j, d = e * w + j, q = Math.min(2, seg - j); J.push(k, d, k + q, k + q, d, d + q); } }
    g.setAttribute('position', new THREE.BufferAttribute(this.P, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('normal', new THREE.BufferAttribute(this.N, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('np', new THREE.BufferAttribute(np, 3)); g.setAttribute('ao', new THREE.BufferAttribute(A, 1)); g.setIndex([...I, ...J]);
    if (pieces) { const c = new Float32Array(n * 3), f = new Float32Array(n * 4); for (let k = 0; k < n; k++) { const [col, rough] = pieces[piece(k / w | 0)]; c.set([col.r, col.g, col.b], k * 3); f[k * 4] = rough; } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.setAttribute('fin', new THREE.BufferAttribute(f, 4)); }
    this.mesh = shadowPart(add(parent, g, m), I.length); this.mesh.frustumCulled = false;
  }
  bend(curve, flat = 1) { // curve(t, out)
    const { P, N, s, r: R, cs, sn } = this, c = TC, d = TD, T = TT, U = TU.set(0, 0, 1), B = TB; let k = 0;
    for (let i = 0; i < R.length; i++) {
      const r = R[i], nx = R[this.b[i]], pv = R[this.a[i]]; curve(Math.min(r[0], 1), c); curve(Math.max(0, r[0] - .004), d); curve(Math.min(1.0, r[0] + .004), T2); T.subVectors(T2, d).normalize(); c.addScaledVector(T, r[2] || 0);
      U.addScaledVector(T, -U.dot(T)).normalize(); B.crossVectors(T, U);
      curve(Math.min(nx[0], 1), T2); T2.addScaledVector(T, nx[2] || 0); curve(Math.min(pv[0], 1), d); d.addScaledVector(T, pv[2] || 0);
      const sl = clamp((nx[1] - pv[1]) / (T2.distanceTo(d) || 1e-3), -40, 40), l = 1 / Math.hypot(1, sl), q = r[1];
      for (let j = 0; j <= s; j++, k += 3) { const x = cs[j], y = sn[j], f = y * flat; P[k] = c.x + (B.x * x + U.x * f) * q; P[k + 1] = c.y + (B.y * x + U.y * f) * q; P[k + 2] = c.z + (B.z * x + U.z * f) * q; N[k] = (B.x * x + U.x * y - T.x * sl) * l; N[k + 1] = (B.y * x + U.y * y - T.y * sl) * l; N[k + 2] = (B.z * x + U.z * y - T.z * sl) * l; }
    }
    this.g.attributes.position.needsUpdate = this.g.attributes.normal.needsUpdate = true;
  }
}
/* the two curves he is made of: an arm (three corners rounded off) and a leg. The points are set each frame, nothing is made anew */
const cubic = () => { const p = [new V3(), new V3(), new V3(), new V3()], f = (q, o) => { const s = 1 - q, a = s * s * s, b = 3 * s * s * q, c = 3 * s * q * q, d = q * q * q; return o.set(a * p[0].x + b * p[1].x + c * p[2].x + d * p[3].x, a * p[0].y + b * p[1].y + c * p[2].y + d * p[3].y, a * p[0].z + b * p[1].z + c * p[2].z + d * p[3].z); }; f.p = p; return f; };
const quad = () => { const p = [new V3(), new V3(), new V3()], f = (q, o) => { const s = 1 - q, a = s * s, b = 2 * q * s, c = q * q; return o.set(a * p[0].x + b * p[1].x + c * p[2].x, a * p[0].y + b * p[1].y + c * p[2].y, a * p[0].z + b * p[1].z + c * p[2].z); }; f.p = p; return f; };
const capped = (r, n = 10, taper = 0) => { const o = []; for (let i = 0; i <= 4; i++) { const a = i / 4 * Math.PI / 2; o.push([0, r * (1 - taper) * Math.sin(a) + .001, -r * (1 - taper) * Math.cos(a)]); } for (let i = 1; i < n; i++) o.push([i / n, r * (1 - taper * Math.abs(i / n * 2 - 1) ** 2)]); for (let i = 4; i >= 0; i--) { const a = i / 4 * Math.PI / 2; o.push([1, r * (1 - taper) * Math.sin(a) + .001, r * (1 - taper) * Math.cos(a)]); } return o; };
const path = (pts, closed = false) => new THREE.CatmullRomCurve3(pts.map(v), closed, 'catmullrom', .5);
function rrect(w, h, r) { const s = new THREE.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, 1.5 * Math.PI); return s; }
const slab = (w, h, r, d, b) => { const g = new THREE.ExtrudeGeometry(rrect(w - 2 * b, h - 2 * b, Math.max(.1, r - b)), { depth: d - 2 * b, bevelThickness: b, bevelSize: b, bevelSegments: 2, curveSegments: 6 }); g.translate(0, 0, b - d / 2); return g; };

/* skin a mesh to shared bones; w(x,y,z) returns [[bone index, weight], ...] and the rest goes to bone 0 */
function skinned(parent, g, m, skel, w) {
  dress(g); const p = g.attributes.position, n = p.count, SI = new Uint16Array(n * 4), SW = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { const l = w(p.getX(i), p.getY(i), p.getZ(i)).filter((q) => q[1] > .001).sort((a, b) => b[1] - a[1]).slice(0, 4), s = l.reduce((a, q) => a + q[1], 0) || 1; l.forEach((q, k) => { SI[i * 4 + k] = q[0]; SW[i * 4 + k] = q[1] / s; }); }
  g.setAttribute('skinIndex', new THREE.BufferAttribute(SI, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(SW, 4));
  const x = new THREE.SkinnedMesh(g, m); x.castShadow = x.receiveShadow = true; x.frustumCulled = false; parent.add(x); x.updateWorldMatrix(true, false); x.bind(skel, x.matrixWorld); return x;
}
const bone = (parent, pos, at = [0, 0, 0]) => { const b = new THREE.Bone(); b.position.set(pos[0] - at[0], pos[1] - at[1], pos[2] - at[2]); b.userData.r = b.position.clone(); parent.add(b); return b; };

/* ---------- build Sam ---------- */
export function buildSam(D) {
  const root = new THREE.Group(), S = { root };
  /* spine: pelvis > waist > chest, a swinging jacket hem, and two collarbones */
  const pel = bone(root, [0, 140, 0]), spn = bone(pel, [0, 185, 0], [0, 140, 0]), chs = bone(spn, [0, 228, 0], [0, 185, 0]), hem = bone(pel, [0, 176, 0], [0, 140, 0]), cR = bone(chs, [-20, 250, 0], [0, 228, 0]), cL = bone(chs, [20, 250, 0], [0, 228, 0]);
  const tor = new THREE.Group(); tor.position.y = -228; chs.add(tor); root.updateMatrixWorld(true); // things that ride on the chest, in rest coordinates
  Object.assign(S, { pel, spn, chs, hem, cR, cL, tor }); const spine = new THREE.Skeleton([pel, spn, chs, hem, cR, cL]);
  const torsoW = (x, y) => { const t1 = smooth(y, 152, 206), t2 = smooth(y, 192, 244), h = 1 - smooth(y, 132, 172), c = smooth(Math.abs(x), 19, 34) * smooth(y, 230, 254) * .85, p = 1 - t1, s = t1 * (1 - t2), q = t1 * t2; return [[0, p * (1 - h * .9)], [3, p * h * .9], [1, s], [2, q * (1 - c)], [x < 0 ? 4 : 5, q * c]]; };
  const G = {}; for (const k in D) if (k[0] !== '_') G[k] = unpack(D[k]);
  { const h = D.hair.s, n = G.hair.attributes.np; for (let i = 0; i < h.length; i++) n.array[i] = h[i] / 32; } // strands follow each lock of hair
  const worn = [['jacket', 'navy'], ['shirt', 'cream'], ['lapel', 'navyDk'], ['collar', 'navyDk'], ['scollar', 'cream'], ['square', 'gold'], ['welt', 'navyDk'], ['flap', 'navyDk']].map(([k, m]) => skinned(root, G[k], M[m], spine, torsoW));
  { const g = dress(new THREE.CylinderGeometry(11.4, 12.2, 38, 24, 1, true)); g.translate(0, 276, -1); g.attributes.ao.array.fill(.62); worn.push(skinned(root, g, M.skinHand, spine, () => [[2, 1]])); }
  D._btn.slice(0, 2).forEach((z, i) => { const g = new THREE.LatheGeometry([[0, 1.1], [2, 1.2], [2.5, 1.7], [3.2, 1.6], [3.5, .8], [3.4, 0]].reverse().map((p) => new THREE.Vector2(...p)), 16); g.rotateX(Math.PI / 2); g.translate(0, [178, 154][i], z - .2); worn.push(skinned(root, g, M.brass, spine, () => torsoW(0, [178, 154][i]))); });
  lightShadow(fuse(root, worn, M.coat), 9);
  const bow = new THREE.Group(); bow.position.set(0, 264.5, 24.5); bow.rotation.x = -.12; tor.add(bow); add(bow, G.bow, M.gold); add(bow, G.knot, M.gold); fuse(bow, [...bow.children], M.gold, { cast: false }); S.bow = bow;

  /* head */
  const neckP = new THREE.Group(), head = new THREE.Group(); S.head = head;
  neckP.position.set(0, 282, -2); tor.add(neckP); head.position.set(0, 6, 2); head.scale.setScalar(1.3); neckP.add(head); S.neckP = neckP;
  /* face: a jaw that drops, cheeks that lift with a smile, and hair that trails behind quick turns */
  const sk = bone(head, [0, 0, 0]), jaw = bone(sk, [0, 14, 8]), ckR = bone(sk, [-21, 25, 33]), ckL = bone(sk, [21, 25, 33]), hb = bone(sk, [8, 84, 14]); root.updateMatrixWorld(true); Object.assign(S, { jaw, ckR, ckL, hb }); const face = new THREE.Skeleton([sk, jaw, ckR, ckL, hb]);
  const faceW = (x, y, z) => { const jw = (1 - smooth(y, 3, 17)) * smooth(z, -4, 20), ax = Math.abs(x), ck = .92 * Math.exp(-((ax - 21) ** 2 + (y - 25) ** 2 + ((z - 33) * .8) ** 2) / 150) * (1 - jw); return [[0, 1 - jw - ck], [1, jw], [x < 0 ? 2 : 3, ck]]; };
  lightShadow(skinned(head, G.head, M.skin, face, faceW), 8); const beard = [skinned(head, G.beard, M.beard, face, faceW)];
  beard.push(skinned(head, G.stache, M.beard, face, (x, y) => { const c = smooth(Math.abs(x), 4, 19) * .62 * smooth(y, 7, 17), w = (1 - smooth(y, 6, 16)) * .75; return [[0, 1 - c - w], [x < 0 ? 2 : 3, c], [1, w]]; })); fuse(head, beard, M.beard, { cast: false });
  lightShadow(skinned(head, G.hair, M.hair, face, (x, y, z) => { const w = Math.max(smooth(x, 14, 62) * smooth(y, 76, 98), .45 * smooth(y, 96, 124)) * smooth(z, -40, 0); return [[0, 1 - w], [4, w]]; }), 8);
  const F = D._face, fz = (x, y) => { const a = clamp((x - F.x0) / F.s, 0, F.z[0].length - 1.001), b = clamp((y - F.y0) / F.s, 0, F.z.length - 1.001), i = a | 0, j = b | 0, u = a - i, w = b - j; return (F.z[j][i] * (1 - u) + F.z[j][i + 1] * u) * (1 - w) + (F.z[j + 1][i] * (1 - u) + F.z[j + 1][i + 1] * u) * w; };
  S.eyes = [-1, 1].map((s) => {
    const e = new THREE.Group(); e.position.set(s * 14, 42, fz(14, 42) - 5.6); e.rotation.y = s * .16; head.add(e);
    const ball = new THREE.Group(); e.add(ball); const b = add(ball, new THREE.SphereGeometry(6.5, 18, 12), M.eye); b.scale.set(1, 1, .82);
    const g1 = new THREE.Mesh(new THREE.SphereGeometry(1.95, 12, 8), glint), g2 = new THREE.Mesh(new THREE.SphereGeometry(1.0, 8, 6), glint); g1.position.set(1.9 - s * .3, 2.5, 4.55); g2.position.set(-1.6 - s * .3, -2.6, 4.7); g1.scale.z = g2.scale.z = .3; ball.add(g1, g2); fuse(ball, [b, g1, g2], M.gear, { cast: false });
    const lid = (up) => { const g = new THREE.Group(), h = add(g, new THREE.SphereGeometry(7.15, 18, 7, 0, Math.PI * 2, 0, Math.PI / 2), M.skinHand); if (!up) { h.rotation.x = Math.PI; h.castShadow = false; } else { const l = add(g, new THREE.TorusGeometry(7.15, .62, 5, 18, Math.PI), M.lash); l.rotation.x = Math.PI / 2; fuse(g, [h, l], M.gear, { cast: false }); } g.scale.set(1.04, 1, .86); e.add(g); return g; };
    return { ball, up: lid(true), lo: lid(false) };
  });
  S.brows = [-1, 1].map((s) => { const b = new Tube(head, M.brow, capped(2.05, 12, .42), 14); b.mesh.castShadow = false; b.k = [0, 0, 0]; b.f = (t, o) => { const [raise, tilt, arch] = b.k, x = lerp(5.4, 24, t), y = 58 + raise + tilt * (1 - t) + arch * Math.sin(Math.PI * Math.min(1, t * .9 + .12)) - 1.6 * t; return o.set(s * x, y, fz(s * x, y) + 1.35); }; return b; });
  S.browShape = (i, raise, tilt, arch) => { const b = S.brows[i]; b.k[0] = raise; b.k[1] = tilt; b.k[2] = arch; b.bend(b.f, .8); };
  S.mouth = new Tube(head, M.ink, capped(1.3, 16, .3), 12); S.mouth.mesh.castShadow = false; const mk = { w: 0, c: 0, open: 0, skew: 0 }, lips = (t, o) => { const x = (t - .5) * 2 * mk.w, y = 14.6 + mk.c * (t * 2 - 1) ** 2 - mk.c * .45 + mk.skew * (t - .5) + mk.open * 1.6; return o.set(x, y, fz(x, y) + .7); };
  const mg = new THREE.PlaneGeometry(1, 1, 18, 6), tg = new THREE.PlaneGeometry(1, 1, 14, 4), mo = add(head, mg, M.ink, null, { cast: false }), to = add(head, tg, M.coral, null, { cast: false }); mo.frustumCulled = to.frustumCulled = false;
  S.mouthShape = (w, c, open, skew) => {
    const Y = 14.6; c *= 1 - .62 * open; mk.w = w; mk.c = c; mk.open = open; mk.skew = skew; S.mouth.bend(lips); mo.visible = to.visible = open > .3;
    if (open > .3) { const fill = (g, a0, a1, b0, b1, ww, dz) => { const p = g.attributes.position, W = g.parameters.widthSegments + 1, H = g.parameters.heightSegments + 1; for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const u = i / (W - 1) * 2 - 1, k = Math.sqrt(Math.max(0, 1 - u * u)), top = Y + c * u * u * a1 - c * .45 + open * 1.6 + a0 * k, bot = Y + c * u * u * a1 - c * .45 + open * 1.6 + b0 * k + b1, y = lerp(top, bot, j / (H - 1)), x = u * ww; p.setXYZ(j * W + i, x, y, fz(x, y) + dz); } p.needsUpdate = true; g.computeVertexNormals(); };
      fill(mg, 0, 1, -8.5 * open, 0, w, .75); { const p = tg.attributes.position, m = Y - c * .45 + open * 1.6; for (let j = 0; j < 5; j++) for (let i = 0; i < 15; i++) { const u = (i / 14 * 2 - 1) * .78, bot = m + c * u * u - 8.1 * open * Math.sqrt(1 - u * u), top = Math.max(bot, m - (5.1 - 1.1 * u * u) * open), x = u * w, y = lerp(top, bot, j / 4); p.setXYZ(j * 15 + i, x, y, fz(x, y) + 1); } p.needsUpdate = true; tg.computeVertexNormals(); } }
  };
  /* glasses */
  const gl = new THREE.Group(); gl.position.set(0, 0, 49.6); head.add(gl); S.glasses = gl;
  const lens = [], wire = []; for (const s of [-1, 1]) { const r = new THREE.Group(); r.position.set(s * 14.1, 42.5, 0); r.rotation.y = s * .13; gl.add(r); const pts = rrect(27, 23, 8).getSpacedPoints(56).slice(0, -1).map((p) => new V3(p.x, p.y, 0));
    wire.push(add(r, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 60, 1.5, 7, true), M.frame)); const l = new THREE.Mesh(new THREE.ShapeGeometry(rrect(26, 22, 7.5), 8), lensMat); r.add(l); lens.push(l);
    wire.push(add(gl, new THREE.TubeGeometry(path([[s * 27.6, 47.5, -1.8], [s * 36, 49.3, -8], [s * 44.4, 50.6, -26], [s * 47, 51, -44], [s * 47.4, 49, -53], [s * 46.6, 40, -60]]), 16, 1.25, 7), M.frame)); }
  wire.push(add(gl, new THREE.TubeGeometry(path([[-2, 44.6, .1], [-.8, 46.3, 1], [.8, 46.3, 1], [2, 44.6, .1]]), 8, 1.4, 7), M.frame)); fuse(gl, wire, M.gear, { cast: false }); fuse(gl, lens, lensMat, { cast: false, recv: false });

  /* legs and shoes */
  S.legs = [-1, 1].map((s) => { const R = [[0, 15.8]]; for (let i = 1; i <= 26; i++) { const t = i / 26; R.push([t, lerp(15.6, 13.2, smooth(t, .1, .9)) - 3.6 * smooth(t, .9, 1) + .7 * Math.max(0, Math.sin(t * 38 + s * .5)) * smooth(t, .68, .86) * (1 - smooth(t, .92, 1))]); } const l = new Tube(root, M.pants, R, 32, (t) => .3 + .7 * smooth(t, .03, .3)); l.f = quad(); return l; });
  S.feet = [-1, 1].map((s) => {
    const g = new THREE.Group(), th = Math.PI / 2 - s * .52, o = new V3(s * 26 + Math.cos(th) * 5, 24.3, -4 + Math.sin(th) * 5); g.rotation.order = 'YZX'; g.scale.setScalar(1.12); root.add(g); for (const [k, m] of [['upper', 'white'], ['sole', 'white'], ['out', 'blue'], ['toe', 'blue'], ['heel', 'blue'], ['collar', 'strap'], ['strap', 'strap'], ['lace', 'brass']]) add(g, G['sh_' + k], M[m]); lightShadow(fuse(g, [...g.children], M.gear), 7);
    const pv = new V3(), e = new THREE.Euler(0, 0, 0, 'YZX'); return { g, roll(r, turn = 0) { // r > 0 lifts the heel, r < 0 lifts the toes
      pv.set(r > 0 ? 17 : -12, -21.5, 0); g.rotation.set(0, -th + turn * s, -r); e.set(0, -th + turn * s, 0); const a = pv.clone().multiplyScalar(1.12), b = a.clone().applyEuler(g.rotation); a.applyEuler(e); g.position.copy(o).add(a).sub(b); g.updateMatrix(); }, ankle: new V3(-4.4, 23.4, 0) };
  });

  /* arms: built for Sam's right (viewer's left); the other side is mirrored */
  S.arms = [1, -1].map((mx, idx) => {
    const a = new THREE.Group(); a.scale.x = mx; tor.add(a);
    const R = []; for (let i = 0; i < 5; i++) R.push([0, 15.3 * Math.sin(i / 5 * Math.PI / 2) + .01, -15.3 * Math.cos(i / 5 * Math.PI / 2)]); R.push([0, 15.2]); /* the shoulder, the sleeve, its cuff and the wrist */ for (let i = 1; i <= 26; i++) { const t = i / 26; R.push([t * .85, lerp(15.2, 12.9, smooth(t, 0, .8)) + .45 * Math.sin(t * 40) * Math.exp(-(((t - .52) / .13) ** 2)) + .5 * smooth(t, .85, 1)]); } R.push([.85, 12.6, .9], [.85, 9.5, .7]);
    for (const [t, q] of [[.82, 10.6], [.9, 10.8], [.915, 10.5], [.918, 9.6], [.9, 7]]) R.push([t, q, 0, 1]); for (const [t, q] of [[.86, 6.6], [.93, 6.3], [1, 6.2]]) R.push([t, q, 0, 2]);
    const limb = new Tube(a, M.limb, R, 30, null, [[M.navy.color, .86], [M.cream.color, .8], [M.skinHand.color, .55]]); limb.f = cubic();
    const hand = new THREE.Group(); hand.scale.setScalar(.94); a.add(hand); const h = rigHand(G.hand, D._fingers); hand.add(lightShadow(h.mesh, 6));
    if (idx === 1) { // watch and clipboard on Sam's left
      const w = new THREE.Group(); w.position.set(0, -4.6, 0); hand.add(w); const band = add(w, new THREE.CylinderGeometry(7.6, 7.6, 5, 24, 1, true), M.black); band.scale.z = .98; const f = add(w, slab(10.5, 11.5, 3.4, 3.4, 1), M.black, [0, 0, -7.9]); f.rotation.y = Math.PI;
      const c = new THREE.Group(); hand.add(c); c.position.set(12.4, -14, 25); c.rotation.set(0, Math.PI / 2, 0); const b = new THREE.Group(); c.add(b); b.rotation.set(0, 0, Math.PI); S.board = b; b.scale.set(-1.02, 1.02, 1.02);
      const gear = [band, f, add(b, slab(53, 69, 7, 3, .9), M.frame), add(b, slab(48, 64, 5, 1.2, .3), M.paper, [0, 0, 1.6])]; S.sheet = add(b, new THREE.PlaneGeometry(46, 62), new THREE.MeshStandardMaterial({ roughness: .8 }), [0, 0, 2.35], { cast: false }); S.sheet.visible = false; S.lines = []; // S.sheet: a picture on the clipboard, in place of the ticks
      gear.push(add(b, slab(21, 9.5, 3, 4.6, 1.2), M.brass, [0, 33, 2.4]), add(b, new THREE.TorusGeometry(3, 1, 7, 16), M.brass, [0, 38.6, 1.6])); lightShadow(fuse(hand, gear, M.gear), 7);
      S.ticks = [12, -10].map((y) => { const g = new THREE.Group(); g.position.set(-8.4, y, 0); b.add(g); add(g, new THREE.TubeGeometry(path([[-7.6, 0, 2.5], [-2, -5.8, 2.5], [-1.6, -5.8, 2.5], [7.6, 6, 2.5]]), 14, 1.45, 6), M.green, null, { cast: false }); S.lines.push(add(b, new THREE.CapsuleGeometry(1.25, 11, 3, 8).rotateZ(Math.PI / 2), M.blue, [11.5, y, 2.4])); return g; }); S.lines = [fuse(b, S.lines, M.blue, { cast: false })];
    }
    if (idx === 0) { // what he can hold in his right hand: hidden until a move asks for it
      const hold = (f) => { const g = new THREE.Group(); hand.add(g); f(g); g.visible = false; return g; };
      S.props = {
        stamp: hold((g) => { g.position.set(0, 13, 9.5); g.rotation.z = Math.PI / 2; add(g, new THREE.CapsuleGeometry(4.6, 17, 6, 18), M.wood); add(g, new THREE.SphereGeometry(6.6, 20, 14), M.wood, [0, -12, 0]); add(g, new THREE.CylinderGeometry(4, 5.4, 8, 20), M.brass, [0, 15, 0]); add(g, slab(27, 27, 6, 7, 1.4).rotateX(Math.PI / 2), M.wood, [0, 22, 0]); fuse(g, [...g.children], M.gear); add(g, slab(24, 24, 5, 3, .6).rotateX(Math.PI / 2), M.green, [0, 26.5, 0]); }),
        pen: hold((g) => { g.position.set(7, 20, 9); g.rotation.set(.5, 0, -.35); add(g, new THREE.CylinderGeometry(2.3, 2.3, 34, 14), M.blue, [0, 0, 0]); add(g, new THREE.ConeGeometry(2.3, 7, 14), M.brass, [0, 20.4, 0]); add(g, new THREE.CylinderGeometry(2.5, 2.5, 5, 14), M.brass, [0, -17, 0]); fuse(g, [...g.children], M.gear); }),
        page: hold((g) => { g.position.set(0, 21, 7); g.quaternion.copy(quat(A.give.f, A.give.n).invert()); add(g, slab(60, 78, 3, 1.6, .5), M.paper, [4, 30, 0]); S.page = add(g, new THREE.PlaneGeometry(57, 75), new THREE.MeshStandardMaterial({ roughness: .8 }), [4, 30, 1], { cast: false }); S.page.visible = false; }),
        post: hold((g) => { g.position.set(0, 17, 6); g.quaternion.copy(quat(A.postOver.f, A.postOver.n).invert()); S.post = posting(g); S.post.position.y = -34; }),
      };
    }
    return { a, limb, hand, h, sh: new V3(-32, 260.5, -1) };
  });
  /* the posting he lets go of, and the bin it lands in; and the stamp's mark on his clipboard. All hidden until a move needs them */
  S.fall = posting(root); S.fall.visible = false; S.bin = new THREE.Group(); S.bin.position.set(-118, 0, 34); root.add(S.bin); S.bin.visible = false;
  { const c = mat('#e5412f', { roughness: .5 }); c.side = THREE.DoubleSide; add(S.bin, new THREE.CylinderGeometry(38, 30, 66, 36, 1, true), c, [0, 33, 0]); add(S.bin, new THREE.TorusGeometry(38, 2.6, 8, 36).rotateX(Math.PI / 2), M.cream, [0, 66, 0]); add(S.bin, new THREE.CircleGeometry(30, 28).rotateX(-Math.PI / 2), c, [0, 1, 0]); }
  S.seal = new THREE.Group(); S.seal.position.set(1, -5, 3); S.board.add(S.seal); S.seal.visible = false; add(S.seal, new THREE.CylinderGeometry(20, 20, 1.6, 36).rotateX(Math.PI / 2), M.green, null, { cast: false }); add(S.seal, new THREE.TubeGeometry(path([[-10, 0, 1.4], [-3, -7.4, 1.4], [-2.4, -7.4, 1.4], [10.5, 8, 1.4]]), 24, 2.3, 8), M.cream, null, { cast: false });
  return S;
}
/* a job posting, drawn once: a heading, the title and lines */
let postTex; const postMap = () => { if (postTex) return postTex; const c = document.createElement('canvas'); c.width = 138; c.height = 186; const g = c.getContext('2d'), b = (x, y, w, h, f) => { g.fillStyle = f; g.fillRect(x, y, w, h); }; b(0, 0, 138, 186, '#fffdf7'); b(0, 0, 138, 32, '#f7b84a'); b(12, 46, 92, 12, '#17233f'); b(12, 64, 60, 12, '#17233f'); for (let i = 0; i < 6; i++) b(12, 94 + i * 14, i % 3 === 2 ? 68 : 114, 6, '#a9b4c8'); postTex = new THREE.CanvasTexture(c); postTex.colorSpace = THREE.SRGBColorSpace; postTex.anisotropy = 4; return postTex; };
function posting(p) { const g = new THREE.Group(); p.add(g); add(g, slab(52, 70, 3, 1.6, .5), M.paper); add(g, new THREE.PlaneGeometry(50, 67.4), new THREE.MeshStandardMaterial({ roughness: .8, map: postMap() }), [0, 0, 1], { cast: false }); return g; }
function rigHand(g0, FD) {
  const g = g0.clone(); g.userData = {}; // (a copy shares this object with the original)
  const P = g.attributes.position, n = P.count, SI = new Uint16Array(n * 4), SW = new Float32Array(n * 4), list = [...FD.f, FD.t].map(([a, b, r]) => ({ a: v(a), b: v(b), r, L: v(a).distanceTo(v(b)), d: v(b).sub(v(a)).normalize() }));
  const bones = [new THREE.Bone()], p = new V3(), q = new V3();
  list.forEach((f, i) => { const b1 = new THREE.Bone(), b2 = new THREE.Bone(); b1.position.copy(f.a); b2.position.copy(f.d).multiplyScalar(f.L * .5); bones[0].add(b1); b1.add(b2); bones.push(b1, b2); f.b1 = b1; f.b2 = b2; f.ax = new V3().crossVectors(f.d, i < 4 ? new V3(0, 0, 1) : new V3(-.75, .1, .8)).normalize(); });
  for (let i = 0; i < n; i++) { p.fromBufferAttribute(P, i); let best = 1e9, bi = 0, bs = 0, bd = 0; list.forEach((f, k) => { q.subVectors(p, f.a); const s = q.dot(f.d), t = clamp(s, 0, f.L), d = q.addScaledVector(f.d, -t).length(); if (d - f.r < best) { best = d - f.r; bi = k; bs = s; bd = d; } });
    const f = list[bi], near = 1 - smooth(bd, f.r + 1.2, f.r + 4.5), w1 = smooth(bs, -2.5, 3.5) * near, w2 = smooth(bs, f.L * .5 - 2.6, f.L * .5 + 2.6) * near; SI.set([0, 1 + bi * 2, 2 + bi * 2, 0], i * 4); SW.set([1 - w1, Math.max(0, w1 - w2), Math.min(w1, w2), 0], i * 4); }
  g.setAttribute('skinIndex', new THREE.BufferAttribute(SI, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(SW, 4));
  const mesh = new THREE.SkinnedMesh(g, M.skinHand); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; mesh.add(bones[0]); mesh.updateMatrixWorld(true); mesh.bind(new THREE.Skeleton(bones));
  return { mesh, curl(c) { list.forEach((f, i) => { const k = c[4 - i] ?? 0, th = i === 4; f.b1.quaternion.setFromAxisAngle(f.ax, k * (th ? .75 : 1.4)); f.b2.quaternion.setFromAxisAngle(f.ax, k * (th ? .95 : 1.75)); }); } };
}

/* ---------- poses. arm = {w wrist, p elbow side, f fingers point, n palm faces, c curl [thumb,index,middle,ring,little], k stiffness, at rides on the head} ---------- */
const A = {
  rest: { w: [-49, 176, 8], p: [-1, .1, -.7], f: [.06, -1, .16], n: [1, .05, -.15], c: [.16, .2, .27, .33, .38], k: 12, z: .42 },
  restB: { w: [-47, 178, 14], p: [-1, .1, -.8], f: [.1, -1, .22], n: [.95, .05, -.4], c: [.22, .3, .38, .42, .46], k: 12, z: .42 },
  wave: { w: [-84, 264, 28], p: [-.7, -1, -.25], f: [-.14, 1, .1], n: [.08, 0, 1], c: [-.12, .02, 0, .03, .07] },
  pull: { w: [-58, 226, 40], p: [-1, -.6, -.5], f: [-.5, .75, .4], n: [.3, -.5, .8], c: [.6, .25, .9, 1, 1] },
  point: { w: [-96, 236, 46], p: [-.4, -1, -.3], f: [-.86, .42, .34], n: [.1, -.75, .5], c: [.75, 0, .95, 1, 1] },
  jab: { w: [-88, 233, 50], p: [-.5, -1, -.3], f: [-.78, .5, .38], n: [.1, -.75, .5], c: [.75, .06, .95, 1, 1] },
  chin: { w: [-23, 268, 57], p: [-1, -.8, .15], f: [.42, .9, -.08], n: [-.15, .1, -1], c: [.05, .5, .9, .95, 1], at: 1 },
  chinTap: { w: [-23, 267, 58], p: [-1, -.8, .15], f: [.42, .9, -.04], n: [-.15, .1, -1], c: [.05, .22, .9, .95, 1], at: 1 },
  bow: { w: [-31, 238, 50], p: [-1, -.35, .1], f: [.72, .66, -.2], n: [.1, -.1, -1], c: [.45, .4, .55, .75, .85] },
  glasses: { w: [-41, 303, 68], p: [-.8, -1, .1], f: [.12, 1, -.12], n: [.55, 0, -.85], c: [.5, .06, .8, .95, 1], at: 1 },
  shrug: { w: [-84, 212, 40], p: [-.4, -1, -.5], f: [-.8, .12, .58], n: [-.1, 1, .05], c: [-.2, .08, .12, .18, .24] },
  wind: { w: [-62, 206, 30], p: [-1, -.5, -.7], f: [-.1, .55, .8], n: [.8, .1, -.4], c: [.95, 1, 1, 1, 1] },
  fist: { w: [-74, 284, 28], p: [-.8, -1, 0], f: [.02, 1, .05], n: [.75, 0, -.65], c: [1, 1.05, 1.05, 1.05, 1.05], k: 24, z: .5 },
  yes: { w: [-66, 244, 40], p: [-.9, -1, -.2], f: [-.02, 1, .14], n: [.75, 0, -.65], c: [1, 1.05, 1.05, 1.05, 1.05], k: 24, z: .5 },
  high: { w: [-80, 322, 14], p: [-1, -.1, .1], f: [-.2, 1, .02], n: [.25, .05, 1], c: [.95, 1, 1, 1, 1] },
  highB: { w: [-78, 302, 22], p: [-1, -.4, .1], f: [-.1, 1, .06], n: [.35, .05, .9], c: [.95, 1, 1, 1, 1] },
  hover: { w: [28, 218, 70], p: [-1, -.8, .1], f: [.84, .1, -.1], n: [0, -.3, -1], c: [.6, .05, .9, 1, 1] },
  tap: { w: [31, 215, 62], p: [-1, -.8, .1], f: [.86, .12, -.12], n: [0, -.3, -1], c: [.6, .02, .9, 1, 1], k: 28, z: .7 },
  hold: { w: [-74, 190, 24], p: [-.6, .1, -1], f: [.22, -.95, .06], n: [.95, .22, .05], c: [.62, .62, .66, .7, .74], k: 15, z: .5 },
  read: { w: [-70, 204, 46], p: [-.8, -.3, -1], f: [.12, -.86, .5], n: [.97, .14, .02], c: [.62, .62, .66, .7, .74] },
  show: { w: [-80, 226, 48], p: [-.6, -1, -.3], f: [-.45, -.88, .1], n: [.88, -.45, .06], c: [.62, .62, .66, .7, .74] },
  lift: { w: [-84, 214, 34], p: [-.7, -.7, -.5], f: [-.42, -.9, .1], n: [.9, -.42, .05], c: [.62, .62, .66, .7, .74] },
  thumb: { w: [-72, 250, 56], p: [-.9, -1, -.2], f: [.16, .02, 1], n: [1, .06, -.14], c: [-.35, 1.05, 1.08, 1.08, 1.08], k: 24, z: .5 },
  thumbB: { w: [-68, 240, 48], p: [-.9, -1, -.2], f: [.16, -.06, 1], n: [1, .06, -.14], c: [.2, 1.05, 1.08, 1.08, 1.08] },
  ear: { w: [-66, 300, 14], p: [-1, -.7, .1], f: [.3, 1, -.12], n: [.5, -.05, 1], c: [.05, .3, .26, .24, .26], at: 1 },
  up: { w: [-62, 252, 66], p: [-.7, -1, -.2], f: [-.3, -.94, .1], n: [.94, -.3, .06], c: [.62, .62, .66, .7, .74] },
  /* the right hand with something in it: a stamp, a pen, a page */
  stampUp: { w: [-52, 284, 46], p: [-.7, -1, -.4], f: [.1, .35, 1], n: [0, -1, .35], c: [.9, .95, 1, 1, 1] },
  penUp: { w: [-56, 268, 56], p: [-.8, -1, -.3], f: [-.5, .5, .72], n: [.2, -.8, .5], c: [.62, .5, .62, .95, 1] },
  give: { w: [-54, 212, 78], p: [-1, -1, -.2], f: [.12, .72, .7], n: [.05, .7, -.7], c: [.5, .42, .46, .5, .56] },
  take: { w: [18, 214, 66], p: [-1, -.7, .1], f: [.8, .25, .1], n: [.1, .2, -1], c: [.5, .4, .5, .6, .7] },
  /* the client portal's moves (Dec 23, 2026) */
  yesUp: { w: [-84, 284, 36], p: [-.9, -1, -.1], f: [.04, 1, .1], n: [.75, 0, -.65], c: [1, 1.05, 1.05, 1.05, 1.05], k: 26, z: .5 },
  yesIn: { w: [-68, 222, 48], p: [-1, -.7, -.5], f: [.02, .92, .4], n: [.85, .1, -.5], c: [1, 1.05, 1.05, 1.05, 1.05], k: 30, z: .48 },
  postRead: { w: [-48, 246, 70], p: [-1, -1, -.1], f: [-.55, .15, .6], n: [-.2, -1, .05], c: [.55, .5, .62, .72, .8] },
  postOver: { w: [-104, 238, 40], p: [-.4, -1, -.5], f: [-.9, .02, .3], n: [0, -1, .05], c: [.55, .5, .62, .72, .8] },
  postGone: { w: [-104, 240, 40], p: [-.4, -1, -.5], f: [-.9, .12, .3], n: [0, -1, .05], c: [-.2, -.05, -.04, 0, .05], k: 26 },
  flat: { w: [-42, 200, 48], p: [-.9, -.4, -1], f: [.2, -.6, .8], n: [1, .12, -.16], c: [.62, .62, .66, .7, .74] },
  sealUp: { w: [-8, 266, 66], p: [-1, -.5, .1], f: [1, .1, -.05], n: [0, .55, -.83], c: [.9, .95, 1, 1, 1] },
  sealHit: { w: [-3, 239, 66], p: [-1, -.5, .1], f: [1, 0, -.05], n: [0, .6, -.8], c: [.9, .95, 1, 1, 1], k: 34, z: .8 },
  shake: { w: [-70, 212, 74], p: [-.8, -1, -.3], f: [-.5, .08, .86], n: [.86, .06, .5], c: [-.3, .08, .1, .13, .18] },
  hip: { w: [-57, 200, 16], p: [-1, .1, -.35], f: [.62, -.5, .5], n: [.5, -.2, -.85], c: [.1, .5, .6, .7, .8] },
  open: { w: [-86, 214, 48], p: [-.3, -1, -.5], f: [-.78, .1, .62], n: [-.05, 1, .12], c: [-.15, .08, .12, .18, .24] },
};
/* body: head [pitch,yaw,roll] · lean [forward,side] · twist · wt which leg carries him (-1..1) · dip bends the knees · sh [his right, his left] shoulder · look eyes beyond the head */
const base = { R: A.rest, L: A.hold, head: [0, 0, 0], lean: [0, 0], twist: 0, wt: 0, dip: 0, sh: [0, 0], brow: [0, 0, 0, 0], arch: 3.2, mouth: [7.6, 4.1, 0, 0], squint: 0, look: null, tap: 0 };
const smile = { mouth: [9.4, 6.5, 0, .4], brow: [1.8, 0, 2.1, 0], squint: .4 }, grin = { mouth: [9.4, 6.4, .6, .3], brow: [2.8, 0, 3, 0], squint: .35 };
const MOODS = {
  neutral: {},
  happy: { ...smile, head: [.02, 0, .05], wt: .35 },
  thinking: { R: A.chin, mouth: [5.6, .5, 0, 1.6], brow: [-1.2, -1.2, 4.2, .6], head: [-.04, .15, -.09], look: [.4, .55], wt: .75, lean: [.015, .02], twist: .06 },
  celebrating: { R: A.high, L: A.lift, ...grin, mouth: [9.8, 6.6, 1, 0], brow: [3.6, 0, 3.6, 0], head: [-.08, 0, 0], sh: [3, 1] },
};
/* moves: each step is [seconds, pose change, arm travel time]. Every one winds up first, lands on a different beat each time (v = random), and settles.
   The names match the Rive triggers; the "idle" ones below play by themselves. */
const MOVES = {
  wave: (v) => ({ t: 1.35 + v.n * .52, osc: [.4, v.n], k: [
    [0, { head: [.05, 0, .02], brow: [1, 0, 1, 0], dip: 2.5, R: A.restB, wt: .2 }, .2],
    [.13, { R: A.wave, head: [-.03, -.05, -.1 * v.a], ...grin, brow: [4, 0, 4.2, 0], wt: .7, lean: [0, -.025], twist: -.05, sh: [2, 0] }, .46],
    [.75, { R: A.wave, head: [0, -.03, -.07 * v.a], ...grin, wt: .6, lean: [0, -.015], sh: [1, 0] }],
    [.85 + v.n * .52, { ...smile, head: [.03, 0, .03], wt: .2 }, .55]] }),
  point: (v) => ({ t: 2.6, k: [
    [0, { R: A.pull, head: [.02, -.12, .02], look: [-1, .1], twist: .08, wt: .3, brow: [1, 0, 1, 0] }, .26],
    [.24, { R: A.point, head: [0, -.42, -.04], look: [-.4, .1], brow: [2.4, 0, 2.4, 0], lean: [.02, -.045], twist: -.16, wt: -.65, sh: [2, -1] }, .27],
    [1.05, { R: A.jab, head: [.02, .03, .03], ...smile, lean: [0, -.02], twist: -.08, wt: -.5 }, .2],
    [1.25, { R: A.point, head: [-.02, .02, .05], ...smile, brow: [3.4, 0, 3.6, 0], lean: [0, -.03], twist: -.1, wt: -.55 }, .2],
    [1.95, { ...smile, head: [.02, 0, 0] }, .6]] }),
  nod: (v) => ({ t: 1.75, k: [
    [0, { head: [-.08, 0, .01], brow: [1.8, 0, 1.8, 0] }],
    [.17, { head: [.25 * v.a, 0, .015], lean: [.022, 0], squint: .35, mouth: [8.6, 5.4, 0, 0] }],
    [.43, { head: [-.03, 0, .02], ...smile }],
    [.64, { head: [.17 * v.a, 0, .02], lean: [.014, 0], ...smile }],
    [.88, { head: [.0, 0, .025], ...smile }],
    [1.06, { head: [.08, 0, .02], ...smile }],
    [1.3, { ...smile, head: [.01, 0, 0] }]] }),
  show_clipboard: (v) => ({ t: 3.5, k: [
    [0, { L: A.hold, head: [.14, .25, .02], look: [.5, -.6], dip: 1.5, wt: -.3 }],
    [.2, { L: A.show, head: [.1, .3, .02], look: [.5, -.5], lean: [.01, .03], twist: .1, wt: -.6, sh: [0, 2] }, .5],
    [.7, { L: A.show, R: A.hover, head: [.12, .27, .03], look: [.5, -.55], brow: [1.6, 0, 1.6, 0], twist: .12, wt: -.6 }, .46],
    [1.2, { L: A.show, R: A.tap, head: [.15, .26, .03], look: [.5, -.55], twist: .13, wt: -.6 }, .1],
    [1.34, { L: A.show, R: A.hover, head: [.12, .26, .03], look: [.5, -.55], twist: .12, wt: -.6 }, .13],
    [1.5, { L: A.show, R: A.tap, head: [.14, .22, .02], look: [.4, -.4], twist: .13, wt: -.6 }, .1],
    [1.72, { L: A.show, head: [-.02, .02, -.06], ...smile, brow: [3, 0, 3, 0], twist: .04, wt: -.45, sh: [0, 2] }, .6],
    [2.75, { ...smile, head: [.03, 0, 0] }, .6]] }),
  adjust_bowtie: (v) => ({ t: 2.9, bow: [.55, 1.35], k: [
    [0, { head: [.12, -.04, 0], look: [-.1, -.7] }],
    [.16, { R: A.bow, head: [-.02, .03, 0], look: [0, -.3], mouth: [6.6, 2.4, 0, .6], twist: .04, sh: [2, 0] }, .42],
    [.6, { R: A.bow, head: [-.15, -.06, -.05], look: [0, .4], mouth: [6, 1.8, 0, 1], brow: [2, 0, 2, 0], sh: [2, 0] }],
    [1.0, { R: A.bow, head: [-.15, .07, .05], look: [0, .4], mouth: [6, 1.8, 0, -1], brow: [2, 0, 2, 0], sh: [2, 0] }],
    [1.42, { head: [.0, .02, .0], ...smile, lean: [-.025, 0], sh: [-1.5, -1.5] }, .58],
    [2.0, { head: [.1, 0, .03], ...smile, squint: .5 }],
    [2.25, { head: [0, 0, .02], ...smile }]] }),
  shrug: (v) => ({ t: 2.35, k: [
    [0, { sh: [-2.5, -2.5], dip: 2, head: [.04, 0, -.02], brow: [-.6, 0, -.6, 0] }],
    [.15, { R: A.shrug, L: A.lift, sh: [8.5, 7.5], head: [.0, -.04, .15 * v.a], mouth: [7, -2.4, 0, .8], brow: [4.4, 1.6, 4.4, 1.6], dip: 0, wt: .4 * v.d, lean: [-.02, 0] }, .36],
    [1.0, { R: A.shrug, L: A.lift, sh: [7, 6], head: [.02, .06, .11 * v.a], look: [.2 * v.d, .2], mouth: [7.4, -1.8, 0, 1.2], brow: [4, 1.6, 4, 1.6], wt: .5 * v.d }],
    [1.45, { sh: [-2, -2], head: [.05, 0, .02], mouth: [7.6, 3, 0, .6], dip: 2 }, .55],
    [1.8, {}]] }),
  fist_pump: (v) => ({ t: 2.25, hop: .3, h: 13 * v.a, k: [
    [0, { R: A.wind, dip: 9, lean: [.085, 0], twist: .1, head: [.1, 0, 0], squint: .5, brow: [-1.2, -1.5, -1.2, -1.5], mouth: [7, 3, 0, 0], sh: [-2, 0] }, .26],
    [.3, { R: A.fist, dip: 0, lean: [-.035, -.02], twist: -.1, head: [-.11, 0, .04], ...grin, mouth: [9.8, 6.6, .95, 0], sh: [5, 1], wt: .2 }, .21],
    [.72, { R: A.yes, dip: 4, lean: [.045, 0], twist: -.02, head: [.09, 0, .03], ...grin, squint: .7, sh: [1, 0] }, .2],
    [1.02, { R: A.yes, dip: 1, lean: [.01, 0], head: [-.01, 0, .05], ...grin, sh: [2, 0] }],
    [1.5, { ...smile, head: [.02, 0, .02] }, .55]] }),
  look_around: (v) => ({ t: 3.4, k: [
    [0, { head: [-.01, -.18 * v.d, 0], look: [-1 * v.d, .1], brow: [1.4, 0, 1.4, 0] }],
    [.14, { head: [-.03, -.5 * v.d, .03 * v.d], look: [-.45 * v.d, .15], twist: -.13 * v.d, wt: .5 * v.d, brow: [1.8, 0, 1.8, 0] }],
    [.95, { head: [.02, -.58 * v.d, .05 * v.d], look: [-.7 * v.d, -.1], twist: -.15 * v.d, wt: .55 * v.d, brow: [-.5, -.8, 1.6, 0], squint: .35 }],
    [1.45, { head: [.03, .1 * v.d, 0], look: [1 * v.d, .1], brow: [2, 0, 2, 0], wt: 0 }],
    [1.6, { head: [-.05, .5 * v.d, -.03 * v.d], look: [.45 * v.d, .3], twist: .14 * v.d, wt: -.5 * v.d, brow: [2.8, 0, 2.8, 0] }],
    [2.55, { head: [.02, 0, .03], ...smile }]] }),
};
/* the website's own moves: the short ones act inside 1.6 s, then he eases back (sam-live.js, _tools/sam/README.md) */
Object.assign(MOVES, {
  tick: (v) => ({ t: 2.1, tick: [.62, .98], k: [
    [0, { L: A.read, head: [.13, .24, .03], look: [.35, -.6], twist: .05, wt: -.35 }, .42],
    [.12, { L: A.read, R: A.hover, head: [.15, .24, .03], look: [.35, -.6], twist: .08, wt: -.4 }, .4],
    [.52, { L: A.read, R: A.tap, head: [.17, .23, .03], look: [.35, -.65], twist: .09, wt: -.4 }, .1],
    [.68, { L: A.read, R: A.hover, head: [.15, .23, .03], look: [.35, -.65], twist: .08, wt: -.4 }, .16],
    [.88, { L: A.read, R: A.tap, head: [.17, .21, .03], look: [.3, -.7], twist: .09, wt: -.4 }, .1],
    [1.12, { ...smile, head: [-.01, .02, -.05], brow: [3, 0, 3, 0], wt: -.2 }, .6]] }),
  scout: (v) => ({ t: 2.2, k: [
    [0, { head: [-.01, -.16 * v.d, 0], look: [-1 * v.d, .1], brow: [1.4, 0, 1.4, 0] }],
    [.12, { L: A.read, head: [-.03, -.44 * v.d, .03 * v.d], look: [-.45 * v.d, .15], twist: -.12 * v.d, wt: .5 * v.d, brow: [-.4, -.8, 1.8, 0], squint: .3 }],
    [.8, { L: A.read, head: [-.04, .42 * v.d, -.03 * v.d], look: [.6 * v.d, .2], twist: .12 * v.d, wt: -.45 * v.d, brow: [2.6, 0, 2.6, 0] }],
    [1.5, { ...smile, head: [.02, 0, .03] }, .55]] }),
  think: (v) => ({ t: 2.2, k: [
    [0, { R: A.chin, look: [.5, .6], head: [-.05, .13, -.08], brow: [-1.2, -1.2, 4.4, .6], mouth: [5.6, .5, 0, 1.6], wt: .6 }],
    [.75, { R: A.chinTap, look: [-.5, .6], head: [-.05, -.08, .05], brow: [3.2, .4, -.6, -1], mouth: [5.4, .2, 0, -1.4], wt: .3 }, .14],
    [.95, { R: A.chin, look: [-.5, .6], head: [-.05, -.08, .05], brow: [3.2, .4, -.6, -1], mouth: [5.4, .2, 0, -1.4], wt: .3 }, .16],
    [1.45, {}]] }),
  tilt: (v) => ({ t: 1.7, k: [[0, { head: [-.03, 0, -.02], brow: [1.2, 0, 1.2, 0] }], [.13, { head: [.05, .03 * v.d, .15 * v.d], ...smile, wt: .35 * v.d }], [1.1, { ...smile, head: [.02, 0, .03 * v.d] }]] }),
  settle: (v) => ({ t: 1.8, k: [[0, { sh: [4.5, 4.5], head: [-.04, 0, 0], lean: [-.012, 0], mouth: [7.2, 3, 0, 0] }], [.5, { sh: [-1.5, -1.5], head: [.06, .03 * v.d, .04 * v.d], dip: 2, mouth: [8.4, 5.2, 0, .3], squint: .5, wt: .5 * v.d }], [1.3, { mouth: [8.2, 5, 0, .3], wt: .4 * v.d }]] }),
});
/* the home page's actions (Dec 22, 2026): what he does matches what the section says. hand: what his right hand holds from when to
   when; hit: the beat the page waits for (onBeat). to: a spot in his own space that the page works out (v.to), see _tools/sam/README.md */
const at3 = (v, d, p) => ({ ...p, w: v.to ? [v.to[0] + d[0], v.to[1] + d[1], v.to[2] + d[2]] : p.w });
Object.assign(MOVES, {
  thumbs: (v) => ({ t: 2.3, k: [
    [0, { R: A.wind, dip: 2, head: [.06, 0, 0], brow: [.6, 0, .6, 0] }, .2],
    [.18, { R: A.thumb, head: [-.04, 0, .06 * v.a], ...grin, brow: [3.4, 0, 3.6, 0], sh: [2, 0], wt: .4, lean: [.02, 0] }, .3],
    [.62, { R: A.thumbB, head: [.1, 0, .05], ...smile, wt: .4 }, .14],
    [.8, { R: A.thumb, head: [.0, 0, .06], ...grin, wt: .4 }, .16],
    [1.65, { ...smile, head: [.02, 0, .02] }, .5]] }),
  no: (v) => ({ t: 2, k: [
    [0, { head: [.04, .06, 0], brow: [-1.4, -1.6, -1.4, -1.6], mouth: [6.8, -.4, 0, .4] }],
    [.14, { head: [.06, -.44, .02], brow: [-1.6, -1.8, -1.6, -1.8], mouth: [6.6, -1.2, 0, .4], sh: [1.5, 1.5] }],
    [.4, { head: [.06, .42, -.02], brow: [-1.6, -1.8, -1.6, -1.8], mouth: [6.6, -1.2, 0, .4], sh: [1.5, 1.5] }],
    [.66, { head: [.06, -.36, .01], brow: [-1.4, -1.6, -1.4, -1.6], mouth: [6.6, -1, 0, .4] }],
    [.92, { head: [.05, .2, 0], brow: [-1, -1.2, -1, -1.2], mouth: [6.8, -.4, 0, .4] }],
    [1.25, { head: [.02, 0, .03], mouth: [7.6, 3.2, 0, .3] }]] }),
  present: (v) => ({ t: 2.7, k: [
    [0, { head: [.12, .2, .02], look: [.4, -.6], dip: 1.5 }],
    [.14, { L: A.up, head: [.06, .2, .04], look: [.5, -.35], ...smile, wt: -.5, sh: [0, 3], twist: .06 }, .42],
    [.7, { L: A.up, head: [-.03, .02, -.05], ...grin, brow: [3, 0, 3.2, 0], wt: -.5, sh: [0, 3], twist: .04 }],
    [2.0, { ...smile, head: [.02, 0, 0] }, .55]] }),
  listen: (v) => ({ t: 2.8, k: [
    [0, { head: [.0, .05, 0], brow: [1.4, 0, 1.4, 0] }],
    [.12, { R: A.ear, head: [.03, .16, .17], brow: [3.4, .4, 2.2, 0], mouth: [7, 2.6, 0, .8], lean: [.03, -.03], wt: .6, look: [-.4, 0] }, .42],
    [1.1, { R: A.ear, head: [.09, .13, .15], brow: [2.8, .2, 1.8, 0], mouth: [7.8, 4, 0, .6], lean: [.035, -.03], wt: .6, look: [-.2, -.1] }],
    [1.5, { R: A.ear, head: [.02, .14, .16], brow: [3, .2, 2, 0], ...smile, lean: [.03, -.03], wt: .6 }],
    [2.05, { ...smile, head: [.04, 0, .03] }, .5]] }),
  stamp: (v) => ({ t: 2.5, hand: ['stamp', 0, 2.1], hit: .98, k: [
    [0, { R: A.stampUp, head: [.05, -.12, .02], look: [-.5, 0], brow: [-.6, -1, 1.6, 0], squint: .35, sh: [1, 0], lean: [.02, 0] }, .4],
    [.52, { R: at3(v, [16, 24, 0], A.stampUp), head: [-.02, -.24, .0], look: [-.7, .1], brow: [2, 0, 2.6, 0], sh: [5, 0], lean: [-.02, .02], twist: .1, dip: 0 }, .3],
    [.86, { R: at3(v, [0, 0, 0], A.stampUp), head: [.08, -.3, .02], look: [-.7, 0], brow: [-1, -1.4, -1, -1.4], squint: .55, lean: [.05, -.1], twist: -.18, sh: [-1, 0], dip: 4, wt: -.5 }, .12],
    [1.22, { R: at3(v, [18, 10, 6], A.stampUp), head: [.0, -.22, .02], look: [-.6, 0], ...smile, lean: [.0, -.03], twist: -.05 }, .3],
    [1.6, { ...grin, head: [-.02, .1, .04], brow: [3, 0, 3, 0] }, .55]] }),
  write: (v) => ({ t: v.len || 3, hand: ['pen', 0, (v.len || 3) - .3], k: [
    [0, { R: A.penUp, head: [.04, -.2, .02], look: [-.5, 0], brow: [-.4, -.8, 1.2, 0], squint: .25 }, .4],
    [.4, { R: v.pen || A.penUp, head: [.05, -.26, .02], look: [-.6, 0], brow: [-.4, -.8, 1.2, 0], squint: .3, lean: [.03, -.07], twist: -.12, wt: -.4 }, .22],
    [(v.len || 3) - .55, { ...grin, head: [-.02, .1, .04], brow: [3, 0, 3, 0] }, .5]] }),
  give: (v) => ({ t: 4.2, hand: ['page', .42, 3.75], k: [
    [0, { L: A.read, R: A.take, head: [.16, .2, .02], look: [.3, -.6], twist: .06, wt: -.2 }, .42],
    [.5, { R: { ...A.give, w: [-36, 212, 60] }, head: [.05, .04, 0], look: [0, -.3], brow: [1.6, 0, 1.6, 0] }, .4],
    [.86, { R: A.give, head: [-.02, 0, .05], ...grin, brow: [3, 0, 3.2, 0], lean: [.075, 0], dip: 3, wt: .3 }, .4],
    [3.0, { R: { ...A.give, w: [-52, 204, 66] }, ...smile, head: [.03, 0, .04], lean: [.03, 0] }, .5],
    [3.6, { ...smile }, .5]] }),
  open: (v) => ({ t: 3.6, hit: .8, k: [
    [0, { head: [.05, -.2, .02], look: [-.6, -.3], brow: [1, 0, 1, 0] }],
    [.16, { R: { ...at3(v, [0, 0, 0], A.point), f: [-.7, .1, -.7], n: [.1, -.9, -.3], c: [.7, .75, .8, .85, .9] }, head: [.08, -.28, .02], look: [-.7, -.3], lean: [.03, -.08], twist: -.14, wt: -.5 }, .5],
    [.86, { R: { ...at3(v, [30, 0, 14], A.point), f: [-.7, .1, -.7], n: [.1, -.9, -.3], c: [.7, .75, .8, .85, .9] }, head: [.02, -.2, .02], look: [-.7, 0], brow: [2, 0, 2, 0], lean: [-.03, .05], twist: .1, wt: .5 }, .5],
    [1.35, { R: A.open, head: [-.02, .04, .05], ...grin, brow: [3.2, 0, 3.4, 0], lean: [0, .02], twist: -.05, wt: .3 }, .55],
    [2.75, { ...smile, head: [.02, 0, .02] }, .6]] }),
});
/* the client portal's moves (Dec 23, 2026): said yes to a job, passed on one, approved a document, an interview is coming, all caught up.
   post: when the posting in his hand is let go; seal: when the stamp lands on the page on his clipboard (both read in step()) */
Object.assign(MOVES, {
  yes: (v) => ({ t: 1.9, k: [
    [0, { R: A.yesUp, dip: 3, lean: [.02, 0], twist: .08, head: [.02, .05, .02], brow: [2, 0, 2.2, 0], mouth: [8, 4.5, 0, .3], sh: [3, 0] }, .3],
    [.32, { R: A.yesIn, dip: 7, lean: [.05, -.02], twist: -.1, head: [.1, -.03, .04], ...grin, mouth: [9.8, 6.6, .8, 0], squint: .8, brow: [-.4, -1, -.4, -1], sh: [-1, 0], wt: -.3 }, .16],
    [.72, { R: A.yesUp, dip: 2, twist: .03, head: [-.05, 0, .03], ...grin, brow: [3, 0, 3.2, 0], sh: [2, 0] }, .24],
    [.98, { R: A.yesIn, dip: 5, lean: [.03, -.01], twist: -.06, head: [.05, 0, .05], ...grin, mouth: [9.6, 6.5, .7, 0], squint: .6, wt: -.2 }, .16],
    [1.5, { ...smile, head: [.02, 0, .02] }, .5]] }),
  drop: (v) => ({ t: 2.7, hand: ['post', 0, 1.22], post: 1.22, bin: [.3, 2.45], hit: 1.55, k: [
    [0, { R: A.postRead, head: [.1, -.16, .02], look: [-.45, -.4], brow: [-.6, -.6, .8, 0], mouth: [6.8, 1, 0, .4] }, .36],
    [.42, { R: A.postRead, head: [.08, .06, .05], look: [-.55, -.35], brow: [-.4, -.4, 1.2, 0], mouth: [6.6, .4, 0, .6], squint: .2 }],
    [.7, { R: A.postOver, head: [.1, -.42, .02], look: [-.6, -.3], brow: [.6, 0, .6, 0], mouth: [7, 2, 0, .2], lean: [.0, -.05], twist: -.1, wt: -.55 }, .42],
    [1.22, { R: A.postGone, head: [.16, -.42, .02], look: [-.6, -.7], brow: [1, 0, 1, 0], mouth: [7.2, 2.6, 0, .2], lean: [0, -.05], twist: -.1, wt: -.55 }, .12],
    [1.72, { ...smile, head: [.02, 0, .05], sh: [-1, -1], wt: .2 }, .55]] }),
  approve: (v) => ({ t: 2.7, hand: ['stamp', 0, 1.18], seal: .82, hit: .82, k: [
    [0, { L: A.flat, R: A.sealUp, head: [.18, .16, .02], look: [.2, -.7], brow: [.4, 0, 1, 0], sh: [2, 0], mouth: [7.4, 3, 0, .4] }, .4],
    [.52, { L: A.flat, R: { ...A.sealUp, w: [-8, 274, 64] }, head: [.12, .14, .02], look: [.2, -.7], brow: [1.6, 0, 1.8, 0], sh: [4, 0] }, .18],
    [.7, { L: A.flat, R: A.sealHit, head: [.24, .14, .02], look: [.2, -.75], brow: [-.8, -1.2, -.8, -1.2], squint: .4, sh: [-2, 0], lean: [.05, 0], dip: 4 }, .13],
    [1.06, { L: A.up, head: [.02, .1, .02], look: [.4, -.35], ...smile, wt: -.4, sh: [0, 3], twist: .06 }, .42],
    [1.45, { L: A.up, head: [-.02, .02, -.05], ...grin, brow: [3, 0, 3.2, 0], wt: -.4, sh: [0, 3], twist: .04 }],
    [2.25, { ...smile, head: [.02, 0, 0] }, .5]] }),
  tie: (v) => ({ t: 3, bow: [.36, .95], k: [
    [0, { R: A.bow, head: [-.1, -.04, -.03], look: [0, .3], mouth: [6.2, 2, 0, .8], brow: [1.6, 0, 1.6, 0], sh: [2, 0] }, .36],
    [.62, { R: A.bow, head: [-.12, .06, .04], look: [0, .3], mouth: [6.2, 2, 0, -.8], brow: [1.6, 0, 1.6, 0], sh: [2, 0] }],
    [1.05, { R: A.shake, head: [.03, -.04, .05], ...grin, brow: [3, 0, 3.2, 0], lean: [.07, -.02], twist: -.1, dip: 2, wt: -.3 }, .5],
    [1.75, { R: { ...A.shake, w: [-70, 206, 75] }, head: [.09, -.03, .05], ...smile, lean: [.075, -.02], twist: -.1, dip: 3, wt: -.3 }, .16],
    [1.95, { R: A.shake, head: [.0, -.02, .05], ...grin, lean: [.06, -.02], twist: -.09, wt: -.3 }, .2],
    [2.5, { ...smile, head: [.02, 0, .02] }, .5]] }),
  relax: (v) => ({ t: 3, k: [
    [0, { R: A.hip, sh: [7, 7], head: [-.1, 0, .03], lean: [-.05, 0], brow: [2.4, .4, 2.4, .4], mouth: [7, 3.8, 0, 0], squint: .6 }, .55],
    [.85, { R: A.hip, sh: [-3, -3], head: [.06, .02, .1], lean: [-.01, .02], dip: 2.5, wt: .8, ...smile, mouth: [9.6, 7, 0, .3], brow: [1.4, .8, 1.6, .8], squint: 1 }],
    [1.75, { R: A.hip, head: [-.03, -.08, .05], look: [-.2, .2], sh: [-1, -1], wt: .8, ...smile, mouth: [9.6, 7, 0, .3], squint: .5 }],
    [2.55, { ...smile, head: [.02, 0, .04], wt: .4 }, .55]] }),
});
const IDLE = {
  settle: (v) => ({ t: 1.6, k: [[0, { dip: 1.5, head: [.02, .04 * v.d, .02 * v.d] }]], shift: 1 }),
  glance: (v) => ({ t: 1.3 + v.a * .5, k: [[0, { look: [.95 * v.d, .15], head: [0, .13 * v.d, 0] }], [.55 + v.a * .4, {}]] }),
  check: (v) => ({ t: 2.9, k: [[0, { L: A.read, head: [.17, .24, .03], look: [.35, -.6], twist: .05, sh: [0, 1.5] }, .55], [1.3, { L: A.read, head: [.2, .2, .02], look: [.1, -.7], brow: [1.6, 0, 1.6, 0] }], [1.9, { head: [.04, 0, .02], mouth: [8.4, 5.2, 0, .5], brow: [1, 0, 1, 0] }, .6]] }),
  glasses: (v) => ({ t: 1.9, push: [.5, .8], k: [[0, { R: A.restB, head: [.05, 0, .02], sh: [1, 0] }, .15], [.08, { R: A.glasses, head: [.07, .03, .02], sh: [3, 0], squint: .3 }, .46], [.62, { R: A.glasses, head: [-.03, .03, .02], squint: .45, sh: [3, 0], brow: [1.4, 0, 1.4, 0] }], [.92, { head: [0, 0, 0] }, .56]] }),
  toes: (v) => ({ t: 2.1, k: [[0, { tap: 1, wt: -.6, head: [.02, .05, -.05], look: [.3, .35], mouth: [7, 2.8, 0, 1] }], [1.75, {}]] }),
  shoulders: (v) => ({ t: 1.9, k: [[0, { sh: [4, 4], head: [-.04, 0, 0], lean: [-.015, 0] }], [.45, { sh: [-1, -1], head: [.03, .05 * v.d, .07 * v.d], lean: [.01, 0] }], [1.0, { head: [.01, -.03 * v.d, -.05 * v.d] }], [1.5, {}]] }),
  tilt: (v) => ({ t: 2.2, k: [[0, { head: [.01, .03 * v.d, .1 * v.d], mouth: [8.8, 5.8, 0, .5 * v.d], squint: .3, brow: [1.4, 0, 1.4, 0] }]] }),
  chinTap: (v) => ({ t: 1.5, k: [[0, { R: A.chinTap }, .12], [.17, { R: A.chin }, .14], [.42, { R: A.chinTap }, .12], [.6, { R: A.chin }, .14], [.85, {}]] }),
  ponder: (v) => ({ t: 2.4, k: [[0, { look: [-.6, .6], head: [-.05, -.1, .06], brow: [3.6, .4, -.6, -1], mouth: [5.4, .2, 0, -1.4], wt: -.3 }]] }),
  bounce: (v) => ({ t: 1.5, hop: .1, h: 9 + 6 * v.a, k: [[0, { dip: 5, R: A.highB, head: [.03, .06 * v.d, .06 * v.d] }, .16], [.16, { dip: 0, head: [-.1, .04 * v.d, .05 * v.d] }, .2], [.62, { R: A.highB, dip: 2 }, .2], [.86, {}, .22]] }),
};
const IDLES = { neutral: [['settle', 4], ['glance', 4], ['check', 2.2], ['glasses', 1.8], ['toes', 1.3], ['shoulders', 1.4], ['tilt', 2]], happy: [['settle', 4], ['tilt', 3], ['glance', 2.5], ['check', 1.5], ['glasses', 1.2], ['toes', 1.2]], thinking: [['ponder', 3], ['chinTap', 3], ['settle', 2], ['glance', 1]], celebrating: [['bounce', 1]] };

const quat = (f, n) => { const y = v(f).normalize(), z = v(n); z.addScaledVector(y, -z.dot(y)).normalize(); return new Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new V3().crossVectors(y, z), y, z)); };
const reachS = (s) => { s = clamp(s, 0, 1); return s * s * s * (10 - 15 * s + 6 * s * s); }; // how a real hand speeds up and slows down
const hash = (n) => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };
const drift = (t, seed) => { const f = (q, o) => { const i = Math.floor(q), u = q - i, w = u * u * (3 - 2 * u); return lerp(hash(i + o), hash(i + 1 + o), w) * 2 - 1; }; return f(t, seed * 97) * .7 + f(t * 2.3, seed * 97 + 31) * .3; }; // wandering that never loops

/* one arm's journey between poses: the hand swings on an arc, then wrist, then fingers arrive */
class Reach {
  constructor(p) { this.to = p; this.q = quat(p.f, p.n); this.now = { w: v(p.w), p: v(p.p), q: this.q.clone(), c: [...p.c], at: p.at || 0 }; this.from = this.now; this.t0 = -9; this.d = .4; this.arc = new V3(); this.h = 0; }
  go(p, t, d) {
    if (p === this.to) return; const n = this.now; this.from = { w: n.w.clone(), p: n.p.clone(), q: n.q.clone(), c: [...n.c], at: n.at }; this.to = p; this.q = quat(p.f, p.n); this.t0 = t;
    const m = v(p.w).sub(n.w), L = m.length(); this.d = d || clamp(.26 + L / 230, .28, .62); this.arc.set(-.5, 0, .85); if (L > 1) { m.divideScalar(L); this.arc.addScaledVector(m, -m.dot(this.arc)).normalize(); } this.h = L > 14 ? L * .17 : 0;
  }
  at(t) {
    const u = (dl, sp) => reachS((t - this.t0 - dl) / (this.d * sp)), a = this.from, b = this.to, n = {}, k = u(0, 1), v3 = v(b.w);
    n.w = a.w.clone().lerp(v3, k).addScaledVector(this.arc, Math.sin(Math.PI * k) * this.h); n.p = a.p.clone().lerp(v(b.p), u(0, .9)); n.q = a.q.clone().slerp(this.q, u(.035, 1.1)); n.at = lerp(a.at, b.at || 0, k); n.c = a.c.map((x, i) => lerp(x, b.c[i], u(.05 + (i ? (4 - i) * .022 : 0), .95))); return this.now = n;
  }
}

export class Actor {
  constructor(S) { Object.assign(this, { S, t: 0, mood: 'neutral', move: null, c: {}, blink: 1.4, bl: 9, gaze: [0, 0], viewer: [0, 0], idle: !calm, next: 3.2, side: 0, br: 0, puff: 0, y: 0, vy: 0, jump: null, fix: [0, 0], fixT: 0, mic: [0, 0], rnd: Math.random, last: '', walk: { amt: 0, ph: 0 } }); this.ticks = 2; this.pose = {}; this.arm = [new Reach(A.rest), new Reach(A.hold)]; if (S) this.step(0, true); }
  /* a joint: the target is eased, then a spring carries it there and settles */
  ch(k, x, dt, w = 9, z = .7, snap) { const c = this.c[k] ??= { x, m: x, v: 0 }; if (snap) { c.x = c.m = x; c.v = 0; return x; } for (let n = Math.max(0, Math.ceil(dt / .008) || 0), h = dt / (n || 1); n > 0; n--) { c.m += (x - c.m) * (1 - Math.exp(-h * w * 1.9)); c.v += (w * w * (c.m - c.x) - 2 * z * w * c.v) * h; c.x += c.v * h; } return c.x; }
  vary() { const r = this.rnd; return { a: .88 + r() * .26, s: .94 + r() * .13, n: 2 + Math.floor(r() * 2.6), d: r() < .5 ? -1 : 1 }; }
  start(n, set, own, pin) { const vv = Object.assign(this.vary(), pin), m = set[n](vv); this.move = { n, m, s: this.t, sp: vv.s, v: vv, own, k: -1 }; if (m.hop !== undefined) this.jump = { at: this.t + m.hop / vv.s, h: m.h }; if (m.shift) this.side = Math.abs(this.side) > .3 && this.rnd() < .35 ? 0 : (this.side > 0 ? -1 : this.side < 0 ? 1 : vv.d) * (.45 + this.rnd() * .5); if (this.rnd() < .5) this.wink(); }
  wink() { if (this.bl > .5) this.bl = 0; }
  setMood(m) { this.mood = m; this.move = null; this.next = this.t + 2.2 + this.rnd() * 2; if (m === 'celebrating') { this.start('bounce', IDLE, true); this.jump.h = 26; this.next = this.t + 1.1; this.onParty?.(); } }
  play(n, pin) { this.start(n, MOVES, false, pin); this.next = this.t + this.move.m.t / this.move.sp + 1.6 + this.rnd() * 2.5; }
  step(dt, snap) {
    dt = Math.max(0, dt || 0); const S = this.S, t = this.t += dt, on = this.idle ? 1 : 0, r = this.rnd, ch = (k, x, w, z) => this.ch(k, x, dt, w, z, snap);
    /* what is he doing? */
    if (on && !this.move && t > this.next) { const L = IDLES[this.mood]; let n, i = 0; do { let q = r() * L.reduce((a, b) => a + b[1], 0); n = L.find((b) => (q -= b[1]) < 0)?.[0] || L[0][0]; } while (n === this.last && L.length > 1 && i++ < 6); this.last = n; this.start(n, IDLE, true); this.next = t + this.move.m.t + (this.mood === 'celebrating' ? .3 + r() * 1.2 : 1.4 + r() * 3.6); }
    let P = { ...base, wt: this.side * on, ...MOODS[this.mood], ...this.pose }, mv = this.move, u = 0, dur;
    if (mv) { u = (t - mv.s) * mv.sp; if (u > mv.m.t) { const own = mv.own; this.move = mv = null; if (!own) this.onEnd?.(); } else { let i = 0; mv.m.k.forEach((q, j) => { if (u >= q[0]) i = j; }); P = { ...P, ...mv.m.k[i][1] }; dur = mv.m.k[i][2]; } }
    /* breath: quick in, slow out, deeper after effort */
    this.puff = Math.max(0, this.puff - dt * .22); this.br += dt * (.25 + this.puff * .38) * (1 + .12 * drift(t * .3, 5)); const bp = this.br % 1, breath = on * (bp < .4 ? reachS(bp / .4) : 1 - reachS((bp - .4) / .56)) * (1 + this.puff * .9 + .25 * drift(t * .2, 9));
    /* jumping: crouch comes from the pose, then real gravity, then the knees take the landing */
    const G = 900; if (this.jump && t >= this.jump.at) { this.vy = Math.sqrt(2 * G * this.jump.h); this.jump = null; this.y = .01; this.puff = Math.min(1, this.puff + .45); }
    const dipC = this.c.dip; if (this.y > 0) { this.y += this.vy * dt; this.vy -= G * dt; if (this.y <= 0) { this.y = 0; if (dipC) dipC.v += -this.vy * .62; this.vy = 0; } } const air = this.y > 0 ? clamp(this.y / 9, 0, 1) : 0; S.root.position.y = this.y;
    /* pelvis carries the weight; waist, chest and head each follow a beat later and counter it */
    const wt = ch('wt', P.wt + .1 * drift(t * .22, 1) * on, 5.2, .82), dip = ch('dip', P.dip, 12.5, .5), lf = ch('lf', P.lean[0], 7.5, .7), ls = ch('ls', P.lean[1], 7, .72), tw = ch('tw', P.twist + .018 * drift(t * .3, 2) * on, 6.2, .72), tw2 = ch('tw2', tw, 9, .6), ls2 = ch('ls2', ls, 10, .62), lf2 = ch('lf2', lf, 10, .62), wt2 = ch('wt2', wt, 8, .7);
    /* walking (the home page road): amt 0 to 1, ph the step he is in, both set from outside */
    const W0 = this.walk.amt, W1 = this.walk.ph;
    S.pel.position.set(wt * 7.5 - ls * 26, 140 - dip - Math.abs(wt) * 1.1 - W0 * (4.5 + Math.cos(W1 * 2 - .5) * 4), -dip * .35 - lf * 30); S.pel.rotation.set(lf * .35 + dip * .004 + W0 * .05, tw * .3 + W0 * Math.cos(W1 - .3) * .13, wt * .052 + W0 * Math.sin(W1 - .3) * .035);
    S.spn.rotation.set(lf2 * .4 - dip * .001, tw2 * .4, -wt2 * .05 + ls2 * .45); S.chs.rotation.set(lf2 * .35 - breath * .012, tw2 * .5 - W0 * Math.cos(W1 - .3) * .26, -wt2 * .034 + ls2 * .6 + .006 * drift(t * .4, 3) * on); S.chs.scale.set(1 + breath * .008, 1 + breath * .004, 1 + breath * .026);
    const hr = ch('hr', wt * .052 + tw * .1, 8.5, .28), hp = ch('hp', lf * .35, 8.5, .3); S.hem.rotation.set(clamp((hp - lf * .35) * 1.6, -.09, .09) - clamp(this.vy * .00022, -.07, .07) * (this.y > 0 ? 1 : 0), 0, clamp((hr - wt * .052 - tw * .1) * 1.8, -.09, .09)); S.hem.scale.set(1 + air * .02, 1, 1 + air * .035);
    /* gaze: eyes jump first in small steps, the head follows, the eyes settle back */
    const g = this.gaze, vw = this.viewer, wantX = clamp(vw[0] + g[0] * .55, -1.25, 1.25), wantY = clamp(vw[1] + g[1] * .5, -.8, .8), far = Math.hypot(wantX - this.fix[0], wantY - this.fix[1]);
    if (snap || t > this.fixT && far > .05 || far > .4) { if (far > .55 && r() < .6) this.wink(); this.fix = [wantX, wantY]; this.fixT = t + .22 + r() * .35; } if (on && t > (this.micT || 0)) { this.micT = t + .35 + r() * 1.3; this.mic = [(r() - .5) * .16, (r() - .5) * .12]; }
    const free = P.look ? 0 : 1, soft = mv && !mv.own ? .45 : 1, hxT = P.head[0] - this.fix[1] * .13 * free * soft + .02 * drift(t * .33, 11) * on, hyT = P.head[1] + this.fix[0] * .34 * free * soft + .035 * drift(t * .27, 12) * on, hzT = P.head[2] + .022 * drift(t * .24, 13) * on - wt * .012;
    const hx = ch('hx', hxT, 9.5, .68), hy = ch('hy', hyT, 8.2, .76), hz = ch('hz', hzT, 7.4, .66), cr = S.chs.rotation, sr = S.spn.rotation, pr = S.pel.rotation;
    S.neckP.rotation.set(hx - (cr.x + sr.x + pr.x) * .6, hy - (cr.y + sr.y + pr.y) * (.35 + .6 * W0), hz - (cr.z + sr.z + pr.z) * .7); S.neckP.position.y = 282 + breath * .5 - Math.abs(hx) * 2;
    const ex = ch('ex', clamp((P.look ? P.look[0] : this.fix[0] * .42) + this.mic[0] + (hyT - hy) * 2.6, -1, 1), 46, .95), ey = ch('ey', clamp((P.look ? P.look[1] : this.fix[1] * .5) + this.mic[1] - (hxT - hx) * 2, -1, 1), 46, .95);
    /* face */
    this.blink -= dt; if (this.blink < 0) { this.wink(); this.blink = on ? (r() < .14 ? .3 : 1.6 + r() * r() * 6) : 1e9; } this.bl += dt; const lidAt = (q) => q < 0 ? 0 : q < .07 ? reachS(q / .07) : q < .1 ? 1 : 1 - reachS((q - .1) / .17);
    const mo = P.mouth.map((x, i) => i === 2 ? Math.max(0, ch('m2', x, 15, .7)) : ch('m' + i, x, 11 + i, .78)), sm = clamp((mo[1] - 3.4) / 3.4, 0, 1), sq = clamp(ch('sq', P.squint, 10, .85) + sm * .12, 0, 1), cl = [0, .004].map((d) => this.force ?? lidAt(this.bl - d));
    S.eyes.forEach((e, i) => { const c = cl[i]; e.ball.position.set(ex * 2, ey * 1.5, -1.6 * smooth(c, .5, 1)); e.up.rotation.x = lerp(-1.02 - ey * .16 + sq * .16, .62, c); e.lo.rotation.x = lerp(1.15, .62, Math.max(sq * .95, c)); });
    const b = P.brow.map((x, i) => ch('b' + i, x + (i % 2 ? 0 : .35 * drift(t * .5, 20 + i) * on), i < 2 ? 13 : 11.5, .66)), ar = ch('ar', P.arch, 12); S.browShape(0, b[0] - cl[0] * .9 + ey * .5, b[1], ar); S.browShape(1, b[2] - cl[1] * .9 + ey * .5, b[3], ar); S.mouthShape(...mo);
    S.jaw.position.copy(S.jaw.userData.r); S.jaw.position.y -= mo[2] * 3.4; S.jaw.position.z -= mo[2] * .8; [S.ckR, S.ckL].forEach((c, i) => { c.position.copy(c.userData.r); const q = sm * (1 + (i ? .5 : -.5) * clamp(mo[3] * .3, -.5, .5)); c.position.y += q * 2.3 - mo[2] * .7; c.position.z += q * .9; c.position.x += (i ? 1 : -1) * q * .7; });
    /* hair and bow tie trail behind */
    const sy = ch('sy', hy + tw, 13, .2), sz = ch('sz', hz + ls, 12, .2), sv = ch('sv', this.y - dip, 15, .22) - (this.y - dip); S.hb.rotation.set(0, clamp((sy - hy - tw) * .5, -.16, .16), clamp((sz - hz - ls) * .6 + sv * .009, -.17, .17));
    S.bow.rotation.z = ch('bw', mv && mv.m.bow && u > mv.m.bow[0] && u < mv.m.bow[1] ? Math.sin((u - mv.m.bow[0]) * 15) * .1 : (sz - hz - ls) * .3, 26, .4); S.glasses.position.y = ch('gp', mv && mv.m.push && u > mv.m.push[0] && u < mv.m.push[1] ? 1.1 : 0, 26, .7);
    /* arms */
    S.neckP.updateMatrix(); const NM = S.neckP.matrix.clone().multiply(new THREE.Matrix4().makeTranslation(0, -282, 2)), chest = wt2 * 3 + (tw2 + ls2) * 26;
    ['R', 'L'].forEach((k, i) => {
      const a = P[k], arm = S.arms[i], R = this.arm[i], mx = i ? -1 : 1; if (snap) { this.arm[i] = new Reach(a); } else R.go(a, t, dur); const n = this.arm[i].at(t), w = n.w.clone(), hq = n.q.clone();
      if (i === 0 && mv && mv.m.osc) { const [o0, num] = mv.m.osc, f = 11.4, T = num * Math.PI * 2 / f, e = smooth(u, o0, o0 + .2) * (1 - smooth(u, o0 + T - .12, o0 + T + .12)), q = (u - o0) * f, am = e * mv.v.a * (1 - .28 * clamp((u - o0) / T, 0, 1)); w.x += Math.sin(q) * 10 * am; w.y -= Math.sin(q) ** 2 * 2.6 * am; w.z += Math.cos(q) * 1.5 * am; hq.premultiply(new Q().setFromAxisAngle(new V3(0, 0, 1), -Math.sin(q - .75) * .36 * am)); n.c = n.c.map((x, j) => j ? x + (.05 + .07 * Math.sin(q - 1.5 - (4 - j) * .12)) * am : x); }
      if (i === 0 && mv && mv.m.bow && u > mv.m.bow[0] && u < mv.m.bow[1]) w.x += Math.sin((u - mv.m.bow[0]) * 15) * 2;
      if (W0 > .01) { const q = Math.cos(W1 - .25) * W0; if (i === 0) { w.z += -q * 34 + 8 * W0; w.y += Math.abs(q) * 5 + 3 * W0; } else { w.z += q * 7; w.y += 6 * W0; } } // arms swing against the legs; the clipboard arm stays quieter
      if (n.at > .001) w.lerp(w.clone().applyMatrix4(NM), n.at);
      const loose = a === A.rest || a === A.hold ? 1 : .45, wv = (j) => drift(t * .42 + j, 30 + i * 7 + j) * on * loose; w.x += wv(0) * 1.5 - mx * chest * .1 * loose; w.y += wv(1) * .9 + breath * .8 + ch('au' + i, P.sh[i], 10, .6) * .45; w.z += wv(2) * 1.8 + tw2 * mx * 22 * loose - dip * .3; if (this.y > 0 || this.vy) w.y += clamp(-this.vy * .02, -4, 5) * loose;
      const kk = a.k || 21, zz = a.z || .58, W = new V3(ch(k + 'x', w.x, kk, zz), ch(k + 'y', w.y, kk, zz), ch(k + 'z', w.z, kk, zz + .05)), pole = n.p.clone();
      /* keep the hand outside the jacket */
      { let kx = 0, kz = 0; const hp = new V3(0, 17, 0).applyQuaternion(hq).add(W); for (const [q, pad] of [[hp, 6], [W, 5]]) if (q.y > 128 && q.y < 256) { const T = clamp((q.y - 134) / 125, 0, 1), a1 = 51.5 - 8 * T + pad, b1 = 31 - 3 * T + pad, kk2 = (Math.abs(q.x / a1) ** 2.35 + Math.abs((q.z + 1) / b1) ** 2.35) ** (1 / 2.35); if (kk2 < 1) { const push = (1 / Math.max(kk2, .3) - 1) * smooth(Math.abs(q.x), 8, 24), ox = q.x * push, oz = (q.z + 1) * push; kx += clamp(ox, -14, 14); kz += clamp(oz, -8, 8); hp.x += ox; hp.z += oz; } } W.x += ch('kx' + i, kx, 32, 1); W.z += ch('kz' + i, kz, 32, 1); }
      /* the wrist drags against the direction of travel */
      const cx = this.c[k + 'x'], cy = this.c[k + 'y'], cz = this.c[k + 'z'], dg = i ? .00028 : .00062, dx = ch(k + 'dx', clamp(cx.v * dg, -.3, .3), 20, .7), dz = ch(k + 'dz', clamp((cz.v - cy.v * .4) * dg, -.3, .3), 20, .7); hq.premultiply(new Q().setFromEuler(new THREE.Euler(-dz, 0, dx)));
      /* the shoulder rises with the hand, and the jacket goes with it */
      const cl2 = i ? S.cL : S.cR, el = ch('el' + i, P.sh[i] + 6.5 * smooth(W.y, 214, 326), 11, .6) + breath * .9, fw = ch('fw' + i, clamp((W.z - 14) * .055, -1, 3.2), 9, .75); cl2.position.copy(cl2.userData.r); cl2.position.y += el; cl2.position.z += fw; cl2.position.x += (i ? -1 : 1) * el * .16;
      const Sh = arm.sh.clone(); Sh.y += el * .92; Sh.z += fw * .9; Sh.x += el * .15; const L1 = 45, L2 = 47, d = new V3().subVectors(W, Sh); let D = d.length(); const mxD = 90.5; if (D > 84) { const q = 84 + (mxD - 84) * (1 - Math.exp(-(D - 84) / (mxD - 84))); W.copy(Sh).addScaledVector(d, q / D); D = q; d.subVectors(W, Sh); } d.normalize(); const x = (L1 * L1 - L2 * L2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, L1 * L1 - x * x)); pole.addScaledVector(d, -pole.dot(d)).normalize(); const E = Sh.clone().addScaledVector(d, x).addScaledVector(pole, h);
      const cv = arm.limb.f.p; cv[0].copy(Sh); cv[1].copy(Sh).lerp(E, .86); cv[2].copy(W).lerp(E, .74); cv[3].copy(W); arm.limb.bend(arm.limb.f); arm.hand.position.copy(W); arm.hand.quaternion.copy(hq); arm.hand.translateY(6); arm.h.curl(n.c.map((c, j) => c + (i ? .015 : .05) * loose * drift(t * .55 + j * .4, 60 + j) * on));
    });
    /* ticks on the clipboard: drawn as he taps, and only as many as the page asks for (data-ticks) */
    S.ticks.forEach((g, i) => { const want = i < this.ticks && !(mv && mv.m.tick && u < mv.m.tick[i]), k = ch('tk' + i, want ? 1 : 0, 26, .55); g.visible = k > .03 && !S.sheet.visible; g.scale.setScalar(Math.max(k, .03)); });
    { const s = mv && mv.m.seal && u > .15 ? postMap() : this.sheet || null; if (S.sheet.visible !== !!s) { S.sheet.visible = !!s; S.lines.forEach((l) => { l.visible = !s; }); } if (s && S.sheet.material.map !== s) { S.sheet.material.map = s; S.sheet.material.needsUpdate = true; } }
    /* the right hand's prop pops in and out; onBeat fires once, when a move lands */
    const hd = mv && mv.m.hand; for (const n in S.props) { const g = S.props[n], k = ch('pp' + n, hd && hd[0] === n && u > hd[1] && u < hd[2] ? 1 : 0, 24, .7); g.visible = k > .04; if (g.visible) g.scale.setScalar(k); }
    /* the posting he lets go of falls into the bin; the stamp leaves its mark */
    { const m = mv && mv.m, b = ch('bin', m && m.bin && u > m.bin[0] && u < m.bin[1] ? 1 : 0, 20, .62), k = ch('seal', m && m.seal && u > m.seal ? 1 : 0, 30, .5); S.bin.visible = b > .03; S.bin.scale.setScalar(Math.max(b, .03)); S.seal.visible = k > .03; S.seal.scale.setScalar(Math.max(k, .03));
      const q = m && m.post ? u - m.post : -1; if (q >= 0 && q < .5) { const f = S.fall, d = q / .42; if (!mv.from) { S.root.updateWorldMatrix(true, true); mv.from = S.root.worldToLocal(S.post.getWorldPosition(new V3())); } f.visible = true; f.position.lerpVectors(mv.from, S.bin.position, Math.min(1, d * 1.15)); f.position.y = mv.from.y - 900 * q * q; f.rotation.set(-.15 - d * .5, d * .5, Math.sin(d * 4) * .2); f.scale.setScalar(.94 - .2 * Math.min(1, d)); if (f.position.y < 26) f.visible = false; } else S.fall.visible = false; }
    if (mv && mv.m.hit && u >= mv.m.hit && !mv.hit) { mv.hit = 1; this.onBeat?.(mv.n); }
    /* legs: hips move, knees take up the slack, feet roll */
    const tp = P.tap && on ? Math.max(0, Math.sin((u - .25) * 13)) ** .7 * .2 * smooth(u, .2, .45) : 0; S.pel.updateMatrix();
    S.legs.forEach((l, i) => { const sd = i ? 1 : -1, off = clamp(-wt * sd, 0, 1), f = S.feet[i], roll = ch('ft' + i, air * .34 + smooth(off, .5, 1) * .1 - (i ? tp : 0), i && P.tap ? 34 : 14, .7); f.roll(roll, off * .1);
      if (W0 > .01) { const u = ((W1 / (Math.PI * 2) + (i ? .5 : 0)) % 1 + 1) % 1, st = u < .6, k = st ? u / .6 : (u - .6) / .4, z = st ? 1 - 2 * k : -1 + 2 * (k * k * (3 - 2 * k)), up = st ? 0 : Math.sin(Math.PI * k), heel = st ? smooth(k, .62, 1) * .5 - (1 - smooth(k, 0, .16)) * .26 : lerp(.62, -.26, smooth(k, 0, .85)); f.roll(heel * W0, -.36 * W0); f.g.position.z += z * 44 * W0; f.g.position.y += up * 17 * W0; f.g.position.x -= sd * 7 * W0; f.g.updateMatrix(); }
      const K = f.ankle.clone().applyMatrix4(f.g.matrix), H = new V3(sd * 21.5, 0, 0).applyMatrix4(S.pel.matrix), d = H.distanceTo(K), m = H.clone().lerp(K, .5), kn = Math.sqrt(Math.max(0, 90.6 ** 2 - d * d)) * .62 + off * 5; m.z += 2.5 + kn; m.x += sd * (1 + kn * .22);
      l.f.p[0].copy(H); l.f.p[1].copy(m); l.f.p[2].copy(K); l.bend(l.f); });
  }
}
/* ---------- the stage: one renderer for every Sam on the page ---------- */
/* how he looks before his first move: the same pose as the still image it replaces (render_stills.py draws those with this table) */
export const STILLS = {
  wave: { R: A.wave, ...grin, head: [0, -.03, -.07], wt: .6, brow: [2.8, 0, 3, 0] }, cheer: { R: A.fist, ...grin, mouth: [9.8, 6.6, .95, 0], head: [-.05, 0, .04], brow: [3.2, 0, 3.2, 0], sh: [5, 1] },
  think: { ...MOODS.thinking }, check: { L: A.read, head: [.13, .2, .02], look: [.3, -.6], mouth: [8, 4.8, 0, .4] }, hold: { ...smile, head: [.01, 0, .03] },
  point: { R: A.point, ...smile, head: [-.01, .02, .04], lean: [0, -.02], twist: -.08, wt: -.5 }, rest: { mouth: [8.2, 5, 0, .3], head: [.03, 0, .03], squint: .5, wt: .4 }, shrug: { R: A.shrug, L: A.lift, sh: [7.5, 6.5], head: [0, 0, .12], mouth: [7, -1.4, 0, .8], brow: [4, 1.6, 4, 1.6] },
};
const AFTER = { wave: 'happy', cheer: 'happy', point: 'happy', hold: 'happy', rest: 'neutral', think: 'thinking' }; // the mood he keeps once he has moved
const SPEED = { wave: 1.2, point: 1.24, cheer: 1.02, shrug: 1.02 }; // short timing
const BOX = [320, 470];

export async function createStage(D, o = {}) {
  const gc = o.canvas || document.createElement('canvas'), r = new THREE.WebGLRenderer({ canvas: gc, antialias: true, alpha: true, powerPreference: 'low-power', failIfMajorPerformanceCaveat: !o.soft }); // no graphics chip: no 3D, the still stays
  r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1.06; r.setPixelRatio(1); r.setScissorTest(true); r.shadowMap.enabled = !!o.shadows; r.shadowMap.type = THREE.PCFShadowMap;
  const sc = new THREE.Scene(), pm = new THREE.PMREMGenerator(r); sc.environment = pm.fromScene(new RoomEnvironment(), .05).texture; sc.environmentIntensity = .5; pm.dispose();
  const key = new THREE.DirectionalLight('#fff5ea', 2.5); key.position.set(-190, 520, 420); key.target.position.set(0, 190, 0); key.castShadow = !!o.shadows; key.shadow.mapSize.set(1024, 1024); Object.assign(key.shadow.camera, { left: -190, right: 190, top: 250, bottom: -250, near: 100, far: 1200 }); key.shadow.bias = -.001; key.shadow.normalBias = 1.6; key.shadow.radius = 4;
  const rim = new THREE.DirectionalLight('#ffb199', 2.6), rim2 = new THREE.DirectionalLight('#ffd98a', 1.7); rim.position.set(330, 330, -330); rim2.position.set(-360, 260, -300); sc.add(key, key.target, rim, rim2, new THREE.HemisphereLight('#ffe9dc', '#5a4a66', .7));
  const S = buildSam(D); sc.add(S.root);
  /* the soft shadow under his feet, as in the flat drawing */
  const sh = new THREE.Mesh(new THREE.PlaneGeometry(190, 120).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: 1 } }, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;uniform float k;void main(){float d=length(u);gl_FragColor=vec4(.063,.13,.227,.34*k*pow(max(0.,1.-d),1.4));}' })); sh.position.set(0, .4, 2); sh.renderOrder = -1; sc.add(sh);
  /* the camera frames the flat drawing's box with a little headroom for a hop, so he is the size the page expects */
  const cam = new THREE.PerspectiveCamera(12, BOX[0] / BOX[1], 800, 4000), dist = 498 / 2 / Math.tan(6 * Math.PI / 180); const el = .055; cam.position.set(0, 233 + Math.sin(el) * dist, Math.cos(el) * dist); cam.lookAt(0, 233, 0);
  let drawn = 0, gw = 0, gh = 0, raf = 0, last = 0, lost = false, tier = 0, slow = 0, seen = 0, skip = false; const list = new Set();
  gc.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost = true; list.forEach((s) => s.fail?.()); });

  function draw(s) {
    const w = s.canvas.width, h = s.canvas.height; if (!w || !h || lost) return; if (w > gw || h > gh) { gw = Math.max(gw, w); gh = Math.max(gh, h); r.setSize(gw, gh, false); }
    drawn++; r.setViewport(0, 0, w, h); r.setScissor(0, 0, w, h); sh.material.uniforms.k.value = 1 / (1 + s.actor.y * .05); r.render(sc, cam); s.ctx.clearRect(0, 0, w, h); s.ctx.drawImage(gc, 0, gh - h, w, h, 0, 0, w, h);
  }
  function fit(s) { const b = s.box = s.canvas.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, b.width > 260 ? 2 : 2.5) * [1, .8, .6][Math.min(tier, 2)], w = Math.max(2, Math.round((b.width || 64) * d)), h = Math.round(w * BOX[1] / BOX[0]); if (Math.abs(s.canvas.width - w) > 1) { s.canvas.width = w; s.canvas.height = h; return true; } return false; }
  /* he looks toward the mouse; small Sams beside text do not, so reading is not disturbed */
  let mx = 0, my = 0; const onMove = (e) => { if (e.pointerType !== 'mouse' || tier > 2 || o.still?.()) return; mx = e.clientX; my = e.clientY; const t = performance.now() + 1200; let any = false; list.forEach((s) => { if (s.on && !s.idleOff && s.box.width >= 90) { s.eye = true; s.until = Math.max(s.until, t); any = true; } }); if (any) wake(); };
  window.addEventListener('pointermove', onMove, { passive: true });
  /* one frame: only Sams that are on screen and awake */
  function frame(t) {
    raf = 0; const dt = last ? Math.min((t - last) / 1000, .1) : 1 / 60, awake = [...list].filter((s) => s.on && (s.busy || t < s.until)); if (!awake.length || lost) { last = 0; return; }
    const calmly = awake.every((s) => s.quiet); if (calmly && last && t - last < 30) { raf = requestAnimationFrame(frame); return; } // breathing needs half the frames
    if (last) { seen++; if (t - last > (calmly ? 62 : 42)) slow++; if (seen >= 40) { if (slow > 24 && tier < 3) { tier++; if (tier > 2) list.forEach((s) => { s.idleOff = true; if (s.quiet) { s.busy = false; s.until = 0; } }); } seen = slow = 0; } } last = t;
    for (const s of awake) { fit(s); if (s.eye) s.actor.gaze = [clamp((mx - s.box.left - s.box.width / 2) / 420, -1.5, 1.5), clamp((s.box.top + s.box.height * .27 - my) / 420, -1.2, 1.2)]; s.actor.idle = s.quiet && !s.idleOff; s.actor.step(dt); draw(s); } raf = requestAnimationFrame(frame);
  }
  /* prepare the materials without holding up the page, then he is ready to draw */
  await r.compileAsync(sc, cam);
  if (lost) throw new Error('the 3D view was lost during setup'); // sam-live.js then keeps every still
  const wake = () => { if (!raf && !lost) { last = 0; raf = requestAnimationFrame(frame); } };

  return {
    get lost() { return lost; }, stats: () => ({ tier, sams: list.size, drawn, running: !!raf, calls: r.info.render.calls, triangles: r.info.render.triangles }),
    /* a Sam on the page: canvas is his box (320 by 470 in proportion). pose names the still he starts from. */
    add(canvas, pose, opt = {}) {
      const from = opt.from, actor = from ? from.actor : new Actor(null), s = { canvas, ctx: canvas.getContext('2d'), actor, on: false, busy: false, quiet: false, until: 0, fail: opt.fail }; actor.S = S; if (!from) { actor.idle = false; actor.blink = 1e9; actor.next = 1e9; } if (opt.rnd) actor.rnd = opt.rnd; if (opt.ticks != null) actor.ticks = opt.ticks;
      if (from) { from.remove(); actor.step(0); } else { actor.pose = STILLS[pose] || STILLS.hold; actor.step(0, true); } fit(s); draw(s); list.add(s);
      return {
        actor, redraw() { actor.S = S; fit(s); actor.step(0); draw(s); },
        ticks(n) { actor.ticks = n; if (!s.busy) { actor.step(0, true); draw(s); } },
        /* a picture on his clipboard; paint(g, w, h) draws it */
        sheet(paint) { const c = document.createElement('canvas'); c.width = 138; c.height = 186; paint(c.getContext('2d'), 138, 186); actor.sheet?.dispose(); const x = actor.sheet = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 4; if (!s.busy) { actor.step(0); draw(s); } },
        /* on screen or not: off screen nothing is computed or drawn */
        show(on) { s.on = on; if (on) wake(); },
        play(name, focus, late = 0) { const n = name === 'cheer' ? 'fist_pump' : name === 'point-left' ? 'point' : name; if (name === 'blink' || name === 'blinks') { actor.bl = 0; s.busy = true; wake(); return; } if (!MOVES[n]) return; if (late && actor.move && actor.move.n === n) { s.busy = true; wake(); return; } // a redraw mid-move: carry on
          actor.mood = AFTER[pose] || 'neutral'; actor.pose = {}; actor.start(n, MOVES, false, name === 'wave' ? { n: focus ? 3 : 2, s: 1 } : { s: 1 }); actor.move.sp = focus ? 1 : SPEED[name] || 1; if (late) actor.move.s -= late; s.busy = true; s.quiet = false; wake(); },
        /* the clock ran out: let him ease back into place, then stop drawing */
        end() { s.busy = false; s.quiet = false; s.until = performance.now() + 1500; wake(); },
        /* cut short (out of view, reduced motion): straight to his resting pose */
        stop() { s.busy = s.quiet = false; s.until = 0; actor.move = null; actor.jump = null; actor.y = actor.vy = 0; actor.bl = 9; actor.step(0, true); draw(s); },
        idle(on) { if (on && tier > 2) return; if (on) { s.busy = s.quiet = true; actor.pose = {}; actor.mood = AFTER[pose] || 'neutral'; actor.blink = .6 + Math.random() * 2; actor.next = actor.t + 1.6 + Math.random() * 3; wake(); } else { s.quiet = false; s.busy = false; } },
        remove() { list.delete(s); },
      };
    },
    dispose() { cancelAnimationFrame(raf); window.removeEventListener('pointermove', onMove); list.clear(); r.dispose(); },
  };
}
export { MOVES };
/* the parts of three.js and of this file that the home page's road (assets/road.js) draws with, so the page loads one copy */
export const T = { WebGLRenderer: THREE.WebGLRenderer, Scene: THREE.Scene, PMREMGenerator: THREE.PMREMGenerator, PerspectiveCamera: THREE.PerspectiveCamera, DirectionalLight: THREE.DirectionalLight, HemisphereLight: THREE.HemisphereLight, Group: THREE.Group, Mesh: THREE.Mesh, InstancedMesh: THREE.InstancedMesh, FrontSide: THREE.FrontSide, Object3D: THREE.Object3D, Color: THREE.Color, Vector2: THREE.Vector2, Sphere: THREE.Sphere, Box3: THREE.Box3, Vector3: THREE.Vector3, BufferGeometry: THREE.BufferGeometry, BufferAttribute: THREE.BufferAttribute, Float32BufferAttribute: THREE.Float32BufferAttribute, PlaneGeometry: THREE.PlaneGeometry, BoxGeometry: THREE.BoxGeometry, CylinderGeometry: THREE.CylinderGeometry, SphereGeometry: THREE.SphereGeometry, IcosahedronGeometry: THREE.IcosahedronGeometry, CircleGeometry: THREE.CircleGeometry, TorusGeometry: THREE.TorusGeometry, CapsuleGeometry: THREE.CapsuleGeometry, ShapeGeometry: THREE.ShapeGeometry, ExtrudeGeometry: THREE.ExtrudeGeometry, Shape: THREE.Shape, ShapePath: THREE.ShapePath, MeshStandardMaterial: THREE.MeshStandardMaterial, MeshPhysicalMaterial: THREE.MeshPhysicalMaterial, MeshBasicMaterial: THREE.MeshBasicMaterial, ShaderMaterial: THREE.ShaderMaterial, CanvasTexture: THREE.CanvasTexture, Fog: THREE.Fog, MathUtils: THREE.MathUtils, DoubleSide: THREE.DoubleSide, RepeatWrapping: THREE.RepeatWrapping, SRGBColorSpace: THREE.SRGBColorSpace, NeutralToneMapping: THREE.NeutralToneMapping, PCFShadowMap: THREE.PCFShadowMap, RoomEnvironment };
export { slab, fuse, mat, lightShadow };
