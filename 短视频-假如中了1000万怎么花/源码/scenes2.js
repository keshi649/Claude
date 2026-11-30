'use strict';
/* scenes2.js：钱能买来快乐吗（软木板上钉满"中了大奖反而更不幸"的传闻 → 瑞典的雪夜：几千个中过大奖的人，有的已经 20 多年 →
   方格纸上的图：每天开不开心差不多，"日子过得怎么样"中了大奖的更满意、20 多年都没退 → 快乐商店：钱能买快乐，关键是买什么）；
   加拿大的实验（办公室里给上班族发钱，连着两个周末 → 左右两半：一个周末买东西，一个周末买时间 → 买时间的那天更开心、没那么赶）；
   时间格子（"赶"的仪表盘；你的一天一格一格被杂事小怪吃掉；买东西格子一格没多，买时间是把格子抢回来）。 */

/* ================= 钱能买来快乐吗 ================= */
function sweden(g, t) {
  if (t < S('s2') - .25) { rumorShot(g, t); return; }
  if (t < S('s3') - .25) { snowShot(g, t); return; }
  if (t < S('s4') - .25) { chartShot(g, t); return; }
  shopShot(g, t);
}
/* 软木板：钉满了"中了大奖，反而更不幸？"的传闻；下面一个戴礼帽的有钱人，头顶一片乌云在下雨 */
function rumorShot(g, t) {
  const b = pbuf('cork', 216, 384); corkBG(b, t); blit(g, 'cork', 5);
  const t1 = CH('s1', 1) - .2, t2 = CH('s1', 2) - .25, t3 = CH('s1', 3) - .25;
  // 先问："钱 → 快乐？"
  const pq = pop(t, SS('sweden') + .1, .35);
  if (pq > 0) {
    g.save(); g.translate(480, 330); g.scale(pq, pq);
    pbox(g, -330, -90, 660, 180, { k: 6, fill: '#FFF8E6', rim: '#F4E9D8' });
    banknote(g, -200, 0, 7); pixArrow(g, -110, 0, 30, 0, 10, '#6A4A2A', 1); iconHeart(g, 110, 0, 12, '#FF5A6E');
    ptext(g, '？', 240, 40, 120, '#E5322D', { align: 'center' });
    g.restore();
  }
  // 传闻的剪报，一张张钉上去，红线连着
  const clips = [
    [t2, 270, 600, 380, 230, ['中了大奖', '反而更惨？'], -.06],
    [t2 + .35, 690, 570, 340, 200, ['彩票诅咒！'], .05],
    [t3, 250, 830, 320, 190, ['暴富=灾难？'], .04],
    [t3 + .3, 710, 820, 340, 210, ['中奖以后', '众叛亲离？'], -.05],
  ];
  const pins = [];
  clips.forEach(([t0, x, y, w, h, ls, r]) => { const p = pop(t, t0, .3); if (p <= 0) return; g.save(); g.translate(x, y); g.scale(p, p); newsClip(g, 0, 0, w, h, ls, r); g.restore(); pins.push([x, y - h / 2]); });
  g.strokeStyle = '#D9332B'; g.lineWidth = 6;
  for (let i = 1; i < pins.length; i++) { g.beginPath(); g.moveTo(pins[i - 1][0], pins[i - 1][1]); g.quadraticCurveTo((pins[i - 1][0] + pins[i][0]) / 2, Math.max(pins[i - 1][1], pins[i][1]) + 60, pins[i][0], pins[i][1]); g.stroke(); }
  // 有钱人和乌云
  const cx = 480, by = 1250, k = 10;
  if (t > SS('sweden') + .3) {
    const u = clamp((t - SS('sweden') - .3) / .3);
    withAlpha(g, u, () => {
      shadowAt(g, cx, by, k);
      crabAt(g, cx, by, k, { col: TONES.yellow, hat: 'top', eyes: t > t3 ? 'tired' : blinkEyes(t, 3), mouth: t > t3 ? 'wobble' : 'flat', arms: 'dn' });
      // 钱袋
      const [hx, hy] = crabPt(cx, by, k, 24, 8);
      pix(g, ['..kk..', '.kggk.', 'kggggk', 'kgGGgk', 'kggggk', '.kkkk.'], { k: C.ink, g: '#E8C26A', G: '#C99A1A' }, hx + 20, hy + 10, 8);
    });
  }
  if (t > t3) {
    const p = clamp((t - t3) / .3), cy = 1050;
    withAlpha(g, p, () => {
      pixOval(g, cx, cy - 60, 150, 40, 10, '#5A5E70'); pixOval(g, cx - 60, cy - 80, 70, 40, 10, '#6A6E80'); pixOval(g, cx + 55, cy - 85, 80, 45, 10, '#6A6E80');
      for (let i = 0; i < 9; i++) { const u = (t * 2.2 + i * .1) % 1; g.fillStyle = '#9FD3FF'; g.fillRect(cx - 130 + i * 32, Math.round((cy - 30 + u * 60) / 5) * 5, 5, 20); }
    });
  }
}
/* 瑞典的雪夜：几千个中过大奖的人站在雪地上；"中奖后第几年"一年年往上数 */
function snowShot(g, t) {
  const b = pbuf('sweden', 216, 384); swedenBG(b, t); blit(g, 'sweden', 5);
  const t0 = S('s2'), t1 = CH('s2', 1) - .25, t2 = CH('s2', 2) - .25;
  popTag(g, t, t0 - .1, 480, 300, '瑞典', 48, { fill: '#FFFFFF' });
  // 三排中过大奖的人（头上一枚金币），一排排冒出来
  for (let r = 0; r < 3; r++) for (let i = 0; i < 9; i++) {
    const u = clamp((t - t1 - r * .12 - i * .02) / .2); if (u <= 0) continue;
    const k = [4, 5, 6][r], x = 110 + i * 90 + (r % 2) * 30 + (r === 2 ? -20 : 0), by = 1080 + r * 60 - Math.round((1 - u) * 3) * 5;
    const o = person(i + r * 3, { hat: undefined, eyes: blinkEyes(t, i + r) });
    crabAt(g, x, by, k, o);
    if (!(t > t2 && hash(i, r, 9) > .55)) continue;
    const cy = by - 18 * k - 16 - Math.round(Math.abs(Math.sin(t * 3 + i + r)) * 2) * 5;
    g.fillStyle = C.ink; g.fillRect(x - 13, cy - 13, 26, 26); g.fillStyle = C.gold; g.fillRect(x - 9, cy - 9, 18, 18); g.fillStyle = '#FFF2A8'; g.fillRect(x - 9, cy - 9, 6, 6);
  }
  if (t > t1) popTag(g, t, t1 + .2, 480, 820, '买彩票的人：几千个', 40, { fill: C.gold });
  // 日历：中奖后第 N 年，从 1 数到 22
  if (t > t2) {
    const n = Math.min(22, 1 + Math.floor(E.out(clamp((t - t2) / 1.4)) * 21));
    const p = pop(t, t2, .3);
    g.save(); g.translate(480, 520); g.scale(p, p);
    pbox(g, -230, -110, 460, 220, { k: 6, fill: '#FFFFFF', rim: '#F4E9D8' });
    g.fillStyle = '#D9332B'; g.fillRect(-218, -98, 436, 56);
    ptext(g, '中奖以后', 0, -56, 36, C.white, { align: 'center' });
    ptext(g, `第 ${n} 年`, 0, 70, 84, C.ink, { align: 'center' });
    g.restore();
  }
  snowfall(g, t, 60, { maxY: 1260 });
  source(g, '出处：Lindqvist、Östling、Cesarini，2020（瑞典 3362 名彩票玩家，中奖后 5~22 年调查）', 900, 1250, { col: '#3E4E6E' });
}
/* 方格纸上的图：上面"每天开不开心"两根柱子差不多；下面"日子过得怎么样"，中了大奖的那条线一直在上面 */
function chartShot(g, t) {
  bgPaper(g, '#FBF6EA', 'rgba(120,150,200,.12)');
  const t0 = S('s3'), tSame = CH('s3', 1) - .2, tQ = CH('s3', 2) - .25, tWin = CH('s3', 4) - .25, tMore = CH('s3', 5) - .25, tStay = CH('s3', 6) - .25;
  const GOLD = '#E8A92E', GRAY = '#9C9AB0';
  // 图例
  crabAt(g, 150, 290, 3, kingO(t, 1, { col: GOLD })); ptext(g, '中了大奖', 200, 284, 36, '#7A5A10');
  crabAt(g, 520, 290, 3, { col: GRAY, eyes: blinkEyes(t, 2) }); ptext(g, '没中大奖', 570, 284, 36, '#5A5870');
  // 上：每天开不开心
  const pA = clamp((t - t0 + .1) / .3);
  withAlpha(g, pA, () => {
    pbox(g, 60, 330, 840, 300, { k: 6, fill: '#FFFFFF', rim: '#E8E2D8', shadow: false });
    ptext(g, '每天开不开心', 100, 400, 48, C.ink);
    const h = 150 * E.out(clamp((t - t0 - .2) / .5));
    scoreBar(g, 560, 590, 90, h, GOLD); scoreBar(g, 720, 590, 90, h * .97, GRAY);
    g.fillStyle = C.ink; g.fillRect(480, 590, 320, 6);
  });
  if (t > tSame) popTag(g, t, tSame, 260, 520, '差不多', 48, { fill: '#FFFFFF' });
  // 下：日子过得怎么样（生活满意度），横轴是中奖后的年数
  if (t > tQ) withAlpha(g, clamp((t - tQ) / .3), () => {
    pbox(g, 60, 670, 840, 520, { k: 6, fill: '#FFFFFF', rim: '#E8E2D8', shadow: false });
    ptext(g, '“日子过得怎么样”', 100, 740, 48, C.ink);
    const X0 = 130, X1 = 860, Y0 = 1110, yG = 870, yW = 980;
    g.fillStyle = C.ink; g.fillRect(X0, Y0, X1 - X0, 6); g.fillRect(X0, 790, 6, Y0 - 790);
    ptext(g, '中奖后：5 年', X0, Y0 + 50, 28, '#5A5870'); ptext(g, '22 年', X1, Y0 + 50, 28, '#5A5870', { align: 'right' });
    const draw = (y, col, u, wob) => { const n = Math.floor(u * 60); for (let i = 0; i <= n; i++) { const x = X0 + 12 + i * (X1 - X0 - 24) / 60, yy = y + Math.round(Math.sin(i * .7 + wob) * 1.5) * 6; g.fillStyle = col; g.fillRect(Math.round(x / 6) * 6, yy, 14, 14); } };
    draw(yW, GRAY, clamp((t - tQ - .2) / .8), 1);
    if (t > tWin) draw(yG, GOLD, clamp((t - tWin) / .8), 3);
    if (t > tMore) { pixArrow(g, 300, yW - 6, 300, yG + 26, 8, '#D9332B', clamp((t - tMore) / .3)); popTag(g, t, tMore + .1, 420, 815, '更满意', 44, { fill: C.gold }); }
    if (t > tStay) popTag(g, t, tStay, 660, 815, '20 多年都没退', 40, { fill: '#9FE3B8' });
  });
  ptext(g, '示意图：按论文的结论画（满意度高出来的那一截，中奖后 5~22 年都在）', 480, 1238, 22, '#8A80B0', { align: 'center' });
}
/* 快乐商店：左边架子上是东西，右边架子上是时间（沙漏、钟）；"你"攥着钱，左看看右看看 */
function shopShot(g, t) {
  g.drawImage(cached('shopWall', W, H, c => {
    c.fillStyle = '#FFE8C2'; c.fillRect(0, 0, W, H);
    for (let x = 0; x < W; x += 80) { c.fillStyle = '#FFDDAA'; c.fillRect(x, 0, 40, 1190); }
    c.fillStyle = '#C98F5E'; c.fillRect(0, 1190, W, H - 1190); c.fillStyle = '#A0703E'; for (let y = 1200; y < H; y += 40) c.fillRect(0, y, W, 5);
    c.fillStyle = '#8A5A35'; c.fillRect(0, 1185, W, 10);
  }), 0, 0);
  // 招牌
  pbox(g, 220, 230, 520, 120, { k: 6, fill: '#E5322D', rim: '#FFD34E' });
  ptext(g, '快乐商店', 480, 315, 72, C.white, { align: 'center', ol: C.ink, olw: 6 });
  for (let i = 0; i < 10; i++) { g.fillStyle = (Math.floor(t * 6) + i) % 2 ? '#FFF6C8' : '#C9883A'; g.fillRect(232 + i * 52, 236, 14, 14); }
  const tK = CH('s4', 1) - .25, look = t > tK ? (Math.floor(t * 1.6) % 2 ? 'l' : 'r') : blinkEyes(t, 2);
  // 两个架子
  const shelf = (x0, items, label, hot) => {
    g.fillStyle = '#8A5A35'; g.fillRect(x0, 450, 300, 580); g.fillStyle = '#B07A4A'; g.fillRect(x0 + 12, 462, 276, 556);
    for (let j = 0; j < 3; j++) { g.fillStyle = '#6E4A2E'; g.fillRect(x0, 620 + j * 200, 300, 14); }
    items.forEach((fn, i) => fn(g, x0 + 80 + (i % 2) * 140, 600 + Math.floor(i / 2) * 200));
    ptag(g, x0 + 150, 1080, label, 48, { fill: hot ? C.gold : '#FFFFFF' });
  };
  const hotL = t > tK && Math.floor(t * 1.6) % 2 === 1, hotR = t > tK && !hotL;
  shelf(60, [
    (g2, x, y) => pix(g2, ['kkkkkkkk', 'krrgrrrk', 'kkkgkkkk', 'krrgrrrk', 'krrgrrrk', 'kkkkkkkk'], { k: C.ink, r: '#E5322D', g: C.gold }, x, y - 30, 9),
    (g2, x, y) => pix(g2, CAR, CAR_PAL, x, y - 30, 6),
    (g2, x, y) => pix(g2, ['....kk', '...kwk', 'kkkkwk', 'kbbbbk', 'kkkkkk'], { k: C.ink, w: '#FFFFFF', b: '#4A8EF0' }, x, y - 30, 11),
    (g2, x, y) => pix(g2, HOUSE, HOUSE_PAL, x, y - 40, 6),
    (g2, x, y) => pix(g2, ['.kkkk.', 'k....k', 'kppppk', 'kppppk', 'kppppk', 'kkkkkk'], { k: C.ink, p: '#FF9DB5' }, x, y - 30, 10),
    (g2, x, y) => pix(g2, PHONE_ROWS, { k: C.ink, a: '#6FD3FF', w: '#FFFFFF', g: '#9AA1AD' }, x, y - 40, 6),
  ], '东西', hotL);
  shelf(600, [
    (g2, x, y) => hourglass(g2, x, y - 40, 6, .7, t),
    (g2, x, y) => wallClock(g2, x, y - 50, 44, 600 + t * 60),
    (g2, x, y) => wallClock(g2, x, y - 50, 44, 900 + t * 30),
    (g2, x, y) => hourglass(g2, x, y - 40, 6, .3, t + 1),
    (g2, x, y) => hourglass(g2, x, y - 40, 6, .5, t + 2),
    (g2, x, y) => wallClock(g2, x, y - 50, 44, 120 + t * 45),
  ], '时间', hotR);
  // "你"在中间，手里一张钞票
  const cx = 480, by = 1240, k = 12;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(t, { eyes: look, arms: 'upR', mouth: t > tK ? 'o' : 'smile' }));
  const [hx, hy] = crabPt(cx, by, k, 24, -2);
  banknote(g, hx + 10, hy - 20 + Math.round(Math.sin(t * 6)) * 5, 6);
  if (t > S('s4') - .1) { const p = pop(t, S('s4') - .1, .3); g.save(); g.translate(480, 395); g.scale(p, p); ptext(g, '钱能买快乐 ✓', 0, 20, 48, '#2E7A3C', { align: 'center', ol: '#FFFFFF', olw: 4 }); g.restore(); }
  if (t > tK) popText(g, t, tK, 1e9, '买什么？', 480, 880, 72, C.white, { olw: 7 });
}
const PHONE_ROWS = ['kkkkkkkk', 'kaaaaaak', 'kawwaaak', 'kaaaaaak', 'kawwwaak', 'kaaaaaak', 'kaaaaaak', 'kkkkkkkk', 'kkkggkkk', 'kkkkkkkk'];

