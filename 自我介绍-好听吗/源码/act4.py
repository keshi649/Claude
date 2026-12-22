"""第四幕：声音回来，天亮了。俯冲到海面，贴着频谱飞向日出；最后回到那张纸。"""
import numpy as np
import score as K
from score import T, BAR, TICK, DUR
from gfx import *
import world as W_
from world import FW, tod_at, dir_of, bird, tone_stroke
from stage import *
import act1 as A1
import act3 as A3
from act3 import SPEC, SEA_W, SEA_BAR, SEA_Z, TOP_H, TOP_Z, TOP_F, z_of, t_of

TR, MO, SUN = A1.TR, A1.MO, A1.SUN
DIVE = (T(51, 13), T(53, 2))
HZ = 1130.0                                                  # 贴着海飞时，天边在屏幕上的高度


# ================================================================ 镜头
def cam4(t):
    u = float(ss5(t, *DIVE))
    fl_z = z_of(t) + 30.0 - 26.0 * float(ss(t, T(59, 4), T(60, 4)))
    fl_h = float(keys(t, (T(52), 13.0), (T(56), 12.0), (T(60), 16.0)))
    h = np.exp(mix(np.log(TOP_H), np.log(fl_h), u ** .92))
    z = mix(TOP_Z, fl_z, float(ss(u, .10, 1.0)))
    ph = np.pi / 2 * (1 - float(ss5(clamp(u * 1.06))))
    f = mix(TOP_F, 1630.0, u)
    sway = 1.6 * np.sin(t * .37) * float(ss(t, T(53), T(55)))
    d = np.array([0, -np.sin(ph), -np.cos(ph)])
    up = np.array([0, np.cos(ph), -np.sin(ph)])
    pos = np.array([sway, h, z])
    return Cam(pos, pos + d, up=up, fov=float(np.degrees(2 * np.arctan(H / 2 / f))), cy=mix(960, HZ, u)), ph, u


DAWN = [(T(51), "night"), (T(52, 8), "predawn"), (T(53, 12), "predawn"), (T(55, 12), "dawn"), (T(57, 4), "dawn"), (T(59), "morning")]


def sun4(t):
    return dir_of(float(keys(t, (T(53), 3.2), (T(59), .4))), float(keys(t, (T(52), -6.0), (T(53, 12), -2.8), (T(55), 2.4), (T(57), 7.4), (T(60), 13.5))))


# ================================================================ 台词：一行一行，唱在天上
def big(lid, out, y=318, size=94):
    h = Hero(lid, 540, y, size, light=True, out=out, align="center")
    return h


N10 = [big(f"d{i}", T(51 + i + 1) - .24) for i in range(1, 9)]
for _i, _h in enumerate(N10):                                # 天亮以前用浅色，以后用墨色
    _h.light, _h.color, _h.under = _i < 3, CREAM if _i < 3 else INK, .34
N10[7].out = T(60) - .10
CUR10 = Cursor([A3.N9[1]] + N10)


