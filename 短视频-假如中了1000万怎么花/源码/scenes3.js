'use strict';
/* scenes3.js：中了 1000 万怎么花（白天的家：先别急着买跑车，把最烦的那些事花钱交出去 → 回到开奖舞台：摇奖机吐出一个沙漏，
   "省下的时间，才是你真正中的奖"）→ 不用中奖（晚上的家：实验里那点钱也就够叫几次外卖 → 回到开头的线索：
   "你"走进空着的那个位置，戴上王冠，盒子掀开是沙漏）→ 攻略卡 → 结尾（帮手在洗碗，"你"在沙发上歇着；
   "你最想花钱甩掉哪件事？"）→ 片尾。 */

/* ================= 中了 1000 万，怎么花 ================= */
function plan(g, t) {
  if (t < S('p2') - .25) { planHome(g, t); return; }
  planJackpot(g, t);
}
const CHORES = [['洗碗', 'dish'], ['拖地', 'mop'], ['排队', 'queue'], ['买菜', 'veg']];
const CHORE_ICON = Object.assign({ mop: ['...k', '...k', '..k.', '..k.', '.k..', 'bbb.', 'bbb.'] }, CELL_ICON);
function choreIcon(g, x, y, kind, k = 8) { pix(g, CHORE_ICON[kind], { k: C.ink, w: '#F4F4F4', b: '#9FD3FF', l: '#7DBB57', L: '#3E7D3A', r: '#E5322D' }, x, y, k); }
function planHome(g, t) {
  const b = pbuf('home', 216, 384); roomBG(b, t); blit(g, 'home', 5);
  const t0 = SS('plan'), tCar = CH('p1', 1) - .3, tList = CH('p1', 2) - .25, tOut = CH('p1', 3) - .25;
  // "你"举着支票
  const cx = 260, by = 1240, k = 13;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(t, { arms: 'up', eyes: t > tCar && t < tList ? 'r' : t > tOut ? 'happy' : blinkEyes(t, 1), mouth: 'smile' }));
  g.save(); g.translate(cx, 870); g.scale(.62, .62); bigCheque(g, 0, 0, 440, 210, {}); g.restore();
  popTag(g, t, t0 + .1, 480, 260, '中了 1000 万：第一步', 40, { fill: C.gold });
  // 跑车开进来，"先别急"，打叉，又开走
  if (t > tCar && t < tOut + .6) {
    const inU = E.out(clamp((t - tCar) / .45)), outU = E.in(clamp((t - tList) / .5));
    const x = lerp(1300, 720, inU) + outU * 700;
    pix(g, CAR, CAR_PAL, Math.round(x / 6) * 6, 1140, 15);
    if (t > tCar + .4 && t < tList + .1) { redCross(g, 720, 1140, 110, (t - tCar - .4) / .25, 18); popTag(g, t, tCar + .4, 720, 950, '先别急', 48, { fill: '#FFFFFF', t1: tList + .1 }); }
  }
  // 最烦的那些事：一个个冒出来；"交出去"时飞到右边帮忙的人手里
  CHORES.forEach(([s, kind], i) => {
    const tIn = tList + i * .15; if (t < tIn) return;
    const p = pop(t, tIn, .3), x0 = 170 + i * 200, y0 = 520;
    const fly = clamp((t - tOut - i * .12) / .55), hx = [700, 860, 700, 860][i], hy = [1000, 1000, 1000, 1000][i] - 120;
    const x = lerp(x0, hx, E.io(fly)), y = lerp(y0, hy, E.io(fly)) - Math.sin(fly * Math.PI) * 120;
    if (fly >= 1) return;
    g.save(); g.translate(x, y); g.scale(p * (1 - fly * .5), p * (1 - fly * .5));
    pbox(g, -80, -80, 160, 160, { k: 5, fill: '#FFFFFF', rim: '#E8E2D8' });
    choreIcon(g, 0, -15, kind, 12);
    ptext(g, s, 0, 62, 36, C.ink, { align: 'center' });
    g.restore();
  });
  if (t > tList) popTag(g, t, tList + .1, 480, 380, '最烦的那些事', 40, { fill: '#C9C2D8' });
  // 帮忙的人进来接住
  if (t > tOut - .2) {
    [700, 860].forEach((x, i) => {
      const u = E.out(clamp((t - tOut + .2 - i * .15) / .4));
      crabAt(g, lerp(1250, x, u), 1240, 9, helperO(t, i, { arms: 'up', legs: u < 1 ? walkLegs(t, 10) : 0 }), true);
    });
    for (let i = 0; i < 3; i++) { const cu = clamp((t - tOut - i * .2) / .5); if (cu > 0 && cu < 1) { g.fillStyle = C.gold; g.fillRect(Math.round(lerp(340, 760, cu) / 6) * 6, Math.round((980 - Math.sin(cu * Math.PI) * 180) / 6) * 6, 24, 24); } }
    popTag(g, t, tOut + .1, 780, 760, '花钱交出去', 40, { fill: '#9FE3B8' });
  }
}
/* 回到开奖舞台：摇奖机吐出一个沙漏——"省下的时间，才是你真正中的奖" */
function planJackpot(g, t) {
  const b = pbuf('stage', 216, 384); stageBG(b, t); blit(g, 'stage', 5);
  const t0 = S('p2'), tMe = CH('p2', 1) - .25, tWin = CH('p2', 2) - .25;
  ptext(g, '真正的头奖', 540, 300, 72, C.white, { align: 'center', ol: C.ink, olw: 6, sh: 1 });
  ptext(g, '是——', 540, 400, 60, C.gold, { align: 'center', ol: C.ink, olw: 6 });
  lottoMachine(g, t, 780, 860, 115);
  // 沙漏从出口滚出来，越变越大，落在画面中间
  const u = E.out(clamp((t - t0 + .1) / .7));
  const hx = lerp(700, 470, u), hy = lerp(1000, 640, u) - Math.sin(u * Math.PI) * 120;
  glow(g, hx, hy, 260, 'rgba(255,220,120,.55)', u);
  hourglass(g, hx, hy, Math.round(lerp(4, 13, u)), .7 - (t - t0) * .05, t);
  if (t > t0 + .5) popText(g, t, t0 + .5, 1e9, '时间', 470, 860, 84, C.gold, { olw: 7 });
  const cx = 250, by = 1240, k = 14, crown = t > tWin;
  shadowAt(g, cx, by, k);
  crabAt(g, cx, by, k, youO(t, { eyes: crown ? 'star' : 'up', mouth: crown ? 'laugh' : 'o', arms: crown ? 'up' : 'n', hat: crown ? 'crown' : undefined }));
  if (crown) { sparkBurst(g, cx, by - 260, t, tWin, { r: 180 }); confetti(g, t, tWin, 60, { maxY: 1250 }); }
}

