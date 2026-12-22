// 封面用的五张底图：同一个姿势的小怪，五种材质、五个朝代的背景。t=0..4 各一张，由 cover.py 切成竖条拼起来
import * as THREE from 'three';
import { Monster } from './monster.js';
export const DURATION = 5;
const K = [
  { m: 'bronze', bg: 'p2_relief.webp', z: 1.0, b: 1.5, g: 0.95, c: [0, 0], light: { keyDir: [-0.5, 0.75, 0.6], keyCol: [0.95, 0.85, 0.62], skyCol: [0.10, 0.17, 0.15], gndCol: [0.16, 0.09, 0.04], rimDir: [0, 0.4, -1], rimCol: [3.0, 1.7, 0.6] } },
  { m: 'clay', bg: 'p4_army.webp', z: 1.05, b: 1.2, g: 0.95, c: [0, 0.02], light: { keyDir: [-0.3, 0.9, 0.6], keyCol: [2.3, 1.7, 1.1], skyCol: [0.6, 0.45, 0.32], gndCol: [0.42, 0.28, 0.16], rimDir: [0, 0.7, -1], rimCol: [2.4, 1.6, 0.85] } },
  { m: 'mural', bg: 'p5_mural.webp', z: 1.9, b: 0.8, g: 0.92, c: [-0.06, 0.05], light: { keyDir: [-0.4, 0.8, 0.6], keyCol: [1.35, 1.25, 1.1], skyCol: [0.6, 0.6, 0.6], gndCol: [0.4, 0.33, 0.28] } },
  { m: 'qinghua', bg: 'p7_pattern.webp', z: 1.9, b: 0.6, g: 0.98, c: [0.08, -0.16], light: { keyDir: [-0.5, 0.8, 0.6], keyCol: [1.25, 1.2, 1.1], skyCol: [0.55, 0.58, 0.63], gndCol: [0.35, 0.3, 0.25], rimDir: [0, 0.4, -1], rimCol: [0.9, 0.95, 1.1] } },
  { m: 'fur', bg: 'p9b_sky.webp', z: 1.05, b: 1.0, g: 1.35, c: [0, 0], light: { keyDir: [-0.35, 0.85, 0.6], keyCol: [2.3, 1.6, 1.0], skyCol: [0.30, 0.30, 0.42], gndCol: [0.6, 0.26, 0.10], rimDir: [0, 0.4, -1], rimCol: [4.2, 2.4, 1.0] } },
];
export async function setup(E, Q) {
  await E.load(Object.fromEntries(K.map((k, i) => ['c' + i, k.bg])));
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 16 / 9, 0.1, 400);
  const bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthWrite: false, depthTest: false, uniforms: { map: { value: null }, z: { value: 1 }, b: { value: 0 }, g: { value: 1 }, c: { value: new THREE.Vector2() }, asp: { value: 1 } }, vertexShader: 'varying vec2 u; void main(){u=uv;gl_Position=vec4(position.xy,.999,1.);}', fragmentShader: 'varying vec2 u; uniform sampler2D map; uniform float z,b,g,asp; uniform vec2 c; void main(){ vec2 q=(u-.5)/z; q.x*=min(1.,1.7778/asp); q.y*=min(1.,asp/1.7778); q+=.5+c; vec3 a=vec3(0.); for(int i=0;i<9;i++){ vec2 o=vec2(float(i%3)-1.,float(i/3)-1.)*b*.0016; a+=pow(texture2D(map,q+o,b).rgb,vec3(2.2)); } gl_FragColor=vec4(a/9.*g,1.);} ' })); bg.frustumCulled = false; bg.renderOrder = -10; scene.add(bg);
  const m = new Monster(); scene.add(m.group);
  E.setTimeline({ shots: [{ name: 'cover', start: 0, end: 99, grade: { bloom: 0.45, th: 0.9, vig: 0.12, con: 1.08, sat: 1.10, grain: 0.012, chroma: 0 }, layers: [{ scene, camera: cam }], frame(lt) {
    const k = K[Math.min(4, Math.floor(lt + 1e-4))], tx = E.tex['c' + Math.min(4, Math.floor(lt + 1e-4))], u = bg.material.uniforms; u.map.value = tx; u.z.value = k.z; u.b.value = k.b; u.g.value = k.g; u.c.value.set(...k.c); u.asp.value = tx.image.width / tx.image.height;
    m.setMaterial(k.m); m.light(k.light); m.group.rotation.y = 0; m.group.position.set(0, -4.6, 0); m.pose({ armL: -0.95, armR: -0.95, sq: -0.06, eye: 1.18, eyeW: 1.05, look: 0, legs: [0.12, -0.12, -0.12, 0.12] });
    cam.position.set(0, 1.9, 41.5); cam.lookAt(0, -3.55, 0); m.update();
  } }] });
}
