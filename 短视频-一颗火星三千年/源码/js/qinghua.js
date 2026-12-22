// 青花的配景：祥云、如意云肩、莲瓣。全用画布现画，左右能接上，贴在瓶身底纹上面
import * as THREE from 'three';
import { rng, TAU } from './util.js';
const INK = [24, 48, 140], rgba = (a, k = 1) => `rgba(${INK.map((v) => Math.round(v * k + 255 * (1 - k)) ).join(',')},${a})`;
function curl(g, x, y, r, dir, turns, lw, a0 = 0) { // 一个越卷越细的卷草头
  const n = 46; for (let i = 0; i < n; i++) { const k = i / n, k2 = (i + 1.15) / n, A = a0 + dir * k * turns * TAU, B = a0 + dir * k2 * turns * TAU, R = r * (1 - 0.86 * k), R2 = r * (1 - 0.86 * k2); g.lineWidth = lw * (1 - 0.62 * k); g.beginPath(); g.moveTo(x + Math.cos(A) * R, y + Math.sin(A) * R); g.lineTo(x + Math.cos(B) * R2, y + Math.sin(B) * R2); g.stroke(); }
  g.beginPath(); g.arc(x, y, lw * 0.9, 0, TAU); g.fill();
}
function cloud(g, x, y, s, flip, R) {
  g.save(); g.translate(x, y); g.scale(flip * s, s); g.lineCap = 'round'; const L = [[-1.75, 0.05, 0.42], [-1.02, -0.22, 0.66], [0.02, -0.46, 0.88], [1.05, -0.16, 0.62], [1.72, 0.10, 0.36]];
  // 拖在后面的云脚
  for (let i = 0; i < 4; i++) { const yy = 0.18 + i * 0.13, x0 = [-2.0, -1.2, 0.4, -0.5][i], x1 = [-4.1, 3.4, 4.3, -2.6][i]; for (let k = 0; k < 24; k++) { const a = k / 24, b = (k + 1.2) / 24, w = (v) => Math.sin(v * 5 + i) * 0.07; g.strokeStyle = rgba(0.85 * (1 - a * 0.7)); g.lineWidth = 0.075 * (1 - a * 0.85); g.beginPath(); g.moveTo(x0 + (x1 - x0) * a, yy + w(a)); g.lineTo(x0 + (x1 - x0) * b, yy + w(b)); g.stroke(); } }
  g.strokeStyle = g.fillStyle = rgba(0.95); g.lineWidth = 0.17; L.forEach(([a, b, r]) => { g.beginPath(); g.arc(a, b, r, 0, TAU); g.stroke(); });
  L.forEach(([a, b, r]) => { g.globalCompositeOperation = 'source-over'; const q = g.createRadialGradient(a, b + r * 0.25, r * 0.15, a, b, r); q.addColorStop(0, 'rgba(238,243,249,1)'); q.addColorStop(0.62, rgba(1, 0.24)); q.addColorStop(1, rgba(1, 0.62)); g.fillStyle = q; g.beginPath(); g.arc(a, b, r, 0, TAU); g.fill(); });
  g.fillStyle = 'rgba(238,243,249,1)'; g.beginPath(); g.ellipse(0, 0.32, 1.7, 0.24, 0, 0, TAU); g.fill();
  g.strokeStyle = g.fillStyle = rgba(0.95); L.forEach(([a, b, r], i) => curl(g, a, b + r * 0.06, r * 0.66, i < 2 ? -1 : 1, 1.45, 0.085, i < 2 ? 0.4 : 2.7)); g.restore();
}
function ruyi(g, x, y, w, h) { // 云肩：一朵朵倒挂的如意头
  g.save(); g.translate(x, y); g.scale(w / 2, h); const p = (k) => { g.beginPath(); g.moveTo(-1, 0); g.bezierCurveTo(-1.02 * k, 0.42 * k, -0.92 * k, 0.70 * k, -0.62 * k, 0.70 * k); g.bezierCurveTo(-0.44 * k, 0.70 * k, -0.34 * k, 0.60 * k, -0.30 * k, 0.52 * k); g.bezierCurveTo(-0.36 * k, 0.86 * k, -0.14 * k, 0.94 * k, 0, 1.0 * k); g.bezierCurveTo(0.14 * k, 0.94 * k, 0.36 * k, 0.86 * k, 0.30 * k, 0.52 * k); g.bezierCurveTo(0.34 * k, 0.60 * k, 0.44 * k, 0.70 * k, 0.62 * k, 0.70 * k); g.bezierCurveTo(0.92 * k, 0.70 * k, 1.02 * k, 0.42 * k, 1, 0); g.closePath(); };
  p(1); g.fillStyle = rgba(1, 0.82); g.fill(); p(0.86); g.fillStyle = 'rgba(238,243,249,1)'; g.fill(); p(0.72); g.fillStyle = rgba(1, 0.30); g.fill(); g.strokeStyle = g.fillStyle = rgba(0.95); curl(g, -0.52, 0.36, 0.20, 1, 1.4, 0.055, 1.2); curl(g, 0.52, 0.36, 0.20, -1, 1.4, 0.055, 1.9); g.lineWidth = 0.05; g.beginPath(); g.moveTo(0, 0.12); g.lineTo(0, 0.62); g.stroke(); g.beginPath(); g.arc(0, 0.70, 0.09, 0, TAU); g.fill(); g.restore();
}
function petal(g, x, y, w, h) { // 足部莲瓣：尖朝上
  g.save(); g.translate(x, y); g.scale(w / 2, h); const p = (k) => { g.beginPath(); g.moveTo(-0.96 * k, 0); g.bezierCurveTo(-1.02 * k, -0.62 * k, -0.52 * k, -0.80 * k, 0, -1.0 * k); g.bezierCurveTo(0.52 * k, -0.80 * k, 1.02 * k, -0.62 * k, 0.96 * k, 0); g.closePath(); };
  p(1); g.fillStyle = rgba(1, 0.85); g.fill(); p(0.86); g.fillStyle = 'rgba(238,243,249,1)'; g.fill(); p(0.66); const q = g.createLinearGradient(0, -0.66, 0, 0); q.addColorStop(0, rgba(1, 0.72)); q.addColorStop(1, rgba(1, 0.12)); g.fillStyle = q; g.fill(); g.strokeStyle = g.fillStyle = rgba(0.95); curl(g, 0, -0.30, 0.20, 1, 1.3, 0.05, 0.5); g.restore();
}
export function decoTexture(img, W = 4096, H = 2048) { // v 从下往上 0..1；img：瓶身的底纹，云只长在它留白的地方
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'), R = rng(5), Y = (v) => (1 - v) * H, band = (v, t) => { g.fillStyle = rgba(1, 0.85); g.fillRect(0, Y(v), W, t); };
  const w0 = 512, h0 = 256, k0 = document.createElement('canvas'); k0.width = w0; k0.height = h0; const kg = k0.getContext('2d', { willReadFrequently: true }); if (img) kg.drawImage(img, 0, 0, w0, h0); const px = img ? kg.getImageData(0, 0, w0, h0).data : null;
  const ink = (u, v, du, dv) => { if (!px) return 0; let m = 0, n = 0; for (let j = -6; j <= 6; j++) for (let i = -8; i <= 8; i++) { const x = ((Math.round((u + (du * i) / 8) * w0) % w0) + w0) % w0, vv = (v + (dv * j) / 6) * 1.06 - 0.03, y = Math.min(h0 - 1, Math.max(0, Math.round((1 - vv) * h0))), q = (y * w0 + x) * 4; const d = 0.9 - (px[q] * 0.45 + px[q + 1] * 0.45 + px[q + 2] * 0.1) / 255; m += d > 0.10 ? 1 : 0; n++; } return m / n; };
  const C = []; for (let tr = 0; tr < 5000 && C.length < 44; tr++) { const s = tr < 1500 ? 62 + 22 * R() : tr < 3200 ? 42 + 16 * R() : 26 + 12 * R(), u = R(), v = 0.24 + 0.57 * R(), du = (s * 2.5) / W, dv = (s * 1.35) / H; if (v + dv > 0.815 || ink(u, v, du, dv) > 0.035) continue; if (C.some(([a, b, r]) => { let d = Math.abs(a - u); d = Math.min(d, 1 - d); return d * W < (r + s) * 2.45 && Math.abs(b - v) * H < (r + s) * 1.15; })) continue; C.push([u, v, s, R() < 0.5 ? -1 : 1]); }
  C.forEach(([u, v, s, f]) => [-1, 0, 1].forEach((k) => { const x = (u + k) * W; if (x > -500 && x < W + 500) cloud(g, x, Y(v), s, f, R); }));
  const n = 14; for (let i = 0; i < n; i++) ruyi(g, ((i + 0.5) / n) * W, Y(0.905), W / n * 0.97, H * 0.085); band(0.912, 9); band(0.905, 4);
  const m = 20; for (let i = 0; i < m; i++) petal(g, ((i + 0.5) / m) * W, Y(0.045), W / m * 0.97, H * 0.105); band(0.046, 8); band(0.160, 4);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.wrapS = THREE.RepeatWrapping; t.premultiplyAlpha = true; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}

