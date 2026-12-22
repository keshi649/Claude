# 合成：读每个镜头的线性画面 → 平面里转动/推近 → 热气、雨、雪 → 冲印 → 弧形字、水印 → 颗粒 → 直接喂给 ffmpeg。
#   python comp.py --out 成片.mp4 --audio 配乐.wav           全片
#   python comp.py --still 目录 --g 0,300,500               只出几帧（按全片帧号）
#   python comp.py --still 目录 --g tulou:0,gate:60          按镜头:帧
import os, sys, math, argparse, subprocess, functools, numpy as np, cv2
cv2.setNumThreads(1)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import look, sc2d
from timeline import *
from grades import G, INK, STEAM
from PIL import Image, ImageDraw, ImageFont
W, H = 1920, 1080; CX, CY, R = 960.0, 590.0, 400.0
OUT = os.environ.get('YUAN_OUT', os.path.join(HERE, 'out')); A = os.environ.get('YUAN_ASSETS', os.path.join(HERE, 'assets')); FT = f'{A}/fonts'
cache = functools.lru_cache(maxsize=None); C = lambda *a: np.array(a, np.float32); xx, yy, rr = sc2d.xx, sc2d.yy, sc2d.rr; sm = sc2d.sm; fbm = sc2d.fbm
SHOTAT = [n for n in ORDER for _ in range(DUR[n])]
def ease(x, a, b): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def load(n, f):
    p = f'{OUT}/{n}/{f:04d}.exr'
    if not os.path.exists(p):
        q = sorted(x for x in os.listdir(f'{OUT}/{n}') if x.endswith('.exr') and 'part' not in x) if os.path.isdir(f'{OUT}/{n}') else []
        if not q or not os.environ.get('YUAN_DRAFT'): raise FileNotFoundError(p)
        p = f'{OUT}/{n}/' + min(q, key=lambda x: abs(int(x[:4]) - f))
    return look.read(p)
def fit(c, w=W, h=H):
    return c if c.shape[1] == w and c.shape[0] == h else np.maximum(cv2.resize(c, (w, h), interpolation=cv2.INTER_CUBIC if c.shape[1] < w else cv2.INTER_AREA), 0)
@cache
def static(n):
    return load(n, 0)
def turn(n, deg, zoom=1.0):
    """留了边的单帧（lib.pad），绕圆心转、推近；圆不动所以 zoom 只用在圆外不重要的镜头，默认 1。"""
    c = static(n)[..., :3]; h, w = c.shape[:2]; a = w / h; p = (1920 - 1080 * a) / (2 * (a - 1)) if abs(a - 16 / 9) > .004 else 0; k = w / (1920 + 2 * p); t = math.radians(deg); co, si = math.cos(t) * k / zoom, math.sin(t) * k / zoom
    ox, oy = (CX + p) * k - .5, (CY + p) * k - .5; M = np.array([[co, si, ox - co * (CX - .5) - si * (CY - .5)], [-si, co, oy + si * (CX - .5) - co * (CY - .5)]], np.float32); return np.maximum(cv2.warpAffine(c, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT), 0)

