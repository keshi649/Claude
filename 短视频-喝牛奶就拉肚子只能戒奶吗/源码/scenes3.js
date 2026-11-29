'use strict';
/* scenes3.js：你的一杯（你的剪刀没全走，还剩一点，大肠里的细菌也帮着吃 → 一次一杯忙得过来；一大瓶、空着肚子喝就忙不过来）→
   攻略卡（一次一杯；跟着饭喝，别空腹；换成酸奶、奶酪或零乳糖奶）→ 结尾（"你"早饭配一杯："早饭配一杯，刚刚好！"；
   "评论区说说：你喝奶会闹肚子吗？"）→ 片尾。 */

/* 小肠里的一个"工位"：剪刀工 + 流过去的糖；n 是这一阵来了多少对糖，speed 是快慢 */
function station(g, t, x0, x1, n, speed, busy, k = 5) {
  const w = x1 - x0, wx = x0 + w * .45;
  for (let i = 0; i < n; i++) {
    const x = x0 + ((t * speed + i * (w + 120) / n) % (w + 120)) - 60, y = 880 + ((i * 37) % 3 - 1) * 45;
    if (x < x0 - 40 || x > x1 + 40) continue;
    const split = !busy && x > wx + 30 ? clamp((x - wx - 30) / 50) : (busy && i % 4 === 0 && x > wx + 30 ? clamp((x - wx - 30) / 50) : 0);
    lactose(g, x, y, k, split);
  }
  worker(g, t, wx, 1150, 10, { mode: busy ? 'busy' : 'work', phase: x0 });
}
function cup(g, t) {
  const b = pbuf('gut', 216, 384); gutBG(b, t); blit(g, 'gut', 5);
  const t2 = S('r2') - .25;
  if (t < t2) {
    // 一个上了年纪、慢慢剪的剪刀工（戴眼镜）；剩下的糖往右边的大肠流，那边的细菌慢慢吃
    for (let i = 0; i < 5; i++) { const x = ((t - SS('cup')) * 130 + i * 280) % 1400 - 150, cut = i % 3 === 0 && x > 660; lactose(g, x, 930, 8, cut ? clamp((x - 660) / 60) : 0, { face: true }); }
    crabAt(g, 440, 1240, 15, { col: '#5DB0A0', hat: 'hard', arms: 'upR', glasses: true, eyes: blinkEyes(t, 9), mouth: 'smile' });
    scissorsIcon(g, 610, 930, 8, (Math.sin(t * 5) + 1) / 2);
    popTag(g, t, CH('r1', 2) - .2, 170, 1140, '还剩一点', 40, { fill: '#9FE3B8' });
    if (t > CH('r1', 3) - .3) {
      const p = pop(t, CH('r1', 3) - .3, .35);
      g.save(); g.translate(760, 560); g.scale(p, p); g.translate(-760, -560);
      gutWindow(g, t, 760, 560, 130, () => { for (let i = 0; i < 3; i++) bacterium(g, t, 700 + i * 60, 600, 4, i, { eat: true }); }, { colon: true });
      g.restore();
      popTag(g, t, CH('r1', 3), 760, 730, '大肠里的细菌也帮着吃', 32, { fill: '#FFD34E' });
    }
    popTag(g, t, SS('cup') + .1, 480, 230, '你的小肠里', 40, { fill: '#FFFFFF' });
    return;
  }
  // 左：一杯，忙得过来；右：一大瓶、空着肚子，忙不过来
  const tR = CH('r2', 2) - .25, tE = CH('r2', 3) - .2, tX = CH('r2', 4) - .2;
  clipRect(g, 0, 0, 540, H, () => station(g, t, 0, 540, 4, 110, false));
  if (t > tR) clipRect(g, 540, 0, 540, H, () => { g.fillStyle = 'rgba(40,10,20,.18)'; g.fillRect(540, 0, 540, H); station(g, t, 540, 1080, t > tE ? 16 : 10, t > tE ? 300 : 200, true); });
  g.fillStyle = C.ink; g.fillRect(535, 0, 10, H);
  milkGlass(g, 270, 470, 8, .85); popTag(g, t, t2 + .1, 270, 560, '一杯', 44, { fill: '#FFFFFF' });
  if (t > CH('r2', 1) - .2) { const p = pop(t, CH('r2', 1) - .2, .3); g.save(); g.translate(270, 680); g.scale(p, p); checkMark(g, -30, -30, 10, C.green); g.restore(); }
  if (t > tR) { const p = pop(t, tR, .3); g.save(); g.translate(810, 470); g.scale(p, p); bigBottle(g, 0, 0, 7); g.restore(); popTag(g, t, tR + .1, 810, 560, '一大瓶', 44, { fill: '#FFFFFF' }); }
  if (t > tE) popTag(g, t, tE, 810, 640, '空着肚子：一下全冲下来', 30, { fill: '#FF8A7A' });
  if (t > tX) {
    for (let i = 0; i < 8; i++) { const u = (t * .9 + i * .125) % 1; gasBubble(g, 600 + (i * 67) % 440, 1150 - u * 600, 15 + (i % 3) * 10, 1 - u); }
    const p = clamp((t - tX) / .3); g.strokeStyle = '#E5322D'; g.lineWidth = 14; g.beginPath(); g.moveTo(760, 640 + 70); g.lineTo(760 + 100 * p, 710 + 100 * p); g.moveTo(860, 710); g.lineTo(860 - 100 * p, 710 + 100 * p); g.stroke();
  }
  source(g, '出处：Martini、Savaiano，1988（同样的乳糖跟着早饭喝，12 人里有症状的从 9 个变成 3 个）', 900, 1238, { col: '#B07080' });
}

