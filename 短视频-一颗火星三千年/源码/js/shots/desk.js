// 书案上的东西：线装书、盖碗、笔筒、一碟橘子。瓶子一晃，它们跟着跳；橘子还会滚下桌
import * as THREE from 'three';
import { shadow } from '../prims.js';
import { NOISE } from '../glsl.js';
import { clamp, lerp, smooth, rng, TAU } from '../util.js';
const VS = 'varying vec3 w,n,o; varying vec2 u; void main(){ o=position; u=uv; vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; n=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*q; }';
const mat = (LIT, body, gloss = 0.3, uni = {}) => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...LIT, ...uni }, vertexShader: VS, fragmentShader: `precision highp float; ${NOISE} varying vec3 w,n,o; varying vec2 u; uniform vec3 keyC,skyC,gndC; void main(){ vec3 N=normalize(n),V=normalize(cameraPosition-w); if(dot(N,V)<0.)N=-N; vec3 b; float gl=${gloss.toFixed(2)}; ${body} vec3 L=normalize(vec3(-.55,.62,.42)); float d=max(dot(N,L)*.7+.3,0.); vec3 c=b*(mix(gndC,skyC,N.y*.5+.5)+keyC*d*d*1.25); vec3 h=normalize(L+V); c+=vec3(1.,.95,.86)*pow(max(dot(N,h),0.),60.)*gl; c+=skyC*pow(1.-max(dot(N,V),0.),4.)*gl*.8; c*=mix(.45,1.,smoothstep(0.,.35,w.y)); gl_FragColor=vec4(c,1.); }` });
const lathe = (pts, seg = 48) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
export function orange(LIT, r = 0.62, seed = 1) {
  const g = new THREE.Group(), s = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 30), mat(LIT, 'vec3 q=normalize(o); float p=vnoise(q.xy*44.+q.z*37.); N=normalize(N+(vec3(vnoise(q.yz*46.),vnoise(q.zx*46.),p)-.5)*.34); b=mix(vec3(.86,.24,.018),vec3(.98,.42,.045),fbm(q.xy*3.+q.z*2.)); b*=.86+.2*p; b=mix(b,vec3(.30,.34,.05),smoothstep(.93,.985,q.y)*.8);', 0.34)); s.scale.y = 0.86; g.add(s);
  const st = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.055, 0.2, 8), mat(LIT, 'b=vec3(.10,.09,.03);', 0.05)); st.position.y = r * 0.9; g.add(st);
  for (let k = 0; k < 2; k++) { const lf = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.9, 5, 9), mat(LIT, 'vec2 q=(u-.5)*2.; if(abs(q.x)>(1.-q.y*q.y)*.85) discard; b=mix(vec3(.035,.13,.03),vec3(.10,.27,.05),abs(q.x)); b*=1.-.35*smoothstep(.10,.0,abs(q.x));', 0.4)); const p = lf.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) + 0.45; p.setXYZ(i, p.getX(i), y, 0.16 * Math.sin(y * 2.2) - 0.4 * Math.abs(p.getX(i))); } lf.geometry.computeVertexNormals(); lf.position.y = r * 0.95; lf.rotation.set(1.05, seed * 1.3 + k * 2.2, 0, 'YXZ'); g.add(lf); } return g;
}
export class Desk {
  constructor(LIT) {
    const G = (this.group = new THREE.Group()), R = rng(77); const add = (geo, m, x, y, z, par = G) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); par.add(o); return o; };
    // 左：四册线装书，上面一只盖碗
    this.books = [...Array(4)].map((_, i) => { const g = new THREE.Group(); const c = [['.030,.075,.17', '.045,.11,.23'], ['.17,.045,.03', '.24,.07,.04'], ['.030,.075,.17', '.045,.11,.23'], ['.045,.10,.08', '.07,.15,.12']][i]; const h = 0.40;
      add(new THREE.BoxGeometry(3.5, h, 2.5), mat(LIT, `bool page=abs(n.y)<.5; b=page?vec3(.62,.54,.40)*(.62+.42*vnoise(vec2(o.y*150.,o.x*2.))):mix(vec3(${c[0]}),vec3(${c[1]}),fbm(o.xz*7.)); if(page&&abs(o.y)>${(h / 2 - 0.045).toFixed(3)}) b=vec3(${c[0]}); if(!page){ float sx=o.x+1.52; b=mix(b,vec3(.80,.74,.60),smoothstep(.02,.0,abs(sx)-.012)+smoothstep(.02,.0,abs(abs(fract(o.z*1.0+.5)-.5)-.0)-.012)*step(o.x,-1.52)); vec2 q=vec2(o.x-1.15,o.z+.25); if(abs(q.x)<.26&&abs(q.y)<.72) b=vec3(.70,.62,.45); }`, 0.06), 0, 0, 0, g); g.position.set(-6.35 + (R() - 0.5) * 0.35, 0.2 + i * h, -0.7 + (R() - 0.5) * 0.25); g.rotation.y = 0.28 + (R() - 0.5) * 0.42; G.add(g); return g; });
    const cel = 'b=mix(vec3(.80,.84,.83),vec3(.90,.92,.90),fbm(o.xz*3.));';
    this.cup = new THREE.Group(); add(lathe([[0, 0.0], [0.36, 0], [0.36, 0.10], [0.48, 0.16], [0.80, 0.52], [0.94, 0.94], [0.97, 1.0], [0.90, 0.99], [0.72, 0.5], [0, 0.22]]), mat(LIT, `${cel} float a=atan(o.z,o.x); float y=o.y; b=mix(b,vec3(.03,.09,.42),max(smoothstep(.025,.012,abs(y-.90)),smoothstep(.02,.01,abs(y-.20)))); float pt=smoothstep(.16,.10,abs(y-.55)-.10*sin(a*7.))*smoothstep(.05,.02,abs(abs(y-.55)-.10*abs(sin(a*7.)))); b=mix(b,vec3(.04,.12,.48),pt*.8);`, 0.7), 0, 0, 0, this.cup);
    add(lathe([[0, 0.03], [0.5, 0.0], [1.15, 0.13], [1.25, 0.2], [1.18, 0.21], [0.5, 0.07], [0, 0.07]]), mat(LIT, `${cel} b=mix(b,vec3(.03,.09,.42),smoothstep(.03,.015,abs(length(o.xz)-1.10)));`, 0.6), 0, -0.05, 0, this.cup);
    this.lid = new THREE.Group(); add(lathe([[0.80, 0], [0.86, 0.03], [0.60, 0.22], [0.26, 0.31], [0.20, 0.36], [0.27, 0.48], [0.24, 0.52], [0, 0.50]]), mat(LIT, `${cel} b=mix(b,vec3(.03,.09,.42),max(smoothstep(.03,.015,abs(length(o.xz)-.74)),smoothstep(.02,.01,abs(length(o.xz)-.34))));`, 0.7), 0, 0, 0, this.lid); this.lid.position.y = 0.96; this.cup.add(this.lid); G.add(this.cup);
    // 右：笔筒，插五支毛笔
    this.pot = new THREE.Group(); this.pot.position.set(5.55, 0, -2.0); G.add(this.pot);
    add(lathe([[0, 0.05], [0.98, 0], [1.02, 0.1], [0.96, 0.3], [0.96, 2.2], [1.03, 2.32], [1.0, 2.4], [0.86, 2.36], [0.84, 0.3]]), mat(LIT, 'float a=atan(o.z,o.x); b=mix(vec3(.16,.055,.022),vec3(.34,.14,.055),fbm(vec2(a*2.2,o.y*7.))); float l=smoothstep(.05,.0,abs(fract(a*2.23+sin(o.y*4.)*.10)-.5)-.44)*step(.35,o.y)*step(o.y,2.15); b*=1.-.30*l;', 0.35), 0, 0, 0, this.pot);
    this.pens = [...Array(5)].map((_, i) => { const g = new THREE.Group(), H = 3.5 + R() * 0.7; add(new THREE.CylinderGeometry(0.095, 0.095, H, 12), mat(LIT, [`b=vec3(.42,.27,.11)*(.8+.4*vnoise(vec2(o.y*3.,1.)));`, `b=vec3(.055,.022,.016);`, `b=vec3(.40,.05,.03);`][i % 3], 0.4), 0, H / 2, 0, g); add(lathe([[0.10, 0], [0.13, 0.08], [0.15, 0.28], [0.10, 0.55], [0, 0.86]], 16), mat(LIT, 'b=mix(vec3(.62,.50,.34),vec3(.10,.07,.05),smoothstep(.35,.7,o.y));', 0.05), 0, H, 0, g); const a = (i / 5) * TAU + 0.5; g.position.set(Math.cos(a) * 0.42, 0.25, Math.sin(a) * 0.42); g.rotation.set(Math.sin(a) * 0.17, 0, -Math.cos(a) * 0.20); this.pot.add(g); return { g, a, r: [Math.sin(a) * 0.17, -Math.cos(a) * 0.20], ph: R() * 6 }; });
    // 右前：一碟橘子，桌上还滚着一个
    add(lathe([[0, 0.12], [0.7, 0.1], [0.75, 0.0], [0.85, 0.0], [0.95, 0.14], [1.75, 0.42], [1.9, 0.5], [1.82, 0.52], [0.9, 0.24], [0, 0.2]]), mat(LIT, 'b=mix(vec3(.30,.47,.40),vec3(.42,.60,.50),fbm(o.xz*2.)); b=mix(b,vec3(.55,.62,.50),smoothstep(1.78,1.86,length(o.xz)));', 0.6), 7.25, 0, 1.0);
    const O = [[6.60, 0.82, 1.35], [7.87, 0.82, 1.30], [7.20, 0.82, 0.35], [7.23, 1.72, 1.05], [-4.35, 0.53, 2.0]]; this.or = O.map((p, i) => { const g = orange(LIT, 0.62, i + 1); g.rotation.set(R() * 0.5, R() * 6, R() * 0.5); G.add(g); return { g, p, r0: g.rotation.clone(), ph: R() * 6 }; });
    // 影子
    this.sh = [[-6.3, -0.6, 6.4, 4.2, 0.62], [5.55, -2.0, 3.6, 2.4, 0.6], [7.25, 1.0, 5.4, 3.0, 0.6]].map(([x, z, w, h, a]) => { const q = shadow(w, h, a); q.position.set(x, 0.02, z); G.add(q); return q; }); this.os = shadow(2.0, 1.2, 0.6); G.add(this.os);
  }
  set(lt, w, ph) { // w：瓶子晃得多厉害；ph：晃到哪个方向了
    const k = clamp(w / 0.12), j = (f, p) => Math.abs(Math.sin(lt * f + p)) * k; // 小跳
    this.books.forEach((g, i) => { g.position.y = 0.2 + i * 0.40 + 0.035 * (i + 1) * j(27, i * 1.3) * k; });
    this.cup.position.set(-6.2 + 0.25 * k * Math.sin(ph), 1.67 + 0.17 * j(27, 3.9) * k, -0.6); this.lid.position.y = 0.96 + 0.20 * j(25, 0.4) * k; this.lid.rotation.set(0.20 * k * Math.sin(ph * 1.7), 0, 0.24 * k * Math.cos(ph * 1.9));
    this.pens.forEach(({ g, r, ph: q }) => { g.rotation.set(r[0] + 0.10 * k * Math.sin(ph * 1.3 + q), 0, r[1] + 0.12 * k * Math.cos(ph * 1.3 + q)); }); this.pot.position.y = 0.05 * j(26, 1) * k;
    this.or.forEach(({ g, p, r0, ph: q }, i) => {
      if (i === 3) { const s = Math.max(0, lt - 2.75), x = p[0] - 2.1 * s - 1.2 * s * s, y = s <= 0 ? p[1] + 0.08 * j(23, q) * k : Math.max(0.53, p[1] + 1.4 * s - 9 * s * s) + (s > 0.45 ? 0.35 * Math.abs(Math.sin((s - 0.45) * 9)) * Math.exp(-(s - 0.45) * 3) : 0); const z = p[2] + 2.6 * s; g.position.set(x, z > 6.3 ? y - 12 * (lt - 3.6) ** 2 : y, z); g.rotation.set(r0.x + s * 6, r0.y, r0.z + s * 4); this.os.position.set(x, 0.03, z); this.os.u.a.value = 0.55 * smooth(0.2, 0.45, s); }
      else if (i === 4) { const s = Math.max(0, lt - 1.9), x = p[0] - 0.55 * Math.sin(s * 3.1) * smooth(0, 0.4, s); g.position.set(x, p[1], p[2] + 0.25 * Math.sin(s * 2.2)); g.rotation.set(r0.x + 0.25 * Math.sin(s * 2.2) / 0.55, r0.y, r0.z + (p[0] - x) / 0.55); }
      else g.position.set(p[0] + 0.03 * k * Math.sin(ph + q), p[1] + 0.06 * j(23, q) * k, p[2]);
    });
  }
}
