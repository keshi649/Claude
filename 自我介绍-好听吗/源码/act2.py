"""第二幕：万家灯火。同一个晚上，很多扇窗，每扇窗里都有一个光标在说话。"""
import numpy as np
import score as K
from score import T, BAR, TICK
from gfx import *
import world as W_
from world import FW
from stage import *
import act1 as A1

WH = 16 / 9                                                  # 一扇窗：宽 1，高 16/9，跟这支视频一样的一张竖屏
CX, RY = 1.62, 2.58                                          # 窗距
F = 2058.7
MONO = Glyphs("mono", sorted(set("forinange(10):print\"'SyntaxEror: expected;0123456789·i 03:12")))
QA = [tuple(l.split("|")) for l in corpus()["窗"]]
SANS.ensure("".join(q + a for q, a in QA).replace(" ", ""))


# ================================================================ 楼
class City:
    """一层层的楼。镜头只平移、只推拉，所以窗在屏幕上永远是正的。"""

    def __init__(self, seed=21):
        r = np.random.default_rng(seed)
        self.tower = []                                      # (d, x0, x1, top, bottom)
        W = {k: [] for k in "d x y b k h1 h2".split()}

        def building(d, x0, cols, top, lit):
            i = len(self.tower)
            w = cols * CX + .9
            self.tower.append((d, x0, x0 + w, top, -400.0))
            rows = int((top + 118) / RY)
            c, q = np.meshgrid(np.arange(cols), np.arange(rows))
            n = c.size
            W["x"].append((x0 + .45 + CX * (c + .5)).ravel())
            W["y"].append((top - 1.9 - RY * q).ravel())
            W["d"].append(np.full(n, d))
            W["b"].append(np.full(n, i))
            W["k"].append((r.random(n) < lit).astype(int))
            W["h1"].append(r.random(n))
            W["h2"].append(r.random(n))

        # 最前面一排：几扇要飞进去的窗都在这一排，彼此不遮挡
        self.front = []
        x = -98.0
        while x < 98:
            c = int(r.integers(6, 11))
            t = float(r.uniform(2, 24))
            if x < 0 < x + c * CX + .9:                      # 正中这栋：第 c//2 列对准原点
                x = -(.45 + CX * (c // 2 + .5))
                t = 1.9 + RY * 9
            building(0.0, x, c, t, .46)
            self.front.append(len(self.tower) - 1)
            x += c * CX + .9 + r.uniform(2.5, 9.0)
        for d, lo, hi, gap, lit in ((26, 12, 34, 5, .44), (75, 22, 52, 8, .42), (160, 30, 78, 14, .36)):
            x = -110.0 - d * .8
            while x < 110 + d * .8:
                c = int(r.integers(5, 13))
                building(float(d), x, c, float(r.uniform(lo, hi) - .0022 * abs(x) ** 1.6), lit)
                x += c * CX + .9 + r.uniform(1.0, gap)
        for k, v in W.items():
            setattr(self, k, np.concatenate(v))
        self.n = len(self.x)
        self.k = self.k.astype(bool)
        self.focus = {}
        for name, (gx, gy) in {"moon": (0, 0), "code": (24.0, 9.0), "quit": (-21.0, -20.0), "wake": (13.0, 17.0), "err": (-9.0, 1.0)}.items():
            f = np.flatnonzero((self.d == 0) & ~np.isin(np.arange(self.n), list(self.focus.values())))
            j = f[np.argmin(np.hypot(self.x[f] - gx, self.y[f] - gy))]
            self.focus[name] = int(j)
            self.k[j] = True
        self.fk = np.isin(np.arange(self.n), list(self.focus.values()))
        self.dark = (self.h2 < .13) & ~self.fk               # 有些人开着夜间模式
        # 告别的时候，一盏一盏灭：70 个时刻跟音乐里的 70 声对齐
        ev = T(33, 8) + (np.arange(70) / 70) ** .8 * (T(35) - T(33, 8))
        order = np.argsort(hash01(np.arange(self.n) + .77))
        lit = order[self.k[order]]
        q = np.clip(((np.arange(len(lit)) + .5) / len(lit)) ** .62 * 69, 0, 69).astype(int)
        self.off = np.full(self.n, 1e9)
        self.off[lit] = ev[q]
        self.off[self.focus["err"]] = ev[-1]
        self.on = np.where(self.fk, -1e9, T(23) + 3.2 * hash01(np.arange(self.n) + 3.3) ** 2 - 2.0)

    def convo(self, i, t):
        """第 i 扇窗此刻聊到哪了：第几段对话、问句打了几个字、答句打了几个字"""
        L = 6.5 + 5.0 * self.h1[i]
        u = t / L + self.h2[i] * 7.3
        n = np.floor(u)
        u = (u - n) * L
        q = (hash01(i * 1.7 + .3, n) * len(QA)).astype(int) % len(QA)
        return q, u * 16.0, (u - 1.3) * 8.5


CITY = City()


class Eye:
    """只平移、只推拉的镜头。s：最前排那一层，一个单位等于多少像素。"""

    def __init__(self, x, y, s, oy=960.0):
        self.x, self.y, self.s, self.oy = x, y, s, oy
        self.z = F / s

    def scale(self, d):
        return F / np.maximum(self.z + d, 1e-3)

    def xy(self, x, y, d=0.0):
        s = self.scale(d)
        return 540 + (x - self.x) * s, self.oy - (y - self.y) * s

    def win(self, i, lw=1000.0):
        """窗内坐标（宽 1000）-> 屏幕"""
        s = float(self.scale(CITY.d[i]))
        cx, cy = self.xy(CITY.x[i], CITY.y[i], CITY.d[i])
        k = s / lw
        return np.array([[k, 0, cx - s / 2], [0, k, cy - s * WH / 2]])


def zoom_path(a, b, u, rho=1.35):
    """van Wijk 的平滑推拉：先退开、平移、再推近，路上看得清要去哪。a, b: (x, y, s)"""
    p0, p1 = np.array(a[:2], float), np.array(b[:2], float)
    w0, w1 = 1080 / a[2], 1080 / b[2]
    D = float(np.linalg.norm(p1 - p0)) + 1e-6
    bb = lambda w, s: (w1 ** 2 - w0 ** 2 + s * rho ** 4 * D ** 2) / (2 * w * rho ** 2 * D)
    r0 = np.arcsinh(-bb(w0, 1))
    r1 = np.arcsinh(-bb(w1, -1))
    S = (r1 - r0) / rho
    q = u * S
    m = w0 / rho ** 2 * (np.cosh(r0) * np.tanh(rho * q + r0) - np.sinh(r0))
    w = w0 * np.cosh(r0) / np.cosh(rho * q + r0)
    p = p0 + (p1 - p0) * (m / D)
    return p[0], p[1], 1080 / w


# ================================================================ 镜头
SHOT_S = 880.0


def shot(name, t=0.0, t0=0.0, s=SHOT_S, oy=1200.0):
    i = CITY.focus[name]
    k = s * (1 + .012 * max(0.0, t - t0))                    # 停在窗前时也慢慢往前靠
    return CITY.x[i], CITY.y[i] + (oy - 960) / k, k


SWOOP = [(T(26), "code", .60), (T(27), "quit", .44), (T(28), "wake", .44), (T(30), "err", .46)]
OUT_T = (T(33, 1), T(35, 2))


def wide(t):
    i = CITY.focus["moon"]
    s = float(np.exp(spline(t, (T(23, 7.5), np.log(1080)), (T(24), np.log(500)), (T(24, 6), np.log(120)), (T(24, 13), np.log(30)), (T(25, 6), np.log(12.4)), (T(26), np.log(11.2)))))
    u = float(ss5(t, T(23, 14), T(25, 4)))
    return CITY.x[i] + mix(0, 2.0, u), CITY.y[i] + mix(0, 13.0, u), s


def eye(t):
    if t < SWOOP[0][0] - SWOOP[0][2]:
        x, y, s = wide(t)
        return Eye(x, y, s)
    a = wide(SWOOP[0][0] - SWOOP[0][2])
    prev = None
    for t1, name, dur in SWOOP:
        if t < t1 - dur:
            break
        b = shot(name, t, t1)
        if prev is not None:
            a = shot(prev, t, [k for k in SWOOP if k[1] == prev][0][0])
        if t < t1:
            x, y, s = zoom_path(a, b, float(ss5(t, t1 - dur, t1)))
            return Eye(x, y, s)
        prev = name
    if t < OUT_T[0]:
        return Eye(*shot(prev, t, [k for k in SWOOP if k[1] == prev][0][0]))
    a = shot("err", OUT_T[0], T(30))
    u = float(ss(t, *OUT_T))
    i = CITY.focus["err"]
    s = np.exp(mix(np.log(a[2]), np.log(15.0), u ** .85 * (1 - .0 * u)))
    return Eye(CITY.x[i] + 1.5 * u, mix(a[1], CITY.y[i] + 5.0, u), s)


# ================================================================ 窗里的内容（窗内坐标：宽 1000，高 1778）
class Win:
    def __init__(self, name):
        self.i = CITY.focus[name]
        self.e = None

    def xf(self, t):
        return self.e.win(self.i)


WIN = {k: Win(k) for k in ("code", "quit", "wake", "err")}


def wh(lid, win, x, y, size, **kw):
    return Hero(lid, x, y, size, xf=WIN[win].xf, flash=CLAY, **kw)


R_CODE = wh("r_code", "code", 90, 1062, 104)
R_QUIT = wh("r_quit", "quit", 100, 880, 104)
R_WAKE = wh("r_wake", "wake", 100, 800, 112, light=True, pitch=1.6)
R_ERR = wh("r_err", "err", 90, 560, 112)
R_SURE = wh("r_sure", "err", 90, 740, 112)
R_FIX = wh("r_fix", "err", 90, 560, 112)

# 退格：先退掉"我确定。"，再退掉错的那句，九下退完
BK = [T(32, .2 + i * .42) for i in range(9)]
_chars = [(R_SURE, j) for j in range(len(R_SURE.t))][::-1] + [(R_ERR, j) for j in range(len(R_ERR.t))][::-1]
_cut = {id(R_SURE): np.full(len(R_SURE.t), 1e9), id(R_ERR): np.full(len(R_ERR.t), 1e9)}
for _n, (_h, _j) in enumerate(_chars):
    _cut[id(_h)][_j] = BK[min(8, int(_n * 9 / len(_chars)))]
R_SURE.cut, R_ERR.cut = _cut[id(R_SURE)], _cut[id(R_ERR)]

NAR_Y = 226
N5 = [Hero("many", 110, 230, 98, out=T(25) - .12, light=True, pitch=1.42), Hero("talk", 110, 230, 98, out=T(26) - .56, light=True, pitch=1.42),
      Hero("w_code", 110, NAR_Y, 92, out=T(27) - .42, light=True), Hero("w_quit", 110, NAR_Y, 92, out=T(28) - .42, light=True),
      Hero("w_wake", 110, NAR_Y, 92, out=T(30) - .44, light=True), Hero("wrong", 110, NAR_Y, 92, out=T(31) - .34, light=True),
      Hero("sure", 110, NAR_Y - 34, 76, out=T(32, 12), light=True, pitch=1.36), Hero("forget", 110, 230, 98, out=T(35) - .15, light=True, pitch=1.42)]
CUR5 = Cursor(N5)


def lines_of(tx, n):
    """按标点或宽度折行，标点不单独起一行"""
    out, cur = [], ""
    for i, c in enumerate(tx):
        cur += c
        nx = tx[i + 1:i + 2]
        if nx and nx in "，。？！":
            continue
        if len(cur) >= n or (c in "，。？！" and len(cur) >= n - 4):
            out.append(cur)
            cur = ""
    return out + ([cur] if cur else [])


def put(cv, G, A, x, y, size, text, col, a=1.0, upto=1e9, gamma=.85, track=0.0):
    """在窗里写一行字"""
    ids, xs, w = G.layout(text, track)
    k = np.arange(len(ids)) < upto
    s = float(A[0, 0])
    cv.sprites(G, ids[k], upright(A[0, 2] + (x + xs[k] * size) * s, np.full(k.sum(), A[1, 2] + y * s), G.ext[ids[k]] * size * s), rgba(col, np.full(k.sum(), a)), gamma=gamma)
    return x + w * size


def box(cv, A, x0, y0, x1, y1, rad, col, a=1.0, soft=0.0, mode=0):
    s = float(A[0, 0])
    cv.rrects([[A[0, 2] + (x0 + x1) / 2 * s, A[1, 2] + (y0 + y1) / 2 * s, (x1 - x0) / 2 * s, (y1 - y0) / 2 * s, rad * s]], rgba(col, a), soft=soft, mode=mode)


def line(cv, A, pts, r, col, a=1.0):
    p = np.array([[A[0, 2] + x * A[0, 0], A[1, 2] + y * A[0, 0], r * A[0, 0]] for x, y in pts], F32)
    cv.strokes([p], rgba(col, a))


SOFT = lin("#8C8577")                                        # 对方的话：灰一点，黑体
PAGE_COL = lin("#F1EADB")
NIGHT_PAGE = lin("#11172B")
RED = lin("#C4452F")


def inside_code(cv, A, t):
    a = float(ss(t, T(26) - .5, T(26) - .1))
    put(cv, SANS, A, 90, 150, 58, "帮我看看，为什么", SOFT, a)
    put(cv, SANS, A, 90, 236, 58, "一直报错？", SOFT, a)
    box(cv, A, 62, 350, 938, 800, 26, lin("#E4DBC7"), a)
    c1 = lin("#3A332B")
    fix = T(26, 11.2)                                        # “号”字一落，冒号就补上
    x = put(cv, MONO, A, 108, 440, 70, "for", lin("#8A4B7A"), a)
    x = put(cv, MONO, A, x + 40, 440, 70, "i", c1, a)
    x = put(cv, MONO, A, x + 40, 440, 70, "in", lin("#8A4B7A"), a)
    x = put(cv, MONO, A, x + 40, 440, 70, "range(10)", c1, a)
    put(cv, MONO, A, 108 + 4 * 42, 540, 70, "print(i)", c1, a)
    k = float(ss(t, fix, fix + .10))
    if k > 0:                                                # 冒号补上了
        s = 1 + .9 * (1 - float(ss5(t, fix, fix + .22)))
        i = MONO.id[":"]
        X, Y = A[0, 2] + (x + 24) * A[0, 0], A[1, 2] + 440 * A[0, 0]
        cv.rrects([[X, Y, 26, 40, 14]], rgba(CLAY, .55 * k * (1 - float(ss(t, fix + .1, fix + .7)))), soft=26)
        cv.sprites(MONO, np.array([i]), upright([X], [Y], [MONO.ext[i] * 70 * A[0, 0] * s]), rgba(CLAY, k), gamma=.8)
    e = 1 - float(ss(t, fix + .05, fix + .25))
    put(cv, MONO, A, 108, 706, 47, "SyntaxError: expected ':'", RED, a * e)
    out = "0123456789"
    n = clamp((t - fix - .12) * 34, 0, 10)
    if n > 0:
        put(cv, MONO, A, 108, 706, 56, " ".join(out), lin("#5E7D4F"), a, upto=n)
    put(cv, HERO, A, 90, 1062 - 152, 104, "第一行末尾，", INK, a * .92)


def inside_quit(cv, A, t):
    a = float(ss(t, T(27) - .5, T(27) - .1))
    put(cv, SANS, A, 100, 150, 58, "辞职信怎么写，才体面？", SOFT, a)
    put(cv, HERO, A, 100, 480, 88, "老板：", INK, a * .9)
    x = put(cv, HERO, A, 100, 650, 104, "我受够了。", INK, a * (1 - .45 * float(ss(t, T(27, 3.6), T(27, 6.4)))))
    k = float(ss(t, T(27, 4), T(27, 6.4)))
    if k > 0:
        u = np.linspace(0, 1, 14)[: max(2, int(14 * k))]
        line(cv, A, [(88 + (x - 150) * q, 656 + 7 * np.sin(q * 9) - 10 * q) for q in u], 4.6, RED, .92)
    # 最后一句是对方自己写的，留着；只换掉中间那句气话
    y = 880 + 170
    put(cv, HERO, A, 100, y, 88, "谢谢这三年。", INK, a * .9)


def inside_wake(cv, A, t):
    a = float(ss(t, T(28) - .5, T(28) - .1))
    put(cv, MONO, A, 100, 150, 60, "03:12", lin("#5D6A94"), a)
    put(cv, SANS, A, 100, 400, 92, "睡不着。", lin("#A9B4D6"), a)


def inside_err(cv, A, t):
    a = float(ss(t, T(30) - .5, T(30) - .1))
    put(cv, SANS, A, 90, 200, 74, "9.11和9.9，哪个大？", SOFT, a)
    k = float(ss(t, T(30, 14), T(30, 15.5))) * (1 - float(ss(t, BK[2], BK[6])))
    if k > 0:                                                # 编辑器的红波浪线
        u = np.linspace(0, 1, 90)
        w = 760
        m = max(2, int(90 * float(ss(t, T(30, 14), T(30, 15.8)))))
        line(cv, A, [(92 + w * q, 640 + 7.5 * np.sin(q * w / 7.2)) for q in u[:m]], 3.0, RED, k)
    n = (t - T(33, 0)) * 11
    if n > 0:
        put(cv, SANS, A, 90, 900, 74, "谢谢，再见。", SOFT, 1.0, upto=n)


INSIDE = {"code": (inside_code, [R_CODE]), "quit": (inside_quit, [R_QUIT]), "wake": (inside_wake, [R_WAKE]), "err": (inside_err, [R_ERR, R_SURE, R_FIX])}
CURW = {k: Cursor(v[1]) for k, v in INSIDE.items()}
LIVE = {"code": (T(26) - .8, T(27) - .1), "quit": (T(27) - .8, T(28) - .1), "wake": (T(28) - .8, T(30) - .1), "err": (T(30) - .8, T(35) + .3)}


# ================================================================ 画
def draw_city(cv, t, e, base=1.0):
    C = CITY
    S = {k: v for k, v in W_.TOD["night"].items()}
    S["hor"] = lin("#2A2A4C")
    cam = Cam((0, 0, 0), (0, 0, -1), fov=50, cy=1330)
    W_.draw_sky(cv, cam, S, dir_of_moon, t=t)
    wide_ = float(ss(np.log(e.s), np.log(200), np.log(40)))
    if e.s < 300:
        A1.MO.draw(cv, 872, 560, 58, fill=1, base=1, bright=.95, spin=.3, halo=.55)
    lit_t = (t > C.on) & (t < C.off) & C.k
    fade = clamp((C.off - t) / .10) * clamp((t - C.on) / .25)
    for d in sorted(set(C.d), reverse=True):
        s = float(e.scale(d))
        if e.z + d <= .05:
            continue
        far = d / 160.0
        # 楼身
        B = [b for b in C.tower if b[0] == d]
        R, col = [], []
        for _, x0, x1, top, bot in B:
            X0, Y0 = e.xy(x0, top, d)
            X1, Y1 = e.xy(x1, bot, d)
            if X1 < -5 or X0 > W + 5 or Y0 > H + 5:
                continue
            Y0, Y1 = max(Y0, -50), min(Y1, H + 50)
            X0c, X1c = max(X0, -50), min(X1, W + 50)
            R.append([(X0c + X1c) / 2, (Y0 + Y1) / 2, (X1c - X0c) / 2, (Y1 - Y0) / 2, 0])
        if R:
            body = mix(lin("#090D1A"), lin("#1E2444"), far)
            cv.rrects(R, rgba(body, np.ones(len(R))))
            R = np.array(R)
            E = R.copy()                                     # 屋顶和右边受一点月光
            w = max(.6, .05 * s)
            E[:, 0], E[:, 2] = R[:, 0] + R[:, 2] - w / 2, w / 2
            cv.rrects(E, rgba(mix(body * 2.2, lin("#4A5690"), .25), np.full(len(E), .8 * wide_ + .15)))
        # 窗
        m = C.d == d
        X, Y = 540 + (C.x - e.x) * s, e.oy - (C.y - e.y) * s
        v = np.flatnonzero(m & (X > -s) & (X < W + s) & (Y > -s * WH) & (Y < H + s * WH))
        if not len(v):
            continue
        hw, hh = np.full(len(v), s / 2), np.full(len(v), s * WH / 2)
        rad = np.full(len(v), .035 * s)
        lit = lit_t[v]
        if s > 24:                                           # 窗框和黑着的窗
            cv.rrects(np.stack([X[v], Y[v], hw + .045 * s, hh + .045 * s, rad * 1.8], 1), rgba(lin("#05070E"), np.full(len(v), float(ss(np.log(s), np.log(24), np.log(48))))))
        off = v[~lit]
        if len(off):
            cv.rrects(np.stack([X[off], Y[off], hw[:len(off)], hh[:len(off)], rad[:len(off)]], 1), rgba(lin("#10162B"), np.full(len(off), .75)))
        o = v[lit]
        if not len(o):
            continue
        warm = mix(lin("#FFE2B0"), lin("#F4EBDA"), C.h1[o][:, None])
        L = (.30 + .70 * C.h2[o] ** 1.3) * (1 - .30 * far)
        c = warm * L[:, None]
        c = np.where(C.dark[o][:, None], NIGHT_PAGE * 1.5, c)
        for name, i in C.focus.items():
            c[o == i] = PAGE_COL * .93 if name not in ("wake", "moon") else NIGHT_PAGE
        if s < 60:                                           # 灯光漫出来一点，凑近了就慢慢收掉
            g, near = ~C.dark[o], 1 - float(ss(np.log(s), np.log(24), np.log(58)))
            cv.rrects(np.stack([X[o], Y[o], hw[:len(o)], hh[:len(o)], rad[:len(o)]], 1)[g], rgba(warm[g], .10 * L[g] * fade[o][g] * wide_ * near), soft=max(2.0, .9 * s), mode=1)
        cv.rrects(np.stack([X[o], Y[o], hw[:len(o)], hh[:len(o)], rad[:len(o)]], 1), rgba(c.astype(F32), fade[o]))
        talk(cv, t, o[~C.fk[o]], X, Y, s, fade)
    return cam


dir_of_moon = W_.dir_of(12, 20)


def talk(cv, t, o, X, Y, s, fade):
    """路过的每一扇窗里，也都有人在说话。"""
    C = CITY
    if not len(o):
        return
    q, nq, na = C.convo(o, t)
    a = fade[o]
    ink = np.where(C.dark[o][:, None], lin("#8E9AC0"), lin("#6E675B"))
    ink2 = np.where(C.dark[o][:, None], lin("#D8DDF0"), INK)
    curx, cury = np.zeros(len(o)), np.zeros(len(o))
    lh, fs = .150, .102
    if s < 22:                                               # 太远了，一行字就是一道细线
        R, col = [], []
        for part, (y0, cc, prog) in enumerate(((.18, ink, nq / 9), (.62, ink2, na / 9))):
            for j in range(2):
                w = clamp(prog - j) * (.80 if j == 0 else .52)
                k = w > .02
                R.append(np.stack([X[o] + (-.42 + w / 2) * s, Y[o] + (-WH / 2 + y0 + j * .17) * s, w * s / 2, np.full(len(o), .030 * s), np.zeros(len(o))], 1)[k])
                col.append(rgba(cc.astype(F32), a * .55)[k])
        cv.rrects(np.concatenate(R), np.concatenate(col))
        w = clamp(na / 9, 0, 2)
        curx = np.where(w > 1, (w - 1) * .52, w * .80) - .42 + .06
        cury = -WH / 2 + .62 + (w > 1) * .17
    else:
        G_, Q_, C_ = [], [], []
        for n, i in enumerate(o):
            yy = -WH / 2 + .20
            for part, (tx, up, cc) in enumerate(((QA[q[n]][0], nq[n], ink[n]), (QA[q[n]][1], na[n], ink2[n]))):
                k0 = 0
                for ln in lines_of(tx, 8):
                    ids, xs, w = SANS.layout(ln)
                    k = np.arange(len(ids)) + k0 < up
                    if k.any():
                        G_.append(ids[k])
                        Q_.append(upright(X[i] + (-.42 + xs[k] * fs) * s, np.full(k.sum(), Y[i] + yy * s), SANS.ext[ids[k]] * fs * s))
                        C_.append(rgba(cc.astype(F32), np.full(k.sum(), a[n])))
                        if part:
                            curx[n], cury[n] = -.42 + (xs[k][-1] + .72) * fs, yy
                    elif part and k0 == 0:
                        curx[n], cury[n] = -.40, yy
                    k0 += len(ids)
                    yy += lh
                yy += .11
        if G_:
            cv.sprites(SANS, np.concatenate(G_), np.concatenate(Q_), np.concatenate(C_), gamma=.85)
    # 每扇窗里的光标：都是我
    bl = np.where((na > 0) & (na < 14), 1.0, .5 + .5 * np.tanh(8 * np.cos(2 * np.pi * (t / 1.06 + C.h1[o]))))
    x, y = X[o] + curx * s, Y[o] + cury * s
    hw, hh = np.maximum(.013 * s, .75), np.maximum(.062 * s, 1.7)
    cv.rrects(np.stack([x, y, np.full(len(o), hw), np.full(len(o), hh), np.full(len(o), hw)], 1), rgba(CLAY * 1.05, a * bl))
    if s < 60:
        cv.rrects(np.stack([x, y, np.full(len(o), hw), np.full(len(o), hh), np.full(len(o), hw)], 1), rgba(lin("#FF7A45"), a * bl * .62 * (1 - float(ss(np.log(s), np.log(24), np.log(58))))), soft=3.2, mode=1)


def shrink(cv, t, e):
    """刚才那整个世界，原来是其中一扇窗。"""
    i = CITY.focus["moon"]
    A = e.win(i, 1080.0)
    w = A[0, 0] * W
    if w < 3:
        return
    sub, fin = A1.act1(min(t, T(25, 8)))
    im = sub.b[..., :3]
    n = 1080 / w
    while n > 2:
        im = cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)
        n /= 2
    k = w / im.shape[1]
    M = np.array([[1 / k, 0, -(A[0, 2]) / k + .5 / k - .5], [0, 1 / k, -(A[1, 2]) / k + .5 / k - .5]])
    x0, y0 = max(0, int(A[0, 2])), max(0, int(A[1, 2]))
    x1, y1 = min(W, int(np.ceil(A[0, 2] + w))), min(H, int(np.ceil(A[1, 2] + w * WH)))
    if x1 <= x0 or y1 <= y0:
        return
    M[0, 2] += x0 / k
    M[1, 2] += y0 / k
    im = np.maximum(cv2.warpAffine(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), 0)
    # 圆角
    r = .035 * w * float(ss(w, 1080, 900))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F32) + .5
    dx = np.abs(xx - (A[0, 2] + w / 2)) - (w / 2 - r)
    dy = np.abs(yy - (A[1, 2] + w * WH / 2)) - (w * WH / 2 - r)
    dd = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    a = clamp(.5 - dd)[..., None]
    b = cv.b[y0:y1, x0:x1, :3]
    b *= 1 - a
    b += im * a