/* ================= 攻略卡 ================= */
function guide(g, t) {
  kitchenScene(g, t);
  crabAt(g, 330, 1250, 15, youO(t, { eyes: 'up' }));
  g.fillStyle = 'rgba(10,8,24,.5)'; g.fillRect(0, 0, W, H);
  const pp = E.out(clamp((t - S('g1') + .3) / .4));
  if (pp <= 0) return;
  g.save(); g.translate(0, (1 - pp) * 500); g.globalAlpha *= pp;
  pbox(g, 60, 280, 840, 790, { k: 6 });
  g.fillStyle = '#3E9E4F'; g.fillRect(72, 292, 816, 76);
  ptext(g, '★ 喝奶不闹肚子 ★', 480, 348, 44, C.white, { align: 'center', sh: 1 });
  const rows = [
    [S('g2') - .2, '{一次一杯}（约 200 毫升）', 470, S('g2') - .1, '别一口气灌一大瓶'],
    [S('g3') - .2, '跟着饭喝，别{空腹}', 680, S('g3') - .1, '饭菜让乳糖慢慢往下走'],
    [S('g4') - .2, '换成{酸奶、奶酪}或零乳糖奶', 890, S('g4') - .1, '酸奶里的细菌自带剪刀'],
  ];
  rows.forEach(([t0, s, y, t1, sub]) => {
    if (t < t0 - .1) { g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(100, y - 34, 40, 40); g.fillStyle = C.ink; g.fillRect(106, y - 28, 28, 28); g.fillStyle = 'rgba(255,255,255,.1)'; g.fillRect(164, y - 30, 480, 32); }
    const u = pop(t, t0 - .1, .35); if (u <= 0) return;
    withAlpha(g, clamp(u), () => {
      g.fillStyle = C.green; g.fillRect(100, y - 34, 40, 40); g.fillStyle = C.ink; g.fillRect(106, y - 28, 28, 28); if (t > t0 + .4) checkMark(g, 104, y - 32, 5, C.green);
      prich(g, s, 164, y, 44, C.white, C.gold);
    });
    if (t > t1) withAlpha(g, E.out(clamp((t - t1) / .4)), () => { g.fillStyle = 'rgba(255,255,255,.08)'; g.fillRect(150, y + 26, 620, 70); ptext(g, sub, 170, y + 74, 32, '#CFC6E8'); });
  });
  ptext(g, '（按研究推出来的建议；喝一点就很难受的，问医生）', 480, 1030, 26, '#9C93C0', { align: 'center' });
  g.restore();
}

