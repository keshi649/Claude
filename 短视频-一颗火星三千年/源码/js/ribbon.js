// 飘带：从一个点往后拖，按正弦波起伏；两面颜色不同，带描边（壁画用）或丝光（卷轴用）
import * as THREE from 'three';
import { NOISE } from './glsl.js';
export class Ribbon extends THREE.Mesh {
  constructor(o = {}) {
    const g = new THREE.PlaneGeometry(1, 1, o.seg || 120, 4), C = (c) => new THREE.Color(...c), u = {}; const set = { time: 0, len: o.len || 8, wid: o.wid || 0.7, amp: o.amp ?? 0.9, freq: o.freq ?? 5.5, spd: o.spd ?? 5, ph: o.ph || 0, dir: new THREE.Vector3(...(o.dir || [-1, 0.12, 0])), c1: C(o.c1 || [0.05, 0.25, 0.5]), c2: C(o.c2 || [0.75, 0.5, 0.15]), edge: C(o.edge || [0.1, 0.03, 0.015]), flat_: o.flat ?? 1, gain: 1 }; for (const k in set) u[k] = { value: set[k] };
    super(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: u, vertexShader: `uniform float time,len,wid,amp,freq,spd,ph; uniform vec3 dir; varying vec2 vU; varying float vT; vec3 P(float s){ float e=smoothstep(0.,.35,s); vec3 p=dir*len*s; p.y+=e*amp*(sin(s*freq-time*spd+ph)+.4*sin(s*freq*1.9-time*spd*1.4+ph*2.)); p.z+=e*amp*.6*cos(s*freq*.9-time*spd*.8+ph); p.x+=e*amp*.35*cos(s*freq-time*spd+ph); return p; }
      void main(){ float s=uv.x; vU=uv; vec3 a=P(s), t=normalize(P(s+.004)-P(s-.004)); float tw=sin(s*freq*1.15-time*spd*.7+ph)*1.15; vT=tw; vec3 n=normalize(cross(t,vec3(0.,0.,1.))); vec3 b=n*cos(tw)+vec3(0.,0.,1.)*sin(tw); float w=wid*(1.-.55*s*s)*smoothstep(1.,.93,s); gl_Position=projectionMatrix*modelViewMatrix*vec4(a+b*(uv.y-.5)*w,1.); }`,
      fragmentShader: `precision highp float; ${NOISE} varying vec2 vU; varying float vT; uniform vec3 c1,c2,edge; uniform float flat_,gain; void main(){ float v=abs(vU.y-.5)*2.; vec3 c=gl_FrontFacing?c1:c2; c*=mix(.8,1.12,vnoise(vU*vec2(60.,4.))); float k=cos(vT); c*=mix(.55+.6*abs(k),.85+.2*abs(k),flat_); float dots=smoothstep(.16,.10,length(vec2(fract(vU.x*26.)-.5,(vU.y-.5)*1.4))); c=mix(c,vec3(.90,.62,.18),dots*.8); c=mix(c,vec3(.80,.50,.12),step(.66,v)*step(v,.80)); c=mix(c,edge,smoothstep(.86,.92,v)*flat_); gl_FragColor=vec4(c*gain,1.); }` }));
    this.u = u; this.frustumCulled = false;
  }
}
