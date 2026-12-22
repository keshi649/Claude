"""用字搭的世界：树在原点，海在 y=0，镜头从 +z 往 -z 看，太阳和月亮都从树后面升起来。"""
import numpy as np
import score as K
from gfx import *

TXT = corpus()
TREE_LINES = TXT["树"]
SEA_LINES = TXT["海"]
MOON_LINES = TXT["月"]
SUN_LINES = TXT["日"]
WORDS = list(WORD_FONT)
_all = "".join(TREE_LINES + SEA_LINES + MOON_LINES + SUN_LINES) + K.TALE + "·，。、；：？！…—“”（）.,'!?-" + "".join(s.text for s in K.SYLS)
FW = Glyphs("world", sorted(set(_all) - {" "}), WORDS)


# ================================================================ 天色
def tod(**kw):
    d = {k: (lin(v) if isinstance(v, str) else np.asarray(v, F32)) for k, v in kw.items()}
    return d


# zen/mid/hor 天顶到天边；glow 日月周围的光；deep 水色；ink 海面上字的底色；paper 像不像一张纸；star 星星
TOD = {
    "page":   tod(zen="#F4F0E7", mid="#F4F0E7", hor="#F4F0E7", glow=(0, 0, 0), wide=(0, 0, 0), deep="#F4F0E7", ink="#1D1916", paper=1.0, star=0.0, spec=0.0),
    "gold":   tod(zen="#EADFCB", mid="#F6DDB0", hor="#FBC981", glow=(1.9, 1.15, .42), wide=(.34, .17, .04), deep="#B98F63", ink="#2A1C14", paper=.42, star=0.0, spec=1.0),
    "sunset": tod(zen="#5C5877", mid="#C9775C", hor="#F58F48", glow=(3.0, 1.15, .28), wide=(.55, .17, .03), deep="#2B2236", ink="#E9A67A", paper=.0, star=0.0, spec=2.0),
    "dusk":   tod(zen="#1A2140", mid="#3E3557", hor="#A2553F", glow=(.9, .28, .08), wide=(.12, .04, .02), deep="#0E1122", ink="#7C6E86", paper=.0, star=.35, spec=1.0),
    "night":  tod(zen="#070A17", mid="#0C1226", hor="#182242", glow=(0, 0, 0), wide=(0, 0, 0), deep="#05070F", ink="#3C4A70", paper=.0, star=1.0, spec=1.0),
    "predawn": tod(zen="#0E1430", mid="#33305C", hor="#C0607A", glow=(1.1, .38, .22), wide=(.16, .06, .05), deep="#0B0E22", ink="#8078AC", paper=.0, star=.7, spec=1.2),
    "dawn":   tod(zen="#4C6CA6", mid="#D9929A", hor="#FFB765", glow=(3.0, 1.35, .42), wide=(.30, .13, .035), deep="#26305A", ink="#F2C39A", paper=.0, star=0.0, spec=2.2),
    "morning": tod(zen="#A9CBE6", mid="#F3DCC4", hor="#FFE7B4", glow=(2.4, 1.7, .85), wide=(.34, .24, .11), deep="#6E98B4", ink="#FFF6E2", paper=.10, star=0.0, spec=2.0),
}


def tod_mix(*kv):
    """kv: (权重, 名字)…"""
    s = sum(w for w, _ in kv)
    return {k: sum(TOD[n][k] * (w / s) for w, n in kv) for k in TOD["page"]}


def tod_at(t, *kv):
    """(时刻, 名字) 关键帧之间平滑过渡"""
    if t <= kv[0][0]:
        return TOD[kv[0][1]]
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t <= b:
            u = float(ss(t, a, b))
            return tod_mix((1 - u + 1e-9, x), (u + 1e-9, y))
    return TOD[kv[-1][1]]


def dir_of(az, el):
    """方位角（向右为正）、仰角，度 -> 方向。0 度方位就是镜头正对的 -z。"""
    a, e = np.radians(az), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)], F32)


def sky(d, S, sun, tight=900.0):
    """方向 (…,3) -> 颜色。sun 是日或月的方向。"""
    e = np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1)))[..., None]
    c = mix(S["hor"], S["mid"], 1 - np.exp(-np.maximum(e, 0) / 7.0))
    c = mix(c, S["zen"], ss(e, 6, 46).astype(F32))
    q = np.maximum(1 - (d @ sun), 0)[..., None]
    c = c + S["glow"] * np.exp(-q * tight) + S["wide"] * (np.exp(-q * 55) + .45 * np.exp(-q * 9))
    return c.astype(F32)


def draw_sky(cv, cam, S, sun, stars=True, t=0.0, tight=900.0):
    h, w = 120, 68
    X, Y = np.meshgrid((np.arange(w) + .5) * cv.w / w, (np.arange(h) + .5) * cv.h / h)
    v = np.stack([(X - cam.cx) / cam.f, -(Y - cam.cy) / cam.f, np.ones_like(X)], -1).astype(F32) @ cam.R
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    c = sky(v, S, sun, tight)
    cv.b[..., :3] = cv2.resize(c, (cv.w, cv.h), interpolation=cv2.INTER_CUBIC)
    cv.b[..., 3] = 1
    if stars and float(S["star"]) > .01:
        draw_stars(cv, cam, float(S["star"]), t)


_r = np.random.default_rng(12)
_ns = 1500
STAR_DIR = np.stack([dir_of(a, e) for a, e in zip(_r.uniform(-60, 60, _ns), np.degrees(np.arcsin(_r.uniform(.01, .95, _ns))))])
STAR_MAG = _r.pareto(2.2, _ns) + .25
STAR_GID = FW.ids(_r.choice(list("，。、；·：·，。！？·"), _ns))      # 星星是标点


