// 商：① 大殿里的四羊方尊，火星飘进来  ② 浮雕特写，小怪抱着鱼睡着，火星落下、金光灌满沟槽、睁眼  ③ 炸开，小怪跳出来
import * as THREE from 'three';
import { Plate, Spr, Sparks, Flakes, Ribbon, burst, shatter, glow, beams, persp, viewH, col } from '../prims.js';
import { Monster } from '../monster.js';
import { NOISE } from '../glsl.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeInOut, backOut, hit, inv, track, rng, noise1, lin, spline } from '../util.js';

export const EYES = [[0.4271, 0.6277], [0.5745, 0.6213]]; // 浮雕上两只眼睛在图里的位置
export const LAND = [0.503, 0.765]; // 火星落在头顶那撮毛上
export const PLH = 9.07; // 底图 16 宽，对应的高

// 浮雕的发光：金水从落点往外流、眼睛睁开、裂纹。S2、S3、片尾共用
const GOLD_HEAD = `uniform sampler2D gold; uniform vec2 land; uniform float flood,floodK,eye,eyeG,crack,crackR,cool; uniform vec4 eyes;`;
const GOLD_POST = `
  { vec2 q=(u-land)*vec2(1.764,1.); float r=length(q)+ (fbm(u*7.)-.5)*.22; float g=texture2D(gold,u).r; float f=smoothstep(0.,.10,flood-r); float rim=smoothstep(.16,.0,abs(flood-r-.03));
    float pul=.75+.25*sin(r*22.-time*9.); vec3 gc=mix(vec3(1.,.30,.03),vec3(1.,.72,.26),g); c+=gc*g*(f*1.5*pul+rim*3.2)*floodK; c+=vec3(1.,.5,.12)*rim*.10*floodK;
    if(crack>0.){ float e=min(voroEdge(u*vec2(16.,9.)*.62+fbm(u*14.)*1.1),voroEdge(u*vec2(16.,9.)*1.5+fbm(u*24.)*.9+7.)*2.2); float w=crack*.085*smoothstep(.0,.25,crackR-length(q)); float k=smoothstep(w,w*.25,e)*step(.001,w); c+=vec3(1.,.62,.22)*k*6.*crack; }
    if(eye>0.){ for(int i=0;i<2;i++){ vec2 ec=i==0?eyes.xy:eyes.zw; vec2 z=(u-ec)*vec2(1.764,1.)/vec2(.036,.046*max(eye,.04)); vec2 d=abs(z)-.72; float b=length(max(d,0.))-.28; float m=smoothstep(.12,-.08,b); vec3 ink=vec3(.012,.008,.006); vec2 hz=(u-ec)*vec2(1.764,1.)/.036; float hl=smoothstep(.40,.30,length(hz-vec2(-.32,.42)))*step(.55,eye)+.55*smoothstep(.2,.12,length(hz-vec2(.34,-.55)))*step(.55,eye);
      vec3 ev=mix(ink+vec3(1.3)*hl, vec3(3.2,2.1,.9),eyeG); c=mix(c,ev,m); c+=vec3(1.,.6,.2)*exp(-max(b,0.)*3.2)*.55*eyeG*(1.-m); } } }`;
export function reliefPlate(E, o = {}) {
  return new Plate(E.tex.relief, { w: 16, h: PLH, depth: E.tex.relief_d, amt: o.amt ?? 0.9, seg: 200, head: GOLD_HEAD + (o.head || ''), post: GOLD_POST + (o.post || ''),
    uni: { gold: E.tex.gold, land: new THREE.Vector2(...LAND), flood: 0, floodK: 1, eye: 0, eyeG: 1, crack: 0, crackR: 2, cool: 0, eyes: new THREE.Vector4(...EYES[0], ...EYES[1]), ...(o.uni || {}) } });
}

