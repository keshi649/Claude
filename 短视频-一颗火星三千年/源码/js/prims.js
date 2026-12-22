// 通用零件：底图、贴片、火花、飘落物、碎片、影子、光束。颜色都在线性空间里算。
import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { rng, clamp } from './util.js';

const U = (o) => { const u = {}; for (const k in o) u[k] = { value: o[k] }; return u; };
const V2 = (x, y) => new THREE.Vector2(x, y), V3 = (x, y, z) => new THREE.Vector3(x, y, z);
export const col = (r, g, b) => new THREE.Color(r, g, b);
export const persp = (fov = 34) => new THREE.PerspectiveCamera(fov, 16 / 9, 0.1, 2000);
export const viewH = (cam, dist) => 2 * dist * Math.tan((cam.fov * Math.PI) / 360); // 离镜头 dist 处画面有多高

// ---------- 底图：可以带深度图（推镜头时有真的前后错动）、点光重打光、灯火闪烁 ----------
export class Plate extends THREE.Mesh {
  constructor(tex, { w = 16, h = 9, depth = null, amt = 0, seg = 1, ...o } = {}) {
    const m = new THREE.ShaderMaterial({ transparent: !!o.alphaEdge, depthWrite: o.dw ?? true,
      uniforms: U({ map: tex, map2: o.map2 || tex, mix2: 0, depth: depth || tex, hasD: depth ? 1 : 0, amt, gain: 1, tint: col(1, 1, 1), sat: 1, alpha: 1, uvo: V2(0, 0), uvs: V2(1, 1), blur: 0, time: 0, flick: 0,
        relit: 0, amb: 1, lp: V3(0, 0, 1), lc: col(0, 0, 0), lr: 0.3, asp: w / h, tx: V2(1 / 1920, 1 / 1088), bump: 1.0, edge: 0, ...(o.uni || {}) }),
      vertexShader: `varying vec2 vU; uniform sampler2D depth; uniform float hasD,amt; uniform vec2 uvo,uvs; void main(){ vU=uvo+(uv-.5)*uvs+.5; vec3 p=position; if(hasD>.5){ p.z+=textureLod(depth,vU,0.).r*amt; } gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vU; uniform sampler2D map,map2,depth; uniform float mix2,gain,sat,alpha,blur,time,flick,relit,amb,lr,asp,bump,edge; uniform vec3 tint,lp,lc; uniform vec2 tx;
        ${o.head || ''}
        float hgt(vec2 u){ return luma(textureLod(map,u,1.).rgb); }
        void main(){ vec2 u=vU; ${o.pre || ''} vec3 s=blur>0.?textureLod(map,u,blur).rgb:texture2D(map,u).rgb; if(mix2>0.) s=mix(s,texture2D(map2,u).rgb,mix2); vec3 c=toLin(s);
          if(sat!=1.) c=mix(vec3(luma(c)),c,sat);
          if(flick>0.){ float b=smoothstep(.35,.9,luma(s)); float f=vnoise(vec2(time*9.,floor(u.x*9.)*7.+floor(u.y*5.)))*.7+vnoise(vec2(time*23.,3.+floor(u.x*9.)))*.3; c*=1.+(f-.45)*flick*b*2.; }
          if(relit>0.){ vec2 e=tx*1.5; float hx=hgt(u+vec2(e.x,0.))-hgt(u-vec2(e.x,0.)), hy=hgt(u+vec2(0.,e.y))-hgt(u-vec2(0.,e.y)); vec2 e2=tx*6.; hx+=.6*(hgt(u+vec2(e2.x,0.))-hgt(u-vec2(e2.x,0.))); hy+=.6*(hgt(u+vec2(0.,e2.y))-hgt(u-vec2(0.,e2.y)));
            vec3 N=normalize(vec3(-hx*bump,-hy*bump,.35)); vec3 L=vec3((lp.xy-u)*vec2(asp,1.),lp.z); float d=length(L); L/=d; float a=1./(1.+d*d/(lr*lr)); float df=max(dot(N,L),0.); vec3 H=normalize(L+vec3(0.,0.,1.)); float sp=pow(max(dot(N,H),0.),30.);
            c=c*(amb+lc*df*a*2.)+lc*sp*a*.35*(.2+luma(c)*3.); }
          ${o.post || ''}
          float A=alpha; ${(o.head || '').includes('alpha_') ? 'A*=alpha_;' : ''} if(edge>0.){ vec2 q=min(vU,1.-vU); A*=smoothstep(0.,edge,min(q.x,q.y)); }
          gl_FragColor=vec4(c*gain*tint,A); }` });
    super(new THREE.PlaneGeometry(w, h, seg, Math.max(1, Math.round((seg * h) / w))), m); this.u = m.uniforms; this.frustumCulled = false; this.size = [w, h];
  }
}

