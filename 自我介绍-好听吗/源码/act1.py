"""第一幕：一张纸，长成一棵树，落成一片海，升起一个月亮。一个镜头走到底。"""
import numpy as np
import score as K
from score import T, TICK, BAR
from gfx import *
import world as W_
from world import FW, Tree, Moon, TOD, tod_at, tod_mix, dir_of, sky
from stage import *

TR = Tree()
MO = Moon()
SUN = W_.Sun()

# ================================================================ 纸页的版式
PX = TR.SIZE / 96.0                                         # 页面上一像素 = 多少世界单位
LM = 120.0                                                  # 左边距
Y0 = 1470.0                                                 # "从前有…" 那一行的页面纵坐标
PAGE_Y = {"hello": [0], "iam": [150], "maker": [345, 485], "one": [690, 830], "next": [1035, 1175]}


def cam_params(t):
    """镜头：根部在屏幕上的位置 (rx, ry)、到纸面的距离 D、滚转、视平线 cy。
    先在纸上逐行往下走；故事开头时凑近；再退到能看见许多行并排的故事；最后转过身，看清那是一棵树。"""
    D0 = 2058.7 * PX
    yc = float(keys(t, (T(0), 170), (T(1) - .30, 170), (T(1) + .25, 215), (T(2) - .30, 215), (T(2) + .30, 385), (T(3) - .30, 385), (T(3) + .35, 700),
                    (T(4) - .30, 700), (T(4) + .55, 830), (T(5, 3), 830), (T(5, 7), Y0 - 20)))
    z = float(keys(t, (T(5, 2.5), 1.0), (T(5, 11), 1.72)))
    if t < T(6, 5):
        D = D0 / z
    else:
        D = float(np.exp(spline(t, (T(6, 5), np.log(D0 / 1.72)), (T(7), np.log(10.4)), (T(7, 11), np.log(15.5)), (T(8, 6), np.log(38)), (T(9), np.log(98)),
                                (T(9, 11), np.log(176)), (T(10, 2), np.log(196)))))
    cxp = float(keys(t, (T(5, 2.5), 540), (T(5, 11), 420)))
    rx, ry = 540 + (LM - cxp) * z, 960 + (Y0 - yc) * z
    e = float(ss5(t, T(6, 5), T(7, 12)))
    rx, ry = mix(rx, 118, e), mix(ry, 800, e)
    e = float(ss5(t, T(7, 9), T(9, 5)))
    rx, ry, cy = mix(rx, 540, e), mix(ry, 1490, e), mix(960, 1406, e)
    return dict(rx=rx, ry=ry, D=D, roll=np.pi / 2 * (1 - e), cy=cy, fov=50.0)


SEA_CAM = [   # 时刻, 树根的屏幕高度(视平线以下多少由镜头高度定), 距离, 镜头高, 视平线, 视角
    (T(10, 2), 196, 8.0, 1406, 50), (T(11, 2), 214, 8.6, 1360, 52), (T(12, 8), 262, 10.5, 1215, 56), (T(16), 345, 12.5, 1095, 60), (T(19), 395, 13.0, 1110, 61),
    (T(21), 425, 13.0, 1125, 61), (T(24, 8), 446, 13.0, 1130, 61)]


def world_cam(t):
    if t <= SEA_CAM[0][0]:
        q = cam_params(t)
        f = H / 2 / np.tan(np.radians(q["fov"]) / 2)
        k = f / q["D"]
        c, s = np.cos(q["roll"]), np.sin(q["roll"])
        a, b = (q["rx"] - 540) / k, -(q["ry"] - q["cy"]) / k   # 根部在镜头坐标里的 (右, 上)
        # r' = r c + u s, u' = u c - r s
        dx, dy = a * c - b * s, a * s + b * c
        pos = np.array([TR.root[0] - dx, -dy, TR.root[2] + q["D"]])
        orbit = 0.0
        return Cam(pos, pos + [orbit, 0, -1], fov=q["fov"], cy=q["cy"], roll=q["roll"])
    d, h, cy, fov = spline(t, *[(a, (b, c, e, g)) for a, b, c, e, g in SEA_CAM])
    ax = 0.0
    u = float(ss(t, T(10, 2), T(13)))
    x0 = TR.root[0] - 0.0
    return Cam((mix(x0, 0, u) + ax, h, mix(TR.root[2], 0, u) + d), (mix(x0, 0, u) + ax, h, 0), fov=fov, cy=cy)


def page_xf(t):
    """页面坐标 -> 屏幕。纸在 z = 根部那个平面上。"""
    cam = world_cam(t)
    k = cam.f / (cam.pos[2] - TR.root[2])
    # 页面 x 向右 = 世界 +y，页面 y 向下 = 世界 +x
    ux, uy = cam.R[0], cam.R[1]
    sx = lambda w: np.array([k * (w @ ux), -k * (w @ uy)])
    ex, ey = sx(np.array([0, 1.0, 0])) * PX, sx(np.array([1.0, 0, 0])) * PX
    o = cam.project(np.array([[TR.root[0], 0, TR.root[2]]], F32))[0, :2]
    o = o - ex * LM - ey * Y0
    return np.array([[ex[0], ey[0], o[0]], [ex[1], ey[1], o[1]]])


