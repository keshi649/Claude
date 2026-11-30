'use strict';
/* props.js：本片的场景和道具——开奖舞台和摇奖机、大支票、钞票、沙漏、100 人的小格子、贴满传闻的软木板、瑞典的雪夜和极光、
   办公室、两个周末的屋子、时间格子和来吃格子的杂事小怪、帮你干活的人、晚上的家；想法泡泡、挂钟。全部程序画的像素图。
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


/* ================= 本片的小道具（屏幕坐标） ================= */
/* 钞票：粉色，中间白椭圆里一个 ¥；(x, y) 中心 */
const NOTE_ROWS = [
  'kkkkkkkkkkkkkkkkk',
  'kpppppppppppppppk',
  'kpQpppwwwwwpppQpk',
  'kpppwwRwwwRwwpppk',
  'kpppwwwRwRwwwpppk',
  'kpQpwwRRRRRwwpQpk',
  'kpppwwwwRwwwwpppk',
  'kpppwwRRRRRwwpppk',
  'kppppwwwRwwwppppk',
  'kpppppppppppppppk',
  'kkkkkkkkkkkkkkkkk'];
const NOTE_PAL = { k: '#7A2A3A', p: '#F7A8B8', Q: '#E07A90', w: '#FFF4F6', R: '#C0392B' };
function banknote(g, x, y, k = 5, o = {}) { pix(g, NOTE_ROWS, NOTE_PAL, x, y, k, o); }
/* 飘下来的钞票雨：在 [t0, t1] 里从上往下飘 */
function moneyRain(g, t, t0, n = 14, o = {}) {
  if (t < t0) return;
  const u = t - t0, k = o.k || 5;
  for (let i = 0; i < n; i++) {
    const sp = 260 + hash(i, 41) * 220, y = -80 + ((u * sp + hash(i, 42) * (o.spread || 900)) % (H + 160)) - (o.spread || 900) * .0;
    if (y > (o.maxY || H) || y < -80) continue;
    const x = Math.round((hash(i, 43) * 1000 + 40 + Math.sin(u * 2 + i) * 30) / k) * k;
    banknote(g, x, Math.round(y / k) * k, k, { flip: Math.floor(u * 4 + i) % 2 === 0 });
  }
}
/* 彩纸：一片片往下飘、翻面 */
function confetti(g, t, t0, n = 60, o = {}) {
  if (t < t0) return;
  const u = t - t0, cols = ['#FF5A4F', '#FFD34E', '#5EC8FF', '#5BE37D', '#FF9DB5', '#FFFFFF'];
  for (let i = 0; i < n; i++) {
    const sp = 180 + hash(i, 51) * 200, y = (u * sp + hash(i, 52) * H * (o.pre ? 1 : 0)) % (H + 60) - 30 + (o.pre ? 0 : -hash(i, 53) * 300);
    if (y < -30 || y > (o.maxY || H)) continue;
    const x = (hash(i, 54) * W + Math.sin(u * 2.5 + i) * 40 + W) % W, w = Math.round(Math.abs(Math.cos(u * 7 + i)) * 3 + 1) * 5;
    g.fillStyle = cols[i % cols.length]; g.fillRect(Math.round(x / 5) * 5, Math.round(y / 5) * 5, w, 10);
  }
}
/* 沙漏：(x, y) 中心；u 是上半截还剩多少沙（0..1） */
function hourglass(g, x, y, k = 6, u = .5, t = 0) {
  const hw = [4, 4, 3, 2, 1, 1, 2, 3, 4, 4];
  const x0 = Math.round(x), y0 = Math.round(y - 7 * k);
  g.fillStyle = '#5E3B22'; g.fillRect(x0 - 6 * k, y0, 12 * k, k); g.fillRect(x0 - 6 * k, y0 + 13 * k, 12 * k, k);
  g.fillStyle = '#A0703E'; g.fillRect(x0 - 6 * k, y0 + k, 12 * k, k); g.fillRect(x0 - 6 * k, y0 + 12 * k, 12 * k, k);
  g.fillStyle = '#5E3B22'; g.fillRect(x0 - 6 * k, y0 + 2 * k, k, 10 * k); g.fillRect(x0 + 5 * k, y0 + 2 * k, k, 10 * k);
  const nTop = Math.ceil(clamp(u) * 4), nBot = Math.ceil(clamp(1 - u) * 4);
  for (let j = 0; j < 10; j++) {
    const w = hw[j], yy = y0 + (2 + j) * k;
    g.fillStyle = C.ink; g.fillRect(x0 - (w + 1) * k, yy, k, k); g.fillRect(x0 + w * k, yy, k, k);
    let sand = j < 5 ? (j >= 5 - nTop && j < 5) : (j >= 10 - nBot);
    g.fillStyle = sand ? '#FFD34E' : 'rgba(205,236,255,.7)'; g.fillRect(x0 - w * k, yy, 2 * w * k, k);
    if (sand) { g.fillStyle = '#FFF2A8'; g.fillRect(x0 - w * k, yy, k, k); }
  }
  if (u > .02 && u < .98 && Math.floor(t * 8) % 2 === 0) { g.fillStyle = '#FFD34E'; g.fillRect(x0 - Math.round(k / 2), y0 + 7 * k, k, 2 * k); }
  g.fillStyle = 'rgba(255,255,255,.7)'; g.fillRect(x0 - 3 * k, y0 + 3 * k, k, 2 * k);
}
/* 大支票：(x, y) 中心 */
function bigCheque(g, x, y, w = 560, h = 260, o = {}) {
  x = Math.round(x - w / 2); y = Math.round(y - h / 2);
  g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(x + 14, y + 14, w, h);
  g.fillStyle = C.ink; g.fillRect(x - 6, y - 6, w + 12, h + 12);
  g.fillStyle = '#FFF8E6'; g.fillRect(x, y, w, h);
  g.fillStyle = '#4A8EF0'; g.fillRect(x, y, w, 46); g.fillStyle = '#FFD34E'; g.fillRect(x, y + 46, w, 6);
  ptext(g, o.head || '奖金', x + 24, y + 36, 36, C.white);
  ptext(g, '★', x + w - 50, y + 36, 36, '#FFD34E');
  ptext(g, o.amount || '¥10,000,000', x + w / 2, y + 140, 60, '#D9332B', { align: 'center' });
  g.fillStyle = '#C9B79C'; g.fillRect(x + 30, y + 168, w - 60, 4);
  ptext(g, o.sub || '壹仟万元整', x + 30, y + 220, 36, '#6A5A40');
  g.fillStyle = '#7A6A50'; for (let i = 0; i < 6; i++) g.fillRect(x + w - 200 + i * 26, y + 206 - (i % 2) * 8, 18, 4);
}
/* 摇奖机：玻璃球里的号码球一直在翻；(cx, cy) 球心，r 半径 */
function lottoMachine(g, t, cx, cy, r, o = {}) {
  // 底座
  g.fillStyle = C.ink; g.fillRect(cx - r * .55 - 6, cy + r * .78, r * 1.1 + 12, r * .62 + 6);
  g.fillStyle = '#E5322D'; g.fillRect(cx - r * .55, cy + r * .78 + 6, r * 1.1, r * .62 - 6);
  g.fillStyle = '#FFD34E'; g.fillRect(cx - r * .55, cy + r * .78 + 6, r * 1.1, 12); g.fillRect(cx - r * .55, cy + r * 1.4 - 18, r * 1.1, 12);
  for (let i = 0; i < 5; i++) { g.fillStyle = (Math.floor(t * 6) + i) % 2 ? '#FFF2A8' : '#FFB547'; g.fillRect(cx - r * .45 + i * r * .22, cy + r * 1.1 - 6, 14, 14); }
  // 球
  pixOval(g, cx, cy, r + 10, r + 10, 5, C.ink);
  pixOval(g, cx, cy, r, r, 5, 'rgba(190,230,255,.35)');
  const n = o.n || 16, rr = Math.round(r * .14);
  for (let i = 0; i < n; i++) {
    let px = Math.sin(t * (2.2 + hash(i, 61) * 2.5) + i * 1.7) * (r - rr - 12), py = Math.cos(t * (2.8 + hash(i, 62) * 2) + i * 2.3) * (r - rr - 12);
    const d = Math.hypot(px, py), lim = r - rr - 12; if (d > lim) { px *= lim / d; py *= lim / d; }
    const bx = Math.round((cx + px) / 5) * 5, by = Math.round((cy + py) / 5) * 5, col = i % 3 === 2 ? '#3E7BE0' : '#E5322D';
    pixOval(g, bx, by, rr + 5, rr + 5, 5, C.ink); pixOval(g, bx, by, rr, rr, 5, col);
    g.fillStyle = '#FFFFFF'; g.fillRect(bx - Math.round(rr * .5 / 5) * 5, by - Math.round(rr * .6 / 5) * 5, 10, 10);
  }
  // 高光
  g.fillStyle = 'rgba(255,255,255,.55)'; for (let i = 0; i < 6; i++) g.fillRect(Math.round(cx - r * .62 + i * 10), Math.round(cy - r * .55 - i * 12), 10, 20);
}
/* 杂事小怪：灰的、气鼓鼓的；label 是它代表的杂事 */
const choreO = (t, i = 0) => ({ col: ['#8C8C9A', '#9A8C8C', '#8C9A92', '#9A92A8'][i % 4], eyes: Math.floor(t * 3 + i) % 5 === 0 ? 'blink' : 'angry', mouth: 'grit' });
/* 帮你干活的人：围裙 */
const helperO = (t, i = 0, o = {}) => Object.assign({ col: ['#55B7B5', '#E58BAA', '#DDB04F'][i % 3], apron: true, eyes: blinkEyes(t, 5 + i), mouth: 'smile' }, o);
/* 两个"知道答案"的人：戴王冠 */
const kingO = (t, i, o = {}) => Object.assign({ col: i ? TONES.teal : TONES.purple, hat: 'crown', eyes: blinkEyes(t, 7 + i), mouth: 'smile' }, o);
/* 盖着布的盒子（里面是什么，最后才揭晓）；open 0..1 布被掀开 */
function secretBox(g, t, x, by, k = 6, open = 0, inside) {
  const w = 14 * k, h = 12 * k, x0 = Math.round(x - w / 2), y0 = by - h;
  if (open > 0 && inside) inside(g, x, y0 + h / 2 - Math.round(open * 3) * k);
  if (open >= 1) return;
  const lift = Math.round(E.in(open) * 30) * k;
  g.save(); g.globalAlpha *= 1 - clamp(open * 1.5 - .5);
  g.fillStyle = C.ink; g.fillRect(x0 - k, y0 - k - lift, w + 2 * k, h + 2 * k);
  g.fillStyle = '#B23A48'; g.fillRect(x0, y0 - lift, w, h);
  g.fillStyle = '#D9545F'; g.fillRect(x0, y0 - lift, w, 2 * k);
  for (let i = 0; i < 4; i++) { g.fillStyle = '#8E2A35'; g.fillRect(x0 + (2 + i * 3) * k, y0 + 3 * k - lift, k, h - 3 * k); }
  g.fillStyle = '#FFD34E'; g.fillRect(x0, y0 + h - 2 * k - lift, w, k);
  ptext(g, '?', x, y0 + h * .68 - lift + Math.round(Math.sin(t * 4) * 1) * 6, 72, '#FFF2A8', { align: 'center', ol: C.ink, olw: 6 });
  g.restore();
}
/* 虚线框（空着的位置）：(x, by) 底边中心 */
function dashSlot(g, t, x, by, w, h, s) {
  const x0 = Math.round(x - w / 2), y0 = by - h, on = Math.floor(t * 4) % 2;
  g.fillStyle = 'rgba(90,70,40,.55)';
  for (let i = 0; i < w; i += 30) { if ((i / 30 + on) % 2 < 1) continue; g.fillRect(x0 + i, y0, 18, 6); g.fillRect(x0 + i, by - 6, 18, 6); }
  for (let j = 0; j < h; j += 30) { if ((j / 30 + on) % 2 < 1) continue; g.fillRect(x0, y0 + j, 6, 18); g.fillRect(x0 + w - 6, y0 + j, 6, 18); }
  if (s) ptext(g, s, x, y0 + h / 2 + 24, 72, 'rgba(90,70,40,.6)', { align: 'center' });
}
/* 报纸剪报：(x, y) 中心；headline 一两行 */
function newsClip(g, x, y, w, h, lines, rot = 0, o = {}) {
  g.save(); g.translate(Math.round(x), Math.round(y)); g.rotate(rot);
  g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(-w / 2 + 10, -h / 2 + 10, w, h);
  g.fillStyle = o.fill || '#F4EEDF'; g.fillRect(-w / 2, -h / 2, w, h);
  g.fillStyle = '#1B1730'; g.fillRect(-w / 2 + 16, -h / 2 + 14, w - 32, 6);
  lines.forEach((s, i) => ptext(g, s, 0, -h / 2 + 76 + i * 56, 48, o.col || '#1B1730', { align: 'center' }));
  const yy = -h / 2 + 90 + lines.length * 56;
  g.fillStyle = '#B8B0A0'; g.fillRect(-w / 2 + 20, yy, w * .38, h - (yy + h / 2) - 22);
  for (let i = 0; i < 4; i++) { g.fillStyle = '#C9C2B2'; g.fillRect(-w / 2 + 40 + w * .38, yy + i * 22, w * .5 - 30, 10); }
  // 图钉
  g.fillStyle = '#E5322D'; g.fillRect(-10, -h / 2 - 10, 20, 20); g.fillStyle = '#FF9C94'; g.fillRect(-6, -h / 2 - 6, 6, 6);
  g.restore();
}
/* 下雪（屏幕坐标） */
function snowfall(g, t, n = 70, o = {}) {
  for (let i = 0; i < n; i++) {
    const sp = 60 + hash(i, 71) * 90, y = (t * sp + hash(i, 72) * H) % H, x = (hash(i, 73) * W + Math.sin(t * 1.3 + i) * 30 + W) % W;
    if (y > (o.maxY || H)) continue;
    const s = hash(i, 74) > .7 ? 10 : 5;
    g.fillStyle = `rgba(255,255,255,${.55 + .45 * hash(i, 75)})`; g.fillRect(Math.round(x / 5) * 5, Math.round(y / 5) * 5, s, s);
  }
}

