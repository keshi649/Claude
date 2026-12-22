// 时间线：镜头、转场、冲击。所有时刻都落在 120 拍/分的格子上（一拍 0.5 秒）
import { wide, relief, boom } from './shots/shang.js';
import { army, faces, pitrun } from './shots/qin.js';
import { mural } from './shots/tang.js';
import { scroll } from './shots/song.js';
import { vase, crash } from './shots/ming.js';
import { puppet } from './shots/qing.js';
import { iron, ride, sky } from './shots/jin.js';
import { print, home, Block } from './shots/nian.js';
import { makeOverlay } from './overlay.js';
import { transitions } from './trans.js';
import * as THREE from 'three';
export const DURATION = 45.5;
const T = {
  relief: 'p2_relief.jpg', gold: 'p2_gold.png', relief_d: 'p2_relief_d.png', wide: 'p1_wide.jpg', wide_b: 'p1_wide_b.jpg', wide_d: 'p1_wide_d.png',
  army: 'p4_army.jpg', army_d: 'p4_army_d.png', faces: 'p4c_faces.jpg', faces_d: 'p4c_faces_d.png', faces_w: 'p4c_faces_w.png', pit: 'p4b_side.jpg',
  mural: 'p5_mural.jpg', mural2: 'p5b_mural.jpg', deer: 's_deer.png', apsara1: 's_apsara1.png', apsara2: 's_apsara2.png', clouds: 's_clouds.png', lotus: 's_lotus.png', instr: 's_instr.png',
  pat: 'p7_pattern.jpg', study: 'p8_study.jpg', study_b: 'p8_study_b.jpg', bwdragon: 'p7_dragon.png',
  jiang: 'p6_wide.jpg', peakA: 's_peakA.png', peakB: 's_peakB.png', peakC: 's_peakC.png', crane: 's_crane.png', boat: 's_boat.png', wave: 's_wave.png',
  screen: 'p_puppet.jpg', pupmon: 's_pupmon.png', monkey: 's_monkey2.png',
  print: 'p10_print.jpg', night: 'p9_night.jpg', city: 'p9b_sky.jpg', fish: 's_fish.png',
};
export async function setup(E, Q) {
  const all = [wide, relief, boom, army, faces, pitrun, mural, scroll, vase, crash, puppet, iron, ride, sky, print, home]; const only = Q.get('only') && Q.get('only').split(','); const shots = only ? all.filter((s) => only.includes(s.name)) : all;
  const need = Q.get('tex') ? Object.fromEntries(Object.entries(T).filter(([k]) => Q.get('tex').split(',').includes(k))) : T; await E.load(need); for (const k in T) if (!E.tex[k]) E.tex[k] = E.blank();
  E.tex.pat.wrapS = THREE.RepeatWrapping; E.tex.pat.needsUpdate = true;
  if (Q.get('ov') !== '0') E.overlay = await makeOverlay();
  E.setTimeline({ shots, trans: transitions(E).filter((x) => !only || (only.includes(x.a) && only.includes(x.b))), fx: [
    { k: 'hit', t: 2.27, amp: 0.25 }, { k: 'rumble', t: 3.45, dur: 0.55, amp: 1.6, rise: 0.5 }, { k: 'hit', t: 4.0, amp: 1.6, decay: 7 }, { k: 'flash', t: 3.97, amp: 0.9, decay: 13, rise: 0.03 },
    { k: 'hit', t: 5.25, amp: 0.8 }, ...[6.125, 6.25, 6.375].map((t) => ({ k: 'hit', t, amp: 0.22, decay: 16 })), { k: 'hit', t: 7.04, amp: 0.7 }, { k: 'hit', t: 9.0, amp: 0.5 },
    ...[38.5, 39.0, 39.5, 40.0].map((t) => ({ k: 'hit', t, amp: 1.1, decay: 10 })), { k: 'hit', t: 41.42, amp: 0.3 },
  ] });
}