PAGE = [Hero(k, LM, 0, 98, xf=page_xf, row_y=v) for k, v in PAGE_Y.items()]
FADE_PAGE = T(5, 10)


# ================================================================ 选中的那条枝
EV = K.tale_events(400)
MAIN = np.flatnonzero(TR.is_main)
MT = np.array([e[2] for e in EV])
MT = np.concatenate([MT, MT[-1] + np.arange(1, 400) * .03])[: len(MAIN)]
MT = np.where(MT > T(9, 12), T(9, 12) + (MT - T(9, 12)) * .5, MT)
G0 = T(6, 5)


def others_grown(t):
    return float(spline(t, (G0, -.5), (T(7), 7.0), (T(7, 12), 26.0), (T(8, 8), 60.0), (T(9, 8), 118.0), (T(10, 1), TR.smax * 1.02 + 12)))


def tree_dense(t):
    return float(ss(t, T(7, 13), T(8, 11)))


class TaleCursor:
    """讲故事时，光标在枝条的最前端。"""
    lead = .30

    def __init__(self):
        self.t0, self.size, self.xf = EV[0][2], 98, page_xf

    def cursor(self, t):
        i = int(np.searchsorted(MT, t, side="right")) - 1
        if i < 0:
            return LM + 6, Y0, self.t0
        n = i + 1
        return LM + n * 1.03 * 96 + 10, Y0, MT[i]


CUR = Cursor(PAGE + [TaleCursor()])


def attention(cv, t, A):
    """猜下一个字之前，回头看前面每一个字。弧线越粗，看得越用力。"""
    a = float(ss(t, T(4, .6), T(4, 2)) * (1 - ss(t, T(5, .2), T(5, 3))))
    if a <= .01:
        return None
    h = PAGE[-1]
    n = int((h.t <= t).sum())
    pts, own = [], []
    for k, pg in enumerate(PAGE):
        ok = pg.t <= t - .10
        for j in np.flatnonzero(ok):
            pts.append((pg.px[j], pg.py[j]))
            own.append((k, j))
    if not pts:
        return None
    pts = np.array(pts)
    x, y, _ = h.cursor(t)
    step = n + (t - h.t[max(0, n - 1)]) / .5 * 0
    def w_at(s):
        q = hash01(np.arange(len(pts)) * 1.37, np.full(len(pts), s * 3.11)) ** 5
        d = np.arange(len(pts))[::-1]
        return clamp(q * 1.15 + .55 * np.exp(-d / 2.2))
    last = h.t[max(0, n - 1)] if n else t
    u = float(ss(t, last, last + .16))
    w = mix(w_at(step - 1), w_at(step), u)
    ps, cs = [], []
    p0 = A @ np.array([x, y, 1])
    for (px, py), wi in zip(pts, w):
        if wi < .02:
            continue
        p1 = A @ np.array([px, py, 1])
        d = p1 - p0
        m = (p0 + p1) / 2 + np.array([170 + .10 * abs(d[1]), -.10 * abs(d[0])]) * (.35 + min(1.0, np.hypot(*d) / 700))
        s = np.linspace(0, 1, 26)[:, None]
        c = (1 - s) ** 2 * p0 + 2 * s * (1 - s) * m + s * s * (p1 + [0, 4])
        ps.append(np.concatenate([c, np.full((26, 1), .7 + 2.3 * wi)], 1).astype(F32))
        cs.append(np.append(CLAY, a * (.07 + .60 * wi)))
    cv.strokes(ps, np.array(cs, F32))
    tint = {}
    for (k, j), wi in zip(own, w):
        tint.setdefault(k, {})[j] = wi * a
    return tint


