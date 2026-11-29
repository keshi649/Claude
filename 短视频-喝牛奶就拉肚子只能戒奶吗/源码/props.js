'use strict';
/* props.js：本片的场景和道具——早上的厨房、牛奶（盒装、杯、一大瓶、早餐奶、奶茶、拿铁）、实验室和呼气袋、100 人的小格子、
   肠子里面（小肠的剪刀工、大肠的细菌食堂、手拉手的两颗糖）、上学的孩子、原始人的山洞、便利店的货架、欧洲的牧场和饥荒；
   想法泡泡、挂钟。全部程序画的像素图。
   背景缓冲 216×384（每个像素 5 个屏幕像素），小怪按 k=10 或 15 画，和背景的像素对齐。 */

/* ================= 小怪：直接按整数倍画到屏幕上 ================= */
/* (cx, by)：身体中线、脚底（屏幕坐标）；k：一个世界像素占几个屏幕像素 */
function crabAt(g, cx, by, k, o = {}, flip = false) {
  const c = clawd(o), x = Math.round(cx - 12 * k), y = Math.round(by - 16 * k);
  g.save(); g.imageSmoothingEnabled = false;
  if (!flip) g.drawImage(c, x - CL_OX * k, y - CL_OY * k, CL_W * k, CL_H * k);
  else { g.translate(x + 24 * k, y - CL_OY * k); g.scale(-1, 1); g.drawImage(c, -CL_OX * k, 0, CL_W * k, CL_H * k); }
  g.restore();
}
/* 小怪身上某个世界像素（相对身体左上角）在屏幕上的位置 */
function crabPt(cx, by, k, lx, ly, flip = false) { return [Math.round(cx - 12 * k) + (flip ? 24 - lx : lx) * k, Math.round(by - 16 * k) + ly * k]; }
/* "你"：红领巾、会眨眼 */
const youO = (t, o = {}) => Object.assign({ scarf: true, eyes: blinkEyes(t, 1) }, o);
/* 其他人：换颜色、换帽子 */
const PEOPLE = [
  { col: TONES.blue, hat: 'cap' }, { col: TONES.green }, { col: TONES.purple, glasses: true }, { col: TONES.yellow, hat: 'straw' },
  { col: TONES.pink }, { col: TONES.teal, hat: 'band' }, { col: TONES.gray, glasses: true }, { col: '#8FB8E8' },
];
const person = (i, o = {}) => Object.assign({}, PEOPLE[i % PEOPLE.length], o);
/* 系列里的卡通原始人：戴骨头发饰、豹纹头带 */
const cavemanO = (t, o = {}) => Object.assign({ col: '#C98A5E', hat: 'bone', eyes: blinkEyes(t, 4) }, o);
/* 脚下的影子 */
function shadowAt(g, cx, by, k, w = 20) { g.save(); g.fillStyle = 'rgba(0,0,0,.22)'; g.fillRect(Math.round(cx - w / 2 * k), by, Math.round(w * k), k); g.fillRect(Math.round(cx - (w / 2 - 2) * k), by + k, Math.round((w - 4) * k), k); g.restore(); }

/* ================= 画面元素 ================= */
function clipRect(g, x, y, w, h, fn) { g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); fn(); g.restore(); }
function clipOval(g, cx, cy, rx, ry, fn) { g.save(); g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, TAU); g.clip(); fn(); g.restore(); }
/* 颜色插值 */
function mixHex(a, b, u) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const ch = s => [(s >> 16) & 255, (s >> 8) & 255, s & 255];
  const [r1, g1, b1] = ch(pa), [r2, g2, b2] = ch(pb);
  const f = (x, y) => Math.round(x + (y - x) * clamp(u)).toString(16).padStart(2, '0');
  return '#' + f(r1, r2) + f(g1, g2) + f(b1, b2);
}
/* 像素椭圆环 */
function pixRing(g, cx, cy, rx, ry, th, k, col, col2) {
  const nx = Math.ceil(rx / k), ny = Math.ceil(ry / k);
  for (let j = -ny; j <= ny; j++) for (let i = -nx; i <= nx; i++) {
    const x = (i + .5) * k / rx, y = (j + .5) * k / ry, r = x * x + y * y;
    const xi = (i + .5) * k / (rx - th * k), yi = (j + .5) * k / (ry - th * k), ri2 = xi * xi + yi * yi;
    if (r <= 1 && ri2 > 1) { g.fillStyle = col2 && (i + j) % 4 === 0 ? col2 : col; g.fillRect(Math.round(cx + i * k), Math.round(cy + j * k), k, k); }
  }
}
/* 像素实心椭圆（屏幕坐标，k 像素一格） */
function pixOval(g, cx, cy, rx, ry, k, col) {
  g.fillStyle = col;
  for (let j = -Math.ceil(ry / k); j <= Math.ceil(ry / k); j++) {
    const y = (j + .5) * k / ry; if (Math.abs(y) > 1) continue;
    const hw = Math.round(rx * Math.sqrt(1 - y * y) / k) * k;
    g.fillRect(Math.round(cx - hw), Math.round(cy + j * k), hw * 2, k);
  }
}
function pixArrow(g, x0, y0, x1, y1, k, col, u = 1) {
  const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), n = Math.floor(L * u / k);
  g.fillStyle = col;
  for (let i = 0; i < n; i++) if (i % 3 !== 2) g.fillRect(Math.round(x0 + dx * i * k / L - k / 2), Math.round(y0 + dy * i * k / L - k / 2), k, k);
  if (u >= 1) { const a = Math.atan2(dy, dx); for (const s of [-1, 1]) for (let i = 1; i <= 3; i++) g.fillRect(Math.round(x1 - Math.cos(a + s * .6) * i * k - k / 2), Math.round(y1 - Math.sin(a + s * .6) * i * k - k / 2), k, k); }
}