export function plumBranch() { // 伸进画面左上角的一枝梅：离镜头近，所以略虚
  const c = document.createElement('canvas'); c.width = 1280; c.height = 800; const g = c.getContext('2d'), R = rng(8); g.lineCap = 'round'; const fl = [], bud = [];
  const limb = (P, w) => { const cur = new THREE.CatmullRomCurve3(P.map(([x, y]) => new THREE.Vector3(x, y, 0))), n = 60; for (let pass = 0; pass < 2; pass++) for (let i = 0; i < n; i++) { const a = cur.getPoint(i / n), b = cur.getPoint((i + 1) / n), ww = w * (1 - (0.82 * i) / n) * (1 + 0.14 * Math.sin(i * 1.9)); g.strokeStyle = pass ? `rgb(${92 + 20 * Math.sin(i * 1.3)},${66 + 12 * Math.sin(i * 1.3)},50)` : 'rgb(40,25,20)'; g.lineWidth = pass ? ww * 0.34 : ww; const o = pass ? -ww * 0.24 : 0; g.beginPath(); g.moveTo(a.x, a.y + o); g.lineTo(b.x, b.y + o); g.stroke(); } return cur; };
  const put = (cur, list) => list.forEach(([k, d, r]) => { const q = cur.getPoint(k); (r > 13 ? fl : bud).push([q.x, q.y + d, r]); });
  g.filter = 'blur(2.5px)';
  const A = limb([[-40, 90], [130, 150], [300, 170], [450, 250], [640, 262], [800, 340], [960, 330]], 34), B = limb([[300, 170], [380, 110], [500, 96], [620, 40]], 15), D = limb([[450, 250], [500, 340], [600, 400], [640, 500]], 14), F = limb([[640, 262], [740, 210], [880, 205], [990, 150]], 12), H = limb([[130, 150], [180, 250], [170, 340], [240, 430]], 13);
  put(A, [[0.20, -30, 30], [0.36, 26, 33], [0.50, -28, 27], [0.70, 28, 31], [0.86, -22, 25], [0.93, 10, 11], [1.0, 0, 12]]); put(B, [[0.45, -22, 27], [0.8, 16, 24], [1, 0, 12], [0.9, -14, 10]]); put(D, [[0.45, 18, 28], [0.75, -8, 24], [0.92, 6, 11], [1, 0, 12]]); put(F, [[0.35, -20, 25], [0.7, 14, 27], [0.88, -8, 11], [1, 0, 12]]); put(H, [[0.4, 8, 26], [0.78, -6, 29], [0.95, 8, 11], [1, 4, 12]]);
  bud.forEach(([x, y, r]) => { const q = g.createRadialGradient(x - r * 0.3, y - r * 0.3, 1, x, y, r); q.addColorStop(0, 'rgb(255,176,186)'); q.addColorStop(1, 'rgb(206,58,84)'); g.fillStyle = q; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); });
  fl.forEach(([x, y, r]) => { const a0 = R() * TAU, sq = 0.72 + 0.28 * R(); for (let k = 0; k < 5; k++) { const a = a0 + (k / 5) * TAU, px = x + Math.cos(a) * r * 0.72, py = y + Math.sin(a) * r * 0.72 * sq; const q = g.createRadialGradient(x, y, r * 0.1, px, py, r * 0.85); q.addColorStop(0, 'rgb(226,70,100)'); q.addColorStop(0.45, 'rgb(250,150,166)'); q.addColorStop(1, 'rgb(255,214,220)'); g.fillStyle = q; g.beginPath(); g.ellipse(px, py, r * 0.62, r * 0.56, a, 0, TAU); g.fill(); g.strokeStyle = 'rgba(190,60,88,.35)'; g.lineWidth = 2; g.stroke(); }
    for (let k = 0; k < 11; k++) { const a = R() * TAU, d = r * (0.30 + 0.25 * R()); g.strokeStyle = 'rgba(255,236,190,.9)'; g.lineWidth = 1.8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * d, y + Math.sin(a) * d * sq); g.stroke(); g.fillStyle = 'rgb(255,214,96)'; g.beginPath(); g.arc(x + Math.cos(a) * d, y + Math.sin(a) * d * sq, 3, 0, TAU); g.fill(); } });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(8.8, 5.5), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { map: { value: t }, k: { value: 1 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; uniform sampler2D map; uniform float k; void main(){ vec4 c=texture2D(map,u); vec3 q=c.a>.003?pow(c.rgb/c.a,vec3(2.2)):vec3(0.); gl_FragColor=vec4(q*c.a*k,c.a); }' })); m.frustumCulled = false; return m;
}