// ---------- 贴片：抠好的透明图；可以飘（旗子一样的波）、长出来、描一圈光 ----------
export class Spr extends THREE.Mesh {
  constructor(tex, h = 1, o = {}) {
    const a = o.aspect || (tex && tex.image ? tex.image.width / tex.image.height : 1), w = h * a;
    const g = new THREE.PlaneGeometry(w, h, o.seg || 24, o.segy || 8); if (o.pivot) g.translate(-o.pivot[0] * w, -o.pivot[1] * h, 0); // pivot：-0.5..0.5
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: o.add ? THREE.AdditiveBlending : THREE.NormalBlending,
      uniforms: U({ map: tex, gain: 1, tint: col(1, 1, 1), alpha: 1, sat: 1, blur: 0, time: 0, wav: V3(0, 0, 0), wdir: 1, grow: 1, growGlow: col(0, 0, 0), flat_: 0, flatCol: col(0, 0, 0), uvo: V2(0, 0), uvs: V2(1, 1), sz: V2(w, h), bendy: 0, ...(o.uni || {}) }),
      vertexShader: `varying vec2 vU,vQ; uniform float time,wdir,bendy; uniform vec3 wav; uniform vec2 uvo,uvs,sz; void main(){ vQ=uv; vU=uvo+uv*uvs; vec3 p=position;
        float k=wdir>0.?1.-uv.x:uv.x; k=k*k; p.y+=sin(uv.x*wav.y*wdir+time*wav.z)*wav.x*k*sz.y; p.x+=cos(uv.x*wav.y*wdir*.8+time*wav.z)*wav.x*k*sz.x*.12; p.y+=bendy*(uv.x-.5)*(uv.x-.5)*sz.y*4.;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vU,vQ; uniform sampler2D map; uniform float gain,alpha,sat,blur,grow,flat_,time; uniform vec3 tint,growGlow,flatCol; ${o.head || ''}
        void main(){ vec4 s=blur>0.?textureLod(map,vU,blur):texture2D(map,vU); vec3 c=toLin(s.rgb); float A=s.a; if(sat!=1.) c=mix(vec3(luma(c)),c,sat); c=mix(c,flatCol,flat_);
          if(grow<1.){ float e=grow*1.25-.12+ (vnoise(vQ*vec2(9.,3.))-.5)*.16; float d=e-vQ.y; A*=smoothstep(0.,.02,d); c+=growGlow*smoothstep(.10,0.,d); }
          c*=gain*tint; ${o.post || ''} if(A<.004) discard; gl_FragColor=vec4(c,A*alpha); }` });
    super(g, m); this.u = m.uniforms; this.frustumCulled = false; this.w = w; this.h = h;
  }
}