/* 像素对勾 / 叉 */
function checkMark(g, x, y, k = 6, col = C.green) { g.fillStyle = col; [[0, 2], [1, 3], [2, 4], [3, 3], [4, 2], [5, 1], [6, 0]].forEach(([i, j]) => g.fillRect(x + i * k, y + j * k, k, k)); }
/* 便利贴：(x,y) 中心；lines 一两行字 */
function stickyNote(g, x, y, w, h, lines, o = {}) {
  g.save(); g.translate(Math.round(x), Math.round(y)); g.rotate(o.rot || 0);
  g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(-w / 2 + 10, -h / 2 + 10, w, h);
  g.fillStyle = o.fill || '#FFE27A'; g.fillRect(-w / 2, -h / 2, w, h);
  g.fillStyle = o.band || 'rgba(0,0,0,.08)'; g.fillRect(-w / 2, -h / 2, w, 18);
  const px = o.px || 40;
  lines.forEach((s, i) => prich(g, s, 0, (i - (lines.length - 1) / 2) * px * 1.3 + px * .42, px, C.ink, o.hl || '#C0392B', { align: 'center' }));
  g.restore();
}
/* 好感度血条：(x,y) 左上；v 0..1 剩多少；lost 0..1 刚掉的那一截（红色闪） */
function hpBar(g, x, y, w, v, o = {}) {
  const h = o.h || 48, k = 6;
  g.save();
  g.fillStyle = C.ink; g.fillRect(x - k, y - k, w + 2 * k, h + 2 * k);
  g.fillStyle = '#3B3363'; g.fillRect(x, y, w, h);
  const vv = clamp(v), lost = clamp(o.lost || 0);
  if (lost > vv) { g.fillStyle = '#FF5A4F'; g.fillRect(x, y, Math.round(w * lost / 6) * 6, h); }
  g.fillStyle = o.col || C.green; g.fillRect(x, y, Math.round(w * vv / 6) * 6, h);
  g.fillStyle = 'rgba(255,255,255,.25)'; g.fillRect(x, y, Math.round(w * vv / 6) * 6, k);
  for (let i = 1; i < 10; i++) { g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(x + Math.round(w * i / 10), y, 3, h); }
  g.restore();
}
/* 竖的柱子（打分）：(x, by) 底边中心 */
function scoreBar(g, x, by, w, hgt, col) {
  g.fillStyle = C.ink; g.fillRect(Math.round(x - w / 2 - 6), Math.round(by - hgt - 6), w + 12, Math.round(hgt + 6));
  g.fillStyle = col; g.fillRect(Math.round(x - w / 2), Math.round(by - hgt), w, Math.round(hgt));
  g.fillStyle = 'rgba(255,255,255,.3)'; g.fillRect(Math.round(x - w / 2), Math.round(by - hgt), 12, Math.round(hgt));
}
/* 星星（"主角"徽章） */
function pixStar(g, x, y, k, col = C.gold, col2 = '#FFF2A8') {
  const rows = ['....#....', '...###...', '#########', '.#######.', '..#####..', '.###.###.', '.##...##.'];
  rows.forEach((r, j) => { for (let i = 0; i < 9; i++) if (r[i] === '#') { g.fillStyle = (j < 3 && i < 5) ? col2 : col; g.fillRect(Math.round(x + (i - 4.5) * k), Math.round(y + (j - 3.5) * k), k, k); } });
}
/* 像素爱心 */
function iconHeart(g, x, y, k = 6, col = '#FF6F8E') {
  g.fillStyle = col;
  ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'].forEach((r, j) => { for (let i = 0; i < 7; i++) if (r[i] === '#') g.fillRect(Math.round(x + (i - 3.5) * k), Math.round(y + (j - 3) * k), k, k); });
}
/* 灯泡（获得情报的图标） */
function bulbIcon(g, x, y, k, on = 1) {
  const rows = ['..#####..', '.#yyyyy#.', '#yyywyyy#', '#yyyyyyy#', '#yyyyyyy#', '.#yyyyy#.', '..#yyy#..', '..#sss#..', '..#sss#..', '...###...'];
  const pal = { '#': C.ink, y: on ? '#FFE066' : '#C9C2A8', w: '#FFFFFF', s: '#9AA1AD' };
  rows.forEach((r, j) => { for (let i = 0; i < 9; i++) if (pal[r[i]]) { g.fillStyle = pal[r[i]]; g.fillRect(Math.round(x + (i - 4.5) * k), Math.round(y + (j - 5) * k), k, k); } });
  if (on) for (let i = 0; i < 8; i++) { const a = i * TAU / 8; g.fillStyle = '#FFE066'; g.fillRect(Math.round(x + Math.cos(a) * 9 * k - k), Math.round(y - k + Math.sin(a) * 9 * k - k), 2 * k, 2 * k); }
}
/* 想法气泡（云朵形）：(x,y) 中心，尾巴的小圆点朝 (tx,ty) */
function thoughtBubble(g, x, y, w, h, s, tx, ty, o = {}) {
  const px = o.px || 36;
  g.save();
  const bub = (cx, cy, rx, ry) => { pixOval(g, cx, cy, rx + 6, ry + 6, 6, C.ink); pixOval(g, cx, cy, rx, ry, 6, o.fill || '#FFFFFF'); };
  for (let i = 1; i <= 2; i++) { const u = i / 3; bub(lerp(tx, x, u * .7), lerp(ty, y + h / 2, u * .7), 6 + i * 6, 6 + i * 5); }
  bub(x, y, w / 2, h / 2);
  prich(g, s, x, y + px * .38, px, C.ink, o.hl || '#C0392B', { align: 'center' });
  g.restore();
}

/* ================= 背景 ================= */
/* 浅色方格纸 */
function bgPaper(g, c1 = '#FBF6EA', c2 = 'rgba(120,150,200,.12)') {
  g.fillStyle = c1; g.fillRect(0, 0, W, H);
  g.fillStyle = c2; for (let x = 0; x < W; x += 48) g.fillRect(x, 0, 2, H); for (let y = 0; y < H; y += 48) g.fillRect(0, y, W, 2);
}
/* 深色网格（会慢慢往下走） */
function bgGrid(g, t, c1 = '#1C2238', c2 = 'rgba(120,200,255,.08)') {
  g.fillStyle = c1; g.fillRect(0, 0, W, H);
  g.fillStyle = c2; for (let x = 0; x < W; x += 48) g.fillRect(x, 0, 2, H); for (let y = (t * 12) % 48; y < H; y += 48) g.fillRect(0, y, W, 2);
}
/* 字符画按 k 倍画到屏幕上，(x, y) 是中心 */
function pix(g, rows, pal, x, y, k, o = {}) {
  const h = rows.length, w = Math.max(...rows.map(r => r.length));
  const x0 = Math.round(x - w * k / 2), y0 = Math.round(y - h * k / 2);
  rows.forEach((r, j) => { for (let i = 0; i < r.length; i++) { const c = pal[r[i]]; if (c) { g.fillStyle = c; g.fillRect(x0 + (o.flip ? w - 1 - i : i) * k, y0 + j * k, k, k); } } });
}

/* 办公室（缓冲 108×192，P=10）：墙、右边一扇窗（窗外是楼）、挂钟、绿植、木地板（地平线 y=113） */


/* ================= 通用的光、星 ================= */
/* 柔光：(x, y) 中心、r 半径的径向渐变（屏幕坐标） */
function glow(g, x, y, r, col, a = 1) {
  g.save(); g.globalAlpha *= a; g.globalCompositeOperation = 'lighter';
  const gr = g.createRadialGradient(x, y, 0, x, y, r);
  gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r); g.restore();
}
/* 星：按种子撒在 (x0,y0,w,h) 里，一闪一闪；k 像素大小 */
function starField(g, t, n, x0, y0, w, h, k = 5, seed = 1) {
  for (let i = 0; i < n; i++) {
    const x = x0 + hash(i, seed) * w, y = y0 + hash(i, seed, 7) * h, tw = .5 + .5 * Math.sin(t * (1.5 + hash(i, 3) * 3) + i);
    const big = hash(i, seed, 9) > .9;
    g.fillStyle = `rgba(255,${230 + Math.round(hash(i, 5) * 25)},${200 + Math.round(hash(i, 6) * 55)},${.35 + .65 * tw})`;
    g.fillRect(Math.round(x / k) * k, Math.round(y / k) * k, k, k);
    if (big && tw > .7) { g.fillRect(Math.round(x / k) * k - k, Math.round(y / k) * k, 3 * k, k); g.fillRect(Math.round(x / k) * k, Math.round(y / k) * k - k, k, 3 * k); }
  }
}