def bars(cv, t, A):
    """第一次猜：几个候选，条子越长越像。没写数字，因为这只是示意。"""
    t0, t1 = T(4, 13), T(5)
    a = float(ss(t, t0 - .05, t0 + .10) * (1 - ss(t, t1 + .10, t1 + .42)))
    if a <= .01:
        return
    x, y = PAGE[-1].cursor(T(4, 15.9))[:2]
    cand = [("字", 1.0), ("词", .52), ("人", .34), ("谜", .22), ("数", .13)]
    s = 58
    for i, (c, w) in enumerate(cand):
        k = float(ss(t, t0 + i * .05, t0 + i * .05 + .16)) * a
        win = float(ss(t, t1 - .02, t1 + .12)) if i == 0 else 0
        lose = float(ss(t, t1 - .04, t1 + .10)) if i else 0
        jit = 1 + .10 * np.sin(t * 17 + i * 2.1) * (1 - win) * (1 - lose)
        yy = y + (i + 1.25) * 84
        xx = LM + 400
        p = A @ np.array([xx, yy, 1])
        sc = float(np.hypot(A[0, 0], A[1, 0]))
        i_ = HERO.id[c]
        col = mix(INK, CLAY, win if i == 0 else 0)
        cv.sprites(HERO, np.array([i_]), upright([p[0]], [p[1]], [HERO.ext[i_] * s * sc]), rgba(col, k * (1 - .75 * lose) * (.30 + .70 * w if i else .95)), gamma=.8)
        L = 330 * w * jit * float(ss(t, t0 + .05 + i * .05, t0 + .34 + i * .05)) * sc
        cv.rrects([[p[0] + 58 * sc + L / 2, p[1] + 2, L / 2, 6.5 * sc, 6.5]], rgba(CLAY if i == 0 else INK, k * (1 - .75 * lose) * (.85 if i == 0 else .28)))


FAN = {   # 岔路口：没被选中的，和它们后面本来会有的话
    2: (T(5, 11.0), T(6), 3, [("个", "人，走了很远的路"), ("只", "猫，不肯睡觉"), ("条", "河，没有名字"), ("一", "年，雪下到了六月"), ("位", "老人，每天写一封信"), ("棵", "树，结的都是话")]),
    3: (T(6, .8), T(6, 4), 4, [("城", "，里面的人说话很轻"), ("桥", "，走到一半的人都停了"), ("岛", "，退潮才看得见"), ("塔", "，顶上住着一个问题"), ("钟", "，每天慢一分钟")]),
}


def fan(cv, t, A):
    sc = float(np.hypot(A[0, 0], A[1, 0]))
    L = A[:, :2]
    for n, (ta, tb, idx, cand) in FAN.items():
        a = float(ss(t, ta, ta + .10))
        if a <= .01 or t > T(8):
            continue
        lose = float(ss(t, tb - .03, tb + .16))
        gone = 1 - float(ss(t, T(6, 10), T(7, 4)))
        x0, y0 = LM + idx * 1.03 * 96 + 14, Y0
        for i, (c, rest) in enumerate(cand):
            m = len(cand)
            ang = (i - (m - 1) / 2) / m * 2.3 + (.13 if i >= m / 2 else -.13) * 1.6
            k = float(ss(t, ta + i * .045, ta + i * .045 + .18))
            R = 150 * (.55 + .45 * k)
            x, y = x0 + np.cos(ang) * R, y0 + np.sin(ang) * R * 1.05
            s = 50 * (1 - .10 * abs(i - (m - 1) / 2))
            al = k * a * mix(.62, .20, lose) * gone
            fl = .75 + .25 * np.sin(t * 15 + i * 1.9) * (1 - lose)
            txt = c + rest
            ids, xs, w = HERO.layout(txt) if all(q in HERO.id for q in txt) else (None, None, None)
            if ids is None:
                HERO.ensure(txt)
                ids, xs, w = HERO.layout(txt)
            size = np.where(np.arange(len(ids)) == 0, s, s * .56)
            adv = np.concatenate([[0], np.cumsum(size[:-1] * .5 + size[1:] * .5)])
            bend = ang * .55
            px = x + adv * np.cos(bend) + s * .4
            py = y + adv * np.sin(bend)
            show = clamp((t - ta - i * .045) * 26 - np.arange(len(ids)) * 1.0)
            q = np.zeros((len(ids), 6), F32)
            q[:, 0], q[:, 1] = L[0, 0] * px + L[0, 1] * py + A[0, 2], L[1, 0] * px + L[1, 1] * py + A[1, 2]
            hh = HERO.ext[ids] * size
            cb, sb = np.cos(bend), np.sin(bend)
            U = L @ np.stack([cb * hh, sb * hh])
            V = L @ np.stack([-sb * hh, cb * hh])
            q[:, 2], q[:, 3], q[:, 4], q[:, 5] = U[0], U[1], V[0], V[1]
            fade = np.concatenate([[1.0], np.linspace(.72, .10, len(ids) - 1)])
            cv.sprites(HERO, ids, q, rgba(INK, al * fl * fade * show), gamma=.8)
            p0, p1 = A @ np.array([x0 - 4, y0, 1]), A @ np.array([x + 2, y, 1])
            s_ = np.linspace(0, 1, 12)[:, None]
            mid = np.array([p0[0] + (p1[0] - p0[0]) * .55, p0[1]]) if abs(A[0, 0]) > abs(A[1, 0]) else np.array([p0[0], p0[1] + (p1[1] - p0[1]) * .55])
            cvp = (1 - s_) ** 2 * p0 + 2 * s_ * (1 - s_) * mid + s_ ** 2 * p1
            cv.strokes([np.concatenate([cvp, np.full((12, 1), 1.3 * sc)], 1).astype(F32)], rgba(INK, al * .55))


