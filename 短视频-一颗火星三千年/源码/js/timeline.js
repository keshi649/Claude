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
  relief: 'p2_relief.webp', gold: 'p2_gold.webp', relief_d: 'p2_relief_d.png', wide: 'p1_wide.webp', wide_b: 'p1_wide_b.webp', wide_d: 'p1_wide_d.png',
  army: 'p4_army.webp', army_d: 'p4_army_d.png', faces: 'p4c_faces.webp', faces_d: 'p4c_faces_d.png', faces_w: 'p4c_faces_w.png', pit: 'p4b_side.webp',
  mural: 'p5_mural.webp', mural2: 'p5b_mural.webp', deer: 's_deer.webp', apsara1: 's_apsara1.webp', apsara2: 's_apsara2.webp', clouds: 's_clouds.webp', lotus: 's_lotus.webp', instr: 's_instr.webp',
  pat: 'p7_pattern.webp', study: 'p8_study.webp', study_b: 'p8_study_b.webp', bwdragon: 'p7_dragon.webp',
  jiang: 'p6_wide.webp', peakA: 's_peakA.webp', peakB: 's_peakB.webp', peakC: 's_peakC.webp', crane: 's_crane.webp', boat: 's_boat.webp', wave: 's_wave.webp',
  screen: 'p_puppet.webp', pupmon: 's_pupmon.webp', monkey: 's_monkey2.webp',
  print: 'p10_print.webp', night: 'p9_night.webp', city: 'p9b_sky.webp', fish: 's_fish.webp',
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
