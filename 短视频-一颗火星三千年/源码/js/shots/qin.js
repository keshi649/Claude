// 秦：① 落在兵马俑方阵前面  ② 三张脸的眼珠子一起滑下来，小怪吓得变成陶俑  ③ 碎陶壳里窜出来，沿着俑坑跑，撞墙
import * as THREE from 'three';
import { Plate, Spr, Sparks, Flakes, burst, glow, beams, persp, viewH, shadow, shatter, col } from '../prims.js';
import { Puffs } from '../puffs.js';
import { Monster, runPose } from '../monster.js';
import { NOISE } from '../glsl.js';
import { Arrows } from './arrows.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeInOut, backOut, hit, inv, track, rng, noise1, lin, pulse, TAU } from '../util.js';

const T17 = Math.tan((17 * Math.PI) / 180);
export const DUSTLIT = { keyDir: [0.25, 0.95, 0.35], keyCol: [1.75, 1.25, 0.72], skyCol: [0.42, 0.31, 0.20], gndCol: [0.36, 0.23, 0.12], rimDir: [0, 0.8, -1], rimCol: [2.4, 1.6, 0.85] };

export const army = {
  name: 'army', start: 5.0, end: 6.0, grade: { bloom: 0.55, th: 0.85, vig: 0.4, con: 1.05, sat: 1.05 }, mb: (lt) => (lt < 0.28 ? 3 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(34); this.layers = [{ scene: s, camera: this.camera }];
    this.D = 60; const h = 2 * this.D * T17 * 1.16; this.bg = new Plate(E.tex.army, { w: (h * 16) / 9, h, depth: E.tex.army_d, amt: 14, seg: 240 }); s.add(this.bg);
    this.be = beams(60, 34, { c: [1, 0.72, 0.4], gain: 0.22, src: [0.5, 1.35], n: 7, aim: 0.0 }); this.be.position.set(0, 9, -20); s.add(this.be);
    this.dust = new Flakes(420, { box: [34, 16, 26], cen: [0, 6, 2], wind: [0.4, 0.15, 0.2], size: 0.075, c1: [1, 0.78, 0.5], add: true, gain: 0.5, face: 1, near: 4 }); s.add(this.dust);
    this.ring = new Puffs([...Array(34)].map((_, i) => { const a = (i / 34) * TAU, R = rng(i + 77); return { p: [Math.cos(a) * 1.5, 0.2, 3 + Math.sin(a) * 0.8], v: [Math.cos(a) * (7 + 7 * R()), 0.8 + 1.6 * R(), Math.sin(a) * (4 + 4 * R())], t0: 0.25, life: 0.9 + 0.7 * R(), s0: 0.8, s1: 3 + 2.6 * R(), a: 0.5 }; }), { floor: 0, c1: [0.42, 0.27, 0.14], c2: [0.86, 0.62, 0.37], lit: [1, 0.8, 0.5], drag: 3.2 }); this.ring.renderOrder = 5; s.add(this.ring);
    this.deb = new Flakes(1, {}); this.sh = shadow(9, 3.6, 0.7); s.add(this.sh); this.m = new Monster(); s.add(this.m.group); this.m.light(DUSTLIT);
  },
  frame(lt, t, E) {
    const c = this.camera, push = easeOut(lt, 2); c.position.set(lerp(-0.7, 0.3, push), 6.2, lerp(21.5, 19.6, push)); c.lookAt(c.position.x * 0.6, 6.2 - 18 * 0.0785, 0); const q = hit(lt, 0.25, 8);
    this.bg.position.set(0, 6.2 - (this.D + 18) * 0.0785 + 0.35, -this.D + 18); this.bg.u.time.value = t; this.be.u.time.value = t; this.dust.u.time.value = t; this.ring.u.time.value = lt;
    const m = this.m, y = lt < 0.25 ? lerp(13, 0, easeIn(lt / 0.25, 1.35)) : 0; m.group.scale.setScalar(0.50); m.group.position.set(0, y + 0.55, 1.6); const land = hit(lt, 0.25, 6.5);
    m.group.rotation.y = track([[0, -0.4], [0.25, 0], [0.5, 0], [0.62, -0.62], [0.75, -0.62], [0.88, 0.62], [1, 0.62]], lt);
    m.pose({ sq: lt < 0.25 ? 0.16 : -0.42 * land * Math.cos((lt - 0.25) * 21), armL: lt < 0.25 ? -0.9 : lerp(-0.4, 0.32, smooth(0.25, 0.5, lt)), armR: lt < 0.25 ? -0.9 : lerp(-0.4, 0.32, smooth(0.25, 0.5, lt)), legs: lt < 0.25 ? [0.3, -0.3, -0.3, 0.3] : [0, 0, 0, 0], eye: track([[0, 1.1], [0.24, 1.1], [0.27, 0.1], [0.4, 0.1], [0.48, 1.1], [1, 1.15]], lt), look: track([[0, 0], [0.5, 0], [0.6, -0.9], [0.75, -0.9], [0.86, 0.9], [1, 0.9]], lt), tuftSq: 0.4 * land * Math.cos((lt - 0.25) * 18), horn: 0.1 * land * Math.sin((lt - 0.25) * 30) });
    this.sh.position.set(0, 0.57, 1.6); const k = clamp(1 - y / 13); this.sh.u.a.value = 0.75 * k; this.sh.scale.set(5 + 4 * k, 2 + 1.6 * k, 1); m.update();
  },
};

