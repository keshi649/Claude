# 平面合成的镜头：满月和夜车、烟花、落日、舷窗外的地球。输出线性光的画面，和三维镜头一起冲印。
# python sc2d.py [--f all|0,30] [--out 目录] moon firework sun earth …
import os, sys, math, argparse, functools, numpy as np, cv2
cv2.setNumThreads(1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import DUR
W, H = 1920, 1080; CX, CY, R = 960.0, 590.0, 400.0
A = os.environ.get('YUAN_ASSETS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')) + '/misc'
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) + .5
rr = np.hypot(xx - CX, yy - CY)
cache = functools.lru_cache(maxsize=None)
C = lambda *a: np.array(a, np.float32)
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def fbm(w, h, base, oct=6, seed=0, gain=.52, aspect=1.0):
    """分形噪声，0~1；base：横向有几团，aspect>1 横着拉长。"""
    g = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); s = 0; a = 1.0
    for i in range(oct):
        nx = max(2, int(base * 2 ** i)); ny = max(2, int(base * 2 ** i * h / w * aspect)); m = g.random((ny + 3, nx + 3)).astype(np.float32)
        M = np.array([[nx / w, 0, 1], [0, ny / h, 1]], np.float32); o += a * cv2.warpAffine(m, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT); s += a; a *= gain
    return o / s