# ================================================================ 每个字的声调，飞起来就是一只鸟
class Flock:
    def __init__(self):
        self.b = []
        r = np.random.default_rng(12)
        for h in N10:
            for s, cx, cy, wd in h.syl:
                self.b.append(dict(s=s, t=s.t + min(.42, s.dur * .8) + .05, x=cx, y=cy - .84 * h.size, S=h.size, th=r.uniform(0, 6.28), rx=r.uniform(170, 470), ry=r.uniform(50, 150),
                                   cy=r.uniform(600, 800), f=r.uniform(2.7, 3.9), sz=r.uniform(17, 34), w=r.choice([-1, 1]) * r.uniform(.16, .30), ph=r.uniform(0, 6.28)))

    def poly(self, b, t):
        """第 b 只在 t 时刻的样子；没起飞时就是那一笔声调"""
        s, a = b["s"], t - b["t"]
        S = b["S"]
        up = clamp((t - s.t) / min(.30, s.dur * .75))
        p0 = tone_stroke(s.tone, b["x"], b["y"], .56 * S, .26 * S, .034 * S, max(.12, float(up)))
        if a <= 0:
            return p0, 0.0
        u = 1 - np.exp(-a / 2.9)
        e = float(ss(u, 0, .97))
        an = b["th"] + b["w"] * a * 2.0
        tx, ty = 540 + b["rx"] * np.cos(an), b["cy"] + b["ry"] * np.sin(an * 1.3)
        far = float(ss(t, T(59, 2), T(60, 6)))                  # 最后一起往高处去
        ty -= 1200 * far ** 1.5
        x = mix(b["x"], tx, e) + 26 * np.sin(a * 1.1 + b["ph"]) * e
        y = mix(b["y"], ty, e) - 130 * np.sin(np.pi * min(1.0, u * 1.15)) + 16 * np.sin(a * 1.7 + b["ph"])
        span = mix(.62 * S, b["sz"] * 1.55, float(ss(u, 0, .9)))
        beat = np.sin(2 * np.pi * b["f"] * a - .6)
        glide = float(ss(np.sin(a * .8 + b["ph"]), -.2, .5))
        fl = mix(.42, .30 + .75 * beat, glide)
        q = bird(x, y, span, fl, .18 * np.sin(a * 1.3 + b["ph"]), max(1.25, .052 * span), 9)
        m = float(ss(a, 0, .38))
        if m < 1:
            i = np.linspace(0, len(p0) - 1, len(q))
            p1 = np.stack([np.interp(i, np.arange(len(p0)), p0[:, k]) for k in range(3)], 1)
            p1[:, :2] += (q[:, :2].mean(0) - p1[:, :2].mean(0)) * m
            q = mix(p1, q, m).astype(F32)
        return q.astype(F32), float(ss(a, 0, 1.2))

    def draw(self, cv, t, dark):
        ps, cs, gl = [], [], []
        for b in self.b:
            if t < b["s"].t:
                continue
            p, e = self.poly(b, t)
            if p[:, 1].max() < -40:
                continue
            c = mix(mix(CLAY, LAMP * 1.2, dark), mix(lin("#3A2A24"), lin("#FFF1DA") * 1.15, dark), e)
            ps.append(p)
            cs.append(np.append(c, 1.0 * (1 - .15 * e)))
            gl.append(np.append(LAMP, .16 * dark * (1 - .65 * e)))
        if ps:
            if dark > .05:
                cv.strokes(ps, np.array(gl, F32), soft=11.0, mode=1)
            cv.strokes(ps, np.array(cs, F32))


FLOCK = Flock()

# ================================================================ 海：你听到的，是这样的
DROPS = [(s.t, (float(SPEC.u_of(s.f1)) - .5) * SEA_W, z_of(s.t) - 6.0) for h in N10 for s, *_ in h.syl]
RINGS4 = [T(54) - .9, T(54, 2) - .9, T(54, 6) - .9]
RV = 2.2


def hook(t, S, warm=1.0):
    drops = [(t - a, x, z) for a, x, z in DROPS if 0 < t - a < 2.6]
    rings = [(t - r) / RV for r in RINGS4 if 0 < t - r < RV * 1.05]
    day = float(ss(t, T(56, 8), T(59)))
    zn = z_of(t)

    def f(x, z, d, cw, aa):
        v = np.zeros(len(x))
        k = d < 330
        tt = t_of(z[k])
        v[k] = SPEC.sample(tt, x[k] / SEA_W + .5)
        v = clamp((v - .10) * 1.6, 0, 1.25)
        ahead = zn - z                                          # >0：还没唱到
        now = np.exp(-(ahead / 7.0) ** 2)
        g = v * (.34 + 1.5 * now) * (1 - ss(d, 150, 320))
        for age, dx, dz in drops:                               # 每个字落下来，水面上荡开一圈
            R = 3.0 + 15.0 * age ** .8
            r = np.hypot(x - dx, (z - dz) * .9)
            g += .95 * np.exp(-((r - R) / (.8 + .35 * age)) ** 2) * np.exp(-age / .9)
        for u in rings:
            R = 230.0 * max(0.0, 1 - u) ** 1.25
            r = np.hypot(x, z)
            g += .95 * np.exp(-((r - R) / (2.6 + .06 * R)) ** 2) * ss(u, 0, .12) * (r > 4)
        g = clamp(g, 0, 1.6)[:, None].astype(F32)
        c = mix(lin("#FFD7A0") * 2.1, lin("#FFFBF0") * 1.7, day)
        return cw + c * g * warm, clamp(aa + .4 * g[:, 0])
    return f


