// 小怪（12×8 像素原型）做成真三维：身子、两只手、四条腿、金羊角、一撮白毛、两只眼睛。
// 单位 = 原型里的一格；原点在脚底正中，脸朝 +z。
// 皮毛用“壳层法”：同一个形体往外长几十层，每层只留毛尖的截面。
// 还有几种不长毛的材质（陶、青铜、壁画、青花、瓷），可以按一个平面从一种“擦”成另一种。
import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { clamp, lerp, TAU } from './util.js';

// ---------- 几何 ----------
export function pillow(w, h, d, r, seg = 14, bulge = 0) { // 圆角、面略鼓的方块；uv 按“每格多少”给，毛的密度到处一样
  const g = new THREE.BoxGeometry(w, h, d, seg, seg, seg);
  const p = g.attributes.position, n = g.attributes.normal, uv = g.attributes.uv;
  const v = new THREE.Vector3(), c = new THREE.Vector3(), nn = new THREE.Vector3();
  const hx = w / 2 - r, hy = h / 2 - r, hz = d / 2 - r;
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i); nn.fromBufferAttribute(n, i);
    const ax = Math.abs(nn.x) > 0.5, ay = Math.abs(nn.y) > 0.5;
    const U = ax ? v.z : v.x, V = ay ? v.z : v.y;
    uv.setXY(i, U + (ax ? 31.7 * Math.sign(nn.x) : 0) + (ay ? 57.3 : 0), V + (ay ? 91.1 * Math.sign(nn.y) : 0) + (nn.z < -0.5 ? 43.9 : 0));
    c.set(clamp(v.x, -hx, hx), clamp(v.y, -hy, hy), clamp(v.z, -hz, hz));
    const dir = v.clone().sub(c); if (dir.lengthSq() < 1e-9) dir.copy(nn); dir.normalize();
    v.copy(c).addScaledVector(dir, r);
    if (bulge) {
      const kx = 1 - Math.pow(Math.abs(v.x) / (w / 2), 2), ky = 1 - Math.pow(Math.abs(v.y) / (h / 2), 2), kz = 1 - Math.pow(Math.abs(v.z) / (d / 2), 2);
      v.x += dir.x * bulge * ky * kz; v.y += dir.y * bulge * kx * kz; v.z += dir.z * bulge * kx * ky;
    }
    p.setXYZ(i, v.x, v.y, v.z);
  }
  // 法线：按位置合并后的顶点重算，保证棱角处连续
  const idx = g.index.array, acc = new Map(), key = (i) => `${Math.round(p.getX(i) * 1e3)},${Math.round(p.getY(i) * 1e3)},${Math.round(p.getZ(i) * 1e3)}`;
  const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3();
  for (let i = 0; i < idx.length; i += 3) {
    A.fromBufferAttribute(p, idx[i]); B.fromBufferAttribute(p, idx[i + 1]); C.fromBufferAttribute(p, idx[i + 2]);
    const f = B.clone().sub(A).cross(C.clone().sub(A));
    for (let k = 0; k < 3; k++) { const s = key(idx[i + k]); if (!acc.has(s)) acc.set(s, new THREE.Vector3()); acc.get(s).add(f); }
  }
  for (let i = 0; i < p.count; i++) { const f = acc.get(key(i)).clone().normalize(); n.setXYZ(i, f.x, f.y, f.z); }
  return g;
}
function hornGeo(side) { // 盘羊角：从头角长出来，往外、往下、再往里卷；一圈圈的棱
  const N = 150, M = 18, pos = [], nor = [], uv = [], idx = [];
  const P = (s) => {
    const a = lerp(2.95, -4.1, s), R = lerp(1.46, 0.42, Math.pow(s, 0.85));
    return new THREE.Vector3(side * (4.92 + Math.cos(a) * R), 7.35 + Math.sin(a) * R * 1.06, 0.15 + s * 0.95);
  };
  for (let i = 0; i <= N; i++) {
    const s = i / N, c = P(s), t = P(Math.min(1, s + 0.004)).sub(P(Math.max(0, s - 0.004))).normalize();
    const b = new THREE.Vector3(0, 0, 1).addScaledVector(t, -t.z).normalize(), u = b.clone().cross(t).normalize();
    const ring = Math.pow(0.5 + 0.5 * Math.cos(s * TAU * 17), 1.6);
    const r = lerp(0.62, 0.1, Math.pow(s, 1.25)) * (0.9 + 0.17 * ring) * (s > 0.97 ? Math.sqrt(Math.max(0, 1 - Math.pow((s - 0.97) / 0.03, 2))) + 0.02 : s < 0.05 ? Math.sqrt(Math.max(0, 1 - Math.pow(1 - s / 0.05, 2))) + 0.02 : 1);
    for (let j = 0; j <= M; j++) {
      const a = (j / M) * TAU, d = u.clone().multiplyScalar(Math.cos(a)).addScaledVector(b, Math.sin(a) * 1.08);
      pos.push(c.x + d.x * r, c.y + d.y * r, c.z + d.z * r); nor.push(d.x, d.y, d.z); uv.push(s, j / M);
    }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) {
    const a = i * (M + 1) + j, b = a + M + 1; idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  const o = (20 * (M + 1) + 3) * 3, q = g.attributes.normal.array; // 量一个点：算出来的法线朝里就整体翻面
  if (q[o] * nor[o] + q[o + 1] * nor[o + 1] + q[o + 2] * nor[o + 2] < 0) { for (let i = 0; i < idx.length; i += 3) { const t = idx[i]; idx[i] = idx[i + 1]; idx[i + 1] = t; } g.setIndex(idx); g.computeVertexNormals(); }
  return g;
}
function tuftGeo() { // 头顶一撮白毛：十来个小球拼成的云朵
  const B = [[0, 0.35, 0.25, 1.12], [-1.05, 0.12, 0.1, 0.92], [1.08, 0.1, 0.12, 0.9], [-1.95, -0.22, 0.15, 0.66], [1.95, -0.22, 0.1, 0.66], [-0.55, -0.05, 1.1, 0.8], [0.62, -0.08, 1.12, 0.78], [-0.5, 0.05, -0.95, 0.85], [0.6, 0.05, -0.9, 0.85], [-1.5, -0.25, 0.95, 0.6], [1.55, -0.25, 0.95, 0.6], [0.1, 0.95, 0.05, 0.62]];
  const gs = B.map(([x, y, z, r], k) => { const g = new THREE.SphereGeometry(r, 18, 14); const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * TAU * r + k * 9.1, u.getY(i) * Math.PI * r); g.translate(x, y, z); return g; });
  let n = 0, m = 0; gs.forEach((g) => { n += g.attributes.position.count; m += g.index.count; });
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2), idx = new Uint32Array(m); let a = 0, b = 0;
  gs.forEach((g) => { pos.set(g.attributes.position.array, a * 3); nor.set(g.attributes.normal.array, a * 3); uv.set(g.attributes.uv.array, a * 2); const I = g.index.array; for (let i = 0; i < I.length; i++) idx[b + i] = I[i] + a; a += g.attributes.position.count; b += I.length; });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(new THREE.BufferAttribute(idx, 1)); return g;
}
function shells(g, n) { // 同一个形体画 n 层
  const ig = new THREE.InstancedBufferGeometry(); ig.index = g.index; for (const k in g.attributes) ig.setAttribute(k, g.attributes[k]);
  const h = new Float32Array(n); for (let i = 0; i < n; i++) h[i] = i / (n - 1);
  ig.setAttribute('aH', new THREE.InstancedBufferAttribute(h, 1)); ig.instanceCount = n; return ig;
}

