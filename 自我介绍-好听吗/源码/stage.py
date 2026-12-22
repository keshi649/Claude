"""台面上的东西：一个字一个字落下来的台词、光标、声调的小划、纸和纸上的树影。"""
import numpy as np
import score as K
from score import T, TICK
from gfx import *
from world import tone_stroke, bird

_chars = "".join(tx for l in K.LINES for tx, *_ in l["items"]) + K.TALE + "字词人谜数梦座个只条位一棵山城桥岛塔井老板您好谢这三年受够了我想换方向尊敬的感不着在说话也行：0123456789.，。？！…aāáǎàE "
HERO = Glyphs("hero", sorted(set(_chars) - {" "}))
SANS = Glyphs("sans", sorted(set("".join(w for l in corpus()["窗"] for w in l) + "帮我看看，为什么一直报错？睡不着。9.11和，哪个大0123456789:·Claude第一行末尾少了一个冒号辞职信怎么写才体面") - {" ", "|"}))

LAMP = lin("#FFB07C")                                        # 夜里光标的光


def affine(sx=1.0, tx=0.0, ty=0.0, rot=0.0):
    c, s = np.cos(rot) * sx, np.sin(rot) * sx
    return np.array([[c, -s, tx], [s, c, ty]], np.float64)


class Hero:
    """一句台词。xf(t) 给出页面坐标到屏幕的仿射，默认就在屏幕上。"""

    def __init__(self, lid, x, y, size=98, pitch=1.46, out=None, light=False, xf=None, align="left", row_y=None, strokes="flick", color=None,
                 lead=.34, font=HERO, flash=CLAY):
        self.ln = K.BY_ID[lid] if isinstance(lid, str) else lid
        self.size, self.light, self.xf, self.out, self.strokes, self.lead, self.G, self.flash = size, light, xf, out, strokes, lead, font, flash
        self.color = color if color is not None else (CREAM if light else INK)
        self.under = .55                                     # 夜里字底下那层暗
        rows = {}
        for tx, t, r, s, glue in self.ln["items"]:
            rows.setdefault(r, []).append((tx, t, s))
        self.id, self.px, self.py, self.t, self.first = [], [], [], [], []
        self.syl = []                                        # (音节, 字的中心 x, 行 y, 宽)
        self.rows = []
        for r in sorted(rows):
            text, times, own = "", [], []
            for tx, t, s in rows[r]:
                d = min(.05, (s.dur if s else .1) * .8 / max(1, len(tx)))
                text += tx
                times += [t + i * d for i in range(len(tx))]
                own += [s] * len(tx)
            ids, xs, w = font.layout(text)
            x0 = x if align == "left" else x - w * size / 2
            yy = y + r * pitch * size if row_y is None else row_y[r]
            X = x0 + xs * size
            self.rows.append((x0, yy, w * size, times[0], times[-1]))
            self.id += list(ids)
            self.px += list(X)
            self.py += [yy] * len(ids)
            self.t += times
            i = 0
            for tx, t, s in rows[r]:
                n = len(tx)
                if s is not None:
                    a = X[i] - font.adv[ids[i]] * size / 2
                    b = X[i + n - 1] + font.adv[ids[i + n - 1]] * size / 2
                    self.syl.append((s, (a + b) / 2, yy, b - a))
                i += n
        self.id, self.px, self.py, self.t = np.array(self.id, np.int32), np.array(self.px), np.array(self.py), np.array(self.t)
        self.t0, self.t1 = self.ln["t0"], float(self.t.max())
        self.cut = None                                      # 每个字被退格删掉的时刻

    # ---- 光标该在哪
    def cursor(self, t):
        k = np.flatnonzero((self.t <= t) & (True if self.cut is None else self.cut > t))
        if len(k) == 0:
            x0, y0 = self.rows[0][0], self.rows[0][1]
            return x0 + .06 * self.size, y0, self.t0 if self.cut is None or t < self.cut.min() else t
        i = k[-1]
        gap = .07
        # 下一行快开始了就先挪过去
        for (x0, yy, w, ta, tb), (x1, y1, *_r) in zip(self.rows, self.rows[1:]):
            tn = _r[1]
            if tb <= t < tn and tn - t < .20:
                u = float(ss(t, tn - .20, tn - .03))
                xa = self.px[i] + self.G.adv[self.id[i]] * self.size / 2 + gap * self.size
                return mix(xa, x1 + .06 * self.size, u), mix(yy, y1, u), self.t[i]
        ch = self.id[i]
        w = self.G.adv[ch] * self.size / 2
        # 全角句读右半边是空的，光标往回靠一点
        back = .42 * self.size if ch in PUN and self.G is HERO else 0
        return self.px[i] + w + gap * self.size - back, self.py[i], self.t[i]

    def alpha(self, t):
        if self.out is None:
            return np.ones(len(self.t))
        i = np.arange(len(self.t))
        return 1 - ss(t, self.out + i * .008, self.out + i * .008 + .24)

    def draw(self, cv, t, a=1.0, tint=None, gamma=.80):
        if t < self.t0 - .01 or (self.out is not None and t > self.out + 1.2):
            return
        age = t - self.t
        k = np.flatnonzero((age >= 0) & (True if self.cut is None else self.cut > t))
        if len(k) == 0:
            return
        age = age[k]
        al = ss(age, -.02, .05) * self.alpha(t)[k] * a
        sc = 1 + .20 * (1 - ss5(age, 0, .17))
        A = np.asarray(self.xf(t)) if self.xf else affine()
        L = A[:, :2]
        x, y = self.px[k], self.py[k] - 7 * (1 - ss5(age, 0, .17)) * self.size / 98
        h = self.G.ext[self.id[k]] * self.size * sc
        q = np.zeros((len(k), 6), F32)
        q[:, 0], q[:, 1] = L[0, 0] * x + L[0, 1] * y + A[0, 2], L[1, 0] * x + L[1, 1] * y + A[1, 2]
        q[:, 2], q[:, 3], q[:, 4], q[:, 5] = L[0, 0] * h, L[1, 0] * h, L[0, 1] * h, L[1, 1] * h
        base = np.broadcast_to(self.color, (len(k), 3)) if tint is None else tint[k]
        col = mix(np.broadcast_to(LAMP * 1.15 if self.light else self.flash, (len(k), 3)), base, ss(age, .05, .50)[:, None])
        if self.light:                                       # 夜里：底下先垫一层暗，再发一点光
            cv.sprites(self.G, self.id[k], q * np.array([1, 1, 1.25, 1.25, 1.25, 1.25], F32), rgba(lin("#04060E"), al * self.under), lod=3.2)
            cv.sprites(self.G, self.id[k], q, rgba(col.astype(F32) * 1.08, al), gamma=.9)
        else:
            cv.sprites(self.G, self.id[k], q, rgba(col.astype(F32), al), gamma=gamma)

    def veil(self, cv, t, col, a=.9, pad=(70, 58), soft=70):
        """字底下垫一层雾，免得跟背景里的字打架。"""
        x1 = self.px + self.G.adv[self.id] * self.size / 2
        k = float(ss(t, self.t0 - .5, self.t0 + .1)) * (1 - float(ss(t, self.out, self.out + .5)) if self.out is not None else 1) * a
        if k > .01:
            xa, xb, ya, yb = self.px.min() - self.size / 2 - pad[0], x1.max() + pad[0], self.py.min() - self.size / 2 - pad[1], self.py.max() + self.size / 2 + pad[1]
            cv.rrects([[(xa + xb) / 2, (ya + yb) / 2, (xb - xa) / 2, (yb - ya) / 2, 40]], rgba(col, k), soft=soft)

    def draw_strokes(self, cv, t, a=1.0, col=None, w=.56, h=.26, r=.030, lift=.80, hold=None):
        """每个字落下时，头上划过一笔它的声调。平时一闪而过；hold 给出保留到什么时候。"""
        A = np.asarray(self.xf(t)) if self.xf else affine()
        sc = float(np.hypot(A[0, 0], A[1, 0]))
        col = (LAMP * 1.1 if self.light else CLAY) if col is None else col
        ps, cs = [], []
        for s, cx, cy, wd in self.syl:
            if s.mute:
                continue
            age = t - s.t
            if age < 0:
                continue
            d = min(max(s.dur * .75, .12), .34)
            up = clamp(age / d)
            if hold is None:
                k = 1 - float(ss(age, d + .06, d + .46))
                rise = float(ss(age, d, d + .55)) * .30
            else:
                k = 1 - float(ss(t, hold, hold + .4))
                rise = 0
            k *= float(self.alpha(t)[0])
            if k <= .01:
                continue
            S = self.size
            p = tone_stroke(s.tone, 0, 0, w * S, h * S, r * S, max(up, .12))
            p[:, 0] += cx
            p[:, 1] += cy - (lift + rise) * S
            x, y = p[:, 0].copy(), p[:, 1].copy()
            p[:, 0], p[:, 1] = A[0, 0] * x + A[0, 1] * y + A[0, 2], A[1, 0] * x + A[1, 1] * y + A[1, 2]
            p[:, 2] *= sc
            ps.append(p)
            cs.append(np.append(col, k * a))
        if ps:
            cs = np.array(cs, F32)
            if self.light:
                g = cs.copy()
                g[:, 3] *= .20
                cv.strokes(ps, g, soft=.09 * self.size * sc, mode=1)
                g[:, 3] *= .20
                cv.strokes(ps, g, soft=.36 * self.size * sc, mode=1)
            cv.strokes(ps, cs)
        return ps


