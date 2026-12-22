// 一团团的粉、烟、尘土：大贴片 + 噪声边缘
import * as THREE from 'three';
import { NOISE } from './glsl.js';
export class Puffs extends THREE.Mesh {
  // list: [{p, v, t0, life, s0, s1, a, per}]
  constructor(list, o = {}) {
    const n = list.length, g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    const p = new Float32Array(n * 3), v = new Float32Array(n * 3), a = new Float32Array(n * 4), b = new Float32Array(n * 3);
    list.forEach((e, i) => { p.set(e.p, i * 3); v.set(e.v, i * 3); a.set([e.t0, e.life, e.s0, e.s1], i * 4); b.set([e.a ?? 0.5, (i * 0.618) % 1, e.per || 0], i * 3); });
    const A = (k, x, s) => g.setAttribute(k, new THREE.InstancedBufferAttribute(x, s)); A('ip', p, 3); A('iv', v, 3); A('ia', a, 4); A('ib', b, 3); g.instanceCount = n;
    const C = (c) => new THREE.Color(...c), U = (o2) => { const u = {}; for (const k in o2) u[k] = { value: o2[k] }; return u; };
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: o.add ? THREE.AdditiveBlending : THREE.NormalBlending,
      uniforms: U({ time: 0, drag: o.drag ?? 2.4, grav: o.g ?? 0.3, c1: C(o.c1 || [0.5, 0.4, 0.3]), c2: C(o.c2 || [0.7, 0.6, 0.45]), lit: C(o.lit || [1, 0.9, 0.7]), gain: o.gain ?? 1, alpha: 1, soft: o.soft ?? 0.6, fl: o.floor ?? -1e4 }),
      vertexShader: `attribute vec3 ip,iv,ib; attribute vec4 ia; uniform float time,drag,grav; varying vec2 vQ; varying float vK,vS,vA,vY; void main(){ float a=time-ia.x; if(ib.z>0.) a=mod(a,ib.z); float k=a/ia.y; vK=k; vS=ib.y; vA=ib.x; vQ=uv-.5; if(k<0.||k>=1.||(ib.z>0.&&time<ia.x)){ gl_Position=vec4(2.,2.,2.,1.); return; }
        float e=(1.-exp(-drag*a))/drag; vec3 q=ip+iv*e+vec3(0.,grav*a,0.); float s=mix(ia.z,ia.w,1.-exp(-3.2*k)); float an=vS*6.28+(vS-.5)*a*.8; vec2 c=mat2(cos(an),-sin(an),sin(an),cos(an))*vQ; vec4 w=viewMatrix*vec4(q,1.); w.xy+=c*s; vY=(inverse(viewMatrix)*w).y; gl_Position=projectionMatrix*w; }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vQ; varying float vK,vS,vA,vY; uniform vec3 c1,c2,lit; uniform float gain,alpha,soft,fl; void main(){ vec2 q=vQ*2.; float r=length(q); float n=fbm(q*1.7+vS*37.+vK*.7), n2=fbm(q*3.6-vS*19.); float d=1.-r-(n-.5)*.9; float a=smoothstep(0.,soft,d)*vA*(1.-smoothstep(.25,1.,vK))*alpha*smoothstep(fl,fl+.9,vY); if(a<.004)discard; float L=clamp(.5+.9*(n-n2)+.35*q.y,0.,1.); vec3 c=mix(c1,c2,L)+lit*.22*pow(L,3.); gl_FragColor=vec4(c*gain,a); }` });
    super(g, m); this.u = m.uniforms; this.frustumCulled = false;
  }
}