// ---------- 火花：抛物线 + 空气阻力，全在显卡里算，拖尾沿速度方向 ----------
export class Sparks extends THREE.Mesh {
  // list: [{p:[x,y,z], v:[…], t0, life, s(粗细), per(循环周期，0=只一次)}]
  constructor(list, o = {}) {
    const n = list.length, g = new THREE.InstancedBufferGeometry(); const q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    const p = new Float32Array(n * 3), v = new Float32Array(n * 3), a = new Float32Array(n * 4), sd = new Float32Array(n);
    list.forEach((e, i) => { p.set(e.p, i * 3); v.set(e.v, i * 3); a.set([e.t0, e.life, e.s, e.per || 0], i * 4); sd[i] = (i * 0.61803398875) % 1; });
    g.setAttribute('ip', new THREE.InstancedBufferAttribute(p, 3)); g.setAttribute('iv', new THREE.InstancedBufferAttribute(v, 3)); g.setAttribute('ia', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('is', new THREE.InstancedBufferAttribute(sd, 1)); g.instanceCount = n;
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: o.depthTest ?? true, blending: THREE.AdditiveBlending,
      uniforms: U({ time: 0, grav: V3(0, o.g ?? -9, 0), drag: o.drag ?? 1.2, stretch: o.stretch ?? 0.035, minLen: o.minLen ?? 1.0, hot: col(...(o.hot || [1.6, 1.1, 0.55])), cool: col(...(o.cool || [1.0, 0.25, 0.04])), gain: o.gain ?? 1, floor_: o.floor ?? -1e6, twk: o.twk ?? 0.5, turb: o.turb ?? 0, origin: V3(0, 0, 0) }),
      vertexShader: `${NOISE} attribute vec3 ip,iv; attribute vec4 ia; attribute float is; uniform float time,drag,stretch,minLen,floor_,turb; uniform vec3 grav,origin; varying vec2 vQ; varying float vK,vS; varying float vL;
        vec3 P(float a){ float e=(1.-exp(-drag*a))/drag; vec3 q=ip+origin+iv*e+grav*(a-e)/drag; if(turb>0.) q+=turb*a*vec3(sin(a*3.+is*40.),cos(a*2.3+is*70.),sin(a*2.7+is*90.)); if(q.y<floor_){ float d=floor_-q.y; q.y=floor_+min(d*.32,.5)*abs(cos(a*9.+is*9.)); } return q; }
        void main(){ float a=time-ia.x; vS=is; if(ia.w>0.) a=mod(a,ia.w); float k=a/ia.y; vK=k; vQ=uv-.5; 
          if(k<0.||k>=1.||(ia.w>0.&&time<ia.x)){ gl_Position=vec4(2.,2.,2.,1.); vL=1.; return; }
          vec4 A=viewMatrix*vec4(P(a),1.), B=viewMatrix*vec4(P(max(0.,a-stretch)),1.); vec3 d=A.xyz-B.xyz; float w=ia.z*mix(1.,.35,k); float L=length(d.xy); vec2 dir=L>1e-5?d.xy/L:vec2(0.,1.); vec2 nn=vec2(dir.y,-dir.x);
          float len=L+w*minLen; vL=len/w; vec3 c=mix(A.xyz,B.xyz,.5); c.xy+=dir*vQ.y*len+nn*vQ.x*w; gl_Position=projectionMatrix*vec4(c,1.); }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vQ; varying float vK,vS,vL; uniform vec3 hot,cool; uniform float gain,time,twk; void main(){ vec2 q=vQ; q.y=q.y*vL; float h=max(abs(q.y)-(vL-1.)*.5,0.); float d=length(vec2(q.x,h))*2.; float a=exp(-d*d*3.2)-.04; if(a<=0.)discard;
          float f=1.-smoothstep(.55,1.,vK); f*=1.-twk+twk*step(.35,fract(sin(vS*91.7+floor(time*24.)*1.7)*437.5)); vec3 c=mix(hot,cool,smoothstep(.1,.85,vK+vS*.15)); c+=hot*smoothstep(.5,.0,d)*.7*(1.-vK); gl_FragColor=vec4(c*a*f*gain,1.); }` });
    super(g, m); this.u = m.uniforms; this.frustumCulled = false;
  }
}
export function burst(o) { // 一次喷发：n 颗，从 p 出发，朝 dir 的一个锥里
  const R = rng(o.seed || 1), out = []; const dir = V3(...(o.dir || [0, 1, 0])).normalize();
  for (let i = 0; i < o.n; i++) {
    const u = R() * 2 - 1, a = R() * 6.283, s = Math.sqrt(1 - u * u); const r = V3(s * Math.cos(a), s * Math.sin(a), u); r.multiplyScalar(o.spread ?? 1).addScaledVector(dir, o.dirK ?? 0).normalize();
    const sp = (o.v0 ?? 2) + (o.v1 ?? 8) * Math.pow(R(), o.pow ?? 0.7); out.push({ p: [o.p[0] + (R() - 0.5) * (o.jit || 0), o.p[1] + (R() - 0.5) * (o.jit || 0), o.p[2] + (R() - 0.5) * (o.jit || 0)], v: [r.x * sp, r.y * sp, r.z * sp * (o.flat ?? 1)], t0: o.t + R() * (o.dt || 0.02), life: (o.life || 1) * (0.45 + 0.75 * R()), s: (o.s || 0.05) * (0.5 + R()), per: o.per || 0 });
  }
  return out;
}