// ---------------- ① 大殿 ----------------
export const PANEL = [0.505, 0.54]; // 正面那块方浮雕在图里的中心
export function hall(E, scene) { // 片头、片尾共用同一个布景
  const o = {}; o.pl = new Plate(E.tex.wide, { w: 16, h: PLH, depth: E.tex.wide_d, amt: 2.6, seg: 240 }); scene.add(o.pl); // 不用底图自带的 flick：它按 9×5 的格子各闪各的，光柱这种大块亮处会露出格子边
  o.be = beams(16, PLH, { c: [1, 0.74, 0.42], gain: 0.17, src: [0.86, 1.12], n: 10, aim: 0.62 }); o.be.position.z = 1.2; scene.add(o.be);
  o.dust = new Flakes(420, { box: [15, 9, 6], cen: [0, 0, 3], wind: [-0.18, -0.10, 0.12], size: 0.030, c1: [1, 0.80, 0.50], add: true, gain: 0.9, face: 1, near: 2 }); scene.add(o.dust);
  const R = rng(14), F = [[0.142, 0.325], [0.247, 0.318], [0.738, 0.318], [0.780, 0.375]]; const L = []; F.forEach(([x, y]) => { for (let i = 0; i < 26; i++) L.push({ p: [(x - 0.5) * 16, (y - 0.5) * PLH, 1.6], v: [(R() - 0.5) * 0.5, 0.5 + 0.9 * R(), 0.1], t0: -4 + R() * 3, life: 1.2 + R(), s: 0.022 + 0.02 * R(), per: 1.6 + 2 * R() }); }); o.emb = new Sparks(L, { g: 0.5, drag: 0.6, turb: 0.12, stretch: 0.02 }); scene.add(o.emb);
  o.fl = F.map(([x, y]) => { const g = glow(1.15, [1, 0.50, 0.16], 0.4); g.position.set((x - 0.5) * 16, (y - 0.5) * PLH + 0.14, 1.6); scene.add(g); return g; }); // 只有四盏灯的火苗在闪
  o.set = (t) => { o.pl.u.time.value = t; o.be.u.time.value = t; o.dust.u.time.value = t; o.emb.u.time.value = t; o.fl.forEach((g, i) => { g.u.g.value = 0.40 * (1 + 0.30 * noise1(t * 9, i + 3) + 0.18 * noise1(t * 23, i + 11)); }); }; return o;
}
const D34 = PLH / (2 * Math.tan((17 * Math.PI) / 180));
// 机位：k=0 全景（片头第一帧 = 片尾最后一帧），k=1 顶到浮雕上
export function hallCam(cam, k, sway = 0) { const px = (PANEL[0] - 0.5) * 16, py = (PANEL[1] - 0.5) * PLH; const z = D34 * Math.pow(0.16, k) * 0.97 + 1.2 * k; cam.position.set(px * k + 0.10 * sway, py * k + 0.02 * sway, z); cam.lookAt(px * k, py * k, 0); }
const LAMPS = [[0.247, 0.318, 0.72], [0.142, 0.325, 0.79], [0.738, 0.318, 1.36], [0.780, 0.375, 1.44]]; // 四盏灯的位置，和火星飞到的时刻
export const wide = {
  name: 'wide', start: 0, end: 2.0, grade: { bloom: 0.62, th: 0.82, vig: 0.42, con: 1.05, sat: 1.05 }, mb: (lt) => (lt > 1.5 ? 20 : lt < 0.55 ? 12 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(34); this.layers = [{ scene: s, camera: this.camera }]; this.h = hall(E, s);
    this.sp = glow(0.62, [1, 0.62, 0.22], 2.8); this.sp.u.core.value = 7; s.add(this.sp); const L = [], R = rng(8); this.rb = new Ribbon(48, { w: 0.115 }); s.add(this.rb);
    // 一路掉的火渣：离镜头近的画小一点，免得糊成一团
    for (let i = 0; i < 520; i++) { const t0 = 0.03 + (i / 520) * 1.95, p = this.path(t0), d = clamp((14.4 - p.z) / 7, 0.25, 1.5), q = this.path(t0 + 0.02); L.push({ p: [p.x + (R() - 0.5) * 0.10 * d, p.y + (R() - 0.5) * 0.10 * d, p.z], v: [(q.x - p.x) * 14 + (R() - 0.5) * 1.5 * d, (q.y - p.y) * 14 + (R() - 0.5) * 1.5 * d, (q.z - p.z) * 10 + (R() - 0.5) * 0.6], t0, life: 0.30 + R() * R() * 0.95, s: (0.016 + R() * 0.030) * d }); }
    // 飞过哪盏灯，哪盏灯的火苗就往上一蹿
    this.lamp = LAMPS.map(([x, y, at]) => { const g = glow(1.0, [1, 0.55, 0.18], 0); g.position.set((x - 0.5) * 16, (y - 0.5) * PLH + 0.25, 1.7); s.add(g); L.push(...burst({ n: 46, p: [(x - 0.5) * 16, (y - 0.5) * PLH, 1.7], t: at, dt: 0.12, v0: 0.8, v1: 3.4, dir: [0, 1, 0], dirK: 0.9, life: 0.75, s: 0.045, seed: Math.round(x * 100) })); return { g, at }; });
    this.sk = new Sparks(L, { g: -1.6, drag: 1.6 }); s.add(this.sk);
  },
  // 火星从镜头后面擦着镜头飞进来 → 掠过左边两盏灯 → 贴着地面 → 掠过右边两盏灯 → 从右上角一头扎向浮雕（下一镜从右上角接着飞）
  path(t) { const p = spline([[0, [1.30, 0.92, 12.95]], [0.15, [0.52, 0.34, 11.5]], [0.45, [-3.1, -0.55, 6.6]], [0.76, [-4.5, -1.75, 3.4]], [1.10, [0.0, -2.75, 3.3]], [1.42, [4.5, -1.35, 3.1]], [1.70, [4.8, 1.75, 3.0]], [2.05, [0.9, 0.95, 1.6]]], t); return new THREE.Vector3(...p); },
  frame(lt, t, E) {
    this.h.set(t); const k = 0.075 * smooth(0, 1.3, lt) + 0.70 * easeIn(inv(1.30, 2.0, lt), 2.4); hallCam(this.camera, k, Math.sin(lt * 1.2) * smooth(0, 0.6, lt));
    const p = this.path(lt), f = 1 + 0.25 * noise1(t * 21), on = smooth(0.0, 0.10, lt); this.sp.position.copy(p); this.sp.scale.setScalar(0.62 * f * lerp(1, 1.5, inv(11, 4, p.z))); this.sp.u.g.value = 2.8 * f * on; this.sk.u.time.value = lt; this.rb.set((x) => this.path(x), lt, 0.34, 0); this.rb.u.g.value = 1.25 * on; this.rb.u.w.value = lerp(0.085, 0.17, inv(11, 4, p.z));
    this.camera.rotation.z += -0.016 * (p.x / 5) * smooth(0.1, 0.5, lt); this.lamp.forEach(({ g, at }) => { const h = hit(lt, at, 3.2) * smooth(at - 0.02, at + 0.05, lt); g.u.g.value = 1.9 * h; g.scale.set(1.0 + 0.5 * h, 1.5 + 1.5 * h, 1); });
    const u = this.h.pl.u; u.relit.value = 1; u.bump.value = 0.55; u.amb.value = 1.0; u.lp.value.set(p.x / 16 + 0.5, p.y / PLH + 0.5, 0.12); u.lr.value = lerp(0.36, 0.20, inv(9, 4, p.z)); const g = 2.3 * f * on * lerp(0.35, 1, inv(11, 5, p.z)) * lerp(1, 0.40, smooth(1.35, 1.65, lt)); u.lc.value.setRGB(g, 0.6 * g, 0.24 * g);
  },
};

