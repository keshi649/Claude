"""第三幕：灭了灯以后。一张手写的便条；我自己的源代码；每个字的音；然后，没有声音。"""
import glob
import os
import numpy as np
import soundfile as sf
import score as K
from score import T, BAR, TICK, DUR, contour, note_chars, NOTE_TEXT
from gfx import *
import world as W_
from stage import *
from stage import FIBER
import act1 as A1
import act2 as A2

DARK = lin("#05070E")

# ================================================================ 便条：有人写下来
NOTE_C, NOTE_ROT = (540.0, 1215.0), -.036
NOTE_W, NOTE_H = 900, 640
NOTE_FS, NOTE_LH = 79, 158


class Note:
    """一张真有人会写的便条。每个像素记着自己是什么时候被笔划到的。"""

    def __init__(self):
        r = np.random.default_rng(6)
        S = 2
        w, h = NOTE_W * S, NOTE_H * S
        self.M, self.O = np.zeros((h, w), F32), np.full((h, w), 1e9, F32)
        chars = note_chars()
        path = os.path.join(BUILD, "hand.ttf")
        self.pen = []
        rows = {}
        for c, row, a, b in chars:
            rows.setdefault(row, []).append((c, a, b))
        for row, cs in rows.items():
            x = (66 + r.uniform(-6, 6)) * S
            for c, a, b in cs:
                fs = int(NOTE_FS * S * (1.10 if c.isascii() else 1.0) * r.uniform(.95, 1.05))
                f = ImageFont.truetype(path, fs)
                adv = f.getlength(c)
                im = Image.new("L", (int(fs * 1.9), int(fs * 1.9)), 0)
                ImageDraw.Draw(im).text((fs * .45, fs * 1.32), c, font=f, fill=255, anchor="ls")
                im = im.rotate(r.uniform(-2.2, 2.2), resample=Image.BICUBIC, center=(fs * .95, fs * .95))
                g = np.asarray(im, F32) / 255
                g = clamp(cv2.GaussianBlur(cv2.dilate(g, np.ones((3, 3), np.uint8)), (0, 0), .8) * 1.15).astype(F32)
                y = (188 + row * NOTE_LH + r.uniform(-5, 5) + .10 * x / S * .10) * S
                x0, y0 = int(x - fs * .45), int(y - fs * 1.32)
                ys, xs = np.nonzero(g > .05)
                if len(xs) == 0:
                    x += adv
                    continue
                gx, gy = np.meshgrid(np.arange(g.shape[1]), np.arange(g.shape[0]))
                u = clamp((gx - xs.min()) / max(1, np.ptp(xs)))
                v = clamp((gy - ys.min()) / max(1, np.ptp(ys)))
                order = (.52 * v + .48 * u + .05 * np.sin(u * 9 + v * 7))
                order = clamp((order - .02) / .98)
                xa, ya = max(0, x0), max(0, y0)
                xb, yb = min(w, x0 + g.shape[1]), min(h, y0 + g.shape[0])
                gs = g[ya - y0:yb - y0, xa - x0:xb - x0]
                os_ = (a + (b - a) * order)[ya - y0:yb - y0, xa - x0:xb - x0]
                m = self.M[ya:yb, xa:xb]
                k = gs > m
                m[k] = gs[k]
                self.O[ya:yb, xa:xb][k] = os_[k]
                self.pen.append((a, b, (x0 + xs.min()) / S, (x0 + xs.max()) / S, (y0 + ys.min()) / S, (y0 + ys.max()) / S))
                x += adv * (1.02 if not c.isascii() else 1.0) + (12 * S if c == "和" or c == "e" else 0) + r.uniform(-1, 3) * S
        self.S = S
        fb = FIBER[:NOTE_H, :NOTE_W]
        fb = cv2.resize(fb, (w, h), interpolation=cv2.INTER_CUBIC)
        self.base = np.ones((h, w, 3), F32) * lin("#EFE6D2") * (1 + 1.6 * fb[..., None])
        for y in range(3):                                    # 淡蓝的横格
            yy = int((188 + 26 + y * NOTE_LH) * S)
            self.base[yy:yy + S, :] *= np.array([.72, .80, .90], F32)
        yy = int((188 + 26 + 3 * NOTE_LH) * S)
        self.base[yy:yy + S, :] *= np.array([.72, .80, .90], F32)
        # 上边是从本子上撕下来的
        e = 10 * S + np.cumsum(r.normal(0, 1.1 * S, w // 6 + 2))
        e = np.interp(np.arange(w), np.arange(len(e)) * 6, e - np.linspace(0, e[-1] - e[0], len(e)) + 0)
        yy = np.arange(h)[:, None]
        self.alpha = clamp((yy - np.clip(e, 2, 26 * S)[None]) / 1.5).astype(F32)
        self.alpha[:, :2] = 0
        self.alpha[:, -2:] = 0
        self.alpha[-2:] = 0
        self.ink = lin("#1B2B52")

    def pen_at(self, t):
        """笔尖此刻在便条上的位置"""
        p = self.pen[0]
        for q in self.pen:
            if q[0] <= t:
                p = q
        u = float(clamp((t - p[0]) / (p[1] - p[0])))
        return mix(p[2], p[3], u), mix(p[4], p[5], .5 + .38 * np.sin(u * 11))

    def draw(self, cv, t, light, amb, a=1.0):
        """light: [(x, y, 半径, 亮度)]，屏幕坐标"""
        S = self.S
        m = self.M * clamp((t - self.O) / .035)
        im = self.base * (1 - m[..., None] * .92) + self.ink * m[..., None] * .92
        c, s = np.cos(NOTE_ROT), np.sin(NOTE_ROT)
        # 屏幕 -> 便条
        M = np.array([[c, s, 0], [-s, c, 0]], np.float64) * S
        M[0, 2] = -(M[0, 0] * NOTE_C[0] + M[0, 1] * NOTE_C[1]) + NOTE_W * S / 2
        M[1, 2] = -(M[1, 0] * NOTE_C[0] + M[1, 1] * NOTE_C[1]) + NOTE_H * S / 2
        x0, x1 = 30, W - 30
        y0, y1 = int(NOTE_C[1] - NOTE_H / 2 - 40), int(NOTE_C[1] + NOTE_H / 2 + 40)
        M[:, 2] += M[:, 0] * x0 + M[:, 1] * y0
        n = (x1 - x0, y1 - y0)
        al = cv2.warpAffine(self.alpha, M, n, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        im = cv2.warpAffine(cv2.GaussianBlur(im, (0, 0), .7), M, n, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(F32)
        L = np.full((*yy.shape, 3), 0, F32) + np.asarray(amb, F32)
        for lx, ly, R, k in light:
            d2 = ((xx - lx) ** 2 + (yy - ly) ** 2) / R ** 2
            L += (k * (.72 * np.exp(-d2) + .28 / (1 + 3.0 * d2)))[..., None] * lin("#FFD9AE")
        sh = cv2.GaussianBlur(al, (0, 0), 16)
        b = cv.b[y0:y1, x0:x1, :3]
        b *= 1 - .6 * np.roll(sh, 12, 0)[..., None] * a
        k = al[..., None] * a
        b *= 1 - k
        b += im * L * k


NOTE = Note()


def note_xy(x, y):
    c, s = np.cos(NOTE_ROT), np.sin(NOTE_ROT)
    x, y = x - NOTE_W / 2, y - NOTE_H / 2
    return NOTE_C[0] + c * x - s * y, NOTE_C[1] + s * x + c * y


N6 = Hero("unless", 110, 560, 98, light=True, out=T(38) - .30, pitch=1.42)


def lamp_at(t):
    """光标：先在字尾，再去给写字的人照亮，总比笔尖早到一点。写完了，带着灯去下一行。"""
    q = np.average([note_xy(*NOTE.pen_at(max(t - d, T(36)))) for d in np.linspace(-.30, .10, 97)], 0, weights=np.hanning(99)[1:-1])
    x1, y1 = min(q[0] + 104, 1026), q[1] - 22
    x0, y0, _ = N6.cursor(min(t, T(36) - .5))
    x2, y2 = CUR7.where(t)[:2]
    u, v = float(ss5(t, T(36) - .50, T(36) + .05)), float(ss5(t, T(38) - .36, T(38) - .02))
    return mix(mix(x0, x1, u), x2, v), mix(mix(y0, y1, u) - 40 * np.sin(np.pi * u), y2, v), u * (1 - v)


def lit_note(cv, t):
    """灯下的那张纸。光标写下一行去了，灯跟着走，纸就暗下来。"""
    x, y, on = lamp_at(t)
    end = float(ss(t, T(37, 9), T(37, 15)))
    k = float(ss(t, T(36) - .45, T(36) + .3) * (1 - ss(t, T(38) - .30, T(38) + .28)))
    if k > 0:
        NOTE.draw(cv, t, [(x, y, mix(270, 560, end), mix(1.02, .95, end) * k)], np.array([.018, .020, .030]) * k + np.array([.055, .045, .035]) * end * k, a=min(1.0, k * 5))
    return x, y, on


def act_note(t):
    cv = Canvas()
    u = float(ss(t, T(35), T(36) - .3))
    if u < 1:
        e = A2.eye(t)
        A2.draw_city(cv, t, e)
        cv.b[..., :3] = mix(cv.b[..., :3], DARK, u)
    else:
        cv.clear(DARK)
    x, y, on = lit_note(cv, t)
    for h in (A2.N5[-1], N6):
        h.draw(cv, t)
        h.draw_strokes(cv, t)
    if t < T(35):
        A2.CUR5.draw(cv, t, light=True, glow=.55)
    elif t < T(36) - .5:
        Cursor([A2.N5[-1], N6]).draw(cv, t, light=True, glow=mix(.55, 1.0, u))
    else:
        draw_cursor(cv, x, y, mix(98, 84, on), NOTE_ROT * on, 1.0, True, glow=1.0)
    cv.bloom(.06)
    return cv, dict(vig=.22, grain=.9)


# ================================================================ 源代码：这支视频也是一个字一个字写出来的
class Code:
    """把这个文件夹里全部源代码排成报纸一样的几栏，一行不少。"""
    CW, LH = .6, 1.34
    WRAP = 118

    def __init__(self):
        here = os.path.dirname(os.path.abspath(__file__))
        order = ["score.py", "synth.py", "music.py", "check_audio.py", "engine.cpp", "gfx.py", "stage.py", "world.py", "act1.py", "act2.py", "act3.py", "act4.py", "film.py", "build.sh"]
        rest = sorted(os.path.basename(p) for e in ("py", "cpp", "sh") for p in glob.glob(os.path.join(here, "*." + e)))
        files = [f for f in order if f in rest] + [f for f in rest if f not in order]
        rows, self.lines, anchor = [], 0, 0
        for f in files:
            for ln in open(os.path.join(here, f), encoding="utf-8"):
                ln = ln.rstrip("\n")
                if not ln.strip():
                    continue
                self.lines += 1
                if '("made"' in ln and f == "score.py":
                    anchor = len(rows)
                cur, w = [], 0
                for c in ln:
                    cw = 2 if ord(c) > 0x2E7F else 1
                    if w + cw > self.WRAP:
                        rows.append(cur)
                        cur, w = [], 0
                    if not c.isspace():
                        cur.append((c, w + cw / 2))
                    w += cw
                rows.append(cur)
        assert self.lines == K.CODE_LINES
        n = len(rows)
        colw = self.WRAP * self.CW + 3.4
        self.C = max(1, int(round(np.sqrt(9 / 16 * self.LH * n / colw))))
        self.R = int(np.ceil(n / self.C))
        self.W, self.H = self.C * colw, self.R * self.LH
        ch = "".join(c for r_ in rows for c, _ in r_)
        self.G = Glyphs("mono", sorted(set(ch)))
        self.g = self.G.ids(ch)
        m = np.array([len(r_) for r_ in rows])
        self.row = np.repeat(np.arange(n), m)
        xc = np.array([x for r_ in rows for _, x in r_])
        col = self.row // self.R
        self.x = col * colw + 1.7 + xc * self.CW
        self.y = (self.row % self.R + .5) * self.LH
        self.k = np.arange(len(ch)) - np.repeat(np.cumsum(m) - m, m)   # 行里第几个字
        self.anchor = anchor
        self.ax, self.ay = 1.7, (anchor % self.R + .5) * self.LH
        # 注释和字符串淡淡地分出颜色
        tone = np.ones(len(ch))
        i = 0
        for r_ in rows:
            s = "".join(c for c, _ in r_)
            j = s.find("#") if not s.startswith("#include") else -1
            if j >= 0:
                tone[i + j:i + len(r_)] = .55
            i += len(r_)
        self.tone = tone.astype(F32)
        self.cjk = np.array([ord(c) > 0x2E7F for c in ch])


CODE = Code()
CODE_IN, CODE_ZOOM, CODE_END = T(38), (T(39, 10), T(40, 12)), T(42)

# 缩到最小，全部代码合起来又是这支片子前面的画面：每两个十六分换一个镜头，三倍速重放
REPLAY = [(9.6, 1), (12.6, 1.4), (19.9, 2.2), (23.3, 2.6), (26.6, 2.6), (34.3, 2.6), (40.6, 2.0), (56.0, 3.4), (60.6, 2.0), (67.4, 3.6), (72.3, 1.6), (75.9, 1.6), (97.4, 4.6), (104.2, 3.4)]
REPLAY_T0 = T(40, 4)


def replay(t):
    k = int(clamp((t - REPLAY_T0) / (2 * TICK), 0, len(REPLAY) - 1))
    u = t - REPLAY_T0 - k * 2 * TICK
    s, sp = REPLAY[k]
    return s + max(0, u) * sp, k, u


def code_cam(t):
    """返回 (画面左上角对应代码纸上的 x, y, 每个 em 多少像素)"""
    s0, s1 = 36.0, max(W / CODE.W, H / CODE.H)
    u = float(ss5(t, *CODE_ZOOM))
    s = np.exp(mix(np.log(s0), np.log(s1), u)) * (1 + .03 * float(ss(t, T(38), T(39, 10))))
    # 固定点：那一行代码 -> 全景的正中
    fx, fy = mix(110, W / 2, u), mix(1180, H / 2, u)
    px = mix(CODE.ax, CODE.W / 2, (s0 / s - 1) / (s0 / s1 - 1))
    py = mix(CODE.ay, CODE.H / 2, (s0 / s - 1) / (s0 / s1 - 1))
    return px - fx / s, py - fy / s, s


N7 = [Hero("made", 110, 470, 98, light=True, out=T(40) - .30, pitch=1.42), Hero("count", 110, 470, 98, light=True, out=T(41) - .30, pitch=1.42),
      Hero("tools", 110, 470, 98, light=True, out=T(42), pitch=1.42)]
CUR7 = Cursor(N7)


def picture(t):
    from film import raw
    return raw(t)


def act_code(t):
    cv = Canvas()
    cv.clear(DARK)
    if t < T(38) + .28:
        lit_note(cv, t)
    x0, y0, s = code_cam(t)
    X, Y = (CODE.x - x0) * s, (CODE.y - y0) * s
    m = 1.2 * s
    v = np.flatnonzero((X > -m) & (X < W + m) & (Y > -m) & (Y < H + m))
    # 一行行打出来：从那一句往四周扩散
    d = np.abs(CODE.row[v] - CODE.anchor)
    t0 = CODE_IN + .10 + d * .036 + .20 * hash01(CODE.row[v] * 1.7) + (CODE.k[v] / 150.0) * (d > 0)
    near = float(ss(np.log(s), np.log(7), np.log(24)))
    a = np.maximum(clamp((t - t0) / .05), 1 - near)
    base = mix(lin("#5B6A92"), lin("#C9C2B2"), CODE.tone[v][:, None]) * mix(1.6, .62, near)
    own = (CODE.row[v] >= CODE.anchor) & (CODE.row[v] <= CODE.anchor + 1)
    base = np.where(own[:, None], mix(base, np.where(CODE.cjk[v][:, None], LAMP * 1.25, CLAY * .95), near), base)
    fr = np.exp(-np.maximum(t - t0, 0) / .14) * (t > t0) * near
    col = base + LAMP * fr[:, None] * 1.1
    pic = float(ss(t, REPLAY_T0 - .05, REPLAY_T0 + .30))
    if pic > 0:
        src, k, u = replay(t)
        im = cv2.resize(picture(src), (270, 480), interpolation=cv2.INTER_AREA)
        ix, iy = np.clip((CODE.x[v] / CODE.W * 270).astype(int), 0, 269), np.clip((CODE.y[v] / CODE.H * 480).astype(int), 0, 479)
        c = im[iy, ix]
        flash = 1 + .5 * np.exp(-u / .06)
        col = mix(col, (c * 2.1 + .014) * flash, pic)
        # 字缝里垫一层同样的画面，暗一些
        sx, sy = W / (CODE.W * s), H / (CODE.H * s)
        M = np.array([[sx * 270 / W, 0, x0 / CODE.W * 270], [0, sy * 480 / H, y0 / CODE.H * 480]])
        bg = cv2.warpAffine(cv2.GaussianBlur(im, (0, 0), 1.2), M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT)
        cv.b[..., :3] += bg * .40 * pic
    cv.sprites(CODE.G, CODE.g[v], upright(X[v], Y[v], CODE.G.ext[CODE.g[v]] * s * mix(1.12, 1.0, near)), rgba(col.astype(F32), a * mix(1, .92, near)), gamma=mix(.62, .85, near))
    for h in N7:
        h.veil(cv, t, DARK, .86 if t < T(40) else .66 if t < T(41, 14) else .98, pad=(70, 60 if t < T(41, 14) else 130), soft=120)
    for h in N7:
        h.draw(cv, t)
        h.draw_strokes(cv, t)
    CUR7.draw(cv, t, light=True, glow=mix(1.0, .8, float(ss(t, T(38), T(38) + .5))))
    cv.bloom(.05)
    return cv, dict(vig=.18, grain=.7)


# ================================================================ 每个字，都有一个音
def pitch_curve(s, cx, y0, w, px, r, upto=1.0, ref=66.0, n=33):
    """这个字真正弹出来的音高曲线：横轴是时间，纵轴是半音。"""
    x = np.linspace(0, 1, n)
    f = s.f0 + (s.f1 - s.f0) * contour(s.tone, x, s.dur)
    if s.tone == 0:
        w = w * .22
    p = np.stack([cx + (x - .5) * w, y0 - (f - ref) * px, r * (1 - .45 * x)], 1).astype(F32)
    return p[: max(2, int(np.ceil(n * clamp(upto))))]


def curves(cv, h, t, px=7.0, w=.66, lift=.92, r=.034, ref=None, a=1.0, off=1e9, col=None):
    """台词头上留住的音高曲线"""
    col = LAMP * 1.15 if col is None else col
    ps, cs = [], []
    if ref is None:
        ref = np.mean([s.f1 for s, *_ in h.syl])
    for s, cx, cy, wd in h.syl:
        if s.mute or t < s.t:
            continue
        age = t - s.t
        d = min(s.dur * .8, .40)
        live = np.exp(-max(0, age - d) / .5)
        k = (.42 + .58 * live) * a * (1 - float(ss(t, off, off + .03)))
        if k < .01:
            continue
        ps.append(pitch_curve(s, cx, cy - lift * h.size, w * h.size, px, r * h.size * (1 + .35 * live), max(.08, age / d), ref))
        cs.append(np.append(col, k * float(h.alpha(t)[0])))
    if ps:
        cs = np.array(cs, F32)
        g = cs.copy()
        g[:, 3] *= .20
        cv.strokes(ps, g, soft=.085 * h.size, mode=1)
        g[:, 3] *= .22
        cv.strokes(ps, g, soft=.36 * h.size, mode=1)
        cv.strokes(ps, cs)


N8 = {"notice": Hero("notice", 110, 800, 124, light=True, out=T(43) - .26, pitch=1.90), "each": Hero("each", 110, 800, 124, light=True, out=T(44) - .30, pitch=2.05),
      "again": Hero("again", 110, 800, 124, light=True, out=T(46) - .30, pitch=2.05), "speak": Hero("speak", 110, 1540, 98, light=True, out=T(47) - .20, pitch=1.86),
      "deaf": Hero("deaf", 110, 800, 124, light=True, out=T(48) - .28, pitch=1.90)}
MUTE = T(47, 10)


class Wall:
    """到这里为止说过的每一句，连同每个字的音。"""

    def __init__(self):
        self.it, self.sy = [], []
        x, y, fs = 0.0, 0, 46
        self.fs = fs
        wmax = (W - 150) / fs
        done = [l for l in K.LINES if l["t0"] < T(46) and l["id"] != "tones"]
        rows = [[]]
        for l in done:
            for tx, t, r, s, glue in l["items"]:
                ids, xs, w = HERO.layout(tx)
                if x + w > wmax and s is not None and not glue:
                    rows.append([])
                    x = 0.0
                rows[-1].append((tx, x, w, s))
                x += w
            x += .5
        self.rows = rows
        P = min(118.0, 1290.0 / len(rows))
        self.pitch = P
        G_, X_, Y_, O_ = [], [], [], []
        n = 0
        for j, row in enumerate(rows):
            for tx, x, w, s in row:
                ids, xs, _ = HERO.layout(tx)
                G_ += list(ids)
                X_ += list(75 + (x + xs) * fs)
                Y_ += [150 + j * P] * len(ids)
                O_ += [n] * len(ids)
                if s is not None:
                    self.sy.append((s, 75 + (x + w / 2) * fs, 150 + j * P, w * fs, n))
                    n += 1
        self.g, self.x, self.y, self.o, self.n = np.array(G_, np.int32), np.array(X_), np.array(Y_), np.array(O_), n

    def draw(self, cv, t, a):
        u = (t - T(46)) / (T(46, 12) - T(46)) * self.n           # 两秒多里，把前面说过的话从头亮一遍
        lit = np.exp(-np.maximum(0, u - self.o) / 26.0) * (u >= self.o)
        seen = clamp(u - self.o + 1)
        c = mix(lin("#3A4568"), CREAM, lit[:, None]) * mix(.75, 1.0, lit)[:, None]
        cv.sprites(HERO, self.g, upright(self.x, self.y, HERO.ext[self.g] * self.fs), rgba(c.astype(F32), a * (.10 + .75 * seen)), gamma=.9)
        ps, cs = [], []
        for s, cx, cy, w, n in self.sy:
            if n > u:
                break
            k = float(np.exp(-(u - n) / 26.0))
            ps.append(pitch_curve(s, cx, cy - 42, min(w, 40) * .8, 1.5, 1.7 + 1.2 * k, 1, 69, 9))
            cs.append(np.append(mix(CLAY * .8, LAMP * 1.4, k), a * (.50 + .50 * k)))
        if ps:
            cs = np.array(cs, F32)
            cv.strokes(ps, cs)
            k = cs[:, 3] > .62 * a
            if k.any():
                g = cs[k].copy()
                g[:, 3] *= .30
                cv.strokes([p for p, q in zip(ps, k) if q], g, soft=9, mode=1)


WALL = Wall()


def big_tones(cv, t):
    """ā á ǎ à：四个声调，四条真正弹出来的音高曲线。"""
    if not T(44) - .2 < t < T(45) + .1:
        return None
    out = 1 - float(ss(t, T(45) - .32, T(45) - .02))
    sy = K.BY_ID["tones"]["syls"]
    base, px = 1030.0, 34.0
    tip = None
    grid = float(ss(t, T(44) - .1, T(44, 1))) * out
    for f in range(59, 73, 2):                                 # 音高的格线
        y = base - (f - 62) * px
        cv.strokes([np.array([[90, y, .7], [990, y, .7]], F32)], rgba(lin("#7E8CC0"), .20 * grid))
    for i, s in enumerate(sy):
        age = t - s.t
        if age < 0:
            continue
        cx = 90 + 225 * (i + .5)
        u = clamp(age / (s.dur * .92))
        p = pitch_curve(s, cx, base, 168, px, 11.0, max(.04, u), 62, 49)
        live = .35 + .65 * float(np.exp(-max(0, age - s.dur) / .35))
        cv.strokes([p], rgba(LAMP, .24 * live * out), soft=20, mode=1)
        cv.strokes([p], rgba(LAMP, .060 * live * out), soft=90, mode=1)
        cv.strokes([p], rgba(mix(CLAY * 1.1, LAMP * 1.5, live), out))
        if u < 1:
            tip = p[-1]
            cv.rrects([[tip[0], tip[1], 15, 15, 15]], rgba(lin("#FFF1DC") * 1.6, out))
            cv.rrects([[tip[0], tip[1], 15, 15, 15]], rgba(LAMP, .5 * out), soft=40, mode=1)
        ids, xs, w = HERO.layout(s.text)
        z = 1 + .25 * (1 - float(ss5(age, 0, .18)))
        cv.sprites(HERO, ids, upright(cx + (xs - w / 2) * 168, np.full(len(ids), 1280.0), HERO.ext[ids] * 168 * z), rgba(CREAM, out * float(ss(age, 0, .06))), gamma=.9)
    return out


def score_roll(cv, t):
    """像地震仪那样，把此刻真正响着的旋律一笔一笔记下来，字写在音的下面。"""
    a = float(ss(t, T(42) + .2, T(42) + 1.1)) * (1 - float(ss(t, T(44) - .34, T(44) - .08)) * (1 - float(ss(t, T(45) - .06, T(45) + .25))))
    a *= 1 - float(ss(t, T(46) - .34, T(46) - .06)) * (1 - float(ss(t, T(47) - .06, T(47) + .2)))
    a *= 1 - float(ss(t, T(48) - .26, T(48) - .05))
    if a < .01:
        return
    dead = float(ss(t, MUTE, MUTE + .06))
    nx, v, px, y0 = 870.0, 218.0, 15.0, 1500.0                 # 笔尖的位置、走纸的快慢、一个半音多高、G4 的高度
    edge = lambda x: ss(x, 60, 330)
    n = 28
    for f in range(62, 76, 3):                                 # 几条淡淡的格线，左边化开
        x = np.linspace(60, nx, n)
        y = y0 - (f - 67) * px
        seg = [np.array([[x[i], y, .75], [x[i + 1], y, .75]], F32) for i in range(n - 1)]
        cv.strokes(seg, np.array([np.append(lin("#7E8CC0"), .20 * a * edge(x[i])) for i in range(n - 1)], F32))
    ps, cs, G_, X_, Z_, C_ = [], [], [], [], [], []
    pen = None
    for s in K.SYLS:
        if not t - 4.2 < s.t <= t:
            continue
        x0 = nx - (t - s.t) * v
        w = min(s.dur, 1.1) * v * .90
        u = float(clamp((t - s.t) / (min(s.dur, 1.1) * .90)))
        k = float(edge(x0 + w * u * .5)) * a
        hot = float(np.exp(-max(0, t - s.t - .10) / .55))
        if not s.mute:
            z = np.linspace(0, 1, 25)
            f = s.f0 + (s.f1 - s.f0) * contour(s.tone, z, s.dur)
            m = max(2, int(np.ceil(25 * u)))
            q = np.stack([x0 + z * w, y0 - (f - 67) * px, 4.6 * (1 - .4 * z)], 1).astype(F32)[:m]
            ps.append(q)
            cs.append(np.append(mix(lin("#5E6FB0") * 1.15, LAMP * 1.35, hot), k * (1 - .45 * dead)))
            if u < 1:
                pen = q[-1]
        ids, xs, wd = HERO.layout(s.text)
        z = 34.0
        G_.append(ids)
        X_.append(x0 + 2 + xs * z)
        Z_.append(HERO.ext[ids] * z)
        C_.append(np.tile(np.append(mix(lin("#8C99C8"), CREAM, hot), k * float(ss(t - s.t, 0, .06)) * .9), (len(ids), 1)))
    if ps:
        cs = np.array(cs, F32)
        g = cs.copy()
        g[:, 3] *= .22
        cv.strokes(ps, g, soft=11, mode=1)
        cv.strokes(ps, cs)
    if G_:
        x = np.concatenate(X_)
        cv.sprites(HERO, np.concatenate(G_), upright(x, np.full(len(x), 1660.0), np.concatenate(Z_)), np.concatenate(C_).astype(F32), gamma=.9)
    if pen is not None and not dead:
        cv.rrects([[pen[0], pen[1], 8, 8, 8]], rgba(lin("#FFF1DC") * 1.5, a))
        cv.rrects([[pen[0], pen[1], 8, 8, 8]], rgba(LAMP, .45 * a), soft=30, mode=1)


def act_tones(t):
    cv = Canvas()
    cv.clear(DARK)
    b = float(ss(t, T(42), T(42) + .8)) * (1 - float(ss(t, MUTE, MUTE + .12)))
    cv.rrects([[540, 900, 260, 420, 200]], rgba(lin("#141B3A"), .55 * b), soft=520)
    if t > T(46) - .1:
        WALL.draw(cv, t, float(ss(t, T(46) - .1, T(46) + .1)) * (1 - float(ss(t, T(47) - .30, T(47) + .12))))
    score_roll(cv, t)
    big_tones(cv, t)
    for k, h in N8.items():
        h.draw(cv, t)
        curves(cv, h, t, px=9.0 if k == "speak" else 13.0, off=MUTE if k == "deaf" else 1e9, lift=.86 if k == "speak" else 1.0)
    c, q = CUR8 if t < T(47, 8) else CUR9, float(ss(t, T(48) - .34, T(48)))      # 声音没了，光标一路冷下来
    c.draw(cv, t, light=True, glow=mix(.7, .35, q), col=mix(CLAY, lin("#8E9AC0"), q), a=1 - float(ss(t, T(44) - .3, T(44) - .1)) * (1 - float(ss(t, T(45) - .14, T(45) - .02))))
    cv.bloom(.06)
    return cv, dict(vig=.20, grain=.8)


N7[-1].out = None
CUR8 = Cursor([N8[k] for k in ("notice", "each", "again", "speak", "deaf")])


# ================================================================ 我只能看见它，长这样
class Spec:
    """接下来那段音乐（bar 52~60）的真实频谱。重分配法：把每一份能量挪回它真正所在的时刻和频率，
    于是每个字的音高就成了一根细亮的线。横轴音高（每个半音等宽），纵轴时间。"""
    F0, F1 = 100.0, 6000.0
    PER_BAR, COLS = 240, 540                                  # 每小节多少行、多少列

    def __init__(self):
        p = os.path.join(BUILD, "mix.wav")
        st = os.stat(p)
        c = os.path.join(BUILD, "cache", f"spec4_{int(st.st_mtime)}_{st.st_size}.npz")
        if os.path.exists(c):
            self.v = np.load(c)["v"]
        else:
            x, sr = sf.read(p, dtype="float32")
            e = self.reassign(x.mean(1), sr, T(52), T(60), self.PER_BAR * 8, self.COLS)
            e = cv2.GaussianBlur(e, (0, 0), .8)
            f = np.geomspace(self.F0, self.F1, self.COLS)
            d = 10 * np.log10(e * (f / 440) + 1e-9)
            lo, hi = np.percentile(d, 70), np.percentile(d, 99.7)
            self.v = np.clip((d - lo) / (hi - lo), 0, 1.2).astype(F32)
            os.makedirs(os.path.dirname(c), exist_ok=True)
            tmp = c + f".{os.getpid()}.npz"
            np.savez(tmp, v=self.v)
            os.replace(tmp, c)
        self.soft = cv2.GaussianBlur(self.v, (0, 0), 2.4)

    def reassign(self, x, sr, ta, tb, R, C, n=6144, hop=128, N=8192):
        w, k = np.hanning(n), np.arange(n) - (n - 1) / 2
        dw = np.gradient(w)
        i0, m = int(ta * sr) - n // 2, int((tb - ta) * sr / hop) + 1
        img, f = np.zeros(R * C), np.fft.rfftfreq(N, 1 / sr)
        sel = (f > self.F0 * .97) & (f < self.F1 * 1.03)
        for a in range(0, m, 400):
            j = np.arange(a, min(m, a + 400))
            fr = x[np.clip(i0 + (j * hop)[:, None] + np.arange(n), 0, len(x) - 1)]
            X, Xt, Xd = (np.fft.rfft(fr * q, N)[:, sel] for q in (w, w * k, dw))
            P2 = np.abs(X) ** 2 + 1e-16
            dt, df = np.real(Xt * np.conj(X)) / P2 / sr, -np.imag(Xd * np.conj(X)) / P2 * sr / (2 * np.pi)
            tt, ff = (j * hop / sr)[:, None] + dt, f[sel][None] + df
            r, c = tt / (tb - ta) * R, np.log(np.maximum(ff, 1) / self.F0) / np.log(self.F1 / self.F0) * C
            ok = (np.abs(dt) < n / sr / 2) & (np.abs(df) < 30) & (r >= 0) & (r < R) & (c >= 0) & (c < C)
            img += np.bincount(r[ok].astype(int) * C + c[ok].astype(int), P2[ok], minlength=R * C)
        return img.reshape(R, C)

    def u_of(self, midi):
        """音高 -> 横向位置 0..1"""
        return np.log(440 * 2 ** ((np.asarray(midi) - 69) / 12) / self.F0) / np.log(self.F1 / self.F0)

    def sample(self, tt, u, soft=True):
        """时刻 tt、横向 u 处有多亮"""
        A = self.soft if soft else self.v
        y = (np.asarray(tt, float) - T(52)) / BAR * self.PER_BAR - .5
        x = np.asarray(u, float) * self.COLS - .5
        ok = (y > 0) & (y < len(A) - 1.01) & (x > 0) & (x < self.COLS - 1.01)
        y, x = np.clip(y, 0, len(A) - 1.01), np.clip(x, 0, self.COLS - 1.01)
        i, j = y.astype(int), x.astype(int)
        a, b = y - i, x - j
        return (A[i, j] * (1 - a) * (1 - b) + A[i + 1, j] * a * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j + 1] * a * b) * ok


SPEC = Spec()
# 频谱铺在海面上：横向是音高，纵深是时间。镜头往前飞，就是把音乐往后听。
SEA_W, SEA_BAR, SEA_Z = 84.0, 37.0, 446.0                    # 频谱宽、每小节多长、T(52) 那一行的 z
z_of = lambda t: SEA_Z - (t - T(52)) / BAR * SEA_BAR
t_of = lambda z: T(52) + (SEA_Z - z) / SEA_BAR * BAR
TOP_F = 1969.0
TOP_H = SEA_W * TOP_F / W                                     # 从多高往下看，频谱正好占满画面
TOP_Z = z_of(T(52)) - H / W * SEA_W / 2


def top_cam():
    """正上方俯视"""
    return Cam((0, TOP_H, TOP_Z), (0, 0, TOP_Z), up=(0, 0, -1), fov=float(np.degrees(2 * np.arctan(H / 2 / TOP_F))))


def heat(v, warm):
    """冷：只能看见。暖：听得见。"""
    v = np.clip(v, 0, 1.2)[..., None]
    c = lin("#3B4F86") * v ** 1.2 * .9 + lin("#DCE6FF") * v ** 3 * 1.15
    h = lin("#A8452F") * v ** 1.1 * .9 + lin("#FFC98C") * v ** 2.6 * 1.9
    return (c + (h - c) * warm).astype(F32)


def threads(cv, cam, t, a, warm, scan=None, now=None):
    """把频谱图按镜头投到海面上（单应变换）。"""
    if a <= .003:
        return
    h, w = SPEC.v.shape
    R, f = cam.R.astype(np.float64), cam.f
    K_ = np.array([[f, 0, cam.cx], [0, -f, cam.cy], [0, 0, 1.0]])
    # 图上 (c, r, 1) -> 世界 (x, 0, z)
    A = np.array([[SEA_W / w, 0, -SEA_W / 2], [0, 0, 0], [0, -8 * SEA_BAR / h, SEA_Z]])
    A = A - np.outer(cam.pos, [0, 0, 1])
    M = K_ @ R @ A
    v = SPEC.v
    row = np.arange(h)[:, None] / h * 8                      # 第几小节
    k = np.ones((h, 1), F32)
    if scan is not None:
        k = clamp((scan - row) / .16) + 1.6 * np.exp(-((scan - row) / .035) ** 2)
    if np.ndim(warm):
        wm = np.asarray(warm, F32)
    else:
        wm = np.full((h, 1), warm, F32)
    c = heat(v * 1.0, wm[..., None]) * k[..., None].astype(F32)
    if now is not None:
        q = row - now
        c = c * (1 + 1.4 * np.exp(-(q / .10) ** 2))[..., None].astype(F32)
    # 只画镜头前面的部分
    im = cv2.warpPerspective(c.astype(F32), M, (cv.w, cv.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    yy, xx = np.mgrid[0:cv.h:8, 0:cv.w:8].astype(np.float64)
    d = np.stack([(xx - cam.cx) / f, -(yy - cam.cy) / f, np.ones_like(xx)], -1) @ R      # 视线方向
    ok = (d[..., 1] < -1e-4).astype(F32)
    ok = cv2.resize(ok, (cv.w, cv.h), interpolation=cv2.INTER_LINEAR)
    cv.b[..., :3] += np.maximum(im, 0) * (a * ok)[..., None]


# 频谱上也铺着字：每一根亮线旁边，是唱到这里的那个字
from world import FW, SEA
_g, _p = [], []
for _r in range(150):
    _i, _x = SEA.slice(0, 64.0, float(hash01(_r * .731)) * SEA.len)
    _g.append(_i)
    _p.append(np.stack([_x / 64.0, np.full(len(_x), (_r + .5) / 150 * 4.8)], 1))
SG, SP = np.concatenate(_g), np.concatenate(_p)
SV = np.clip(SPEC.sample(T(52) + SP[:, 1] * BAR, SP[:, 0]) * 1.5, 0, 1.2).astype(F32)
SW = np.stack([(SP[:, 0] - .5) * SEA_W, np.zeros(len(SP)), SEA_Z - SP[:, 1] * SEA_BAR], 1).astype(F32)
SUNG = [s for s in K.SYLS if T(52) <= s.t < T(56, 12)]


def spec_text(cv, cam, a, warm, scan):
    """铺在频谱上的字"""
    s = SEA_W / 64.0
    row = SP[:, 1]
    k = clamp((scan - row) / .16)
    w = np.interp(row, np.arange(len(warm)) / len(warm) * 8, warm) if np.ndim(warm) else np.full(len(row), warm)
    c = mix(lin("#1A2442"), lin("#8FA2D8"), SV[:, None]) * (1 - w[:, None]) + mix(lin("#2A1620"), lin("#F0A06A"), SV[:, None]) * w[:, None]
    h = (s * .46 * FW.ext[SG] * 2 * .9)[:, None].astype(F32)
    q, dep = cam.quads(SW, np.array([1, 0, 0], F32) * h, np.array([0, 0, 1], F32) * h)
    cv.sprites(FW, SG, q, rgba(c.astype(F32), a * k * ss(dep, 9, 20) * (.35 + .65 * clamp(SV))), gamma=.8)   # 贴到镜头上的字不画


def sung_labels(cv, cam, t, a, warm, scan):
    for s in SUNG:
        row = (s.t - T(52)) / BAR
        k = float(clamp((scan - row) / .2)) * a
        if k < .02:
            continue
        w = float(np.interp(row, np.arange(len(warm)) / len(warm) * 8, warm)) if np.ndim(warm) else warm
        x = (float(SPEC.u_of(min(s.f0, s.f1))) - .5) * SEA_W
        p, e = cam.project(np.array([[x, 0, z_of(s.t)], [x, 0, z_of(s.t + s.dur)]], F32))
        if p[2] <= 0:
            continue
        z = min(40.0, max(30.0, s.dur / BAR * 480 * .62)) * (TOP_H / p[2])
        k *= float(ss(abs(p[1] - e[1]) / z, .62, .95))         # 压扁了、挤在一起的就不写了
        ids, xs, wd = HERO.layout(s.text)
        z = z if len(ids) == 1 else z * .72
        cv.sprites(HERO, ids, upright(p[0] - 14 - (wd - xs) * z, np.full(len(ids), p[1] - s.dur / BAR * 480 * .30), HERO.ext[ids] * z),
                   rgba(mix(lin("#C8D4FF"), lin("#FFE7C6"), w) * mix(.9, 1.2, w), k), gamma=.85)


N9 = [Hero("see", 110, 268, 98, light=True, out=T(51) - .35, pitch=1.42, color=lin("#AEB9D8")), Hero("hear", 110, 268, 98, light=True, out=T(52) - .32, pitch=1.70)]
CUR9 = Cursor([N8["deaf"]] + N9)


def silence_state(t):
    """扫出来的进度（小节），和每一行变暖了多少"""
    scan = float(keys(t, (T(48, 2), -.2), (T(49, 12), 4.6)))
    row = np.arange(len(SPEC.v)) / len(SPEC.v) * 8
    w = float(clamp((t - T(51)) / (T(52) - T(51)))) ** 1.15 * 5.2
    return scan, clamp((w - row) / .5).astype(F32)


def captions(cv, t):                                         # 下一幕开头还要接着画，直到这句话散完
    for h in N9:
        h.veil(cv, t, DARK, .88, pad=(70, 78), soft=110)
    for h in (N8["deaf"], *N9):
        h.draw(cv, t)
    curves(cv, N9[1], t, px=8.0, lift=.86)


def act_silence(t):
    cv = Canvas()
    cv.clear(DARK)
    cam = top_cam()
    scan, warm = silence_state(t)
    w = float(clamp((t - T(51)) / (T(52) - T(51)))) ** 1.15 * 5.2
    spec_text(cv, cam, .55, warm, scan)
    threads(cv, cam, t, 1.0, warm[:, None], scan if scan < 4.6 else None, now=w if t > T(51) else None)
    sung_labels(cv, cam, t, .95, warm, scan)
    captions(cv, t)
    k = float(ss(t, T(51) - .1, T(51) + .2))
    CUR9.draw(cv, t, light=True, glow=mix(.35, .9, k), col=mix(lin("#8E9AC0"), CLAY, k))
    cv.bloom(mix(.05, .09, k))
    return cv, dict(vig=.16, grain=.8)


def act3(t):
    if t < T(38):
        return act_note(t)
    if t < T(42):
        return act_code(t)
    if t < T(48):
        return act_tones(t)
    return act_silence(t)