// ---------- 飘着的东西：雪、花瓣、金箔、纸屑、灰尘、火星。装在一个跟着镜头的盒子里循环 ----------
export class Flakes extends THREE.Mesh {
  constructor(n, o = {}) {
    const R = rng(o.seed || 3), g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    const a = new Float32Array(n * 4), b = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) { a[i] = R(); b[i] = R(); }
    g.setAttribute('ia', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('ib', new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = n;
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: o.add ? THREE.AdditiveBlending : THREE.NormalBlending,
      uniforms: U({ time: 0, box: V3(...(o.box || [30, 18, 20])), cen: V3(...(o.cen || [0, 0, 0])), wind: V3(...(o.wind || [0.5, -1, 0])), size: o.size || 0.15, szv: o.szv ?? 0.6, spin: o.spin ?? 2, sway: o.sway ?? 0.5, c1: col(...(o.c1 || [1, 1, 1])), c2: col(...(o.c2 || o.c1 || [1, 1, 1])), gain: o.gain ?? 1, alpha: o.alpha ?? 1, kind: o.kind ?? 0, face: o.face ?? 0, near: o.near ?? 1.5, swirl: V3(0, 0, 0), streak: o.streak ?? 0 }),
      vertexShader: `${NOISE} attribute vec4 ia,ib; uniform float time,size,szv,spin,sway,face,near,streak; uniform vec3 box,cen,wind,swirl; varying vec2 vQ; varying vec4 vB; varying float vF,vLit;
        mat3 rot(vec3 a,float s){ float c=cos(s),k=1.-c; s=sin(s); return mat3(c+a.x*a.x*k,a.x*a.y*k+a.z*s,a.x*a.z*k-a.y*s,a.y*a.x*k-a.z*s,c+a.y*a.y*k,a.y*a.z*k+a.x*s,a.z*a.x*k+a.y*s,a.z*a.y*k-a.x*s,c+a.z*a.z*k); }
        void main(){ vQ=uv-.5; vB=ib; vec3 p=ia.xyz*box+wind*time*(.6+.8*ia.w)+sway*vec3(sin(time*(1.+ib.x)+ib.y*6.28),.35*sin(time*(1.7+ib.z)+ib.x*6.28),cos(time*(1.2+ib.y)+ib.z*6.28)); p=mod(p,box)-box*.5;
          if(swirl.z!=0.){ float r=length(p.xz); float an=swirl.x*time*(1.+2./(1.+r)); float c=cos(an),s=sin(an); p.xz=mat2(c,-s,s,c)*p.xz; }
          p+=cen; float s=size*(1.-szv+2.*szv*ib.w); vec3 ax=normalize(vec3(ib.x,ib.y,ib.z)*2.-1.+.001); mat3 M=rot(ax,time*spin*(.5+ib.w)+ia.w*20.); vec4 v; vec3 n=vec3(0.,0.,1.);
          if(face>.5){ v=viewMatrix*vec4(p,1.); vec2 sd=(viewMatrix*vec4(wind,0.)).xy*streak*(.6+.8*ia.w); float sl=length(sd); if(sl>.001){ vec2 e=sd/sl; v.xy+=e*vQ.x*(s+sl)+vec2(-e.y,e.x)*vQ.y*s; } else v.xy+=vQ*s; } else { n=M*vec3(0.,0.,1.); v=viewMatrix*vec4(p+M*vec3(vQ*s,0.),1.); } vLit=abs(n.y)*.5+abs(n.z)*.5; vF=smoothstep(.3,near,-v.z); gl_Position=projectionMatrix*v; }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vQ; varying vec4 vB; varying float vF,vLit; uniform vec3 c1,c2; uniform float gain,alpha,kind,time;
        void main(){ vec3 c=mix(c1,c2,vB.x); float a; vec2 q=vQ*2.; 
          if(kind<.5){ a=exp(-dot(q,q)*3.5)-.03; } // 软圆点：灰尘、雪、火星
          else if(kind<1.5){ float w=.62*sqrt(max(0.,1.-q.y*q.y))*(1.-.35*q.y); float d=abs(q.x)/max(w,.001); a=1.-smoothstep(.85,1.,d); a*=step(abs(q.y),.98); float notch=smoothstep(.10,.0,abs(q.x))*smoothstep(.75,.98,q.y); a*=1.-notch; c*=.72+.45*vLit; c*=1.-.25*smoothstep(-.2,-1.,q.y); c+=.06*smoothstep(.06,.0,abs(q.x)); } // 花瓣
          else if(kind<2.5){ vec2 z=abs(q)+.16*vec2(sin(q.y*5.+vB.x*20.),sin(q.x*4.+vB.y*20.)); a=smoothstep(.92,.78,max(z.x,z.y*(1.+.7*vB.z))); c*=.62+3.0*pow(vLit,5.)+.25*vLit*(1.+q.x*.5); } // 金箔、纸屑
          else { float an=atan(q.y,q.x), r=length(q); float k=abs(cos(an*3.)); a=smoothstep(.10,.03,abs(sin(an*3.))*r)*step(r,.95)+smoothstep(.09,.02,abs(r-.55-.1*k))*step(.6,k); a=clamp(a,0.,1.); } // 六角雪花
          a*=vF*alpha; if(a<.01)discard; gl_FragColor=vec4(c*gain,a); }` });
    super(g, m); this.u = m.uniforms; this.frustumCulled = false;
  }
}