def draw_stars(cv, cam, a, t):
    p = cam.project(cam.pos.astype(F32) + STAR_DIR * 1e5)
    s = np.minimum(3.2 + 3.4 * STAR_MAG, 17)
    tw = .72 + .28 * np.sin(t * (1.3 + 2.5 * hash01(np.arange(_ns))) + 6.28 * hash01(np.arange(_ns) + .5))
    b = np.minimum(.30 + .55 * STAR_MAG, 2.4) * tw * a
    ok = p[:, 2] > 0
    if not ok.any():
        return
    col = mix(lin("#BFD0FF"), lin("#FFE9C4"), hash01(np.arange(_ns) + 9.0)[:, None]).astype(F32) * b[:, None]
    # 标点本来偏在格子左下角，挪回中心
    cv.sprites(FW, STAR_GID[ok], upright(p[ok, 0] + s[ok] * .25, p[ok, 1] - s[ok] * .3, s[ok]), rgba(col[ok].astype(F32), 1.0), mode=1)


# ================================================================ 海
class SeaText:
    """把语料排成一根极长的横幅，每一行海浪取其中一段。"""

    def __init__(self, lines, seed=1, words=True):
        r = np.random.default_rng(seed)
        items = [l + "　" for l in lines] + [w + "　" for w in WORDS if words]
        r.shuffle(items)
        ids, pos, pen = [], [], 0.0
        for it in items:
            if it[:-1] in WORDS:
                i = FW.id[it[:-1]]
                ids.append(i)
                pos.append(pen + FW.adv[i] / 2)
                pen += float(FW.adv[i]) + 1.2
                continue
            a, x, w = FW.layout(it[:-1])
            ids += list(a)
            pos += list(x + pen)
            pen += w + 1.2
        self.ids, self.pos, self.len = np.array(ids, np.int32), np.array(pos, np.float64), pen

    def slice(self, x0, x1, shift):
        """em 坐标 [x0,x1) 里的字"""
        a = (x0 + shift) % self.len
        b = a + (x1 - x0)
        i, j = np.searchsorted(self.pos, [a, min(b, self.len)])
        ids, xs = self.ids[i:j], self.pos[i:j] - a + x0
        if b > self.len:
            j = np.searchsorted(self.pos, b - self.len)
            ids = np.concatenate([ids, self.ids[:j]])
            xs = np.concatenate([xs, self.pos[:j] + self.len - a + x0])
        return ids, xs


SEA = SeaText(SEA_LINES)
OCEAN = Ocean(seed=3, amp=1.0, tiles=((210.0, 256, .60), (47.0, 256, .20)))


def water(nx, ny, nz, V, S, sun, spec_k):
    """V 是从镜头指向水面的单位向量。返回水体颜色和"字该有多亮"。"""
    N = np.stack([nx, ny, nz], -1)
    c = -(V * N).sum(-1)
    R = V + 2 * c[..., None] * N
    R[..., 1] = np.abs(R[..., 1])
    F = .03 + .97 * np.clip(1 - np.abs(c), 0, 1) ** 5
    refl = sky(R, {**S, "glow": S["glow"] * (.10 if spec_k == 0 else .25)}, sun, 40.0)
    q = np.maximum(1 - R @ sun, 0)
    g = np.exp(-q * 60.0) if spec_k == 0 else np.exp(-q * 170.0) + .20 * np.exp(-q * 30.0)
    return refl, F, g


