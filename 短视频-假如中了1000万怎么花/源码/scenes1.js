'use strict';
/* scenes1.js：共用的小工具；开头（开奖舞台，"你"举着 1000 万的大支票："假如中了 1000 万，怎么花？"→
   "买房！买跑车！"（头顶冒出大房子、跑车）→ 盖章"买时间" → 深色格子：白给一笔钱，100 个人里只有 2 个想到买时间 →
   浅色纸上的线索：那 2 个人戴着王冠、捧着盖布的盒子，旁边空着一个位置"你？"）；封面。
   前 20 秒切 3 次镜头：亮橙的舞台 → 深色格子 → 浅色纸 → 深色的软木板（下一幕）。 */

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
  youStar: portraitClawd({ scarf: true, eyes: 'star', mouth: 'laugh' }),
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
/* 红叉：(x, y) 中心，u 0..1 画到哪 */
function redCross(g, x, y, r, u, lw = 16) {
  if (u <= 0) return;
  g.save(); g.strokeStyle = '#E5322D'; g.lineWidth = lw; g.lineCap = 'square'; g.beginPath();
  const a = clamp(u * 2), b = clamp(u * 2 - 1);
  g.moveTo(x - r, y - r); g.lineTo(x - r + 2 * r * a, y - r + 2 * r * a);
  if (b > 0) { g.moveTo(x + r, y - r); g.lineTo(x + r - 2 * r * b, y - r + 2 * r * b); }
  g.stroke(); g.restore();
}

/* 大房子、跑车（想象里的） */
const HOUSE = [
  '.......RR.......',
  '.....RRRRRR.....',
  '...RRRRRRRRRR...',
  '.RRRRRRRRRRRRRR.',
  'RRRRRRRRRRRRRRRR',
  '.wwwwwwwwwwwwww.',
  '.wbbwwwwwwwwbbw.',
  '.wbbwwwggwwwbbw.',
  '.wwwwwwggwwwwww.',
  '.wbbwwwggwwwbbw.',
  '.wbbwwwggwwwbbw.',
  'llllllllllllllll'];
const HOUSE_PAL = { R: '#C0392B', w: '#FFF4DF', b: '#5EC8FF', g: '#8A5A35', l: '#5A9E45' };
const CAR = [
  '.......rrrrr......',
  '.....rrbbbrbbr....',
  '...rrrbbbbrbbbrr..',
  'yrrrrrrrrrrrrrrrrr',
  'rrrrRRRRRRRRRRrrrr',
  'rrkkkkrrrrrrkkkkrr',
  '..kssk......kssk..',
  '...kk........kk...'];
const CAR_PAL = { r: '#E5322D', R: '#A81E1A', b: '#BFE6FA', y: '#FFE9A8', k: C.ink, s: '#C9D3DE' };
/* 小号的想法泡泡：里面画一个东西 */
function dreamBubble(g, t, t0, x, y, r, tx, ty, drawIn, o = {}) {
  const p = pop(t, t0, .35) * (o.t1 ? clamp((o.t1 - t) / .25) : 1); if (p <= 0) return;
  g.save(); g.translate(x, y); g.scale(p, p); g.translate(-x, -y);
  bubble(g, x, y, r, r * .78, tx, ty, { fill: o.fill || '#FFFFFF' });
  drawIn(g, x, y + Math.round(Math.sin(t * 3 + x) * 1) * 5);
  g.restore();
}

