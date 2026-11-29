'use strict';
/* scenes2.js：剪刀（小肠里拿剪刀的乳糖酶把"手拉手的两颗糖"剪开才吸收 → 婴儿靠喝奶活，剪刀天天上班，断了奶慢慢下班 →
   中国的孩子：到七八岁，10 个里差不多 9 个下了班 → 原始人断了奶一辈子不喝奶 → 剪不开的糖滑进大肠，细菌开饭、放气：胀、咕噜、拉 →
   现在到处是奶，你的肠胃没坏，它只是还守着原始人的规矩）；欧洲（一桶桶喝也没事的人：剪刀不下班的突变 →
   不是喝奶喝出来的：陶罐里的奶渍几千年都有，基因一直很少 → 饥荒和瘟疫：饿得只能喝奶时，喝了就拉会要命）。 */

/* 肠子的一个圆窗（从身体外面看进去）：(x, y) 中心、r 半径；colon 是大肠 */
function gutWindow(g, t, x, y, r, fn, o = {}) {
  pixOval(g, x, y, r + 14, r + 14, 5, C.ink);
  clipOval(g, x, y, r, r, () => {
    const b = pbuf(o.colon ? 'colonW' : 'gutW', 216, 384); gutBG(b, t, { colon: o.colon });
    g.save(); g.imageSmoothingEnabled = false; g.drawImage(b.canvas, 0, 0, 216, 384, x - 540, y - 960 + (o.dy || 0), 1080, 1920); g.restore();
    fn && fn();
    if (o.dim) { g.fillStyle = `rgba(20,16,40,${o.dim})`; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
  });
  pixRing(g, x, y, r + 6, r + 6, 10, 5, '#FFFFFF', '#DDE6F0');
}

/* ================= 剪刀 ================= */
function scissors(g, t) {
  if (t < S('n2') - .25) { gutSnip(g, t); return; }
  if (t < CH('n2', 4) - .25) { babyShot(g, t); return; }
  if (t < S('n3') - .25) { kidsShot(g, t); return; }
  if (t < S('n4') - .25) { caveShot(g, t); return; }
  if (t < S('n5') - .25) { colonShot(g, t); return; }
  storeShot(g, t);
}
/* 小肠里：乳糖一对对从左边流过来，剪刀工剪开，两颗糖往上穿过肠壁进血管 */
function gutSnip(g, t) {
  const b = pbuf('gut', 216, 384); gutBG(b, t); blit(g, 'gut', 5);
  const tw = CH('n1', 2) - .25, sx = 640, fy = 930;
  for (let i = 0; i < 6; i++) {
    const x = ((t - SS('scissors')) * 170 + i * 270) % 1620 - 200, yy = fy + Math.round(Math.sin(t * 3 + i) * 2) * 5;
    if (t < tw || x < sx + 20) { lactose(g, x, yy, 8, 0, { face: true }); continue; }
    const u = clamp((x - sx - 20) / 80), rise = clamp((x - sx - 110) / 280);
    if (rise <= 0) lactose(g, x, fy, 8, u, { face: true });
    else {
      const y = lerp(fy, 330, E.in(rise));
      pixOval(g, x - 50, y, 32, 32, 8, C.ink); pixOval(g, x - 50, y, 24, 24, 8, '#FFFFFF');
      pixOval(g, x + 50, y + 30, 32, 32, 8, C.ink); pixOval(g, x + 50, y + 30, 24, 24, 8, '#FFE9A0');
    }
  }
  if (t > tw) {
    const p = E.out(clamp((t - tw) / .4)), wy = 1240 + Math.round((1 - p) * 300 / 5) * 5;
    crabAt(g, 440, wy, 15, { col: '#5DB0A0', hat: 'hard', arms: 'upR', eyes: blinkEyes(t, 9), mouth: 'smile' });
    scissorsIcon(g, sx - 30, fy + Math.round((wy - 1240) / 5) * 5, 8, (Math.sin(t * 10) + 1) / 2);
    popTag(g, t, tw + .2, 730, 1150, '乳糖酶', 40, { fill: '#9FE3B8' });
  }
  popTag(g, t, CH('n1', 1) - .2, 330, 760, '乳糖：两颗糖手拉手', 40, { fill: C.gold });
  if (t > CH('n1', 3) - .25) popTag(g, t, CH('n1', 3) - .25, 800, 520, '吸收 ✓', 44, { fill: '#9FE3B8' });
  popTag(g, t, SS('scissors') + .1, 480, 230, '你的小肠里', 40, { fill: '#FFFFFF' });
}
/* 婴儿：一天天长大，日历翻页；肚子的圆窗里剪刀工天天上班，断奶以后背包下班 */
function babyShot(g, t) {
  bgPaper(g, '#E6F2FA', 'rgba(110,150,200,.12)');
  const t0 = S('n2') - .25, t1 = CH('n2', 4) - .25, tw = CH('n2', 2) - .2, toff = CH('n2', 3) - .25;
  const age = Math.min(8, Math.floor(lerp(0, 9, clamp((t - t0) / (t1 - t0 - .3)))));
  // 墙上的身高尺、挂着的风铃、地上的积木
  g.fillStyle = '#FFFFFF'; g.fillRect(70, 520, 60, 640); g.fillStyle = C.ink; for (let y = 540; y < 1160; y += 40) g.fillRect(70, y, y % 120 === 60 ? 34 : 18, 5);
  for (let i = 0; i < 4; i++) { const x = 200 + i * 60, y = 520 + Math.round(Math.sin(t * 2 + i) * 2) * 5; g.fillStyle = '#9AA8B8'; g.fillRect(x + 2, 470, 3, y - 470); pixStar(g, x, y + 10, 4, ['#FFD34E', '#FF9DB5', '#9FE3B8', '#5EC8FF'][i]); }
  [[150, 1220, '#FF5A4F'], [200, 1220, '#4A8EF0'], [175, 1180, '#FFD34E']].forEach(([x, y, c]) => { g.fillStyle = C.ink; g.fillRect(x - 25, y - 45, 50, 45); g.fillStyle = c; g.fillRect(x - 20, y - 40, 40, 35); });
  // 日历
  pbox(g, 330, 230, 300, 230, { k: 6, fill: '#FFFFFF' }); g.fillStyle = '#FF5A4F'; g.fillRect(336, 236, 288, 56);
  ptext(g, '年龄', 480, 278, 36, '#FFFFFF', { align: 'center' }); ptext(g, `${age} 岁`, 480, 410, 96, C.ink, { align: 'center' });
  // "你"：小时候抱着奶瓶，断奶以后奶瓶飞走
  const cx = 330, by = 1220;
  crabAt(g, cx, by, 10, youO(t, t < tw ? { hat: 'night', eyes: 'happy', mouth: 'smile' } : { eyes: blinkEyes(t, 1) }));
  if (t < tw + .5) {
    const fly = clamp((t - tw) / .5), [hx, hy] = crabPt(cx, by, 10, 23, 6);
    g.save(); g.translate(hx + 30 + fly * 260, hy + 10 - fly * 300); g.rotate(fly * 3);
    milkGlass(g, 0, 40, 6, .8); g.fillStyle = '#FFB547'; g.fillRect(-15, -45, 30, 20); g.fillStyle = '#F2C27A'; g.fillRect(-8, -60, 16, 16);
    g.restore();
  }
  if (t > tw) popTag(g, t, tw, 330, 900, '断奶', 44, { fill: '#FF8A7A' });
  gutWindow(g, t, 700, 900, 200, () => {
    const off = t > toff, walk = off ? clamp((t - toff - .3) / 1.4) : 0;
    for (let i = 0; i < 3; i++) { const x = 520 + ((t * 120 + i * 140) % 380); lactose(g, x, 830, 4, !off && x > 650 ? clamp((x - 650) / 60) : 0); }
    worker(g, t, 650 + Math.round(walk * 300 / 5) * 5, 1060, 10, { mode: off ? 'off' : 'work', flip: off });
  }, { dim: t > toff ? .35 * clamp((t - toff - .8) / .8) : 0 });
  popTag(g, t, CH('n2', 1) - .2, 700, 650, t > toff ? '下班啦～' : '上班中', 40, { fill: t > toff ? '#FFD34E' : '#9FE3B8' });
}
/* 中国的孩子：两排小人，头上的剪刀灰了就是下班了 */
function kidsShot(g, t) {
  bgPaper(g, '#FFF6E2', 'rgba(200,160,90,.12)');
  const t0 = CH('n2', 4) - .25, t2 = CH('n2', 5) - .2, toff2 = CH('n2', 7) - .3;
  pbox(g, 60, 220, 840, 120, { k: 6, fill: '#3E7D5A' });
  ptext(g, '中国的孩子：剪刀还在上班吗？', 480, 298, 44, '#FFFFFF', { align: 'center' });
  ptext(g, '3～5 岁', 70, 455, 44, C.ink); ptext(g, '10 个里不到 4 个下班', 890, 455, 36, '#9C6A3A', { align: 'right' });
  kidsRow(g, t, 160, 610, 5, 0, t0 + .4, { k: 5, pitch: 160, offs: [0, 1, 0, 0, 1] });
  kidsRow(g, t, 160, 750, 5, 0, t0 + .5, { k: 5, pitch: 160, offs: [1, 0, 0, 1, 0], seed: 2 });
  if (t > t2) withAlpha(g, clamp((t - t2) / .25), () => {
    ptext(g, '7～8 岁', 70, 870, 44, C.ink);
    kidsRow(g, t, 160, 1020, 5, 0, toff2, { k: 5, pitch: 160, offs: [1, 1, 1, 0, 1], seed: 3 });
    kidsRow(g, t, 160, 1160, 5, 0, toff2 + .2, { k: 5, pitch: 160, offs: [1, 1, 1, 1, 1], seed: 4 });
  });
  if (t > toff2 + .6) popText(g, t, toff2 + .6, 1e9, '差不多 9 个', 680, 860, 48, '#E5322D', { olw: 5, ol: '#FFFFFF' });
  source(g, '出处：Yang 等，2000，中国预防医学科学院（四个大城市 1168 个孩子）', 900, 1238, { col: '#9C8A6A' });
}
/* 原始人：断了奶，一辈子再没喝过奶；肚子里的剪刀工在打盹 */
function caveShot(g, t) {
  const b = pbuf('cave', 216, 384); caveBG(b, t); blit(g, 'cave', 5);
  const cx = 300, by = 1250;
  shadowAt(g, cx, by, 15);
  const chew = Math.floor(t * 4) % 2;
  crabAt(g, cx, by, 15, cavemanO(t, { mouth: chew ? 'chew' : 'smile', arms: 'upR' }));
  const [hx, hy] = crabPt(cx, by, 15, 23, 0);
  drumstick(g, hx + 30, hy - 30, 8);
  crabAt(g, 640, by, 10, cavemanO(t, { eyes: blinkEyes(t, 6), col: '#D9A07A' }), true);
  popTag(g, t, S('n3') - .1, 300, 880, '原始人', 40, { fill: '#FFD34E' });
  if (t > CH('n3', 1) - .2) sayBubble(g, t, CH('n3', 1) - .2, 540, 560, '奶？小娃娃才喝！', 360, 820, { px: 48 });
  if (t > CH('n3', 2) - .25) {
    const p = pop(t, CH('n3', 2) - .25, .35);
    g.save(); g.translate(720, 860); g.scale(p, p); g.translate(-720, -860);
    gutWindow(g, t, 720, 860, 140, () => worker(g, t, 720, 960, 10, { mode: 'sleep', crab: { hat: 'bone' } }));
    g.restore();
    popTag(g, t, CH('n3', 2), 720, 1050, '剪刀：没活干', 36, { fill: '#C9B8FF' });
  }
}
/* 大肠：剪不开的糖滑进来，细菌围上去吃，冒气泡 → 胀、咕噜、拉 */
function colonShot(g, t) {
  const b = pbuf('colon', 216, 384); gutBG(b, t, { colon: true });
  const t0 = S('n4') - .25, te = CH('n4', 2) - .25, tg = CH('n4', 3) - .25;
  const swell = t > tg ? 1 + .04 * (Math.sin(t * 6) + 1) / 2 * clamp((t - tg) / .5) : 1;   // 只往大里鼓，不缩（缩了会露黑边）
  g.save(); g.translate(540, 900); g.scale(swell, swell); g.translate(-540, -900); blit(g, 'colon', 5); g.restore();
  for (let i = 0; i < 5; i++) {
    const x = ((t - t0) * 170 + i * 260) % 1300 - 150, y = 860 + Math.round(Math.sin(t * 2 + i * 2) * 30 / 5) * 5;
    if (!(t > te && x > 260 + i * 90)) lactose(g, x, y, 8, 0, { face: true });
  }
  for (let i = 0; i < 8; i++) {
    const top = i % 2, bx = 130 + Math.floor(i / 2) * 230 + (top ? 100 : 0), by = top ? 600 : 1120;
    const lean = t > te ? Math.round((Math.sin(t * 3 + i) * 3 + (top ? 8 : -8) * clamp((t - te) / .5))) * 5 : 0;
    bacterium(g, t, bx, by + lean, 10, i, { eat: t > te, full: t > tg, r: 4 });
    if (t > tg) for (let j = 0; j < 2; j++) { const u = (t * .8 + i * .13 + j * .5) % 1; gasBubble(g, bx + Math.sin(t * 4 + i + j) * 30, by - 60 - u * 320, 20 + j * 12, 1 - u); }
  }
  popTag(g, t, t0 + .1, 480, 230, '大肠', 44, { fill: '#FFFFFF' });
  if (t > te) popTag(g, t, te, 300, 420, '细菌：开饭啦！', 40, { fill: '#9FE3B8' });
  [[CH('n4', 4) - .15, '胀！', 230, 980], [MK('n4', 0) - .15, '咕噜！', 480, 1000], [MK('n4', 1) - .15, '拉！', 740, 980]].forEach(([ts, s, x, y]) => {
    if (t > ts) popText(g, t, ts, 1e9, s, x, y + Math.round(Math.sin(t * 9 + x) * 2) * 5, 96, '#FFD34E', { olw: 8 });
  });
}
/* 便利店：奶茶、拿铁、早餐奶一样样摆满；"你"拿着奶茶走过，肚子的圆窗里剪刀工还戴着原始人的骨头 */
function storeShot(g, t) {
  const b = pbuf('store', 216, 384); storeBG(b, t); blit(g, 'store', 5);
  ptext(g, '24h 便利店', 540, 152, 48, '#FFFFFF', { align: 'center' });
  const marks = [CH('n5', 1) - .15, MK('n5', 0) - .15, MK('n5', 1) - .15, CH('n5', 2) - .15];
  const shelves = [365, 645, 925], draws = [teaCup, latte, boxMilk];
  for (let s = 0; s < 3; s++) for (let i = 0; i < 5; i++) {
    const ts = marks[s] + i * .06, extra = marks[3] + (s * 5 + i) * .03;
    if (t < ts && t < extra) continue;
    const kind = t > ts ? s : (s + i) % 3, p = pop(t, Math.min(ts, extra), .25), x = 130 + i * 175, y = shelves[s];
    g.save(); g.translate(x, y); g.scale(p, p);
    if (kind === 2 && i % 2) milkCarton(g, 0, 0, 7); else draws[kind](g, 0, 0, 8, ['#FF8A5C', '#5EC8FF', '#9FE3B8'][i % 3]);
    g.restore();
    // 价签
    g.fillStyle = '#FFD34E'; g.fillRect(x - 40, y + 6, 80, 26); ptext(g, '¥' + (5 + (s * 5 + i) % 9), x, y + 28, 24, C.ink, { align: 'center' });
  }
  if (t > marks[3]) popTag(g, t, marks[3], 480, 465, '到处都是奶', 44, { fill: C.gold });
  const tc = CH('n5', 3) - .3;
  if (t > tc) {
    const w = E.out(clamp((t - tc) / .6)), cx = Math.round(lerp(-200, 260, w) / 5) * 5;
    crabAt(g, cx, 1250, 15, youO(t, { legs: w < 1 ? walkLegs(t, 10) : 0, eyes: t > CH('n5', 4) - .2 ? 'happy' : 'n' }));
    const [hx, hy] = crabPt(cx, 1250, 15, 23, 6); teaCup(g, hx + 30, hy + 50, 6);
    if (t > CH('n5', 4) - .3) {
      const p = pop(t, CH('n5', 4) - .3, .35);
      g.save(); g.translate(690, 1010); g.scale(p, p); g.translate(-690, -1010);
      gutWindow(g, t, 690, 1010, 150, () => worker(g, t, 690, 1110, 10, { mode: 'cave' }));
      g.restore();
      popTag(g, t, CH('n5', 4) - .1, 690, 820, '原始人的规矩：断奶就下班', 32, { fill: '#FFD34E' });
    }
  }
}

/* ================= 欧洲：剪刀不下班的突变，是饥荒和瘟疫逼出来的 ================= */
function europe(g, t) {
  if (t < S('e2') - .25) { pastureShot(g, t); return; }
  if (t < CH('e2', 3) - .25) { potsShot(g, t); return; }
  famineShot(g, t);
}
const EURO = { col: '#E8B4A0', hat: 'straw' };
function pastureShot(g, t) {
  const b = pbuf('past', 216, 384); pastureBG(b, t); pspr(b, COW(), 120, 214); pspr(b, COW(), 10, 226, true); blit(g, 'past', 5);
  const cx = 300, by = 1250;
  shadowAt(g, cx, by, 15);
  crabAt(g, cx, by, 15, Object.assign({}, EURO, { eyes: 'happy', mouth: 'o', arms: 'up' }));
  // 举起木桶往嘴里倒：一道奶流进嘴里
  g.save(); g.translate(cx + 40, 930); g.rotate(-.55); bucket(g, 0, 40, 10); g.restore();
  const wob = Math.round(Math.sin(t * 20)) * 5;
  g.fillStyle = '#FFFFFF'; g.fillRect(cx - 5 + wob, 960, 22, 140); g.fillStyle = '#E6EEF5'; g.fillRect(cx - 5 + wob, 960, 6, 140);
  for (let i = 0; i < 3; i++) { const u = (t * 2 + i / 3) % 1; g.fillStyle = '#FFFFFF'; g.fillRect(cx + 30 + i * 20, 1110 + Math.round(u * 60 / 5) * 5, 10, 10); }
  popTag(g, t, SS('europe') + .1, 480, 230, '一桶桶喝，都没事', 40, { fill: '#FFFFFF' });
  if (t > CH('e1', 2) - .25) {
    const p = pop(t, CH('e1', 2) - .25, .35);
    g.save(); g.translate(720, 600); g.scale(p, p); dnaIcon(g, -10, -110, 10, t); g.restore();
    popTag(g, t, CH('e1', 2) - .1, 720, 780, '欧洲人的突变', 40, { fill: '#FF9DB5' });
  }
  if (t > CH('e1', 3) - .25) {
    const p = pop(t, CH('e1', 3) - .25, .35);
    g.save(); g.translate(720, 1040); g.scale(p, p); g.translate(-720, -1040);
    gutWindow(g, t, 720, 1040, 140, () => { worker(g, t, 720, 1140, 10, { mode: 'work' }); });
    g.restore();
    popTag(g, t, CH('e1', 3), 720, 1220, '剪刀不下班', 40, { fill: '#9FE3B8' });
  }
}
/* 陶罐上的奶渍几千年一直有，能喝奶的基因一直很少 */
function potsShot(g, t) {
  bgPaper(g, '#F4E4C4', 'rgba(150,110,60,.12)');
  const t0 = S('e2') - .25, tl = CH('e2', 1) - .2;
  pbox(g, 60, 300, 840, 800, { k: 6, fill: '#FFF6E2' });
  ptext(g, '欧洲，过去几千年', 480, 380, 44, C.ink, { align: 'center' });
  g.fillStyle = C.ink; g.fillRect(110, 1000, 740, 6);
  ptext(g, '很久以前', 110, 1060, 32, '#6A4A2A'); ptext(g, '现在', 850, 1060, 32, '#6A4A2A', { align: 'right' });
  for (let i = 0; i < 7; i++) { const ts = t0 + .2 + i * .1; if (t > ts) { const p = pop(t, ts, .25); g.save(); g.translate(150 + i * 110, 990); g.scale(p, p); pot(g, 0, 0, 9); g.restore(); } }
  if (t > t0 + .4) popTag(g, t, t0 + .4, 480, 470, '陶罐里有奶渍：一直在喝奶', 36, { fill: '#FFFFFF' });
  if (t > tl) {
    const u = clamp((t - tl) / 1.2);
    g.strokeStyle = '#E5322D'; g.lineWidth = 12; g.lineCap = 'square'; g.beginPath();
    const n = Math.round(62 * u);
    for (let i = 0; i <= n; i++) { const x = 110 + i * 12, f = i / 62, y = 880 - (f < .8 ? f * 30 : 24 + (f - .8) * 1500); i ? g.lineTo(x, y) : g.moveTo(x, y); }
    g.stroke();
    popTag(g, t, tl + .2, 400, 790, '能喝奶的基因：一直很少', 36, { fill: '#FF9DB5' });
    if (u > .95) popText(g, t, tl + 1.2, 1e9, '？', 790, 640, 96, '#E5322D', { olw: 6, ol: '#FFFFFF' });
  }
  source(g, '出处：Evershed 等，2022，《自然》（550 多处遗址、约 7000 块陶片上的奶渍，加上古人的 DNA）', 900, 1238, { col: '#9C8A6A' });
}
/* 饥荒和瘟疫：两个人都只能喝奶；剪刀下班的那个拉肚子倒下，剪刀不下班的那个撑过去 */
function famineShot(g, t) {
  const t0 = CH('e2', 3) - .25, f = clamp((t - t0) / .8);
  const b = pbuf('fam', 216, 384); pastureBG(b, t, { famine: .4 + .6 * f }); blit(g, 'fam', 5);
  if (Math.floor(t * 1.3) % 4 === 0 && (t * 1.3) % 1 < .12) { g.fillStyle = 'rgba(255,255,255,.35)'; g.fillRect(0, 0, W, H); }
  popTag(g, t, t0 + .05, 300, 330, '饥荒', 48, { fill: '#C9B8A0' });
  if (t > t0 + .5) {
    popTag(g, t, t0 + .5, 660, 330, '瘟疫', 48, { fill: '#9FE3B8' });
    for (let i = 0; i < 5; i++) bacterium(g, t, 560 + i * 60, 470 + (i % 2) * 50, 3, i + 3, { col: '#6FAE6A' });
  }
  const tl = CH('e2', 5) - .2, tdie = CH('e2', 6) - .2;
  // 左：剪刀下班的人
  const dead = t > tdie;
  crabAt(g, 280, 1250, 15, Object.assign({}, EURO, { col: dead ? '#9A96A8' : EURO.col, eyes: dead ? 'shut' : (t > tl ? 'wide' : 'n'), mouth: t > tl ? 'wobble' : 'o', sweat: t > tl && !dead }));
  const sip = t > CH('e2', 4) - .2 ? Math.round(Math.abs(Math.sin(t * 4)) * 4) * 5 : 0;
  bucket(g, 280, 1250 - sip, 7);
  if (t > tl) popText(g, t, tl, 1e9, '拉！', 280, 900, 84, '#FFD34E', { olw: 7 });
  if (dead) { g.strokeStyle = '#E5322D'; g.lineWidth = 18; const p = clamp((t - tdie) / .3); g.beginPath(); g.moveTo(160, 960); g.lineTo(160 + 240 * p, 960 + 240 * p); g.moveTo(400, 960); g.lineTo(400 - 240 * p, 960 + 240 * p); g.stroke(); }
  // 右：剪刀不下班的人
  crabAt(g, 700, 1250, 15, Object.assign({}, EURO, { col: '#D9A07A', eyes: blinkEyes(t, 8), mouth: dead ? 'smile' : undefined }), true);
  bucket(g, 700, 1250 - sip, 7);
  // 头上的剪刀：左边的灰了（下班），右边的还在剪
  scissorsIcon(g, 240, 780, 7, .1, { col: '#6E6880', ring: '#6E6880' }); ptext(g, 'z', 330, 760, 36, '#E8DCC8');
  scissorsIcon(g, 660, 780, 7, (Math.sin(t * 9) + 1) / 2);
  if (dead) popTag(g, t, tdie + .2, 700, 900, '撑过去了', 36, { fill: '#9FE3B8' });
  source(g, '出处：Evershed 等，2022，《自然》', 900, 1238, { col: '#E8DCC8' });
}