/* ================= 本片的场景 ================= */

/* 挂钟（屏幕坐标）：min 从 0 点起的分钟数 */
function wallClock(g, x, y, r, min) {
  pixOval(g, x, y, r + 8, r + 8, 4, C.ink); pixOval(g, x, y, r, r, 4, '#FFFFFF');
  for (let i = 0; i < 12; i++) { const a = i * TAU / 12; g.fillStyle = C.ink; g.fillRect(Math.round(x + Math.cos(a) * r * .8) - 3, Math.round(y + Math.sin(a) * r * .8) - 3, 6, 6); }
  const hA = ((min / 60) % 12) / 12 * TAU - Math.PI / 2, mA = (min % 60) / 60 * TAU - Math.PI / 2;
  g.strokeStyle = C.ink; g.lineCap = 'square'; g.lineWidth = 8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(hA) * r * .5, y + Math.sin(hA) * r * .5); g.stroke();
  g.strokeStyle = '#E5322D'; g.lineWidth = 6; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(mA) * r * .75, y + Math.sin(mA) * r * .75); g.stroke();
}

/* 想法泡泡（白），尾巴指向 (tx, ty) */
function bubble(g, x, y, rx, ry, tx, ty, o = {}) {
  if (tx != null) [[.72, 18], [.45, 12], [.2, 8]].forEach(([u, r]) => { const bx = lerp(tx, x, u * .7 + .1), by = lerp(ty, y, u * .7 + .1); pixOval(g, bx, by, r + 4, r + 4, 4, C.ink); pixOval(g, bx, by, r, r, 4, '#FFFFFF'); });
  pixOval(g, x, y, rx + 8, ry + 8, 4, C.ink); pixOval(g, x, y, rx, ry, 4, o.fill || '#FFFFFF');
}

/* 只画落在 (x0,y0)~(x1,y1) 里的那一截（窗户里的云、鸟） */
function prectIn(b, x, y, w, h, c, x0, y0, x1, y1) {
  const a = Math.max(x, x0), t = Math.max(y, y0), r = Math.min(x + w, x1), d = Math.min(y + h, y1);
  if (r > a && d > t) prect(b, a, t, r - a, d - t, c);
}

/* ---------- 早上的厨房（缓冲 216×384，P=5）：地面从 y=238 开始（屏幕 1190） ---------- */
function kitchenBG(b, t) {
  pbands(b, 0, 216, [[0, '#F2DDB8'], [120, '#F5E6C8'], [238, '#F5E6C8']], 3);
  for (let x = 4; x < 216; x += 10) prect(b, x, 0, 2, 132, 'rgba(205,160,105,.16)');
  // 吊柜
  prect(b, 0, 12, 100, 62, '#B87A45'); prect(b, 2, 14, 47, 58, '#D9A066'); prect(b, 51, 14, 47, 58, '#D9A066');
  prect(b, 2, 14, 47, 2, '#E8B985'); prect(b, 51, 14, 47, 2, '#E8B985');
  prect(b, 43, 38, 2, 10, '#7A4E2A'); prect(b, 55, 38, 2, 10, '#7A4E2A'); prect(b, 0, 72, 100, 3, '#9C6536');
  // 窗：早上的天、刚升起来的太阳、云、两只鸟
  prect(b, 114, 22, 86, 96, '#FFFFFF');
  pbands(b, 118, 78, [[26, '#86C9F0'], [56, '#B5DDF4'], [84, '#FFE2AE'], [114, '#FFC98A']], 3);
  pdisc(b, 170, 106, 13, '#FFE9A8'); pdisc(b, 170, 106, 9, '#FFF7DC');
  for (let i = 0; i < 3; i++) {
    const cx = 118 + ((i * 37 + t * 2.4) % 110) - 16, cy = 36 + i * 13;
    [[0, 0, 14, 3], [3, -2, 7, 2], [-3, 2, 18, 2]].forEach(([dx, dy, w, h]) => prectIn(b, cx + dx, cy + dy, w, h, i === 1 ? '#FFF4E6' : '#FFFFFF', 118, 26, 196, 114));
  }
  for (let i = 0; i < 2; i++) {
    const bx = 118 + ((i * 50 + t * 9) % 96), by = 48 + i * 9 + Math.round(Math.sin(t * 3 + i) * 2), up = Math.floor(t * 6 + i) % 2;
    prectIn(b, bx, by + up, 2, 1, '#3B3550', 118, 26, 196, 114); prectIn(b, bx + 2, by + 1 - up, 2, 1, '#3B3550', 118, 26, 196, 114);
  }
  prect(b, 155, 26, 3, 88, '#FFFFFF'); prect(b, 118, 68, 78, 3, '#FFFFFF'); prect(b, 110, 114, 94, 5, '#E8E2D8');
  const sw = Math.round(Math.sin(t * 1.3) * 1.5);
  prect(b, 102, 18, 106, 3, '#8A5A35');
  [104, 194].forEach(x => { for (let j = 0; j < 6; j++) prect(b, x + j * 2 + (j > 3 ? sw : 0), 21, 2, 100, j % 2 ? '#7FC08C' : '#9ED6A8'); });
  // 冰箱
  prect(b, 4, 82, 46, 156, '#C9D2DD'); prect(b, 6, 84, 42, 152, '#EEF2F6'); prect(b, 6, 150, 42, 2, '#C9D2DD');
  prect(b, 42, 100, 2, 34, '#AEB8C6'); prect(b, 42, 160, 2, 40, '#AEB8C6');
  [[12, 96, '#FF6F8E'], [32, 98, '#5EC8FF'], [14, 128, '#FFD34E']].forEach(([x, y, c]) => prect(b, x, y, 4, 4, c));
  prect(b, 20, 108, 14, 16, '#FFFFFF'); [111, 114, 117, 120].forEach((y, i) => prect(b, 22, y, 10 - (i % 2) * 3, 1, '#9C93C0'));
  // 瓷砖、台面、柜门
  for (let y = 132; y < 180; y += 8) for (let x = 52; x < 216; x += 8) { prect(b, x, y, 8, 8, '#DCEAF2'); prect(b, x + 1, y + 1, 6, 6, '#EEF6FA'); }
  prect(b, 50, 178, 166, 6, '#E9E4DA'); prect(b, 50, 184, 166, 2, '#CFC6B8'); prect(b, 50, 186, 166, 52, '#C98F5E');
  for (let x = 54; x < 214; x += 40) { prect(b, x, 190, 36, 44, '#D9A066'); prect(b, x + 30, 206, 2, 10, '#7A4E2A'); }
  // 台面上：水壶冒热气、烤面包机（面包隔一会儿弹出来）、绿植、果盘
  prect(b, 62, 164, 16, 14, '#E5322D'); prect(b, 64, 160, 12, 4, '#E5322D'); prect(b, 76, 166, 6, 3, '#E5322D'); prect(b, 66, 158, 8, 2, '#1B1730');
  for (let i = 0; i < 3; i++) { const u = (t * .7 + i / 3) % 1; pdither(b, 64 + Math.round(Math.sin(t * 2 + i) * 2), 154 - Math.round(u * 24), 6, 3, '#FFFFFF', .6 * (1 - u)); }
  const up = Math.round(Math.max(0, Math.sin(t * 1.6)) ** 6 * 8);
  prect(b, 96, 166 - up, 6, 8, '#E8B060'); prect(b, 104, 166 - up, 6, 8, '#E8B060');
  prect(b, 92, 164, 22, 14, '#C3CAD6'); prect(b, 94, 166, 18, 2, '#1B1730'); prect(b, 110, 170, 3, 2, '#5A6070');
  prect(b, 196, 166, 10, 12, '#C9733E'); for (let i = 0; i < 6; i++) pdisc(b, 198 + (i % 3) * 3, 158 + Math.floor(i / 3) * 4 - (i % 2), 3, i % 2 ? '#5A9E45' : '#7DBB57');
  pell(b, 160, 175, 12, 3, '#F4F1EA'); pdisc(b, 154, 171, 4, '#FF6F5E'); pdisc(b, 161, 170, 4, '#FFD34E'); pdisc(b, 167, 172, 3, '#8BCB5A');
  // 地砖
  prect(b, 0, 238, 216, 146, '#EEDDBB');
  for (let y = 240; y < 384; y += 10) for (let x = (Math.floor(y / 10) % 2) * 10; x < 216; x += 20) prect(b, x, y, 10, 10, '#E2CCA4');
  prect(b, 0, 238, 216, 2, '#B9976C');
}