/* ---------- 时间格子："你的一天"，一格是一个小时（示意） ----------
   state(i) → 'sleep' | 'work' | 'free' | 'eaten'；eaten 的格子画成灰的、带杂事的小图标 */
const CELL_ICON = {
  dish: ['.kkkkk.', 'kwwwwwk', 'kwbbbwk', 'kwwwwwk', '.kkkkk.'],
  veg: ['..ll...', '.lLl...', 'llLll..', '.lll...', '..l....'],
  queue: ['k.k.k.k', 'kkkkkkk', 'k.k.k.k', 'k.k.k.k', '.......'],
  zz: ['kkkk...', '..k....', '.k.kkkk', 'kkkk.k.', '....kkk'],
  bag: ['..kkk..', '.k...k.', 'kkkkkkk', 'krrrrrk', 'kkkkkkk'],
};
function timeBar(g, t, x0, y0, state, o = {}) {
  const n = 24, cols = o.cols || 12, cs = o.cs || 60, gap = 6;
  g.fillStyle = C.ink; g.fillRect(x0 - 12, y0 - 12, cols * (cs + gap) - gap + 24, Math.ceil(n / cols) * (cs + gap) - gap + 24);
  for (let i = 0; i < n; i++) {
    const x = x0 + (i % cols) * (cs + gap), y = y0 + Math.floor(i / cols) * (cs + gap), s = state(i);
    const kind = typeof s === 'string' ? s : s.kind, fl = s.flash || 0, jig = s.jig ? Math.round(Math.sin(t * 20 + i) * 1) * 5 : 0;
    const col = { sleep: '#3B3F8C', work: '#5C7A99', free: '#FFD34E', eaten: '#6B6B78' }[kind];
    g.fillStyle = col; g.fillRect(x, y + jig, cs, cs);
    g.fillStyle = 'rgba(255,255,255,.25)'; g.fillRect(x, y + jig, cs, 6);
    g.fillStyle = 'rgba(0,0,0,.2)'; g.fillRect(x, y + cs - 6 + jig, cs, 6);
    if (kind === 'sleep' && i % 3 === 1) pix(g, CELL_ICON.zz, { k: '#9FA8FF' }, x + cs / 2, y + cs / 2, 5);
    if (kind === 'free') pix(g, ['..k..', '.kkk.', 'kkkkk', '.kkk.', '..k..'], { k: '#FFF2A8' }, x + cs / 2, y + cs / 2 + Math.round(Math.sin(t * 5 + i)) * 5, 5);
    if (kind === 'eaten' && s.icon) pix(g, CELL_ICON[s.icon], { k: C.ink, w: '#F4F4F4', b: '#9FD3FF', l: '#7DBB57', L: '#3E7D3A', r: '#E5322D' }, x + cs / 2, y + cs / 2, 5);
    if (fl > 0) { g.fillStyle = `rgba(255,255,255,${fl})`; g.fillRect(x, y, cs, cs); }
  }
}
/* 仪表盘："赶"；v 0..1（1 是最赶）；(x, y) 圆心 */
function gauge(g, x, y, r, v, label = '赶') {
  pixOval(g, x, y, r + 12, r + 12, 6, C.ink);
  const segs = [['#5BE37D', 0, .33], ['#FFD34E', .33, .66], ['#FF5A4F', .66, 1]];
  for (const [c, a, b] of segs) for (let u = a; u < b; u += .02) { const an = Math.PI + u * Math.PI; g.fillStyle = c; g.fillRect(Math.round((x + Math.cos(an) * (r - 18)) / 6) * 6 - 9, Math.round((y + Math.sin(an) * (r - 18)) / 6) * 6 - 9, 18, 18); }
  g.fillStyle = C.ink; g.fillRect(x - r - 12, y, 2 * r + 24, r + 12);
  g.fillStyle = '#2B2547'; g.fillRect(x - r, y + 6, 2 * r, r * .55);
  const an = Math.PI + clamp(v) * Math.PI;
  for (let i = 0; i < r * .8; i += 6) { g.fillStyle = '#FFFFFF'; g.fillRect(Math.round(x + Math.cos(an) * i - 4), Math.round(y + Math.sin(an) * i - 4), 9, 9); }
  pixOval(g, x, y, 14, 14, 6, '#FFFFFF');
  ptext(g, label, x, y + r * .5, 48, C.white, { align: 'center' });
}