/* ================= 不用中奖 ================= */
function you(g, t) {
  if (t < S('y2') - .25) { youPhone(g, t); return; }
  youJoin(g, t);
}
/* 晚上的家："你"窝在沙发上点外卖；实验里那点钱，也就够叫几次外卖 */
function youPhone(g, t) {
  const b = pbuf('homeEve', 216, 384); roomBG(b, t, { evening: true }); blit(g, 'homeEve', 5);
  const t0 = SS('you'), tNo = CH('y1', 1) - .25, tMoney = CH('y1', 2) - .25, tBox = CH('y1', 3) - .25;
  popTag(g, t, t0 + .1, 480, 260, '好消息', 48, { fill: C.gold });
  if (t > tNo) popText(g, t, tNo, 1e9, '不用中奖', 480, 380, 84, C.white, { olw: 7 });
  crabAt(g, 280, 1000, 12, youO(t, { pose: 'sit', phone: true, eyes: 'dn', mouth: 'smile' }));
  // 手机屏幕（放大）
  const p = pop(t, t0 + .3, .35);
  if (p > 0) {
    g.save(); g.translate(740, 760); g.scale(p, p);
    g.fillStyle = C.ink; g.fillRect(-150, -280, 300, 560); g.fillStyle = '#EAF6FF'; g.fillRect(-132, -250, 264, 480);
    g.fillStyle = '#FFB547'; g.fillRect(-132, -250, 264, 70); ptext(g, '外卖', -110, -200, 40, C.white);
    for (let i = 0; i < 3; i++) {
      const y = -150 + i * 120; g.fillStyle = '#FFFFFF'; g.fillRect(-120, y, 240, 100);
      pix(g, i === 0 ? ['.kkkk.', 'kyyyyk', 'krrrrk', 'kyyyyk', '.kkkk.'] : i === 1 ? ['kkkkkk', 'kwwwwk', 'kllllk', 'kkkkkk'] : ['.kkkk.', 'kooook', 'kooook', '.kkkk.'], { k: C.ink, y: '#E8B060', r: '#C0392B', w: '#FFFFFF', l: '#7DBB57', o: '#FF8A3D' }, -70, y + 50, 9);
      g.fillStyle = '#C9D3DE'; g.fillRect(-10, y + 30, 110, 12); g.fillRect(-10, y + 58, 70, 12);
    }
    const ok = t > tBox; g.fillStyle = ok ? '#2E9E5B' : '#FF8A3D'; g.fillRect(-120, 170, 240, 56);
    ptext(g, ok ? '已下单 ✓' : '下单', 0, 212, 36, C.white, { align: 'center' });
    g.restore();
  }
  // 那点钱（钞票）→ 几次外卖（门口一盒盒摞起来）
  if (t > tMoney) { const pm = pop(t, tMoney, .3); g.save(); g.translate(250, 640); g.scale(pm, pm); banknote(g, 0, 0, 8); g.restore(); popTag(g, t, tMoney + .1, 250, 740, '实验里那点钱', 32, { fill: '#FFFFFF' }); }
  if (t > tBox) for (let i = 0; i < 4; i++) {
    const tb = tBox + i * .22; if (t < tb) continue;
    const fall = E.bounce(clamp((t - tb) / .4)), y = lerp(900, 1220 - i * 70, fall);
    pix(g, ['kkkkkkkkkk', 'kooooooook', 'kowwwwwwok', 'kooooooook', 'kkkkkkkkkk'],{ k: C.ink, o: '#FF8A3D', w: '#FFF4DF' }, 560 + (i % 2) * 20, Math.round(y / 6) * 6, 12);
  }
  if (t > tBox + .9) popTag(g, t, tBox + .9, 560, 900, '≈ 几次外卖', 36, { fill: C.gold });
}
/* 回到开头的线索：空着的第三个位置——"你"走进去，戴上王冠；盒子掀开，里面是沙漏 */
function youJoin(g, t) {
  bgPaper(g, '#F6E7C8', 'rgba(150,110,60,.10)');
  const t0 = S('y2'), tWalk = CH('y2', 1) - .3, tJoin = CH('y2', 2) - .25;
  ptext(g, t > tJoin ? '他们知道的：买时间' : '他们知道什么？', 480, 330, t > tJoin ? 60 : 72, '#6A4A2A', { align: 'center' });
  clueDeco(g, t);
  const xs = [180, 470, 760], by = 1140, k = 13;
  [0, 1].forEach(i => {
    shadowAt(g, xs[i], by, k);
    crabAt(g, xs[i], by, k, kingO(t, i, { arms: 'dn', eyes: t > tJoin ? 'happy' : blinkEyes(t, 7 + i) }));
    secretBox(g, t, xs[i], by + 10, 7, clamp((t - tJoin - i * .15) / .5), (gg, x, y) => hourglass(gg, x, y - 40, 7, .6, t));
  });
  // "你"走进空位
  if (t < tJoin + .3) withAlpha(g, 1 - clamp((t - tJoin) / .3), () => dashSlot(g, t, 760, by + 10, 320, 420, ''));
  const u = E.out(clamp((t - t0 + .1) / (tWalk + .6 - t0))), x = lerp(1180, 760, u), on = t > tJoin;
  shadowAt(g, x, by, k);
  crabAt(g, x, by - (u < 1 ? Math.round(Math.abs(Math.sin(t * 10)) * 2) * 5 : 0), k, youO(t, { legs: u < 1 ? walkLegs(t, 10) : 0, eyes: on ? 'happy' : 'l', mouth: 'smile', hat: on ? 'crown' : undefined }), true);
  if (on) {
    // 王冠从上面落下来的一下：亮光 + "+1"
    sparkBurst(g, 760, by - 250, t, tJoin, { r: 160 });
    const p = pop(t, tJoin + .3, .35); g.save(); g.translate(760, by - 360); g.scale(p, p); hourglass(g, 0, 0, 7, .6, t); g.restore();
    popTag(g, t, tJoin + .2, 480, 470, '第 3 个，就是你', 44, { fill: C.gold });
  }
}