/* ---------- 牛奶：(cx, by) 是底边中心，k 是一格几像素 ---------- */
const CARTON = [
  '....kkkk....', '....kbbk....', '...kwwwwk...', '..kwwwwwwk..', '.kwwwwwwwwk.', 'kkkkkkkkkkkk',
  'kwwwwwwwwwwk', 'kbbbbbbbbbbk', 'kbbbbbbbbbbk', 'kbbbbbbbbbbk', 'kwwwwwwwwwwk', 'kwwkkwwwwwwk',
  'kwkkkwwwkkwk', 'kwwkwwwwkkwk', 'kwwwwwwwwwwk', 'kwwwwkkwwwwk', 'kwwwwkkwwwwk', 'kkkkkkkkkkkk'];
function milkCarton(g, cx, by, k = 5) {
  pix(g, CARTON, { k: C.ink, w: '#FFFFFF', b: '#4A8EF0' }, cx, by - 9 * k, k);
  if (k >= 8) ptext(g, '牛奶', cx, by - 9.6 * k, Math.round(k * 2.4 / 12) * 12, '#FFFFFF', { align: 'center' });
}
/* 一杯奶：fill 是装了几成 */
function milkGlass(g, cx, by, k = 5, fill = .8, o = {}) {
  const w = 8, h = 11, x = Math.round(cx - w / 2 * k), y = by - h * k;
  g.fillStyle = '#9FB8CC'; g.fillRect(x, y, k, h * k); g.fillRect(x + (w - 1) * k, y, k, h * k); g.fillRect(x + k, by - k, (w - 2) * k, k);
  g.fillStyle = 'rgba(220,238,250,.55)'; g.fillRect(x + k, y, (w - 2) * k, (h - 1) * k);
  const lv = Math.round((h - 2) * clamp(fill));
  if (lv > 0) { g.fillStyle = o.col || '#FFFFFF'; g.fillRect(x + k, by - (lv + 1) * k, (w - 2) * k, lv * k); g.fillStyle = o.top || '#FFF3DA'; g.fillRect(x + k, by - (lv + 1) * k, (w - 2) * k, k); }
  g.fillStyle = 'rgba(255,255,255,.8)'; g.fillRect(x + 2 * k, y + 2 * k, k, 3 * k);
}
/* 一大瓶（1 升的塑料奶瓶，带提手） */
function bigBottle(g, cx, by, k = 5) {
  const x = Math.round(cx - 5 * k), y = by - 18 * k;
  g.fillStyle = C.ink; g.fillRect(x + 3 * k, y - 2 * k, 4 * k, 3 * k); g.fillRect(x, y + 2 * k, 10 * k, 16 * k); g.fillRect(x + k, y, 8 * k, 3 * k);
  g.fillStyle = '#4A8EF0'; g.fillRect(x + 4 * k, y - k, 2 * k, 2 * k);
  g.fillStyle = '#FFFFFF'; g.fillRect(x + k, y + 3 * k, 8 * k, 14 * k); g.fillRect(x + 2 * k, y + k, 6 * k, 2 * k);
  g.fillStyle = '#4A8EF0'; g.fillRect(x + k, y + 8 * k, 8 * k, 4 * k);
  g.fillStyle = C.ink; g.fillRect(x + 10 * k, y + 4 * k, 2 * k, 6 * k); g.fillRect(x + 9 * k, y + 4 * k, 2 * k, k); g.fillRect(x + 9 * k, y + 9 * k, 2 * k, k);
  ptext(g, '1L', cx, y + 11.4 * k, Math.max(12, Math.round(k * 2.4 / 12) * 12), '#FFFFFF', { align: 'center' });
}
/* 早餐奶（小盒带吸管）、奶茶（珍珠）、拿铁（纸杯） */
function boxMilk(g, cx, by, k = 5, col = '#FF8A5C') {
  const x = Math.round(cx - 3.5 * k), y = by - 10 * k;
  g.fillStyle = C.ink; g.fillRect(x, y, 7 * k, 10 * k); g.fillStyle = '#FFFFFF'; g.fillRect(x + k, y + k, 5 * k, 8 * k);
  g.fillStyle = col; g.fillRect(x + k, y + 4 * k, 5 * k, 3 * k);
  g.fillStyle = '#F2F2F2'; g.fillRect(x + 4 * k, y - 4 * k, k, 5 * k); g.fillRect(x + 4 * k, y - 4 * k, 2 * k, k);
}
function teaCup(g, cx, by, k = 5) {
  const x = Math.round(cx - 4 * k), y = by - 12 * k;
  g.fillStyle = C.ink; g.fillRect(x, y, 8 * k, 12 * k); g.fillRect(x - k, y - k, 10 * k, 2 * k);
  g.fillStyle = '#E9C9A0'; g.fillRect(x + k, y + k, 6 * k, 10 * k); g.fillStyle = '#F6E2C6'; g.fillRect(x + k, y + k, 6 * k, 2 * k);
  g.fillStyle = '#3B2618'; [[2, 8], [4, 9], [3, 10], [5, 8], [2, 10]].forEach(([i, j]) => g.fillRect(x + i * k, y + j * k, k, k));
  g.fillStyle = '#FF6F8E'; g.fillRect(x + 5 * k, y - 6 * k, k, 7 * k);
}
function latte(g, cx, by, k = 5) {
  const x = Math.round(cx - 4 * k), y = by - 11 * k;
  g.fillStyle = C.ink; g.fillRect(x, y, 8 * k, 11 * k); g.fillRect(x - k, y - 2 * k, 10 * k, 3 * k);
  g.fillStyle = '#FFFFFF'; g.fillRect(x + k, y + k, 6 * k, 9 * k); g.fillStyle = '#B07A4C'; g.fillRect(x + k, y + 4 * k, 6 * k, 3 * k);
  g.fillStyle = '#E8E2D8'; g.fillRect(x, y - k, 8 * k, k);
  ptext(g, '拿铁', cx, y + 6.4 * k, Math.max(12, Math.round(k * 2 / 12) * 12), '#FFFFFF', { align: 'center' });
}
/* 木桶装奶（欧洲那段） */
function bucket(g, cx, by, k = 5) {
  const x = Math.round(cx - 5 * k), y = by - 9 * k;
  g.fillStyle = C.ink; g.fillRect(x, y, 10 * k, 9 * k);
  g.fillStyle = '#A0703E'; g.fillRect(x + k, y + k, 8 * k, 7 * k); g.fillStyle = '#7A5230'; g.fillRect(x + k, y + 3 * k, 8 * k, k); g.fillRect(x + k, y + 6 * k, 8 * k, k);
  g.fillStyle = '#FFFFFF'; g.fillRect(x + k, y + k, 8 * k, k);
  g.strokeStyle = C.ink; g.lineWidth = k; g.beginPath(); g.arc(cx, y, 4 * k, Math.PI, 0); g.stroke();
}
/* 牛奶滴（小图标） */
function milkDrop(g, x, y, k = 5) { pix(g, ['..k..', '.kwk.', 'kwwwk', 'kwwwk', '.kkk.'], { k: C.ink, w: '#FFFFFF' }, x, y, k); }

