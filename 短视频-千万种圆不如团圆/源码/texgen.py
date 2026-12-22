# 自己画的贴图：铜钱、月饼、油纸伞、拨浪鼓、钟面、墨圈、橘瓣……  python texgen.py [名字…]
import numpy as np, cv2, os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
A = os.environ.get('YUAN_ASSETS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'))
OUT = f'{A}/tex'; F = f'{A}/fonts'; os.makedirs(OUT, exist_ok=True)
T = {}
def tex(f): T[f.__name__] = f; return f
def font(n, s): return ImageFont.truetype(f'{F}/{n}', s)
def polar(S, k=.49):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32); x = (x - S / 2 + .5) / (S * k); y = -(y - S / 2 + .5) / (S * k)
    return np.hypot(x, y), np.arctan2(y, x), x, y
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def fbm(S, seed, base=4, oct=6, gain=.55):
    r = np.random.default_rng(seed); o = np.zeros((S, S), np.float32); a = 1; t = 0
    for i in range(oct):
        n = base * 2 ** i
        if n > S: break
        g = r.random((n + 3, n + 3)).astype(np.float32); o += a * cv2.resize(g, (S, S), interpolation=cv2.INTER_CUBIC); t += a; a *= gain
    return o / t
def glyph(S, items):
    """items: (字, 字体, 字号, 中心x, 中心y, 旋转角度)，坐标占边长的比例。返回 0~1。"""
    im = Image.new('L', (S, S), 0)
    for c, fn, sz, x, y, rot in items:
        f = font(fn, int(sz * S)); g = Image.new('L', (int(sz * S * 1.6),) * 2, 0); d = ImageDraw.Draw(g)
        d.text((g.width / 2, g.height / 2), c, font=f, fill=255, anchor='mm')
        bb = g.getbbox(); cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2       # 按墨迹居中
        g = g.transform(g.size, Image.AFFINE, (1, 0, cx - g.width / 2, 0, 1, cy - g.height / 2)).rotate(rot, Image.BICUBIC)
        im.paste(255, (int(x * S - g.width / 2), int(y * S - g.height / 2)), g)
    return np.asarray(im, np.float32) / 255
