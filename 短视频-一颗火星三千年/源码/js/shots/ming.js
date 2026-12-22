// 明：浪花缩成瓶子上的画 → 青花小怪被青花龙追着绕瓶子跑 → 瓶子转晕了，晃、倒、摔碎
import * as THREE from 'three';
import { Plate, Spr, Sparks, Flakes, burst, glow, beams, persp, viewH, shadow, shatter, col } from '../prims.js';
import { Puffs } from '../puffs.js';
import { Monster, runPose } from '../monster.js';
import { NOISE } from '../glsl.js';
import { decoTexture, plumBranch } from '../qinghua.js';
import { Desk, orange } from './desk.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeInOut, backOut, hit, inv, track, rng, noise1, lin, pulse, TAU } from '../util.js';

const VH = 9.6; // 瓶高
let DECO = null; const deco = (E) => (DECO ||= decoTexture(E.tex.pat.image)); // 两个镜头共用一张
const PROF = [[0, 1.32], [0.03, 1.42], [0.12, 1.5], [0.28, 1.86], [0.46, 2.45], [0.63, 3.02], [0.76, 3.22], [0.855, 2.92], [0.915, 2.0], [0.94, 1.16], [0.965, 0.98], [0.985, 1.2], [1.0, 1.27]];
const CUR = new THREE.CatmullRomCurve3(PROF.map(([h, r]) => new THREE.Vector3(r, h * VH, 0)), false, 'centripetal');
const LUT = CUR.getSpacedPoints(200); // 按弧长均匀，贴图不拉伸
const prof = (v) => { const x = clamp(v) * 200, i = Math.min(199, Math.floor(x)), f = x - i; return [lerp(LUT[i].x, LUT[i + 1].x, f), lerp(LUT[i].y, LUT[i + 1].y, f)]; };
export const vpos = (u, v, k = 0) => { const [r, y] = prof(v), a = u * TAU; return new THREE.Vector3(Math.sin(a) * (r + k), y, Math.cos(a) * (r + k)); };
export function vaseGeo(nu = 128, nv = 110) {
  const p = [], uv = [], idx = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const q = vpos(i / nu, j / nv); p.push(q.x, q.y, q.z); uv.push(i / nu, j / nv); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + nu + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  const n = g.attributes.normal; for (let j = 0; j <= nv; j++) { const a = j * (nu + 1), b = a + nu; const x = n.getX(a) + n.getX(b), y = n.getY(a) + n.getY(b), z = n.getZ(a) + n.getZ(b), l = Math.hypot(x, y, z); n.setXYZ(a, x / l, y / l, z / l); n.setXYZ(b, x / l, y / l, z / l); } return g;
}
// 瓷釉：钴蓝画在白釉底下，外面一层亮釉映着窗格
export const GLAZE = /* glsl */ `
uniform sampler2D map,dMon,dDra,deco; uniform vec4 rMon,rDra; uniform float spin,time,aMon,aDra,patK; uniform vec3 keyC,skyC,gndC; uniform mat3 toBody;
float box(vec2 p,vec2 c,vec2 h,float s){ vec2 d=abs(p-c)-h; return smoothstep(s,-s,max(d.x,d.y)); }
vec3 paint(vec2 uv){ vec2 u=vec2(fract(uv.x),uv.y); vec2 dx=dFdx(uv), dy=dFdy(uv); vec3 s=textureGrad(map,vec2(uv.x,clamp(uv.y*1.06-.03,.004,.996)),dx,dy).rgb; vec3 w=vec3(.93,.95,.97);
  float ink=clamp((.90-dot(s,vec3(.45,.45,.1))),0.,1.); s=mix(w,s,smoothstep(.02,.16,ink)*patK+0.); { vec4 k=textureGrad(deco,uv,dx,dy); s=s*(1.-k.a)+k.rgb; }
  // 会动的两样：龙、小怪。先把底纹擦淡一圈，再盖上去
  vec2 q=vec2(fract(uv.x-rDra.x+.5)-.5,uv.y-rDra.y)/rDra.zw+.5; q.y+=sin(q.x*7.-time*7.)*.055; if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){ vec4 d=textureLod(dDra,q,1.); float halo=textureLod(dDra,q,4.5).a; s=mix(s,w,smoothstep(.02,.5,halo)*aDra*.96); s=mix(s,d.rgb,d.a*aDra); }
  q=vec2(fract(uv.x-rMon.x+.5)-.5,uv.y-rMon.y)/rMon.zw+.5; if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){ vec4 d=texture2D(dMon,q); float halo=0.; for(int i=0;i<8;i++){ float a=float(i)*.785; halo=max(halo,texture2D(dMon,q+vec2(cos(a),sin(a))*vec2(.028,.04)).a); } s=mix(s,w,halo*aMon); s=mix(s,toGam(d.rgb/max(d.a,.01)),d.a*aMon); }
  if(uv.y>.955) s=mix(vec3(.93,.95,.97),vec3(.10,.20,.58),step(.975,uv.y)*step(uv.y,.985)); if(uv.y<.03) s=vec3(.90,.91,.92);
  return toLin(s); }
vec3 glaze(vec3 base,vec3 N,vec3 V){ vec3 L=normalize(vec3(-.55,.5,.66)); float d=max(dot(N,L)*.62+.38,0.); vec3 li=mix(gndC,skyC,N.y*.5+.5)+keyC*d*d; vec3 c=base*li*mix(vec3(.60,.66,.80),vec3(1.),smoothstep(-.75,.45,dot(N,L)));
  vec3 r=reflect(-V,N); vec2 p=r.xz/max(r.y*.0+1.,.001); float win=0.; if(r.z>-.2){ vec2 w=vec2(r.x,r.y)/(1.+r.z); for(int i=0;i<2;i++)for(int j=0;j<3;j++) win+=box(w,vec2(-.40+float(i)*.105,.10+float(j)*.115),vec2(.044,.049),.008); win+=.35*box(w,vec2(.46,.06),vec2(.035,.24),.03); }
  float f=.045+.75*pow(1.-max(dot(N,V),0.),5.); c+=vec3(1.,.97,.90)*win*(.9+2.*f); c+=mix(gndC,skyC,smoothstep(-.3,.6,r.y))*f*1.1; return c; }`;