/* ================= 加拿大的实验 ================= */
function test(g, t) {
  if (t < S('e2') - .25) { officeShot(g, t); return; }
  weekendShot(g, t);
}
const WORKER = 1;              // 实验里的那个上班族（两边是同一个人：连着两个周末）
/* 办公室：一排上班族，每人领到一笔钱；日历上圈出两个周末 */
function officeShot(g, t) {
  const b = pbuf('office', 216, 384); officeBG(b, t); blit(g, 'office', 5);
  const t0 = SS('test'), t1 = CH('e1', 1) - .25, t2 = CH('e1', 2) - .25;
  popTag(g, t, t0 + .2, 480, 260, '加拿大 · 一个实验', 44, { fill: C.gold });
  const xs = [150, 320, 490, 660, 830];
  xs.forEach((x, i) => {
    const by = 1230, k = 9, got = t > t1 + i * .12;
    shadowAt(g, x, by, k);
    crabAt(g, x, by, k, person(i + WORKER, { hat: undefined, tie: true, arms: got ? 'upR' : 'n', eyes: got ? 'happy' : blinkEyes(t, i), mouth: got ? 'smile' : undefined }), i % 2 === 1);
    if (got) { const [hx, hy] = crabPt(x, by, k, 23, -4, i % 2 === 1); const fall = E.out(clamp((t - t1 - i * .12) / .35)); banknote(g, hx, hy - 200 + fall * 160, 5); }
  });
  // 日历：两个周末
  if (t > t2) {
    const p = pop(t, t2, .35);
    g.save(); g.translate(480, 560); g.scale(p, p);
    pbox(g, -330, -170, 660, 340, { k: 6, fill: '#FFFFFF', rim: '#F4E9D8' });
    g.fillStyle = '#4A8EF0'; g.fillRect(-318, -158, 636, 56); ptext(g, '日历', -290, -118, 36, C.white);
    const days = ['一', '二', '三', '四', '五', '六', '日'];
    days.forEach((d, i) => ptext(g, d, -270 + i * 90, -60, 32, i > 4 ? '#D9332B' : '#5A5870', { align: 'center' }));
    for (let w = 0; w < 2; w++) for (let i = 0; i < 7; i++) {
      const x = -300 + i * 90, y = -30 + w * 90;
      g.fillStyle = i > 4 ? (w ? '#C9F2DC' : '#FFD9E0') : '#F2EEE6'; g.fillRect(x, y, 60, 70);
    }
    const lab = (w, s, col) => { const u = clamp((t - t2 - .2 - w * .3) / .25); if (u > 0) withAlpha(g, u, () => { g.strokeStyle = col; g.lineWidth = 8; g.strokeRect(150 - 8, -38 + w * 90, 168, 86); ptext(g, s, 110, 20 + w * 90, 36, col, { align: 'right' }); }); };
    lab(0, '周末 A', '#D9446A'); lab(1, '周末 B', '#2E9E5B');
    g.restore();
  }
  source(g, '出处：Whillans 等，2017，PNAS（加拿大 60 名上班族，两个周末各花一笔钱）', 900, 1238, { col: '#5A6A80' });
}
/* 左右两半：周末 A 买东西 / 周末 B 买时间；同一个人 */
const GIFT = ['kkkkkkkk', 'krrgrrrk', 'kkkgkkkk', 'krrgrrrk', 'krrgrrrk', 'kkkkkkkk'], GIFT_PAL = { k: C.ink, r: '#E5322D', g: C.gold };
const SHOE = ['....kk', '...kwk', 'kkkkwk', 'kbbbbk', 'kkkkkk'], SHOE_PAL = { k: C.ink, w: '#FFFFFF', b: '#4A8EF0' };
const SHOPBAG = ['.kkkk.', 'k....k', 'kppppk', 'kppppk', 'kppppk', 'kkkkkk'], SHOPBAG_PAL = { k: C.ink, p: '#FF9DB5' };
const VEGBOX = ['.ll.l.', 'lLllLl', 'kkkkkk', 'kttttk', 'kttttk', 'kkkkkk'], VEGBOX_PAL = { k: C.ink, l: '#7DBB57', L: '#3E7D3A', t: '#C98B4A' };
function weekendShot(g, t) {
  const tA = CH('e2', 1) - .25, tC1 = CH('e2', 4) - .25, tC2 = CH('e2', 5) - .25, tC3 = CH('e2', 6) - .25;
  const tR = S('e3'), tHappy = CH('e3', 2) - .25, tRush = CH('e3', 3) - .25;
  const bL = pbuf('roomA', 216, 384); roomBG(bL, t, { wall: '#F6D4DA' });
  const bR = pbuf('roomB', 216, 384); roomBG(bR, t + 3, { wall: '#D2F0E4' });
  clipRect(g, 0, 0, 540, H, () => blit(g, 'roomA', 5, 0, 0));
  clipRect(g, 540, 0, 540, H, () => blit(g, 'roomB', 5, 108, 0, 540, 0));
  g.fillStyle = C.ink; g.fillRect(534, 0, 12, H);
  ptag(g, 270, 230, '周末 A：买东西', 40, { fill: '#FF9DB5' });
  ptag(g, 790, 230, '周末 B：买时间', 40, { fill: '#9FE3B8' });
  const o = person(WORKER, { hat: undefined });
  // 左：新东西一样样冒出来，人还是赶来赶去
  {
    const cx = 290, by = 1230, k = 12, rush = t > tR;
    [[GIFT, GIFT_PAL, 140, 860, 13, 0], [SHOPBAG, SHOPBAG_PAL, 420, 820, 13, .25], [SHOE, SHOE_PAL, 270, 640, 15, .5]].forEach(([rows, pal, x, y, kk, d]) => {
      const p = pop(t, tA + d, .35); if (p <= 0) return;
      g.save(); g.translate(x, y + Math.round(Math.sin(t * 3 + x) * 1) * 6); g.scale(p, p); pix(g, rows, pal, 0, 0, kk); g.restore();
      sparkBurst(g, x, y, t, tA + d, { r: 90, n: 8 });
    });
    shadowAt(g, cx, by, k);
    crabAt(g, cx, by, k, Object.assign({}, o, { eyes: rush ? (Math.floor(t * 2) % 2 ? 'l' : 'r') : 'happy', sweat: rush && Math.floor(t * 3) % 2 === 0, mouth: rush ? 'wobble' : 'smile', arms: rush ? 'n' : 'upL' }));
    if (rush) wallClock(g, 440, 1000, 40, t * 600);
  }
  // 右：请人打扫、送菜到家、找人跑腿；人坐下来歇着
  {
    const cx = 760, by = 1230, k = 11, rest = t > tC1;
    if (t > tC3) {   // 跑腿的小孩一溜烟跑过去（在后面）
      const x = 1120 - ((t - tC3) * 300) % 680;
      crabAt(g, x, 1040, 6, helperO(t, 2, { apron: false, legs: walkLegs(t, 12), cowlick: true }));
      pix(g, ['.kk.', 'krrk', 'kkkk'], { k: C.ink, r: '#E5322D' }, x - 90, 1000, 8);
    }
    shadowAt(g, cx, by, k);
    crabAt(g, cx, by, k, Object.assign({}, o, { eyes: rest ? 'happy' : blinkEyes(t, 6), mouth: 'smile', pose: rest ? 'sit' : undefined }), true);
    if (t > tC1) {   // 打扫的人拿着拖把来回拖
      const u = clamp((t - tC1) / .4), hx = 1180 - Math.round(E.out(u) * 220) + Math.round(Math.sin(t * 5) * 4) * 5;
      g.fillStyle = '#8A5A35'; g.fillRect(hx - 130, 1040, 10, 190); g.fillStyle = '#9FD3FF'; g.fillRect(hx - 160, 1220, 70, 16);
      crabAt(g, hx, 1235, 9, helperO(t, 0, { arms: 'upL' }));
    }
    if (t > tC2) {   // 一箱菜送到门口
      const fall = E.bounce(clamp((t - tC2) / .5));
      pix(g, VEGBOX, VEGBOX_PAL, 610, Math.round(lerp(760, 1196, fall) / 6) * 6, 11);
    }
    [[tC1, '请人打扫', 560], [tC2, '送菜到家', 650], [tC3, '找人跑腿', 740]].forEach(([t0, s, y]) => { if (t > t0) popTag(g, t, t0, 800, y, s, 40, { fill: '#FFFFFF' }); });
  }
  // 结果：两边的"开心"和"赶"——柱子按论文的平均分画（开心 3.71 / 4.00，赶 4.22 / 3.49）
  const bars = [[tHappy, '开心', [3.71, 4.00], '#FFD34E', 330], [tRush, '赶', [4.22, 3.49], '#FF7A6A', 420]];
  bars.forEach(([t0, lab, v, col, y]) => {
    if (t < t0 - .05) return;
    const u = E.out(clamp((t - t0) / .5)), mx = Math.max(...v);
    [0, 1].forEach(side => {
      const x0 = side ? 590 : 60, w = Math.round(u * 300 * v[side] / mx / 6) * 6, hot = (lab === '开心') === (side === 1);
      g.fillStyle = 'rgba(27,23,48,.85)'; g.fillRect(x0 - 12, y - 46, 410, 84);
      ptext(g, lab, x0, y + 14, 36, C.white);
      g.fillStyle = '#3B3363'; g.fillRect(x0 + 80, y - 22, 300, 36); g.fillStyle = col; g.fillRect(x0 + 80, y - 22, w, 36);
      if (u >= 1 && hot) { g.fillStyle = 'rgba(255,255,255,.6)'; g.fillRect(x0 + 80, y - 22, w, 6); }
    });
  });
  if (t > tHappy) ptext(g, '柱子按论文里两天的平均分画', 480, 1250, 22, '#6A5A70', { align: 'center' });
}