/* ---------- 实验室（缓冲 216×384）：白板、百叶窗、架子上的瓶子 ---------- */
function labBG(b, t) {
  pbands(b, 0, 216, [[0, '#E3EEF7'], [150, '#EDF4FA'], [222, '#EDF4FA']], 3);
  prect(b, 0, 0, 216, 6, '#C9D8E6'); prect(b, 0, 216, 216, 6, '#C9D8E6');
  prect(b, 12, 30, 114, 74, '#8E9CAD'); prect(b, 14, 32, 110, 70, '#FFFFFF'); prect(b, 14, 100, 110, 4, '#B8C4D2');
  prect(b, 20, 98, 10, 2, '#FF5A4F'); prect(b, 34, 98, 10, 2, '#4A8EF0');
  prect(b, 140, 24, 64, 82, '#AFC2D4');
  for (let y = 26; y < 104; y += 4) prect(b, 142, y, 60, 2, (y / 4) % 2 ? '#F4F8FB' : '#DCE6EF');
  prect(b, 140, 120, 66, 3, '#8E9CAD'); prect(b, 140, 152, 66, 3, '#8E9CAD');
  [[146, 120, '#5EC8FF'], [158, 120, '#FFD34E'], [172, 120, '#9FE3B8'], [186, 120, '#FF9DB5'], [150, 152, '#C9B8FF'], [166, 152, '#5EC8FF'], [182, 152, '#FFFFFF']].forEach(([x, y, c], i) => {
    prect(b, x, y - 12, 8, 12, '#BFD0E0'); prect(b, x + 1, y - 7 - (i % 3), 6, 6 + (i % 3), c); prect(b, x + 2, y - 15, 4, 3, '#BFD0E0');
  });
  prect(b, 0, 222, 216, 162, '#D2DCE7');
  for (let x = 0; x < 216; x += 24) prect(b, x, 222, 1, 162, 'rgba(120,140,170,.18)');
  // 天花板的灯
  [40, 110, 180].forEach(x => { prect(b, x - 14, 0, 28, 3, '#FFFFFF'); pdither(b, x - 18, 3, 36, 6, '#FFFFFF', .3); });
}
/* 呼气袋：吸气呼气一鼓一瘪（测氢的意思） */
function breathBag(g, x, y, t, i = 0) {
  const u = .6 + .4 * Math.sin(t * 2.2 + i * 1.7), r = Math.round(4 + 2 * u);
  pixOval(g, x, y, (r + 1) * 5, (r + 2) * 5, 5, C.ink); pixOval(g, x, y, r * 5, (r + 1) * 5, 5, '#BFE6FA');
  g.fillStyle = '#FFFFFF'; g.fillRect(x - 10, y - r * 5 + 10, 10, 10);
  g.fillStyle = C.ink; g.fillRect(x - 5, y + (r + 1) * 5, 10, 20);
}
/* 实验杯：外面看不出装了多少（"?"） */
function mysteryCup(g, cx, by, k = 5, s = '?') {
  const x = Math.round(cx - 4 * k), y = by - 9 * k;
  g.fillStyle = C.ink; g.fillRect(x, y, 8 * k, 9 * k); g.fillStyle = '#F4F1EA'; g.fillRect(x + k, y + k, 6 * k, 7 * k);
  g.fillStyle = C.ink; g.fillRect(x + 8 * k, y + 2 * k, 2 * k, 4 * k); g.fillStyle = '#F4F1EA'; g.fillRect(x + 8 * k, y + 3 * k, k, 2 * k);
  ptext(g, s, cx, y + 6.6 * k, Math.round(k * 4.8 / 12) * 12, '#4A8EF0', { align: 'center' });
}

/* ---------- 100 个人的小格子：红的是闹肚子的 ---------- */
function miniCrab(g, x, y, k, col) {
  g.fillStyle = col; g.fillRect(x + k, y, 5 * k, 3 * k); g.fillRect(x, y + k, k, k); g.fillRect(x + 6 * k, y + k, k, k);
  g.fillRect(x + k, y + 3 * k, k, k); g.fillRect(x + 3 * k, y + 3 * k, k, k); g.fillRect(x + 5 * k, y + 3 * k, k, k);
  g.fillStyle = 'rgba(27,23,48,.75)'; g.fillRect(x + 2 * k, y + k, k, k); g.fillRect(x + 4 * k, y + k, k, k);
}
/* (x0, y0) 左上角；nRed 个人在 tOn 以后一个个变红（打散的顺序） */
function crowdGrid(g, t, x0, y0, nRed, tOn, o = {}) {
  const k = o.k || 4, px = o.pitch || 36, py = o.pitchY || 30, seed = o.seed || 3;
  const order = [...Array(100).keys()].sort((a, b) => hash(a, seed) - hash(b, seed));
  const rank = new Map(order.map((v, i) => [v, i]));
  const dur = o.dur || .9;
  for (let i = 0; i < 100; i++) {
    const r = rank.get(i), red = r < nRed && t > tOn + (nRed > 1 ? r / (nRed - 1) : 0) * dur;
    const x = x0 + (i % 10) * px, y = y0 + Math.floor(i / 10) * py;
    miniCrab(g, x, y - (red ? Math.round(Math.abs(Math.sin(t * 12 + i)) * 4) : 0), k, red ? '#FF5A4F' : (o.base || '#B9B2D6'));
  }
}