def gray(n, a): cv2.imwrite(f'{OUT}/{n}.png', (np.clip(a, 0, 1) * 65535).astype(np.uint16))
def rgb(n, a): cv2.imwrite(f'{OUT}/{n}.png', (np.clip(a, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))
def soft(a, s): return cv2.GaussianBlur(a, (0, 0), s)

@tex
def coin():
    """民间花钱：吉祥如意（上下右左读）。字、内外郭都是高度图，磨损过。不仿某一枚真钱。"""
    S = 1600; r, th, x, y = polar(S, .49); K = 'MaShanZheng.ttf'
    g = glyph(S, [('吉', K, .255, .5, .213, 0), ('祥', K, .255, .5, .787, 0), ('如', K, .255, .787, .5, 0), ('意', K, .255, .213, .5, 0)])
    g = soft(g, 4.5); g = sm(g, .10, .50)
    sq = np.maximum(abs(x), abs(y)); hole = sm(sq, .232, .238)
    rim = sm(r, .875, .90); inner = 1 - sm(sq, .270, .285)
    n = fbm(S, 3, 6); n2 = fbm(S, 9, 40, 4)
    h = np.maximum.reduce([g * .92, rim, inner]); h = soft(h, 1.6)
    h = h * (.80 + .35 * n) + .10 * (n2 - .5) + .10 * (n - .5); h = np.where(hole < .5, 0, .25 + .7 * h)
    gray('coin_h', h); gray('coin_mask', hole)

@tex
def mooncake():
    """月饼顶面的高度图：花边一圈、花好月圆四个字、中间一朵花。"""
    S = 1800; r, th, x, y = polar(S, .49); K = 'NotoSerifSC-Black.otf'
    g = glyph(S, [('花', K, .185, .5, .262, 0), ('好', K, .185, .738, .5, 0), ('月', K, .185, .5, .738, 0), ('圆', K, .185, .262, .5, 0)])
    g = sm(soft(g, 3), .2, .75)
    ringl = lambda a, w: np.exp(-((r - a) / w) ** 2)
    pet = .5 + .5 * np.cos(th * 8); fl = sm(.205 + .055 * pet - r, 0, .02) * (.65 + .35 * np.exp(-(np.abs(((th * 8 / (2 * np.pi)) % 1) - .5) / .04) ** 2) * 0) * (1 - .55 * np.exp(-(np.abs(((th * 8 / 2 / np.pi + .5) % 1) - .5) / .045) ** 2) * (r > .06))
    core = sm(.055 - r, 0, .015)
    diag = np.minimum(abs(x - y), abs(x + y)) / math.sqrt(2); sp = np.exp(-(diag / .018) ** 2) * (r > .34) * (r < .74)
    leaf = sum(sm(1 - np.hypot((x - .52 * np.cos(a)) * np.cos(a) + (y - .52 * np.sin(a)) * np.sin(a), (-(x - .52 * np.cos(a)) * np.sin(a) + (y - .52 * np.sin(a)) * np.cos(a)) / .42) / .16, 0, .25) for a in np.deg2rad([45, 135, 225, 315]))
    rope = ringl(.80, .022) * (.7 + .3 * np.cos(th * 72 + r * 90)); b2 = ringl(.875, .03)
    scal = .5 + .5 * np.cos(th * 24); edge = sm(r, .90, .93) * (.55 + .45 * scal)
    h = np.maximum.reduce([g, fl, core, rope, b2 * .9, leaf * .85, edge * .8]); h = soft(h, 2.4)
    gray('mooncake_h', .15 + .8 * h)

@tex
def umbrella():
    """油纸伞面：朱红底，几道金线，伞骨的影子留给几何。"""
    S = 2400; r, th, x, y = polar(S, .495); rng = np.random.default_rng(5)
    n = fbm(S, 2, 5); n2 = fbm(S, 8, 60, 3)
    c = np.stack([.70 + .10 * n, .13 + .07 * n, .055 + .03 * n], -1) * (.86 + .28 * n2)[..., None]
    c = c * (1 - .25 * sm(r, .55, 1))[..., None]
    im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    P = lambda a, q: (S / 2 + S * .495 * q * math.cos(a), S / 2 - S * .495 * q * math.sin(a))
    def blossom(cx, cy, s, rot, al=255):
        for k in range(5):
            a = rot + k * 2 * math.pi / 5; px, py = cx + math.cos(a) * s * .62, cy + math.sin(a) * s * .62
            d.ellipse([px - s * .5, py - s * .5, px + s * .5, py + s * .5], fill=(250, 238, 225, al), outline=(225, 170, 150, al), width=max(1, int(s * .04)))
        d.ellipse([cx - s * .22, cy - s * .22, cx + s * .22, cy + s * .22], fill=(214, 120, 90, al))
        for k in range(10):
            a = rot + k * math.pi / 5 + .2; q = s * .52; d.line([cx, cy, cx + math.cos(a) * q, cy + math.sin(a) * q], fill=(200, 110, 80, al), width=max(1, int(s * .035)))
            d.ellipse([cx + math.cos(a) * q - s * .05, cy + math.sin(a) * q - s * .05, cx + math.cos(a) * q + s * .05, cy + math.sin(a) * q + s * .05], fill=(240, 190, 80, al))
    def branch(a0, q0, L, turn, w):
        pts = []; a = a0; q = q0; hd = a0 + math.pi / 2 + turn; X, Y = P(a, q)
        for i in range(int(L)):
            pts.append((X, Y)); hd += rng.normal(0, .10) + turn * .02; X += math.cos(hd) * 9; Y -= math.sin(hd) * 9
        for i in range(len(pts) - 1): d.line([pts[i], pts[i + 1]], fill=(60, 24, 18, 255), width=max(2, int(w * (1 - i / len(pts) * .8))))
        return pts
    for k in range(0):                                    # 白梅在转动时糊成一团云，不要了
        a0 = k * 2 * math.pi / 5 + .2; B = branch(a0, .74, 62, rng.uniform(-.1, .25), 20)
        for j in (16, 30, 44): 
            X, Y = B[min(j, len(B) - 1)]; hd = rng.uniform(0, 6.28)
            for i in range(14): d.line([X, Y, X + math.cos(hd) * 9, Y + math.sin(hd) * 9], fill=(60, 24, 18, 255), width=max(2, 9 - i // 2)); X += math.cos(hd) * 9; Y += math.sin(hd) * 9; hd += rng.normal(0, .12)
            blossom(X, Y, rng.uniform(34, 52), rng.uniform(0, 6))
        for j in range(4, len(B), 9):
            X, Y = B[j]; blossom(X + rng.normal(0, 26), Y + rng.normal(0, 26), rng.uniform(34, 66), rng.uniform(0, 6))
    im = Image.alpha_composite(im.convert('RGBA'), ov.filter(ImageFilter.GaussianBlur(.8))).convert('RGB'); c = np.asarray(im, np.float32) / 255
    band = lambda a, w: (np.abs(r - a) < w)[..., None]
    c = np.where(band(.970, .030), np.array([.93, .84, .66]) * (.85 + .2 * n[..., None]), c); c = np.where(band(.930, .006), np.array([.12, .04, .03]), c); c = np.where(band(.915, .004) | band(.60, .004) | band(.575, .0025), np.array([.86, .62, .28]), c); c = np.where((np.abs(r - .5875) < .008)[..., None] & ((np.abs(((th * 60 / (2 * np.pi)) % 1) - .5) < .22))[..., None], np.array([.80, .55, .22]), c)
    c = np.where((r < .20)[..., None], np.array([.10, .035, .03]) * (.9 + .2 * n[..., None]), c); c = np.where(band(.215, .004), np.array([.86, .62, .28]), c)
    rgb('umbrella', c * (.9 + .2 * n2[..., None]))

@tex
def toy():
    """拨浪鼓的鼓面：一红一黄两条鱼绕着莲花转（双鱼团圆）。"""
    S = 1800; r, th, x, y = polar(S, .49)
    im = Image.new('RGB', (S, S), (238, 214, 168)); d = ImageDraw.Draw(im); c0 = S / 2; R0 = S * .49
    def fish(sgn, body, dark):
        # 俯看的鱼：圆头、两只眼、鳃线、胸鳍、扇形尾。连尾巴占 150 度左右，两条鱼头尾之间留出空，不然同一种颜色会粘成一团
        q0 = .475; P = lambda t: sgn * math.pi / 2 + .24 + math.radians(118) * (t - .5)
        xy = lambda t, o=0.: ((q0 + o) * math.cos(P(t)), (q0 + o) * math.sin(P(t)))
        px = lambda u, v: (c0 + R0 * u, c0 - R0 * v)
        def wd(t): u = 1 - t; return .150 * (math.sqrt(max(0, 1 - abs(1 - u / .22) ** 2.3)) if u < .22 else 1 - .80 * ((u - .22) / .78) ** 1.3)
        def fan(x, y, a, L, sp, fork, rays):
            e = [(k / 24 - 1) for k in range(49)]; Rk = [L * ((.60 + .40 * abs(k) ** 1.3) if fork else (1 - .30 * abs(k) ** 2)) * (1 - .05 * math.cos(k * 22)) for k in e]
            d.polygon([px(x, y)] + [px(x + r_ * math.cos(a + k * sp), y + r_ * math.sin(a + k * sp)) for k, r_ in zip(e, Rk)], fill=body)
            for k in range(rays): z = -1 + 2 * (k + .5) / rays; r_ = L * .92 * ((.60 + .40 * abs(z) ** 1.3) if fork else (1 - .30 * z * z)); d.line([px(x + r_ * .25 * math.cos(a + z * sp), y + r_ * .25 * math.sin(a + z * sp)), px(x + r_ * math.cos(a + z * sp), y + r_ * math.sin(a + z * sp))], fill=dark, width=5)
        X, Y = xy(.055); fan(X, Y, P(0) - math.pi / 2 - .22, .26, .55, True, 7)
        for o in (-1, 1): X, Y = xy(.74, o * wd(.74) * .86); fan(X, Y, P(.74) - math.pi / 2 + o * .85, .125, .50, False, 4)
        n_ = 160; L_ = [xy(k / n_, wd(k / n_)) for k in range(n_ + 1)] + [xy(k / n_, -wd(k / n_)) for k in range(n_, -1, -1)]; d.polygon([px(*v) for v in L_], fill=body)
        for i in range(9):                                                  # 鳞
            t = .10 + i * .068; w = wd(t) - .036; m = max(1, round(w / .034))
            for j in range(-m, m + 1):
                o = j / m * w; u, v = xy(t, o); s = .030; a = math.degrees(P(t)); d.arc([c0 + R0 * (u - s), c0 - R0 * (v + s), c0 + R0 * (u + s), c0 - R0 * (v - s)], -a - 180, -a, fill=dark, width=5)
        d.line([px(*xy(.775 - .035 * (1 - (k / 10 - 1) ** 2), (k / 10 - 1) * wd(.775) * .95)) for k in range(21)], fill=dark, width=8, joint='curve')
        for j in (-1, 1):
            u, v = xy(.915, .082 * j)
            for s, f in ((.034, (250, 245, 230)), (.020, (20, 18, 22))): d.ellipse([c0 + R0 * (u - s), c0 - R0 * (v + s), c0 + R0 * (u + s), c0 - R0 * (v - s)], fill=f)
    for k in range(16):
        a = k * math.pi / 8; q = .845; s = .085; u, v = q * math.cos(a), q * math.sin(a)
        d.ellipse([c0 + R0 * (u - s), c0 - R0 * (v + s), c0 + R0 * (u + s), c0 - R0 * (v - s)], outline=(30, 92, 84), width=9)
        s = .045; d.ellipse([c0 + R0 * (u - s), c0 - R0 * (v + s), c0 + R0 * (u + s), c0 - R0 * (v - s)], fill=(196, 38, 30))
    fish(1, (206, 38, 28), (120, 14, 12)); fish(-1, (222, 118, 22), (150, 58, 8))
    for k in range(8):
        a = k * math.pi / 4; q = .115; s = .088; u, v = q * math.cos(a), q * math.sin(a)
        d.ellipse([c0 + R0 * (u - s), c0 - R0 * (v + s), c0 + R0 * (u + s), c0 - R0 * (v - s)], fill=(236, 150, 160), outline=(180, 40, 60), width=5)
    s = .08; d.ellipse([c0 - R0 * s, c0 - R0 * s, c0 + R0 * s, c0 + R0 * s], fill=(240, 196, 70), outline=(150, 90, 20), width=5)
    c = np.asarray(im, np.float32) / 255; n = fbm(S, 4, 5); n2 = fbm(S, 6, 70, 3)
    c = c * (.80 + .22 * n + .16 * n2)[..., None]
    c = np.where((r > .945)[..., None], np.array([.62, .07, .05]) * (.8 + .4 * n[..., None]), c)
    wear = sm(n2 * .5 + n * .5, .60, .72)[..., None]; c = c * (1 - .3 * wear) + np.array([.93, .84, .66]) * .3 * wear
    rgb('toy', c)

@tex
def clock():
    """车站大钟的钟面：白底黑刻度，12 小时。"""
    S = 2000; r, th, x, y = polar(S, .49); im = Image.new('L', (S, S), 255); d = ImageDraw.Draw(im); c = S / 2; R0 = S * .49
    for k in range(60):
        a = k * math.pi / 30; big = k % 5 == 0; w = .034 if big else .012; q0 = .72 if big else .85; q1 = .92
        ux, uy = math.sin(a), -math.cos(a); nx, ny = -uy, ux
        P = [(c + R0 * (ux * q + nx * s * w), c + R0 * (uy * q + ny * s * w)) for q, s in ((q0, -1), (q1, -1), (q1, 1), (q0, 1))]
        d.polygon(P, fill=12)
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    cv2.imwrite(f'{OUT}/clock.png', (g * 255).astype(np.uint8))

@tex
def ink():
    """一笔画成的圆：墨色、飞白、起笔和收笔。R 通道 = 墨的浓淡，G = 画到这里的先后（0~1）。圆心半径按 2560×1440 的画布，圆心 (.5, .546)。"""
    W, H = 6144, 3456; k = W / 1920; y, x = np.mgrid[0:H, 0:W].astype(np.float32); x = (x + .5) / k - 960; y = 590 - (y + .5) / k      # 按两倍大小算，最后缩一半：毛丝太细会出规则的虚线
    rng = np.random.default_rng(12); r = np.hypot(x, y); th = np.arctan2(y, x)
    a0 = math.radians(118); s = ((a0 - th) % (2 * np.pi)) / (2 * np.pi)              # 从左上起笔，顺时针
    def n1(u, n, seed, o=4):
        rr = np.random.default_rng(seed); v = 0; amp = 1; t = 0
        for i in range(o):
            g = rr.normal(0, 1, n * 2 ** i + 4); p = u * n * 2 ** i; k = np.floor(p).astype(int); f = p - k; f = f * f * (3 - 2 * f); v = v + amp * (g[k] * (1 - f) + g[k + 1] * f); t += amp; amp *= .5
        return v / t
    mid = 399 + 4 * np.sin(s * 5.2 + .6) - 5 * s                                       # 笔画中线
    wid = 25 + 21 * np.sin(np.pi * np.clip((s - .10) / .72, 0, 1)) + 4 * np.sin(s * 9) ; wid = wid * sm(s, -.004, .018) * (1 - .62 * sm(s, .78, 1.0))
    q = (r - mid) / wid                                                                 # -1~1 横跨笔画
    e = .07 * n1(s, 26, 3, 3) + .013 * n1(s, 300, 4, 3)
    body = sm(1.0 + e - np.abs(q), -.02, .075)
    # 飞白：越到后面越干，毛丝沿笔势走
    u = (np.clip(q, -1.3, 1.3) + 1.3) / 2.6
    def hair(n, seed, sx):                                                             # n：横跨一笔有多少缕
        h = cv2.GaussianBlur(np.random.default_rng(seed).random((n, 200)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=.6); h = (h - h.mean()) / h.std()
        return cv2.remap(h, (s * 199).astype(np.float32), (u * (n - 1)).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    H_ = .80 * hair(64, 5, 16) + .60 * hair(20, 6, 26)
    dry = sm(s, .42, .96) * 1.5 + .12 * n1(s, 9, 8, 3); gap = sm(H_ + (np.abs(q) - .45) * .8, 1.55 - dry * 1.55, 2.0 - dry * 1.35)
    inkd = body * (1 - .94 * gap * sm(s, .30, .55))
    tone = .90 + .06 * n1(s, 14, 7, 3) + .05 * H_ * .3 - .16 * sm(s, .5, 1)
    v = np.clip(inkd * tone, 0, 1)
    # 散落的墨点
    for i in range(46):
        a = rng.uniform(0, 1) ** .8; t = a0 - a * 2 * np.pi; q0 = 400 + rng.normal(0, 1) * 95; sz = abs(rng.normal(0, 3.2)) + .8; cx, cy = q0 * np.cos(t), q0 * np.sin(t)
        X0, Y0 = int((cx + 960) * k), int((590 - cy) * k); m = int(sz * k * 2 + 6)
        if m < X0 < W - m and m < Y0 < H - m:
            yy, xx = np.mgrid[-m:m, -m:m]; v[Y0 - m:Y0 + m, X0 - m:X0 + m] = np.maximum(v[Y0 - m:Y0 + m, X0 - m:X0 + m], .9 * sm(sz * k - np.hypot(xx, yy), -1.5, 1.5))
    bleed = cv2.GaussianBlur(v, (0, 0), 10) * .10
    v = cv2.resize(np.clip(np.maximum(v, bleed), 0, 1), (W // 2, H // 2), interpolation=cv2.INTER_AREA); s = s[::2, ::2]
    cv2.imwrite(f'{OUT}/ink.png', (np.stack([np.zeros_like(v), s, v], -1) * 65535).astype(np.uint16))

@tex
def orange():
    """橘子横切面：瓣、汁胞、白络、皮。"""
    S = 2000; r, th, x, y = polar(S, .49); rng = np.random.default_rng(6); K = 11
    ed = np.sort((np.arange(K) + rng.uniform(-.13, .13, K)) * 2 * np.pi / K); t = (th + np.pi)
    d = np.min([np.abs((t - e + np.pi) % (2 * np.pi) - np.pi) for e in ed], 0) * r                    # 到最近隔膜的距离
    seg = np.searchsorted(ed, t.ravel()).reshape(t.shape) % K
    lim = .855 + .010 * np.cos(th * 7 + 1); inn = .085 + .02 * np.cos(th * 5)
    flesh = sm(d, .010, .022) * sm(lim - r, 0, .02) * sm(r - inn, 0, .03); cor = sm(np.minimum(d, .11), 0, .11)
    # 汁胞：沿半径拉长的小水滴
    vs = np.zeros_like(r); hl = np.zeros_like(r)
    for g in range(2):
        nr, nt = (11, 150) if g == 0 else (15, 190); u = r * nr + rng.random() * 3; w = t / (2 * np.pi) * nt
        best = np.full_like(r, 9); iu, iw = np.floor(u), np.floor(w); jr = np.random.default_rng(g + 3).random((64, 256, 2))
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                ci, cj = (iu + a).astype(int) % 64, (iw + b).astype(int) % nt; p = jr[ci, cj]
                dd = np.hypot((u - iu - a - p[..., 0]) * .55, (w - iw - b - p[..., 1]) * (.35 + r * .9)); best = np.minimum(best, dd)
        vs += np.clip(best, 0, 1) / 2
    n = fbm(S, 5, 6)
    col = np.array([1.0, .46, .045]) * (1.06 - .75 * vs)[..., None] + np.array([.0, .14, .02]) * (n[..., None] - .3)
    tone = np.random.default_rng(9).uniform(.86, 1.08, K)[seg]; col *= tone[..., None]
    pith = np.array([1.0, .83, .50]); c = pith * (1 - flesh[..., None]) + col * flesh[..., None]
    peel = sm(r, .925, .945); c = c * (1 - peel[..., None]) + np.array([.98, .40, .02]) * peel[..., None]
    rgb('orange', c); gray('orange_h', flesh * (1.0 - vs * .7) * (.4 + .6 * cor) + peel * .3)

@tex
def fu():
    """斗方“福”字：菱形红纸，金边，字是正的。"""
    S = 900; y, x = np.mgrid[0:S, 0:S].astype(np.float32); d = (np.abs(x / S - .5) + np.abs(y / S - .5)) * 2; g = sm(soft(glyph(S, [('福', 'MaShanZheng.ttf', .60, .5, .49, 0)]), 2), .2, .6)[..., None]; n = fbm(S, 8, 6)[..., None]
    c = np.array([.80, .055, .035]) * (.88 + .24 * n); ln = (np.exp(-((d - .88) / .012) ** 2) + .8 * np.exp(-((d - .83) / .005) ** 2))[..., None]; gold = np.array([.98, .74, .30]) * (.85 + .3 * n); c = c * (1 - np.clip(ln + g, 0, 1)) + gold * np.clip(ln + g, 0, 1); rgb('fu', c)

@tex
def dui():
    """春联：上联贴右边（天增岁月人增寿），下联贴左边（春满乾坤福满门）。"""
    W_, H_ = 200, 1588
    for nm, t in (('dui_r', '天增岁月人增寿'), ('dui_l', '春满乾坤福满门')):
        im = Image.new('L', (W_, H_), 0); d = ImageDraw.Draw(im); f = font('MaShanZheng.ttf', 196)
        for i, c in enumerate(t): d.text((W_ / 2, 120 + i * (H_ - 240) / 6), c, font=f, fill=255, anchor='mm')
        g = sm(soft(np.asarray(im, np.float32) / 255, 1.5), .1, .5)[..., None]; c = np.array([.74, .045, .030]) * (1 - g) + np.array([.98, .76, .34]) * g; rgb(nm, c)

if __name__ == '__main__':
    for n in (sys.argv[1:] or T): T[n](); print(n, flush=True)