// ---------- 着色器 ----------
const LIGHT = /* glsl */ `
uniform vec3 keyDir,keyCol,skyCol,gndCol,rimCol,rimDir,ptPos,ptCol; uniform float ptRange;
uniform vec4 wipe; uniform float wipeOn,wipeSoft,wipeNoise; uniform vec3 wipeGlow; uniform float dim;
vec3 pointL(vec3 P,vec3 N,float wrap){vec3 d=ptPos-P;float r=length(d);return ptCol*max((dot(N,d/r)+wrap)/(1.+wrap),0.)/(1.+r*r/(ptRange*ptRange));}
`;
const FUR_V = /* glsl */ `
attribute float aH; uniform float furLen; uniform vec3 bend; uniform mat4 rigInv;
varying vec3 vN,vP,vR; varying vec2 vU; varying float vH;
void main(){ vH=aH; vU=uv; vec3 q=position+normal*furLen*aH;
  vec4 w=modelMatrix*vec4(q,1.); w.xyz+=bend*furLen*aH*aH*length(modelMatrix[1].xyz); vR=(rigInv*w).xyz;
  vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`;
const FUR_F = /* glsl */ `
precision highp float; ${NOISE} ${LIGHT}
uniform vec3 colRoot,colMid,colTip,blushCol; uniform float rootAO,dens,curl,blush,strandVar,isBody,eyeY;
varying vec3 vN,vP,vR; varying vec2 vU; varying float vH;
void main(){
  float wd=0.; if(wipeOn>0.){ wd=dot(vP,wipe.xyz)-wipe.w+(fbm3(vP*3.)-.5)*wipeNoise; if(wd>0.)discard; }
  vec2 u=vU; float cl=fbm(u*1.1+3.); vec2 dir=vec2(cos(cl*9.),sin(cl*9.))*.5+vec2(0.,-.55);
  u+=dir*vH*vH*.17; if(curl>0.){ float a=vH*5.+hash12(floor(u*dens*.35))*6.28; u+=curl*vec2(cos(a),sin(a))*vH*.09; }
  vec2 g=u*dens, id=floor(g), f=fract(g)-.5; vec2 j=(hash22(id)-.5)*.62; float rnd=hash12(id+7.7);
  float hmax=mix(.55,1.,rnd)*mix(.75,1.,smoothstep(.25,.75,vnoise(u*2.3+9.)));
  if(isBody>0.&&vR.z>1.5){ vec2 e=vec2(abs(vR.x)-2.35,vR.y-eyeY)/vec2(.62,.80); hmax*=mix(.12,1.,smoothstep(.85,1.5,length(e))); }
  float a=1.; if(vH>0.01){ float k=vH/hmax; if(k>1.)discard; float th=mix(.66,.13,pow(k,.85)); float d=length(f-j); float aa=fwidth(length(g))*.6+.02; a=1.-smoothstep(th-aa,th+aa,d); if(a<.08)discard; }
  vec3 N=normalize(vN), V=normalize(cameraPosition-vP);
  float ao=mix(rootAO,1.,pow(vH,.8));
  float under=mix(.62,1.,smoothstep(1.7,3.4,vR.y+ (1.-isBody)*.2));
  vec3 col=mix(colRoot,colMid,smoothstep(0.,.55,vH)); col=mix(col,colTip,smoothstep(.45,1.,vH)*.75);
  col*=1.+(rnd-.5)*strandVar; col*=mix(.86,1.1,smoothstep(.3,.7,vnoise(vU*.9)));
  if(blush>0.){ vec2 b=vec2(abs(vR.x)-3.05,vR.y-eyeY+1.25)/vec2(.78,.46); float m=exp(-dot(b,b))*step(0.,N.z+.2)*blush; col=mix(col,blushCol*(.6+.5*vH),m*.8); }
  float dl=pow(clamp(dot(N,keyDir)*.5+.5,0.,1.),1.7);
  vec3 li=mix(gndCol,skyCol,N.y*.5+.5)+keyCol*dl+pointL(vP,N,.35);
  vec3 T=normalize(N+vec3(0.,-.35,0.)); vec3 H=normalize(keyDir+V); float sp=pow(sqrt(max(0.,1.-pow(dot(T,H),2.))),26.)*.18*vH;
  float rim=pow(1.-clamp(dot(N,V),0.,1.),2.4)*(.35+.65*vH)*clamp(dot(N,rimDir)*.75+.45,0.,1.);
  vec3 c=col*li*ao*under+keyCol*sp*dl+rimCol*rim*(.10+col*1.1);
  if(wipeOn>0.) c+=wipeGlow*smoothstep(-wipeSoft,0.,wd);
  gl_FragColor=vec4(c*dim,a);
}`;
const SOL_V = /* glsl */ `
uniform float inflate; uniform mat4 rigInv; varying vec3 vN,vP,vR,vO,vON; varying vec2 vU;
void main(){ vU=uv; vO=position; vON=normal; vec4 w=modelMatrix*vec4(position,1.); vec3 n=normalize(mat3(modelMatrix)*normal);
  w.xyz+=n*inflate; vR=(rigInv*w).xyz; vP=w.xyz; vN=n; gl_Position=projectionMatrix*viewMatrix*w; }`;
