// 今：打铁花的夜里。① 铁水泼开，小怪落在人群前面  ② 骑上大鱼灯，从人群和灯笼上面掠过  ③ 升到城市上空，满天烟花
import * as THREE from 'three';
import { Plate, Spr, Sparks, Flakes, burst, glow, persp, viewH, shadow, col } from '../prims.js';
import { Puffs } from '../puffs.js';
import { Monster, runPose } from '../monster.js';
import { NOISE } from '../glsl.js';
import { Block } from './nian.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeInOut, backOut, hit, inv, track, rng, noise1, lin, TAU } from '../util.js';

// 一泼铁水：先一小股往上蹿，再整朵炸开成花
export function ironFlower(p, t, o = {}) {
  const s = o.k || 1, seed = o.seed || 1;
  return [
    ...burst({ n: Math.round(2300 * (o.n || 1)), p, t, dt: 0.05, v0: 3 * s, v1: 15 * s, pow: 0.55, dir: [0, 1, 0], dirK: 0.45, life: 1.9, s: 0.055 * s, seed, flat: 0.8 }),
    ...burst({ n: Math.round(1300 * (o.n || 1)), p, t: t + 0.03, dt: 0.12, v0: 1, v1: 8 * s, pow: 0.8, dir: [0, 0.6, 0], dirK: 0.3, life: 2.4, s: 0.038 * s, seed: seed + 50, jit: 0.6 * s }),
  ];
}
const FLOWERS = [[0.02, [-3.2, 7.5, -7], 1.15], [0.5, [6.5, 9.0, -11], 1.2], [1.0, [-8.5, 9.5, -12], 1.25], [1.5, [2.0, 10.5, -13], 1.45]];
export const iron = {
  name: 'iron', start: 30.5, end: 32.5, grade: { bloom: 0.68, th: 0.82, vig: 0.42, con: 1.07, sat: 1.1 },
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(38); this.layers = [{ scene: s, camera: this.camera }];
    this.bg = new Plate(E.tex.night, { w: 78, h: 44 }); this.bg.position.set(0, 12, -34); this.bg.u.flick.value = 0.35; s.add(this.bg);
    const L = []; FLOWERS.forEach(([t, p, k], i) => L.push(...ironFlower(p, t, { k, seed: 11 + i * 7 }))); this.sk = new Sparks(L, { g: -8.5, drag: 0.95, stretch: 0.085, floor: 0.02, hot: [2.3, 1.35, 0.50], cool: [1.4, 0.34, 0.05] }); this.sk.renderOrder = 20; s.add(this.sk);
    const N = []; FLOWERS.forEach(([t, p], i) => N.push(...burst({ n: 90, p: [i % 2 ? 4 : -4, 9, 5], t: t + 0.25, dt: 0.5, v0: 1, v1: 6, jit: 9, dir: [0, -0.3, 0.4], dirK: 0.6, life: 1.6, s: 0.10, seed: 90 + i }))); this.near = new Sparks(N, { g: -8, drag: 0.8, stretch: 0.05, floor: 0.02, hot: [2.4, 1.5, 0.6] }); this.near.renderOrder = 40; s.add(this.near);
    this.gl = FLOWERS.map(([, p, k]) => { const g = glow(26 * k, [1, 0.52, 0.16], 0, true); g.position.set(...p); g.renderOrder = 15; s.add(g); return g; });
    this.fl = new THREE.Mesh(new THREE.PlaneGeometry(120, 60), new THREE.ShaderMaterial({ uniforms: { c: { value: col(0, 0, 0) }, p: { value: new THREE.Vector3() } }, vertexShader: 'varying vec3 w; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; gl_Position=projectionMatrix*viewMatrix*q; }', fragmentShader: 'varying vec3 w; uniform vec3 c; float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);} void main(){ vec2 g=vec2(w.x*.55,w.z*.4); g.x+=step(1.,mod(g.y,2.))*.5; vec2 f=fract(g); float e=smoothstep(0.,.04,min(min(f.x,1.-f.x),min(f.y,1.-f.y))); float n=h(floor(g)); vec3 b=mix(vec3(.010,.009,.012),vec3(.034,.028,.030),n)*mix(.35,1.,e); float d=length(w.xz-vec2(0.,-4.)); gl_FragColor=vec4(b*(.5+c*14./(1.+d*d*.012)),smoothstep(-26.,-12.,w.z)); }', transparent: true, depthWrite: false })); this.fl.rotation.x = -Math.PI / 2; this.fl.renderOrder = 1; s.add(this.fl);
    this.sm = new Puffs([...Array(16)].map((_, i) => { const R = rng(i + 5); return { p: [(R() - 0.5) * 30, 2 + R() * 7, -14 + R() * 6], v: [(R() - 0.5) * 2, 0.6, 0], t0: -1 - R() * 2, life: 9, s0: 7, s1: 14, a: 0.16 }; }), { c1: [0.10, 0.05, 0.03], c2: [0.42, 0.20, 0.08], lit: [1, 0.5, 0.2] }); this.sm.renderOrder = 10; s.add(this.sm);
    this.sh = shadow(9, 3.4, 0.7); s.add(this.sh);
    this.m = new Monster(); s.add(this.m.group);
  },
  frame(lt, t, E) {
    const m = this.m; this.sk.u.time.value = lt; this.near.u.time.value = lt; this.bg.u.time.value = t; this.sm.u.time.value = lt;
    let P = 0; FLOWERS.forEach(([ft, p, k], i) => { const a = lt < ft ? 0 : Math.exp(-(lt - ft) * 2.6); this.gl[i].u.g.value = a * 1.1; this.gl[i].scale.setScalar(20 * k * (0.7 + 0.6 * easeOut(lt - ft, 2))); P = Math.max(P, a); }); this.bg.u.gain.value = 0.62 + 0.55 * P; this.fl.material.uniforms.c.value.setRGB(1.4 * P + 0.2, 0.75 * P + 0.1, 0.3 * P + 0.05);
    const z = track([[0, 15.5], [0.9, 19.5, (x) => easeOut(x, 2)], [2, 21.5, lin]], lt); this.camera.position.set(lerp(-1.6, 1.4, lt / 2), 2.3 + 0.3 * lt, z); this.camera.lookAt(0.2, 5.6 + 0.4 * lt, 0);
    // 从火里翻出来落地 → 抬头看呆 → 蹦起来
    const y = track([[0, 7.5], [0.34, 0, (x) => easeIn(x, 1.8)], [0.5, 0], [1.42, 0], [1.72, 2.6, (x) => easeOut(x, 2)], [2.0, 5.4, lin]], lt), land = hit(lt, 0.34, 7); const cr = pulseUp(lt, 1.22, 0.24);
    m.group.scale.setScalar(0.58); m.group.position.set(-0.3, y, 2); m.group.rotation.set(0, track([[0, 0.9], [0.34, 0.25], [0.62, 0.35], [0.8, 0.35], [1.05, -0.35], [1.4, 0.15], [2, 0.5]], lt), 0);
    const wob = Math.sin((lt - 0.34) * 26) * land; const up = smooth(0.55, 0.75, lt);
    m.pose({ sq: -0.30 * land * Math.abs(Math.cos((lt - 0.34) * 13)) - 0.26 * cr + (y > 0.1 ? 0.08 : 0), pitch: -0.16 * up * (1 - cr) + (y > 0.1 && lt < 0.4 ? 0.3 : 0), lean: 0.05 * wob, armL: y > 0.1 ? -0.8 : lerp(0.3, -0.55 + 0.12 * Math.sin(lt * 15), up), armR: y > 0.1 ? -0.8 : lerp(0.3, -0.55 - 0.12 * Math.sin(lt * 15), up), legs: y > 0.1 ? [0.4, -0.4, -0.35, 0.45] : [0, 0, 0, 0], eye: track([[0, 0.6], [0.3, 0.6], [0.4, 0.1], [0.55, 1.18], [1.0, 1.15, lin], [1.05, 0.08], [1.11, 1.15], [2, 1.15]], lt), eyeW: 1.0 + 0.08 * up, looky: 0.5 * up, look: 0.35 * Math.sin(lt * 2.2), tuftSq: 0.25 * land });
    m.light({ keyDir: [-0.55, 0.8, 0.34], keyCol: [0.75 + 1.9 * P, 0.52 + 1.12 * P, 0.32 + 0.46 * P], skyCol: [0.10 + 0.16 * P, 0.11 + 0.10 * P, 0.20 + 0.04 * P], gndCol: [0.10 + 0.22 * P, 0.055 + 0.11 * P, 0.035 + 0.04 * P], rimDir: [0, 0.5, -1], rimCol: [1.2 + 3.4 * P, 0.65 + 1.75 * P, 0.25 + 0.6 * P], ptPos: [1, 5, 14], ptCol: [0.55, 0.42, 0.30], ptRange: 14 });
    this.sh.position.set(-0.3, 0.03, 2); this.sh.u.a.value = 0.75 * clamp(1 - y / 7); m.update();
  },
};
function pulseUp(t, a, d) { const k = (t - a) / d; return k < 0 || k > 1 ? 0 : Math.sin(Math.PI * k); }