/* ================= 开头 ================= */
function hook(g, t) {
  if (window.COVER) { coverArt(g, t); return; }
  if (t < S('h3') - .25) { hookStage(g, t); return; }
  if (t < S('h4') - .25) { hookGrid(g, t); return; }
  hookClue(g, t);
}
/* 大屏上的标题："假如中了 1000 万 / 怎么花？"（按整像素上下跳，不缩放、不转） */
function titleBlock(g, t, y0 = 290) {
  const bob = Math.round(Math.sin(t * 4)) * 6;
  ptext(g, '假如中了 1000 万', 540, y0 + bob, 72, C.white, { align: 'center', ol: C.ink, olw: 6, sh: 1 });
  ptext(g, '怎么花？', 540, y0 + 130 + bob, 120, C.gold, { align: 'center', ol: C.ink, olw: 10, sh: 1 });
}
/* 开奖舞台："你"举着大支票，摇奖机在转，彩纸和钞票往下飘；"买房！买跑车！"→ 盖章"买时间" */
function hookStage(g, t) {
  const b = pbuf('stage', 216, 384); stageBG(b, t); blit(g, 'stage', 5);
  moneyRain(g, t, 0, 10, { spread: 1400, maxY: 1200 });
  confetti(g, t, 0, 46, { pre: true, maxY: 1250 });
  titleBlock(g, t);
  lottoMachine(g, t, 770, 830, 125);
  const ts = S('h2') - .35, cx = 320, by = 1240, k = 15, jump = t < ts ? Math.round(Math.abs(Math.sin(t * 7)) * 3) * 5 : 0;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by - jump, k, youO(t, t < ts ? { eyes: 'star', mouth: 'laugh', arms: 'up' } : { eyes: 'wide', mouth: 'o', arms: 'up' }));
  bigCheque(g, cx, 870 - jump, 440, 210, {});
  // "买房！买跑车！"：头顶冒出大房子和跑车；盖章以后瘪下去、打叉
  const d0 = S('d1') + .05;
  dreamBubble(g, t, d0, 250, 600, 110, cx - 40, 760, (gg, x, y) => pix(gg, HOUSE, HOUSE_PAL, x, y, 9));
  dreamBubble(g, t, d0 + .25, 560, 590, 120, cx + 60, 760, (gg, x, y) => pix(gg, CAR, CAR_PAL, x, y, 10));
  if (t > ts) { redCross(g, 250, 600, 70, (t - ts) / .2, 14); redCross(g, 560, 590, 75, (t - ts - .1) / .2, 14); }
  if (t > ts) {
    const p = pop(t, ts + .15, .35);
    g.save(); g.translate(770, 520); g.scale(p, p); hourglass(g, 0, 0, 10, .65, t); g.restore();
    sparkBurst(g, 770, 520, t, ts + .15, { r: 200 });
  }
  bigStamp(g, t, ts, 430, 690, '买时间', { px: 108 });
  dialogBox(g, t, 'd1', PORTRAIT.youStar);
}
/* 深色格子：白给一笔钱，100 个人里，只有 2 个想到买时间 */
const TWO = [37, 64];          // 想到买时间的那两个人在格子里的位置
function hookGrid(g, t) {
  bgGrid(g, t, '#1E1A36', 'rgba(255,200,120,.06)');
  const t0 = S('h3'), t1 = CH('h3', 1) - .2, t2 = CH('h3', 2) - .2, t3 = CH('h3', 3) - .2;
  // 一张钞票从上面飘下来
  const fall = E.out(clamp((t - t0 + .3) / .6));
  banknote(g, 480, Math.round((150 + fall * 130) / 6) * 6, 12);
  if (t < t3) popTag(g, t, t0 - .1, 480, 420, '白给一笔钱，怎么花？', 40, { fill: C.gold });
  else popTag(g, t, t3, 480, 420, '想到：拿去买时间', 44, { fill: C.gold });
  // 100 个小人一排排冒出来；讲到"只有 2 个"时，那两个亮起来，别的暗下去
  const k = 8, px = 78, py = 64, x0 = 104, y0 = 490;
  for (let i = 0; i < 100; i++) {
    const row = Math.floor(i / 10), u = clamp((t - t0 - .2 - row * .05) / .15); if (u <= 0) continue;
    const on = clamp((t - t1 - row * .04) / .15), two = TWO.includes(i), lit = two && t > t2;
    const x = x0 + (i % 10) * px, y = y0 + row * py - Math.round((1 - u) * 4) * 5 - (lit ? Math.round(Math.abs(Math.sin(t * 8 + i)) * 2) * 5 : 0);
    withAlpha(g, u * (t > t2 && !two ? .45 : .35 + .65 * on), () => miniCrab(g, x, y, k, lit ? C.gold : '#B9B2D6'));
    if (lit && t > t3) { const p = pop(t, t3 + (i === TWO[1] ? .12 : 0), .3); g.save(); g.translate(x + 24, y - 30); g.scale(p, p); hourglass(g, 0, 0, 4, .6, t); g.restore(); }
  }
  if (t > t2) { for (const i of TWO) { const x = x0 + (i % 10) * px + 28, y = y0 + Math.floor(i / 10) * py + 14; glow(g, x, y, 110, 'rgba(255,211,78,.55)', clamp((t - t2) / .3)); } }
  if (t > t2) popText(g, t, t2, 1e9, '只有 2 个', 480, 1165, 84, C.gold, { olw: 7 });
  source(g, '出处：Whillans 等，2017，PNAS（问 98 名上班族：白得 40 加元怎么花）', 900, 1250, { col: '#8A80B0' });
}
/* 线索：那 2 个人知道什么？——两人戴着王冠、捧着盖布的盒子；旁边空着一个位置"你？" */
function hookClue(g, t) {
  bgPaper(g, '#F6E7C8', 'rgba(150,110,60,.10)');
  const t0 = S('h4'), tY = CH('h4', 2) - .25, tYou = CH('h4', 3) - .2;
  ptext(g, '他们知道什么？', 480, 330, 72, '#6A4A2A', { align: 'center' });
  clueDeco(g, t);
  const xs = [180, 470], by = 1140, k = 13;
  xs.forEach((x, i) => {
    const p = pop(t, t0 + i * .15, .35); if (p <= 0) return;
    g.save(); g.translate(x, by); g.scale(1, p); g.translate(-x, -by);
    shadowAt(g, x, by, k);
    crabAt(g, x, by, k, kingO(t, i, { arms: 'dn', eyes: Math.floor(t * 2 + i) % 3 === 0 ? 'r' : blinkEyes(t, 7 + i) }));
    secretBox(g, t, x, by + 10, 7, 0);
    g.restore();
  });
  // 空着的第三个位置：讲到"看到最后"出现，讲到"你也能是其中一个"时里面冒出"你"的影子
  if (t > tY) withAlpha(g, clamp((t - tY) / .25), () => dashSlot(g, t, 760, by + 10, 320, 420, t > tYou ? '' : '?'));
  if (t > tYou) {
    const p = pop(t, tYou, .35);
    g.save(); g.translate(760, by); g.scale(p, p); g.translate(-760, -by);
    withAlpha(g, .55, () => crabAt(g, 760, by - 10, k, youO(t, { eyes: 'up' })));
    g.restore();
    popTag(g, t, tYou + .15, 760, 640, '你？', 48, { fill: '#FFFFFF' });
  }
  if (t > tY) popTag(g, t, tY, 480, 470, '答案：片尾揭晓', 40, { fill: C.gold });
}