# ================================================================ 河灯：那些睡不着的窗
class Lanterns:
    def __init__(self, n=54):
        r = np.random.default_rng(5)
        self.z = np.sort(z_of(T(55)) + 25 - r.uniform(0, 210, n))
        d = z_of(T(55)) + 30 - self.z
        self.x = r.uniform(-1, 1, n) * np.minimum(.36 * d + 4, 52)
        self.x += np.sign(self.x) * 5
        self.on = T(52, 12) + (T(54) - T(52, 12)) * r.random(n)
        self.off = T(57, 2) + (T(58, 2) - T(57, 2)) * r.random(n)
        self.r = r.random(n)

    def draw(self, cv, cam, t):
        if not T(52, 8) < t < T(58, 10):
            return
        y, dx, dz, sx, sz = W_.surface_y(self.x, self.z, t)
        p = cam.project(np.stack([self.x + dx, y + 1.25, self.z + dz], 1).astype(F32))
        a = ss(t, self.on, self.on + .35) * (1 - ss(t, self.off, self.off + .7))
        for i in np.argsort(self.z):
            if a[i] < .01 or p[i, 2] < 7:
                continue
            s = 1.75 * cam.f / p[i, 2]
            if s > 400:
                continue
            k = float(a[i] * ss(p[i, 2], 8, 16))
            tl = .06 * np.sin(t * 1.1 + 6 * self.r[i])
            X, Y, w, h = p[i, 0], p[i, 1], s / 2, s * 8 / 9
            cv.rrects([[X, Y + h * 1.75, w * .8, h * .8, w * .3]], rgba(lin("#FFC98A"), .30 * k), soft=.5 * s, mode=1)       # 水里的倒影
            cv.rrects([[X, Y, w, h, .07 * s]], rgba(lin("#FFB56E"), .30 * k), soft=.55 * s, mode=1)
            cv.rrects([[X, Y, w, h, .07 * s]], rgba(lin("#FFE7C2") * 1.25, k))
            if s > 16:
                for j, (yy, ww) in enumerate(((-.66, .62), (-.48, .40), (-.10, .70))):
                    cv.rrects([[X - w * (.80 - ww), Y + yy * h * .8, w * ww, .030 * s, .01]], rgba(lin("#7A5F48"), .62 * k))
                cv.rrects([[X + w * .72, Y - .10 * h * .8, max(.8, .018 * s), .075 * s, 1]], rgba(CLAY, k))


LAN = Lanterns()


# ================================================================ 花：是你们写的那些字，又开了
def petals(cv, cam, t):
    n = 700
    k = np.arange(n)
    t0 = T(56) + 11.0 * hash01(k + .3)
    a = t - t0
    k = np.flatnonzero((a > 0) & (a < 7))
    if not len(k):
        return
    a = a[k]
    src = (hash01(k + 5.5) * TR.ln).astype(int)
    p = TR.lp[src].copy()
    ph = 6.28 * hash01(k + 4.1)
    p[:, 1] -= 3.2 * a + 1.2 * np.sin(a * 2 + ph)
    p[:, 0] += -5.0 * a + 2.2 * np.sin(a * 1.6 + ph)
    p[:, 2] += 9.0 * a + 1.5 * np.cos(a * 1.3 + ph)
    ok = p[:, 1] > .5
    k, a, src, p, ph = k[ok], a[ok], src[ok], p[ok], ph[ok]
    rot = ph + a * 1.7
    c, s = np.cos(rot)[:, None].astype(F32), np.sin(rot)[:, None].astype(F32)
    h = (TR.ls[src] * 1.0 * FW.ext[TR.lg[src]])[:, None].astype(F32)
    r, u = cam.R[0], cam.R[1]
    q, dep = cam.quads(p.astype(F32), (r * c + u * s) * h, (r * s - u * c) * h * np.maximum(.3, np.abs(np.cos(a * 2.1 + ph)))[:, None].astype(F32))
    cv.sprites(FW, TR.lg[src], q, rgba(TR.leaf_color((1, "spring"))[src], ss(a, 0, .4) * (1 - ss(a, 5, 7))), gamma=.8)