// ---------- 红灯笼、孔明灯、举手机的人群 ----------
export class Lanterns extends THREE.Mesh { // kind 0 圆红灯笼，1 孔明灯；list: [{p, s, ph, v}]
  constructor(list, o = {}) {
    const n = list.length, g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv); const a = new Float32Array(n * 4), b = new Float32Array(n * 4); list.forEach((e, i) => { a.set([...e.p, e.s], i * 4); b.set([e.ph || 0, ...(e.v || [0, 0, 0])], i * 4); }); g.setAttribute('ia', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('ib', new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = n;
    super(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { time: { value: 0 }, kind: { value: o.kind || 0 }, off: { value: new THREE.Vector3() }, gain: { value: o.gain ?? 1 }, wrapX: { value: o.wrap || 0 } }, vertexShader: `attribute vec4 ia,ib; uniform float time,wrapX; uniform vec3 off; varying vec2 vQ; varying float vF,vS; void main(){ vQ=uv-.5; vS=fract(ib.x*.37); vec3 p=ia.xyz+ib.yzw*time+off*1.; if(wrapX>0.) p.x=mod(p.x+wrapX*.5,wrapX)-wrapX*.5; p.x+=.25*sin(time*1.1+ib.x*6.); p.y+=.18*sin(time*1.7+ib.x*9.); vec4 v=viewMatrix*vec4(p,1.); float an=.10*sin(time*2.+ib.x*7.); vec2 c=mat2(cos(an),-sin(an),sin(an),cos(an))*vQ*ia.w; v.xy+=c; vF=clamp(-v.z/70.,0.,1.); gl_Position=projectionMatrix*v; }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vQ; varying float vF,vS; uniform float kind,gain,time; void main(){ vec2 q=vQ*2.; float fl=.88+.18*vnoise(vec2(time*7.,vS*50.)); vec3 c=vec3(0.); float a=0.;
        if(kind<.5){ vec2 e=vec2(q.x/.52,(q.y-.12)/.44); float r=length(e); float m=smoothstep(1.,.94,r); float x=clamp(e.x/sqrt(max(1.-e.y*e.y,.02)),-1.,1.); float rib=abs(sin(asin(x)*5.)); float core=exp(-dot(e*vec2(1.1,.9),e)*1.5); c=mix(vec3(.42,.015,.010),vec3(1.5,.30,.06),core)*(.72+.35*rib)*fl; c+=vec3(1.6,.75,.22)*core*core*fl*.9; a=m; float cap=step(abs(q.x),.24)*step(abs(abs(q.y-.12)-.44),.035); c=mix(c,vec3(.95,.55,.12),cap); a=max(a,cap); float t=step(abs(q.x),.09*(1.-.4*step(0.,q.y)))*step(q.y,-.35)*step(-.86,q.y); float str=.7+.3*sin(q.x*140.); c=mix(c,vec3(.95,.18,.05)*str,t*(1.-m)); a=max(a,t); float ln=step(abs(q.x),.012)*step(.55,q.y); c=mix(c,vec3(.3,.1,.03),ln*(1.-m)); a=max(a,ln*.8); float gl=exp(-dot(q-vec2(0.,.1),q-vec2(0.,.1))*3.2)*.55; c=mix(vec3(1.,.28,.06),c,step(.01,a)); a=max(a,gl*(1.-a)*.55); }
        else { float w=mix(.30,.46,smoothstep(-.6,.5,q.y)); float top=smoothstep(.80,.70,q.y+q.x*q.x*.9); float m=smoothstep(w+.02,w-.02,abs(q.x))*step(-.62,q.y)*top; float core=exp(-pow(length((q-vec2(0.,-.55))*vec2(1.4,.8)),2.)*1.5); c=mix(vec3(.75,.20,.04),vec3(1.7,.95,.38),core)*fl; c*=.82+.18*step(.03,abs(abs(q.x)-w*.45)); c+=vec3(2.,1.4,.6)*exp(-length((q-vec2(0.,-.58))*vec2(5.,7.))*2.); a=m*.96; float gl=exp(-dot(q,q)*3.)*.5; c=mix(vec3(1.,.48,.14),c,step(.01,a)); a=max(a,gl*(1.-a)*.5); }
        c=mix(c,c*vec3(.75,.62,.70),vF*.6); if(a<.01)discard; gl_FragColor=vec4(c*gain,a); }` })); this.u = this.material.uniforms; this.frustumCulled = false;
  }
}
export function crowdTex(seed = 1, phones = true) { // 剪影：一排后脑勺、举起来的手、亮着屏的手机
  const c = document.createElement('canvas'); c.width = 2048; c.height = 512; const g = c.getContext('2d'), R = rng(seed); g.fillStyle = '#060409';
  for (let i = 0; i < 26; i++) { const x = i * 82 + R() * 34 - 20, y = 300 + R() * 90, r = 40 + R() * 16; g.beginPath(); g.ellipse(x, y, r * 0.86, r, 0, 0, 7); g.fill(); if (R() < 0.35) { g.beginPath(); g.arc(x + (R() - 0.5) * 20, y - r, r * 0.36, 0, 7); g.fill(); } if (R() < 0.25) { g.beginPath(); g.ellipse(x, y - r * 0.45, r * 1.12, r * 0.62, 0, Math.PI, 7); g.fill(); } g.beginPath(); g.moveTo(x - r * 1.9, 530); g.quadraticCurveTo(x - r * 1.5, y + r * 1.1, x, y + r * 0.9); g.quadraticCurveTo(x + r * 1.5, y + r * 1.1, x + r * 1.9, 530); g.fill();
    if (phones && R() < 0.42) { const hx = x + (R() - 0.5) * 70, hy = 130 + R() * 120, w = 30, h = 54, an = (R() - 0.5) * 0.35; g.save(); g.lineWidth = 24; g.lineCap = 'round'; g.strokeStyle = '#060409'; g.beginPath(); g.moveTo(x + 20, y + 60); g.quadraticCurveTo(hx + 30, (y + hy) / 2 + 40, hx, hy + 26); g.stroke(); g.translate(hx, hy); g.rotate(an); g.fillStyle = '#08060a'; g.fillRect(-w / 2 - 4, -h / 2 - 4, w + 8, h + 8); const gr = g.createRadialGradient(0, -8, 2, 0, 0, 32); gr.addColorStop(0, '#ffe2a0'); gr.addColorStop(0.35, '#e8812c'); gr.addColorStop(1, '#2a1a4a'); g.fillStyle = gr; g.fillRect(-w / 2, -h / 2, w, h); g.restore(); g.fillStyle = '#060409'; } }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; return t;
}
// 小怪骑着大鱼灯：鱼是贴片，身子从头到尾像水波一样摆；小怪坐在背上
export class FishRide {
  constructor(E, scene, h = 7.4) { this.g = new THREE.Group(); scene.add(this.g); this.f = new Spr(E.tex.fish, h, { seg: 70, uni: { hs: 0 }, post: 'c*=1.0+.12*sin(time*5.+vQ.x*9.); c+=c*c*.55;' }); this.f.u.wav.value.set(0.10, 6.2, 4.6); this.f.u.wdir.value = 1; this.f.renderOrder = 80; this.g.add(this.f); this.h = h; this.gl = glow(h * 2.5, [1, 0.36, 0.08], 0.30, true); this.gl.position.z = -1.2; this.gl.renderOrder = 70; this.g.add(this.gl); this.m = new Monster(); scene.add(this.m.group); }
  set(t, x, y, z, rot, sc = 1, o = {}) { this.g.position.set(x, y, z); this.g.rotation.set(0, o.ry || 0, rot); this.g.scale.setScalar(sc); this.f.u.time.value = t; const m = this.m, ms = 0.40 * sc * (this.h / 7.4), ox = -0.2 * sc, oy = 0.245 * this.h * sc; m.group.scale.setScalar(ms); m.group.position.set(x + ox * Math.cos(rot) - oy * Math.sin(rot), y + ox * Math.sin(rot) + oy * Math.cos(rot) + 0.10 * Math.sin(t * 4.6 + 0.5), z - 0.4); m.group.rotation.set(0, 0.62 + (o.ry || 0), rot); return m; }
}
const nightLight = (P) => ({ keyDir: [-0.35, 0.85, 0.45], keyCol: [0.85 + 1.4 * P, 0.62 + 0.9 * P, 0.42 + 0.42 * P], skyCol: [0.11 + 0.13 * P, 0.12 + 0.08 * P, 0.22 + 0.04 * P], gndCol: [0.55, 0.19, 0.05], rimDir: [0, 0.4, -1], rimCol: [1.7 + 2.2 * P, 0.95 + 1.2 * P, 0.40 + 0.5 * P], ptCol: [0.5, 0.36, 0.26], ptRange: 14 });