def draw_main(cv, cam, t, dark=0.0, a=1.0):
    """讲不完的故事：近处是一行大字，远了就是树里一根发亮的筋。"""
    k = np.flatnonzero(MT <= t)
    if not len(k):
        return
    i = MAIN[k]
    p = TR.sway(TR.p[i], t, float(ss(t, T(8), T(10))))
    age = t - MT[k]
    tc = cam.pos.astype(F32) - p
    tc /= np.linalg.norm(tc, axis=1, keepdims=True)
    T_ = TR.T[i]
    dn = np.cross(T_, tc)
    dn /= np.linalg.norm(dn, axis=1, keepdims=True)
    dist = cam.pos[2] - TR.root[2]
    far = float(ss(np.log(dist), np.log(24), np.log(170)))
    G = HERO if far < .55 else FW
    gid = G.ids([K.TALE[j % len(K.TALE)] for j in k])
    h = (TR.SIZE * (1 + .22 * (1 - ss5(age, 0, .17))) * (1 + 1.25 * far) * G.ext[gid])[:, None].astype(F32)
    q, dep = cam.quads(p, T_ * h, dn * h)
    col = mix(np.broadcast_to(CLAY, (len(k), 3)), INK, (ss(age, .05, .5) * (1 - ss(t, T(6), T(7))))[:, None])
    col = col * mix(1.0, 1.35, dark)
    al = ss(age, -.02, .05) * a
    if far > .1:                                              # 远看给它垫一层影，免得化在树干里
        cv.sprites(G, gid, q * np.array([1, 1, 1.35, 1.35, 1.35, 1.35], F32), rgba(INK * .3, .42 * far * (1 - dark) * al), lod=2.2)
    if dark > .3:
        cv.sprites(G, gid, q * np.array([1, 1, 1.7, 1.7, 1.7, 1.7], F32), rgba(lin("#FF9A66"), .15 * dark * al), lod=3, mode=1)
    cv.sprites(G, gid, q, rgba(col.astype(F32), al), gamma=.72)


# ================================================================ 海与天
DAY = [(T(10, 6), "page"), (T(11, 12), "gold"), (T(13), "gold"), (T(14, 12), "sunset"), (T(15, 8), "sunset"), (T(16, 6), "dusk"), (T(17, 6), "night"), (T(25), "night")]
MOON_XY = (540.0, 560.0)
MOON_R = 278.0


def sun_dir(t):
    el = float(keys(t, (T(10), 22), (T(12), 14), (T(15, 4), 1.2), (T(16, 4), -3.2), (T(16, 14), -7)))
    az = float(keys(t, (T(10), 11.5), (T(16), 9)))
    return dir_of(az, el)


def moon_state(t):
    """从句子末尾那个"。"出发，升到树后面，变成月亮。返回 x, y, 半径, 字填了多少, 亮度。"""
    h = N4["poets"]
    j = len(h.t) - 1
    x0, y0 = h.px[j] - .28 * h.size, h.py[j] + .285 * h.size
    r0 = .115 * h.size
    ta, tb = T(18, 13.4), T(20, 14)
    u = float(ss5(t, ta, tb))
    cx, cy = MOON_XY
    lift = np.sin(np.pi * u) * 120
    x = mix(x0, cx, u ** 1.15) - lift * .9
    y = mix(y0, cy, u)
    r = np.exp(mix(np.log(r0), np.log(MOON_R), float(ss(u, .10, 1.0))))
    fill = float(ss(t, T(19, 6), T(21, 1)))
    return x, y, r, fill, float(ss(t, T(18, 13), T(18, 15.5)))


def moon_light(t):
    return float(ss(t, T(19, 4), T(21, 2)))


# 台词位置
N2 = {"steps": Hero("steps", LM, 1640, 80, out=T(8) - .12, pitch=1.42), "pick": Hero("pick", LM, 1640, 80, out=T(9) - .12, pitch=1.42),
      "grow": Hero("grow", LM, 1640, 80, out=T(10, 10), pitch=1.42)}
N3 = {"words": Hero("words", LM, 268, 98, pitch=1.42, out=T(12) - .12), "yours": Hero("yours", LM, 268, 98, out=T(13) - .12),
      "kinds1": Hero("kinds1", LM, 268, 98, pitch=1.42, out=T(14) - .12), "kinds2": Hero("kinds2", LM, 268, 98, pitch=1.42, out=T(15) - .12),
      "raised": Hero("raised", LM, 268, 98, pitch=1.42, out=T(16, 4), light=False)}
N4 = {"nomoon": Hero("nomoon", LM, 1420, 98, out=T(18) - .12, light=True), "poets": Hero("poets", LM, 1420, 98, out=T(19, 8), light=True),
      "learn": Hero("learn", LM, 1420, 98, out=T(22) - .12, light=True), "home": Hero("home", LM, 1420, 98, out=None, light=True)}