// mode: 0 金角 1 眼睛 2 陶 3 青铜 4 壁画 5 青花 6 描边 7 发光
const SOL_F = /* glsl */ `
precision highp float; ${NOISE} ${LIGHT}
uniform int mode; uniform vec3 base,line; uniform float part,wipeKeep,look,looky,glow,crackAmt,open; uniform sampler2D tex; uniform float texOn; uniform vec2 screen;
varying vec3 vN,vP,vR,vO,vON; varying vec2 vU;
vec3 env(vec3 r){ float y=r.y; vec3 c=mix(gndCol,skyCol,smoothstep(-.6,.7,y))*1.2; float k=pow(max(dot(r,keyDir),0.),24.); c+=keyCol*k*3.2; c+=keyCol*.5*smoothstep(.2,.9,dot(r,keyDir)); c+=rimCol*.7*pow(max(dot(r,rimDir),0.),6.); c*=.65+.5*smoothstep(.0,.25,abs(y-.12)); return c; }
void main(){
  float wd=0.; if(wipeOn>0.){ wd=dot(vP,wipe.xyz)-wipe.w+(fbm3(vP*3.)-.5)*wipeNoise; if(mode!=1&&(wipeKeep>0.? wd<0. : wd>0.))discard; }
  vec3 N=normalize(vN), V=normalize(cameraPosition-vP), c; 
  if(mode==0){ float n=fbm3(vO*6.); N=normalize(N+(vec3(vnoise3(vO*22.),vnoise3(vO*22.+9.),vnoise3(vO*22.+5.))-.5)*.16); vec3 r=reflect(-V,N);
    float ring=.5+.5*cos(vU.x*6.2832*17.); vec3 b=base*mix(.55,1.05,ring)*mix(.85,1.1,n); float fr=pow(1.-max(dot(N,V),0.),4.);
    c=b*(env(r)*1.35+(mix(gndCol,skyCol,N.y*.5+.5)+keyCol*max(dot(N,keyDir),0.))*.55+pointL(vP,N,.3))+env(r)*fr*.35; }
  else if(mode==1){ vec3 r=reflect(-V,N); float fr=.05+.6*pow(1.-max(dot(N,V),0.),4.); c=vec3(.004,.003,.003)+env(r)*fr*.4;
    vec2 q=(vO.xy)/vec2(.46,.62); q-=vec2(look,looky)*.25;
    float up=smoothstep(.34,.28,length((q-vec2(-.22,.42))*vec2(1.1,.95))); float lo=smoothstep(.17,.12,length(q-vec2(.30,-.38)));
    float cr=smoothstep(.95,.5,length(q-vec2(.05,-.25)))*smoothstep(.45,.85,length(q-vec2(-.02,-.02)));
    if(vON.z>.35){ c+=(vec3(1.15)*up+vec3(.6)*lo)*smoothstep(.25,.6,open)+vec3(.16,.09,.05)*cr; }
    if(wipeOn>0.&&wd>0.){ float dl=max(dot(N,keyDir)*.6+.4,0.); c=vec3(.88,.80,.68)*(skyCol*.7+keyCol*dl*.62+.12)*mix(.55,1.,smoothstep(.05,.7,dot(N,V)))*(.92+.16*fbm3(vO*7.)); } }
  else if(mode==2){ float n=fbm3(vO*2.2), m=fbm3(vO*9.); N=normalize(N+(vec3(vnoise3(vO*14.),vnoise3(vO*14.+9.),vnoise3(vO*14.+5.))-.5)*.35);
    vec3 b=base*mix(.72,1.18,n)*mix(.85,1.1,m); b=mix(b,vec3(.42,.33,.25),smoothstep(.55,.8,n)*.4); 
    vec2 cu=abs(vON.z)>.6?vO.xy:(abs(vON.x)>.6?vO.zy:vO.xz); float e=voroEdge(cu*.62+n*.8); float ck=smoothstep(.035,.0,e)*crackAmt; b*=1.-.75*ck;
    float dust=smoothstep(.3,1.,vON.y)*.35; b=mix(b,vec3(.62,.50,.38),dust);
    float dl=max(dot(N,keyDir)*.75+.25,0.); c=b*(mix(gndCol,skyCol,N.y*.5+.5)*mix(.65,1.,smoothstep(1.5,3.5,vR.y))+keyCol*dl+pointL(vP,N,.3))+rimCol*pow(1.-max(dot(N,V),0.),3.)*.35; c+=glow*vec3(1.,.55,.15)*ck*6.; }
  else if(mode==3){ float n=fbm3(vO*1.6), m=fbm3(vO*8.); N=normalize(N+(vec3(vnoise3(vO*18.),vnoise3(vO*18.+9.),vnoise3(vO*18.+5.))-.5)*.4); vec3 r=reflect(-V,N);
    vec3 b=mix(vec3(.05,.16,.12),vec3(.16,.38,.29),smoothstep(.35,.7,n)); b=mix(b,vec3(.20,.13,.06),smoothstep(.6,.4,m)*.6);
    c=b*(mix(gndCol,skyCol,N.y*.5+.5)+keyCol*max(dot(N,keyDir),0.)+pointL(vP,N,.2))+env(r)*.12; }
  else if(mode==4){ vec3 b=base; float f=dot(N,V); float n=fbm(vP.xy*2.4), fl=fbm(vP.xy*9.+4.); 
    b*=mix(.80,1.06,smoothstep(.30,.62,f)); b=mix(b,b*1.25,smoothstep(.75,.98,f)*.35); b*=mix(.84,1.1,n);
    b=mix(b,vec3(.70,.55,.38),smoothstep(.66,.74,fl)*.75); c=b*dim*(.92+glow); gl_FragColor=vec4(c,1.); return; }
  else if(mode==5){ float f=dot(N,V); float n=fbm(vP.xy*5.); vec3 w=vec3(.86,.90,.95); vec3 co=mix(vec3(.02,.06,.36),vec3(.08,.2,.62),n);
    float wash=smoothstep(.85,.25,f+ (n-.5)*.5)*.85; float p=0.; if(part<.5){ vec2 q=vO.xy*vec2(.8,.8); float a=atan(q.y,q.x), r=length(q); p=smoothstep(.12,.0,abs(sin(r*3.4-a))-.06)*.0; }
    float ln=0.; if(part<.5){ vec2 q=(abs(vON.z)>.5?vO.xy:vO.zy)*vec2(.62,.74)+vec2(.5,.1); float rw=floor(q.y); q.x+=.5*mod(rw,2.); vec2 g=vec2(fract(q.x)-.5,fract(q.y)); float r1=length(g*vec2(1.,.95)); ln=max(smoothstep(.055,.02,abs(r1-.47)),smoothstep(.045,.015,abs(r1-.27))*.8)*step(r1,.52); ln*=smoothstep(.45,.75,f)*(.6+.6*n); }
    vec3 b=part<.5?mix(mix(vec3(.27,.45,.92),vec3(.13,.28,.80),n),vec3(.035,.09,.44),wash):(part<1.5?mix(w,co,wash):mix(w*.98,co*1.6,wash*.5)); b=mix(b,vec3(.03,.08,.42),ln*.75); c=b; gl_FragColor=vec4(c*dim,1.); return; }
  else if(mode==6){ c=line*mix(.5,.8,vnoise(vP.xy*7.)); { vec2 q=vO.xy/vec2(.46,.62); if(vON.z>.35) c=mix(c,vec3(.90,.80,.62),smoothstep(.27,.20,length(q-vec2(-.18,.36)))); } gl_FragColor=vec4(c*dim,1.); return; }
  else if(mode==8){ vec2 q=vO.xy/vec2(.46,.62); float pu=smoothstep(.70,.60,length(q-vec2(look*.30,looky*.25))); c=mix(vec3(.93,.95,.98),vec3(.012,.03,.20),pu); c=mix(c,vec3(1.),smoothstep(.24,.18,length(q-vec2(look*.30-.16,looky*.25+.26)))); if(vON.z<.35) c=vec3(.012,.03,.2); gl_FragColor=vec4(c*dim,1.); return; }
  else { c=base*glow; }
  if(wipeOn>0.) c+=wipeGlow*(1.-smoothstep(0.,wipeSoft,abs(wd)));
  gl_FragColor=vec4(c*dim,1.);
}`;

