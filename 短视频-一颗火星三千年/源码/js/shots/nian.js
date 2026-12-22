// 年画：四块木版一拍一色盖出来，画活了 → 火星落在头顶，把纸烧成青铜 → 闭眼 → 退回大殿，接回第一帧
import * as THREE from 'three';
import { Plate, Spr, Sparks, Flakes, burst, glow, beams, persp, viewH, shadow, col } from '../prims.js';
import { NOISE } from '../glsl.js';
import { reliefPlate, hall, hallCam, PLH, LAND, PANEL } from './shang.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeInOut, backOut, elastic, hit, inv, track, rng, noise1, lin, pulse, TAU } from '../util.js';

export const STAMP = [38.5, 39.0, 39.5, 40.0];
function label(a, b) { // 竖排两个字，中间让出把手
  const c = document.createElement('canvas'); c.width = 512; c.height = 1180; const g = c.getContext('2d'); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '430px Kai'; g.fillText(a, 256, 262); g.fillText(b, 256, 930); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; return t;
}
// 一块木版：从镜头这边拍下来，按住一瞬，再从一条边掀走。铰链轮流在上、左、右、上
export class Block {
  constructor() {
    this.scene = new THREE.Scene(); this.camera = persp(34); this.camera.position.set(0, 0, 14.8); const g = new THREE.BoxGeometry(17.4, 10.2, 0.8); this.u = { ink: { value: col(0.02, 0.015, 0.012) }, seed: { value: 0 }, dim: { value: 1 }, lab: { value: null } }; this.L = ['墨', '红', '黄', '绿'].map((x) => label(x, '版'));
    this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: 'varying vec3 n,o,w; void main(){ o=position; vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; n=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*q; }',
      fragmentShader: `precision highp float; ${NOISE} varying vec3 n,o,w; uniform vec3 ink; uniform float seed,dim; uniform sampler2D lab; void main(){ vec2 p=o.xy+seed*7.; float bd=floor((o.y+5.1)/2.55); float g=fbm(vec2(p.x*.35+bd*9.,p.y*4.+fbm(p*.5)*2.)), f=vnoise(vec2(p.x*3.,p.y*60.)); vec3 c=mix(vec3(.10,.038,.014),vec3(.36,.17,.070),g)*(.82+.3*f); float seam=smoothstep(.03,.0,abs(fract((o.y+5.1)/2.55)-.5)-.47); c*=.35+.65*smoothstep(.0,.04,min(fract((o.y+5.1)/2.55),1.-fract((o.y+5.1)/2.55)));
        if(o.z>.39){ vec2 h=abs(o.xy)-vec2(3.6,.42); float d=length(max(h,0.))+min(max(h.x,h.y),0.)-.16; c=mix(c,c*1.7+.02,smoothstep(.03,-.03,d)); c*=1.-.55*smoothstep(.45,.0,abs(d))*step(0.,d); float st=smoothstep(.60,.75,fbm(p*.7+3.)); c=mix(c,ink*.6,st*.75); vec2 lu=vec2(o.x/3.9+.5,o.y/8.99+.5); if(lu.x>0.&&lu.x<1.&&lu.y>0.&&lu.y<1.){ float a0=texture2D(lab,lu).r, a1=texture2D(lab,lu+vec2(-.010,.006)).r; float wear=smoothstep(.22,.46,fbm(p*2.6)+.25*f); c=mix(c,c*.32,a0*.8); c=mix(c,ink*1.15+.012,a0*wear*.95); c+=vec3(.30,.18,.09)*clamp(a0-a1,0.,1.)*.5; } } else if(o.z<-.39){ float r=abs(vnoise(p*2.2)-.5); c=mix(c*.6,ink,smoothstep(.16,.08,r)); }
        vec3 L=normalize(vec3(-.3,.6,.8)); float d=max(dot(normalize(n),L),0.); c*=.35+1.15*d; vec3 V=normalize(cameraPosition-w); c+=vec3(1.,.8,.55)*pow(max(dot(reflect(-V,normalize(n)),L),0.),24.)*.10; gl_FragColor=vec4(c*dim,1.); }` })); this.scene.add(this.m); this.layer = { scene: this.scene, camera: this.camera, clearDepth: true };
    this.INK = [[0.02, 0.015, 0.012], [0.62, 0.03, 0.02], [0.85, 0.52, 0.05], [0.10, 0.30, 0.22]];
  }
  set(t) {
    let i = -1; STAMP.forEach((T, k) => { if (t > T - 0.12 && t < T + 0.225) i = k; }); this.layer.off = i < 0; if (i < 0) return; const T = STAMP[i], m = this.m; this.u.seed.value = i; this.u.ink.value.setRGB(...this.INK[i]); this.u.lab.value = this.L[i];
    const dn = inv(T - 0.12, T, t), up = easeIn(inv(T + 0.035, T + 0.225, t), 1.4); m.matrixAutoUpdate = true; m.position.set(0, 0, 0.42); m.rotation.set(0, 0, 0);
    if (t < T) { const k = 1 - easeIn(dn, 1.6); m.position.set([0, -4, 4, 0][i] * k, [9, 3, 3, 9][i] * k, 0.42 + 9.5 * k); m.rotation.set([0.75, 0.2, 0.2, 0.75][i] * k, [0, -0.7, 0.7, 0][i] * k, [0.05, 0.12, -0.12, -0.05][i] * k); }
    else { const a = up * 1.75, H = 5.1, W = 8.7; if (i === 0 || i === 3) { m.rotation.x = -a; m.position.set(0, H - H * Math.cos(a) + 5 * up, 0.42 + H * Math.sin(a)); } else { const s = i === 1 ? -1 : 1; m.rotation.y = -s * a; m.position.set(s * (W - W * Math.cos(a)) + s * 6 * up, 0, 0.42 + W * Math.sin(a) * 0.62); } }
  }
}
// 图里两只眼睛的位置（年画），用来跟浮雕对齐。出图后量出来的
export const PMAP = { c: [0.4995, 0.6195], s: [0.953, 0.953], o: [0.5014, 0.628], eyes: [0.429, 0.6204, 0.570, 0.6186] };
const HEAD = `uniform sampler2D prt; uniform vec4 pm; uniform vec2 pc; uniform vec4 stg; uniform float burn,alive,wet,wink; uniform vec4 peye;`;
const POST = `
  { vec2 q0=(u-land)*vec2(1.764,1.); float r=length(q0)+(fbm(u*9.)-.5)*.16+(vnoise(u*vec2(60.,34.))-.5)*.02; float k=smoothstep(-.006,.006,r-burn); if(burn<-.2)k=1.;
    if(k>0.){ vec2 pu=(u-pc)*pm.zw+pm.xy; vec2 z=pu-pm.xy; float en=exp(-dot(z*vec2(1.7,1.4),z*vec2(1.7,1.4))*5.); pu.y-=alive*en*.012*sin(time*12.566)*smoothstep(-.45,.3,z.y); pu.x-=alive*en*.007*sin(time*6.283)*z.y*3.;
      vec3 P=toLin(texture2D(prt,pu).rgb); vec3 g=toGam(P); float mx=max(g.r,max(g.g,g.b)), mn=min(g.r,min(g.g,g.b)), ch=mx-mn; float hu=0.; if(ch>.001){ if(mx==g.r) hu=mod((g.g-g.b)/ch,6.); else if(mx==g.g) hu=2.+(g.b-g.r)/ch; else hu=4.+(g.r-g.g)/ch; } hu*=60.;
      float lineM=smoothstep(.46,.26,luma(g)); float pap=smoothstep(.62,.80,mn)*smoothstep(.34,.20,ch); float cm=(1.-lineM)*(1.-pap); float isR=cm*(smoothstep(24.,16.,hu)+smoothstep(330.,342.,hu)); float isY=cm*smoothstep(16.,24.,hu)*smoothstep(74.,64.,hu); float isG=clamp(cm-isR-isY,0.,1.);
      float fib=.93+.10*fbm(u*vec2(90.,50.))+.03*vnoise(u*vec2(700.,30.)); vec3 pp=vec3(.80,.69,.50)*fib; float gn=smoothstep(.18,.42,vnoise(u*vec2(330.,190.))*.6+fbm(u*30.)*.5); vec3 c2=pp;
      c2=mix(c2,P,isR*stg.y*mix(.8,1.,gn)); c2=mix(c2,P,isY*stg.z*mix(.8,1.,gn)); c2=mix(c2,P,isG*stg.w); c2=mix(c2,vec3(.028,.020,.018),lineM*stg.x*mix(.82,1.,gn)); { vec3 Pp=mix(P*vec3(.96,.93,.84),pp*1.04,pap); c2=mix(c2,Pp,stg.w*smoothstep(0.,1.,alive+.0001)*.9+stg.w*.1); }
      float nw=lineM*stg.x*step(stg.y,.01)+isR*stg.y*step(stg.z,.01)+isY*stg.z*step(stg.w,.01)+isG*stg.w; c2+=vec3(1.,.95,.85)*nw*wet*.22*(.5+fbm(u*20.));
      if(wink>0.){ for(int i=0;i<2;i++){ vec2 e=(pu-(i==0?peye.xy:peye.zw))*vec2(1.764,1.); float m=smoothstep(.040,.034,length(e*vec2(1.,.8)))*wink; vec3 sk=toLin(texture2D(prt,(i==0?peye.xy:peye.zw)+vec2(0.,.085)).rgb); c2=mix(c2,sk,m); c2=mix(c2,vec3(.03,.018,.014),smoothstep(.009,.004,abs(e.y+e.x*e.x*9.-.004))*step(abs(e.x),.034)*wink); } }
      c2*=.80+.34*smoothstep(1.1,.1,length((u-vec2(.42,.62))*vec2(1.5,1.))); float ch2=smoothstep(.16,.0,r-burn); if(burn>-.2){ c2=mix(c2,vec3(.045,.018,.008),ch2*ch2); c2+=vec3(1.6,.55,.10)*exp(-(r-burn)*42.)*1.5; } c=mix(c,c2,k); }
    if(burn>-.2) c+=vec3(1.8,.75,.18)*exp(-abs(r-burn)*55.)*1.4*(1.-k); }`;