// ---------- 把一块曲面打碎：在展开的平面上切泰森多边形，再贴回曲面，带厚度 ----------
// pos(u,v)→三维点；W、H：展开后的实际宽高；wrapU：左右相接（瓶身）
export function shatter({ pos, W, H, cells, seed = 1, thick = 0.1, wrapU = false, density = null, rings = 3, segLen = 0.5, jag = 0.12 }) {
  const R = rng(seed), S = [];
  for (let k = 0; k < cells; k++) { let x, y, c = 0; do { x = R(); y = R(); } while (density && R() > density(x, y) && c++ < 60); S.push([x * W, y * H, R(), R(), R(), R()]); }
  const all = []; S.forEach((s, i) => { all.push([s[0], s[1], i]); if (wrapU) { all.push([s[0] - W, s[1], i], [s[0] + W, s[1], i]); } });
  const clip = (poly, a, b, c) => { const o = []; for (let i = 0; i < poly.length; i++) { const p = poly[i], q = poly[(i + 1) % poly.length], dp = a * p[0] + b * p[1] - c, dq = a * q[0] + b * q[1] - c; if (dp <= 0) o.push(p); if (dp * dq < 0) { const t = dp / (dp - dq); o.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); } } return o; };
  const po = [], no = [], uv = [], ce = [], rn = [], sd = [];
  const P = (x, y) => pos(x / W, clamp(y / H)); const N = (x, y) => { const e = 0.01 * Math.max(W, H), a = P(x + e, y), b = P(x - e, y), c = P(x, Math.min(H, y + e)), d = P(x, Math.max(0, y - e)); return a.sub(b).cross(c.sub(d)).normalize(); };
  const nz = (x, y) => { const f = (a, b) => { const s = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return s - Math.floor(s) - 0.5; }; return [f(Math.round(x * 97) / 97, Math.round(y * 89) / 89) * jag, f(Math.round(y * 83) / 83, Math.round(x * 101) / 101) * jag]; };
  for (const s of S) {
    let poly = wrapU ? [[s[0] - W / 2, 0], [s[0] + W / 2, 0], [s[0] + W / 2, H], [s[0] - W / 2, H]] : [[0, 0], [W, 0], [W, H], [0, H]];
    for (const q of all) { const dx = q[0] - s[0], dy = q[1] - s[1]; if (dx * dx + dy * dy < 1e-9) continue; poly = clip(poly, dx, dy, dx * (s[0] + dx / 2) + dy * (s[1] + dy / 2)); if (poly.length < 3) break; }
    if (poly.length < 3) continue;
    const ed = []; for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(L / segLen)); for (let k = 0; k < n; k++) { const t = k / n, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, j = k ? nz(x, y) : [0, 0]; ed.push([x + j[0], y + j[1]]); } }
    let cx = 0, cy = 0; ed.forEach((e) => { cx += e[0]; cy += e[1]; }); cx /= ed.length; cy /= ed.length; const c3 = P(cx, cy); const r4 = [s[2], s[3], s[4], s[5]];
    const V = (x, y, side) => { const p = P(x, y), n = N(x, y); if (side) p.addScaledVector(n, -thick); return { p, n: side ? n.negate() : n, u: x / W, v: y / H }; };
    const put = (e, k, n) => { po.push(e.p.x, e.p.y, e.p.z); const m = n || e.n; no.push(m.x, m.y, m.z); uv.push(e.u, e.v); ce.push(c3.x, c3.y, c3.z); rn.push(...r4); sd.push(k); };
    for (let side = 0; side < 2; side++) for (let r = 0; r < rings; r++) for (let i = 0; i < ed.length; i++) { const a = ed[i], b = ed[(i + 1) % ed.length], k0 = r / rings, k1 = (r + 1) / rings, M = (e, k) => V(cx + (e[0] - cx) * k, cy + (e[1] - cy) * k, side); const A = M(a, k0), B = M(b, k0), C = M(b, k1), D = M(a, k1); const T = r ? [A, D, C, A, C, B] : [A, D, C]; (side ? T.reverse() : T).forEach((e) => put(e, side)); }
    for (let i = 0; i < ed.length; i++) { const a = ed[i], b = ed[(i + 1) % ed.length]; const A = V(a[0], a[1], 0), B = V(b[0], b[1], 0), C = V(b[0], b[1], 1), D = V(a[0], a[1], 1); const n = D.p.clone().sub(A.p).cross(B.p.clone().sub(A.p)).normalize(); [A, D, C, A, C, B].forEach((e) => put(e, 2, n)); }
  }
  const g = new THREE.BufferGeometry(); const S_ = (n, a, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); S_('position', po, 3); S_('normal', no, 3); S_('uv', uv, 2); S_('ce', ce, 3); S_('rn', rn, 4); S_('sd', sd, 1); return g;
}