/* ================= 结尾："你"早饭配一杯 ================= */
function endScene(g, t) {
  kitchenScene(g, t);
  const cx = 330, by = 1210;
  crabAt(g, cx, by, 15, youO(t, { eyes: t > S('z1') ? 'happy' : 'n', mouth: 'smile' }));
  // 早餐桌
  g.fillStyle = '#8A5A35'; g.fillRect(80, 1110, 820, 26); g.fillStyle = '#A0703E'; g.fillRect(80, 1110, 820, 8); g.fillStyle = '#6E4A2E'; g.fillRect(110, 1136, 30, 130); g.fillRect(840, 1136, 30, 130);

  // 盘子：面包、煎蛋
  pixOval(g, 640, 1100, 110, 22, 5, '#FFFFFF'); g.fillStyle = '#E8B060'; g.fillRect(560, 1060, 80, 40); g.fillStyle = '#F6D08A'; g.fillRect(565, 1065, 70, 30);
  pixOval(g, 720, 1085, 40, 18, 5, '#FFFFFF'); pixOval(g, 725, 1082, 15, 10, 5, '#FFC93C');
  // 一杯奶，一口口喝
  const sip = t > S('d3') && Math.floor(t * 1.5) % 3 === 0;
  milkGlass(g, 470, 1110 - (sip ? 40 : 0), 8, .7 - .3 * clamp((t - SS('end')) / 4));
  dialogBox(g, t, 'd3', PORTRAIT.youHappy);
  if (t > CH('z1', 1) - .2) {
    const p = pop(t, CH('z1', 1) - .2, .35);
    g.save(); g.translate(480, 640); g.scale(p, p);
    pbox(g, -380, -170, 760, 340, { k: 6, fill: '#FFFFFF', rim: '#F4E9D8' });
    ptext(g, '你喝奶会闹肚子吗？', 0, -80, 44, C.ink, { align: 'center' });
    pbox(g, -330, -10, 300, 120, { k: 5, fill: '#E5322D', shadow: false }); ptext(g, '会', -180, 70, 56, C.white, { align: 'center', ol: C.ink, olw: 5 });
    pbox(g, 30, -10, 300, 120, { k: 5, fill: '#4A8EF0', shadow: false }); ptext(g, '不会', 180, 70, 56, C.white, { align: 'center', ol: C.ink, olw: 5 });
    g.restore();
  }
  popTag(g, t, S('z1') - .1, 480, 380, '转给一喝奶就跑厕所的朋友', 32, { fill: C.gold });
}

/* ================= 片尾 ================= */
function endCard(g, t) {
  kitchenScene(g, t);
  g.fillStyle = 'rgba(10,8,24,.6)'; g.fillRect(0, 0, W, H);
  const p = E.out(clamp((t - SS('card') - .05) / .3));
  g.save(); g.globalAlpha *= p;
  pbox(g, 60, 470, 840, 580, { k: 6, fill: 'rgba(27,23,48,.92)' });
  ptext(g, '喝牛奶就拉肚子，只能戒奶吗？', 480, 580, 44, C.white, { align: 'center', sh: 1 });
  prich(g, '你的肚子没坏，', 480, 670, 40, C.white, C.gold, { align: 'center' });
  prich(g, '它只是还守着{原始人的规矩}。', 480, 730, 40, C.white, C.gold, { align: 'center' });
  prich(g, '{一次一杯}，跟着饭喝。', 480, 800, 36, '#CFC6E8', C.gold, { align: 'center' });
  g.fillStyle = 'rgba(255,255,255,.14)'; g.fillRect(130, 850, 700, 4);
  ptext(g, '甜菜  出品', 480, 930, 36, C.amber, { align: 'center' });
  ptext(g, '画面、字幕、音效：Claude 用代码生成 · 配音：CosyVoice 3 合成', 480, 990, 24, '#9C93C0', { align: 'center' });
  g.restore();
}