const LOOKZ = PLH / (2 * Math.tan((17 * Math.PI) / 180));
export const print = {
  name: 'print', start: 38.5, end: 43.0, grade: { bloom: 0.5, th: 0.95, vig: 0.42, con: 1.04, sat: 1.06 }, mb: (lt) => (STAMP.some((T) => lt + 38.5 > T - 0.13 && lt + 38.5 < T + 0.26) ? 28 : lt > 4.1 ? 10 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(34); this.bk = new Block(); this.layers = [{ scene: s, camera: this.camera }, this.bk.layer];
    this.pl = reliefPlate(E, { amt: 0.0, head: HEAD, post: POST, uni: { prt: E.tex.print, pm: new THREE.Vector4(...PMAP.c, ...PMAP.s), pc: new THREE.Vector2(...PMAP.o), stg: new THREE.Vector4(0, 0, 0, 0), burn: -1, alive: 0, wet: 0, wink: 0, peye: new THREE.Vector4(...(PMAP.eyes || [0, 0, 0, 0])) } }); s.add(this.pl); this.pl.u.relit.value = 1;
    const L = []; STAMP.forEach((T, i) => { const c = [[-7.6, 0], [7.6, 0], [0, 4.2], [0, -4.2]]; c.forEach(([x, y], j) => L.push(...burst({ n: 60, p: [x, y, 0.4], t: T - 38.5, v0: 1, v1: 7, dir: [Math.sign(x), Math.sign(y), 1], dirK: 0.7, jit: 3, life: 0.6, s: 0.05, seed: 500 + i * 7 + j }))); }); this.sk = new Sparks(L, { g: -5, drag: 2, hot: [1.3, 0.9, 0.45], cool: [0.7, 0.25, 0.08] }); s.add(this.sk);
    this.sp = glow(0.7, [1, 0.62, 0.22], 2.6); this.sp.u.core.value = 6; s.add(this.sp); const M = [], R = rng(19); for (let i = 0; i < 130; i++) { const t0 = 2.3 + (i / 130) * 0.62, p = this.path(t0); M.push({ p: [p.x + (R() - 0.5) * 0.1, p.y + (R() - 0.5) * 0.1, p.z], v: [(R() - 0.3) * 1.2, (R() - 0.4) * 1.2, (R() - 0.5) * 0.6], t0, life: 0.35 + R() * 0.5, s: 0.03 + R() * 0.045 }); } const l = this.path(2.92); M.push(...burst({ n: 160, p: [l.x, l.y, l.z + 0.1], t: 2.92, v0: 1.5, v1: 8, dir: [0, 0.35, 1], dirK: 0.5, life: 0.9, s: 0.07, seed: 6 }));
    for (let i = 0; i < 520; i++) { const a = R() * TAU, rr = R(), t0 = 2.95 + rr * 0.95, rad = lerp(0.2, 9.5, rr); M.push({ p: [l.x + Math.cos(a) * rad, l.y + Math.sin(a) * rad, 0.3], v: [Math.cos(a) * 1.4, Math.sin(a) * 1.4 + 1.6, 1 + 2 * R()], t0, life: 0.5 + 0.7 * R(), s: 0.045 + 0.04 * R() }); }
    this.s2 = new Sparks(M, { g: 1.2, drag: 1.4, turb: 0.2 }); s.add(this.s2); this.dust = new Flakes(200, { box: [18, 11, 6], cen: [0, 0, 3.6], wind: [0.25, 0.12, 0.1], size: 0.045, c1: [1, 0.8, 0.5], add: true, gain: 0.4, face: 1, near: 3 }); s.add(this.dust);
  },
  path(lt) { const k = clamp((lt - 2.3) / 0.62), e = easeInOut(k, 1.6); return new THREE.Vector3(lerp(8.6, (LAND[0] - 0.5) * 16, e) + Math.sin(e * 5.2) * 1.4 * (1 - e), lerp(5.4, (LAND[1] - 0.5) * PLH, e) - 0.9 * Math.sin(e * 3.14), lerp(3.4, 1.2, e)); },
  frame(lt, t, E) {
    const u = this.pl.u, T = STAMP.map((x) => x - 38.5); this.bk.set(t); u.time.value = t; u.stg.value.set(...T.map((x) => (lt >= x ? 1 : 0))); const last = Math.max(...T.map((x) => (lt >= x ? x : -9))); u.wet.value = Math.exp(-(lt - last - 0.1) * 4); u.alive.value = smooth(1.62, 1.8, lt) * (1 - smooth(2.7, 2.95, lt)); u.wink.value = Math.max(pulse(lt, 2.02, 0.16), 0) > 0.3 ? 1 : 0;
    const H = Math.max(...T.map((x) => hit(lt, x, 9))); const z = track([[0, LOOKZ * 0.93], [2.3, LOOKZ * 0.96, lin], [3.3, LOOKZ * 0.80], [4.0, LOOKZ * 0.72], [4.5, LOOKZ * 1.02, (x) => easeIn(x, 2)]], lt); const wob = [0.012, -0.016, 0.014, 0][T.filter((x) => lt >= x).length - 1] || 0;
    this.camera.position.set(0.1 * Math.sin(lt * 1.3) * (1 - smooth(4, 4.5, lt)), lerp(0, 0.42, smooth(2.6, 3.4, lt)) * (1 - smooth(4.05, 4.5, lt)), z * (1 - 0.035 * H)); this.camera.lookAt(0, this.camera.position.y * 0.9, 0); this.camera.rotation.z = wob * smooth(0, 0.1, lt - last) * (1 - smooth(1.5, 2.2, lt));
    // 火星 → 烧 → 青铜
    const landed = lt >= 2.92, p = this.path(lt), f = 1 + 0.25 * noise1(t * 23); this.sp.visible = lt > 2.28; this.sp.position.copy(p); this.sp.scale.setScalar(landed ? 1.2 + 4 * hit(lt, 2.92, 7) : 1.0 * f); this.sp.u.g.value = landed ? 3.0 * hit(lt, 2.92, 5) : 2.6 * f; this.sp.u.core.value = landed ? 0 : 6; this.sk.u.time.value = lt; this.s2.u.time.value = lt; this.dust.u.time.value = t;
    u.burn.value = lt < 2.92 ? -1 : lerp(0, 1.55, easeInOut(inv(2.92, 3.9, lt), 1.5)); u.amt.value = 0.9 * smooth(3.0, 3.8, lt); u.bump.value = lerp(0.12, 1.15, smooth(2.95, 3.5, lt)); u.amb.value = lerp(1.0, 0.82, smooth(2.9, 3.6, lt));
    u.lp.value.set(p.x / 16 + 0.5, p.y / PLH + 0.5, 0.15); const lk = lt < 2.3 ? 0 : landed ? lerp(2.2, 0.55, smooth(2.92, 4.2, lt)) + 5 * hit(lt, 2.92, 6) : 2.6 * f; u.lc.value.setRGB(lk, 0.62 * lk, 0.27 * lk); u.lr.value = landed ? 0.7 : 0.3;
    u.flood.value = lt < 2.92 ? -0.4 : lerp(0.0, 1.7, easeInOut(inv(2.92, 3.9, lt), 1.5)); u.floodK.value = 1.5 * (1 - smooth(3.5, 4.35, lt));
    u.eye.value = track([[2.9, 1.05], [3.55, 1.05, lin], [3.75, 0.45], [3.9, 0.55], [4.15, 0.0]], lt); u.eyeG.value = 0;
  },
};
export const home = { // 退回大殿。时间取 t-45.5，最后一帧和片头第一帧一模一样
  name: 'home', start: 43.0, end: 45.5, grade: { bloom: 0.62, th: 0.82, vig: 0.42, con: 1.05, sat: 1.05 }, mb: (lt) => (lt < 0.5 ? 12 : lt < 1.1 ? 4 : 1),
  init(E) { const s = (this.scene = new THREE.Scene()); this.camera = persp(34); this.layers = [{ scene: s, camera: this.camera }]; this.h = hall(E, s); this.em = glow(3.0, [1, 0.6, 0.2], 0); this.em.position.set((PANEL[0] - 0.5) * 16, (PANEL[1] - 0.5) * PLH, 1.8); s.add(this.em); },
  frame(lt, t, E) { const q = t - 45.5; this.h.set(q); const k = lerp(0.64, 0, easeOut(inv(-0.12, 2.2, lt), 2.6)); hallCam(this.camera, k, 0); const u = this.h.pl.u; u.relit.value = 1; u.bump.value = 0.55; u.amb.value = 1.0; const g = 1.2 * Math.exp(-lt * 2.2); u.lp.value.set(PANEL[0], PANEL[1], 0.12); u.lr.value = 0.13; u.lc.value.setRGB(g, 0.6 * g, 0.24 * g); this.em.u.g.value = 0.35 * Math.exp(-lt * 3); },
};