/* ================= 攻略卡 ================= */
function guide(g, t) {
  const b = pbuf('homeEve', 216, 384); roomBG(b, t, { evening: true }); blit(g, 'homeEve', 5);
  crabAt(g, 280, 1000, 12, youO(t, { pose: 'sit', eyes: 'up' }));
  g.fillStyle = 'rgba(10,8,24,.55)'; g.fillRect(0, 0, W, H);
  const pp = E.out(clamp((t - S('g1') + .3) / .4));
  if (pp <= 0) return;
  g.save(); g.translate(0, (1 - pp) * 500); g.globalAlpha *= pp;
  pbox(g, 60, 280, 840, 800, { k: 6 });
  g.fillStyle = '#3E9E4F'; g.fillRect(72, 292, 816, 76);
  ptext(g, '★ 花钱买快乐卡 ★', 480, 348, 44, C.white, { align: 'center', sh: 1 });
  const rows = [
    [S('g2') - .2, '挑一件{你最烦}的杂事', 470, S('g2') - .1, '洗碗、排队、买菜、跑腿……'],
    [S('g3') - .2, '花点小钱，把它{交出去}', 680, S('g3') - .1, '请人打扫、送菜到家、找人跑腿'],
    [S('g4') - .2, '省下的时间，留给{喜欢的}', 890, S('g4') - .1, '人和事（这一条是推出来的）'],
  ];
  rows.forEach(([t0, s, y, t1, sub]) => {
    if (t < t0 - .1) { g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(100, y - 34, 40, 40); g.fillStyle = C.ink; g.fillRect(106, y - 28, 28, 28); g.fillStyle = 'rgba(255,255,255,.1)'; g.fillRect(164, y - 30, 480, 32); }
    const u = pop(t, t0 - .1, .35); if (u <= 0) return;
    withAlpha(g, clamp(u), () => {
      g.fillStyle = C.green; g.fillRect(100, y - 34, 40, 40); g.fillStyle = C.ink; g.fillRect(106, y - 28, 28, 28); if (t > t0 + .4) checkMark(g, 104, y - 32, 5, C.green);
      prich(g, s, 164, y, 44, C.white, C.gold);
    });
    if (t > t1) withAlpha(g, E.out(clamp((t - t1) / .4)), () => { g.fillStyle = 'rgba(255,255,255,.08)'; g.fillRect(150, y + 26, 680, 70); ptext(g, sub, 170, y + 74, 32, '#CFC6E8'); });
  });
  ptext(g, '（前两条有实验撑着；不用中奖，几十块就能试）', 480, 1040, 26, '#9C93C0', { align: 'center' });
  g.restore();
}