/* ---------- 肠子里面（缓冲 216×384）：上面一条血管，上下两排绒毛，中间是通道 ---------- */
/* colon：大肠（颜色深、褶子大、没有绒毛） */
function gutBG(b, t, o = {}) {
  const colon = o.colon;
  const lumen = colon ? '#6B3446' : '#F7CBD3', wall = colon ? '#B65E6C' : '#E58C9C', wall2 = colon ? '#9A4656' : '#C96F80', tip = colon ? '#C97482' : '#F2A8B4';
  pbands(b, 0, 216, colon ? [[0, '#5A2A3A'], [110, '#6B3446'], [240, '#7A3C4E'], [384, '#7A3C4E']] : [[0, '#F2BCC6'], [110, '#F7CBD3'], [240, '#FAD6DC'], [384, '#FAD6DC']], 3);
  // 血管（只有小肠画）：红色管子，里面流着红细胞
  if (!colon) {
    prect(b, 0, 46, 216, 34, '#B8323F'); prect(b, 0, 48, 216, 30, '#D9475A'); prect(b, 0, 50, 216, 3, '#E86A7A');
    for (let i = 0; i < 16; i++) { const x = ((i * 31 + t * 22) % 240) - 12, y = 56 + (i * 7) % 18; pell(b, x, y, 3, 2, '#F07A88'); }
  }
  // 上壁
  prect(b, 0, colon ? 0 : 80, 216, colon ? 96 : 18, wall2); prect(b, 0, colon ? 0 : 82, 216, colon ? 92 : 14, wall);
  // 下壁
  prect(b, 0, 236, 216, 148, wall2); prect(b, 0, 238, 216, 146, wall);
  if (!colon) {
    // 绒毛：上排往下、下排往上，轻轻摆
    for (let x = 2; x < 216; x += 9) {
      const s = Math.round(Math.sin(t * 2 + x * .3) * 1.2), h = 14 + (x * 7) % 6;
      prect(b, x + s, 96, 6, h, wall); prect(b, x + 1 + s, 96 + h - 3, 4, 3, tip); prect(b, x + s, 96, 1, h, wall2);
      const h2 = 16 + (x * 5) % 6;
      prect(b, x - s, 238 - h2, 6, h2, wall); prect(b, x + 1 - s, 238 - h2, 4, 3, tip); prect(b, x - s, 238 - h2, 1, h2, wall2);
    }
  } else {
    // 大肠的褶子：一圈圈环形的皱
    for (let x = -10; x < 230; x += 46) { const xx = x - ((t * 6) % 46); pell(b, xx, 96, 14, 10, wall); pell(b, xx, 238, 14, 10, wall); pell(b, xx, 100, 8, 4, tip); pell(b, xx, 234, 8, 4, tip); }
  }
  // 漂着的小颗粒
  for (let i = 0; i < 30; i++) { const x = ((i * 37 + t * (8 + i % 5)) % 230) - 7, y = 124 + (i * 29) % 100; pdot(b, x, y, colon ? 'rgba(255,200,210,.25)' : 'rgba(255,255,255,.55)'); }
}
/* 乳糖：两颗糖手拉手（白的葡萄糖 + 奶黄的半乳糖）；split 0~1 是剪开、分开的程度 */
function lactose(g, x, y, k = 5, split = 0, o = {}) {
  const d = Math.round(split * 6) * k;
  const ball = (bx, col) => { pixOval(g, bx, y, 4 * k, 4 * k, k, C.ink); pixOval(g, bx, y, 3 * k, 3 * k, k, col); g.fillStyle = 'rgba(255,255,255,.8)'; g.fillRect(bx - 2 * k, y - 2 * k, k, k); };
  ball(x - 4 * k - d, o.c1 || '#FFFFFF'); ball(x + 4 * k + d, o.c2 || '#FFE9A0');
  if (split < .05) { g.fillStyle = C.ink; g.fillRect(x - k, y - k, 2 * k, 2 * k); g.fillStyle = '#FF9DB5'; g.fillRect(x - k, y - k / 2, 2 * k, k); }
  if (o.face) { g.fillStyle = C.ink; [x - 5 * k - d, x - 3 * k - d, x + 3 * k + d, x + 5 * k + d].forEach(ex => g.fillRect(ex, y - k, k, k)); }
}
/* 剪刀（两片刀、两个圈）：(x, y) 是轴，刀尖朝右；open 0~1 */
function scissorsIcon(g, x, y, k = 5, open = 0, o = {}) {
  const a = .08 + .42 * clamp(open), L = 9 * k;
  g.save(); g.translate(x, y); g.lineCap = 'square';
  [-1, 1].forEach(s => {
    g.save(); g.rotate(s * a);
    g.fillStyle = C.ink; g.fillRect(-k, -k * 1.5, L + 2 * k, 3 * k);
    g.fillStyle = o.col || '#D7DEE8'; g.fillRect(0, s < 0 ? -k / 2 : -k / 2, L, k * 1.2); g.fillStyle = '#FFFFFF'; g.fillRect(k, -k / 2, L - 3 * k, k / 2);
    g.restore();
    g.save(); g.rotate(-s * a * .6);
    pixOval(g, -4 * k, s * 2.4 * k, 2.4 * k, 2 * k, k, C.ink); pixOval(g, -4 * k, s * 2.4 * k, 1.2 * k, 1 * k, k, o.ring || '#FF5A4F');
    g.restore();
  });
  g.fillStyle = C.ink; g.fillRect(-k, -k, 2 * k, 2 * k);
  g.restore();
}
/* 剪刀工（乳糖酶）：戴安全帽的小怪，手里一把剪刀。mode：work（剪）、off（背包下班、挥手）、sleep、tired、cave（戴原始人的骨头） */
function worker(g, t, cx, by, k = 10, o = {}) {
  const mode = o.mode || 'work';
  const base = { col: '#5DB0A0', hat: mode === 'cave' ? 'bone' : 'hard', eyes: blinkEyes(t, 9) };
  if (mode === 'off') Object.assign(base, { arms: Math.floor(t * 3) % 2 ? 'upR' : 'n', eyes: 'happy', mouth: 'smile' });
  if (mode === 'sleep') Object.assign(base, { eyes: 'shut' });
  if (mode === 'tired') Object.assign(base, { eyes: 'tired', sweat: true, mouth: 'wobble' });
  if (mode === 'busy') Object.assign(base, { eyes: 'wide', sweat: true, mouth: 'o' });
  crabAt(g, cx, by, k, Object.assign(base, o.crab || {}), o.flip);
  const [hx, hy] = crabPt(cx, by, k, o.flip ? 1 : 23, 6, o.flip);
  if (mode === 'off') {   // 背着包，剪刀挂在包上
    g.fillStyle = C.ink; g.fillRect(cx - 9 * k, by - 12 * k, 4 * k, 6 * k); g.fillStyle = '#4A8EF0'; g.fillRect(cx - 8.5 * k, by - 11.5 * k, 3 * k, 5 * k);
  } else if (mode !== 'sleep') {
    const op = mode === 'work' || mode === 'busy' ? (Math.sin(t * (mode === 'busy' ? 22 : 10) + (o.phase || 0)) + 1) / 2 : .2;
    g.save(); if (o.flip) { g.translate(hx, hy); g.scale(-1, 1); g.translate(-hx, -hy); }
    scissorsIcon(g, hx + k, hy, Math.max(2, Math.round(k / 2)), op, { col: o.dim ? '#9AA2AE' : '#D7DEE8' }); g.restore();
  }
  if (mode === 'sleep') { const z = Math.floor(t * 2) % 3; for (let i = 0; i <= z; i++) ptext(g, 'Z', cx + 6 * k + i * 3 * k, by - 15 * k - i * 3 * k, Math.max(24, Math.round(k * 2.4 / 12) * 12), '#FFFFFF', { ol: C.ink, olw: 4 }); }
  if (o.tag) ptag(g, cx, by - 20 * k, o.tag, Math.max(24, Math.round(k * 2.4 / 12) * 12), { fill: '#9FE3B8' });
}
/* 细菌：圆滚滚的一团，两只眼，张嘴吃糖；i 决定颜色和节奏 */
function bacterium(g, t, x, y, k = 5, i = 0, o = {}) {
  const cols = ['#7FD06E', '#B68BE8', '#5EC8C0', '#FFB547', '#FF8FB1'], col = o.col || cols[i % cols.length];
  const r = o.r || 4, bob = Math.round(Math.sin(t * 5 + i * 1.3)) * k, yy = y + bob;
  for (let j = 0; j < 6; j++) { const a = j * TAU / 6 + Math.sin(t * 6 + i) * .2; g.fillStyle = shadeOf(col, .7); g.fillRect(Math.round((x + Math.cos(a) * (r + 1) * k) / k) * k, Math.round((yy + Math.sin(a) * (r + 1) * k) / k) * k, k, k); }
  pixOval(g, x, yy, (r + 1) * k, r * k, k, C.ink); pixOval(g, x, yy, r * k, (r - 1) * k, k, col);
  g.fillStyle = '#FFFFFF'; g.fillRect(x - 2 * k, yy - 2 * k, 2 * k, 2 * k); g.fillRect(x + k, yy - 2 * k, 2 * k, 2 * k);
  g.fillStyle = C.ink; g.fillRect(x - k, yy - 2 * k, k, k); g.fillRect(x + 2 * k, yy - 2 * k, k, k);
  const chew = o.eat ? (Math.floor(t * 8 + i) % 2) : 0;
  g.fillStyle = C.ink; g.fillRect(x - k, yy + k, 3 * k, chew ? 2 * k : k);
  if (o.full) { g.fillStyle = '#FF9DB5'; g.fillRect(x - 3 * k, yy, k, k); g.fillRect(x + 3 * k, yy, k, k); }
}
/* 气泡：从 (x, y) 往上冒，u 0~1 */
function gasBubble(g, x, y, r, a = 1) {
  g.save(); g.globalAlpha *= a; pixRing(g, x, y, r, r, 5, 5, 'rgba(255,255,255,.85)'); g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(Math.round((x - r * .4) / 5) * 5, Math.round((y - r * .4) / 5) * 5, 10, 10); g.restore();
}