/* ================= 时间格子 ================= */
/* 你的一天：0~7 睡觉，8~16 上班，17~23 自己的；杂事小怪来吃，被吃掉的变灰；买时间以后抢回来 */
const EAT = [[17, 'dish'], [19, 'veg'], [21, 'queue'], [23, 'bag']];
function bar(g, t) {
  cityNight(g, t);
  const t0 = SS('bar'), tRush = CH('b1', 1) - .25, tDay = CH('b1', 2) - .25, tChore = CH('b1', 3) - .25, tEat = CH('b1', 4) - .25;
  const tWash = CH('b1', 5) - .2, tVeg = MK('b1', 0) - .2, tQ = MK('b1', 1) - .2;
  const tStuff = S('b2') - .2, tNo = CH('b2', 1) - .25, tTime = CH('b2', 2) - .25, tBack = CH('b2', 3) - .25;
  const eatAt = [tEat, tEat + .5, tVeg, tQ];
  const backAt = i => tBack + .1 + i * .3;
  // "赶"的仪表盘：讲到"赶"时指针打到红区，买时间以后落回绿区
  const v = t < tBack ? lerp(.45, .88, E.out(clamp((t - tRush) / .5))) + Math.sin(t * 9) * .02 : lerp(.88, .2, E.out(clamp((t - tBack - .3) / 1.2)));
  withAlpha(g, clamp((t - t0) / .3), () => gauge(g, 480, 470, 160, v));
  // 时间格子
  const X0 = 90, Y0 = 760;
  if (t > tDay) withAlpha(g, clamp((t - tDay) / .3), () => {
    timeBar(g, t, X0, Y0, i => {
      if (i < 8) return 'sleep';
      if (i < 17) return 'work';
      const e = EAT.findIndex(([j]) => j === i);
      if (e >= 0 && t > eatAt[e] + .2) {
        if (t > backAt(e) + .2) return { kind: 'free', flash: clamp(1 - (t - backAt(e) - .2) / .3) };
        return { kind: 'eaten', icon: EAT[e][1], jig: t > tNo && t < tTime };
      }
      return 'free';
    });
    [['#3B3F8C', '睡觉', 150], ['#5C7A99', '上班', 390], ['#FFD34E', '自己的', 630]].forEach(([c, s2, x]) => {
      g.fillStyle = C.ink; g.fillRect(x - 6, Y0 + 150, 40, 40); g.fillStyle = c; g.fillRect(x, Y0 + 156, 28, 28);
      ptext(g, s2, x + 46, Y0 + 182, 36, C.white);
    });
    ptext(g, '你的一天：一格一小时（示意）', 100, Y0 + 245, 32, '#CFC6E8');
  });
  // 杂事小怪：跳到格子上啃
  const labels = ['洗碗', '买菜', '排队', '跑腿'], tagAt = [tWash, tVeg, tQ, tQ + .4];
  EAT.forEach(([i], e) => {
    const tIn = tChore + e * .15; if (t < tIn) return;
    const x = X0 + (i % 12) * 66 + 30, y = Y0 + Math.floor(i / 12) * 66;
    let gx = x, gy = y - 10 - Math.round(Math.abs(Math.sin((t - tIn) * 8 + e)) * 3) * 5;
    if (t < tIn + .4) gy -= Math.round((1 - E.out((t - tIn) / .4)) * 300);
    if (t > backAt(e)) { const u = (t - backAt(e)) / .6; gx += u * 600 * (e % 2 ? 1 : -1); gy -= u * 500 - u * u * 200; }
    if (gy < -200) return;
    crabAt(g, gx, gy, 5, choreO(t, e), e % 2 === 1);
    if (t > tagAt[e] && t < backAt(e)) popTag(g, t, tagAt[e], gx, gy - 120, labels[e], 28, { fill: '#C9C2D8' });
  });
  // "你"：站在下面看着格子，越来越赶；买东西时手里多了个袋子；买时间时付钱给帮忙的人
  const cx = 250, by = 1240, k = 14, calm = t > tBack + .4;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(t, { eyes: calm ? 'happy' : t > tChore ? 'tired' : blinkEyes(t, 1), sweat: !calm && t > tEat && Math.floor(t * 3) % 2 === 0, mouth: calm ? 'smile' : t > tEat ? 'wobble' : undefined, arms: t > tStuff && t < tTime ? 'upR' : 'n' }));
  if (t > tStuff && t < tTime + .2) {
    const [hx, hy] = crabPt(cx, by, k, 24, -2);
    withAlpha(g, clamp((tTime + .2 - t) / .2), () => {
      pix(g, ['..kkk..', '.k...k.', 'kkkkkkk', 'kpppppk', 'kpppppk', 'kkkkkkk'], { k: C.ink, p: '#FF9DB5' }, hx + 20, hy - 20, 12);
      if (t > tNo) redCross(g, hx + 20, hy - 20, 60, (t - tNo) / .25, 14);
    });
    if (t > tNo) popTag(g, t, tNo, 620, 1020, '格子一格也没多', 40, { fill: '#FFFFFF', t1: tTime + .2 });
  }
  if (t > tTime) {
    const u = clamp((t - tTime) / .5), hx = lerp(1150, 760, E.out(u));
    crabAt(g, hx, 1240, 11, helperO(t, 0, { arms: t > tBack ? 'up' : 'n', legs: u < 1 ? walkLegs(t, 10) : 0 }), true);
    // 一枚金币从"你"飞过去
    const cu = clamp((t - tTime) / .5); if (cu < 1) { g.fillStyle = C.gold; g.fillRect(Math.round(lerp(330, hx - 80, cu) / 6) * 6, Math.round((1060 - Math.sin(cu * Math.PI) * 160) / 6) * 6, 24, 24); }
    popTag(g, t, tTime, 760, 1025, '买时间', 40, { fill: '#9FE3B8' });
  }
  if (t > tBack) popText(g, t, tBack + .2, 1e9, '抢回来！', 560, 1110, 72, C.gold, { olw: 7 });
}