// ---------------- ② 浮雕特写 ----------------
export const relief = {
  name: 'relief', start: 2.0, end: 4.0, grade: { bloom: 0.75, th: 0.85, vig: 0.5, con: 1.06, sat: 1.06 },
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(34); this.layers = [{ scene: s, camera: this.camera }];
    this.pl = reliefPlate(E); s.add(this.pl); this.pl.u.relit.value = 1; this.pl.u.bump.value = 1.15;
    this.sp = glow(1.0, [1, 0.62, 0.22], 2.6); this.sp.u.core.value = 5; s.add(this.sp); this.rb = new Ribbon(48, { w: 0.24 }); s.add(this.rb);
    // 火星的尾巴 + 落下时溅起来的金星
    const path = (t) => this.path(t); const L = []; const R = rng(9);
    for (let i = 0; i < 90; i++) { const t0 = -0.35 + (i / 90) * 0.62, p = path(t0); L.push({ p: [p.x + (R() - 0.5) * 0.12, p.y + (R() - 0.5) * 0.12, p.z], v: [(R() - 0.5) * 1.2, (R() - 0.5) * 1.2 + 0.2, (R() - 0.5) * 0.6], t0, life: 0.35 + R() * 0.45, s: 0.035 + R() * 0.05 }); }
    const l = path(0.27); L.push(...burst({ n: 130, p: [l.x, l.y, l.z + 0.1], t: 0.27, v0: 1.5, v1: 7, dir: [0, 0.35, 1], dirK: 0.5, life: 0.9, s: 0.07, seed: 4 }));
    L.push(...burst({ n: 160, p: [0, 0.6, 1.0], t: 1.0, dt: 0.95, v0: 0.6, v1: 3.2, jit: 9, dir: [0, 0.3, 1], dirK: 1.2, life: 0.8, s: 0.05, seed: 5 }));
    this.sk = new Sparks(L, { g: -4, drag: 1.6 }); s.add(this.sk);
    this.dust = new Flakes(260, { box: [18, 11, 7], cen: [0, 0, 4.2], wind: [0.25, 0.12, 0.1], size: 0.05, c1: [1, 0.75, 0.4], c2: [0.5, 1, 0.75], add: true, gain: 0.5, face: 1, near: 3 }); s.add(this.dust);
  },
  path(t) { // t：相对本镜头；从右上角绕半圈落到头顶
    const k = clamp((t + 0.35) / 0.62), e = easeInOut(k, 1.6); const x = lerp(8.4, (LAND[0] - 0.5) * 16, e) + Math.sin(e * 5.2) * 1.5 * (1 - e), y = lerp(5.6, (LAND[1] - 0.5) * PLH, e) + Math.sin(e * 3.14) * -0.9; return new THREE.Vector3(x, y, lerp(3.4, 1.5, e));
  },
  frame(lt, t, E) {
    const u = this.pl.u, D = PLH / (2 * Math.tan((34 * Math.PI) / 360)); u.time.value = t; this.sk.u.time.value = lt; this.dust.u.time.value = t;
    // 镜头：从偏左下的近处滑到正面，最后往脸上顶
    const z = track([[0, D * 0.60], [0.9, D * 0.74, (x) => easeOut(x, 2)], [1.6, D * 0.70], [2.0, D * 0.60, (x) => easeIn(x, 2)]], lt); const cx = track([[0, -2.0], [0.9, -0.1, (x) => easeOut(x, 2)], [2, 0]], lt), cy = track([[0, 1.6], [0.9, 0.75, (x) => easeOut(x, 2)], [2, 0.7]], lt);
    this.camera.position.set(cx, cy, z); this.camera.lookAt(cx * 0.35, cy * 0.92, 0); this.camera.rotation.z += track([[0, -0.05], [1, 0, (x) => easeOut(x, 2)]], lt);
    const p = this.path(lt), landed = lt >= 0.27; this.sp.position.copy(p); const f = 1 + 0.25 * noise1(t * 23); this.sp.scale.setScalar(landed ? 1.2 + 4 * hit(lt, 0.27, 7) : 1.0 * f); this.sp.u.g.value = landed ? 3.2 * hit(lt, 0.27, 5) : 2.6 * f; this.sp.u.core.value = landed ? 0 : 6; this.rb.visible = lt < 0.5; this.rb.set((x) => this.path(Math.min(x, 0.27)), lt, 0.26, -0.35); this.rb.u.g.value = 1.5 * (1 - smooth(0.27, 0.48, lt));
    u.lp.value.set(p.x / 16 + 0.5, p.y / PLH + 0.5, landed ? 0.16 : 0.13); const amb = lerp(0.62, 0.95, smooth(0.2, 1.2, lt)); u.amb.value = amb; const lk = landed ? lerp(2.4, 1.1, smooth(0.27, 1.2, lt)) + 6 * hit(lt, 0.27, 6) : 4.2 * f; u.lc.value.setRGB(1.0 * lk, 0.62 * lk, 0.27 * lk); u.lr.value = landed ? 0.42 + 0.5 * smooth(0.27, 1.4, lt) : 0.30;
    u.flood.value = lt < 0.27 ? -0.3 : track([[0.27, 0.0], [0.7, 0.42, (x) => easeOut(x, 1.6)], [1.35, 1.35, (x) => easeInOut(x, 1.6)]], lt); u.floodK.value = 1 + 0.6 * smooth(1.35, 2, lt);
    // 眼睛：1.0 秒睁开一条缝 → 1.12 全开 → 眨一下 → 瞪大
    u.eye.value = track([[0.98, 0], [1.08, 0.35], [1.16, 0.35, lin], [1.26, 1.05], [1.42, 1, lin], [1.47, 0.05], [1.53, 1.15], [1.7, 1.0], [2.0, 1.2]], lt); u.eyeG.value = track([[0.98, 1], [1.45, 1, lin], [1.5, 0.0]], lt);
    u.crack.value = smooth(1.45, 2.0, lt); u.crackR.value = lerp(0.1, 1.5, easeIn(inv(1.45, 1.95, lt), 1.4));
  },
};