def draw_sea(cv, cam, t, S, sun, amp=1.0, rise=1.0, sunlit=(1, 1, 1), row_hook=None, tilt=.62, alpha=1.0, near=None, body=1.0, choppy=1.0,
             fold=None):
    """rise 0..1：浪从平整的纸面长起来的程度。fold: 把海面绕镜头前的一条线竖起来（频谱图 -> 海）。"""
    oc = OCEAN.at(t)
    h = float(cam.pos[1])
    tanx = max(cam.cx, W - cam.cx) / cam.f
    znear = near or max(3.0, h * cam.f / max(80.0, H * 1.12 - cam.cy) * .80)
    zfar = 9000.0
    k = np.float32(amp * rise)
    sunlit = np.asarray(sunlit, F32)
    papr = float(S["paper"])
    L1 = np.array([-.55, .75, .36], F32)
    L1 /= np.linalg.norm(L1)

    def surf(x, z, d):
        fd = 1 - ss(d, 90, 380)
        far = 1 / (1 + (d / 900.0) ** 2)
        y, dx, dz, sx, sz = oc.sample(x, z, fd)
        y, dx, dz, sx, sz = y * k, dx * k * choppy, dz * k * choppy, sx * k * far, sz * k * far
        n = 1 / np.sqrt(1 + sx * sx + sz * sz)
        return x + dx, y, z + dz, -sx * n, n, -sz * n, sx, sz

    # ---- 水体网格
    zb = cv.depth()
    if body > 0:
        R_, C_ = 260, 150
        d = znear * (zfar / znear) ** np.linspace(0, 1, R_, dtype=np.float64)
        u = np.linspace(-1, 1, C_)
        D = np.repeat(d[:, None], C_, 1)
        X = cam.pos[0] + D * tanx * 1.25 * u[None]
        Z = cam.pos[2] - D
        px, py, pz, nx, ny, nz, _, _ = surf(X, Z, D)
        pw = np.stack([px, py, pz], -1).astype(F32)
        V = pw - cam.pos.astype(F32)
        V /= np.linalg.norm(V, axis=-1, keepdims=True)
        refl, F, g = water(nx, ny, nz, V, S, sun, 0)
        c = S["deep"] * (1 - F[..., None]) + refl * F[..., None] + S["glow"] * sunlit * (g[..., None] * .045 * float(S["spec"]))
        if papr > 0:
            sh = (np.stack([nx, ny, nz], -1) @ L1)
            pc = PAPER * (.80 + .20 * np.clip(sh / L1[1], 0, 1.25))[..., None]
            c = mix(c, pc, papr)
        fog = ss(D, 1500, zfar)[..., None].astype(F32)
        hor = sky(np.broadcast_to(np.array([0, 0.004, -1], F32), pw.shape), S, sun)
        c = mix(c, hor, fog)
        s = cam.project(pw)
        iz = np.where(s[..., 2] > 0, 1 / np.maximum(s[..., 2], 1e-3), 0)
        if alpha < 1:
            c = mix(np.broadcast_to(PAPER, c.shape), c, alpha)
        cv.grid(s[..., 0], s[..., 1], iz, np.maximum(c, 0))

    # ---- 一行行的字
    dz0 = 1.22
    rows = []
    fh = cam.f * h
    # 行距翻倍的层级：让屏幕上的行距保持在 7 像素左右
    z0, z1 = cam.pos[2] - zfar * .55, cam.pos[2] - znear * .8
    lev = 0
    seen_from = z1
    while lev < 14:
        step = dz0 * 2 ** lev
        # 这一层要画到多远：行距投影 fh*step/d^2 = 7
        dm = np.sqrt(fh * step / 5.2)
        lo = max(z0, cam.pos[2] - dm)
        ks = np.arange(np.ceil(lo / step), np.floor(seen_from / step) + 1)
        if lev:
            ks = ks[np.mod(ks, 1) == 0]
        for kk in ks:
            rows.append((kk * step, lev))
        seen_from = np.nextafter(lo, -1e9)
        lev += 1
        if lo <= z0:
            break
    rows.sort()
    G_, X_, Z_, D_, SZ_, A_ = [], [], [], [], [], []
    for z, lev in rows:
        d = cam.pos[2] - z
        if d < znear * .8:
            continue
        step = dz0 * 2 ** lev
        # 行的淡入：离开本层范围的奇数行淡掉
        dm0 = np.sqrt(fh * step / 5.2)
        ki = int(round(z / step))
        a = 1.0
        if ki % 2:
            a = 1 - float(ss(d, dm0 * .72, dm0))
        n = max(0.0, np.log2(d * 9.0 / (.86 * cam.f)))
        n0, fr = int(n), n - int(n)
        for lv_, wa in ((n0, 1 - ss(fr, .7, 1)), (n0 + 1, ss(fr, .7, 1))):
            wa = float(wa) * a
            if wa < .02:
                continue
            g = .86 * 2 ** lv_
            half = d * tanx * 1.12 + 2 * g
            ids, xs = SEA.slice((cam.pos[0] - half) / g, (cam.pos[0] + half) / g, float(hash01(round(z / dz0) * .731 + lv_ * 13.1)) * SEA.len)
            m = len(ids)
            G_.append(ids)
            X_.append(xs * g)
            Z_.append(np.full(m, z))
            D_.append(np.full(m, d))
            SZ_.append(np.full(m, g))
            A_.append(np.full(m, wa))
    gid = np.concatenate(G_)
    x, z, d, g, a = (np.concatenate(q) for q in (X_, Z_, D_, SZ_, A_))
    px, py, pz, nx, ny, nz, sx, sz = surf(x, z, d)
    ta = tilt * float(ss(rise, 0, .6))
    dn = np.stack([np.zeros_like(px), sz, np.ones_like(px)], -1).astype(F32)
    dn /= np.linalg.norm(dn, axis=1, keepdims=True)
    dn = dn * np.cos(ta) + np.array([0, -1, 0], F32) * np.sin(ta)
    rt = np.stack([np.ones_like(px), sx, np.zeros_like(px)], -1).astype(F32)
    rt /= np.linalg.norm(rt, axis=1, keepdims=True)
    hs = (g * FW.ext[gid]).astype(F32)[:, None]
    pw = np.stack([px, py + .34 * g * np.sin(ta) + .05 * g, pz], -1).astype(F32)
    q, dep = cam.quads(pw, rt * hs, dn * hs)
    V = pw - cam.pos.astype(F32)
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    refl, F, gl = water(nx, ny, nz, V, S, sun, 1)
    cw = S["ink"] * (.55 + .75 * np.clip(ny - .55 * nz, 0, 2))[:, None] * .55 + refl * .42 + S["glow"] * sunlit * (gl[:, None] * 1.25 * float(S["spec"]))
    aa = a * (.80 + .2 * hash01(x * .37 + z))
    if papr > 0:
        cw = mix(cw, np.broadcast_to(INK, cw.shape), papr)
    fogk = ss(d, 1200, zfar * .5)
    aa = aa * (1 - .85 * fogk) * alpha
    if near:
        aa = aa * ss(d, znear * .8, znear * 1.2)
    if row_hook is not None:
        cw, aa = row_hook(x, z, d, cw, aa)
    cv.sprites(FW, gid, q, rgba(np.maximum(cw, 0).astype(F32), aa), iz=1 / dep, zbias=.035, gamma=.85)
    return len(gid)


def surface_y(x, z, t, amp=1.0):
    y, dx, dz, sx, sz = OCEAN.at(t).sample(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)))
    return y * amp, dx * amp, dz * amp, sx * amp, sz * amp