const VV = 'varying vec2 vU; varying vec3 vN,vP; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }';
const LIT = { keyC: { value: col(0.95, 0.90, 0.80) }, skyC: { value: col(0.42, 0.45, 0.50) }, gndC: { value: col(0.30, 0.22, 0.15) } };

function tiles() { const m = new THREE.Mesh(new THREE.PlaneGeometry(120, 60), new THREE.ShaderMaterial({ uniforms: { k: { value: 0 }, ...LIT }, vertexShader: 'varying vec3 w; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; gl_Position=projectionMatrix*viewMatrix*q; }', fragmentShader: `precision highp float; ${NOISE} varying vec3 w; uniform float k; uniform vec3 keyC,skyC; void main(){ vec2 p=w.xz/vec2(5.2,5.2); p.x+=.5*mod(floor(p.y),2.); vec2 f=abs(fract(p)-.5); float gap=smoothstep(.478,.494,max(f.x,f.y)); float id=hash12(floor(p)); float n=fbm(w.xz*1.1), m=fbm(w.xz*7.); vec3 b=mix(vec3(.075,.070,.066),vec3(.17,.155,.135),n*.6+m*.3+id*.25); b=mix(b,vec3(.018,.014,.012),gap); vec3 V=normalize(cameraPosition-w); float fr=pow(1.-max(V.y,0.),3.); vec3 c=b*(skyC+keyC*1.1); c+=vec3(.55,.52,.44)*fr*.35*(1.-gap); c+=vec3(1.,.93,.78)*.16*smoothstep(1.4,.0,abs(fract((w.x+w.z*.55)*.085)-.5)*4.)*smoothstep(-18.,-2.,w.z)*(1.-gap); float r=length(w.xz-vec2(0.,1.)); c*=1.-.45*exp(-r*r*.05)*(1.-smoothstep(0.,.5,k)); gl_FragColor=vec4(c*(.45+.55*smoothstep(-26.,4.,w.z)),1.); }` })); m.rotation.x = -Math.PI / 2; return m; }
export const vase = {
  name: 'vase', start: 20.0, end: 24.5, grade: { bloom: 0.45, th: 0.95, vig: 0.42, con: 1.04, sat: 1.04 }, mb: (lt) => (lt > 3.86 ? 28 : lt > 3.5 ? 14 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(32); this.layers = [{ scene: s, camera: this.camera }];
    this.bg = new Plate(E.tex.study, { w: 74, h: 42 }); this.bg.position.set(0, 7.2, -30); this.bg.u.gain.value = 1.12; s.add(this.bg);
    this.be = beams(46, 26, { c: [1, 0.90, 0.68], gain: 0.26, src: [0.02, 1.16], n: 12, aim: -0.80, seed: 4 }); this.be.position.set(0, 8, -9); this.be.material.depthTest = true; s.add(this.be);
    // 青花小怪、青花龙：先单独画到小画布上，再当贴花贴到瓶身
    this.rt = E.T(1024, 768, { depthBuffer: true, samples: 4, type: THREE.UnsignedByteType }); this.ms = new THREE.Scene(); this.mc = new THREE.OrthographicCamera(-8.4, 8.4, 10.6, -2.0, 0.1, 100); this.mc.position.set(0, 0, 40); this.m = new Monster(); this.m.setMaterial('qinghua'); this.ms.add(this.m.group);
    const uni = { map: { value: E.tex.pat }, dMon: { value: this.rt.texture }, dDra: { value: E.tex.bwdragon }, deco: { value: deco(E) }, rMon: { value: new THREE.Vector4(0, 0.6, 0.24, 0.40) }, rDra: { value: new THREE.Vector4(0, 0.6, 0.42, 0.44) }, spin: { value: 0 }, time: { value: 0 }, aMon: { value: 1 }, aDra: { value: 1 }, patK: { value: 1 }, ...LIT, toBody: { value: new THREE.Matrix3() } }; this.uni = uni;
    this.g = new THREE.Group(); this.tilt = new THREE.Group(); this.tilt.add(this.g); s.add(this.tilt);
    this.v = new THREE.Mesh(vaseGeo(), new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: uni, vertexShader: VV, fragmentShader: `precision highp float; ${NOISE} varying vec2 vU; varying vec3 vN,vP; ${GLAZE} void main(){ vec3 N=normalize(vN),V=normalize(cameraPosition-vP); if(!gl_FrontFacing){ gl_FragColor=vec4(mix(vec3(.004,.004,.006),vec3(.40,.38,.35),pow(smoothstep(.86,1.,vU.y),2.2)),1.); return; } gl_FragColor=vec4(glaze(paint(vU),N,V),1.); }` })); this.v.frustumCulled = false; this.g.add(this.v);
    this.fl = tiles(); this.fl.position.y = -9; s.add(this.fl); // 桌子下面的砖地
    // 桌面
    this.tb = new THREE.Mesh(new THREE.BoxGeometry(60, 1.2, 15), new THREE.ShaderMaterial({ uniforms: { sh: { value: new THREE.Vector4(0, 0, 2.6, 0.7) }, ...LIT }, vertexShader: 'varying vec3 w,n; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; n=normal; gl_Position=projectionMatrix*viewMatrix*q; }', fragmentShader: `precision highp float; ${NOISE} varying vec3 w,n; uniform vec4 sh; uniform vec3 keyC,skyC; void main(){ float g=fbm(vec2(w.x*.35,w.z*3.2)+fbm(w.xz*.6)*1.6); float f=fbm(vec2(w.x*2.,w.z*26.)); vec3 b=mix(vec3(.050,.014,.007),vec3(.20,.065,.026),smoothstep(.25,.75,g))*mix(.8,1.15,f); vec3 V=normalize(cameraPosition-w); float fr=pow(1.-max(V.y,0.),3.); float d=length((w.xz-sh.xy)*vec2(1.,1.5)); float s=1.-sh.w*smoothstep(sh.z*1.7,sh.z*.55,d); vec3 c=b*(skyC*.9+keyC*.75)*s; if(n.y>.5){ c+=vec3(.50,.47,.40)*fr*.30*s*(.7+.4*g); c+=vec3(.75,.80,.95)*exp(-pow(w.x-sh.x,2.)*.10)*smoothstep(5.,-6.,w.z)*fr*.25*s; } else c*=.55; gl_FragColor=vec4(c,1.); }` })); this.tb.position.set(0, -0.6, -1.2); s.add(this.tb);
    this.pet = new Flakes(90, { box: [26, 15, 15], cen: [0, 5.5, 2.5], wind: [2.1, -1.25, 0.3], size: 0.30, c1: [0.98, 0.62, 0.70], c2: [1.0, 0.90, 0.90], kind: 1, spin: 1.8, near: 4 }); this.pet.renderOrder = 301; s.add(this.pet); this.br = plumBranch(); this.br.renderOrder = 305; s.add(this.br); this.desk = new Desk(LIT); s.add(this.desk.group);
    this.mote = new Flakes(220, { box: [26, 14, 18], cen: [0, 6, 3], wind: [0.12, 0.05, 0.05], size: 0.05, c1: [1, 0.92, 0.75], add: true, gain: 0.35, face: 1, near: 3 }); s.add(this.mote);
    this.dz = [...Array(3)].map((_, i) => { const g = glow(0.9, [0.35, 0.5, 1.0], 0); s.add(g); return g; });
  },
  state(lt) { // 瓶子自己的转速、歪的角度：S7 碎的那一刻也从这里接
    const sp = track([[0, 0.05], [1.4, 0.10, lin], [2.8, 0.42, lin], [3.3, 0.30, lin], [4.5, 0.12, lin]], lt); let a = 0; const n = 60; for (let i = 0; i < n; i++) { const x = (lt * (i + 0.5)) / n; a += track([[0, 0.05], [1.4, 0.12, lin], [2.8, 0.55, lin], [3.3, 0.3, lin], [4.5, 0.12, lin]], x) * (lt / n); } return { sp, a };
  },
  frame(lt, t, E) {
    const u = this.uni; u.time.value = t; const { a } = this.state(lt); const rot = -a * TAU; this.g.rotation.y = rot;
    // 小怪一直在镜头这一面原地跑；瓶子在它脚下倒着转
    const face = 0.0 - rot / TAU; const run = lt * 4; const far = track([[0, 0.60], [1.25, 0.56], [1.75, 0.30], [2.3, 0.245], [2.7, 0.215], [3.0, 0.20], [4.5, 0.21]], lt) + 0.012 * Math.sin(lt * 11) * smooth(1.8, 2.1, lt); const mx = track([[0, 0.02], [1.3, 0.02], [2.0, 0.105], [3.0, 0.12], [4.5, 0.10]], lt); u.rMon.value.set(face + mx, 0.60 + 0.012 * Math.abs(Math.sin(run * TAU)), 0.215, 0.28); u.rDra.value.set(face + mx - far, 0.615 + 0.02 * Math.sin(t * 5), 0.44, 0.30); u.aMon.value = smooth(0.12, 0.3, lt);
    const fall = lt > 3.0; const m = this.m; m.group.rotation.y = fall ? 0.15 : 0.95; m.group.position.set(0, 0, 0); if (!fall) m.pose({ ...runPose(run, { hop: 0.5, amp: 1.0 }), look: -0.7 * smooth(1.5, 1.8, lt) }); else m.pose({ armL: -0.8 + 0.3 * Math.sin(lt * 30), armR: -0.8 - 0.3 * Math.sin(lt * 30), legs: [0.4, -0.4, 0.4, -0.4].map((x) => x * Math.sin(lt * 28)), eye: 1.35, eyeW: 1.25 }); m.update();
    const r = E.r, pc = new THREE.Color(); r.setRenderTarget(this.rt); r.getClearColor(pc); const pa = r.getClearAlpha(); r.setClearColor(0xffffff, 0); r.clear(true, true, false); r.render(this.ms, this.mc); r.setClearColor(pc, pa);
    // 晃：像陀螺一样进动，越晃越大；最后往镜头这边倒下去
    const w = track([[0, 0], [1.5, 0], [2.6, 0.10, lin], [3.0, 0.14, lin], [3.45, 0.10, lin]], lt), ph = lt * 9.0, tip = easeIn(inv(3.45, 4.5, lt), 2.2); const tx = Math.cos(ph) * w * (1 - tip) + tip * 1.75, tz = Math.sin(ph) * w * (1 - tip) - tip * 0.35; this.tilt.rotation.set(tx, 0, tz);
    const fl = Math.max(0, lt - 3.95); this.tilt.position.set(Math.sin(ph) * w * 0.8 * (1 - tip), 0.02 - 16 * fl * fl, 1.2 * tip + 7 * inv(3.7, 4.5, lt));
    this.tb.material.uniforms.sh.value.set(this.tilt.position.x, this.tilt.position.z, 2.7, 0.75 * (1 - smooth(3.9, 4.2, lt)));
    // 镜头：贴着釉面起，一路退出来；倒的时候跟着往下
    const k = easeInOut(inv(0.05, 1.7, lt), 2.2); const cz = lerp(4.7, 18.0, k) + 1.0 * smooth(1.9, 3.2, lt), cy = lerp(6.4, 6.2, k) - 5.5 * easeIn(inv(3.6, 4.5, lt), 2), cx = lerp(0.2, 0.9 * Math.sin(lt * 0.7), k); this.camera.position.set(cx, cy, cz); this.camera.lookAt(0.0, lerp(6.35, 4.95, k) - 6.5 * easeIn(inv(3.6, 4.5, lt), 2), 0); this.camera.rotation.z += lerp(0.12, 0, k) + 0.03 * Math.sin(ph * 0.5) * smooth(2, 3, lt);
    this.bg.u.time.value = t; this.mote.u.time.value = t; this.be.u.time.value = t; this.pet.u.time.value = t;
    this.br.position.set(-4.35 + 0.35 * Math.sin(lt * 0.9) - 3.5 * (1 - k), 7.75 + 0.10 * Math.sin(lt * 1.7) + 7 * smooth(3.5, 4.4, lt), 5.0); this.br.rotation.z = 0.02 * Math.sin(lt * 1.4) + 0.05 * w * Math.sin(ph);
    this.desk.set(lt, w * (1 - tip), ph);
  },
};

