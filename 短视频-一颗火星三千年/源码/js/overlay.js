// 最上面一层平面：右上角水印、每个朝代的小红印、年画上的落款、片尾“甜菜 出品”
import { clamp, lerp, smooth, easeOut, easeIn, backOut, inv, rng } from './util.js';
export const SEALS = [[2.55, 1.35, '商'], [5.0, 1.5, '秦'], [9.0, 1.6, '唐'], [14.5, 1.7, '宋'], [20.75, 1.6, '明'], [26.0, 1.6, '清'], [30.75, 1.6, '今']]; // 时刻、停多久、字
const PXS = 4;
function sealImg(txt, size, seed, vertical = false) { // 朱文印：四边磕碰、印泥不匀，字是留白
  const n = txt.length, w = size, h = vertical ? size * 1.72 : size, c = document.createElement('canvas'); c.width = w * PXS * 1.2; c.height = h * PXS * 1.2; const g = c.getContext('2d'), R = rng(seed); g.scale(PXS, PXS); g.translate(w * 0.1, h * 0.1);
  g.fillStyle = '#b3221a'; g.beginPath(); const N = 26, e = 0.020 * size; const P = []; for (let i = 0; i < N; i++) P.push([(w * i) / N, R() * e]); for (let i = 0; i < N; i++) P.push([w - R() * e, (h * i) / N]); for (let i = N; i > 0; i--) P.push([(w * i) / N, h - R() * e]); for (let i = N; i > 0; i--) P.push([R() * e, (h * i) / N]); P.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill();
  g.strokeStyle = '#f7e9d2'; g.lineWidth = size * 0.028; g.strokeRect(size * 0.075, size * 0.075, w - size * 0.15, h - size * 0.15); g.fillStyle = '#f7e9d2'; g.textAlign = 'center'; g.textBaseline = 'middle'; const fs = size * (vertical ? 0.66 : 0.70); g.font = `900 ${fs}px Seal`; [...txt].forEach((ch, i) => g.fillText(ch, w / 2, vertical ? h * (0.285 + 0.43 * i) + size * 0.02 : h / 2 + size * 0.02));
  g.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 90 * (vertical ? 1.6 : 1); i++) { g.globalAlpha = 0.25 + 0.6 * R(); g.beginPath(); g.arc(R() * w, R() * h, (0.004 + 0.012 * R() * R()) * size, 0, 7); g.fill(); } return Object.assign(c, { W: w * 1.2, H: h * 1.2 });
}
export async function makeOverlay() {
  await Promise.all([document.fonts.load('900 90px Seal', '商秦唐宋明清今甜菜'), document.fonts.load('90px Kai', '甜菜出品'), document.fonts.load('90px Wei', '画面素材、配乐由 AI 生成·动作音效代码合成')]);
  const im = SEALS.map(([, , c], i) => sealImg(c, 104, 11 + i)), sign = sealImg('甜菜', 92, 77, true);
  const stamp = (g, img, x, y, a, out, rot) => { // a：盖下去多久了；out：剩多久
    if (a < -0.10 || out < 0) return; const d = inv(-0.10, 0, a), k = a < 0 ? lerp(2.1, 0.94, easeIn(d, 1.8)) : lerp(0.94, 1, easeOut(inv(0, 0.10, a), 2)); g.save(); g.globalAlpha = (a < 0 ? 0.55 * d : 1) * smooth(0, 0.22, out) * 0.95; g.translate(x, y); g.rotate(rot); g.scale(k, k); if (a < 0) { g.shadowColor = 'rgba(0,0,0,.5)'; g.shadowBlur = 40 * (1 - d) + 6; g.shadowOffsetY = 26 * (1 - d); } g.drawImage(img, -img.W / 2, -img.H / 2, img.W, img.H); g.restore(); };
  return (g, t) => {
    // 水印
    g.save(); g.font = '46px Kai'; g.textAlign = 'right'; g.textBaseline = 'middle'; g.shadowColor = 'rgba(0,0,0,.65)'; g.shadowBlur = 8; g.shadowOffsetY = 1; g.fillStyle = 'rgba(255,248,232,.78)'; g.fillText('甜菜', 1868, 58); g.restore();
    SEALS.forEach(([T, d], i) => stamp(g, im[i], 158, 918, t - T, T + d - t, [-0.03, 0.025, -0.02, 0.03, -0.025, 0.02, -0.03][i]));
    stamp(g, sign, 1598, 850, t - 40.5, 41.86 - t, 0.02);
    // 片尾：竖着写在光里
    const a = smooth(43.75, 44.15, t) * (1 - smooth(45.0, 45.35, t)); if (a > 0) { g.save(); g.globalAlpha = a; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = 'rgba(30,12,0,.75)'; g.shadowBlur = 18; g.fillStyle = '#fff1d2'; g.font = '104px Kai'; const x = 1560, dy = 10 * (1 - smooth(43.75, 44.3, t)); [...'甜菜'].forEach((c, i) => g.fillText(c, x, 330 + i * 116 + dy)); g.font = '76px Kai'; [...'出品'].forEach((c, i) => g.fillText(c, x - 4, 590 + i * 86 + dy)); g.globalAlpha = a * 0.72; g.shadowBlur = 10; g.font = '27px Wei'; g.fillText('画面素材、配乐由 AI 生成  ·  动作、音效由代码合成', 960, 1006); g.restore(); }
  };
}