NARR = list(N2.values()) + list(N3.values()) + list(N4.values())
CUR2 = Cursor(NARR)
for _h in list(N3.values()):
    _h.warm = True

SURFACE = [   # 念到哪一样，那一样就从浪里浮上来（时刻, 句子, 屏幕上的高度, 左右, 占屏宽多少）
    (T(13, 0), "想你。其余的，见面再说。", 1500, -.02, .74), (T(13, 5), "盐少许，糖一勺，小火慢炖。", 1300, .03, .60), (T(13, 10), "本院认为，原告的请求，予以支持。", 1710, .0, .84),
    (T(14, 0), "楼上说的不对，我来讲两句。", 1395, -.04, .70), (T(14, 8), "算了，不寄了。", 1590, .02, .62)]


def surface_lines(cv, cam, t, S):
    for t0, tx, sy, ox, wid in SURFACE:
        a = float(ss(t, t0 - .2, t0 + .35) * (1 - ss(t, t0 + 2.1, t0 + 3.4)))
        if a <= .01:
            continue
        ids, xs, w = FW.layout(tx)
        cam0 = world_cam(t0 + 1.0)                            # 定在念到它的那一刻，屏幕上这个高度
        dist = cam0.f * cam0.pos[1] / (sy - cam0.cy)
        z = cam0.pos[2] - dist
        size = wid * W / cam0.f * dist / w
        x = (xs - w / 2) * size + ox * W / cam0.f * dist
        zz = np.full(len(x), z)
        y, dx, dz, sx, sz = W_.surface_y(x, zz, t)
        c = np.polyfit(xs / w, y, 2) if len(x) > 3 else [0, 0, y.mean()]
        yb = np.polyval(c, xs / w)                            # 跟着大浪起伏，不跟着碎浪乱跳
        rise = float(ss5(t, t0 - .2, t0 + .6)) * (1 - .5 * float(ss(t, t0 + 2.0, t0 + 3.4)))
        k = clamp((t - t0 + .2) * 20 - np.arange(len(ids)) * .8)
        p = np.stack([x, yb * .8 + .12 * (y - yb) + size * (-.35 + 1.05 * rise), zz], 1).astype(F32)
        h = (size * FW.ext[ids])[:, None].astype(F32)
        ta = 1.0
        dn = np.array([0, -np.sin(ta), np.cos(ta)], F32)
        sl = np.gradient(yb) / np.gradient(x)
        rt = np.stack([np.ones_like(sl), sl, np.zeros_like(sl)], 1)
        q, dep = cam.quads(p, rt * h, np.broadcast_to(dn, p.shape) * h)
        dark = float(t0 < T(13, 8))                           # 天还亮时用墨色，之后用亮色，中间不换
        glow = mix(lin("#FFF1D6") * 1.35, INK * .62, dark)
        und = mix(S["deep"] * .45, PAPER * .92, dark)
        cv.sprites(FW, ids, q * np.array([1, 1, 1.7, 1.7, 1.7, 1.7], F32), rgba(und, a * k * .55), lod=3.4)
        cv.sprites(FW, ids, q * np.array([1, 1, 1.25, 1.25, 1.25, 1.25], F32), rgba(und, a * k * .60), lod=2.2)
        cv.sprites(FW, ids, q, rgba(glow, a * k), gamma=.75)


FALL_N = 2600


def falling(cv, cam, t, S):
    """没被选中的字，从树上落下来，落进海里。"""
    t0 = T(10, 1) + 11.5 * hash01(np.arange(FALL_N) + .3) ** 1.15
    age = t - t0
    k = np.flatnonzero((age > 0) & (age < 14))
    if not len(k) or t > T(17):
        return
    src = (hash01(k + 7.7) * TR.ln).astype(int)
    p0 = TR.lp[src]
    a = age[k]
    v = 5.5 + 3.5 * hash01(k + 2.2)
    fall = np.minimum(v * a * (1 - np.exp(-a / .8)), p0[:, 1] - .3)
    land = p0[:, 1] - fall < .6
    ph = 6.28 * hash01(k + 4.1)
    p = p0.copy()
    p[:, 1] -= fall
    drift = (6 + 14 * hash01(k + 1.9)) * (1 - np.exp(-a / 5))
    p[:, 0] += drift * .55 + 1.9 * np.sin(a * 1.7 + ph)
    p[:, 2] += drift * 2.2 + 1.5 * np.cos(a * 1.4 + ph)
    rot = ph + a * (1.0 + 1.6 * hash01(k + 3.3)) * np.where(hash01(k + 8.8) > .5, 1, -1)
    tilt = np.cos(a * 2.1 + ph)
    c, s = np.cos(rot)[:, None].astype(F32), np.sin(rot)[:, None].astype(F32)
    h = (TR.ls[src] * 1.18 * FW.ext[TR.lg[src]])[:, None].astype(F32)
    r, u = cam.R[0], cam.R[1]
    q, dep = cam.quads(p.astype(F32), (r * c + u * s) * h, (r * s - u * c) * h * np.maximum(.25, np.abs(tilt))[:, None].astype(F32))
    al = ss(a, 0, .3) * np.where(land, 1 - ss(a, (p0[:, 1] / v) + .8, (p0[:, 1] / v) + 2.6), 1.0) * (1 - ss(t, T(15, 8), T(16, 12)))
    lit = leaf_light(t)
    cv.sprites(FW, TR.lg[src], q, rgba((TR.leaf_color((1, "autumn"))[src] * lit).astype(F32), al * .95), gamma=.8)


