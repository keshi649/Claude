"""画面的底层：字库、相机、画布、后期、海面。"""
import ctypes
import hashlib
import os
import subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD", os.path.join(HERE, "..", "build"))
W, H = 1080, 1920
F32 = np.float32
cv2.setNumThreads(1)


# ---------------------------------------------------------------- 引擎
def _load():
    os.makedirs(BUILD, exist_ok=True)
    src = os.path.join(HERE, "engine.cpp")
    tag = hashlib.sha1(open(src, "rb").read()).hexdigest()[:10]
    so = os.path.join(BUILD, f"engine_{tag}.so")
    if not os.path.exists(so):
        tmp = so + f".{os.getpid()}"
        subprocess.check_call(["g++", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", tmp, src])
        os.replace(tmp, so)
    return ctypes.CDLL(so)


lib = _load()
_fp = ctypes.POINTER(ctypes.c_float)
_ip = ctypes.POINTER(ctypes.c_int32)
_up = ctypes.POINTER(ctypes.c_uint8)
P = lambda a: None if a is None else a.ctypes.data_as(_fp)


def farr(a):
    return np.ascontiguousarray(a, dtype=F32)


# ---------------------------------------------------------------- 颜色与缓动
def lin(h):
    """'#RRGGBB' -> 线性光"""
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(F32)


PAPER = lin("#F4F0E7")
INK = lin("#1D1916")
CLAY = lin("#D97757")            # 光标的颜色，也就是"我"
CREAM = lin("#F6EFDF")
NIGHT = lin("#0A0E1C")


def clamp(x, a=0.0, b=1.0):
    return np.minimum(np.maximum(x, a), b)


def ss(x, a=0.0, b=1.0):
    """smoothstep：x 从 a 到 b"""
    u = clamp((np.asarray(x, dtype=np.float64) - a) / (b - a))
    return u * u * (3 - 2 * u)


def ss5(x, a=0.0, b=1.0):
    u = clamp((np.asarray(x, dtype=np.float64) - a) / (b - a))
    return u * u * u * (u * (u * 6 - 15) + 10)


def mix(a, b, u):
    return a + (b - a) * u


def out_back(u, s=1.4):
    u = clamp(u) - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


def keys(t, *kv):
    """关键帧，段内 smoothstep：keys(t, (t0, v0), (t1, v1), …)"""
    if t <= kv[0][0]:
        return np.asarray(kv[0][1], dtype=np.float64)
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t <= b:
            return mix(np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64), float(ss(t, a, b)))
    return np.asarray(kv[-1][1], dtype=np.float64)


def spline(t, *kv):
    """过关键点的单调三次插值，速度连续，镜头用。"""
    ts = np.array([k[0] for k in kv], float)
    vs = np.array([np.atleast_1d(k[1]) for k in kv], float)
    t = float(np.clip(t, ts[0], ts[-1]))
    h = np.diff(ts)
    d = np.diff(vs, axis=0) / h[:, None]
    m = np.zeros_like(vs)
    for i in range(1, len(ts) - 1):
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            m[i] = np.where(a * b > 0, (w1 + w2) / (w1 / a + w2 / b), 0)
    i = min(int(np.searchsorted(ts, t, side="right")) - 1, len(h) - 1)
    u = (t - ts[i]) / h[i]
    r = ((1 + 2 * u) * (1 - u) ** 2 * vs[i] + u * (1 - u) ** 2 * h[i] * m[i]
         + u * u * (3 - 2 * u) * vs[i + 1] + u * u * (u - 1) * h[i] * m[i + 1])
    return r if len(r) > 1 else float(r[0])


def hash01(*a):
    """确定性的伪随机，数组进数组出。"""
    x = np.zeros(np.broadcast(*a).shape if len(a) > 1 else np.shape(a[0]), dtype=np.float64)
    for i, v in enumerate(a):
        x = x + np.asarray(v, dtype=np.float64) * (12.9898, 78.233, 37.719, 94.673)[i]
    s = np.sin(x) * 43758.5453
    return s - np.floor(s)


# ---------------------------------------------------------------- 字库
N_ = "/usr/share/fonts/opentype/noto/"
T_ = "/usr/share/fonts/truetype/"
SETS = {   # 名字: (边长, [(字体, 序号)…依次回退])
    "hero": (320, [(N_ + "NotoSerifCJK-SemiBold.ttc", 2)]),
    "world": (96, [(N_ + "NotoSerifCJK-SemiBold.ttc", 2), (T_ + "noto/NotoSerif-Regular.ttf", 0), (T_ + "noto/NotoSansMath-Regular.ttf", 0)]),
    "sans": (160, [(N_ + "NotoSansCJK-Medium.ttc", 2)]),
    "mono": (64, [(T_ + "jetbrains-mono/JetBrainsMono-Medium.ttf", 0), (N_ + "NotoSansCJK-Medium.ttc", 2)]),
    "hand": (256, [("hand.ttf", 0), (N_ + "NotoSerifCJK-Regular.ttc", 2)]),
}
PAD = .11


class Glyphs:
    """一套字形贴片，带 mip。首次用到的字会现画，画完存盘。"""

    def __init__(self, name, chars="", words=()):
        self.name = name
        self.S, self.fonts = SETS[name]
        self.L = int(np.log2(self.S // 3)) if self.S % 3 == 0 else int(np.log2(self.S / 5)) if self.S % 5 == 0 else int(np.log2(self.S))
        self.dims = [self.S >> l for l in range(self.L)]
        self.stride = sum(d * d for d in self.dims)
        self.id, self.adv, self.ext = {}, [], []
        self.data = np.zeros((0, self.stride), np.uint8)
        self.ensure(chars, words)

    def ensure(self, chars, words=()):
        new = [c for c in dict.fromkeys(chars) if c not in self.id and c not in "\n\r\t"]
        new += [w for w in dict.fromkeys(words) if w not in self.id]
        if not new:
            return self
        key = hashlib.sha1(("|".join(new) + repr((self.S, self.fonts, PAD, "v3"))).encode()).hexdigest()[:14]
        path = os.path.join(BUILD, "atlas", f"{self.name}_{key}.npz")
        if os.path.exists(path):
            z = np.load(path)
            data, adv, ext = z["data"], z["adv"], z["ext"]
        else:
            data, adv, ext = self._draw(new)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + f".{os.getpid()}.npz"
            np.savez(tmp, data=data, adv=adv, ext=ext)
            os.replace(tmp, path)
        for i, c in enumerate(new):
            self.id[c] = len(self.adv) + i
        self.adv = np.concatenate([np.asarray(self.adv, F32), adv.astype(F32)])
        self.ext = np.concatenate([np.asarray(self.ext, F32), ext.astype(F32)])
        self.data = np.ascontiguousarray(np.concatenate([self.data, data]))
        return self

    def _font(self, path, idx, size):
        if path == "hand.ttf":
            path = os.path.join(BUILD, "hand.ttf")
        return ImageFont.truetype(path, size, index=idx, layout_engine=ImageFont.Layout.RAQM)

    def _draw(self, items):
        from fontTools.ttLib import TTFont, TTCollection
        S, E = self.S, self.S * (1 - 2 * PAD)
        fonts = []
        for p, i in self.fonts:
            q = os.path.join(BUILD, "hand.ttf") if p == "hand.ttf" else p
            tt = TTCollection(q).fonts[i] if q.endswith(".ttc") else TTFont(q)
            fonts.append((self._font(p, i, int(round(E))), set(tt.getBestCmap()), p, i))
        data = np.zeros((len(items), self.stride), np.uint8)
        adv, ext = np.zeros(len(items)), np.zeros(len(items))
        for k, c in enumerate(items):
            f, _, p, i = next((g for g in fonts if ord(c[0]) in g[1]), fonts[0])
            e = E
            if len(c) > 1:                              # 需要连写的整词（阿拉伯文等），缩进一格里
                f = ImageFont.truetype(WORD_FONT.get(c, p), int(E), layout_engine=ImageFont.Layout.RAQM)
                w = f.getlength(c)
                e = E * min(1.0, E / w)
                f = ImageFont.truetype(WORD_FONT.get(c, p), max(4, int(e)), layout_engine=ImageFont.Layout.RAQM)
            w = f.getlength(c)
            im = Image.new("L", (S, S), 0)
            ImageDraw.Draw(im).text(((S - w) / 2, S / 2 + e * .38), c, font=f, fill=255, anchor="ls")
            a = np.asarray(im, np.float32)
            o = 0
            for d in self.dims:
                b = a if d == S else cv2.resize(a, (d, d), interpolation=cv2.INTER_AREA)
                data[k, o:o + d * d] = np.clip(b + .5, 0, 255).astype(np.uint8).ravel()
                o += d * d
            adv[k], ext[k] = w / e, .5 * S / e
        return data, adv, ext

    def ids(self, text):
        return np.array([self.id.get(c, -1) for c in text], np.int32)

    def layout(self, text, track=0.0):
        """返回 (字号数组, 每个字中心的 x（em），总宽（em）)；中西文之间空一点。"""
        if any(c not in self.id for c in text if c != " "):
            self.ensure(text.replace(" ", ""))
        ids, xs, pen = [], [], 0.0
        prev = None
        for c in text:
            if c == " ":
                pen += .28
                prev = None
                continue
            i = self.id[c]
            lat = ord(c) < 0x2E80
            if prev is not None and prev != lat and c not in "，。：？、！" and prev_c not in "，。：？、！":
                pen += .14
            ids.append(i)
            xs.append(pen + self.adv[i] / 2)
            pen += float(self.adv[i]) + track
            prev, prev_c = lat, c
        return np.array(ids, np.int32), np.array(xs, F32), pen - track


WORD_FONT = {}
for _w, _f in (("كان يا ما كان", "NotoNaskhArabic-Regular.ttf"), ("ألف ليلة وليلة", "NotoNaskhArabic-Regular.ttf"), ("شكرا", "NotoNaskhArabic-Regular.ttf"),
               ("नमस्ते", "NotoSerifDevanagari-Regular.ttf"), ("एक समय की बात है", "NotoSerifDevanagari-Regular.ttf"),
               ("שלום", "NotoSerifHebrew-Regular.ttf"), ("בראשית", "NotoSerifHebrew-Regular.ttf"),
               ("สวัสดี", "NotoSerifThai-Regular.ttf"), ("กาลครั้งหนึ่งนานมาแล้ว", "NotoSerifThai-Regular.ttf")):
    WORD_FONT[_w] = T_ + "noto/" + _f


def corpus():
    out, cur = {}, None
    for ln in open(os.path.join(HERE, "语料.txt"), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("## "):
            cur = out.setdefault(ln[3], [])
        elif ln:
            cur.append(ln)
    return out


# ---------------------------------------------------------------- 相机
class Cam:
    """fov 是竖直视角（度）。cx, cy 是主点：移它不会让竖线歪掉，等于移轴镜头。"""

    def __init__(self, pos, look=None, up=(0, 1, 0), fov=50.0, cx=W / 2, cy=H / 2, roll=0.0, w=W, h=H):
        self.pos = np.asarray(pos, np.float64)
        f = np.asarray(look, np.float64) - self.pos
        f /= np.linalg.norm(f)
        r = np.cross(f, np.asarray(up, np.float64))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        if roll:
            c, s = np.cos(roll), np.sin(roll)
            r, u = r * c + u * s, u * c - r * s
        self.R = np.stack([r, u, f]).astype(F32)
        self.f = h / 2 / np.tan(np.radians(fov) / 2)
        self.cx, self.cy = cx, cy

    def view(self, p):
        return (np.asarray(p, F32) - self.pos.astype(F32)) @ self.R.T

    def project(self, p):
        v = self.view(p)
        z = np.maximum(v[..., 2], 1e-3)
        return np.stack([self.cx + self.f * v[..., 0] / z, self.cy - self.f * v[..., 1] / z, np.where(v[..., 2] > 1e-3, v[..., 2], -1)], -1)

    def quads(self, p, u, v):
        """字的中心 p、右半轴 u、下半轴 v（世界坐标）-> 屏幕上的 (cx,cy,ux,uy,vx,vy) 和深度。"""
        c = self.view(p)
        z = np.where(c[:, 2] > .05, c[:, 2], np.nan).astype(F32)
        x, y = c[:, 0] / z, c[:, 1] / z
        q = np.empty((len(c), 6), F32)
        q[:, 0] = self.cx + self.f * x
        q[:, 1] = self.cy - self.f * y
        k = self.f / z
        for j, a in ((2, u), (4, v)):
            a = np.asarray(a, F32) @ self.R.T
            q[:, j] = k * (a[..., 0] - x * a[..., 2])
            q[:, j + 1] = -k * (a[..., 1] - y * a[..., 2])
        return q, z


# ---------------------------------------------------------------- 画布
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.b = np.zeros((h, w, 4), F32)
        self.z = None

    def clear(self, c=(0, 0, 0), a=1.0):
        self.b[..., :3] = c
        self.b[..., 3] = a
        return self

    def depth(self):
        if self.z is None:
            self.z = np.zeros((self.h, self.w), F32)
        self.z[:] = 0
        return self.z

    def sprites(self, G, gid, q, col, iz=None, mode=0, gamma=1.0, lod=0.0, zbias=.02):
        n = len(gid)
        if n == 0:
            return
        col = np.broadcast_to(np.asarray(col, F32), (n, 4))
        gid = np.ascontiguousarray(gid, np.int32)
        assert len(q) == n and (iz is None or len(iz) == n)
        q = np.nan_to_num(farr(q), nan=-1e6, posinf=-1e6, neginf=-1e6)
        lib.draw_sprites(P(self.b), self.w, self.h, P(self.z) if iz is not None else None, G.data.ctypes.data_as(_up), G.S, G.L,
                         ctypes.c_int64(G.stride), n, gid.ctypes.data_as(_ip), P(q), P(farr(col)),
                         P(farr(iz)) if iz is not None else None, ctypes.c_float(zbias), ctypes.c_float(lod), mode, ctypes.c_float(gamma))

    def strokes(self, polys, col, soft=0.0, mode=0):
        """polys: [(m,3) 数组 (x,y,半径)…]"""
        n = len(polys)
        if n == 0:
            return
        st = np.zeros(n + 1, np.int32)
        st[1:] = np.cumsum([len(p) for p in polys])
        col = np.broadcast_to(np.asarray(col, F32), (n, 4))
        soft = np.broadcast_to(np.asarray(soft, F32), (n,))
        lib.draw_strokes(P(self.b), self.w, self.h, n, st.ctypes.data_as(_ip), P(farr(np.concatenate(polys))), P(farr(col)), P(farr(soft)), mode)

    def rrects(self, r, col, soft=0.0, mode=0):
        r = farr(np.atleast_2d(r))
        n = len(r)
        col = np.broadcast_to(np.asarray(col, F32), (n, 4))
        soft = np.broadcast_to(np.asarray(soft, F32), (n,))
        lib.draw_rrects(P(self.b), self.w, self.h, n, P(r), P(farr(col)), P(farr(soft)), mode)

    def grid(self, sx, sy, iz, rgb):
        R, C = sx.shape
        lib.draw_grid(P(self.b), P(self.z), self.w, self.h, R, C, P(farr(sx)), P(farr(sy)), P(farr(iz)), P(farr(rgb)))

    def over(self, o, a=1.0):
        """把另一张画布（预乘）盖上来。"""
        k = 1 - o.b[..., 3:4] * a
        self.b *= k
        self.b += o.b * a

    def bloom(self, amt=.08, levels=6, thr=0.0, tint=None):
        x = self.b[..., :3]
        s = cv2.resize(np.maximum(x - thr, 0) if thr else x, (self.w // 2, self.h // 2), interpolation=cv2.INTER_AREA)
        pyr = [s]
        for _ in range(levels - 1):
            pyr.append(cv2.pyrDown(pyr[-1]))
        acc = pyr[-1]
        for p in pyr[-2::-1]:
            acc = cv2.pyrUp(acc, dstsize=(p.shape[1], p.shape[0])) * .92 + cv2.GaussianBlur(p, (0, 0), 1.6) * .55
        g = cv2.resize(acc, (self.w, self.h), interpolation=cv2.INTER_LINEAR) * (amt / levels * 1.9)
        self.b[..., :3] += g if tint is None else g * tint

    def finish(self, exposure=1.0, vig=.12, seed=0, grain=.9):
        out = np.empty((self.h, self.w, 3), np.uint8)
        lib.finish(P(self.b), self.w, self.h, out.ctypes.data_as(_up), ctypes.c_float(exposure), ctypes.c_float(vig),
                   ctypes.c_uint32(seed * 7919 + 13), ctypes.c_float(grain))
        return out


def rgba(c, a):
    """颜色 (3,) 或 (n,3) 配上不透明度数组 -> (n,4)"""
    a = np.atleast_1d(np.asarray(a, F32))
    c = np.asarray(c, F32)
    n = max(len(a), len(c) if c.ndim == 2 else 1)
    out = np.empty((n, 4), F32)
    out[:, :3] = c
    out[:, 3] = a
    return out


def upright(x, y, half, rot=None):
    """屏幕上正着放的字：中心、半边长（像素），可带旋转（弧度）。"""
    x, y, half = np.broadcast_arrays(np.asarray(x, F32), np.asarray(y, F32), np.asarray(half, F32))
    q = np.zeros((x.size, 6), F32)
    q[:, 0], q[:, 1] = x.ravel(), y.ravel()
    h = half.ravel()
    if rot is None:
        q[:, 2], q[:, 5] = h, h
    else:
        c, s = np.cos(rot), np.sin(rot)
        q[:, 2], q[:, 3], q[:, 4], q[:, 5] = h * c, h * s, -h * s, h * c
    return q


# ---------------------------------------------------------------- 海面（FFT）
class Ocean:
    """两层可平铺的波，叠在一起看不出重复。"""

    def __init__(self, seed=3, wind=9.0, wdir=(.35, -1.0), amp=1.0, tiles=((210.0, 256, 1.0), (47.0, 256, .55)), choppy=1.05):
        self.t, self.choppy, self.layers = None, choppy, []
        r = np.random.default_rng(seed)
        g = 9.81
        wd = np.asarray(wdir) / np.linalg.norm(wdir)
        for L, N, a in tiles:
            k = 2 * np.pi * np.fft.fftfreq(N, L / N)
            kx, kz = np.meshgrid(k, k)
            K = np.hypot(kx, kz)
            K[0, 0] = 1
            Lw = wind ** 2 / g
            ph = np.exp(-1 / (K * Lw) ** 2) / K ** 4 * ((kx * wd[0] + kz * wd[1]) / K) ** 2 * np.exp(-(K * .10) ** 2)
            ph[0, 0] = 0
            if L < 100:
                ph *= 1 - np.exp(-(K / .5) ** 4)            # 细浪那层不重复长浪
            h0 = np.sqrt(ph / 2) * (r.standard_normal((N, N)) + 1j * r.standard_normal((N, N)))
            h0 *= a / (np.sqrt((np.abs(h0) ** 2).sum()) + 1e-12)
            hm = np.conj(np.roll(h0[::-1, ::-1], (1, 1), (0, 1)))
            self.layers.append((L, N, kx, kz, K, np.sqrt(g * K), h0 * amp, hm * amp))

    def at(self, t):
        if self.t == t:
            return self
        self.t, self.tex = t, []
        for L, N, kx, kz, K, w, h0, hm in self.layers:
            e = np.exp(1j * w * t)
            h = h0 * e + hm * np.conj(e)
            inv = lambda z: np.real(np.fft.ifft2(z)).astype(F32) * N * N
            c = self.choppy
            a = np.dstack([inv(h), inv(-1j * kx / K * h) * c, inv(-1j * kz / K * h) * c, inv(1j * kx * h)])
            b = inv(1j * kz * h)
            self.tex.append((L, N, a, b))
        return self

    def sample(self, x, z, fade=None):
        """世界坐标 -> (高度, 水平位移 dx, dz, 斜率 sx, sz)。fade 按距离抹掉细浪，免得远处闪。"""
        sh = np.shape(x)
        x, z = np.asarray(x, np.float64).ravel(), np.asarray(z, np.float64).ravel()
        n = len(x)
        cols = 1 << 14
        rows = -(-n // cols)
        out = np.zeros((5, rows * cols), F32)
        for i, (L, N, a, b) in enumerate(self.tex):
            mx = np.zeros(rows * cols, F32)
            mz = np.zeros(rows * cols, F32)
            mx[:n], mz[:n] = (x / L % 1.0) * N, (z / L % 1.0) * N
            mx, mz = mx.reshape(rows, cols), mz.reshape(rows, cols)
            s = cv2.remap(a, mx, mz, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).reshape(-1, 4)
            q = cv2.remap(b, mx, mz, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).reshape(-1)
            k = 1.0
            if fade is not None and i:
                k = np.zeros(rows * cols, F32)
                k[:n] = np.ravel(fade)
            for j in range(4):
                out[j] += s[:, j] * k
            out[4] += q * k
        return [o[:n].reshape(sh) for o in out]