PUN = {HERO.id[c] for c in "，。：？、" if c in HERO.id}


class Cursor:
    """光标，也就是我。在一句句台词之间飞来飞去，打字时常亮，停下来就眨。"""

    def __init__(self, heroes):
        self.h = sorted(heroes, key=lambda h: h.t0)

    def where(self, t):
        cur = None
        for i, h in enumerate(self.h):
            if h.t0 - h.lead <= t or i == 0:
                cur = i
        h = self.h[cur]
        A = np.asarray(h.xf(t)) if h.xf else affine()
        x, y, last = h.cursor(t)
        p = A @ np.array([x, y, 1])
        s = h.size * float(np.hypot(A[0, 0], A[1, 0]))
        rot = float(np.arctan2(A[1, 0], A[0, 0]))
        if t < h.t0 and cur > 0:
            g = self.h[cur - 1]
            B = np.asarray(g.xf(t)) if g.xf else affine()
            x0, y0, _ = g.cursor(t)
            p0 = B @ np.array([x0, y0, 1])
            s0 = g.size * float(np.hypot(B[0, 0], B[1, 0]))
            u = float(ss5(t, h.t0 - h.lead, h.t0 - .02))
            d = p - p0
            nrm = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
            p = p0 + d * u + nrm * np.sin(np.pi * u) * min(60, .14 * np.linalg.norm(d)) * (1 if d[1] >= 0 else -1)
            s, rot = mix(s0, s, u), mix(float(np.arctan2(B[1, 0], B[0, 0])), rot, u)
            return p[0], p[1], s, rot, t
        return p[0], p[1], s, rot, last

    def draw(self, cv, t, a=1.0, light=False, col=CLAY, blink=True, glow=1.0):
        x, y, s, rot, last = self.where(t)
        q = t - last
        on = 1.0 if (q < .42 or not blink) else float(.5 + .5 * np.tanh(9 * np.cos(2 * np.pi * (q - .42) / 1.06 + .25)))
        draw_cursor(cv, x, y, s, rot, a * on, light, col, glow)
        return x, y