const PAL = {
  fur: { root: [0.40, 0.085, 0.022], mid: [0.74, 0.205, 0.058], tip: [0.96, 0.37, 0.13] },
  wool: { root: [0.60, 0.51, 0.41], mid: [0.82, 0.74, 0.63], tip: [0.96, 0.90, 0.80] },
  gold: [0.70, 0.37, 0.085],
};
const C3 = (a) => new THREE.Color(a[0], a[1], a[2]);

export class Monster {
  constructor({ n = 30, tuft = 18, furLen = 0.3 } = {}) {
    this.group = new THREE.Group(); // 位置、朝向、整体大小
    this.rig = new THREE.Group(); this.group.add(this.rig); // 压扁、拉长、倾斜
    this.L = { // 光照：所有材质共用
      keyDir: { value: new THREE.Vector3(0.45, 0.75, 0.6).normalize() }, keyCol: { value: new THREE.Color(1.5, 1.35, 1.15) },
      skyCol: { value: new THREE.Color(0.42, 0.45, 0.5) }, gndCol: { value: new THREE.Color(0.26, 0.2, 0.16) },
      rimDir: { value: new THREE.Vector3(-0.6, 0.4, -0.6).normalize() }, rimCol: { value: new THREE.Color(0.9, 0.75, 0.6) },
      ptPos: { value: new THREE.Vector3(0, 0, 100) }, ptCol: { value: new THREE.Color(0, 0, 0) }, ptRange: { value: 6 },
      wipe: { value: new THREE.Vector4(0, 1, 0, 0) }, wipeOn: { value: 0 }, wipeSoft: { value: 0.5 }, wipeNoise: { value: 0.8 }, wipeGlow: { value: new THREE.Color(0, 0, 0) },
      dim: { value: 1 }, rigInv: { value: new THREE.Matrix4() }, screen: { value: new THREE.Vector2(1920, 1080) },
    };
    this.eyeY = { value: 6.35 }; this.bend = { value: new THREE.Vector3(0, -0.35, 0) }; this.furLen = { value: furLen };
    const fur = (o) => new THREE.ShaderMaterial({ vertexShader: FUR_V, fragmentShader: FUR_F, alphaToCoverage: true, side: THREE.FrontSide,
      uniforms: { ...this.L, furLen: o.len || this.furLen, bend: this.bend, colRoot: { value: C3(o.p.root) }, colMid: { value: C3(o.p.mid) }, colTip: { value: C3(o.p.tip) }, blushCol: { value: new THREE.Color(1.0, 0.24, 0.26) }, dens: { value: o.dens }, curl: { value: o.curl || 0 }, blush: { value: o.blush || 0 }, strandVar: { value: o.sv ?? 0.26 }, rootAO: { value: o.ao ?? 0.42 }, isBody: { value: o.body ? 1 : 0 }, eyeY: this.eyeY } });
    const sol = (o) => new THREE.ShaderMaterial({ vertexShader: SOL_V, fragmentShader: SOL_F, side: o.side ?? THREE.FrontSide,
      uniforms: { ...this.L, mode: { value: o.mode }, base: { value: C3(o.base || [1, 1, 1]) }, line: { value: C3(o.line || [0.05, 0.02, 0.01]) }, part: { value: o.part || 0 }, inflate: { value: o.inflate || 0 }, wipeKeep: { value: o.keep || 0 }, look: { value: 0 }, looky: { value: 0 }, open: { value: 1 }, glow: { value: o.glow || 0 }, crackAmt: { value: o.crack ?? 1 }, tex: { value: null }, texOn: { value: 0 } } });
    this.sol = sol;
    const F = { body: fur({ p: PAL.fur, dens: 17, blush: 0.75, body: 1 }), limb: fur({ p: PAL.fur, dens: 17 }), wool: fur({ p: PAL.wool, dens: 14, curl: 0.7, sv: 0.06, ao: 0.66, len: { value: furLen * 0.75 } }) };
    this.furMats = F;
    // 形体
    const gb = pillow(8.3, 6.0, 5.0, 1.35, 16, 0.28), ga = pillow(2.7, 1.95, 1.95, 0.8, 8, 0.1), gl = pillow(1.42, 2.5, 1.7, 0.62, 8, 0.06), ge = pillow(0.92, 1.24, 0.5, 0.24, 8, 0.05), gt = tuftGeo();
    const horns = [hornGeo(-1), hornGeo(1)];
    this.parts = [];
    const add = (geo, parent, kind, o = {}) => { // 一个部件：毛、不长毛的替身、描边 三套网格，按材质切换显示
      const P = { kind, geo, holder: parent, furMesh: null, solid: null, line: null };
      if (kind === 'fur' || kind === 'wool') { P.furMesh = new THREE.Mesh(shells(geo, kind === 'wool' ? tuft : n), kind === 'wool' ? F.wool : (o.body ? F.body : F.limb)); P.furMesh.frustumCulled = false; parent.add(P.furMesh); }
      P.solid = new THREE.Mesh(geo, kind === 'eye' ? sol({ mode: 1 }) : kind === 'horn' ? sol({ mode: 0, base: PAL.gold }) : sol({ mode: 2, base: [0.33, 0.2, 0.125] }));
      P.solid.frustumCulled = false; P.solid.visible = kind === 'eye' || kind === 'horn'; parent.add(P.solid);
      P.line = new THREE.Mesh(geo, sol({ mode: 6, inflate: 0.1, side: THREE.BackSide })); P.line.frustumCulled = false; P.line.visible = false; parent.add(P.line);
      this.parts.push(P); return P;
    };
    const piv = (x, y, z, par = this.rig) => { const g = new THREE.Group(); g.position.set(x, y, z); par.add(g); return g; };
    this.body = piv(0, 5.05, 0); add(gb, this.body, 'fur', { body: 1 });
    this.arms = [-1, 1].map((s) => { const p = piv(s * 3.85, 5.0, 0.2); const h = piv(s * 1.0, 0, 0, p); add(ga, h, 'fur'); return p; });
    this.legs = [[-3.05, 0.95], [-1.05, -0.55], [1.05, 0.95], [3.05, -0.55]].map(([x, z]) => { const p = piv(x, 2.55, z); const h = piv(0, -1.2, 0, p); add(gl, h, 'fur'); return p; });
    this.eyes = [-1, 1].map((s) => { const p = piv(s * 2.35, 6.35, 2.78); add(ge, p, 'eye'); return p; });
    this.hornG = [0, 1].map((i) => { const p = piv(0, 0, 0); add(horns[i], p, 'horn'); return p; });
    this.tuft = piv(0, 8.15, 0.15); add(gt, this.tuft, 'wool');
    this.setMaterial('fur');
  }
  setMaterial(m, { wipeTo = null } = {}) { // m: fur / clay / bronze / mural / qinghua；wipeTo：同时画两种，由 wipe 平面分界
    if (this._m === m + wipeTo) return; this._m = m + wipeTo;
    const cfg = { clay: 2, bronze: 3, mural: 4, qinghua: 5 };
    const col = { clay: { fur: [0.36, 0.215, 0.13], wool: [0.43, 0.30, 0.2], horn: [0.34, 0.2, 0.12] }, bronze: { fur: [1, 1, 1], wool: [1, 1, 1], horn: [1, 1, 1] },
      mural: { fur: [0.66, 0.155, 0.045], wool: [0.86, 0.78, 0.62], horn: [0.86, 0.54, 0.10] }, qinghua: { fur: [1, 1, 1], wool: [1, 1, 1], horn: [1, 1, 1] } };
    const line = { mural: [0.10, 0.025, 0.012], qinghua: [0.012, 0.03, 0.2] };
    const show = (mm) => mm === m || mm === wipeTo;
    const flat = cfg[m] ? m : wipeTo && cfg[wipeTo] ? wipeTo : null;
    for (const p of this.parts) {
      const fx = show('fur');
      if (p.furMesh) p.furMesh.visible = fx;
      const u = p.solid.material.uniforms;
      if (p.kind === 'eye') { p.solid.visible = true; if (flat === 'mural' || flat === 'qinghua') { u.mode.value = flat === 'mural' ? 6 : 8; u.line.value.setRGB(...line[flat]); } else { u.mode.value = 1; } p.line.visible = false; continue; }
      if (p.kind === 'horn' && fx && !flat) { u.mode.value = 0; u.base.value.setRGB(...PAL.gold); u.wipeKeep.value = 0; p.solid.visible = true; p.line.visible = false; continue; }
      if (flat) { p.solid.visible = true; u.mode.value = cfg[flat]; u.base.value.setRGB(...col[flat][p.kind]); u.part.value = p.kind === 'fur' ? 0 : p.kind === 'horn' ? 1 : 2; u.wipeKeep.value = m === flat ? 0 : 1; }
      else p.solid.visible = false;
      // 从毛擦到别的材质时，角也要有金的那一半
      if (p.kind === 'horn' && fx && flat) { if (!p.gold) { p.gold = new THREE.Mesh(p.geo, this.sol({ mode: 0, base: PAL.gold })); p.gold.frustumCulled = false; p.holder.add(p.gold); } p.gold.visible = true; p.gold.material.uniforms.wipeKeep.value = m === 'fur' ? 0 : 1; } else if (p.gold) p.gold.visible = false;
      p.line.visible = !!line[flat]; if (line[flat]) { p.line.material.uniforms.line.value.setRGB(...line[flat]); p.line.material.uniforms.wipeKeep.value = u.wipeKeep.value; }
    }
  }
  each(fn) { this.parts.forEach((p) => { fn(p.solid.material.uniforms, p); fn(p.line.material.uniforms, p); }); }
  // 姿势：没给的都回到站立。长度单位是“格”
  pose(o = {}) {
    const q = Object.assign({ y: 0, sq: 0, lean: 0, pitch: 0, twist: 0, bodyY: 0, bodyPitch: 0, bodyRoll: 0, armL: 0.32, armR: 0.32, armLf: 0, armRf: 0, legs: [0, 0, 0, 0], lift: [0, 0, 0, 0], spread: [0, 0, 0, 0], eye: 1, eyeW: 1, look: 0, looky: 0, horn: 0, tuft: 0, tuftSq: 0 }, o);
    const s = Math.exp(q.sq); this.rig.scale.set(1 / Math.sqrt(s), s, 1 / Math.sqrt(s));
    this.rig.position.y = q.y; this.rig.rotation.set(q.pitch, q.twist, q.lean);
    this.body.position.y = 5.05 + q.bodyY; this.body.rotation.set(q.bodyPitch, 0, q.bodyRoll);
    const by = q.bodyY; this.eyeY.value = 6.35 + by;
    this.arms[0].position.y = 5.0 + by; this.arms[1].position.y = 5.0 + by;
    this.arms[0].rotation.set(0, q.armLf, q.armL); this.arms[1].rotation.set(0, -q.armRf, -q.armR); // 正数 = 手往下垂；armXf 正数 = 往前伸
    this.legs.forEach((l, i) => { l.rotation.set(q.legs[i], 0, q.spread[i]); l.position.y = 2.55 + q.lift[i] + by * 0.4; });
    this.eyes.forEach((e, i) => { e.position.y = 6.35 + by; const k = Array.isArray(q.eye) ? q.eye[i] : q.eye; e.scale.set(q.eyeW * (k < 0.3 ? 1.12 : 1), Math.max(0.09, k), 1); const u = this.parts.filter((p) => p.kind === 'eye')[i].solid.material.uniforms; u.look.value = q.look; u.looky.value = q.looky; u.open.value = k; });
    this.hornG.forEach((h, i) => { h.position.set(0, by, 0); h.rotation.z = (i ? -1 : 1) * q.horn; });
    this.tuft.position.y = 8.15 + by; this.tuft.rotation.z = q.tuft; this.tuft.scale.set(1 + q.tuftSq * 0.4, 1 - q.tuftSq, 1 + q.tuftSq * 0.4);
    return this;
  }
  update() { this.group.updateMatrixWorld(true); this.L.rigInv.value.copy(this.rig.matrixWorld).invert(); }
  light(o) { for (const k in o) { const u = this.L[k]; if (!u) continue; const v = o[k]; if (Array.isArray(v)) { u.value.isColor ? u.value.setRGB(...v) : u.value.set(...v); if (k === 'keyDir' || k === 'rimDir') u.value.normalize(); } else u.value = v; } return this; }
}

// ---------- 现成动作 ----------
export function runPose(ph, o = {}) { // ph：第几步（1 = 一个完整来回）；脸朝前跑
  const a = ph * TAU, amp = o.amp ?? 0.95;
  return { y: Math.abs(Math.sin(a)) * (o.hop ?? 0.75), sq: Math.sin(a * 2 + 0.6) * 0.055, pitch: 0.12 + Math.sin(a * 2) * 0.05, lean: Math.sin(a) * 0.05,
    legs: [0, 1, 2, 3].map((i) => Math.sin(a + (i % 2 ? Math.PI : 0) + (i > 1 ? 0.5 : 0)) * amp), lift: [0, 1, 2, 3].map((i) => Math.max(0, Math.cos(a + (i % 2 ? Math.PI : 0) + (i > 1 ? 0.5 : 0))) * 0.35),
    armL: 0.1 + Math.sin(a) * 0.5, armR: 0.1 - Math.sin(a) * 0.5, tuft: Math.sin(a + 0.8) * 0.06, tuftSq: Math.sin(a * 2 - 0.5) * 0.08, horn: Math.sin(a * 2) * 0.03, ...(o.add || {}) };
}