// ---------------- ③ 炸开 ----------------
const SH_V = `attribute vec3 ce; attribute vec4 rn; attribute float sd; uniform float k,kr,time; uniform vec3 src; varying vec2 vU; varying vec3 vN,vW; varying float vS,vR;
  mat3 rot(vec3 a,float s){ float c=cos(s),q=1.-c; s=sin(s); return mat3(c+a.x*a.x*q,a.x*a.y*q+a.z*s,a.x*a.z*q-a.y*s,a.y*a.x*q-a.z*s,c+a.y*a.y*q,a.y*a.z*q+a.x*s,a.z*a.x*q+a.y*s,a.z*a.y*q-a.x*s,c+a.z*a.z*q); }
  void main(){ vec3 d=ce-src; float r=length(d.xy); vec3 dir=normalize(vec3(d.xy*(.75+.5*rn.x)+normalize(d.xy+.01)*1.3,1.3+2.4*rn.y-r*.14)); float sp=(1.8+12.*rn.z*rn.z)*smoothstep(-2.,7.,9.-r); vec3 off=dir*sp*k+vec3(0.,-2.2*k*k,0.); off.z=min(off.z,4.2+2.*rn.w); mat3 M=rot(normalize(rn.xyz*2.-1.+.01),(rn.w*9.-4.5)*kr*(1.2-.05*r)); vec3 p=M*(position-ce)+ce+off; vN=normalize(mat3(modelMatrix)*(M*normal)); vec4 w=modelMatrix*vec4(p,1.); vW=w.xyz; vU=uv; vS=sd; vR=rn.x; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const boom = {
  name: 'boom', start: 4.0, end: 5.0, grade: { bloom: 0.8, th: 0.95, vig: 0.4, con: 1.05, sat: 1.08 },
  mb: (lt) => (lt < 0.3 || lt > 0.72 ? 12 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()), D = PLH / (2 * Math.tan((34 * Math.PI) / 360)); this.D = D; this.camera = persp(34); this.layers = [{ scene: s, camera: this.camera }];
    // 后面：大殿（虚的）+ 金光
    this.bg = new Plate(E.tex.wide_b || E.tex.wide || E.tex.relief, { w: 16 * 3.4, h: PLH * 3.4 }); this.bg.position.z = -22; s.add(this.bg);
    this.gl = glow(26, [1, 0.6, 0.22], 1.4, true); this.gl.position.set(0, 0.5, -10); s.add(this.gl); this.gl2 = glow(9, [1, 0.86, 0.6], 2.2, true); this.gl.renderOrder = this.gl2.renderOrder = -1; this.gl2.position.set(0, 0.5, -4); s.add(this.gl2);
    this.ray = new THREE.Mesh(new THREE.PlaneGeometry(60, 36), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 }, g: { value: 1 } }, vertexShader: 'varying vec2 p; void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `precision highp float; ${NOISE} varying vec2 p; uniform float time,g; void main(){ float r=length(p); vec2 d=p/max(r,.001); float n=vnoise3(vec3(d*3.2,time*.7))*vnoise3(vec3(d*9.,7.-time*1.1)); n=pow(n*2.1,2.2); gl_FragColor=vec4(vec3(1.,.60,.22)*n*exp(-r*.085)*smoothstep(.4,3.,r)*g,1.); }` })); this.ray.position.set(0, 0.5, -8); this.ray.renderOrder = -1; s.add(this.ray);
    const g = shatter({ pos: (u, v) => new THREE.Vector3((u - 0.5) * 16, (v - 0.5) * PLH, 0), W: 16, H: PLH, cells: 260, seed: 7, thick: 0.17, rings: 1, segLen: 0.32, jag: 0.10, density: (u, v) => 0.18 + Math.exp(-((u - 0.5) ** 2 * 9 + (v - 0.55) ** 2 * 9)) });
    this.sh = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { map: { value: E.tex.relief }, gold: { value: E.tex.gold }, k: { value: 0 }, kr: { value: 0 }, time: { value: 0 }, src: { value: new THREE.Vector3(0, 0.5, 0) }, hot: { value: 1 } }, vertexShader: SH_V,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vU; varying vec3 vN,vW; varying float vS,vR; uniform sampler2D map,gold; uniform float hot; void main(){ vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vW); if(dot(N,V)<0.)N=-N; vec3 back=normalize(vec3(0.,.5,-6.)-vW); float key=max(dot(N,normalize(vec3(.5,.7,.6))),0.); float rim=pow(1.-max(dot(N,V),0.),2.2); vec3 c;
        float n=fbm(vU*vec2(46.,26.)+vR*30.), n2=vnoise(vU*vec2(190.,108.));
        if(vS<.5){ c=toLin(texture2D(map,vU).rgb)*(1.1+1.7*key); float g=texture2D(gold,vU).r; c+=vec3(1.,.5,.12)*g*(.5+2.4*hot); } else { c=mix(vec3(.012,.050,.036),vec3(.075,.21,.15),smoothstep(.3,.7,n)); c=mix(c,vec3(.12,.055,.018),smoothstep(.55,.75,n2)*.7); c*=.30+1.5*key; if(vS>1.5){ c=mix(c,vec3(.16,.075,.02)*(.4+1.2*key),.65)*(.6+.8*n2); c+=vec3(1.,.40,.07)*hot*(1.2+2.*n); } }
        c+=vec3(1.,.62,.28)*max(dot(N,back),0.)*.12*(.4+n)+vec3(1.,.66,.30)*rim*.32*(.3+n); gl_FragColor=vec4(c,1.); }` })); this.sh.frustumCulled = false; s.add(this.sh);
    // 铜绿粉、金星
    this.pow = new Puffs([...Array(26)].map((_, i) => { const a = i * 2.4, R = rng(i + 40); return { p: [Math.cos(a) * 1.2, Math.sin(a) * 0.9 + 0.5, -1.5 + R() * 2.5], v: [Math.cos(a) * (3 + 6 * R()), Math.sin(a) * (2 + 4 * R()), (R() - 0.2) * 5], t0: 0.0 + R() * 0.05, life: 1.2 + R(), s0: 0.8, s1: 3.4 + 3 * R(), a: 0.42 }; }), { c1: [0.05, 0.085, 0.060], c2: [0.36, 0.33, 0.20], lit: [1, 0.66, 0.3] }); s.add(this.pow);
    this.sk = new Sparks([...burst({ n: 700, p: [0, 0.5, 0.2], t: 0, v0: 3, v1: 22, dir: [0, 0, 1], dirK: 0.7, life: 1.3, s: 0.085, seed: 21 }), ...burst({ n: 260, p: [0, 0.5, 0.2], t: 0.02, v0: 1, v1: 7, jit: 5, life: 1.6, s: 0.05, seed: 22 })], { g: -5, drag: 2.0, stretch: 0.03 }); s.add(this.sk);
    this.m = new Monster(); s.add(this.m.group); this.m.light({ keyDir: [0.4, 0.8, 0.7], keyCol: [1.25, 1.1, 0.95], skyCol: [0.36, 0.42, 0.42], gndCol: [0.34, 0.24, 0.14], rimDir: [0, 0.35, -1], rimCol: [2.6, 1.7, 0.8] });
  },
  frame(lt, t, E) {
    // 时间重映射：猛地一下 → 慢放 → 又加速冲镜头
    const k = track([[0, 0], [0.12, 0.34, (x) => easeOut(x, 2)], [0.62, 0.62, lin], [1.0, 1.35, (x) => easeIn(x, 1.7)]], lt);
    const u = this.sh.material.uniforms; u.k.value = k; u.kr.value = k * 1.15; u.hot.value = Math.exp(-lt * 4.5); this.pow.u.time.value = k * 1.1; this.sk.u.time.value = k * 1.15; this.bg.u.time.value = t;
    this.gl.u.g.value = 1.5 * (0.5 + 1.8 * Math.exp(-lt * 5)); this.gl2.u.g.value = 1.0 + 4 * Math.exp(-lt * 8);
    const D = this.D * 0.74; this.ray.material.uniforms.time.value = lt; this.ray.material.uniforms.g.value = 1.1 + 2.2 * Math.exp(-lt * 4); this.camera.position.set(0.25 * Math.sin(lt * 3), 0.7 + 0.1 * lt, D + 0.25 * lt); this.camera.lookAt(0, 0.6, 0); this.camera.rotation.z = 0.05 * Math.sin(lt * 4);
    const m = this.m, z = track([[0, -0.4], [0.12, 0.8, (x) => easeOut(x, 2)], [0.66, 2.1, lin], [1.0, D - 0.7, (x) => easeIn(x, 2.1)]], lt), sc = 0.44;
    m.group.scale.setScalar(sc); m.group.position.set(0.05, 0.75 - 5.0 * sc + 0.45 * Math.sin(Math.min(1, lt / 0.8) * Math.PI) + lerp(0, 0.35, inv(0.6, 1, lt)), z); m.group.rotation.set(-0.12 + 0.25 * lt, 0.55 * Math.sin(lt * 4.2) * (1 - lt), 0.18 * Math.sin(lt * 5 + 0.5));
    const o = easeOut(inv(0, 0.16, lt), 2); m.pose({ sq: 0.24 * Math.exp(-lt * 9) - 0.04, armL: lerp(0.2, -0.75 + 0.22 * Math.sin(lt * 24), o), armR: lerp(0.2, -0.75 - 0.22 * Math.sin(lt * 24), o), legs: [0.55, -0.6, -0.5, 0.6].map((a, i) => a * o + 0.35 * Math.sin(lt * 26 + i * 1.6)), spread: [-0.35, -0.12, 0.12, 0.35].map((a) => a * o), eye: track([[0, 0.25], [0.1, 1.15], [0.36, 1.1, lin], [0.41, 0.08], [0.47, 1.1]], lt), eyeW: 1.05, tuftSq: -0.18 * Math.exp(-lt * 6), horn: 0.08 * Math.sin(lt * 20) * Math.exp(-lt * 4) });
    m.L.ptPos.value.set(0, 0.6, z + 3.5); m.L.ptCol.value.setRGB(1.2 * u.hot.value, 0.8 * u.hot.value, 0.35 * u.hot.value); m.update();
  },
};
import { Puffs } from '../puffs.js';