/* ---------- 一排孩子，头上一把小剪刀：gone 个已经"下班"（灰的、打盹） ---------- */
function kidsRow(g, t, x0, by, n, gone, tOn, o = {}) {
  const k = o.k || 3, pitch = o.pitch || 84;
  const order = [...Array(n).keys()].sort((a, b) => hash(a, o.seed || 5) - hash(b, o.seed || 5));
  const rank = new Map(order.map((v, i) => [v, i]));
  for (let i = 0; i < n; i++) {
    const cx = x0 + i * pitch, off = (o.offs ? !!o.offs[i] : rank.get(i) < gone) && t > tOn + rank.get(i) * .08;
    crabAt(g, cx, by, k, { col: Object.values(TONES)[i % 8], eyes: off ? 'n' : blinkEyes(t, i), hat: i % 3 === 0 ? 'cap' : undefined });
    const sy = by - 21 * k + Math.round(Math.sin(t * 4 + i)) * (off ? 0 : 3);
    const sk = Math.max(3, Math.round(k * .8));
    scissorsIcon(g, cx - 3 * sk, sy, sk, off ? .1 : (Math.sin(t * 9 + i) + 1) / 2, { col: off ? '#6E6880' : '#D7DEE8', ring: off ? '#6E6880' : '#FF5A4F' });
    if (off) ptext(g, 'z', cx + 8 * sk, sy - 2 * sk, 24 + (k > 3 ? 12 : 0), '#9C93C0');
  }
}

/* ---------- 原始人的营地（缓冲 216×384）：黄昏、山洞、篝火、草原 ---------- */
function caveBG(b, t) {
  pbands(b, 0, 216, [[0, '#3A2E6E'], [70, '#8C4F7C'], [140, '#F08A5E'], [190, '#FFC27A'], [238, '#FFC27A']], 4);
  pdisc(b, 60, 196, 18, '#FFD98A'); pdisc(b, 60, 196, 13, '#FFF0C2');
  for (let i = 0; i < 14; i++) pdot(b, (i * 53) % 216, (i * 37) % 70, 'rgba(255,240,200,.8)');
  for (let x = 0; x < 216; x++) { const h = 10 + Math.round(Math.sin(x * .06 + 1) * 6 + Math.sin(x * .19) * 2); prect(b, x, 224 - h, 1, h, '#6E4A6A'); }
  drawAcacia(b, 30, 226, 1.1); drawAcacia(b, 176, 222, .8);
  // 山崖和洞口（右）
  for (let x = 120; x < 216; x++) { const h = Math.round(150 + (x - 120) * .9 + Math.sin(x * .2) * 4); prect(b, x, 238 - h, 1, h, '#5E4636'); }
  for (let x = 124; x < 216; x += 6) prect(b, x, 238 - Math.round(150 + (x - 120) * .9) + 6, 2, 40, '#6E5444');
  pell(b, 176, 214, 26, 30, '#2A1C24'); prect(b, 150, 214, 52, 24, '#2A1C24');
  // 洞壁上的画：一头牛（伏笔：后来人类养了牛）
  prect(b, 132, 120, 22, 2, '#C98A5E'); prect(b, 134, 116, 16, 4, '#C98A5E'); prect(b, 134, 122, 2, 6, '#C98A5E'); prect(b, 148, 122, 2, 6, '#C98A5E'); prect(b, 152, 112, 4, 5, '#C98A5E');
  // 地面
  pbands(b, 0, 216, [[238, '#8C6A3E'], [270, '#7A5A34'], [384, '#7A5A34']], 3);
  const r = R(21); for (let i = 0; i < 160; i++) pdot(b, r() * 216, 240 + r() * 144, r() < .5 ? '#6B4E2C' : '#A07C4C');
  // 篝火
  const fx = 108, fy = 246;
  prect(b, fx - 10, fy - 2, 20, 3, '#5E3E24'); pline(b, fx - 9, fy - 5, fx + 8, fy, '#7A5230'); pline(b, fx + 9, fy - 5, fx - 8, fy, '#7A5230');
  for (let i = 0; i < 6; i++) { const h = 5 + Math.floor((Math.sin(t * 13 + i * 1.9) + 1) * 3.5); prect(b, fx - 6 + i * 2, fy - 3 - h, 2, h, i % 2 ? '#FF8A3D' : '#FFD84A'); }
  for (let i = 0; i < 4; i++) { const u = (t * .9 + i / 4) % 1; pdot(b, fx - 2 + Math.round(Math.sin(t * 3 + i) * 3), fy - 14 - Math.round(u * 30), `rgba(255,${180 + i * 15},90,${1 - u})`); }
}
/* 烤肉（鸡腿形） */
function drumstick(g, x, y, k = 5) {
  pix(g, ['....kkk', '...kbbbk', '..kbbbbk', '.kbbbbk.', '.kbbbk..', 'kwk.k...', 'kwwk....', '.kk.....'], { k: C.ink, b: '#B5652E', w: '#FFF6E0' }, x, y, k);
}