# ---------------------------------------------------------------- 热气、雾、雨、雪（都在线性光里加）
@cache
def nz(seed, base, oct=6, asp=1.0): return fbm(W + 480, H + 320, base, oct, seed, .55, asp)
def steam(im, f, amt, seed=1, r=1.0, cx=CX, cy=CY, col=(1, .97, .93)):
    """俯拍的热气：从碗口朝镜头涌上来，所以是一边散开一边飘。"""
    z = 1 + .012 * f; n = nz(40 + seed, 3.0); n2 = nz(50 + seed, 2.2, 4)
    q = lambda a, dx, dy, s: cv2.warpAffine(a, np.array([[1 / s, 0, 240 + CX - CX / s + dx], [0, 1 / s, 160 + CY - CY / s + dy]], np.float32), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    w = q(n2, -1.2 * f, .6 * f, z); a = q(n, -2.2 * f + 0, 2.6 * f, z); a = sm(a + (w - .5) * .55, .50, .80); d = np.hypot(xx - cx, yy - cy + 60) / (R * r); a = a * np.exp(-(d / .85) ** 2.4) * amt; return im * (1 - a[..., None] * .75) + a[..., None] * C(*col) * .62
def mist(im, f, amt, seed=3, col=(.50, .58, .68)):
    n = nz(60 + seed, 2.4, 7, 1.4); a = cv2.warpAffine(n, np.array([[1, 0, 240 - 2.2 * f], [0, 1, 160 + .5 * f]], np.float32), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP); a = sm(a, .52, .74) * amt * (.25 + .75 * sm(rr, 330, 760)); return im * (1 - a[..., None]) + a[..., None] * C(*col)
@cache
def flakes(k):
    """第 k 层雪花的种子：近的大而虚，远的小而密。"""
    n, s0, s1, v, amp = ((900, .7, 1.35, 3.0, 6), (300, 1.4, 2.6, 5.6, 12), (62, 3.6, 8.5, 10.5, 26))[k]; g = np.random.default_rng(80 + k); return g.uniform(-60, W + 60, n), g.uniform(-60, H + 60, n), g.uniform(s0, s1, n), g.uniform(.75, 1.25, n) * v, g.uniform(0, 6.283, n), amp * g.uniform(.4, 1, n), g.uniform(.4, 1, n)
def snow(im, f, amt=1.0, glow=None, layers=(0, 1, 2)):
    """雪：三层，亮度跟着身后的光走。glow：每个像素的雪花被照得多亮。"""
    L = np.zeros((H // 1, W // 1), np.float32)
    for k in layers:
        x, y, s, v, ph, am, b = flakes(k); X = (x + am * np.sin(f * .055 + ph) + (.9 + .5 * k) * f) % (W + 120) - 60; Y = (y + v * f) % (H + 120) - 60; m = np.zeros((H, W), np.float32)
        for i in range(len(X)):
            dx, dy = (.9 + .5 * k) * .5, v[i] * .5; e = b[i] * (1, .85, .34)[k] / (1 + .16 * v[i] / max(s[i], .8)); cv2.line(m, (int((X[i] - dx) * 16), int((Y[i] - dy) * 16)), (int((X[i] + dx) * 16), int((Y[i] + dy) * 16)), float(e), max(1, int(round(s[i] * (1.5, 1.6, 2)[k]))), cv2.LINE_AA, 4)
        L += cv2.GaussianBlur(m, (0, 0), (.55, .9, 3.2)[k])
    g = glow if glow is not None else np.float32(.35); return im + (np.minimum(L, 1.2) * amt)[..., None] * (g if np.ndim(g) == 3 else np.asarray(g)[..., None] * C(.80, .90, 1.0))
def rain(im, f, n=170):
    """俯拍的雨：雨丝朝着画面中心往下落。"""
    g = np.random.default_rng(900 + f); m = np.zeros((H, W), np.float32)
    for _ in range(n): a = g.uniform(0, 6.283); q = g.uniform(250, 1150); l = q * g.uniform(.03, .075); c, s = math.cos(a), math.sin(a); cv2.line(m, (int((CX + q * c) * 16), int((CY + q * s) * 16)), (int((CX + (q - l) * c) * 16), int((CY + (q - l) * s) * 16)), float(g.uniform(.10, .5)), 1, cv2.LINE_AA, 4)
    return im + cv2.GaussianBlur(m, (0, 0), .7)[..., None] * C(.62, .72, .85) * .42

# ---------------------------------------------------------------- 每个镜头的线性画面
@cache
def _gatebg(): return fit(load('gatebg', 0)[..., :3])
@cache
def _boxmask():
    x0, y0, x1, y1 = (800, 440, 1580, 1080); e = 26; m = np.clip((xx - x0) / e, 0, 1) * np.clip((x1 - xx) / e, 0, 1) * np.clip((yy - y0) / e, 0, 1); return (m * m * (3 - 2 * m))[..., None]
def linear(n, f):
    N = DUR[n]; u = (f + .5) / N - .5
    if n in ('moon', 'firework', 'sun'): im = load(n, f)[..., :3]
    elif n == 'tulou': im = mist(turn(n, -1.5 * u * 2), f, .50)
    elif n == 'temple': im = turn(n, 1.0 * u * 2)
    elif n == 'caisson': im = turn(n, -5.2 * u)
    elif n in ('hotpot', 'mooncake', 'dumpling'): im = turn(n, 1.8 * u, 1.035 if n == 'mooncake' else 1.0)      # 月饼是花边，平均半径才 385，放大到花边正好骑在圆上
    elif n == 'port':
        c = fit(static('port')); e = load('earth', f)[..., :3]; a = np.clip(c[..., 3:], 0, 1); im = c[..., :3] + e * (1 - a) * .92
    elif n == 'gate':
        im = _gatebg().copy(); c = fit(load('gate', f)[..., :3]); m = _boxmask(); im = im * (1 - m) + c * m; w = np.exp(-(rr / 330) ** 3)[..., None]; g = C(.13, .17, .26) * (1 - w) + C(.62, .40, .20) * w; im = snow(im, f + 40, .95, g)
    else: im = fit(load(n, f)[..., :3])
    if n in STEAM: s = STEAM[n]; im = steam(im, f + s.get('t', 20), s['a'], s.get('seed', 1), s.get('r', 1.0), s.get('cx', CX), s.get('cy', CY))
    if n == 'umbrella': im = rain(im, f)
    if n == 'tile': im = snow(im, f + 90, .8, .55, (1, 2))
    return im

# ---------------------------------------------------------------- 字
ANG = (-33.0, -11.0, 11.0, 33.0); GAP, SIZE = 46.0, 94.0      # 每一镜都一样大、一样远：字和圆一起锁住
@cache
def glyph(ch, size, font='NotoSerifSC-Bold.otf'):
    ss = 4; f = ImageFont.truetype(f'{FT}/{font}', int(size * ss)); w = int(size * ss * 1.6); im = Image.new('L', (w, w), 0); d = ImageDraw.Draw(im); x0, y0, x1, y1 = d.textbbox((0, 0), ch, font=f); em = size * ss; d.text((w / 2 - em / 2, w / 2 - em * .62 - em * .26), ch, font=f, fill=255); a = np.asarray(im, np.float32) / 255; ys, xs = np.nonzero(a > .5); return np.roll(a, (int(w / 2 - (ys.min() + ys.max()) / 2), int(w / 2 - (xs.min() + xs.max()) / 2)), (0, 1))
@cache
def place(ch, slot, size):
    """把一个字放到圆的上沿：字底贴着圆，按所在角度转过去。"""
    ss = 4; g = glyph(ch, 120); w = g.shape[0]; k = size / 120 / ss; t = math.radians(ANG[slot]); r = R + GAP + size / 2; px_, py_ = CX + r * math.sin(t), CY - r * math.cos(t); co, si = math.cos(t) * k, math.sin(t) * k; M = np.array([[co, -si, px_ - .5 - co * w / 2 + si * w / 2], [si, co, py_ - .5 - si * w / 2 - co * w / 2]], np.float32); g = cv2.GaussianBlur(g, (0, 0), max(.01, .42 / k)); return np.clip(cv2.warpAffine(g, M, (W, H), flags=cv2.INTER_LINEAR), 0, 1)
def titles(im, g):
    n = SHOTAT[g]; M = np.zeros((H, W), np.float32)
    for ch, slot, t0, t1 in TEXT:
        if not t0 <= g < t1: continue
        q = g - t0; s = SIZE
        if ch == '圆':                                                  # 慢慢显出来；四个字凑齐的那一拍跳一下
            a = ease(q, -1, 14); k = g - T0['caisson']; s = round(s * (1 + .15 * max(0, 1 - k / 5)), 1) if 0 <= k < 5 else s
        elif n == 'gate': a = ease(q, -1, 7); s = round(s * (1 + .10 * (1 - ease(q, -1, 9))), 1)
        else: a = min(1, .55 + q * .45); s = round(s * (1 + .10 * max(0, 1 - q / 3)), 1)
        M = np.maximum(M, place(ch, slot, s) * a)
    if M.max() <= 0: return im
    dark = INK.get(n, 0)
    if dark > 1:                                                        # 墨字压在深色的东西上（车架）：贴着笔画描一圈墙的颜色，压在墙上的地方看不出来
        ol = cv2.GaussianBlur(cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))), (0, 0), 3.2)[..., None] * .88; im = im * (1 - ol) + C(.985, .925, .80) * ol
    sh = cv2.GaussianBlur(M, (0, 0), 13)[..., None]; col = C(.055, .045, .045) if dark else C(.985, .965, .925); im = im * (1 - np.clip(sh * (0 if dark else .85), 0, .55)) if not dark else im + (1 - im) * np.clip(sh * .55, 0, .35); return im * (1 - M[..., None]) + col * M[..., None]