def act_dawn(t):
    cv = Canvas()
    cam, ph, u = cam4(t)
    S = dict(tod_at(t, *DAWN))
    sun = sun4(t)
    W_.draw_sky(cv, cam, S, sun, t=t, tight=1200.0)
    lit = float(ss(t, T(53, 8), T(55, 8)))
    # 月亮还没下去，淡淡的
    m = float(ss(t, T(54, 12), T(55, 4)) * (1 - ss(t, T(56, 4), T(57))))
    if m > .01:
        o = Canvas()
        MO.draw(o, 236, 640, 62, fill=1, base=1, bright=.62, spin=.3, halo=.15)
        cv.b[..., :3] += o.b[..., :3] * .75 * m
    # 太阳：读过的每一句日出
    p = cam.project((cam.pos + sun * 1e5)[None])[0]
    a = float(ss(t, T(53, 6), T(54, 2)))
    if a > .01 and p[2] > 0:
        R = float(keys(t, (T(54), 150), (T(60), 205)))
        ks = (T(53, 8), T(55), T(56, 8), T(58))
        c = lambda *v: keys(t, *[(k, lin(h) * g) for k, (h, g) in zip(ks, v)]).astype(F32)
        SUN.draw_sun(cv, p[0], p[1], R, c(("#FF5A3A", 1.5), ("#FF9A48", 2.1), ("#FFD27E", 2.1), ("#FFF0CC", 1.8)), c(("#FFB48A", 1.8), ("#FFE2AE", 2.8), ("#FFF6DC", 2.9), ("#FFFFFA", 2.6)), a,
                     spin=.04 * (t - T(54)), glow=c(("#FF6A4A", 1.4), ("#FF9A58", 1.5), ("#FFC987", 1.5), ("#FFE9BE", 1.4)), halo=.9)
    # 海
    sea = float(ss(u, .52, .92))
    top = 1 - float(ss(u, .55, .97))
    warm = A3.silence_state(t)[1] if t < T(52) else np.ones(1, F32)      # 变暖的那道光，上一幕没走完的接着走
    if sea > 0:
        th = ph + np.arctan((H - cam.cy) / cam.f)
        near = float(cam.pos[1] / np.tan(max(.05, min(th, 1.4)))) * .72
        o = cv if sea >= 1 else Canvas()
        if sea < 1:
            o.b[:] = cv.b
        W_.draw_sea(o, cam, t, S, sun, rise=float(ss(u, .5, 1.0)), near=near, row_hook=hook(t, S))
        if sea < 1:
            cv.b[..., :3] = mix(cv.b[..., :3], o.b[..., :3], sea)
    if top > 0:                                               # 俯冲的时候，海还是那张频谱
        yy = np.mgrid[0:cv.h:8, 0:cv.w:8].astype(np.float64)
        d = np.stack([(yy[1] - cam.cx) / cam.f, -(yy[0] - cam.cy) / cam.f, np.ones_like(yy[0])], -1) @ cam.R
        below = cv2.resize(ss(-d[..., 1], 0.0, .035).astype(F32), (cv.w, cv.h), interpolation=cv2.INTER_LINEAR)[..., None]
        cv.b[..., :3] *= 1 - below * top
        cv.b[..., :3] += A3.DARK * below * top
        A3.spec_text(cv, cam, .55 * top, warm, 9.0)
    thr = max(top, .34 * (1 - float(ss(t, T(56), T(58, 8)))))
    A3.threads(cv, cam, t, thr, warm[:, None], None, now=(t - T(52)) / BAR)
    A3.sung_labels(cv, cam, t, .95 * top, warm, 9.0)
    # 树：开花了
    day = float(ss(t, T(56), T(59)))
    ink = mix(mix(lin("#0E0C18"), lin("#2A1720"), lit), lin("#3A2620"), day)
    bl = float(ss(t, T(54) + 1.2, T(56, 6)))
    tl = keys(t, (T(54), (.34, .24, .34)), (T(55, 8), (.95, .62, .58)), (T(58), (1.15, 1.02, .98)))
    ta = float(ss(u, .80, 1.0))
    if ta > 0:
        act = [(t - r - RV * .86) for r in RINGS4]
        pulse = None
        if any(0 < q < 2.4 for q in act):
            def pulse(s):
                g = np.zeros(len(s))
                for q in act:
                    if 0 < q < 2.4:
                        g = np.maximum(g, np.exp(-((s - (-14 + 80 * q)) / 10.0) ** 2) * (1 - ss(q, 1.5, 2.3)))
                return g * .95
        TR.draw(cv, cam, t, ink=ink, a=.95 * ta, leaves=bl, leaf_col=(TR.leaf_color((1, "spring")) * tl).astype(F32), pulse=pulse, pulse_col=lin("#FFF1D2") * 2.6)
        A1.draw_main(cv, cam, t, dark=mix(1.0, .55, day), a=ta)
        petals(cv, cam, t)
    LAN.draw(cv, cam, t)
    dark = 1 - float(ss(t, T(54, 14), T(55, 6)))
    wh = float(ss(t, T(58, 12), T(60)))                      # 光一直涨，涨成一张纸
    if wh > 0:
        cv.b[..., :3] = mix(cv.b[..., :3] * (1 + .5 * wh), PAPER * 1.0, float(ss(wh, .25, 1.0)))
    A3.captions(cv, t)
    for i, h in enumerate(N10):
        if i == 0:
            h.veil(cv, t, A3.DARK, .85 * top, pad=(60, 90), soft=110)
        h.draw(cv, t)
    FLOCK.draw(cv, t, dark)
    CUR10.draw(cv, t, light=t < T(55) - .2, glow=.8)
    cv.bloom(mix(.085, .02, max(wh, .55 * day)))
    return cv, dict(vig=mix(.18, .10, wh), grain=.8)