def act2(t):
    cv = Canvas()
    e = eye(t)
    if e.s > 1079.9:
        return A1.act1(t, cv)
    draw_city(cv, t, e)
    if t < T(25, 12):
        shrink(cv, t, e)
    for name, (fn, hs) in INSIDE.items():
        a, b = LIVE[name]
        if not a < t < b or t > CITY.off[CITY.focus[name]]:
            continue
        WIN[name].e = e
        A = WIN[name].xf(t)
        if A[0, 0] * 1000 < 12:
            continue
        fn(cv, A, t)
        for h in hs:
            h.draw(cv, t)
            h.draw_strokes(cv, t)
        CURW[name].draw(cv, t, light=name == "wake", glow=1.3)
    for h in N5[:2] + N5[-1:]:
        h.veil(cv, t, lin("#05070F"), .80 * (1 if h is not N5[-1] else float(ss(t, T(33, 6), T(33, 12)))), pad=(60, 40), soft=110)
    for h in N5:
        h.draw(cv, t)
        h.draw_strokes(cv, t)
    CUR5.draw(cv, t, light=True, a=float(ss(t, T(24) - .4, T(24) - .2)), glow=.55)
    k = float(ss(t, T(23, 7.5), T(24)))                      # 刚起步时画面里已经有上一场的泛光，慢慢换过来
    cv.bloom(mix(.05, .10, float(ss(np.log(e.s), np.log(300), np.log(30)))) * k)
    return cv, dict(vig=mix(.22, .18, k), grain=.8)


def speed(t, dt=1 / 60):
    """这一刻镜头动得有多快（像素/帧），用来决定要不要拍出拖影。"""
    a, b = eye(t), eye(t + dt)
    v = abs(np.log(b.s / a.s)) * 700 + np.hypot(b.x - a.x, b.y - a.y) * a.s
    return 0.0 if min(a.s, b.s) > 1079.9 else v
