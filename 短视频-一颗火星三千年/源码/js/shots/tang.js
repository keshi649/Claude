// 唐：壁画里。① 一步一朵莲花  ② 跳上九色鹿，飞天、乐器、祥云从身边掠过  ③ 一头扎进石青颜料里
import * as THREE from 'three';
import { Plate, Spr, Sparks, Flakes, burst, glow, persp, viewH, shadow, col } from '../prims.js';
import { Monster, runPose } from '../monster.js';
import { NOISE } from '../glsl.js';
import { RUN, runRight } from './qin.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeInOut, backOut, hit, inv, track, rng, noise1, lin, pulse, TAU } from '../util.js';

// 九色鹿：一张贴片，前腿、后腿、脖子各绕自己的关节转
const DEER_V = `varying vec2 vU,vQ; uniform vec2 sz; uniform float ph; uniform vec2 uvo,uvs; vec2 rr(vec2 p,vec2 c,float a){ p-=c; float s=sin(a),k=cos(a); return c+vec2(k*p.x-s*p.y,s*p.x+k*p.y); }
  void main(){ vQ=uv; vU=uv; vec2 a=vec2(sz.x/sz.y,1.); vec2 p=uv*a; float low=smoothstep(.56,.30,uv.y);
    float f=low*smoothstep(.50,.66,uv.x), h=low*smoothstep(.44,.28,uv.x), n=smoothstep(.60,.80,uv.x)*smoothstep(.45,.70,uv.y);
    vec2 q=p; q=rr(q,vec2(.70,.52)*a,f*(-.50*sin(ph)-.12)); q=rr(q,vec2(.28,.50)*a,h*(.55*sin(ph+.5)+.10)); q=rr(q,vec2(.66,.52)*a,n*.10*sin(ph+1.2)); q.y+=.012*sin(ph*2.)*(1.-low); vec2 z=(q/a-.5)*sz; gl_Position=projectionMatrix*modelViewMatrix*vec4(z,0.,1.); }`;

