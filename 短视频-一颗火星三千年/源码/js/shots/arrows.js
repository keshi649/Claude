// 俑坑里的冷箭：追着脚后跟一支支扎下来；还有一波从头顶飞过去，扎在前面
import * as THREE from 'three';
import { NOISE } from '../glsl.js';
function arrowGeo() { // 箭尖在原点，箭杆朝 -x
  const P = [], C = [], N = [], I = []; const add = (g, c) => { const o = P.length / 3; P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); for (let i = 0; i < g.attributes.position.count; i++) C.push(...c); I.push(...[...g.index.array].map((x) => x + o)); };
  const sh = new THREE.CylinderGeometry(0.045, 0.045, 2.5, 8); sh.rotateZ(Math.PI / 2); sh.translate(-1.55, 0, 0); add(sh, [0.30, 0.13, 0.05]); const h = new THREE.ConeGeometry(0.12, 0.46, 4); h.rotateZ(-Math.PI / 2); h.translate(-0.23, 0, 0); add(h, [0.16, 0.34, 0.27]);
  const ring = new THREE.CylinderGeometry(0.07, 0.07, 0.16, 8); ring.rotateZ(Math.PI / 2); ring.translate(-0.52, 0, 0); add(ring, [0.75, 0.10, 0.04]); for (let k = 0; k < 3; k++) { const f = new THREE.PlaneGeometry(0.62, 0.24); f.translate(-2.45, 0.15, 0); f.rotateX((k / 3) * Math.PI * 2); add(f, k ? [0.62, 0.58, 0.50] : [0.72, 0.07, 0.03]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('col', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); return g;
}
export class Arrows { // list: [{t, x, z, a(角度)}]；ground(t)：地面到这一刻一共往后退了多少
  constructor(list, ground) {
    this.group = new THREE.Group(); this.ground = ground; const g = arrowGeo(), m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'attribute vec3 col; varying vec3 c,n; void main(){ c=col; n=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 c,n; void main(){ float d=abs(dot(normalize(n),normalize(vec3(.25,.9,.4)))); gl_FragColor=vec4(c*(vec3(.40,.28,.18)+vec3(2.0,1.45,.85)*d*d),1.); }' });
    this.A = list.map((o, i) => { const q = new THREE.Mesh(g, m); q.frustumCulled = false; q.scale.setScalar(o.s || 1.25); this.group.add(q); return { q, o }; });
  }
  set(lt) { for (const { q, o } of this.A) { const s = lt - o.t; q.visible = s > -0.20 && s < 0.9; if (!q.visible) continue; const a = o.a ?? -0.62; if (s < 0) { q.position.set(o.x + 62 * s * Math.cos(a), 0.05 + 62 * s * Math.sin(a), o.z); q.rotation.z = a; } else { q.position.set(o.x - (this.ground(lt) - this.ground(o.t)), 0.02 - 0.22 * Math.min(1, s * 40), o.z); q.rotation.z = a + 0.16 * Math.sin(s * 120) * Math.exp(-s * 14); } } }
}
