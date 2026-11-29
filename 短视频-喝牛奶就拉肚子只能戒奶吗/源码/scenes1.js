'use strict';
/* scenes1.js：共用的小工具；开头（早上的厨房，"你"抱着一盒奶，肚子咕噜咕噜："喝牛奶就拉肚子，只能戒奶？"→
   "对，我乳糖不耐受！"→ 盖章"一杯没事" → 浙大的实验：一群健康的人喝不同分量的乳糖，自己不知道是多少 →
   100 个人的小格子：一杯奶的量 3 个闹肚子，四杯 68 个 → 线索："答案藏在你七八岁那年"）；封面。
   前 20 秒切 3 次镜头：暖色厨房 → 亮的实验室 → 深色格子 → 浅色的旧相册。 */

/* ================= 共用 ================= */
function popTag(g, t, t0, x, y, s, px = 36, o = {}) {
  const p = pop(t, t0, .3) * (o.t1 ? clamp((o.t1 - t) / .2) : 1);
  if (p <= 0) return;
  g.save(); g.translate(x, y); g.scale(p, p); ptag(g, 0, 0, s, px, o); g.restore();
}
function popText(g, t, t0, t1, s, x, y, px, col, o = {}) {
  const p = pop(t, t0, .3) * clamp((t1 - t) / .2);
  if (p <= 0) return;
  g.save(); g.translate(x, y); g.scale(p, p);
  ptext(g, s, 0, px * .35, px, col, { align: 'center', ol: o.ol || C.ink, olw: o.olw || 6, sh: 1 });
  g.restore();
}
function source(g, s, x, y, o = {}) { ptext(g, s, x, y, o.px || 22, o.col || '#8A80B0', { align: o.align || 'right' }); }
const PORTRAIT = {
  you: portraitClawd({ scarf: true }),
  youSly: portraitClawd({ scarf: true, eyes: 'squint', mouth: 'smile' }),
  youShock: portraitClawd({ scarf: true, eyes: 'wide', mouth: 'o' }),
  youHappy: portraitClawd({ scarf: true, eyes: 'happy', mouth: 'smile' }),
};
/* 盖章，下面垫一块白底 */
function bigStamp(g, t, t0, x, y, s, o = {}) {
  if (t < t0) return;
  const p = clamp((t - t0) / .25), px = o.px || 84, w = pw(g, s, px) + px * 1.4, h = px * 2;
  g.save(); g.translate(x, y); g.rotate(o.rot ?? -.08); g.globalAlpha *= clamp(p * 3); g.fillStyle = 'rgba(255,255,255,.92)'; g.fillRect(-w / 2, -h / 2, w, h); g.restore();
  stamp(g, x, y, s, p, { px, rot: o.rot ?? -.08, col: o.col });
}
function sparkBurst(g, x, y, t, t0, o = {}) {
  const u = t - t0; if (u < 0 || u > .8) return;
  const n = o.n || 14, r0 = (o.r || 160) * E.out(clamp(u / .5));
  for (let i = 0; i < n; i++) {
    const a = i * TAU / n + t0, r = r0 * (.7 + .3 * hash(i, 3));
    g.fillStyle = `rgba(255,${200 + Math.round(hash(i, 5) * 55)},120,${1 - u / .8})`;
    g.fillRect(Math.round((x + Math.cos(a) * r) / 5) * 5, Math.round((y + Math.sin(a) * r) / 5) * 5, 10, 10);
  }
}
/* 大标题：两行，按整像素上下跳，不缩放、不转 */
function titleBlock(g, t, y0 = 250) {
  const bob = Math.round(Math.sin(t * 4)) * 6;
  g.save(); g.translate(480, y0 + bob);
  ptext(g, '喝牛奶就拉肚子', 0, 24, 72, C.white, { align: 'center', ol: C.ink, olw: 6, sh: 1 });
  ptext(g, '只能戒奶？', 0, 160, 120, C.amber, { align: 'center', ol: C.ink, olw: 10, sh: 1 });
  g.restore();
}
/* 说话的气泡（白底黑边，尾巴指向 (tx, ty)） */
function sayBubble(g, t, t0, x, y, s, tx, ty, o = {}) {
  const p = pop(t, t0, .3) * (o.t1 ? clamp((o.t1 - t) / .2) : 1); if (p <= 0) return;
  const px = o.px || 44, w = pw(g, s, px) + 60, h = px + 50;
  g.save(); g.translate(x, y); g.scale(p, p);
  g.fillStyle = C.ink; g.beginPath(); g.moveTo(-20, h / 2 - 4); g.lineTo(tx - x, ty - y); g.lineTo(20, h / 2 - 4); g.fill();
  pbox(g, -w / 2, -h / 2, w, h, { k: 5, fill: o.fill || '#FFFFFF', shadow: false });
  ptext(g, s, 0, px * .36, px, o.col || C.ink, { align: 'center' });
  g.restore();
}