def leaf_light(t):
    return keys(t, (T(11), (1, 1, 1)), (T(12, 8), (.96, .86, .74)), (T(14), (.46, .25, .19)), (T(15, 8), (.20, .11, .12)), (T(16, 8), (.16, .11, .14)), (T(17), (.07, .08, .14)))


def draw_sun(cv, cam, t, S):
    d = sun_dir(t)
    a = float(ss(t, T(10, 8), T(11, 12)) * (1 - ss(t, T(16, 2), T(16, 10))))
    if a <= .01:
        return
    p = cam.project((cam.pos + d * 1e5)[None])[0]
    ks = (T(11), T(13), T(14, 8), T(15, 8))
    c = lambda *v: keys(t, *[(k, lin(h) * g) for k, (h, g) in zip(ks, v)]).astype(F32)
    SUN.draw_sun(cv, p[0], p[1], float(keys(t, (T(12), 76), (T(15), 106))), c(("#FFEFC2", 1.7), ("#FFC766", 1.55), ("#FF8A3C", 1.45), ("#FF6A34", 1.35)),
                 c(("#FFFBF0", 2.5), ("#FFF0C8", 2.2), ("#FFDCA0", 1.95), ("#FFC48C", 1.7)), a, spin=.05 * (t - T(12)),
                 glow=c(("#FFE9BC", 1.5), ("#FFCB82", 1.5), ("#FF9A50", 1.5), ("#FF7E44", 1.4)))


def poems(cv, t):
    """诗句从海面升起来，一圈圈绕进月亮。"""
    if t < T(18, 15) or t > T(21, 8):
        return
    mx, my, mr, fill, on = moon_state(t)
    n = len(W_.MOON_LINES)
    for i, line in enumerate(W_.MOON_LINES):
        h1, h2, h3 = float(hash01(i + .1)), float(hash01(i + 5.2)), float(hash01(i + 9.4))
        t0 = T(18, 15) + (T(20, 3) - T(18, 15)) * (i / n) ** .9
        dur = 1.9 + .7 * h1
        ids = FW.ids(line.replace(" ", ""))
        m = len(ids)
        a = (t - t0) / dur - np.arange(m) * (.018 + .004 * h2)
        k = (a > 0) & (a < 1)
        if not k.any():
            continue
        a = a[k]
        x0, y0 = 60 + 960 * h2, 1230 + 560 * h3
        th0 = (h1 * 2 - 1) * 1.2 + np.pi / 2
        turn = (2.4 + 1.6 * h3) * (1 if i % 2 else -1)
        e = ss5(a)
        rr = MOON_R * (1.75 - 1.05 * e) + 30 * np.sin(a * 5 + i)
        ang = th0 + turn * a ** 1.2
        ox, oy = mx + rr * np.cos(ang), my + rr * np.sin(ang) * .92
        b = ss(a, .02, .62)
        x, y = mix(x0 + 60 * np.sin(a * 4 + i), ox, b), mix(y0 - 260 * a, oy, b)
        # 顺着飞的方向写
        ex = 1e-3
        a2 = a + ex
        e2 = ss5(a2)
        rr2 = MOON_R * (1.75 - 1.05 * e2) + 30 * np.sin(a2 * 5 + i)
        ang2 = th0 + turn * a2 ** 1.2
        b2 = ss(a2, .02, .62)
        x2, y2 = mix(x0 + 60 * np.sin(a2 * 4 + i), mx + rr2 * np.cos(ang2), b2), mix(y0 - 260 * a2, my + rr2 * np.sin(ang2) * .92, b2)
        rot = np.arctan2(y2 - y, x2 - x) + np.pi
        rot = np.where(np.cos(rot) < 0, rot + np.pi, rot) * .8
        s = (15 + 9 * h1) * (1 - .45 * e)
        al = ss(a, 0, .12) * (1 - ss(a, .86, 1.0))
        g = ids[k]
        q = upright(x, y, FW.ext[g] * s, rot)
        cv.sprites(FW, g, q * np.array([1, 1, 1.6, 1.6, 1.6, 1.6], F32), rgba(lin("#FFE3AE"), al * .22), lod=2.6, mode=1)
        cv.sprites(FW, g, q, rgba(lin("#FFF0CC") * 1.25, al), gamma=.85)