# ================================================================ 树
class Tree:
    """一捆从同一个开头出发的句子。越往上，分得越开。"""
    SIZE = .62
    RING = 40

    def __init__(self, n=340, seed=8):
        r = np.random.default_rng(seed)
        self.n = n
        kr = .200
        # 初始截面：最外一圈排得匀匀的（近看能一行行读），里面是葵花籽排布
        i = np.arange(n) + .5
        rad, th = kr * np.sqrt(i), i * 2.39996
        nr = self.RING
        rad[n - nr:], th[n - nr:] = kr * np.sqrt(n), 2 * np.pi * (np.arange(nr) + .25 * 0) / nr
        rad[:n - nr] *= .93
        off = np.stack([rad * np.cos(th), rad * np.sin(th)], 1)
        paths = [[] for _ in range(n)]
        norms = [[] for _ in range(n)]
        up = np.array([0, 1.0, 0])
        stack = [(np.arange(n), np.zeros(3), up.copy(), up.copy(), np.array([1.0, 0, 0]), off, 0.0, 0)]
        step = .8
        while stack:
            ids, pos, T_, D_, N_, off, s, lev = stack.pop()
            m = len(ids)
            tgt = off - off.mean(0)
            rr = np.sqrt((tgt ** 2).sum(1).mean()) + 1e-6
            tgt = tgt * (kr * np.sqrt(m) * .72 / rr) if m > 1 else tgt * 0
            L = 27.0 if lev == 0 else (r.uniform(5, 11) if m == 1 else r.uniform(.8, 1.25) * (3.4 + 13.0 * (m / n) ** .40))
            K_ = max(3, int(L / step))
            bend = r.normal(0, 1, 3) * (.004 if lev == 0 else .022)
            for j in range(K_):
                u = float(ss((j + 1) / K_))
                calm = float(ss(s, 13, 22))
                turn = .10 + .10 * (1 - m / n)                       # 细枝转得快，粗枝转得慢
                T_ = T_ + (D_ - T_) * turn + calm * (bend + r.normal(0, .020, 3)) + up * .010
                T_[0] -= .0011 * calm * np.sign(pos[0]) * max(0, abs(pos[0]) - 20)   # 别长出画外
                if T_[1] < .10 and m > 2:
                    T_[1] += .06
                T_ /= np.linalg.norm(T_)
                N_ = N_ - (N_ @ T_) * T_
                N_ /= np.linalg.norm(N_)
                B_ = np.cross(T_, N_)
                pos = pos + T_ * step
                s += step
                o = mix(off, tgt, u)
                flare = 1 + .55 * np.exp(-s / 6.0) if lev == 0 else 1
                pts = pos + (o[:, :1] * N_ + o[:, 1:] * B_) * flare
                ro = np.linalg.norm(o, axis=1)
                nn = (o[:, :1] * N_ + o[:, 1:] * B_) / (ro[:, None] + 1e-6)
                ee = ro / (ro.max() + 1e-6) if m > 2 else np.ones(m)
                for q, p, a_, e_ in zip(ids, pts, nn, ee):
                    paths[q].append(p)
                    norms[q].append((*a_, e_))
            if m == 1 or s > 125:
                continue
            f = np.clip(r.beta(3.4, 3.4), .26, .74)
            # 分叉方向：大体摊在画面里，前后也有一些；偏向能把树冠补圆的那边
            side = -np.sign(pos[0]) if r.random() < min(.8, abs(pos[0]) / 40) else r.choice([-1, 1])
            ax = np.array([1.0, 0, 0]) * side + np.array([0, 0, 1.0]) * r.normal(0, .60)
            c2 = np.array([ax @ N_, ax @ B_])
            c2 /= np.linalg.norm(c2) + 1e-9
            order = np.argsort(tgt @ c2)
            k = int(np.clip(round(f * m), 1, m - 1))
            A, B = order[:k], order[k:]
            spl = c2[0] * N_ + c2[1] * B_
            tot = np.radians(r.uniform(50, 74) if lev < 3 else r.uniform(38, 70))
            for grp, sg, sh in ((A, -1, len(A) / m), (B, 1, len(B) / m)):
                an = tot * (1 - sh) ** .8 * sg
                D2 = T_ * np.cos(an) + spl * np.sin(an) + up * .16
                D2 /= np.linalg.norm(D2)
                cen = tgt[grp].mean(0)
                p2 = pos + cen[0] * N_ + cen[1] * B_
                stack.append((ids[grp], p2, T_.copy(), D2, N_.copy(), tgt[grp] - cen, s, lev + 1))
        # 选中的那条：从根部正前方出发，一直通到树顶
        rt = np.array([p[2] for p in paths])
        tp = np.array([p[-1] for p in paths])
        front = (np.arange(n) >= n - nr) & (rt[:, 2] > .955 * rt[:, 2].max())
        self.main = int(np.argmax(np.where(front, tp[:, 1] - .35 * np.abs(tp[:, 0]), -1e9)))
        mid = int(np.argmin(np.where(front, np.abs(rt[:, 0]), 1e9)))
        if mid != self.main:
            a_, b_, na, nb_ = (np.array(v) for v in (paths[self.main], paths[mid], norms[self.main], norms[mid]))
            k = int(24 / step)
            w = ss(np.arange(k) * step, 13, 23)[:, None]
            paths[self.main][:k], paths[mid][:k] = list(mix(b_[:k], a_[:k], w)), list(mix(a_[:k], b_[:k], w))
            norms[self.main][:k], norms[mid][:k] = list(mix(nb_[:k], na[:k], w)), list(mix(na[:k], nb_[:k], w))
        # 排字
        pool = [l for l in TREE_LINES]
        pos_, tan_, gid_, sid_, s_, nor_ = [], [], [], [], [], []
        self.tip = []
        self.n0 = np.array([a[0][:3] for a in norms])
        sp = self.SIZE * 1.03
        for q in range(n):
            p = np.array(paths[q])
            p = np.vstack([p[0] + (p[0] - p[1]) * (p[0][1] / max(.1, p[1][1] - p[0][1])), p])
            nq = np.array(norms[q])
            nq = np.vstack([nq[:1], nq])
            if q == self.main:
                self.root = p[0].copy()
                m_ = ss(np.arange(len(p)) * step, 13, 24)[:, None]
                p = np.where(np.arange(3) == 1, p, mix(np.broadcast_to(p[0], p.shape), p, m_))   # 开头一段笔直
            seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
            cs = np.concatenate([[0], np.cumsum(seg)])
            q_sp = sp * (1 if q == self.main else r.uniform(.965, 1.035))  # 根部的字是对齐的，越往上越错开
            m = int(cs[-1] / q_sp)
            ss_ = (np.arange(m) + .5) * q_sp
            P_ = np.stack([np.interp(ss_, cs, p[:, a]) for a in range(3)], 1)
            T2 = np.stack([np.interp(ss_ + .6, cs, p[:, a]) for a in range(3)], 1) - np.stack([np.interp(ss_ - .6, cs, p[:, a]) for a in range(3)], 1)
            T2 /= np.linalg.norm(T2, axis=1, keepdims=True) + 1e-9
            if q == self.main:
                tx = K.TALE * 12
            else:
                tx = pool[(q * 7) % len(pool)]
                while len(tx) < m:
                    tx += pool[r.integers(len(pool))][3:]
            pos_.append(P_)
            nor_.append(np.stack([np.interp(ss_, cs, nq[:, a]) for a in range(4)], 1))
            tan_.append(T2)
            gid_.append(FW.ids(tx[:m]))
            sid_.append(np.full(m, q))
            s_.append(ss_)
            self.tip.append((P_[-1], T2[-1], P_[max(0, m - 12):]))
        self.p, self.T = np.concatenate(pos_).astype(F32), np.concatenate(tan_).astype(F32)
        self.g, self.sid, self.s = np.concatenate(gid_), np.concatenate(sid_), np.concatenate(s_).astype(F32)
        self.is_main = self.sid == self.main
        nor = np.concatenate(nor_)
        self.nor = (nor[:, :3] / (np.linalg.norm(nor[:, :3], axis=1, keepdims=True) + 1e-6)).astype(F32)
        self.skin = ss(nor[:, 3], .86, .97).astype(F32)            # 1 = 贴着树皮
        dang = np.arccos(np.clip(self.n0 @ self.n0[self.main], -1, 1))
        self.late = (dang / np.pi)[self.sid].astype(F32)          # 离选中的那条越远，写得越晚
        self.jit = r.random(n)[self.sid].astype(F32)
        # 叶子：也是字，长在梢头
        lp = []
        for q, (a, tn, last) in enumerate(self.tip):
            k = r.integers(34, 56)
            b = last[r.integers(0, len(last), k)]
            lp.append(b + r.normal(0, 1, (k, 3)) * np.array([2.1, 1.7, 2.1]) * r.uniform(.4, 1.35, (k, 1)))
        self.lp = np.concatenate(lp).astype(F32)
        self.lp = self.lp[self.lp[:, 1] > 26 + r.normal(0, 2, len(self.lp))]
        self.ln = len(self.lp)
        ch = [c for l in TREE_LINES for c in l[3:] if c not in "，。"]
        self.lg = FW.ids(r.choice(ch, self.ln))
        self.ls = r.uniform(.66, 1.20, self.ln).astype(F32)
        self.lrot = r.uniform(-.7, .7, self.ln).astype(F32)
        self.lh = r.random(self.ln).astype(F32)
        self.lt = r.random(self.ln).astype(F32)
        self.smax = float(self.s.max())
        self.top = float(self.p[:, 1].max())
        self._roots(r)

    def _roots(self, r, n=120):
        """根：从海里来的句子，一条条汇进树干。"""
        P_, T__, G_, S_, A_ = [], [], [], [], []
        R0 = .200 * np.sqrt(self.n)
        for k in range(n):
            ph = 2 * np.pi * (k + r.uniform(-.4, .4)) / n
            y0, L = r.uniform(2.0, 8.5), r.uniform(5, 13) * (1.9 if k % 5 == 0 else 1.0)
            m = 60
            u = np.linspace(0, 1, m)
            a = np.clip(u * (y0 + L) / (y0 * 1.25), 0, 1)          # 先贴着树干往下
            b = np.clip((u * (y0 + L) - y0 * 1.05) / L, 0, 1)      # 再摊开
            y = y0 * (1 - a) ** 1.7 + .30 - .75 * b ** 1.5
            rad = R0 * (1 + .55 * np.exp(-np.maximum(y, 0) / 6.0)) + .25 + 1.1 * a ** 3 + L * b
            w = ph + np.cumsum(r.normal(0, .035, m)) * b
            p = np.stack([rad * np.cos(w), y, rad * np.sin(w)], 1)
            cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
            q = np.arange(self.SIZE / 2, cs[-1], self.SIZE * 1.02)
            pq = np.stack([np.interp(q, cs, p[:, j]) for j in range(3)], 1)
            tq = np.gradient(pq, axis=0)
            tq /= np.linalg.norm(tq, axis=1, keepdims=True) + 1e-9
            if np.cos(ph) < 0:
                tq = -tq
            tx = [c for c in SEA_LINES[(k * 5) % len(SEA_LINES)] + "　" if c in FW.id]
            tx = (tx * (len(q) // len(tx) + 1))[:len(q)]
            if np.cos(ph) < 0:
                tx = tx[::-1]
            P_.append(pq)
            T__.append(tq)
            G_.append(FW.ids(tx))
            S_.append(q)
            A_.append(1 - ss(q / cs[-1], .45, 1.0) * .9)
        self.rp, self.rT = np.concatenate(P_).astype(F32), np.concatenate(T__).astype(F32)
        self.rg, self.rs, self.ra = np.concatenate(G_), np.concatenate(S_).astype(F32), np.concatenate(A_).astype(F32)

    LEAF = {
        "autumn": [lin(c) for c in ("#D9942F", "#E0A93E", "#D97757", "#B9502F", "#C77B2B", "#A98A3C")],
        "night": [lin(c) for c in ("#1B2136", "#232A44", "#161B2E", "#2A2F4B", "#1B2136", "#20263F")],
        "spring": [lin(c) for c in ("#F2909F", "#F9BCC4", "#E56F82", "#FFE6E2", "#F7A6AE", "#B9CB82")],
    }

    def leaf_color(self, *kv):
        i = (self.lh * 6).astype(int) % 6
        return sum(w * np.stack(self.LEAF[n])[i] for w, n in kv).astype(F32)

    def sway(self, p, t, amt=1.0):
        """风：越高越晃"""
        k = (np.maximum(p[:, 1], 0) / 90.0) ** 1.6 * amt
        a = np.sin(t * .9 + p[:, 1] * .035) * .9 + np.sin(t * 1.7 + p[:, 0] * .09 + p[:, 1] * .05) * .45
        b = np.sin(t * .7 + p[:, 2] * .05 + 1.3) * .6
        o = p.copy()
        o[:, 0] += (k * a).astype(F32)
        o[:, 2] += (k * b).astype(F32)
        return o

    def draw(self, cv, cam, t, grown=1e9, ink=INK, a=.86, wind=1.0, leaves=0.0, leaf_col=None, front=3.0, gone=None, dense=1.0, roots=1.0,
             late=0.0, pulse=None, pulse_col=None):
        """dense 0: 只画树皮上朝着镜头的那些行，字贴着圆柱面；1: 整捆都画，密成一棵树。main 那条由别处画。"""
        p = self.sway(self.p, t, wind)
        vis = clamp((grown - self.s - late * (self.late * 9.0 + self.jit * 2.0)) / front) * ~self.is_main
        tc = cam.pos.astype(F32) - p
        tc /= np.linalg.norm(tc, axis=1, keepdims=True)
        if dense < 1:
            fc = (self.nor * tc).sum(1)
            near = self.skin * ss(fc, .02, .30)
            vis = vis * mix(near, 1.0, dense)
            nb = mix(self.nor, tc, dense)
        else:
            nb = tc
        keep = vis > .01
        dn = np.cross(self.T, nb)
        dn /= np.linalg.norm(dn, axis=1, keepdims=True) + 1e-6
        o = np.flatnonzero(keep)
        o = o[np.argsort(self.p[o, 2], kind="stable")]
        h = (self.SIZE * FW.ext[self.g[o]])[:, None]
        q, dep = cam.quads(p[o], self.T[o] * h, dn[o] * h)
        zf = mix(1.0, clamp(.62 + .38 * (self.p[o, 2] + 14) / 28), dense)      # 靠后的淡一点
        base = np.broadcast_to(np.asarray(ink, F32), (len(o), 3)).copy()
        if pulse is not None:
            base = mix(base, np.asarray(pulse_col, F32), pulse(self.s[o])[:, None].astype(F32))
        cv.sprites(FW, self.g[o], q, rgba(base, vis[o] * a * zf), gamma=mix(.75, .8, dense))
        if roots > 0:
            L = float(self.rs.max())
            v = clamp((roots * (L + 4) - self.rs) / 4) * self.ra
            k = np.flatnonzero(v > .01)
            k = k[np.argsort(self.rp[k, 2], kind="stable")]
            tc = cam.pos.astype(F32) - self.rp[k]
            tc[:, 1] += 60                                            # 贴着水面的字朝上翻一点，不然太薄
            tc /= np.linalg.norm(tc, axis=1, keepdims=True)
            dn = np.cross(self.rT[k], tc)
            dn /= np.linalg.norm(dn, axis=1, keepdims=True) + 1e-6
            h = (self.SIZE * 1.05 * FW.ext[self.rg[k]])[:, None]
            q, _ = cam.quads(self.rp[k], self.rT[k] * h, dn * h)
            base = np.broadcast_to(np.asarray(ink, F32), (len(k), 3)).copy()
            if pulse is not None:
                base = mix(base, np.asarray(pulse_col, F32), pulse(-self.rs[k])[:, None].astype(F32))
            cv.sprites(FW, self.rg[k], q, rgba(base, v[k] * a), gamma=.8)
        if leaves > 0:
            self.draw_leaves(cv, cam, t, leaves, leaf_col, wind, gone, grown)

    def draw_leaves(self, cv, cam, t, amt, col, wind, gone=None, grown=1e9):
        p = self.sway(self.lp, t, wind * 1.1)
        k = clamp(amt * 1.35 - self.lt * .35)
        if gone is not None:
            k = k * (self.lh * 1.0 > gone)
        k = k * clamp((grown - 60) / 40)
        o = np.flatnonzero(k > .02)
        if not len(o):
            return
        o = o[np.argsort(self.lp[o, 2], kind="stable")]
        p = p[o]
        rot = self.lrot[o] + .28 * np.sin(t * (1.4 + self.lt[o]) + 9 * self.lh[o])
        r, u = cam.R[0], cam.R[1]
        h = (self.ls[o] * out_back(k[o]) * FW.ext[self.lg[o]]).astype(F32)[:, None]
        c, s = np.cos(rot)[:, None].astype(F32), np.sin(rot)[:, None].astype(F32)
        q, dep = cam.quads(p, (r * c + u * s) * h, (r * s - u * c) * h)
        cc = (self.leaf_color((1, "autumn")) if col is None else col)
        cc = cc[o] if cc.ndim == 2 else np.broadcast_to(cc, (len(o), 3))
        z = clamp(.70 + .30 * (self.lp[o, 2] + 16) / 32)[:, None]
        cv.sprites(FW, self.lg[o], q, rgba((cc * z).astype(F32), .92 * clamp(k[o] * 2)), gamma=.8)


# ================================================================ 月亮
def lunar_albedo(lon, lat):
    """凭读过的月面图写的反照率：几片暗的"海"，第谷和哥白尼的亮斑。度。"""
    a = np.full(np.shape(lon), .93)
    wx = wy = 0.0
    for i, (kx, ky, am) in enumerate(((.071, .052, 2.2), (.13, -.11, 1.9), (.21, .19, 1.5), (-.37, .31, 1.0), (.61, .55, .6), (.95, -.88, .4))):
        wx = wx + am * np.sin(lon * kx + lat * ky + 1.7 * i)
        wy = wy + am * np.sin(lat * kx * 1.13 - lon * ky + 2.9 * i + .6)
    lon0, lat0 = lon, lat
    lon, lat = lon + wx, lat + wy
    cl = np.cos(np.radians(lat))
    for x, y, rx, ry, k in ((-17, 34, 21, 18, .34), (-52, 22, 19, 26, .30), (-42, 2, 21, 17, .28), (18, 27, 13, 12, .36), (32, 8, 18, 13, .38),
                            (59, 17, 8.5, 7.5, .42), (51, -7, 11, 15, .33), (35, -15, 7.5, 8, .30), (-15, -20, 15, 11, .30), (-39, -24, 8.5, 8, .36),
                            (-24, -9, 12, 9, .24), (5, 13, 8, 8, .20), (0, 56, 42, 5, .20), (-68, -5, 3, 4, .26)):
        d = np.hypot((lon - x) * cl / rx, (lat - y) / ry)
        a = a - k * (1 - ss(d, .62, 1.16)) * np.clip((a - .30) / .45, .15, 1)
    for x, y, rr, k in ((-11, -43, 5, .30), (-20, 10, 4.2, .26), (-38, 8, 2.6, .20), (-47, 24, 2.4, .26), (61, -9, 3, .12)):
        d = np.hypot((lon - x) * cl, lat - y)
        a = a + k * np.exp(-(d / rr) ** 2)
    lon, lat = lon0, lat0
    a = a + .035 * np.sin(lon * .9 + 3 * np.sin(lat * .5)) * np.sin(lat * 1.1 + 2 * np.sin(lon * .37))
    # 第谷的辐射纹
    dx, dy = (lon + 11) * cl, lat + 43
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    a = a + .13 * np.exp(-r / 38) * np.clip(np.sin(th * 7 + 1.1) * np.sin(th * 3 + .4) * 1.7, 0, 1) * (r > 4)
    return np.clip(a, .28, 1.2)


class Moon:
    """一个用诗句缠起来的球。换一批句子，就是太阳。"""

    def __init__(self, lines=MOON_LINES, albedo=lunar_albedo, rows=58, seed=8):
        self.ROWS = rows
        r = np.random.default_rng(seed)
        text = SeaText(lines, 5, words=False)
        P_, G_, U_, V_, B_, R_ = [], [], [], [], [], []
        dlat = 180 / self.ROWS
        self.size = np.radians(dlat) * .98
        for k in range(self.ROWS):
            lat = 90 - (k + .5) * dlat
            cl = np.cos(np.radians(lat))
            L = np.pi * cl / self.size                 # 只排正面半圈
            ids, xs = text.slice(-L / 2, L / 2, (k * .381966 * text.len) % text.len)
            lon = np.degrees(xs * self.size / max(cl, .02))
            la, lo = np.radians(lat), np.radians(lon)
            P_.append(np.stack([np.cos(la) * np.sin(lo), np.full(len(lo), np.sin(la)), np.cos(la) * np.cos(lo)], 1))
            U_.append(np.stack([np.cos(lo), np.zeros(len(lo)), -np.sin(lo)], 1))
            V_.append(np.stack([np.sin(la) * np.sin(lo), np.full(len(lo), -np.cos(la)), np.sin(la) * np.cos(lo)], 1))
            G_.append(ids)
            B_.append(albedo(lon, np.full(len(lo), lat)))
            R_.append(np.full(len(ids), k))
        self.p, self.u, self.v = (np.concatenate(a).astype(F32) for a in (P_, U_, V_))
        self.g, self.b, self.row = np.concatenate(G_), np.concatenate(B_).astype(F32), np.concatenate(R_)
        self.h = r.random(len(self.g)).astype(F32)
        n = 512
        y, x = np.mgrid[0:n, 0:n]
        x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
        rr = np.sqrt(x * x + y * y)
        z = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
        self.disc = albedo(np.degrees(np.arctan2(x, z)), np.degrees(np.arcsin(np.clip(y, -1, 1)))) * (.72 + .28 * z ** .6)
        self.disc = cv2.GaussianBlur(self.disc.astype(F32), (0, 0), 3.0)
        self.mask = clamp((1 - rr) * n / 2 + .5).astype(F32)

    def draw(self, cv, x, y, R, fill=1.0, base=1.0, bright=1.0, spin=0.0, tint=lin("#FFF3D6"), halo=1.0, warm=lin("#FFE2B0")):
        """fill: 字到齐了多少；base: 字底下那层微光。"""
        if halo > 0:
            for s, a, c in ((.09, .20, warm), (.36, .075, warm), (1.25, .030, lin("#7F93C8"))):
                cv.rrects([[x, y, R, R, R]], rgba(c, a * halo * bright), soft=R * s, mode=1)
        if base > 0:
            n = max(8, int(np.ceil(R * 2)) + 2)
            M = np.array([[512 / (2 * R), 0, 256 - 512 / (2 * R) * (x - (np.floor(x) - n // 2) - .5) - .5], [0, 512 / (2 * R), 256 - 512 / (2 * R) * (y - (np.floor(y) - n // 2) - .5) - .5]])
            src_d, src_m = self.disc, self.mask
            f = 512 / (2 * R)
            while f > 2:
                src_d, src_m = cv2.pyrDown(src_d), cv2.pyrDown(src_m)
                f /= 2
                M = np.array([[M[0, 0] / 2, 0, M[0, 2] / 2], [0, M[1, 1] / 2, M[1, 2] / 2]])
            d = cv2.warpAffine(src_d, M, (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            m = cv2.warpAffine(src_m, M, (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            x0, y0 = int(np.floor(x)) - n // 2, int(np.floor(y)) - n // 2
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(cv.w, x0 + n), min(cv.h, y0 + n)
            if xb > xa and yb > ya:
                d, m = d[ya - y0:yb - y0, xa - x0:xb - x0], m[ya - y0:yb - y0, xa - x0:xb - x0]
                al = (m * clamp(base * 1.6))[..., None]
                tgt = cv.b[ya:yb, xa:xb, :3]
                tgt *= 1 - al
                tgt += al * (d[..., None] ** 1.5) * tint * (.62 * bright * base)
        if fill > 0:
            lo = spin
            c, s = np.cos(lo), np.sin(lo)
            rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
            p, u, v = self.p @ rot.T, self.u @ rot.T, self.v @ rot.T
            k = clamp(fill * 1.25 - self.h * .25)
            ok = np.flatnonzero((p[:, 2] > .02) & (k > .01))
            h = (self.size * .5 * 1.06 * FW.ext[self.g[ok]] * 2)[:, None] * R
            q = np.empty((len(ok), 6), F32)
            q[:, 0], q[:, 1] = x + p[ok, 0] * R, y - p[ok, 1] * R
            q[:, 2], q[:, 3] = u[ok, 0] * h[:, 0], -u[ok, 1] * h[:, 0]
            q[:, 4], q[:, 5] = v[ok, 0] * h[:, 0], -v[ok, 1] * h[:, 0]
            b = self.b[ok] ** 1.9 * (.86 + .28 * self.h[ok]) * (.60 + .40 * p[ok, 2] ** .5) * bright * 1.75
            cv.sprites(FW, self.g[ok], q, rgba(tint * b[:, None], k[ok]), gamma=.8)


class Sun(Moon):
    def __init__(self):
        super().__init__(SUN_LINES, lambda lon, lat: np.full(np.shape(lon), .95), rows=26, seed=3)

    def draw_sun(self, cv, x, y, R, core, text, a=1.0, halo=1.0, spin=0.0, glow=None):
        for s, k in ((.22, .22), (.9, .13), (3.2, .060)):
            cv.rrects([[x, y, R, R, R]], rgba(text if glow is None else glow, a * k * halo), soft=R * s, mode=1)
        cv.rrects([[x, y, R, R, R]], rgba(core, a))
        c, s = np.cos(spin), np.sin(spin)
        rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
        p, u, v = self.p @ rot.T, self.u @ rot.T, self.v @ rot.T
        ok = np.flatnonzero(p[:, 2] > .05)
        h = (self.size * 1.04 * FW.ext[self.g[ok]])[:, None] * R
        q = np.empty((len(ok), 6), F32)
        q[:, 0], q[:, 1] = x + p[ok, 0] * R, y - p[ok, 1] * R
        q[:, 2], q[:, 3] = u[ok, 0] * h[:, 0], -u[ok, 1] * h[:, 0]
        q[:, 4], q[:, 5] = v[ok, 0] * h[:, 0], -v[ok, 1] * h[:, 0]
        cv.sprites(FW, self.g[ok], q, rgba(text * (.80 + .35 * p[ok, 2:3]), a), gamma=.8)


# ================================================================ 声调 / 鸟
def tone_curve(tone, n=15):
    """声调的样子，x 0..1，y 向上为正 0..1。跟说话那根弦用的是同一条曲线。"""
    x = np.linspace(0, 1, n)
    if tone == 1:
        return x, np.full(n, .5)
    if tone == 2:
        return x, .06 + .88 * ss(x, -.25, 1.15)
    if tone == 3:
        return x, .95 - .95 * np.sin(np.pi * np.clip(x, 0, 1) ** .92) ** .85 if False else np.abs(x * 2 - 1.02) ** 1.12 * .92
    if tone == 4:
        return x, .94 - .88 * ss(x, -.15, 1.25)
    return np.linspace(.42, .58, n), np.full(n, .5)


def tone_stroke(tone, cx, cy, w, h, r=5.0, upto=1.0, n=17):
    """一笔声调，起笔重、收笔轻，像拼音上的那一撇。返回折线 (x,y,半径)。"""
    x, y = tone_curve(tone, n)
    if tone == 0:
        return np.array([[cx, cy, r * 1.05], [cx + .01, cy, r * 1.05]], F32)
    m = max(2, int(np.ceil(n * clamp(upto))))
    rr = r * (1.0 - .58 * np.linspace(0, 1, n) ** 1.2)
    p = np.stack([cx + (x - .5) * w, cy - (y - .5) * h, rr], 1)[:m]
    return p.astype(F32)


def bird(cx, cy, span, flap, tilt=0.0, r=3.0, n=9):
    """三声"ˇ"飞起来就是一只鸟：flap 1 翅膀在上（ˇ），0 平（ˉ），-1 在下。"""
    s = np.linspace(-1, 1, n * 2 - 1)
    a = np.abs(s)
    y = flap * (.62 * a - .10 * np.sin(a * np.pi)) - .10 * np.sin(a * np.pi) * (1 - abs(flap)) * 1.6
    x = s * (1 - .16 * abs(flap))
    rr = r * (1.05 - .80 * a ** 1.3)
    c, q = np.cos(tilt), np.sin(tilt)
    X, Y = x * span / 2, -y * span / 2
    return np.stack([cx + X * c - Y * q, cy + X * q + Y * c, rr], 1).astype(F32)