// ---------- 影子、光束 ----------
export function shadow(w = 10, d = 4, a = 0.55) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: U({ a, c: col(0.02, 0.012, 0.01) }), vertexShader: 'varying vec2 u; void main(){u=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u; uniform float a; uniform vec3 c; void main(){ float d=length(u)*2.; gl_FragColor=vec4(c,a*pow(smoothstep(1.,.0,d),1.4)); }' }));
  m.rotation.x = -Math.PI / 2; m.scale.set(w, d, 1); m.u = m.material.uniforms; m.renderOrder = 1; return m;
}
export function beams(w, h, o = {}) { // 从一个角照下来的光柱，里面有灰尘的明暗
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: U({ time: 0, c: col(...(o.c || [1, 0.7, 0.35])), gain: o.gain ?? 0.3, src: V2(...(o.src || [0.85, 1.25])), n: o.n ?? 9, seed: o.seed ?? 0, asp: w / h }), vertexShader: 'varying vec2 u; void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `precision highp float; ${NOISE} varying vec2 u; uniform float time,gain,n,seed,asp; uniform vec3 c; uniform vec2 src; void main(){ vec2 d=(u-src)*vec2(asp,1.); float a=atan(d.x,-d.y), r=length(d); float s=pow(vnoise(vec2(a*n+seed,time*.12)),2.2)*1.6+.35*pow(vnoise(vec2(a*n*3.1+seed*3.,time*.2+9.)),2.); s*=.65+.5*fbm(u*vec2(4.,3.)+vec2(time*.05,-time*.03)); s*=smoothstep(2.2,.2,r)*smoothstep(1.2,.2,abs(a+${(o.aim ?? 0.35).toFixed(3)})); s*=smoothstep(0.,.14,u.y)*smoothstep(0.,.05,u.x)*smoothstep(1.,.95,u.x); gl_FragColor=vec4(c*s*gain,1.); }` }));
  m.u = m.material.uniforms; m.frustumCulled = false; m.renderOrder = 50; return m;
}
export function glow(size = 1, c = [1, 0.6, 0.2], g = 1, dt = false) { // dt：会不会被前面的东西挡住 // 一团软光
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: dt, blending: THREE.AdditiveBlending, uniforms: U({ c: col(...c), g, p: 3.2, core: 0 }), vertexShader: 'varying vec2 u; void main(){u=uv*2.-1.; vec4 v=modelViewMatrix*vec4(0.,0.,0.,1.); vec2 s=vec2(length(modelMatrix[0].xyz),length(modelMatrix[1].xyz)); v.xy+=position.xy*s; gl_Position=projectionMatrix*v;}', fragmentShader: 'varying vec2 u; uniform vec3 c; uniform float g,p,core; void main(){ float d=length(u); float a=pow(max(0.,1.-d),p); a+=core*smoothstep(.09,.02,d); gl_FragColor=vec4(c*a*g,1.); }' }));
  m.scale.setScalar(size); m.u = m.material.uniforms; m.frustumCulled = false; m.renderOrder = 60; return m;
}