const FB = [0, 0.5, 1.0, 1.5, 2.0].map((t, i) => [t, [[5, 8, -14], [-9, 10, -15], [11, 11, -16], [-3, 12, -15], [6, 9, -13]][i], 1.3]);
export const ride = {
  name: 'ride', start: 32.5, end: 35.0, grade: { bloom: 0.62, th: 0.82, vig: 0.4, con: 1.06, sat: 1.1 },
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(36); this.layers = [{ scene: s, camera: this.camera }]; const R = rng(31);
    this.bg = new Plate(E.tex.night, { w: 96, h: 54.4 }); this.bg.position.set(0, 9, -44); this.bg.u.flick.value = 0.4; this.bg.renderOrder = -10; s.add(this.bg);
    const L = []; FB.forEach(([t, p, k], i) => L.push(...ironFlower(p, t, { k, seed: 211 + i * 5, n: 0.9 }))); this.sk = new Sparks(L, { g: -8.5, drag: 0.95, stretch: 0.085, hot: [2.3, 1.35, 0.50], cool: [1.4, 0.34, 0.05] }); this.sk.renderOrder = 5; s.add(this.sk);
    this.l0 = new Lanterns([...Array(34)].map(() => ({ p: [(R() - 0.5) * 70, 7 + R() * 11, -26 + R() * 12], s: 1.6 + R(), ph: R() })), { wrap: 70 }); this.l0.renderOrder = 3; s.add(this.l0);
    this.fr = new FishRide(E, s); this.l1 = new Lanterns([...Array(7)].map((_, i) => ({ p: [i * 11 + R() * 3, 9.6 + R() * 1.8, -7 + R() * 2], s: 3.6, ph: R() })), { wrap: 77 }); this.l1.renderOrder = 4; s.add(this.l1); // 中景的大灯笼：从鱼后面过。放在镜头前面会挡脸，放高了又只剩一截穗子
    this.cw = [0, 1, 2].map((i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(40, 10), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { map: { value: crowdTex(3 + i, true) }, rim: { value: 0 }, off: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; uniform sampler2D map; uniform float rim,off; void main(){ vec2 q=vec2(fract(u.x+off),u.y); vec2 dx=dFdx(u),dy=dFdy(u); vec4 s=textureGrad(map,q,dx,dy); float b=0.; for(int i=1;i<=6;i++) b+=textureGrad(map,q+vec2(.0004,.0026)*float(i),dx,dy).a; float r=max(s.a-b/6.,0.); vec3 c=pow(s.rgb,vec3(2.2))*.85; c+=mix(vec3(.55,.10,.02),vec3(1.,.50,.16),r)*r*r*rim*1.15; gl_FragColor=vec4(c,s.a); }' })); m.position.set(0, [-0.2, -1.3, -2.6][i], [-4, 1, 5][i]); m.renderOrder = [20, 100, 110][i]; s.add(m); return m; });
    this.near = new Sparks(FB.flatMap(([t], i) => burst({ n: 80, p: [i % 2 ? 5 : -5, 11, 6], t: t + 0.2, dt: 0.45, v0: 1, v1: 6, jit: 11, dir: [0, -0.4, 0.3], dirK: 0.7, life: 1.5, s: 0.10, seed: 190 + i })), { g: -8, drag: 0.8, stretch: 0.05, hot: [2.4, 1.5, 0.6] }); this.near.renderOrder = 130; s.add(this.near);
  },
  frame(lt, t, E) {
    let P = 0; FB.forEach(([ft]) => { P = Math.max(P, lt < ft ? 0 : Math.exp(-(lt - ft) * 3)); }); this.bg.u.time.value = t; this.bg.u.gain.value = 0.75 + 0.4 * P; this.bg.position.x = 9 - 7 * lt; this.sk.u.time.value = lt; this.sk.u.origin.value.x = -2.2 * lt; this.near.u.time.value = lt; const d = 15 * lt; this.l0.u.time.value = t; this.l0.u.off.value.x = -d * 0.45; this.l1.u.time.value = t; this.l1.u.off.value.x = -d * 0.9; this.cw.forEach((m, i) => { m.material.uniforms.off.value = (d * [0.5, 0.95, 1.35][i]) / 40; m.material.uniforms.rim.value = 0.22 + 0.5 * P; m.position.y = [-0.2, -1.3, -2.6][i] + 0.18 * Math.abs(Math.sin(t * TAU + i)); });
    this.camera.position.set(0, 4.2 + 0.5 * lt, 19.5 - 0.8 * lt); this.camera.lookAt(0, 5.0 + 0.7 * lt, 0); this.camera.rotation.z = -0.04 + 0.03 * lt;
    const x = track([[0, -17], [0.7, -1.5, (x) => easeOut(x, 2)], [2.5, 1.2, lin]], lt), y = track([[0, 1.6], [0.7, 3.7], [1.5, 4.7], [2.5, 6.0]], lt) + 0.35 * Math.sin(lt * 3.1); const rot = track([[0, 0.25], [0.7, 0.05], [2.5, 0.22]], lt) + 0.07 * Math.sin(lt * 3.1 + 0.8); const m = this.fr.set(t, x, y, 0, rot); const bl = Math.abs(lt - 1.35) < 0.05 ? 0.1 : 1.08;
    m.pose({ sq: 0.05 * Math.sin(t * 9.2), spread: [-0.75, -0.4, 0.4, 0.75], armL: -0.7 + 0.3 * Math.sin(t * 13), armR: -0.7 - 0.3 * Math.sin(t * 13), eye: bl, look: 0.4 * Math.sin(lt * 1.6), looky: 0.25, tuft: 0.1 * Math.sin(t * 8), tuftSq: 0.08 * Math.sin(t * 9) }); m.light(nightLight(P)); m.L.ptPos.value.set(x + 3, y + 5, 16); m.update();
  },
};

const SKYF = [[0.0, [-13, 6, -34], 1.25, 0], [0.5, [13, 9, -36], 1.35, 1], [1.0, [-5, 15, -38], 1.5, 2], [1.5, [17, 2, -34], 1.2, 0], [1.75, [-18, 11, -36], 1.3, 1], [2.0, [5, 14, -38], 1.6, 2], [2.25, [-10, 3, -34], 1.2, 0], [2.5, [12, 13, -36], 1.5, 1], [2.75, [-15, 14, -37], 1.5, 2], [3.0, [0, 11, -36], 2.0, 0]];
const HOT = [[2.2, 1.4, 0.55], [2.1, 0.55, 0.30], [1.9, 1.75, 1.2]], COOL = [[1.2, 0.35, 0.05], [1.0, 0.12, 0.05], [1.1, 0.6, 0.2]];
export const sky = {
  name: 'sky', start: 35.0, end: 38.5, grade: { bloom: 0.66, th: 0.82, vig: 0.36, con: 1.06, sat: 1.12 }, mb: (lt) => (lt > 3.36 ? 16 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(40); this.layers = [{ scene: s, camera: this.camera }]; const R = rng(77);
    this.bg = new Plate(E.tex.city, { w: 60 * 2.353, h: 60, alphaEdge: true, dw: false, post: 'alpha_=1.-smoothstep(.86,.985,vU.y);', head: 'float alpha_=1.;' }); this.bg.position.set(0, 2, -52); this.bg.u.flick.value = 0.35; this.bg.renderOrder = -10; s.add(this.bg);
    this.nt = new THREE.Mesh(new THREE.PlaneGeometry(260, 120), new THREE.ShaderMaterial({ depthWrite: false, uniforms: { g: { value: 1 } }, vertexShader: 'varying vec3 w; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; gl_Position=projectionMatrix*viewMatrix*q; }', fragmentShader: 'varying vec3 w; uniform float g; float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);} void main(){ vec3 c=mix(vec3(.0016,.0135,.052),vec3(.0008,.0040,.020),smoothstep(24.,60.,w.y)); vec2 p=w.xy*1.4; float s=h(floor(p)); vec2 f=fract(p)-.5; c+=vec3(.5,.55,.7)*step(.985,s)*smoothstep(.16,.03,length(f))*(.3+.7*fract(s*917.)); gl_FragColor=vec4(c*g,1.); }' })); this.nt.position.set(0, 20, -53); this.nt.renderOrder = -11; s.add(this.nt);
    this.bk = new Block(); this.layers.push(this.bk.layer);
    this.fw = [0, 1, 2].map((c) => { const L = []; SKYF.forEach(([t, p, k, cc], i) => { if (cc !== c) return; L.push(...burst({ n: 1100, p, t, dt: 0.02, v0: 15 * k, v1: 4 * k, pow: 1, life: 2.0, s: 0.20, seed: 400 + i })); L.push(...burst({ n: 500, p, t: t + 0.02, dt: 0.02, v0: 5 * k, v1: 8 * k, life: 1.5, s: 0.14, seed: 450 + i })); }); const m = new Sparks(L, { g: -4.2, drag: 1.35, stretch: 0.10, hot: HOT[c], cool: COOL[c], twk: 0.65 }); m.renderOrder = 5; s.add(m); return m; });
    this.fl = SKYF.map(([, p, k, c]) => { const g = glow(34 * k, HOT[c].map((x) => x * 0.45), 0, true); g.position.set(...p); g.renderOrder = 4; s.add(g); return g; });
    this.sl = new Lanterns([...Array(70)].map(() => ({ p: [(R() - 0.5) * 64, -22 + R() * 34, -30 + R() * 28], s: 1.3 + R() * 1.0, ph: R(), v: [0.25, 1.1 + R() * 0.8, 0] })), { kind: 1 }); this.sl.renderOrder = 8; s.add(this.sl); this.sn = new Lanterns([...Array(6)].map((_, i) => ({ p: [[-11, 10, -9, 12, -13, 8][i], -12 + i * 2.6, 4 + R() * 3], s: 3.6, ph: R(), v: [0.1, 3.0, 0] })), { kind: 1 }); this.sn.renderOrder = 120; s.add(this.sn);
    this.fr = new FishRide(E, s); this.gd = new Flakes(300, { box: [44, 26, 26], cen: [0, 5, 0], wind: [0.5, -2.2, 0.5], size: 0.105, c1: [1, 0.66, 0.20], c2: [1, 0.40, 0.12], kind: 2, spin: 3.4, near: 11, gain: 1.25 }); this.gd.renderOrder = 125; s.add(this.gd); this.tail = new Sparks([...Array(700)].map((_, i) => { const r = rng(i + 900); const t0 = (i / 700) * 3.4; const p = this.path(t0); return { p: [p[0] - 3 * Math.cos(p[2]) + (r() - 0.5) * 2, p[1] - 3 * Math.sin(p[2]) + (r() - 0.5) * 2, -0.5], v: [(r() - 0.5) * 3, (r() - 0.6) * 3, (r() - 0.5) * 2], t0, life: 0.7 + r() * 0.7, s: 0.09 }; }), { g: -3, drag: 1.4 }); this.tail.renderOrder = 60; s.add(this.tail);
  },
  path(lt) { // 绕一个大圈再冲到镜头前
    const a = track([[0, -2.5], [2.5, 3.2, (x) => easeInOut(x, 1.4)], [3.5, 3.9, lin]], lt), k = smooth(2.45, 3.2, lt); const x = lerp(8.5 * Math.cos(a), 0, k), y = lerp(3.7 + 3.0 * Math.sin(a), 4.2, k); const h = 0.05, a2 = track([[0, -2.5], [2.5, 3.2, (x) => easeInOut(x, 1.4)], [3.5, 3.9, lin]], lt + h); const dx = 8.5 * (Math.cos(a2) - Math.cos(a)), dy = 3.0 * (Math.sin(a2) - Math.sin(a)); let r = Math.atan2(dy, Math.max(0.15, Math.abs(dx))); return [x, y, clamp(r, -0.7, 0.7) * (1 - k), k, dx < 0 ? -1 : 1];
  },
  frame(lt, t, E) {
    this.bk.set(t); let P = 0; SKYF.forEach(([ft, , k], i) => { const a = lt < ft ? 0 : Math.exp(-(lt - ft) * 3.0); this.fl[i].u.g.value = a * 0.9; P = Math.max(P, a); }); this.fw.forEach((m) => (m.u.time.value = lt)); this.bg.u.time.value = t; this.bg.u.gain.value = 0.72 + 0.35 * P; this.nt.material.uniforms.g.value = this.bg.u.gain.value; this.sl.u.time.value = t - 35; this.sn.u.time.value = t - 35; this.gd.u.time.value = t; this.tail.u.time.value = lt;
    this.camera.position.set(2.2 * Math.sin(lt * 0.8 - 0.6), lerp(1.5, 5.5, smooth(0, 3, lt)), track([[0, 19], [2.4, 21], [3.5, 15.5, (x) => easeIn(x, 1.6)]], lt)); this.camera.lookAt(0, 4.6, 0); this.camera.rotation.z += 0.06 * Math.sin(lt * 1.3); this.bg.position.set(-6 + 3 * lt, 6 - 3.0 * lt, -52);
    const [x, y, r, k, dir] = this.path(lt); const fr = this.fr, m = fr.m; fr.g.scale.set(1, 1, 1);
    if (k < 0.02) { fr.set(t, x, y, 0, r * dir); fr.g.scale.x = dir; if (dir < 0) { const ox = 0.2, oy = 0.245 * 7.4, rr = r * dir; m.group.position.set(x + ox * Math.cos(rr) - oy * Math.sin(rr), y + ox * Math.sin(rr) + oy * Math.cos(rr), -0.4); m.group.rotation.y = -0.62; } m.pose({ sq: 0.05 * Math.sin(t * 9.2), spread: [-0.75, -0.4, 0.4, 0.75], armL: -0.75 + 0.35 * Math.sin(t * 13), armR: -0.75 - 0.35 * Math.sin(t * 13), eye: Math.abs(lt - 1.2) < 0.05 ? 0.1 : 1.08, tuft: 0.1 * Math.sin(t * 8), looky: 0.2 }); }
    else { // 收尾：面对镜头，把鱼抱在怀里（和年画、浮雕同一个姿势）
      const e = easeInOut(k, 2), sc = lerp(1, 0.47, e); fr.g.position.set(lerp(x, 0.1, e), lerp(y, 2.75, e), lerp(0, 2.4, e)); fr.g.rotation.set(0, 0, lerp(r, 0.10 + 0.04 * Math.sin(t * 5), e)); fr.g.scale.set(-sc, sc, 1); fr.f.u.time.value = t; m.group.scale.setScalar(lerp(0.40, 0.66, e)); m.group.position.set(lerp(x, 0, e), lerp(y + 1.8, 1.7, e), lerp(-0.4, 0.4, e)); m.group.rotation.set(0, lerp(-0.62, 0, e), 0); const jolly = Math.sin(t * TAU * 2); m.pose({ sq: 0.05 * jolly, armL: lerp(-0.6, 0.55, e), armR: lerp(-0.6, 0.55, e), armLf: 0.9 * e, armRf: 0.9 * e, eye: Math.abs(lt - 3.1) < 0.05 ? 0.1 : 1.12, eyeW: 1.05, lean: 0.05 * Math.sin(t * TAU), spread: [-0.2, 0, 0, 0.2] }); }
    m.light(nightLight(P)); m.L.ptPos.value.set(0, 7, 16); m.update();
  },
};