# ================================================================ 回到纸上
N11 = [Hero("heard", 120, 748, 98), Hero("ask", 120, 890, 98)]
CUR11 = Cursor([N10[-1]] + N11)


def act_page(t):
    cv = Canvas()
    paper(cv)
    a = float(ss(t, T(60), T(60) + 1.6))
    # 一只鸟的影子掠过去
    ex = None
    u = (t - T(62, 3)) / 1.5
    if 0 < u < 1:
        o = Canvas(270, 480)
        x, y = mix(-40, 320, u), 300 - 170 * u + 24 * np.sin(u * 5)
        b = bird(x, y, 74, .25 + .7 * np.sin(u * 1.5 * 2 * np.pi * 3.1), -.42, 6.0, 9)
        o.strokes([b], rgba(np.ones(3, F32), .85))
        ex = cv2.GaussianBlur(o.b[..., 3], (0, 0), 3.0)
    LEAVES.cast(cv, t - DUR, a, extra=ex)
    FLOCK.draw(cv, t, 0.0)                                   # 鸟接着往高处飞，飞出去为止
    for h in [N10[-1]] + N11:
        h.draw(cv, t)
        h.draw_strokes(cv, t)
    CUR11.draw(cv, t)
    cv.bloom(.012)
    return cv, dict(vig=.10, grain=.8)


def act4(t):
    return act_dawn(t) if t < T(60) else act_page(t)


def speed(t, dt=1 / 60):
    """俯冲有多快：盯着海面上几个点，看它们一帧挪多少像素"""
    a, b = cam4(t)[0], cam4(t + dt)[0]
    z = a.pos[2] - a.pos[1] * np.array([.0, .4, 1.0, 2.0])
    P = np.stack([np.zeros(4), np.zeros(4), z], 1).astype(F32)
    p, q = a.project(P), b.project(P)
    ok = (p[:, 2] > 0) & (q[:, 2] > 0) & (p[:, 1] < H) & (p[:, 1] > 0)
    return float(np.hypot(*(p - q)[ok, :2].T).max()) if ok.any() else 0.0