# "是你们写的"：一圈圈光从海里收回来，顺着根进了树，一直到树梢
RINGS = [T(11, 12), T(12, 1), T(12, 6)]
RING_V = (235.0, 2.1)                                        # 从多远开始收，收多久


def ring_hook(cv, cam, t, S):
    act = [(t - r) / RING_V[1] for r in RINGS]
    if not any(0 < u < 1.05 for u in act):
        return None
    dark = float(S["paper"])
    c = mix(lin("#FFF3D0") * 1.7, CLAY * .92, float(ss(dark, .08, .25)))

    def f(x, z, d, cw, aa):
        r = np.hypot(x, z)
        g = np.zeros(len(x))
        for u in act:
            if 0 < u < 1.05:
                R = RING_V[0] * max(0.0, 1 - u) ** 1.25
                g = np.maximum(g, np.exp(-((r - R) / (2.6 + .060 * R)) ** 2) * ss(u, 0, .12) * (r > 4))
        g = g[:, None].astype(F32)
        return cw * (1 - g) + c * g, clamp(aa + g[:, 0] * .5)
    return f


def tree_pulse(t):
    """树里的那道光：s<0 是根，s>0 往上。"""
    act = [(t - r - RING_V[1] * .86) for r in RINGS]
    if not any(0 < u < 2.2 for u in act):
        return None

    def f(s):
        g = np.zeros(len(s))
        for u in act:
            if 0 < u < 2.2:
                g = np.maximum(g, np.exp(-((s - (-14 + 95 * u)) / 9.0) ** 2) * (1 - ss(u, 1.3, 2.0)))
        return g * .95
    return f


# ================================================================ 总装
def act1(t, cv=None):
    cv = cv or Canvas()
    cam = world_cam(t)
    D = cam.pos[2]
    grown = others_grown(t)
    if t < T(10, 6):                                         # ---- 纸页与树
        A = page_xf(t)
        k = float(1 - ss(np.log(D), np.log(24), np.log(90)))
        paper(cv, a=max(k, .25), ox=-A[0, 2] if t < T(6, 5) else 0, oy=-A[1, 2] if t < T(6, 5) else 0)
        sh = float(ss(t, -.4, .5)) * (1 - float(ss(t, T(6), T(7, 8))))
        if sh > .01:
            LEAVES.cast(cv, t, sh)
        if t < T(6, 6):
            tint = attention(cv, t, A) or {}
            for i, h in enumerate(PAGE):
                pa = 1 - float(ss(t, FADE_PAGE, FADE_PAGE + .8)) * .92
                pa *= 1 - float(ss(t, T(6), T(6, 6)))
                tn = None
                if i in tint:
                    w = np.zeros(len(h.t))
                    for j, v in tint[i].items():
                        w[j] = v
                    tn = mix(np.broadcast_to(INK, (len(w), 3)), CLAY, clamp(w * 1.2)[:, None])
                h.draw(cv, t, pa, tint=tn)
                h.draw_strokes(cv, t, pa * .9)
            bars(cv, t, A)
        fan(cv, t, A)
        if t > G0:
            TR.draw(cv, cam, t, grown=grown, leaves=float(ss(t, T(9, 6), T(10, 5))), wind=float(ss(t, T(8), T(10))), dense=tree_dense(t), late=1.0,
                    roots=float(ss(t, T(8, 2), T(10, 8))))
        draw_main(cv, cam, t)
        tale_strokes(cv, t, A)
        if t > T(10):
            falling(cv, cam, t, None)
        if t < T(7) - .3:
            CUR.draw(cv, t)
        for h in N2.values():
            if h.t0 - .5 < t < h.out + .5:
                h.veil(cv, t, PAPER, .92)
        for h in N2.values():
            h.draw(cv, t)
            h.draw_strokes(cv, t)
        if t >= T(7) - .3:
            CUR2.draw(cv, t, a=float(ss(t, T(7) - .3, T(7) - .1)))
        cv.bloom(.012)
        return cv, dict(vig=.10, grain=.8)

    # ---- 海、天、月
    S = dict(tod_at(t, *DAY))
    sun = sun_dir(t)
    ml = moon_light(t)
    lightdir, S_sea = sun, S
    if t > T(18, 12):
        mx, my, mr, fill, on = moon_state(t)
        lightdir = np.array([(MOON_XY[0] - cam.cx) / cam.f, -(MOON_XY[1] - cam.cy) / cam.f, -1.0], F32)
        lightdir /= np.linalg.norm(lightdir)
        S_sea = dict(S)
        S_sea["glow"] = lin("#FFF0CF") * 1.55 * ml
        S["zen"] = mix(S["zen"], lin("#0B1230"), ml)
        S["hor"] = mix(S["hor"], lin("#22305A"), ml)
        S["mid"] = mix(S["mid"], lin("#131C3E"), ml)
        S_sea.update(zen=S["zen"], mid=S["mid"], hor=S["hor"], ink=mix(S["ink"], lin("#4A5B8C"), ml))
    W_.draw_sky(cv, cam, S, sun, t=t, tight=1500.0)
    draw_sun(cv, cam, t, S)
    above = False
    if t > T(18, 13):                                        # 句号先从字里飞起来，越过海平线以后才算在天上
        mx, my, mr, *_ = moon_state(t)
        above = my + mr < cam.cy + 2 or t > T(20)
        if above:
            draw_moon(cv, t)
    emerge = float(ss(t, T(10, 6), T(11, 10)))
    rise = float(ss(t, T(10, 14), T(12, 10)))
    W_.draw_sea(cv, cam, t, S_sea, lightdir, rise=max(rise, .001), alpha=emerge, row_hook=ring_hook(cv, cam, t, S))
    surface_lines(cv, cam, t, S)
    if t > T(18, 13) and not above:
        draw_moon(cv, t)
    dark = 1 - float(S["paper"])
    ink = mix(INK, mix(lin("#1A0F14"), lin("#0A0D1A"), float(ss(t, T(15), T(17)))), float(ss(t, T(12), T(14))))
    lit = leaf_light(t)
    TR.draw(cv, cam, t, ink=ink, a=mix(.86, .95, float(ss(t, T(10, 6), T(12)))), leaves=1.0, leaf_col=(TR.leaf_color((1, "autumn")) * lit).astype(F32),
            gone=.55 * float(ss(t, T(10, 4), T(16))), roots=float(ss(t, T(8, 2), T(10, 8))), pulse=tree_pulse(t), pulse_col=CLAY)
    draw_main(cv, cam, t, dark)
    falling(cv, cam, t, S)
    poems(cv, t)

    warm = float(ss(t, T(13), T(14, 8)))
    for h_ in N3.values():
        h_.light = h_.t0 > T(14) - .1                        # 按句子定深浅，一句话中途不换色
        h_.color = CREAM if h_.light else INK
        h_.under = .26
    for h_ in N4.values():
        h_.veil(cv, t, S_sea["deep"] * .8, .52 + .20 * ml, soft=95)
    for h_ in NARR:
        h_.draw(cv, t)
        h_.draw_strokes(cv, t)
    CUR2.draw(cv, t, light=dark > .6, glow=float(keys(t, (T(14), .15), (T(16), .30), (T(17), 1.0))))
    cv.bloom(mix(.012, .085, dark), thr=.0)
    return cv, dict(vig=mix(.10, .22, dark), grain=.8)