/* 线索那张纸上的装饰：两束聚光灯打在两个人身上，几个问号慢慢飘 */
function clueDeco(g, t) {
  for (const x of [180, 470]) { g.save(); g.globalAlpha = .18; g.fillStyle = '#FFF2C8'; g.beginPath(); g.moveTo(x - 30, 420); g.lineTo(x + 30, 420); g.lineTo(x + 190, 1160); g.lineTo(x - 190, 1160); g.closePath(); g.fill(); g.restore(); }
  for (let i = 0; i < 6; i++) {
    const x = 120 + i * 140, y = 560 + Math.round(Math.sin(t * 1.5 + i * 1.3) * 4) * 6 + (i % 2) * 120;
    ptext(g, '?', x, y, i % 2 ? 72 : 96, `rgba(150,110,60,${.25 + .1 * (i % 3)})`, { align: 'center' });
  }
}

/* ================= 封面（单独构图，不带字幕） ================= */
function coverArt(g, t) {
  const T = 1.3;
  const b = pbuf('stage', 216, 384); stageBG(b, T); blit(g, 'stage', 5);
  ptext(g, '中了 1000 万', 540, 360, 96, C.white, { align: 'center', ol: C.ink, olw: 8, sh: 1 });
  ptext(g, '怎么花？', 540, 500, 144, C.gold, { align: 'center', ol: C.ink, olw: 12, sh: 1 });
  lottoMachine(g, T, 790, 820, 110);
  confetti(g, T, 0, 46, { pre: true, maxY: 1200 });
  const cx = 320, by = 1180, k = 18;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(T, { eyes: 'star', mouth: 'laugh', arms: 'up' }));
  bigCheque(g, cx, 780, 470, 220, {});
  bigStamp(g, 1, 0, 700, 650, '买时间', { px: 96, rot: .08 });
  // 下面三分之一：买跑车 ✗ / 买时间 ✓（主页按 3:4 裁到 y 1680，整块都在里面）
  g.fillStyle = 'rgba(30,26,54,.92)'; g.fillRect(60, 1240, 840, 420);
  ptext(g, '中了大奖，最该买什么？', 480, 1305, 40, '#CFC6E8', { align: 'center' });
  pix(g, CAR, CAR_PAL, 270, 1440, 11); redCross(g, 270, 1440, 90, 1, 16);
  ptext(g, '买跑车', 270, 1600, 52, '#FF8A7A', { align: 'center' });
  hourglass(g, 690, 1450, 10, .6, 0); checkMark(g, 790, 1400, 12, C.green);
  ptext(g, '买时间', 690, 1600, 52, C.gold, { align: 'center' });
}