// ② 三张脸的特写：眼珠子一起滑下来盯着它；小怪从脚到头变成陶俑
// 眼睛位置写在 EYE4 里（图里的 0..1 坐标、半宽、半高），瞳孔只画在眼白上
export const EYE4 = [[0.2164, 0.6029, 0.0174, 0.0156], [0.2948, 0.6011, 0.0156, 0.0156], [0.4607, 0.5988, 0.0164, 0.0142], [0.5422, 0.597, 0.0172, 0.0161], [0.7242, 0.5997, 0.0148, 0.0133], [0.8003, 0.5997, 0.0164, 0.0152]];
export const faces = {
  name: 'faces', start: 6.0, end: 7.0, grade: { bloom: 0.5, th: 0.9, vig: 0.45, con: 1.06, sat: 1.04 },
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(34); this.layers = [{ scene: s, camera: this.camera }]; const F = E.tex.faces_eye || [];
    const h = 2 * 60 * T17 * 1.12; this.bg = new Plate(E.tex.faces, { w: (h * 16) / 9, h, depth: E.tex.faces_d, amt: 10, seg: 200, head: 'uniform sampler2D white; uniform vec4 ey[6]; uniform vec2 gz[6];',
      post: `for(int i=0;i<6;i++){ vec4 e=ey[i]; vec2 q=(u-e.xy)/e.zw; if(abs(q.x)<1.5&&abs(q.y)<1.8){ float w=texture2D(white,u).r; vec2 p=(q-gz[i])*vec2(1.,e.w/e.z/1.764); float r=length(p); c*=1.-.35*w*smoothstep(.1,1.,q.y); c=mix(c,vec3(.10,.045,.018),smoothstep(.56,.50,r)*w); c=mix(c,vec3(.012,.007,.004),smoothstep(.43,.36,r)*w); c+=vec3(1.1,.95,.75)*smoothstep(.13,.07,length(p-vec2(-.15,.17)))*w; } }`,
      uni: { white: E.tex.faces_w, ey: [...Array(6)].map((_, i) => new THREE.Vector4(...(EYE4[i] || [0, 0, 0, 0]))), gz: [...Array(6)].map(() => new THREE.Vector2(0, 4)) } }); s.add(this.bg);
    this.be = beams(60, 34, { c: [1, 0.72, 0.4], gain: 0.16, src: [0.55, 1.35], n: 7, aim: 0 }); this.be.position.set(0, 9, -20); s.add(this.be);
    this.dust = new Flakes(260, { box: [26, 14, 18], cen: [0, 6, 6], wind: [0.3, 0.1, 0.1], size: 0.06, c1: [1, 0.78, 0.5], add: true, gain: 0.5, face: 1, near: 4 }); s.add(this.dust);
    this.m = new Monster(); s.add(this.m.group); this.m.light(DUSTLIT); this.m.setMaterial('fur', { wipeTo: 'clay' });
    this.sweat = new THREE.Mesh(new THREE.SphereGeometry(0.2, 16, 12), new THREE.ShaderMaterial({ transparent: true, vertexShader: 'varying vec3 n,v; void main(){ n=normalize(normalMatrix*normal); vec4 q=modelViewMatrix*vec4(position,1.); v=-normalize(q.xyz); gl_Position=projectionMatrix*q; }', fragmentShader: 'varying vec3 n,v; void main(){ float f=pow(1.-max(dot(n,v),0.),2.); float s=smoothstep(.93,.97,dot(normalize(n),normalize(vec3(-.4,.6,.7)))); gl_FragColor=vec4(vec3(.55,.75,.95)*(.5+f)+s*1.6,.35+.6*f+s); }' })); this.sweat.scale.set(1, 1.45, 1); s.add(this.sweat);
  },
  frame(lt, t, E) {
    const c = this.camera, k = easeOut(lt, 1.6); c.position.set(lerp(0.4, -0.2, k), 6.2, lerp(20.5, 18.2, k)); c.lookAt(0, 6.0, 0); this.bg.position.set(0, 5.2, -42); this.bg.u.time.value = t; this.be.u.time.value = t; this.dust.u.time.value = t;
    // 先是一对对空白的眼珠；瞳孔从上面滚下来，一个接一个盯住它
    this.bg.u.gz.value.forEach((v, i) => { const T = [0.125, 0.25, 0.375][[2, 0, 1][i >> 1]], y = track([[0, 3.6], [T - 0.06, 3.6], [T, -0.42, (x) => easeIn(x, 1.5)], [T + 0.05, -0.12, (x) => easeOut(x, 2)], [T + 0.1, -0.34], [1, -0.34]], lt); v.set([0.24, 0.24, 0, 0, -0.24, -0.24][i] * smooth(T - 0.03, T + 0.03, lt), y); });
    const m = this.m, turn = track([[0, 2.7], [0.18, 2.7], [0.42, 0.12, (x) => easeInOut(x, 2)], [1, 0.05]], lt); m.group.scale.setScalar(0.56); m.group.position.set(0, -0.12, 5); m.group.rotation.y = turn;
    const fz = smooth(0.62, 0.7, lt), shiver = (1 - fz) * smooth(0.42, 0.5, lt) * Math.sin(lt * 95) * 0.028;
    m.pose({ lean: shiver, sq: 0.05 * Math.sin(lt * 9) * (1 - fz) + 0.07 * hit(lt, 0.42, 10) - 0.05 * hit(lt, 0.66, 12), armL: lerp(0.34, 0.95, fz), armR: lerp(0.34, 0.95, fz), eye: track([[0, 1], [0.42, 1], [0.47, 1.4], [0.62, 1.35, lin], [0.68, 1.0], [1, 1]], lt), eyeW: track([[0.4, 1], [0.47, 1.16], [0.62, 1.16], [0.7, 1]], lt), look: track([[0, 0], [0.5, 0.0], [0.56, -0.8], [0.62, 0.8], [0.68, 0]], lt), looky: 0.6 * smooth(0.42, 0.5, lt) * (1 - fz) });
    const w = easeInOut(inv(0.5, 0.80, lt), 1.5); m.L.wipeOn.value = 1; m.L.wipe.value.set(0, 1, 0, lerp(-1.6, 7.4, w)); m.L.wipe.value.set(0, -1, 0, -lerp(-1.6, 7.4, w)); m.L.wipeSoft.value = 0.28; m.L.wipeGlow.value.setRGB(1.5 * (w < 1 ? 1 : 0), 0.75 * (w < 1 ? 1 : 0), 0.28 * (w < 1 ? 1 : 0));
    m.each((u) => { u.crackAmt.value = 0.55; }); const sw = inv(0.80, 1.0, lt); this.sweat.visible = lt > 0.78; this.sweat.position.set(1.82, lerp(4.45, 3.0, easeIn(sw, 1.8)), 5 + 1.62); this.sweat.scale.setScalar(1).multiply(new THREE.Vector3(1, 1.45, 1)).multiplyScalar(0.8 * smooth(0.78, 0.84, lt)); m.update();
  },
};