// 瓶子落地：一声脆响，碎瓷朝四面炸开（慢放半秒），青花小怪从碎片里抬头；一片白瓷越飞越近，把镜头糊成白的
export const crash = {
  name: 'crash', start: 24.5, end: 25.5, grade: { bloom: 0.5, th: 0.95, vig: 0.4, con: 1.05, sat: 1.05 }, mb: (lt) => (lt < 0.20 ? 24 : lt < 0.40 ? 12 : lt > 0.82 ? 28 : lt > 0.66 ? 9 : 1),
  init(E) {
    const s = (this.scene = new THREE.Scene()); this.camera = persp(36); this.layers = [{ scene: s, camera: this.camera }];
    this.bg = new Plate(E.tex.study_b || E.tex.study, { w: 88, h: 50 }); this.bg.position.set(0, 17, -30); this.bg.u.gain.value = 0.8; s.add(this.bg);
    // 青砖地
    this.fl = tiles(); s.add(this.fl);
    // 碎瓷：按瓶子展开面切成不规则的片；每片弹道自己算，落地就贴着地滑
    const g = shatter({ pos: (u, v) => vpos(u, v), W: 16, H: 11.5, cells: 330, seed: 11, thick: 0.13, wrapU: true, rings: 1, segLen: 0.42, jag: 0.16, density: (u, v) => 0.35 + 0.65 * Math.exp(-((v - 0.2) ** 2) * 6) }); this.uni = { map: { value: E.tex.pat }, dMon: { value: E.blank() }, dDra: { value: E.tex.bwdragon }, deco: { value: deco(E) }, rMon: { value: new THREE.Vector4(0.5, 0.6, 0.24, 0.4) }, rDra: { value: new THREE.Vector4(0.62, 0.6, 0.44, 0.30) }, spin: { value: 0 }, time: { value: 0 }, aMon: { value: 0 }, aDra: { value: 1 }, patK: { value: 1 }, ...LIT, toBody: { value: new THREE.Matrix3() }, k: { value: 0 }, R0: { value: new THREE.Matrix4() } };
    this.sh = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: this.uni, vertexShader: `attribute vec3 ce; attribute vec4 rn; attribute float sd; uniform float k; uniform mat4 R0; varying vec2 vU; varying vec3 vN,vP; varying float vS;
      mat3 rot(vec3 a,float s){ float c=cos(s),q=1.-c; s=sin(s); return mat3(c+a.x*a.x*q,a.x*a.y*q+a.z*s,a.x*a.z*q-a.y*s,a.y*a.x*q-a.z*s,c+a.y*a.y*q,a.y*a.z*q+a.x*s,a.z*a.x*q+a.y*s,a.z*a.y*q-a.x*s,c+a.z*a.z*q); }
      void main(){ vec3 c0=(R0*vec4(ce,1.)).xyz, p0=(R0*vec4(position,1.)).xyz, n0=mat3(R0)*normal; vec3 d=c0-vec3(0.,.6,-1.5); float h=clamp(c0.y/7.,0.,1.); vec3 v=normalize(d+vec3(0.,.25,0.))*(5.+9.*rn.y)*(1.15-.45*h); v.y=abs(v.y)*.9+2.+6.*rn.z*(1.-h*.6)-5.*h; v.z+=2.5+3.*rn.x; v.x+=sign(c0.x+.01)*2.*rn.y; float T=(v.y+sqrt(v.y*v.y+2.*26.*max(c0.y,.02)))/26.; float t1=min(k,T), t2=max(k-T,0.); vec3 c=c0+v*t1+vec3(0.,-13.*t1*t1,0.); c.y=max(c.y,.10); c.xz+=v.xz*.30*(1.-exp(-t2*4.));
        float sp=(rn.w*2.-1.)*13.; float an=sp*(t1+.10*(1.-exp(-t2*6.))); mat3 M=rot(normalize(rn.xyz*2.-1.+.013),an); vec3 q=M*(p0-c0); q.y*=mix(1.,.35,smoothstep(0.,.25,t2)); vS=sd; vU=uv; vN=normalize(M*n0); vec4 w=vec4(c+q,1.); w.y=max(w.y,.02); vP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vU; varying vec3 vN,vP; varying float vS; ${GLAZE} void main(){ vec3 N=normalize(vN),V=normalize(cameraPosition-vP); if(dot(N,V)<0.)N=-N; vec3 b=vS<.5?paint(vU):vS<1.5?vec3(.80,.81,.80):vec3(.72,.66,.58)*(.8+.4*vnoise(vU*200.)); vec3 c=vS<1.5?glaze(b,N,V):b*(skyC+keyC*max(dot(N,normalize(vec3(-.4,.7,.6))),0.)); c*=mix(.55,1.,smoothstep(0.,1.2,vP.y)); gl_FragColor=vec4(c,1.); }` })); this.sh.frustumCulled = false; s.add(this.sh);
    // 摔的时候瓶身是斜着的：口朝镜头
    this.R = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(1.12, 0, -0.5)); this.R.premultiply(new THREE.Matrix4().makeTranslation(-2.0, 2.7, -7.2)); this.uni.R0.value.copy(this.R);
    this.sk = new Sparks([...burst({ n: 420, p: [0, 0.5, 0.5], t: 0, v0: 4, v1: 20, dir: [0, 1, 0.3], dirK: 0.7, life: 0.7, s: 0.05, seed: 61 })], { g: -22, drag: 1.0, hot: [1.3, 1.45, 1.6], cool: [0.35, 0.5, 0.9] }); s.add(this.sk);
    this.pf = new Puffs([...Array(46)].map((_, i) => { const r = rng(i + 70), a = r() * TAU, k = r(), q = 0.4 + 1.8 * r(), f = 0.25 + 0.75 * Math.pow(r(), 0.7); return { p: [Math.cos(a) * q, 0.3 + 0.5 * k, Math.sin(a) * q * 0.7], v: [Math.cos(a) * 13 * f, 0.5 + 6.5 * k * k * (1.2 - f), Math.sin(a) * 8 * f], t0: 0, life: 0.6 + 0.9 * r(), s0: 0.5 + 1.1 * r(), s1: 2.2 + 5.2 * r() * (0.5 + 0.7 * k), a: 0.15 + 0.28 * r() }; }), { floor: 0, c1: [0.55, 0.58, 0.62], c2: [0.95, 0.95, 0.92], lit: [1, 0.95, 0.85] }); this.pf.renderOrder = 8; s.add(this.pf);
    this.m = new Monster(); this.m.setMaterial('qinghua'); s.add(this.m.group); this.m.light({ keyDir: [-0.5, 0.8, 0.6], keyCol: [1.2, 1.15, 1.05], skyCol: [0.5, 0.53, 0.58], gndCol: [0.35, 0.3, 0.25], rimDir: [0, 0.4, -1], rimCol: [0.9, 0.95, 1.1] }); this.ms = shadow(6, 2.6, 0.7); this.ms.position.y = 0.03; s.add(this.ms);
    this.or = [[-5.2, 2.6, 0.9, 0.10], [5.6, 1.4, -0.7, 0.16], [2.6, 4.4, 1.5, 0.22]].map(([x, z, vx, t0], i) => { const g = orange(LIT, 0.62, i + 2), sh = shadow(2, 1.2, 0.5); s.add(g); s.add(sh); return { g, sh, x, z, vx, t0 }; });
    // 糊镜头的那一片白瓷
    this.big = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([...Array(34)].map((_, i) => { const a = (i / 34) * TAU, q = 0.86 + 0.16 * Math.sin(a * 3 + 1) + 0.07 * Math.sin(a * 7 + 2) + 0.035 * Math.sin(i * 12.9); return new THREE.Vector2(Math.cos(a) * q, Math.sin(a) * q); }))), new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying vec2 u; void main(){ u=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `precision highp float; ${NOISE} varying vec2 u; void main(){ vec3 c=vec3(.86,.88,.88); float e=length(u); float l=smoothstep(.05,.0,abs(u.y*.8+u.x*.35-.42))*step(e,.95); c=mix(c,vec3(.03,.10,.42),l*.85); l=smoothstep(.02,.0,abs(u.y*.8+u.x*.35-.52)); c=mix(c,vec3(.03,.10,.42),l*.8); c*=.9+.2*smoothstep(-.6,.8,u.x+u.y); gl_FragColor=vec4(c,1.); }` })); s.add(this.big);
  },
  frame(lt, t, E) {
    // 时间：炸开 0.12 秒全速 → 慢放 → 恢复
    const k = track([[0, 0], [0.13, 0.17, lin], [0.62, 0.34, lin], [1.0, 0.72, lin]], lt); this.uni.k.value = k; this.uni.time.value = 24.5; this.sk.u.time.value = k * 1.2; this.pf.u.time.value = k * 1.6; this.bg.u.time.value = t; this.fl.material.uniforms.k.value = k;
    this.camera.position.set(0.4 * Math.sin(lt * 2), 3.3 + 0.4 * lt, 15.5 - 0.9 * lt); this.camera.lookAt(0, 3.0, 0); this.camera.rotation.z = 0.035 * Math.sin(lt * 3 + 0.4);
    const m = this.m, up = easeOut(inv(0.02, 0.34, lt), 2), y = 0.1 + 3.6 * Math.sin(Math.PI * Math.min(1, inv(0.02, 0.8, lt))) * 0.8; m.group.scale.setScalar(0.40); m.group.position.set(0, y, 3.4); m.group.rotation.set(0.15 * Math.sin(lt * 9), lerp(2.6, 0, up) + 0.2 * Math.sin(lt * 5), 0.25 * Math.sin(lt * 7)); m.pose({ sq: 0.15 * Math.exp(-lt * 6) - 0.05, armL: -0.7 + 0.2 * Math.sin(lt * 26), armR: -0.7 - 0.2 * Math.sin(lt * 26), legs: [0.5, -0.4, 0.4, -0.5].map((a, i) => a * Math.sin(lt * 14 + i)), eye: 1.35, eyeW: 1.25 }); m.update(); this.ms.u.a.value = 0.7 * clamp(1 - y / 5); this.ms.position.set(0, 0.03, 3.4);
    this.or.forEach(({ g, sh, x, z, vx, t0 }) => { const q = k * 1.7 - t0; let y; if (q < 0) y = 0.53 + 30 * q * q + 2.2 * -q; else { let v = 7.5, u = q; while (u > (2 * v) / 26 && v > 0.8) { u -= (2 * v) / 26; v *= 0.5; } y = 0.53 + Math.max(0, v * u - 13 * u * u); } const px = x + vx * 3.4 * Math.max(0, q); g.position.set(px, y, z); g.rotation.set(q * 3, z, -vx * q * 5); sh.position.set(px, 0.035, z); sh.u.a.value = 0.55 * clamp(1 - (y - 0.53) / 4); });
    const b = easeIn(inv(0.42, 0.97, lt), 2.4); this.big.visible = lt > 0.42; this.big.position.set(lerp(3.2, 0.1, b), lerp(3.0, 3.35, b), lerp(-1, this.camera.position.z - 0.75, b)); this.big.scale.setScalar(0.9); this.big.rotation.set(5.5 * (1 - b) ** 2, 4.2 * (1 - b) ** 2, 2.0 * (1 - b) + 0.3);
  },
};
