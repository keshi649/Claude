import * as THREE from 'three';
import { Monster, runPose } from './monster.js';
export const DURATION = 6;
export async function setup(E, Q) {
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 16 / 9, 0.1, 400);
  const bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthWrite: false, depthTest: false, vertexShader: 'varying vec2 u; void main(){u=uv;gl_Position=vec4(position.xy,.999,1.);}', fragmentShader: 'varying vec2 u; void main(){ vec3 c=mix(vec3(.50,.45,.42),vec3(.30,.27,.26),smoothstep(.2,1.,u.y)); gl_FragColor=vec4(c,1.);} ' })); bg.frustumCulled = false; bg.renderOrder = -10; scene.add(bg);
  const M = [new Monster()]; scene.add(M[0].group);
  const mats = ['fur', 'fur', 'clay', 'mural', 'qinghua', 'bronze', 'fur'];
  E.setTimeline({ shots: [{ name: 'a', start: 0, end: 99, layers: [{ scene, camera: cam }], frame(lt) {
    const m = M[0], k = Math.floor(lt), f = lt - k; m.L.wipeOn.value = 0;
    if (k === 6) { m.setMaterial('fur', { wipeTo: 'clay' }); m.L.wipeOn.value = 1; m.L.wipe.value.set(1, 0, 0, 0.6); m.L.wipeGlow.value.setRGB(1.6, 0.7, 0.15); } else m.setMaterial(mats[k] || 'fur');
    if (k === 0) { m.group.rotation.y = 0; m.pose({}); } else if (k === 1) { m.group.rotation.y = 0.75; m.pose(runPose(f)); } else { m.group.rotation.y = 0.5; m.pose({}); }
    m.group.position.set(0, -4.6, 0); cam.position.set(0, 1.4, 27); cam.lookAt(0, -0.2, 0); m.update();
  } }] });
}