def draw_cursor(cv, x, y, s, rot=0.0, a=1.0, light=False, col=CLAY, glow=1.0):
    if a <= .01:
        return
    h, w = .46 * s, .040 * s
    dx, dy = -np.sin(rot) * (h - w), np.cos(rot) * (h - w)
    p = np.array([[x - dx, y - dy, w], [x + dx, y + dy, w]], F32)
    if light:                                                # 夜里它自己亮着，像一小盏灯
        cv.strokes([p], rgba(LAMP, .30 * a * glow), soft=.14 * s, mode=1)
        cv.strokes([p], rgba(LAMP, .040 * a * glow), soft=1.05 * s, mode=1)
        cv.strokes([p], rgba(mix(col, LAMP, .45) * 1.5, a))
    else:
        cv.strokes([p], rgba(col, a))


# ---------------------------------------------------------------- 纸
_g = np.random.default_rng(5)
_n = [cv2.resize(_g.standard_normal((1024 // k, 1024 // k)).astype(F32), (1024, 1024), interpolation=cv2.INTER_CUBIC) for k in (1, 3, 11, 64)]
_fib = cv2.GaussianBlur(_g.standard_normal((1024, 1024)).astype(F32), (0, 0), 2.2, sigmaY=.5)
FIBER = (_n[0] * .0035 + _n[1] * .0045 + _n[2] * .0040 + _n[3] * .0055 + _fib / _fib.std() * .0050).astype(F32)


def paper(cv, a=1.0, ox=0.0, oy=0.0, light=None, warm=1.0):
    """一张纸：细纤维，左上来光。"""
    M = np.array([[1, 0, ox % 1024], [0, 1, oy % 1024]], np.float64)
    f = cv2.warpAffine(FIBER, M, (cv.w, cv.h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP)
    c = PAPER * np.array([1, warm, warm ** 2.4], F32)
    cv.b[..., :3] = c * (1 + f[..., None] * a)
    cv.b[..., 3] = 1


class LeafShadow:
    """窗外的树影落在纸上。外面的世界，我只能看到它投进来的影子。"""

    def __init__(self, seed=4, anchors=((1.18, -.10, 2.55, 1.0), (1.22, .30, 2.95, .85), (.55, -.16, 1.95, .8), (1.15, .95, 3.35, .9), (-.18, 1.10, -.35, .75))):
        r = np.random.default_rng(seed)
        S = 64
        y, x = np.mgrid[0:S, 0:S]
        u, v = (x + .5) / S * 2 - 1, (y + .5) / S * 2 - 1
        prof = np.clip(1 - u ** 2, 0, 1) ** .8 * .40 * (1 + .25 * u)
        im = clamp((prof - np.abs(v)) * S / 2 / 2.2 + .3)
        self.G = Glyphs.__new__(Glyphs)
        self.G.S, self.G.L = S, 5
        self.G.dims = [S >> l for l in range(5)]
        self.G.stride = sum(d * d for d in self.G.dims)
        self.G.data = np.concatenate([np.clip(cv2.resize(im.astype(F32), (d, d), interpolation=cv2.INTER_AREA) * 255, 0, 255).astype(np.uint8).ravel() for d in self.G.dims])[None]
        self.br = []
        for ax, ay, an, sc in anchors:
            n = 54
            s = np.sort(r.uniform(.12, 1.0, n))
            curve = r.normal(0, .5)
            th = an + curve * s
            px = ax * 270 + np.cumsum(np.cos(th)) / n * 330 * sc
            py = ay * 480 + np.cumsum(np.sin(th)) / n * 330 * sc
            side = np.where(np.arange(n) % 2, 1, -1)
            la = th + side * r.uniform(.5, 1.25, n)
            ln = r.uniform(17, 34, n) * sc * (1.15 - .5 * s)
            self.br.append((ax * 270, ay * 480, px, py, la, ln, r.uniform(0, 6.28, n), r.uniform(0, 6.28), sc))

    def map(self, t, wind=1.0):
        cv = Canvas(270, 480)
        for ax, ay, px, py, la, ln, ph, p0, sc in self.br:
            g = wind * (.045 * np.sin(t * .75 + p0) + .022 * np.sin(t * 1.9 + p0 * 2.1) + .012 * np.sin(t * 3.7 + p0))
            c, s = np.cos(g), np.sin(g)
            x = ax + (px - ax) * c - (py - ay) * s
            y = ay + (px - ax) * s + (py - ay) * c
            a = la + g + wind * .16 * np.sin(t * 2.3 + ph)
            q = np.zeros((len(x), 6), F32)
            q[:, 0], q[:, 1] = x + np.cos(a) * ln * .5, y + np.sin(a) * ln * .5
            q[:, 2], q[:, 3] = np.cos(a) * ln * .62, np.sin(a) * ln * .62
            w = ln * .62 * (.72 + .28 * np.sin(t * 1.7 + ph))
            q[:, 4], q[:, 5] = -np.sin(a) * w, np.cos(a) * w
            cv.sprites(self.G, np.zeros(len(x), np.int32), q, rgba(np.ones(3, F32), .85))
            cv.strokes([np.stack([np.append(ax, x), np.append(ay, y), np.linspace(2.4, .7, len(x) + 1) * sc], 1).astype(F32)], rgba(np.ones(3, F32), .8))
        m = cv.b[..., 3]
        return cv2.GaussianBlur(m, (0, 0), 3.2) * .55 + cv2.GaussianBlur(m, (0, 0), 9.0) * .45

    def cast(self, cv, t, a=1.0, wind=1.0, tint=(.60, .66, .80), extra=None):
        m = self.map(t, wind)
        if extra is not None:
            m = np.maximum(m, extra)
        m = cv2.resize(m, (cv.w, cv.h), interpolation=cv2.INTER_CUBIC)[..., None]
        cv.b[..., :3] *= 1 - np.clip(m, 0, 1) * a * .30 * (1 - np.asarray(tint, F32) * .55)


LEAVES = LeafShadow()