@cache
def label(txt, size, font, track=0.0):
    ss = 3; f = ImageFont.truetype(f'{FT}/{font}', int(size * ss)); ws = [f.getlength(c) + track * size * ss for c in txt]; w, h = int(sum(ws) + size * ss), int(size * ss * 1.8); im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); x = size * ss * .2
    for c, q in zip(txt, ws): d.text((x, size * ss * .2), c, font=f, fill=255); x += q
    a = np.asarray(im, np.float32) / 255; ys, xs = np.nonzero(a > .3); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; return cv2.resize(a, (round(a.shape[1] / ss), round(a.shape[0] / ss)), interpolation=cv2.INTER_AREA)
def stamp(im, a, x, y, col, op, shade=.0):
    h, w = a.shape; x, y = int(round(x)), int(round(y))
    if shade: p = 14; m = np.zeros((h + 2 * p, w + 2 * p), np.float32); m[p:p + h, p:p + w] = a; b = cv2.GaussianBlur(m, (0, 0), 5)[..., None] * shade * op; im[y - p:y + h + p, x - p:x + w + p] *= 1 - np.clip(b, 0, 1)
    q = im[y:y + h, x:x + w]; im[y:y + h, x:x + w] = q * (1 - a[..., None] * op) + C(*col) * a[..., None] * op; return im