def draw_moon(cv, t):
    mx, my, mr, fill, on = moon_state(t)
    if on <= .01:
        return
    ring = 1 - float(ss(t, T(19, 8), T(20, 12)))
    base = float(ss(t, T(19, 2), T(20, 14)))
    MO.draw(cv, mx, my, mr, fill=fill, base=base, bright=mix(.55, 1.0, base), spin=.25 * (1 - float(ss(t, T(19), T(24)))) , halo=mix(.25, 1.0, base) * on)
    if ring > .01:                                           # 还是句号的时候：一个空心的圈
        th = np.linspace(0, 2 * np.pi, 49)
        w = max(1.6, mr * mix(.20, .012, float(ss(mr, 12, 200))))
        p = np.stack([mx + np.cos(th) * (mr - w * .5), my + np.sin(th) * (mr - w * .5), np.full(49, w * .5)], 1).astype(F32)
        cv.strokes([p], rgba(lin("#FFEFD0"), .30 * ring * on), soft=14.0, mode=1)
        cv.strokes([p], rgba(lin("#FFF5DF") * 1.2, ring * on))


def tale_strokes(cv, t, A):
    ps, cs = [], []
    sc = float(np.hypot(A[0, 0], A[1, 0]))
    for i, (c, tone, tt) in enumerate(EV[:7]):
        age = t - tt
        if tone is None or age < 0 or age > .9:
            continue
        p = tone_stroke(tone, LM + (i + .5) * 1.03 * 96, Y0 - 78 - 26 * float(ss(age, .25, .8)), 55, 25, 3.0, max(.12, clamp(age / .25)))
        x, y = p[:, 0].copy(), p[:, 1].copy()
        p[:, 0], p[:, 1] = A[0, 0] * x + A[0, 1] * y + A[0, 2], A[1, 0] * x + A[1, 1] * y + A[1, 2]
        p[:, 2] *= sc
        ps.append(p)
        cs.append(np.append(CLAY, .9 * (1 - float(ss(age, .3, .8)))))
    if ps:
        cv.strokes(ps, np.array(cs, F32))