/* ================= 结尾：帮手在洗碗，"你"在沙发上歇着 ================= */
function endScene(g, t) {
  const b = pbuf('homeEve', 216, 384); roomBG(b, t, { evening: true }); blit(g, 'homeEve', 5);
  crabAt(g, 280, 1000, 12, youO(t, { pose: 'sit', eyes: t > S('z1') ? 'happy' : blinkEyes(t, 1), mouth: 'smile' }));
  // 右边的洗碗池：帮手在洗，泡泡往上冒
  g.fillStyle = '#C9D2DD'; g.fillRect(600, 1060, 300, 180); g.fillStyle = '#AEB8C6'; g.fillRect(600, 1060, 300, 16);
  g.fillStyle = '#8A97A8'; g.fillRect(650, 1076, 200, 30); g.fillStyle = '#6B7180'; g.fillRect(740, 1000, 12, 60); g.fillRect(740, 1000, 50, 12);
  crabAt(g, 750, 1060, 8, helperO(t, 1, { arms: Math.floor(t * 4) % 2 ? 'upL' : 'upR' }));
  for (let i = 0; i < 6; i++) { const u = (t * .8 + i / 6) % 1; pixRing(g, 660 + (i * 37) % 180, 1060 - u * 220, 14 + (i % 3) * 5, 14 + (i % 3) * 5, 1, 4, `rgba(255,255,255,${.8 * (1 - u)})`); }
  for (let j = 0; j < 4; j++) { g.fillStyle = C.ink; g.fillRect(870 - 6, 1050 - j * 20 - 6, 70, 18); g.fillStyle = '#FFFFFF'; g.fillRect(870, 1050 - j * 20, 58, 6); }
  dialogBox(g, t, 'd3', PORTRAIT.youHappy);
  if (t > CH('z1', 1) - .2) {
    const p = pop(t, CH('z1', 1) - .2, .35);
    g.save(); g.translate(480, 620); g.scale(p, p);
    pbox(g, -400, -200, 800, 400, { k: 6, fill: '#FFFFFF', rim: '#F4E9D8' });
    ptext(g, '你最想花钱甩掉哪件事？', 0, -110, 44, C.ink, { align: 'center' });
    [['洗碗', '#E5322D'], ['做饭', '#FF8A3D'], ['排队', '#4A8EF0'], ['通勤', '#2E9E5B']].forEach(([s, c], i) => {
      const x = -350 + (i % 2) * 360, y = -50 + Math.floor(i / 2) * 120;
      pbox(g, x, y, 340, 100, { k: 5, fill: c, shadow: false }); ptext(g, s, x + 170, y + 68, 48, C.white, { align: 'center', ol: C.ink, olw: 4 });
    });
    g.restore();
  }
  popTag(g, t, S('z1') - .1, 480, 330, '转给舍不得打车的朋友', 32, { fill: C.gold });
}