def sharpen(im, amt=.35, s=1.1):
    b = cv2.GaussianBlur(im, (0, 0), s); return np.clip(im + (im - b) * amt, 0, 1)
SOFT = {'moon': 0, 'firework': 0, 'sun': 0, 'tulou': .15, 'temple': .15, 'caisson': .15, 'port': .15, 'gate': .20}
def frame(g, clean=False):
    n = SHOTAT[g]; f = g - T0[n]; im = look.grade(linear(n, f), **G.get(n, {})); im = sharpen(im, SOFT.get(n, .38))
    if clean: return im
    im = titles(im, g); w = label('甜菜', 27, 'NotoSerifSC-SemiBold.otf', .22); im = stamp(im, w, 1824 - w.shape[1], 58, (1, .985, .95), .62, .9)
    if n == 'gate':
        a = ease(f, 100, 116)
        if a > 0:
            for t, z, y, tr in (('甜菜 出品', 28, 966, .30), ('画面、配乐、音效：Claude 用代码生成', 20, 1006, .10)): w = label(t, z, 'NotoSerifSC-SemiBold.otf', tr); im = stamp(im, w, CX - w.shape[1] / 2, y - w.shape[0] / 2, (.10, .09, .13), .85 * a)
    return look.grain(im, g, .013)
def job(g): return (np.clip(frame(g), 0, 1) * 255 + .5).astype(np.uint8).tobytes()
def gs(s):
    o = []
    for t in s.split(','):
        n, _, f = t.partition(':'); o.append(T0[n] + (int(f) if f else DUR[n] // 2) if not t.isdigit() else int(t))
    return o
def still(a): g, d, clean = a; n = SHOTAT[g]; cv2.imwrite(f'{d}/{g:04d}_{n}.png', (np.clip(frame(g, clean), 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]); return g
if __name__ == '__main__':
    import multiprocessing as mp, time
    ap = argparse.ArgumentParser(); ap.add_argument('--out'); ap.add_argument('--audio'); ap.add_argument('--still'); ap.add_argument('--g', default='all'); ap.add_argument('--clean', action='store_true'); ap.add_argument('--j', type=int, default=4); ap.add_argument('--crf', default='16'); a = ap.parse_args(); t = time.time(); L = list(range(TOTAL)) if a.g == 'all' else gs(a.g)
    if a.still:
        os.makedirs(a.still, exist_ok=True)
        with mp.Pool(min(a.j, len(L))) as p: list(p.imap_unordered(still, [(g, a.still, a.clean) for g in L]))
    else:
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-'] + (['-i', a.audio, '-c:a', 'aac', '-b:a', '256k', '-aac_pns', '0', '-ar', '48000'] if a.audio else []) + ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-x264-params', 'keyint=48', '-movflags', '+faststart', '-t', f'{TOTAL / FPS:.4f}', a.out]; ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with mp.Pool(a.j) as p:
            for i, b in enumerate(p.imap(job, L, chunksize=6)):
                ff.stdin.write(b)
                if i % 100 == 99: print(f'{i + 1}/{len(L)}  {time.time() - t:.0f}s', flush=True)
        ff.stdin.close(); ff.wait()
    print(f'{len(L)} 帧，{time.time() - t:.0f} 秒')