// ③ 撒腿就跑：镜头横着跟。最后半秒和“唐”共用同一个站位，墙从中间扫过去
export const RUN = { x: -1.6, scale: 0.42, fov: 30, dist: 20, camY: 3.6 };
export function runRight(m, t, o = {}) { // 秦、唐共用：同一时刻必须摆出同一个姿势
  const ph = t * 4, by = o.y || 0; m.group.scale.setScalar(RUN.scale); m.group.position.set(RUN.x + (o.dx || 0), by, 0); m.group.rotation.set(0, 1.02, 0);
  m.pose({ ...runPose(ph, { amp: 1.05, hop: 0.85 }), armLf: 0.3 * Math.sin(ph * TAU), look: 0.35, eye: Math.sin(t * 2.1) > 0.985 ? 0.1 : 1.05, ...(o.pose || {}) }); return ph;
}
export const pitrun = {
  name: 'pitrun', start: 7.0, end: 9.0, grade: { bloom: 0.55, th: 0.88, vig: 0.44, con: 1.14, sat: 1.14 }, mb: (lt) => (lt < 0.45 ? 14 : 4),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(RUN.fov); this.layers = [{ scene: s, camera: this.camera }];
    this.bgs = [0, 1].map((i) => { const p = new Plate(E.tex.pit, { w: 47 * 2.353, h: 47 }); p.position.set(0, 9, -42); if (i) p.scale.x = -1; s.add(p); return p; });
    this.gr = new THREE.Mesh(new THREE.PlaneGeometry(120, 26), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { off: { value: 0 } }, vertexShader: 'varying vec3 w; varying vec2 u; void main(){ u=uv; vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; gl_Position=projectionMatrix*viewMatrix*q; }', fragmentShader: `precision highp float; ${NOISE} varying vec3 w; varying vec2 u; uniform float off; void main(){ vec2 p=vec2(w.x+off,w.z*1.6); float n=fbm(p*.6), f=fbm(p*3.4), g=hash12(floor(p*7.)); vec3 c=mix(vec3(.20,.105,.045),vec3(.62,.40,.20),n*.55+f*.45); c*=mix(.75,1.1,step(.12,g)); c*=.55+.75*smoothstep(-12.,3.,w.z)*smoothstep(12.,1.,w.z); gl_FragColor=vec4(c,smoothstep(1.,.80,u.y)); }` })); this.gr.rotation.x = -Math.PI / 2; this.gr.position.set(0, 0, -4); s.add(this.gr);
    this.be = beams(44, 24, { c: [1, 0.72, 0.4], gain: 0.2, src: [0.7, 1.3], n: 9, aim: 0.25 }); this.be.position.set(0, 6, -14); s.add(this.be);
    const L = []; for (let i = 0; i < 40; i++) { const R = rng(i + 9); L.push({ p: [RUN.x - 0.8 + R() * 1.6, 0.15, (R() - 0.5) * 1.6], v: [-9 - 6 * R(), 0.8 + 2.2 * R(), (R() - 0.5) * 2], t0: i * 0.05, life: 0.75 + 0.4 * R(), s0: 0.5, s1: 2.6 + 1.6 * R(), a: 0.5 }); } this.kick = new Puffs(L, { floor: 0, c1: [0.42, 0.27, 0.14], c2: [0.88, 0.64, 0.38], lit: [1, 0.8, 0.5], drag: 1.4 }); this.kick.renderOrder = 6; s.add(this.kick);
    this.dust = new Flakes(420, { box: [34, 14, 22], cen: [0, 5, 0], wind: [-13, 0.3, 0.2], streak: 0.012, size: 0.085, c1: [1, 0.78, 0.5], add: true, gain: 0.55, face: 1, near: 4 }); s.add(this.dust);
    // 陶壳碎片：按格子打碎一只圆球形的壳
    const g = shatter({ pos: (u, v) => { const a = u * TAU, b = (v - 0.5) * Math.PI * 0.98; return new THREE.Vector3(Math.sin(a) * Math.cos(b) * 2.5, 2.35 + Math.sin(b) * 1.9, Math.cos(a) * Math.cos(b) * 1.6); }, W: 12, H: 6, cells: 90, seed: 5, thick: 0.13, wrapU: true, rings: 1, segLen: 0.6, jag: 0.1 });
    this.sh = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { k: { value: 0 }, dx: { value: 0 } }, vertexShader: `attribute vec3 ce; attribute vec4 rn; attribute float sd; uniform float k,dx; varying vec3 vN,vO; varying float vS; mat3 rot(vec3 a,float s){ float c=cos(s),q=1.-c; s=sin(s); return mat3(c+a.x*a.x*q,a.x*a.y*q+a.z*s,a.x*a.z*q-a.y*s,a.y*a.x*q-a.z*s,c+a.y*a.y*q,a.y*a.z*q+a.x*s,a.z*a.x*q+a.y*s,a.z*a.y*q-a.x*s,c+a.z*a.z*q); }
      void main(){ vec3 d=normalize(ce-vec3(0.,2.2,0.)); mat3 M=rot(normalize(rn.xyz*2.-1.+.01),(rn.w*2.-1.)*14.*k); vec3 p=M*(position-ce)+ce+d*(3.+7.*rn.z)*k+vec3(-10.*k*k-dx*k,3.*k-13.*k*k,0.); vO=position; vS=sd; vN=normalize(mat3(modelMatrix)*(M*normal)); vec4 w=modelMatrix*vec4(p,1.); w.y=max(w.y,.05); gl_Position=projectionMatrix*viewMatrix*w; }`, fragmentShader: `precision highp float; ${NOISE} varying vec3 vN,vO; varying float vS; void main(){ vec3 N=normalize(vN); float n=fbm3(vO*2.5), l=max(dot(N,normalize(vec3(.25,.9,.45)))*.7+.3,0.); vec3 b=mix(vec3(.24,.095,.038),vec3(.60,.30,.145),n); if(vS>.5) b*=.62; gl_FragColor=vec4(b*(.45+1.35*l),1.); }` })); this.sh.frustumCulled = false; this.sh.position.x = RUN.x; s.add(this.sh);
    this.ar = new Arrows([[0.50, -3.4, 0.6], [0.625, -4.4, -1.2], [0.75, -3.3, 0.9], [0.875, -4.9, 0.2], [1.0, -3.2, -0.8], [1.0, -6.2, 1.4], [1.125, -4.1, 0.9], [1.25, -3.2, 0.3], [1.25, -5.4, -1.6], [1.375, -4.3, 1.1], [1.5, -3.1, -0.6], [1.5, -6.0, 0.4], [1.625, -3.9, 1.0], [1.75, -3.2, 0.2], [0.44, 5.6, -3.2], [0.56, 8.6, -2.4], [0.69, 6.4, -3.6], [0.81, 9.4, -2.0], [0.90, 7.2, -4.2], [1.06, 10.2, -2.8], [1.12, 5.8, -3.4], [1.19, 8.8, 2.6], [1.31, 7.4, -2.2], [1.40, 10.6, -3.8], [1.47, 6.2, -2.6], [1.56, 9.0, -3.0]].map(([t, x, z], i) => ({ t, x, z, a: i < 14 ? -0.55 - 0.12 * (i % 3) : -0.34 - 0.07 * (i % 3) })), (x) => this.dist(x) * 1.6); s.add(this.ar.group);
    this.tip = new Puffs(this.ar.A.map(({ o }, i) => ({ p: [o.x, 0.15, o.z], v: [-16, 2.2, 0], t0: o.t, life: 0.42, s0: 0.3, s1: 1.7, a: 0.55 })), { floor: 0, c1: [0.45, 0.29, 0.15], c2: [0.9, 0.66, 0.4], lit: [1, 0.8, 0.5], drag: 1.2 }); this.tip.renderOrder = 7; s.add(this.tip);
    this.shd = shadow(6, 2.4, 0.7); s.add(this.shd); this.m = new Monster(); s.add(this.m.group); this.m.light(DUSTLIT);
  },
  dist(lt) { return 22 * Math.max(0, lt - 0.35) + 3 * easeIn(inv(0.12, 0.7, lt), 1.6); },
  frame(lt, t, E) {
    const c = this.camera; const z = track([[0, 15], [0.45, 17], [1.3, RUN.dist], [2, RUN.dist]], lt); c.position.set(0, RUN.camY, z); c.lookAt(0, RUN.camY - 0.25, 0); c.rotation.z = 0.02 * Math.sin(lt * 7) * (1 - smooth(1.4, 1.75, lt));
    const go = easeIn(inv(0.12, 0.7, lt), 1.6), dist = this.dist(lt); this.ar.set(lt); this.tip.u.time.value = lt; const W = 47 * 2.353, off = (dist * 1.25) % (2 * W); this.bgs.forEach((b, i) => { let x = i * W - off + W * 0.18; while (x < -W) x += 2 * W; b.position.x = x; b.u.time.value = t; }); this.gr.material.uniforms.off.value = dist * 1.6; this.be.u.time.value = t; this.dust.u.time.value = lt * go + t * 0.05; this.kick.u.time.value = lt - 0.25;
    const m = this.m; if (lt < 0.22) { const q = lt / 0.22; runRight(m, t); m.group.rotation.y = lerp(0.05, 1.02, easeInOut(q, 2)); m.pose({ sq: -0.2 * Math.sin(q * Math.PI), eye: 1.25, eyeW: 1.1, armL: -0.7, armR: -0.7 }); } else runRight(m, t, { y: 0 });
    this.sh.material.uniforms.k.value = (lt + 0.035) * 1.15; /* 一进来就已经裂开，不让人看见整个的壳 */ this.sh.visible = lt < 1.1; this.shd.position.set(RUN.x, 0.02, 0); m.update();
  },
};