/* ================= 片尾 ================= */
function endCard(g, t) {
  const b = pbuf('homeEve', 216, 384); roomBG(b, t, { evening: true }); blit(g, 'homeEve', 5);
  g.fillStyle = 'rgba(10,8,24,.62)'; g.fillRect(0, 0, W, H);
  const p = E.out(clamp((t - SS('card') - .05) / .3));
  g.save(); g.globalAlpha *= p;
  pbox(g, 60, 470, 840, 580, { k: 6, fill: 'rgba(27,23,48,.92)' });
  ptext(g, '假如中了 1000 万，怎么花？', 480, 580, 44, C.white, { align: 'center', sh: 1 });
  prich(g, '省下的时间，', 480, 670, 40, C.white, C.gold, { align: 'center' });
  prich(g, '才是你{真正中的奖}。', 480, 730, 40, C.white, C.gold, { align: 'center' });
  prich(g, '{买时间}，比买东西更开心。', 480, 800, 36, '#CFC6E8', C.gold, { align: 'center' });
  g.fillStyle = 'rgba(255,255,255,.14)'; g.fillRect(130, 850, 700, 4);
  ptext(g, '甜菜  出品', 480, 930, 36, C.amber, { align: 'center' });
  ptext(g, '画面、字幕、音效：Claude 用代码生成 · 配音：CosyVoice 3 合成', 480, 990, 24, '#9C93C0', { align: 'center' });
  g.restore();
}