const LOT = [...Array(9)].map((_, i) => 9.0 + i * 0.25); // 每四分之一秒落一步
export const mural = {
  name: 'mural', start: 9.0, end: 14.0, grade: { bloom: 0.42, th: 0.95, vig: 0.34, con: 1.04, sat: 1.08 }, mb: () => 1,
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(RUN.fov); this.layers = [{ scene: s, camera: this.camera }];
    // 墙：两幅壁画接在一起，中间用一条边饰隔开（石窟里就是这么分幅的）
    this.H = 26; this.W = this.H * 2.258; const W2 = this.H * 2.353, OV = 3.2, PW = this.W + W2 - OV; this.PW = PW; this.bg = new Plate(E.tex.mural, { w: PW, h: this.H, map2: E.tex.mural2.image.width > 1 ? E.tex.mural2 : E.tex.mural, head: 'uniform vec4 wl; vec2 pu;', pre: 'pu=u; u=vec2(min(pu.x*wl.x/wl.y,.9995),pu.y);',
      post: `{ float X=pu.x*wl.x, xs=wl.y-wl.w*.5; vec2 ub=vec2((X-(wl.y-wl.w))/wl.z,pu.y); vec3 B=toLin(texture2D(map2,vec2(max(ub.x,.0005),ub.y)).rgb); c=mix(c,B,step(xs,X)); float bx=(X-xs)/.95, ab=abs(bx); if(ab<1.35){ float y=pu.y*26./1.9; float n=fbm(vec2(X,pu.y*26.)*1.3), fl=fbm(vec2(X,pu.y*26.)*3.1+7.);
        vec3 b=vec3(.36,.075,.035); vec2 g=vec2(bx,(fract(y)-.5)*2.); float d=abs(g.x)*.92+abs(g.y); b=mix(b,vec3(.60,.46,.28),step(d,.94)); b=mix(b,vec3(.045,.12,.22),step(d,.84)); b=mix(b,vec3(.55,.40,.22),step(d,.50)); b=mix(b,vec3(.10,.24,.16),step(d,.42)); b=mix(b,vec3(.62,.44,.20),step(d,.16)); vec2 h=vec2(ab-1.,(fract(y+.5)-.5)*2.); float dh=abs(h.x)*.92+abs(h.y); b=mix(b,vec3(.60,.46,.28),step(dh,.62)); b=mix(b,vec3(.10,.24,.16),step(dh,.52));
        b=mix(b,vec3(.62,.48,.30),step(1.0,ab)); b=mix(b,vec3(.05,.03,.025),step(1.10,ab)*step(ab,1.17)); b*=.72+.5*n; b=mix(b,vec3(.50,.40,.28),smoothstep(.60,.68,fl)*.8); c=mix(c,b,step(ab,1.28)*(1.-smoothstep(.60,.72,fl)*.35)); } c*=mix(1.,.93,step(xs,X)); }`, uni: { wl: new THREE.Vector4(PW, this.W, W2, OV) } }); this.bg.renderOrder = -10; s.add(this.bg);
    // 贴片做旧：鲜绿压成石绿，落点灰
    const AGE = 'float gk=smoothstep(.015,.16,c.g-max(c.r,c.b)); c=mix(c,vec3(c.g*.22,c.g*.52,c.g*.40)+vec3(.012,.012,.008),gk*.9); { float n=fbm(vQ*vec2(7.,5.)*sz.y*.35), f=fbm(vQ*sz*1.9+3.); c*=.80+.36*n; c=mix(c,vec3(.56,.45,.31),smoothstep(.63,.70,f)*.55); c*=vec3(1.,.955,.87); }';
    const add = (tex, h, z, o = {}) => { const m = new Spr(tex, h, { post: AGE, head: 'uniform vec2 sz;', ...o }); m.position.z = z; m.renderOrder = Math.round(z * 10) + 200; s.add(m); return m; };
    const Q = [[0, 0.5], [0.5, 0.5], [0, 0], [0.5, 0]]; const quad = (tex, i, h, z) => add(tex, h, z, { aspect: 1, uni: { uvo: new THREE.Vector2(...Q[i % 4]), uvs: new THREE.Vector2(0.5, 0.5) } });
    const R = rng(12); this.cl = [...Array(16)].map((_, i) => { const z = i < 9 ? -7 + R() * 3 : 3.5 + R() * 4; const m = quad(E.tex.clouds, i, i < 9 ? 3.2 + R() * 2.4 : 3.6 + R() * 2.5, z); if (i >= 9) { m.u.blur.value = 2.2; m.u.gain.value = 0.85; } return { m, x: R() * 60, y: i < 9 ? 1 + R() * 9 : (R() < 0.5 ? -1.2 - R() * 1.2 : 8.6 + R() * 1.5), k: i < 9 ? 0.75 : 1.6, sp: 60, ph: R() * 6 }; });
    this.ap = [[E.tex.apsara1, 5.6, -4.5, 10, 6.6, 0.72], [E.tex.apsara2, 5.2, -5, 27, 7.0, 0.62], [E.tex.apsara1, 6.2, -3.5, 44, 5.2, 0.8], [E.tex.apsara2, 6.0, -3.0, 58, 7.2, 0.85]].map(([tx, h, z, x, y, k], i) => { const m = add(tx, h, z, { seg: 40 }); m.u.wav.value.set(0.10, 7, 3.4); m.u.wdir.value = i % 2 ? -1 : 1; return { m, x, y, k, ph: i * 1.7 }; });
    this.ins = [0, 1, 2, 3].map((i) => { const m = quad(E.tex.instr, i, 3.0, -1.5 - i * 0.4); return { m, x: 42 + i * 7.5, y: [8.2, 1.4, 8.8, 2.2][i], k: 0.95, ph: i * 2.1 }; });
    this.lo = LOT.map((lt, i) => { const m = add(E.tex.lotus, 2.5, 0.6, {}); m.renderOrder = 190; return m; }); this.rings = LOT.map(() => { const g = glow(3.4, [1, 0.72, 0.28], 0, true); g.renderOrder = 189; s.add(g); return g; });
    this.deer = add(E.tex.deer, 6.6, -0.25, { seg: 60, segy: 40, uni: { ph: 0 } }); this.deer.material.vertexShader = DEER_V; this.deer.material.needsUpdate = true; this.deer.renderOrder = 205;
    this.leaf = new Flakes(260, { box: [34, 16, 14], cen: [0, 4.5, 1], wind: [-7, -0.8, 0.2], size: 0.17, c1: [1.0, 0.66, 0.2], c2: [1.0, 0.8, 0.4], kind: 2, spin: 3, near: 3, gain: 0.8 }); this.leaf.renderOrder = 300; s.add(this.leaf);
    this.pet = new Flakes(120, { box: [34, 16, 14], cen: [0, 4.5, 1.5], wind: [-6, -1.4, 0.2], size: 0.34, c1: [0.95, 0.42, 0.45], c2: [0.96, 0.80, 0.72], kind: 1, spin: 2, near: 3 }); this.pet.renderOrder = 301; s.add(this.pet);
    this.sk = new Sparks(LOT.flatMap((lt, i) => burst({ n: 34, p: [0, 0, 0.8], t: lt - 9.0, v0: 1, v1: 5, dir: [0, 1, 0], dirK: 0.8, life: 0.55, s: 0.07, seed: 60 + i }).map((e) => ({ ...e, p: [RUN.x + 0.3, 0.15, 0.8] }))), { g: -6, drag: 1.5, hot: [1.5, 1.0, 0.4] }); this.sk.renderOrder = 302; s.add(this.sk);
    this.m = new Monster(); this.m.setMaterial('mural'); s.add(this.m.group);
  },
  dist(lt) { return 11 * lt + 5 * Math.max(0, lt - 2.0); },
  frame(lt, t, E) {
    const c = this.camera, d = this.dist(lt); // d：跑了多远
    const up = track([[0, 0], [2.0, 0], [3.0, 1.0, (x) => easeInOut(x, 2)], [4.2, 1.15], [5.0, 0.2, (x) => easeIn(x, 2)]], lt); c.position.set(0, RUN.camY + up * 1.2, RUN.dist + 1.6 * smooth(1.9, 2.8, lt) - 1.0 * smooth(4.2, 5, lt)); c.lookAt(0, RUN.camY - 0.25 + up * 1.1, 0); c.rotation.z = 0.03 * Math.sin(lt * 1.7) * smooth(2, 3, lt);
    this.bg.position.set(this.PW / 2 - this.W * 0.40 - d * 0.62, RUN.camY + 0.4 + up * 0.7, -12); this.bg.u.time.value = t;
    const wrap = (x, P) => ((x + P / 2) % P + P) % P - P / 2;
    this.cl.forEach((o) => { o.m.position.x = wrap(o.x - d * o.k, 60); o.m.position.y = o.y + 0.25 * Math.sin(t * 1.3 + o.ph) + up * (o.k > 1 ? -0.6 : 0.4); });
    this.ap.forEach((o) => { o.m.position.x = o.x - d * o.k; o.m.position.y = o.y + 0.5 * Math.sin(t * 1.6 + o.ph) + up; o.m.rotation.z = 0.08 * Math.sin(t * 1.9 + o.ph); o.m.u.time.value = t; });
    this.ins.forEach((o) => { o.m.position.x = o.x - d * o.k; o.m.position.y = o.y + 0.35 * Math.sin(t * 2.4 + o.ph) + up * 0.6; o.m.rotation.z = 0.22 * Math.sin(t * 6 + o.ph); });
    this.lo.forEach((l, i) => { const a = t - LOT[i], x = RUN.x + 0.55 - 11 * Math.max(0, a); l.visible = a > -0.02 && lt < 3.2; const k = backOut(inv(0, 0.26, a), 2.6); l.position.set(x, -0.35 + 0.1 * Math.sin(a * 9) * Math.exp(-a * 4), 0.6); l.scale.set(0.35 + 0.65 * k, k, 1); const g = this.rings[i]; g.position.set(x, 0.2, 0.5); g.u.g.value = 1.6 * hit(a, 0, 7); });
    this.leaf.u.time.value = t; this.pet.u.time.value = t; this.sk.u.time.value = lt;
    // 小怪：跑 → 11.0 起跳 → 骑到鹿背上（鹿画在它前面，挡住腿）
    const m = this.m, J = inv(1.85, 2.3, lt); const gal = (lt - 2) * 2 * TAU; const dy = 2.35 + 0.35 * Math.sin(gal) + up * 1.9 - 7.5 * easeIn(inv(4.35, 4.9, lt), 2.0) + 1.8 * pulse(lt, 3.75, 0.8), dx = lerp(-19, -0.6, easeOut(inv(1.35, 2.2, lt), 2)) + 0.8 * Math.sin(lt * 1.3) * smooth(2.3, 2.8, lt); const dr = 0.10 * Math.sin(gal + 0.7) + 0.16 * pulse(lt, 3.7, 0.7) - 0.55 * smooth(4.25, 4.75, lt);
    this.deer.position.set(dx, dy, 1.15); this.deer.rotation.z = dr; this.deer.u.ph.value = gal; this.deer.visible = lt > 1.3;
    if (J <= 0) runRight(m, t); else { const e = easeInOut(J, 1.6), sx = dx - 0.55 * Math.cos(dr) + 0.25 * Math.sin(dr), sy = dy - 0.55 * Math.sin(dr) - 0.28 * Math.cos(dr); m.group.scale.setScalar(lerp(RUN.scale, 0.40, e)); m.group.position.set(lerp(RUN.x, sx, e), lerp(0, sy, e) + 3.2 * Math.sin(Math.PI * J) * (1 - 0.3 * J), 0); m.group.rotation.set(0, lerp(1.02, 0.85, e), dr * e);
      const cheer = smooth(2.4, 2.7, lt); m.pose({ sq: J < 1 ? 0.12 * Math.sin(J * Math.PI) : -0.05 + 0.06 * Math.sin(gal + 1.0) - 0.2 * hit(lt, 2.3, 8), armL: lerp(-0.6, -0.75 + 0.35 * Math.sin(t * 13), cheer), armR: lerp(-0.6, 0.25, cheer), legs: [0.2, 0.2, 0.2, 0.2], spread: [-0.7, -0.35, 0.35, 0.7], eye: Math.abs(lt - 3.05) < 0.05 ? 0.1 : 1.08, look: 0.3, tuft: 0.10 * Math.sin(gal), tuftSq: 0.08 * Math.sin(gal + 1) }); }
    m.update();
  },
};