export class Ribbon extends THREE.Mesh { // 跟着火星走的光尾：头粗尾细，头白尾红。set(path, t, 长多少秒)
  constructor(n = 48, o = {}) {
    const g = new THREE.BufferGeometry(), k = [], idx = []; for (let i = 0; i <= n; i++) { k.push(i, -1, 0, i, 1, 0); if (i < n) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
    g.setAttribute('position', new THREE.Float32BufferAttribute(k, 3)); g.setIndex(idx); const P = [...Array(n + 1)].map(() => new THREE.Vector3());
    super(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: U({ P, w: o.w ?? 0.1, g: o.g ?? 1, time: 0 }),
      vertexShader: `uniform vec3 P[${n + 1}]; uniform float w; varying vec2 v; vec4 V(int i){ return viewMatrix*vec4(P[i],1.); }
        void main(){ int i=int(position.x+.5); vec4 a=V(max(i-1,0)), b=V(min(i+1,${n})), c=V(i); vec2 d=b.xy/max(.05,-b.z)-a.xy/max(.05,-a.z); float l=length(d); d=l>1e-6?d/l:vec2(1.,0.); float s=position.x/float(${n}); v=vec2(position.y,s); c.xy+=vec2(-d.y,d.x)*position.y*w*(1.-.72*s); gl_Position=projectionMatrix*c; }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 v; uniform float g,time; void main(){ float x=abs(v.x), s=v.y; float hair=vnoise(vec2(v.x*4.5+3.,s*16.-time*26.)); float core=exp(-x*x*26.), wide=exp(-x*x*5.)*(1.-x*x); float f=pow(1.-s,1.7)*smoothstep(0.,.02,s); vec3 c=vec3(1.,.93,.72)*core*2.6*pow(1.-s,1.4)+mix(vec3(1.,.16,.02),vec3(1.,.62,.20),pow(1.-s,2.))*wide*(.35+1.2*hair*hair); gl_FragColor=vec4(c*f*g,1.); }` }));
    this.n = n; this.u = this.material.uniforms; this.frustumCulled = false; this.renderOrder = 59;
  }
  set(path, t, len, t0 = -1e9) { for (let i = 0; i <= this.n; i++) this.u.P.value[i].copy(path(Math.max(t0, t - (len * i) / this.n))); this.u.time.value = t; }
}