/* ---------- 便利店（缓冲 216×384）：灯管、货架、招牌 ---------- */
function storeBG(b, t) {
  pbands(b, 0, 216, [[0, '#F4F7FB'], [200, '#E9EEF5'], [238, '#E9EEF5']], 3);
  for (let x = 20; x < 216; x += 60) { prect(b, x, 4, 40, 3, '#FFFFFF'); pdither(b, x - 4, 7, 48, 5, '#FFFFFF', .35); }
  prect(b, 8, 16, 200, 22, '#2E9E5B'); prect(b, 8, 16, 200, 3, '#4CC07A');
  // 货架：三层（y 74、130、186），后面是蓝灰的背板
  prect(b, 8, 44, 200, 190, '#C7D3E2'); prect(b, 10, 46, 196, 186, '#DCE5EF');
  [74, 130, 186, 232].forEach(y => { prect(b, 8, y, 200, 4, '#8E9CAD'); prect(b, 8, y, 200, 1, '#B8C4D2'); });
  // 冷柜的玻璃反光
  for (let i = 0; i < 4; i++) { const x = ((i * 59 + t * 14) % 260) - 30; pline(b, x, 48, x + 18, 230, 'rgba(255,255,255,.35)'); }
  prect(b, 0, 238, 216, 146, '#D9DEE6'); for (let x = 0; x < 216; x += 24) prect(b, x, 238, 1, 146, 'rgba(120,140,170,.2)');
}

/* ---------- 欧洲的牧场（缓冲 216×384）：famine 0~1 从青绿变成灰黄的饥荒 ---------- */
function pastureBG(b, t, o = {}) {
  const f = clamp(o.famine || 0);
  pbands(b, 0, 216, [[0, mixHex('#6FB8EE', '#5E5A66', f)], [90, mixHex('#A6D8F5', '#7E7680', f)], [170, mixHex('#D8F0FA', '#A79A8C', f)], [200, mixHex('#D8F0FA', '#A79A8C', f)]], 3);
  if (f < .5) { pdisc(b, 170, 50, 12, '#FFE27A'); pdisc(b, 170, 50, 9, '#FFF4C2'); }
  for (let i = 0; i < 4; i++) { const x = ((i * 61 + t * 3) % 260) - 30, y = 30 + i * 22; drawCloud(b, x, y, .8 + (i % 2) * .3, f > .5 ? '#8E8794' : '#FFFFFF', f > .5 ? '#6E6876' : '#DDEBFA'); }
  // 远山、近坡
  for (let x = 0; x < 216; x++) { const h = 22 + Math.round(Math.sin(x * .04 + .5) * 10 + Math.sin(x * .13) * 3); prect(b, x, 200 - h, 1, h, mixHex('#5E9E5A', '#8C7A5A', f)); }
  for (let x = 0; x < 216; x++) { const h = 10 + Math.round(Math.sin(x * .03 + 2) * 6); prect(b, x, 232 - h, 1, h + 4, mixHex('#78B860', '#A08A5E', f)); }
  pbands(b, 0, 216, [[232, mixHex('#6BAE55', '#A88E5C', f)], [290, mixHex('#5E9E4A', '#987E50', f)], [384, mixHex('#5E9E4A', '#987E50', f)]], 3);
  const r = R(33); for (let i = 0; i < 200; i++) pdot(b, r() * 216, 234 + r() * 150, f > .5 ? '#7E6A44' : (r() < .5 ? '#4E8A3E' : '#8CCB6A'));
  // 红谷仓、木栅栏
  prect(b, 150, 170, 40, 30, mixHex('#C0392B', '#7A4A40', f)); for (let j = 0; j < 12; j++) prect(b, 150 + j, 170 - j, 40 - 2 * j, 1, mixHex('#A93226', '#6A4038', f));
  prect(b, 164, 184, 12, 16, '#5A3A24'); prect(b, 150, 199, 40, 2, '#5A3A24');
  for (let x = 4; x < 216; x += 14) prect(b, x, 222, 2, 14, '#8A6A44'); prect(b, 0, 225, 216, 2, '#A0805A'); prect(b, 0, 231, 216, 2, '#A0805A');
  // 饥荒：地上裂缝、枯树、乌鸦
  if (f > .3) {
    for (let i = 0; i < 9; i++) { const x = 10 + i * 23, y = 250 + (i * 37) % 110; pline(b, x, y, x + 8, y + 4, 'rgba(70,50,30,.6)'); pline(b, x + 8, y + 4, x + 12, y + 1, 'rgba(70,50,30,.6)'); }
    pline(b, 30, 232, 30, 196, '#4A3A2E'); pline(b, 30, 206, 22, 196, '#4A3A2E'); pline(b, 30, 210, 40, 198, '#4A3A2E');
    for (let i = 0; i < 3; i++) { const x = ((i * 70 + t * 18) % 240) - 12, y = 60 + i * 14 + Math.round(Math.sin(t * 4 + i) * 2); prect(b, x, y, 2, 1, '#1B1730'); prect(b, x + 2, y - 1, 2, 1, '#1B1730'); prect(b, x - 2, y - 1, 2, 1, '#1B1730'); }
  }
}
/* 陶罐（上面一圈白的奶渍） */
function pot(g, x, by, k = 5, milk = true) {
  pix(g, ['.kkkkk.', 'kwwwwwk', '.kpppk.', 'kpppppk', 'kpppppk', 'kpppppk', '.kpppk.', '..kkk..'], { k: C.ink, w: milk ? '#FFFFFF' : '#C98A5E', p: '#C98A5E' }, x, by - 4 * k, k);
}
/* DNA 小图标 */
function dnaIcon(g, x, y, k = 5, t = 0, col = '#FF5A4F') {
  for (let j = 0; j < 12; j++) {
    const a = j * .55 + t * 2, dx = Math.round(Math.sin(a) * 3);
    g.fillStyle = col; g.fillRect(x + dx * k, y + j * k, k, k); g.fillStyle = '#5EC8FF'; g.fillRect(x - dx * k, y + j * k, k, k);
    if (j % 2 === 0 && Math.abs(dx) > 0) { g.fillStyle = 'rgba(255,255,255,.7)'; g.fillRect(x + Math.min(dx, -dx) * k + k, y + j * k, (Math.abs(dx) * 2 - 1) * k, k); }
  }
}