/* ================= 厨房（开头、攻略、结尾共用） ================= */
function kitchenScene(g, t) {
  const b = pbuf('kitchen', 216, 384); kitchenBG(b, t); blit(g, 'kitchen', 5);
  wallClock(g, 400, 610, 36, 7 * 60 + 30 + t * 2);
}
/* 肚子咕噜：身体下半截的波纹 + "咕噜～" */
function gurgle(g, t, cx, by, k, a = 1) {
  if (a <= 0) return;
  g.save(); g.globalAlpha *= a;
  for (let j = 0; j < 2; j++) for (let i = 0; i < 6; i++) {
    const x = cx - 5 * k + i * 2 * k, y = by - 8 * k + j * 2 * k + Math.round(Math.sin(t * 14 + i + j * 2)) * Math.round(k / 3);
    g.fillStyle = 'rgba(120,40,40,.45)'; g.fillRect(x, y, k, Math.round(k / 3));
  }
  const ph = (t * 1.3) % 1;
  if (ph < .7) ptext(g, '咕噜～', cx + 10 * k, by - 14 * k - Math.round(ph * 40), 48, '#FFFFFF', { align: 'center', ol: C.ink, olw: 6 });
  g.restore();
}

/* ================= 开头 ================= */
function hook(g, t) {
  if (window.COVER) { coverArt(g, t); return; }
  if (t < S('h3') - .25) { hookKitchen(g, t); return; }
  if (t < S('h4') - .25) { hookLab(g, t); return; }
  if (t < S('h5') - .25) { hookChart(g, t); return; }
  hookClue(g, t);
}
/* 厨房："你"抱着一大盒奶，肚子咕噜；盖章以后换成一杯 */
function hookKitchen(g, t) {
  kitchenScene(g, t);
  titleBlock(g, t);
  const ts = S('h2') - .35, cx = 330, by = 1250, k = 15;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(t, t < ts ? { eyes: 'wide', mouth: 'wobble', sweat: Math.floor(t * 3) % 2 === 0 } : { eyes: 'happy', mouth: 'smile', arms: 'upL' }));
  const [hx, hy] = crabPt(cx, by, k, 23, 6);
  if (t < ts) { milkCarton(g, hx + 40, hy + 60, 8); gurgle(g, t, cx, by, k); }
  else {
    milkGlass(g, hx + 40, hy + 50, 8, .85);
    sparkBurst(g, hx + 40, hy - 20, t, ts, { r: 120 });
    if (t > ts + .3) { const p = pop(t, ts + .3, .3); g.save(); g.translate(hx + 130, hy - 60); g.scale(p, p); checkMark(g, -30, -30, 10, C.green); g.restore(); }
  }
  bigStamp(g, t, ts, 470, 700, '一杯没事', { px: 96 });
  dialogBox(g, t, 'd1', PORTRAIT.youShock);
}
/* 实验室：三个健康的志愿者，面前一杯看不出分量的乳糖水、一只呼气袋 */
function hookLab(g, t) {
  const b = pbuf('lab', 216, 384); labBG(b, t); blit(g, 'lab', 5);
  ptext(g, '乳糖实验', 345, 250, 60, C.ink, { align: 'center' });
  ['10 克', '20 克', '40 克'].forEach((s, i) => { const t0 = CH('h3', 1) - .2 + i * .15; if (t > t0) withAlpha(g, clamp((t - t0) / .2), () => ptext(g, s, 140 + i * 160, 350, 44, ['#2E9E5B', '#E58A1F', '#E5322D'][i], { align: 'center' })); });
  if (t > CH('h3', 2) - .2) popText(g, t, CH('h3', 2) - .2, 1e9, '谁喝了多少？', 345, 445, 40, '#4A8EF0', { olw: 4, ol: '#FFFFFF' });
  // 墙上的监测屏：三个人呼气里的氢，一条条曲线
  pbox(g, 130, 560, 420, 250, { k: 6, fill: '#14223A' });
  ptext(g, '呼气测氢', 150, 610, 32, '#9FE3B8');
  const cols = [TONES.green, TONES.purple, TONES.yellow];
  for (let i = 0; i < 3; i++) {
    g.fillStyle = cols[i];
    for (let x = 0; x < 36; x++) { const y = 760 - i * 30 - Math.round((Math.sin(x * .35 + t * 3 + i * 2) * 8 + x * (i + 1) * .6) / 5) * 5; if (150 + x * 10 < 530) g.fillRect(150 + x * 10, y, 10, 10); }
  }
  const xs = [200, 480, 760], q = t > CH('h3', 2) - .2;
  xs.forEach((cx, i) => {
    shadowAt(g, cx, 1220, 10);
    crabAt(g, cx, 1220, 10, person(i + 1, { hat: undefined, arms: 'upR', eyes: q ? 'up' : blinkEyes(t, i + 3), mouth: q ? 'o' : undefined }));
    const [hx, hy] = crabPt(cx, 1220, 10, 23, 0);
    mysteryCup(g, hx + 10, hy + 10, 6);
    if (q) popText(g, t, CH('h3', 2) - .2 + i * .12, 1e9, '?', cx - 30, 930, 84, C.gold, { olw: 7 });
  });
  popTag(g, t, S('h3') + .15, 480, 870, '健康的人', 40, { fill: '#9FE3B8' });
  source(g, '出处：Yang 等，2013，浙江大学邵逸夫医院（60 名健康人，乳糖分量随机、双盲）', 900, 1238, { col: '#6A7A90' });
}
/* 100 个人的小格子：一杯的量 3 个闹肚子，四杯 68 个 */
function hookChart(g, t) {
  bgGrid(g, t, '#1E1A36', 'rgba(255,200,120,.06)');
  const t1 = S('h4') - .2, t2 = CH('h4', 3) - .25;
  // 左：一杯
  withAlpha(g, clamp((t - t1) / .25), () => {
    milkGlass(g, 270, 560, 8, .85);
    ptext(g, '1 杯', 270, 640, 48, '#FFFFFF', { align: 'center' });
    crowdGrid(g, t, 90, 690, 3, CH('h4', 2) - .15, { seed: 3, dur: .5 });
  });
  if (t > CH('h4', 2) - .1) popText(g, t, CH('h4', 2) - .1, 1e9, '3 个', 270, 1050, 84, '#FF5A4F', { olw: 7 });
  // 右：四杯
  // 右边先淡淡地摆着（"4 杯"和 100 个灰的小人），讲到"四杯"再亮起来
  withAlpha(g, .25 + .75 * clamp((t - t2) / .25), () => {
    for (let i = 0; i < 4; i++) milkGlass(g, 590 + i * 65, 560, 6, .85);
    ptext(g, '4 杯', 688, 640, 48, '#FFFFFF', { align: 'center' });
    crowdGrid(g, t, 520, 690, 68, CH('h4', 4) - .15, { seed: 7, dur: .9 });
  });
  if (t > CH('h4', 4) - .1) popText(g, t, CH('h4', 4) - .1, 1e9, '68 个', 688, 1050, 84, '#FF5A4F', { olw: 7 });
  ptext(g, '每 100 个健康的人里，喝完闹肚子的', 480, 470, 36, '#CFC6E8', { align: 'center' });
  if (t > CH('h4', 4) + .4) withAlpha(g, clamp((t - CH('h4', 4) - .4) / .3), () => ptext(g, '（两杯：22 个）', 480, 1140, 32, '#9C93C0', { align: 'center' }));
  source(g, '出处：Yang 等，2013，浙江大学邵逸夫医院', 900, 1238, { col: '#7A7090' });
}
/* 线索：一杯 ✓、四杯 ✗ → 旧相册里八岁的生日 */
function hookClue(g, t) {
  bgPaper(g, '#F6E7C8', 'rgba(150,110,60,.10)');
  const tp = CH('h5', 2) - .25;
  // 一杯 ✓、四杯 ✗；照片出来时往上让
  const sh = t > tp ? E.io(clamp((t - tp) / .4)) : 0;
  g.save(); g.translate(0, -Math.round(sh * 330 / 5) * 5);
  milkGlass(g, 230, 900, 15, .85); checkMark(g, 165, 960, 14, C.green);
  for (let i = 0; i < 4; i++) milkGlass(g, 560 + i * 95, 900, 10, .85);
  const u = clamp((t - S('h5') - .9) / .3);
  if (u > 0) { g.strokeStyle = '#E5322D'; g.lineWidth = 20; g.lineCap = 'square'; g.beginPath(); g.moveTo(520, 700); g.lineTo(520 + 380 * u, 700 + 220 * u); g.moveTo(900, 700); g.lineTo(900 - 380 * u, 700 + 220 * u); g.stroke(); }
  ptext(g, '？', 405, 860, 168, '#9C6A3A', { align: 'center' });
  ptext(g, '1 杯', 230, 1000, 48, '#2E7A3C', { align: 'center' }); ptext(g, '4 杯', 705, 1000, 48, '#E5322D', { align: 'center' });
  g.restore();
  if (t <= tp) return;
  // 旧照片：八岁的生日
  const p = pop(t, tp + .15, .35);
  g.save(); g.translate(480, 1010); g.rotate(-.04); g.scale(p, p);
  g.fillStyle = 'rgba(0,0,0,.2)'; g.fillRect(-300 + 12, -260 + 12, 600, 520);
  g.fillStyle = '#FFFFFF'; g.fillRect(-300, -260, 600, 520);
  g.fillStyle = '#F2C27A'; g.fillRect(-270, -230, 540, 380);
  for (let i = 0; i < 9; i++) { g.fillStyle = ['#FF5A4F', '#FFD34E', '#5EC8FF'][i % 3]; g.beginPath(); g.moveTo(-250 + i * 60, -210); g.lineTo(-220 + i * 60, -210); g.lineTo(-235 + i * 60, -180); g.fill(); }
  crabAt(g, -110, 120, 10, youO(t, { eyes: 'happy', mouth: 'smile' }));
  // 生日帽：一顶条纹尖帽
  for (let j = 0; j < 6; j++) { g.fillStyle = j % 2 ? '#FFD34E' : '#FF5A4F'; g.fillRect(-110 - (6 - j) * 6, -40 - (j + 1) * 12, (6 - j) * 12, 12); }
  g.fillStyle = '#FFFFFF'; g.fillRect(-116, -124, 12, 12);
  // 蛋糕，蜡烛是"8"
  g.fillStyle = C.ink; g.fillRect(40, 30, 200, 100); g.fillStyle = '#FFF4DF'; g.fillRect(45, 35, 190, 90); g.fillStyle = '#FF9DB5'; g.fillRect(45, 35, 190, 25);
  for (let i = 0; i < 6; i++) { g.fillStyle = '#FF5A4F'; g.fillRect(60 + i * 30, 80, 10, 10); }
  ptext(g, '8', 140, 15, 72, '#4A8EF0', { align: 'center', ol: '#FFFFFF', olw: 6 });
  const fl = Math.floor(t * 8) % 2; g.fillStyle = '#FFD34E'; g.fillRect(132, -55 - fl * 5, 14, 18);
  // 角落里，一个拿剪刀的小工背着包往外走（伏笔）
  if (t > tp + .8) { g.save(); g.globalAlpha *= .9; worker(g, t, 215 - Math.round(Math.min(1, (t - tp - .8) / 2) * 30 / 5) * 5, -110, 4, { mode: 'off' }); g.restore(); }
  ptext(g, '七八岁那年', 0, 215, 44, '#6A4A2A', { align: 'center' });
  g.restore();
}