/* ================= 背景（缓冲 216×384，P=5） ================= */
/* 开奖舞台：亮橙的放射光后墙、灯泡拱门、大屏、红幕布、木地板（台面 y=250）、台下观众举着手机 */
function stageBG(b, t) {
  const ph = Math.floor(t * 3) % 2;
  b.drawImage(cached('stageRays' + ph, 216, 250, g => {
    for (let y = 0; y < 250; y++) for (let x = 0; x < 216; x++) {
      const a = Math.atan2(y - 110, x - 108), k = Math.floor((a / TAU * 24 + 24 + ph * .5)) % 2;
      const d = Math.hypot(x - 108, (y - 110) * 1.2);
      g.fillStyle = k ? (d < 70 ? '#FFD89A' : '#FFC37A') : (d < 70 ? '#FFC98A' : '#FFAE66'); g.fillRect(x, y, 1, 1);
    }
  }), 0, 0);
  // 大屏
  prect(b, 52, 24, 112, 64, '#1B1730'); prect(b, 55, 27, 106, 58, '#241C48');
  for (let y = 29; y < 84; y += 3) for (let x = 57; x < 160; x += 3) pdot(b, x, y, '#2F2660');
  // 灯泡拱门
  const bulbs = [];
  for (let x = 46; x <= 170; x += 6) { bulbs.push([x, 18]); bulbs.push([x, 94]); }
  for (let y = 24; y < 94; y += 6) { bulbs.push([46, y]); bulbs.push([170, y]); }
  bulbs.forEach(([x, y], i) => { const on = (i + Math.floor(t * 8)) % 3 !== 0; prect(b, x - 1, y - 1, 3, 3, on ? '#FFF6C8' : '#C9883A'); if (on) pdot(b, x, y, '#FFFFFF'); });
  // 台子
  prect(b, 0, 240, 216, 144, '#7A3B1E');
  for (let y = 244; y < 300; y += 6) prect(b, 0, y, 216, 1, '#5E2C16');
  for (let i = 0; i < 9; i++) prect(b, (i * 27 + (Math.floor((i * 7) / 3) % 2) * 9) % 216, 244 + (i % 9) * 6, 1, 6, '#5E2C16');
  prect(b, 0, 238, 216, 4, '#FFD34E'); prect(b, 0, 242, 216, 2, '#C99A1A');
  // 台下观众（剪影 + 举着的手机一闪一闪）
  prect(b, 0, 300, 216, 84, '#2A1530');
  for (let i = 0; i < 16; i++) { const x = i * 14 + (i % 2) * 5 - 4, y = 312 + (i % 3) * 6 + Math.round(Math.sin(t * 3 + i) * 1); pdisc(b, x + 6, y, 5, '#3E2244'); prect(b, x, y + 4, 13, 30, '#3E2244'); if (hash(i, Math.floor(t * 2)) > .6) { prect(b, x + 9, y - 10, 3, 5, '#BFE6FA'); } }
  // 幕布（两边）+ 顶上的帷幔
  for (const side of [0, 1]) {
    const x0 = side ? 184 : 0, sway = Math.round(Math.sin(t * 1.2 + side) * 1);
    for (let x = 0; x < 32; x++) { const f = (x + sway) % 6; prect(b, x0 + x, 0, 1, 240, f < 2 ? '#7E1420' : f < 4 ? '#B3202E' : '#D8343F'); }
    prect(b, side ? 184 : 28, 150, 4, 8, '#FFD34E');
  }
  for (let x = 0; x < 216; x++) { const h = 12 + Math.round(Math.abs(Math.sin(x * .2)) * 4); prect(b, x, 0, 1, h, (x % 8) < 4 ? '#B3202E' : '#9A1A26'); pdot(b, x, h, '#FFD34E'); }
}
/* 软木板：深色的墙、一块钉满传闻的软木板 */
function corkBG(b, t) {
  prect(b, 0, 0, 216, 384, '#2E1D16');
  b.drawImage(cached('cork', 216, 384, g => {
    prect(g, 8, 30, 200, 214, '#5E3B22'); prect(g, 12, 34, 192, 206, '#B98552');
    for (let i = 0; i < 900; i++) { const x = 12 + Math.floor(hash(i, 81) * 192), y = 34 + Math.floor(hash(i, 82) * 206); pdot(g, x, y, hash(i, 83) > .5 ? '#9C6B3E' : '#D19E6A'); }
    prect(g, 0, 262, 216, 122, '#22150F'); for (let x = 0; x < 216; x += 18) prect(g, x, 262, 1, 122, '#2E1D16');
    prect(g, 0, 262, 216, 2, '#4A3024');
  }), 0, 0);
  // 台灯的光一晃一晃
  pdither(b, 140, 34, 64, 90, '#FFE9A8', .12 + .04 * Math.sin(t * 3));
}
/* 瑞典的雪夜：极光、星、雪山、松树、红色木屋（窗里亮着灯）、雪地（地面 y=238） */
function swedenBG(b, t) {
  b.drawImage(cached('swSky', 216, 384, g => {
    pbands(g, 0, 216, [[0, '#07122B'], [70, '#0C2147'], [150, '#163A60'], [238, '#2A5878']], 3);
    for (let i = 0; i < 60; i++) pdot(g, Math.floor(hash(i, 91) * 216), Math.floor(hash(i, 92) * 150), hash(i, 93) > .5 ? '#FFFFFF' : '#9FB8E8');
  }), 0, 0);
  // 极光：三条帘子，按列算位置和亮度，慢慢飘
  for (let band = 0; band < 3; band++) for (let x = 0; x < 216; x++) {
    const yc = 36 + band * 16 + Math.sin(x * .045 + t * .6 + band * 2) * 14 + Math.sin(x * .11 - t * .9 + band) * 5;
    const h = 20 + Math.sin(x * .07 + t + band) * 7, lv = .22 + .18 * Math.sin(x * .09 + t * 1.3 + band * 1.7);
    const col = band === 1 ? '#B46BE0' : band === 2 ? '#5BE3C8' : '#5BE38A';
    pdither(b, x, Math.round(yc - h), 1, Math.round(h * .6), col, lv * .6); pdither(b, x, Math.round(yc - h * .4), 1, Math.round(h * .6), col, lv);
  }
  b.drawImage(cached('swLand', 216, 384, g => {
    // 远山
    for (let x = 0; x < 216; x++) { const y = 150 + Math.round(Math.abs(Math.sin(x * .03)) * -28 + Math.sin(x * .11) * 5); prect(g, x, y, 1, 238 - y, '#3B5577'); prect(g, x, y, 1, 4, '#DCE8F2'); }
    // 松树（两排）
    const pine = (x, by, s, c) => { for (let j = 0; j < 6 * s; j++) { const w = Math.floor(j / 2) + 1; prect(g, x - w, by - 6 * s + j, 2 * w + 1, 1, c); if (j % 4 === 0) prect(g, x - w, by - 6 * s + j, 2 * w + 1, 1, '#E8F0F8'); } prect(g, x, by, 1, 2, '#3A2A20'); };
    for (let i = 0; i < 20; i++) pine(Math.floor(hash(i, 94) * 216), 200 + Math.floor(hash(i, 95) * 8), 3, '#1E4A3A');
    // 雪地
    prect(g, 0, 214, 216, 170, '#DCE8F2'); for (let y = 216; y < 384; y += 7) for (let x = (y % 14); x < 216; x += 23) prect(g, x, y, 6, 1, '#C3D4E4');
    prect(g, 0, 214, 216, 2, '#F4F8FC');
    // 红色木屋
    const house = (x, by, w, h) => {
      prect(g, x, by - h, w, h, '#9E2A2B'); for (let i = x + 2; i < x + w; i += 4) prect(g, i, by - h, 1, h, '#7E1E20');
      for (let j = 0; j <= w / 2 + 3; j++) prect(g, x - 3 + j, by - h - j * .8 - 1, w + 6 - 2 * j, 1, j < 3 ? '#F4F8FC' : '#3A2A2A');
      prect(g, x + w - 6, by - h - 12, 3, 8, '#5E4A40');
      prect(g, x + Math.floor(w / 2) - 2, by - 8, 5, 8, '#5E3B22');
    };
    house(14, 216, 34, 22); house(150, 214, 40, 26); house(96, 212, 26, 18);
  }), 0, 0);
  // 窗里的灯、烟囱的烟
  [[20, 200], [38, 200], [156, 196], [178, 196], [101, 200]].forEach(([x, y], i) => { prect(b, x, y, 5, 5, hash(i, Math.floor(t * .5)) > .15 ? '#FFD96A' : '#C9A040'); prect(b, x + 2, y, 1, 5, '#7E1E20'); });
  [[45, 182], [187, 174]].forEach(([x, y], i) => { for (let k = 0; k < 4; k++) { const u = (t * .4 + k / 4 + i * .3) % 1; pdither(b, x + Math.round(Math.sin(t + k) * 2 + u * 6), y - Math.round(u * 30), 4, 3, '#C9D3DE', .5 * (1 - u)); } });
}
/* 办公室（白天）：大窗外的楼和云、桌子和显示器、吊灯、绿植；地面 y=238 */
function officeBG(b, t) {
  b.drawImage(cached('office', 216, 384, g => {
    pbands(g, 0, 216, [[0, '#DDE6EE'], [238, '#E6EDF3']], 3);
    prect(g, 10, 24, 196, 110, '#8E9CAD'); pbands(g, 13, 190, [[27, '#7CC3F2'], [80, '#A8D8F5'], [131, '#CDE9F8']], 3);
    for (let i = 0; i < 11; i++) { const x = 13 + i * 18, h = 30 + Math.floor(hash(i, 101) * 50); prect(g, x, 131 - h, 16, h, i % 2 ? '#9AB2C8' : '#B4C6D8'); for (let y = 131 - h + 4; y < 128; y += 6) for (let xx = x + 2; xx < x + 14; xx += 4) prect(g, xx, y, 2, 3, '#E8F2FA'); }
    for (let x = 13; x < 206; x += 48) prect(g, x, 27, 3, 104, '#8E9CAD'); prect(g, 13, 78, 190, 3, '#8E9CAD');
    prect(g, 0, 238, 216, 146, '#B9C6D3'); for (let x = 0; x < 216; x += 24) prect(g, x, 238, 1, 146, '#A8B6C4'); prect(g, 0, 238, 216, 2, '#8E9CAD');
    // 桌子、显示器
    for (const x of [8, 150]) { prect(g, x, 186, 58, 4, '#C98F5E'); prect(g, x + 2, 190, 3, 48, '#8A5A35'); prect(g, x + 53, 190, 3, 48, '#8A5A35'); prect(g, x + 14, 160, 30, 22, '#2B2547'); prect(g, x + 26, 182, 6, 4, '#2B2547'); }
    // 绿植
    prect(g, 124, 222, 12, 16, '#C9733E'); for (let i = 0; i < 9; i++) pdisc(g, 126 + (i % 3) * 4, 206 + Math.floor(i / 3) * 5, 4, i % 2 ? '#3E7D3A' : '#5A9E45');
  }), 0, 0);
  // 云在窗外飘、显示器在闪
  for (let i = 0; i < 3; i++) { const cx = 13 + ((i * 70 + t * 4) % 220) - 20, cy = 40 + i * 12; [[0, 0, 16, 3], [4, -2, 8, 2]].forEach(([dx, dy, w, h]) => prectIn(b, cx + dx, cy + dy, w, h, '#FFFFFF', 13, 27, 203, 131)); }
  for (const x of [8, 150]) { prect(b, x + 16, 162, 26, 18, '#5EC8FF'); for (let j = 0; j < 4; j++) prect(b, x + 18, 165 + j * 4, 6 + Math.floor(hash(j, x, Math.floor(t * 3)) * 16), 1, '#E8F6FF'); }
  [40, 108, 176].forEach(x => { prect(b, x - 12, 0, 24, 3, '#FFFFFF'); pdither(b, x - 16, 3, 32, 6, '#FFFFFF', .3); });
}
/* 屋里（day：白天、evening：晚上）：墙、窗、沙发、落地灯、挂画、地毯；地面 y=238。tint 给墙换颜色 */
function roomBG(b, t, o = {}) {
  const eve = o.evening, wall = o.wall || (eve ? '#3E3A5E' : '#F3E3CF');
  b.drawImage(cached('room' + wall + (eve ? 'e' : 'd'), 216, 384, g => {
    pbands(g, 0, 216, [[0, wall], [238, mixHex(wall, '#000000', .08)]], 3);
    for (let x = 6; x < 216; x += 12) prect(g, x, 0, 1, 238, 'rgba(0,0,0,.05)');
    // 窗
    prect(g, 120, 30, 80, 96, '#FFFFFF');
    if (eve) { pbands(g, 124, 72, [[34, '#1B2350'], [90, '#33306A'], [122, '#5A3E78']], 3); for (let i = 0; i < 6; i++) { const x = 124 + i * 12, h = 20 + Math.floor(hash(i, 111) * 30); prect(g, x, 122 - h, 11, h, '#22203E'); for (let y = 122 - h + 3; y < 120; y += 5) for (let xx = x + 2; xx < x + 10; xx += 4) if (hash(xx, y) > .45) prect(g, xx, y, 2, 2, '#FFD96A'); } }
    else { pbands(g, 124, 72, [[34, '#86C9F0'], [90, '#B5DDF4'], [122, '#D9EEF9']], 3); for (let i = 0; i < 5; i++) { const x = 124 + i * 15, h = 14 + Math.floor(hash(i, 112) * 20); prect(g, x, 122 - h, 13, h, '#B4C6D8'); } }
    prect(g, 158, 34, 3, 88, '#FFFFFF'); prect(g, 124, 76, 72, 3, '#FFFFFF'); prect(g, 116, 124, 88, 5, '#E8E2D8');
    // 挂画
    prect(g, 20, 40, 44, 32, '#8A5A35'); prect(g, 23, 43, 38, 26, eve ? '#5A7FB0' : '#9ED6A8'); pdisc(g, 50, 52, 4, '#FFE9A8'); for (let x = 23; x < 61; x++) prect(g, x, 62 + Math.round(Math.sin(x * .3) * 2), 1, 7, eve ? '#3E5A88' : '#5A9E45');
    // 沙发
    prect(g, 10, 176, 96, 40, '#3F6FA0'); prect(g, 14, 160, 88, 22, '#4F84B8'); prect(g, 6, 170, 10, 46, '#335C86'); prect(g, 100, 170, 10, 46, '#335C86');
    prect(g, 30, 168, 22, 12, '#FFD34E'); prect(g, 64, 168, 22, 12, '#FF9DB5'); prect(g, 14, 216, 4, 8, '#5E3B22'); prect(g, 98, 216, 4, 8, '#5E3B22');
    // 地面、地毯
    prect(g, 0, 238, 216, 146, eve ? '#5A4A3E' : '#C9A27A'); for (let y = 242; y < 384; y += 9) prect(g, 0, y, 216, 1, eve ? '#4A3C32' : '#B48C64');
    prect(g, 0, 238, 216, 2, eve ? '#3A2E26' : '#9C7A56');
    pell(g, 108, 270, 90, 16, eve ? '#6E3E5A' : '#E8B4A0'); pell(g, 108, 270, 80, 12, eve ? '#86506E' : '#F2C9B5');
    // 落地灯
    prect(g, 186, 140, 2, 98, '#5E5466'); prect(g, 178, 236, 18, 3, '#5E5466');
    for (let j = 0; j < 12; j++) prect(g, 180 - Math.floor(j / 3), 128 + j, 14 + 2 * Math.floor(j / 3), 1, '#FFE2A0');
  }), 0, 0);
  if (eve) { pdither(b, 160, 140, 56, 100, '#FFD27A', .18); pdither(b, 0, 238, 216, 40, '#FFD27A', .06); }
  else { const u = (t * .15) % 1; pdither(b, 124, 34, 72, 88, '#FFFFFF', .08 + .04 * Math.sin(t)); prectIn(b, 124 + Math.round(u * 90) - 10, 48, 14, 3, '#FFFFFF', 124, 34, 196, 122); }
  // 绿植一摆一摆
  const sw = Math.round(Math.sin(t * 1.4) * 1);
  prect(b, 114, 224, 12, 14, '#C9733E'); for (let i = 0; i < 7; i++) pdisc(b, 116 + (i % 3) * 4 + (i > 3 ? sw : 0), 208 + Math.floor(i / 3) * 5, 4, i % 2 ? '#3E7D3A' : '#5A9E45');
}
/* 夜里的城市（屏幕坐标，深色）：楼的剪影、一闪一闪的窗 */
function cityNight(g, t) {
  g.drawImage(cached('cityNight', W, H, c => {
    const gr = c.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#0B1030'); gr.addColorStop(.6, '#1B1F4A'); gr.addColorStop(1, '#2A2050');
    c.fillStyle = gr; c.fillRect(0, 0, W, H);
    for (let i = 0; i < 14; i++) { const x = i * 80 - 10, h = 300 + Math.floor(hash(i, 121) * 500); c.fillStyle = i % 2 ? '#141838' : '#191D42'; c.fillRect(x, H - h, 76, h); }
  }), 0, 0);
  for (let i = 0; i < 14; i++) { const x = i * 80 - 10, h = 300 + Math.floor(hash(i, 121) * 500); for (let y = H - h + 20; y < H - 20; y += 40) for (let xx = x + 10; xx < x + 66; xx += 20) if (hash(xx, y, Math.floor(t * .7 + xx)) > .7) { g.fillStyle = '#FFD96A'; g.fillRect(xx, y, 10, 15); } }
  bgGridLines(g, t);
}
function bgGridLines(g, t) { g.fillStyle = 'rgba(120,200,255,.05)'; for (let x = 0; x < W; x += 48) g.fillRect(x, 0, 2, H); for (let y = (t * 12) % 48; y < H; y += 48) g.fillRect(0, y, W, 2); }