def shift(im, dx, dy=0.0, w=W, h=H):
    """从大图里取一块，亚像素平移。"""
    return cv2.warpAffine(im, np.array([[1, 0, dx], [0, 1, dy]], np.float32), (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
def noise1(n, base, oct, seed, gain=.5):
    return fbm(n, 4, base, oct, seed, gain, 1)[1]
def disc(cx=CX, cy=CY, r=R): return np.clip(r + .5 - np.hypot(xx - cx, yy - cy), 0, 1)
def over(im, a, c): a = a[..., None] if a.ndim == 2 else a; return im * (1 - a) + c * a
def poly(P, w=W, h=H, ss=4):
    """抗锯齿的多边形蒙版。P：[(x, y)…] 或者多个多边形的列表（一个个填：一起填的话，重叠的地方会互相抵消）。"""
    P = P if isinstance(P[0][0], (list, tuple, np.ndarray)) else [P]; m = np.zeros((h * ss, w * ss), np.uint8); [cv2.fillPoly(m, [np.round(np.asarray(p) * ss * 16).astype(np.int32)], 255, shift=4) for p in P]; return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

# ================================================================ 满月和夜车
@cache
def moon_disc(ss=2):
    """LRO 的真实月面，正对地球的那一面；高程图给一点点立体感。"""
    n = int(R * 2 * ss + 8); y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5 - n / 2) / (R * ss); y = -y; q = x * x + y * y; z = np.sqrt(np.maximum(0, 1 - q)); t = math.radians(-14); X, Y = x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)
    lat, lon = np.arcsin(np.clip(Y, -1, 1)), np.arctan2(X, z); c = cv2.imread(f'{A}/moon_color.tif', cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32) / 65535; h, w = c.shape[:2]; samp = lambda im: cv2.remap(im, ((lon / (2 * np.pi) + .5) * im.shape[1] - .5).astype(np.float32), ((.5 - lat / np.pi) * im.shape[0] - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    c = lin(np.clip(samp(c), 0, 1)); l = c.mean(2, keepdims=True); c = l + (c - l) * 1.5; md = np.median(l[q < .8]); c = np.maximum(c, 0) / md
    c = np.maximum(c, .02) ** 1.55                                                 # 月海和高地拉开
    e = samp(cv2.imread(f'{A}/moon_ldem.tif', cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535); e = cv2.GaussianBlur(e, (0, 0), 1.0); gx, gy = cv2.Sobel(e, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(e, cv2.CV_32F, 0, 1, ksize=3); s = 1 + np.clip((gx * .8 + gy * .6) * 7.0, -.55, .55) * np.clip(.35 + q, 0, 1); c = c * s[..., None]
    c = c * (.80 + .20 * z ** .5)[..., None]; a = np.clip((1 - np.sqrt(q)) * R * ss + .5, 0, 1); c = c * a[..., None]; c = cv2.resize(np.dstack([c, a]), (n // ss, n // ss), interpolation=cv2.INTER_AREA); return c

def ridge(seed, base, amp, freq, rough=.5, side=0.0, karst=0):
    """一道山脊线：x → y。side：两边往上抬多少；karst：叠几座陡峭的孤峰。"""
    n = W + 400; x = np.arange(n) - 200.0; g = np.random.default_rng(seed); y = base - amp * (noise1(n, freq, 9, seed, rough) - .5) * 2 - side * (np.abs(x - CX) / CX) ** 2.2
    for _ in range(karst):
        c, w, h = g.uniform(-100, W + 100), g.uniform(50, 130), g.uniform(.45, 1) * amp * 1.6; sk = g.uniform(-.4, .4); u = (x - c) / w; u = u * (1 + sk * np.sign(u)); y = np.minimum(y, base + 30 - h * np.exp(-np.abs(u) ** g.uniform(1.7, 2.4)) * (1 + .22 * (noise1(n, 26, 6, seed + int(c) % 97, .6) - .5) * 2) + 9 * (noise1(n, 110, 5, seed + 9, .6) - .5) * 2)
    return y.astype(np.float32)
def pines(y, seed, dens, hmin, hmax):
    """山脊上立一排松树的剪影。"""
    g = np.random.default_rng(seed); P = []
    for _ in range(dens):
        x = g.uniform(-150, W + 150); h = g.uniform(hmin, hmax); b = float(y[int(x) + 200]) + 6; w = h * g.uniform(.16, .24); L = [(x, b - h)]; k = 7
        for i in range(1, k + 1): t = i / k; L += [(x + w * t * g.uniform(.75, 1.1), b - h * (1 - t) + g.uniform(-1, 2)), (x + w * t * .55, b - h * (1 - t) - 1)]
        L += [(x + 1.5, b + 4), (x - 1.5, b + 4)]
        for i in range(k, 0, -1): t = i / k; L += [(x - w * t * .55, b - h * (1 - t) - 1), (x - w * t * g.uniform(.75, 1.1), b - h * (1 - t) + g.uniform(-1, 2))]
        P.append(L)
    return P

@cache
def moon_static():
    g = np.random.default_rng(4); S = {}
    # 天空、星星
    t = yy / H; sky = C(.0035, .0075, .024) * (1 - t)[..., None] + C(.012, .022, .052) * t[..., None]; st = np.zeros((H, W, 3), np.float32)
    for _ in range(620): x, y = g.uniform(0, W), g.uniform(0, 860); b = .05 * (1 / g.uniform(.06, 1)) ** 1.25 * .35; c = C(1, .92, .82) if g.random() < .4 else C(.80, .90, 1.0); cv2.circle(st, (int(x * 16), int(y * 16)), int(g.uniform(.5, .95) * 16), [float(v) for v in c * b], -1, cv2.LINE_AA, 4)
    S['sky'] = sky; S['stars'] = st * sm(rr, 470, 900)[..., None]
    # 云：横着拉长，再用低频噪声扭一遍
    w = W + 400; n1 = fbm(w, H, 3.2, 8, 11, .56, 3.4); n2 = fbm(w, H, 2.0, 4, 12, .5, 1.5); m = np.mgrid[0:H, 0:w].astype(np.float32); n1 = cv2.remap(n1, m[1] + (n2 - .5) * 260, m[0] + (fbm(w, H, 2.4, 4, 13) - .5) * 90, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); S['cloud'] = sm(n1, .49, .74); S['cloud2'] = sm(fbm(w, H, 5, 7, 14, .55, 4.6), .52, .80)
    # 山：由远到近四层
    Y = [ridge(31, 905, 60, 4.2, .50, 70, 5), ridge(32, 965, 70, 5.0, .52, 120, 6), ridge(35, 1032, 50, 3.6, .5, 190, 0), ridge(36, 1085, 34, 3.0, .45, 215, 0)]; col = [C(.022, .038, .078), C(.011, .020, .044), C(.0045, .0085, .019), C(.0012, .0020, .0045)]; L = []
    for i, y in enumerate(Y):
        m = np.clip(yy - .5 - y[200:200 + W][None] + 1, 0, 1)
        if i >= 2: tr = poly(pines(y, 50 + i, 170 if i == 2 else 120, 18 if i == 2 else 34, 40 if i == 2 else 92)); m = np.maximum(m, tr)
        d = np.clip((yy - y[200:200 + W][None]) / (150, 120, 90, 200)[i], 0, 1); fog = C(.050, .072, .115) * (1.0, .75, .40, .0)[i]; tex = fbm(W, H, 30, 5, 60 + i, .6) if i < 2 else .5; c = col[i] * (1 - d[..., None]) + (col[i] * .5 + fog) * d[..., None]; c = c * (.72 + .56 * (tex if i < 2 else .5))[..., None] if i < 2 else c; L.append((m, c))
    S['hill'] = L; S['mist'] = fbm(W + 400, H, 3.0, 6, 71, .55, 2.6); S['mist2'] = fbm(W + 400, H, 4.0, 6, 72, .55, 3.0)
    # 山坳里的村子：一小片一小片的灯
    v = np.zeros((H, W, 3), np.float32)
    for cx, cy, sx, sy, k in ((330, 1000, 120, 12, 34), (1500, 1008, 150, 12, 40), (760, 1040, 90, 9, 16), (1180, 1046, 90, 9, 16)):
        for _ in range(k): x, y = g.normal(cx, sx), g.normal(cy, sy); b = g.uniform(.4, 2.2); s = g.uniform(1.0, 2.0); cv2.rectangle(v, (int((x - s) * 16), int((y - s * .8) * 16)), (int((x + s) * 16), int((y + s * .8) * 16)), [float(q) for q in C(1, .58, .20) * b], -1, cv2.LINE_AA, 4)
    S['vil'] = v; return S

DECK = 852.0; Z = 1.62; V = 10.4                 # 桥面高度、车和桥的放大倍数、车速（像素/帧）
@cache
def train(ss=4):
    """八节车厢的动车组剪影，窗里亮着灯。返回 (颜色, 蒙版)，车头朝右。"""
    LC, HT, n = 187, 27, 6; L = LC * n; ss = ss * Z; g = np.random.default_rng(3); w, h = int((L + 60) * ss), int(60 * ss); c = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32); top, bot = int(14 * ss), int((14 + HT) * ss); pt = lambda P: [np.round(np.array(P) * 16).astype(np.int32)]; X = lambda x: (30 + x) * ss
    nose = lambda s, x0: [(X(x0 + s * d), top + ss * q) for d, q in ((0, 0), (12, .4), (26, 2.2), (40, 6.2), (52, 11.5), (61, 17.5), (65, 22), (64, 25.5), (58, 27))]
    body = [(X(66), top)] + nose(1, L - 66)[0:] + nose(-1, 66)[::-1]; cv2.fillPoly(a, pt(body), 1.0, cv2.LINE_AA, 4); cv2.fillPoly(c, pt(body), (.020, .024, .034), cv2.LINE_AA, 4)
    cv2.rectangle(c, (int(X(64)), top), (int(X(L - 64)), top + int(1.0 * ss)), (.075, .090, .125), -1); cv2.rectangle(c, (int(X(60)), top + int(18.2 * ss)), (int(X(L - 50)), top + int(19.4 * ss)), (.10, .020, .018), -1)
    for i in range(n):
        x0 = i * LC; cv2.rectangle(c, (int(X(x0 + LC - 1.2)), top), (int(X(x0 + LC + 1.2)), int(bot - ss * 2)), (.004, .004, .006), -1) if i < n - 1 else None
        for k in range(12):
            x = x0 + 13.5 + k * 13.6
            if x < 44 or x > L - 52: continue
            b = g.uniform(1.5, 2.6) if g.random() < .93 else .12; q = C(1, .66, .30) * b; cv2.rectangle(c, (int(X(x)), top + int(6.4 * ss)), (int(X(x + 9.6)), top + int(15.2 * ss)), [float(v) for v in q], -1)
            for u in ([x + g.uniform(2, 4)] if g.random() < .62 and b > 1 else []) + ([x + g.uniform(6, 8)] if g.random() < .4 and b > 1 else []): u = X(u); cv2.circle(c, (int(u), top + int(11.4 * ss)), int(1.35 * ss), (.10, .045, .02), -1, cv2.LINE_AA); cv2.ellipse(c, (int(u), top + int(15.0 * ss)), (int(2.1 * ss), int(2.3 * ss)), 0, 180, 360, (.10, .045, .02), -1, cv2.LINE_AA)
        for k in (3.2, LC - 8.5): cv2.rectangle(c, (int(X(x0 + k)), top + int(5.4 * ss)), (int(X(x0 + k + 4.4)), top + int(20 * ss)), (.30, .20, .10), -1) if 60 < x0 + k < L - 60 else None
    cv2.fillPoly(c, pt([(X(L - 47), top + 3.6 * ss), (X(L - 36), top + 5.0 * ss), (X(L - 25), top + 9.6 * ss), (X(L - 40), top + 9.6 * ss)]), (.45, .30, .15), cv2.LINE_AA, 4)
    for x in (LC * 1.5, LC * 4.5): cv2.polylines(c, pt([(X(x), top), (X(x + 9), top - 6 * ss), (X(x + 1), top - 12.4 * ss), (X(x + 12), top - 12.6 * ss)]), False, (.004, .004, .006), int(ss), cv2.LINE_AA, 4); cv2.polylines(a, pt([(X(x), top), (X(x + 9), top - 6 * ss), (X(x + 1), top - 12.4 * ss), (X(x + 12), top - 12.6 * ss)]), False, 1.0, int(ss), cv2.LINE_AA, 4)
    return c, a, L * Z

@cache
def viaduct():
    """高架桥、接触网立柱和电线。画得比画面宽，镜头平移时用。"""
    w, ss = W + 300, 3; D = DECK; z = lambda q: D + q * Z; m = np.zeros((H * ss, w * ss), np.uint8); q = lambda P: np.round(np.array(P, float) * ss * 16).astype(np.int32); f = lambda P: cv2.fillPoly(m, [q(P)], 255, cv2.LINE_AA, 4)
    f([(0, z(0)), (w, z(0)), (w, z(+5)), (0, z(+5))]); f([(0, z(-5)), (w, z(-5)), (w, z(-3.6)), (0, z(-3.6))]); f([(0, z(+5)), (w, z(+5)), (w, z(+13)), (0, z(+13))])
    for x in range(0, w, 11): f([(x, z(-5)), (x + 1.6, z(-5)), (x + 1.6, z(0)), (x, z(0))])
    for x in range(-60, w + 400, 350):
        f([(x - 25, z(11)), (x + 25, z(11)), (x + 17, z(24)), (x - 17, z(24))]); f([(x - 14, z(22)), (x + 14, z(22)), (x + 19, H), (x - 19, H)])
    k = 262
    for x in range(-40, w + 400, k):
        f([(x - 2.3, z(-62)), (x + 2.3, z(-62)), (x + 3, z(0)), (x - 3, z(0))]); cv2.polylines(m, [q([(x, z(-57)), (x + 36, z(-50))]), q([(x, z(-42)), (x + 36, z(-50))]), q([(x, z(-44)), (x + 39, z(-40))])], False, 255, 6, cv2.LINE_AA, 4)
        t = np.linspace(0, 1, 24); cv2.polylines(m, [q(np.c_[x + 36 + k * t, z(-50) + 11 * 4 * t * (1 - t)]), q([(x + 39, z(-40)), (x + 39 + k, z(-40))]), q(np.c_[x + k * t, z(-61) + 8 * 4 * t * (1 - t)])], False, 225, 3, cv2.LINE_AA, 4)
        for u in (.2, .4, .6, .8): cv2.line(m, tuple(q((x + 36 + k * u, z(-50) + 44 * u * (1 - u)))), tuple(q((x + 36 + k * u, z(-40)))), 170, 1, cv2.LINE_AA, 4)
    return cv2.resize(m, (w, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def moon(f, N):
    S = moon_static(); im = S['sky'] + S['stars'] * (1 + .25 * np.sin(f * .5 + xx * .37 + yy * .21))[..., None]
    halo = np.exp(-np.maximum(rr - R, 0) / 95) * .115 + np.exp(-np.maximum(rr - R, 0) / 330) * .062; im = im + halo[..., None] * C(.74, .84, 1.0)
    d = moon_disc(); n = d.shape[0]; x0, y0 = int(CX - n / 2), int(CY - n / 2); ext = np.clip((yy - 190) / 800, 0, 1)[..., None]; m = np.zeros((H, W, 4), np.float32); m[y0:y0 + n, x0:x0 + n] = d; mo = m[..., :3] * (C(1.0, .93, .80) * (1 - ext) + C(1.0, .76, .47) * ext) * (.90 - .26 * ext); im = im * (1 - m[..., 3:]) + mo + m[..., 3:] * C(.012, .020, .040)
    # 云：离月亮越近越亮，薄薄地盖过月面
    c1, c2 = shift(S['cloud'], 40 + 1.15 * f), shift(S['cloud2'], 260 - .55 * f); band = np.clip(1.15 - np.abs(yy - 430) / 520, 0, 1); a = np.clip(c1 * band * .80 + c2 * .35 * band, 0, .86); ins = disc(); lit = .010 + .30 * np.exp(-np.maximum(rr - R * .9, 0) / 250); cc = C(.86, .90, 1.0) * lit[..., None] * (1 - .55 * c1[..., None] * (rr > R)[..., None]); a = a * (1 - ins * .52); cc = cc * (1 - ins[..., None]) + C(1.0, .88, .70) * .30 * ins[..., None]; im = over(im, a, cc)
    # 远山 → 桥和车 → 近山
    HL = S['hill']; fog = lambda k, dx, y1, y2, g, c: over(im, sm(shift(S[k], dx), .38, .72) * sm(yy, y1, y2) * g, c)
    im = over(im, HL[0][0], HL[0][1]); im = fog('mist', 60 + .8 * f, 850, 960, .75, C(.085, .110, .165)); im = over(im, HL[1][0], HL[1][1]); im = fog('mist2', 120 - 1.0 * f, 900, 1010, .72, C(.060, .080, .125))
    v = shift(viaduct(), 100 + .55 * f); fade = sm(yy, 880, 1035)[..., None]; im = over(im, v, C(.0035, .0050, .0100) * (1 - fade) + C(.045, .062, .100) * fade)
    c, al, L = train(); ss = 4; nose = 690 + V * f; tail = nose - L; top = DECK - (27 + 14 - .5) * Z; bl = max(3, int(V * .38 * ss)) | 1; k = np.ones((1, bl), np.float32) / bl; key = 'tb'
    if key not in S: S[key] = (cv2.filter2D(c * al[..., None], -1, k), cv2.filter2D(al, -1, k))
    cb, ab = S[key]; M = np.array([[ss, 0, -(tail - 30 * Z) * ss], [0, ss, -top * ss]], np.float32); pre = lambda q: cv2.GaussianBlur(q, (0, 0), ss * .32)
    if 'tp' not in S: S['tp'] = (pre(cb), pre(ab))
    tc, ta = (cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) for q in S['tp']); im = im * (1 - ta[..., None]) + tc
    glow = cv2.GaussianBlur(tc[int(DECK) - 140:int(DECK) + 190], (0, 0), 26); im[int(DECK) - 140:int(DECK) + 190] += glow * .55
    hx, hy = nose - 5 * Z, DECK - 8 * Z; dx, dy = xx - hx, yy - hy; im += (np.exp(-(dx * dx + dy * dy) / 70) * 5.0 + np.exp(-np.hypot(dx, dy) / 28) * .50)[..., None] * C(1, .93, .80); beam = np.where(dx > 0, np.exp(-(dy / (4 + dx * .085)) ** 2) * np.exp(-dx / 250) * .16, 0) * sm(dx, 0, 14); im += beam[..., None].astype(np.float32) * C(1, .92, .78)
    im = im + S['vil'] * (1 + .12 * np.sin(f * .9 + xx * .9))[..., None]; im = fog('mist', 230 - 1.3 * f, 985, 1060, .50, C(.040, .054, .085))
    for i, sp in ((2, .55), (3, 1.25)): m_ = shift(HL[i][0], sp * (f - N / 2)); im = over(im, m_, HL[i][1])
    return im.astype(np.float32)

# ================================================================ 烟花
@cache
def fw_static():
    g = np.random.default_rng(6); t = yy / H; sky = C(.004, .007, .022) * (1 - t)[..., None] + C(.030, .020, .046) * t[..., None] ** 2; WL = 966.0
    # 江对岸的老城：城墙、角楼、层层屋顶
    P = []; win = []
    def hall(x, b, w, h, fl):
        y = b
        for k in range(fl): ww = w * (1 - .20 * k); hh = h / fl; P.append([(x - ww / 2, y), (x + ww / 2, y), (x + ww / 2, y - hh * .56), (x - ww / 2, y - hh * .56)]); e = ww * .70; P.append([(x - e, y - hh * .60), (x - e * .93, y - hh * .52), (x + e * .93, y - hh * .52), (x + e, y - hh * .60), (x + e * .78, y - hh * .66), (x + ww * .40, y - hh * 1.0), (x - ww * .40, y - hh * 1.0), (x - e * .78, y - hh * .66)]); [win.append((x + q * ww / 7, y - hh * .27, ww / 18, hh * .18)) for q in range(-3, 4)]; y -= hh * .98
        P.append([(x - 1.5, y), (x + 1.5, y), (x, y - h * .10)])
    x = -30
    while x < W + 60: w = g.uniform(46, 96); hall(x, WL, w, g.uniform(26, 46), 1); x += w * g.uniform(1.0, 1.3)
    hall(250, WL, 86, 158, 5); hall(1660, WL, 128, 118, 3); hall(1290, WL, 70, 74, 2); hall(560, WL, 78, 66, 2)
    m = poly(P); l = np.zeros((H, W, 3), np.float32)
    for (x, y, w, h) in win: b = g.uniform(.5, 1.9) * (g.random() < .82); cv2.rectangle(l, (int((x - w) * 16), int((y - h) * 16)), (int((x + w) * 16), int((y + h) * 16)), [float(v) for v in C(1, .52, .17) * b], -1, cv2.LINE_AA, 4)
    # 近处仰头看的人
    hd = []; bd = []
    for i in range(46):
        x = g.uniform(-20, W + 20); s = g.uniform(17, 25); y = 1092 - g.uniform(0, 26) - 20 * abs(x - CX) / CX; hd.append((x, y - s * 1.7, s * .60)); bd.append([(x - s * 1.35, H + 20), (x - s * 1.25, y - s * .55), (x - s * .5, y - s * 1.0), (x + s * .5, y - s * 1.0), (x + s * 1.25, y - s * .55), (x + s * 1.35, H + 20)])
        if g.random() < .20: bd.append([(x + s * 1.0, y - s * .6), (x + s * 1.6, y - s * 2.6), (x + s * 1.9, y - s * 2.5), (x + s * 1.4, y - s * .4)]); bd.append([(x + s * 1.45, y - s * 3.3), (x + s * 2.15, y - s * 3.2), (x + s * 2.05, y - s * 2.45), (x + s * 1.35, y - s * 2.55)])
    cr = poly(bd); ss = np.zeros((H * 2, W * 2), np.uint8); [cv2.ellipse(ss, (int(x * 2), int(y * 2)), (int(s * 2), int(s * 2.3)), 0, 0, 360, 255, -1, cv2.LINE_AA) for x, y, s in hd]; cr = np.maximum(cr, cv2.resize(ss, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    return dict(sky=sky, city=m, lit=l, crowd=cr, WL=WL, smoke=fbm(W, H, 4, 7, 8, .56))

def shell(im, cx, cy, rad, t, n, seed, c0, c1, tail=.42, width=1.35, jit=.05, grav=16, bright=1.0, tip=2.2):
    """一朵礼花：星火从中心炸开，拖着尾巴。t：0 刚炸开 → 1 开满。"""
    g = np.random.default_rng(seed); i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i + g.normal(0, .10, n); d = np.stack([np.sin(ph) * np.cos(th), np.cos(ph)], -1) * (1 + g.normal(0, jit, n))[:, None]; e = 1 - (1 - t) ** 3; ss = 2; L = np.zeros((H * ss, W * ss, 3), np.float32); K = 9
    d = d / max(1.0, np.quantile(np.hypot(d[:, 0], d[:, 1]), .985)); flick = g.uniform(.55, 1.2, n)
    for j in range(n):
        q = np.linspace(max(0, e - tail * (.35 + .65 * t)), e, K + 1); P = np.stack([cx + d[j, 0] * rad * q, cy + d[j, 1] * rad * q + grav * t * t * (q / max(e, .01)) ** 2 * .5], -1) * ss
        for k in range(K): u = (k + 1) / K; c = (C(*c0) * (1 - u) + C(*c1) * u) * bright * flick[j] * (.10 + .90 * u ** 2.0); cv2.line(L, tuple(np.round(P[k] * 16).astype(int)), tuple(np.round(P[k + 1] * 16).astype(int)), [float(v) for v in c], max(1, int(round(width * ss * (.5 + .5 * u)))), cv2.LINE_AA, 4)
        cv2.circle(L, tuple(np.round(P[-1] * 16).astype(int)), int(width * ss * 1.0 * 16), [float(v) for v in C(*c1) * tip * bright * flick[j]], -1, cv2.LINE_AA, 4)
    return cv2.resize(L, (W, H), interpolation=cv2.INTER_AREA)

def firework(f, N):
    S = fw_static(); WL = S['WL']; t = min(1, .34 + f / 9.5); ph = f / 24
    L = shell(None, CX, CY, R / .985, t, 460, 1, (1.0, .22, .03), (1.0, .60, .20), .56, 1.75, .012, 10, 2.6, 3.0) + shell(None, CX, CY, R * .50, min(1, t * 1.05), 170, 2, (1.0, .06, .04), (1.0, .22, .12), .60, 1.6, .03, 6, 2.6, 3.0)
    for cx, cy, r_, t0, sd, a, b in ((245, 330, 165, .52, 3, (.20, .55, 1.0), (.55, .85, 1.0)), (1690, 300, 190, .30, 4, (.9, .12, .30), (1.0, .50, .60)), (1530, 640, 95, .10, 5, (.25, .9, .35), (.7, 1, .7)), (430, 690, 90, .02, 7, (1, .6, .15), (1, .85, .5))): L += shell(None, cx, cy, r_, min(1, t0 + f / 16), 130, sd, a, b, .55, 1.4, .06, 14, 1.9 * max(.25, 1.25 - t0 - f / 22))
    g = np.random.default_rng(100 + f); th = g.uniform(0, 6.283, 260); q = R * np.sqrt(g.uniform(.15, .98, 260))
    for a, r_ in zip(th, q): cv2.circle(L, (int((CX + r_ * np.cos(a)) * 16), int((CY + r_ * np.sin(a)) * 16)), int(g.uniform(.6, 1.5) * 16), [float(v) for v in C(1, .86, .62) * g.uniform(.5, 2.6) * t], -1, cv2.LINE_AA, 4)
    fl = math.exp(-f * .55); im = S['sky'] + S['smoke'][..., None] * (np.exp(-(rr / 430) ** 2) * (.055 + .22 * fl))[..., None] * C(1.0, .50, .24) + np.exp(-rr / 260)[..., None] * C(1, .62, .30) * (.05 + .50 * fl); im = im + L
    glow = C(.26, .125, .055) * (.35 + .65 * fl); im = over(im, S['city'], C(.010, .009, .016) + glow * .12 * sm(yy, WL - 130, WL - 20)[..., None]) + S['lit']
    # 江面倒影
    y0 = int(WL); n = H - y0; src = cv2.GaussianBlur(im, (0, 0), sigmaX=1.6, sigmaY=5); w = fbm(W, H, 26, 4, 40 + f % 3, .6, 9.0); Y = (2 * WL - WL - (yy[y0:] - WL) * 4.2 + (w[y0:] - .5) * 130).astype(np.float32); X = (xx[y0:] + (w[y0:] - .5) * 34).astype(np.float32); im[y0:] = cv2.remap(src, X, np.clip(Y, 0, WL - 1), cv2.INTER_LINEAR) * np.linspace(.62, .34, n)[:, None, None] * (.55 + .9 * w[y0:, :, None]) + C(.004, .005, .012)
    up = np.clip(S['crowd'] - shift(S['crowd'], 0, -2.2), 0, 1); im = over(im, S['crowd'], C(.0040, .0034, .0052)) + cv2.GaussianBlur(up, (0, 0), .8)[..., None] * C(1, .46, .18) * (.05 + .10 * fl); return im.astype(np.float32)

# ================================================================ 长河落日圆
@cache
def sun_static():
    t = np.clip(yy / 905, 0, 1.2)[..., None]; sky = C(.100, .040, .052) * (1 - t) + C(.62, .135, .036) * t; Y = [ridge(41, 912, 24, 3.6, .5, 26, 0), ridge(42, 940, 26, 2.6, .5, 62, 0), ridge(45, 1000, 26, 2.2, .42, 96, 0), ridge(46, 1066, 30, 1.7, .40, 120, 0)]; return dict(sky=sky, Y=Y, cl=fbm(W + 200, H, 2.6, 8, 21, .56, 6.0), rip=fbm(W, H, 40, 4, 22, .6, 7.0), sm=fbm(300, 700, 3, 6, 23, .55))
def goose(x, y, s, w):
    """一只雁，朝右飞，斜着看：远处的翅膀朝上，近处的翅膀朝下。w：-1~1，翅膀张开多少。"""
    q = lambda *a: [(x + s * u, y + s * v) for u, v in a]; h = 1.02 + .34 * w; k = .74 - .30 * w; r = .18 * w
    body = q((-1.05, .02), (-.75, -.06), (-.20, -.115), (.35, -.10), (.80, -.05), (1.20, -.085), (1.34, -.11), (1.50, -.065), (1.32, -.02), (.82, .03), (.35, .10), (-.20, .115), (-.75, .06))
    far = q((.38, -.05), (.34 + r, -.42 * h), (.10 + r, -.92 * h), (-.42, -1.40 * h), (-.72, -1.52 * h), (-.52, -1.12 * h), (-.36, -.66 * h), (-.26, -.04)); near = q((.36, .04), (.26 + r, .46 * k), (-.02 + r, .98 * k), (-.60, 1.44 * k), (-.92, 1.54 * k), (-.66, 1.10 * k), (-.44, .60 * k), (-.28, .04)); return [body, far, near]
def camel(x, y, s):
    """一匹骆驼的剪影，头朝左。"""
    b = [(-1.02, -1.30), (-.92, -1.38), (-.78, -1.36), (-.72, -1.24), (-.70, -1.02), (-.62, -.82), (-.50, -.86), (-.40, -1.02), (-.30, -1.22), (-.22, -1.24), (-.12, -1.02), (.0, -.94), (.10, -1.04), (.20, -1.24), (.28, -1.24), (.40, -1.02), (.54, -.88), (.62, -.76), (.66, -.56), (.64, -.44), (.60, -.60), (.56, -.50), (.55, -.30), (.57, 0), (.48, 0), (.45, -.28), (.40, -.48), (.36, -.30), (.32, 0), (.23, 0), (.27, -.30), (.26, -.50), (-.18, -.48), (-.22, -.28), (-.20, 0), (-.29, 0), (-.33, -.30), (-.35, -.46), (-.42, -.28), (-.48, 0), (-.57, 0), (-.51, -.30), (-.50, -.52), (-.64, -.62), (-.78, -.84), (-.84, -1.06), (-.88, -1.18), (-1.00, -1.18), (-1.06, -1.24)]; return [[(x + s * u, y + s * v) for u, v in b]]
def sun(f, N):
    S = sun_static(); im = S['sky'].copy(); g = np.exp(-np.maximum(rr - R, 0) / 170); im += g[..., None] * C(1.0, .22, .030) * .48; d = disc(); t = np.clip((yy - 190) / 800, 0, 1)[..., None]; im = over(im, d, C(1.75, .43, .040) * (1 - t) + C(1.15, .115, .010) * t); c = shift(S['cl'], 50 + 1.2 * f); a = sm(c, .50, .72) * np.clip(1 - np.abs(yy - 640) / 330, 0, 1); im = over(im, a * (.72 - .30 * d), C(.40, .070, .034) * (1 - d[..., None]) + C(.70, .070, .012) * d[..., None])
    HZ = 905.0
    for i, y in enumerate(S['Y'][:2]): m = np.clip(yy - y[200:200 + W][None] + .5, 0, 1); im = over(im, m, (C(.42, .085, .045), C(.24, .045, .030))[i])
    # 大漠孤烟
    u = np.clip((HZ + 24 - yy) / 520, 0, 1); cx = 1540 + 60 * u ** 1.6 + 16 * np.sin(u * 9 + 1) * u; sk = np.exp(-((xx - cx) / (4 + 26 * u ** 1.2)) ** 2) * (u > 0) * (1 - u) ** .7; im = over(im, sk * .62, C(.20, .055, .050))
    # 长河：从地平线弯到近前，映着天
    yb = np.clip((yy - 930) / (H - 930), 0, 1); cxr = CX + 40 * np.sin(yb * 4.4 + .3) * (1 - yb) + 130 * yb ** 1.5 * np.sin(yb * 3 + .4); wd = 8 + 640 * yb ** 1.75; riv = np.clip((wd - np.abs(xx - cxr)) / 2, 0, 1) * (yy > 931); dune = [S['Y'][2], S['Y'][3]]; land = over(np.zeros_like(im) + C(.150, .028, .020), sm(yy, 950, 1080), C(.040, .008, .010)); im = over(im, np.clip(yy - 932, 0, 1), land)
    w = S['rip']; gl = np.exp(-((xx - CX) / (120 + 330 * yb)) ** 2); rf = C(.62, .115, .030) * .75 + (gl * (.55 + 2.6 * sm(w + .05 * np.sin(f + xx * .05), .50, .66)))[..., None] * C(1.7, .42, .055); im = over(im, riv, rf)
    m = np.clip(yy - S['Y'][2][200:200 + W][None] + .5, 0, 1) * (1 - riv) * sm(np.abs(xx - CX), 300, 520); im = over(im, m, C(.050, .010, .010)); P = []
    for i in range(6): x = 1180 + i * 92 - 1.2 * f; P += camel(x, float(S['Y'][2][int(x) + 200]) + 5 - 0, 46 + (i * 7) % 5)
    for i in range(6):
        x = 1180 + i * 92 - 1.2 * f - 66
        if i % 2 == 0: y = float(S['Y'][2][int(x) + 200]) + 5; P.append([(x - 6, y), (x - 7, y - 26), (x - 3, y - 34), (x + 3, y - 34), (x + 7, y - 26), (x + 7, y)]); P.append([(x + 5 * math.cos(q), y - 39 + 5.5 * math.sin(q)) for q in np.linspace(0, 6.28, 12)])
    im = over(im, poly(P), C(.018, .0045, .006)); V = []
    for i in range(-5, 7): k = abs(i); x = 905 + 5.5 * f - k * 58 + 3 * math.sin(i * 7); y = 470 + i * 31 + k * 3 - 1.2 * f; V += goose(x, y, 24, math.sin(f * .95 + k * .8 + i))
    im = over(im, poly(V), C(.030, .005, .006)); m = np.clip(yy - S['Y'][3][200:200 + W][None] + .5, 0, 1) * sm(np.abs(xx - CX), 420, 760); return over(im, m, C(.010, .003, .005)).astype(np.float32)

# ================================================================ 舷窗外：夜里的中国，天边刚要亮
@cache
def earth_maps():
    d = lin(cv2.imread(f'{A}/earth_day.jpg')[..., ::-1].astype(np.float32) / 255); n = lin(cv2.imread(f'{A}/earth_night.jpg')[..., ::-1].astype(np.float32) / 255); c = fbm(4096, 2048, 14, 8, 5, .58, 1.3); q = np.mgrid[0:2048, 0:4096].astype(np.float32); c = cv2.remap(c, q[1] + (fbm(4096, 2048, 9, 4, 6) - .5) * 420, q[0] + (fbm(4096, 2048, 9, 4, 7) - .5) * 260, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); l = n @ C(.35, .45, .20); l = np.maximum(l - cv2.GaussianBlur(l, (0, 0), 9) * 1.05 - .0015, 0); l = np.minimum(l / np.quantile(l[l > 0], .985), 1.6) ** 1.15; return d, l[..., None].repeat(3, 2).astype(np.float32), sm(c, .53, .74)
def earth(f, N):
    """低头看见东亚的灯火，天边正要日出。每帧往东飘一点。"""
    d, n, cl = earth_maps(); alt = 1.30; la, lo = math.radians(17), math.radians(99 + .40 * f); P = alt * C(math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)); up0 = P / np.linalg.norm(P); E = C(-math.sin(lo), math.cos(lo), 0); Nn = np.cross(up0, E); az = math.radians(36); hd = E * math.sin(az) + Nn * math.cos(az); a = math.radians(-55); F = hd * math.cos(a) + up0 * math.sin(a); Rt = np.cross(F, up0); Rt /= np.linalg.norm(Rt); U = np.cross(Rt, F); k = math.tan(math.radians(31)) / R; x, y = (xx - CX) * k, -(yy - CY) * k; ro = math.radians(-8); x, y = x * math.cos(ro) - y * math.sin(ro), x * math.sin(ro) + y * math.cos(ro)
    D = F + x[..., None] * Rt + y[..., None] * U; D /= np.linalg.norm(D, axis=2, keepdims=True); b = D @ P; c = P @ P - 1; q = b * b - c; hit = (q > 0) & (b < 0); t = np.where(hit, -b - np.sqrt(np.maximum(q, 0)), 0); X = P + D * t[..., None]; imp = np.sqrt(np.maximum(P @ P - b * b, 0)); lat, lon = np.arcsin(np.clip(X[..., 2], -1, 1)), np.arctan2(X[..., 1], X[..., 0]); S = lambda m: cv2.remap(m, (((lon / (2 * np.pi) + .5) % 1) * m.shape[1]).astype(np.float32), ((.5 - lat / np.pi) * m.shape[0]).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    sa, dip = az + math.radians(13), math.acos(1 / alt) - math.radians(.9 + .05 * f); hs = E * math.sin(sa) + Nn * math.cos(sa); SN = hs * math.cos(dip) - up0 * math.sin(dip)          # 太阳刚从地平线冒头
    mu = X @ SN; day = sm(mu, -.05, .20); tw = np.exp(-((mu + .01) / .055) ** 2); C1 = S(cl) * .85; nt = np.maximum(S(n), 0) * .16; gl = cv2.GaussianBlur(nt, (0, 0), 3) + cv2.GaussianBlur(nt, (0, 0), 11); base = S(d); moonl = .055; col = np.maximum(base, .012) * (day * 1.4 + moonl)[..., None] * C(.62, .85, 1.15) + (nt * C(1.35, .88, .42) * 13 + gl * 5 * C(1.2, .66, .26)) * (1 - day)[..., None] * (1 - .70 * C1[..., None]); cc = (day * 1.2)[..., None] + tw[..., None] * C(.42, .16, .07) + C(.016, .021, .036); col = over(col, C1 * .85, cc); fr = np.clip(1 + (D * X).sum(2), 0, 1) ** 4.5; col += fr[..., None] * C(.08, .24, .62) * (.06 + .75 * sm(mu, -.30, .10))[..., None]
    m = np.clip((1.0 - imp) / .0007 + .5, 0, 1) * (b < 0); h = np.maximum(imp - 1.0, 0); near = P - b[..., None] * D; mu2 = (near / np.maximum(np.linalg.norm(near, axis=2, keepdims=True), 1e-6)) @ SN; g = sm(mu2, -.42, .02); at = np.exp(-h / .0065)[..., None] * C(1.0, .40, .12) * (g ** 3)[..., None] * 1.3 + np.exp(-h / .016)[..., None] * C(.13, .38, 1.0) * (.10 + 1.25 * g)[..., None] + np.exp(-h / .005)[..., None] * C(.10, .30, .16) * .25
    r = np.random.default_rng(3); st = np.zeros((H, W, 3), np.float32)
    for _ in range(300): cv2.circle(st, (int(r.uniform(540, 1380) * 16), int(r.uniform(170, 700) * 16)), int(r.uniform(.5, .9) * 16), [float(r.uniform(.03, .35))] * 3, -1, cv2.LINE_AA, 4)
    im = over(st + at, m, col); v = np.array([SN @ Rt, SN @ U, SN @ F]); u0, w0 = v[0] / v[2] / k, v[1] / v[2] / k; sx = CX + u0 * math.cos(-ro) - w0 * math.sin(-ro); sy = CY - (u0 * math.sin(-ro) + w0 * math.cos(-ro)); q = np.hypot(xx - sx, yy - sy); an = np.arctan2(yy - sy, xx - sx); return np.maximum(im + (np.exp(-(q / 10) ** 2) * 16 + np.exp(-q / 30) * 1.5 + np.exp(-q / 170) * .20 + np.exp(-q / 75) * np.abs(np.cos(an * 3 + .5)) ** 60 * 1.8)[..., None] * C(1, .88, .70), 0).astype(np.float32)

SHOT = dict(moon=moon, firework=firework, sun=sun, earth=earth)
def one(a):
    n, f, out = a; N = DUR.get({'earth': 'port'}.get(n, n)); p = f'{out}/{n}/{f:04d}.exr'
    import OpenEXR; im = SHOT[n](f, N); os.makedirs(os.path.dirname(p), exist_ok=True); OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.ascontiguousarray(im.astype(np.float16))}).write(p + '.part.exr'); os.replace(p + '.part.exr', p); return p
if __name__ == '__main__':
    import multiprocessing as mp, time
    ap = argparse.ArgumentParser(); ap.add_argument('names', nargs='+'); ap.add_argument('--f', default='mid'); ap.add_argument('--out', default=os.environ.get('YUAN_OUT', 'out')); ap.add_argument('--j', type=int, default=4); a = ap.parse_args(); J = []
    for n in a.names: N = DUR[{'earth': 'port'}.get(n, n)]; J += [(n, f, a.out) for f in ({'mid': [N // 2], 'all': range(N)}.get(a.f) or [int(v) for v in a.f.split(',')])]
    t = time.time()
    with mp.Pool(min(a.j, len(J))) as p: list(p.imap_unordered(one, J, chunksize=max(1, len(J) // (a.j * 3))))
    print(f'{len(J)} 帧，{time.time() - t:.1f} 秒')