/* ================= 封面（单独构图，不带字幕） ================= */
function coverArt(g, t) {
  const T = 1.6;
  kitchenScene(g, T);
  titleBlock(g, T, 300);
  bigStamp(g, 1, 0, 470, 690, '一杯没事', { px: 96 });
  const cx = 300, by = 1180, k = 15;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(T, { eyes: 'happy', mouth: 'smile', arms: 'upL' }));
  const [hx, hy] = crabPt(cx, by, k, 23, 6);
  milkGlass(g, hx + 40, hy + 50, 8, .85); checkMark(g, hx + 100, hy - 90, 10, C.green);
  // 下面三分之一：一杯 3 个 vs 四杯 68 个（主页按 3:4 裁到 y 1680，整块都在里面）
  g.fillStyle = 'rgba(30,26,54,.92)'; g.fillRect(60, 1230, 840, 440);
  ptext(g, '每 100 个人里，闹肚子的：', 480, 1290, 32, '#CFC6E8', { align: 'center' });
  prich(g, '1 杯：{3 个}', 270, 1360, 44, '#FFFFFF', '#FF5A4F', { align: 'center' });
  prich(g, '4 杯：{68 个}', 688, 1360, 44, '#FFFFFF', '#FF5A4F', { align: 'center' });
  crowdGrid(g, 5, 90, 1390, 3, 0, { seed: 3, pitchY: 27 }); crowdGrid(g, 5, 520, 1390, 68, 0, { seed: 7, pitchY: 27 });
}
