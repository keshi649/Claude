# 冲印：线性 EXR → 成片观感（曝光、AgX 影调、泛光、分色、暗角、颗粒）
import cv2, numpy as np

def read(p):
    """EXR → float32，(高, 宽, 3 或 4)，线性。"""
    import OpenEXR
    c = OpenEXR.File(p).parts[0].channels
    a = c.get('RGBA') or c.get('RGB')
    if a is not None: return np.asarray(a.pixels, np.float32)
    k = [x for x in ('R', 'G', 'B', 'A') if x in c]
    return np.stack([np.asarray(c[x].pixels, np.float32) for x in k], -1)

_IN = np.array([[.842479062253094, .0784335999999992, .0792237451477643],
                [.0423282422610123, .878468636469772, .0791661274605434],
                [.0423756549057051, .0784336, .879142973793104]], np.float32)
_OUT = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205],
                 [-.0528968517574562, 1.15190312990417, -.0989611768448433],
                 [-.0529716355144438, -.0980434501171241, 1.15107367264116]], np.float32)

def _contrast(x):
    x2 = x * x; x4 = x2 * x2
    return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232

def agx(c, slope=1.0, power=1.0, sat=1.0, offset=0.0):
    """AgX 影调（Benjamin Wrensch 的多项式拟合），返回可直接显示的 sRGB 0~1。"""
    h = c.shape
    v = c.reshape(-1, 3) @ _IN.T
    v = np.clip(np.log2(np.maximum(v, 1e-10)), -12.47393, 4.026069)
    v = _contrast((v + 12.47393) / 16.5)
    v = np.maximum(v * slope + offset, 0) ** power
    l = v @ np.array([.2126, .7152, .0722], np.float32)
    v = l[:, None] + (v - l[:, None]) * sat
    v = v @ _OUT.T
    return np.clip(v, 0, 1).reshape(h)

def bloom(c, amt=.06, thr=1.0, radii=(6, 18, 60), tint=(1, .96, .9)):
    """高光溢出：缩到四分之一做几层模糊再叠回去。"""
    if amt <= 0: return c
    h, w = c.shape[:2]; k = w / 1920
    s = cv2.resize(c, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    l = s.max(2, keepdims=True); s = s * np.clip((l - thr) / (l + 1e-6), 0, 1)
    s = np.minimum(s, 30)
    o = sum(cv2.GaussianBlur(s, (0, 0), max(r * k / 4, .6)) for r in radii) / len(radii)
    return c + cv2.resize(o, (w, h), interpolation=cv2.INTER_LINEAR) * amt * np.array(tint, np.float32) * 4

_vig = {}
def vignette(h, w, amt=.25, power=2.2):
    k = (h, w, amt, power)
    if k not in _vig:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)) / 1.414
        _vig[k] = (1 - amt * r ** power)[..., None]
    return _vig[k]

def grade(c, ev=0.0, slope=1.12, power=1.18, sat=1.25, offset=0.0, wb=(1, 1, 1), bl=.06, thr=1.0, vig=.25, lift=None, gain=None):
    c = c[..., :3] * (2.0 ** ev) * np.array(wb, np.float32)
    c = bloom(np.maximum(c, 0), bl, thr)
    c = c * vignette(*c.shape[:2], vig)
    o = agx(c, slope, power, sat, offset)
    if lift is not None or gain is not None:       # 暗部、亮部分色
        l = (o @ np.array([.2126, .7152, .0722], np.float32))[..., None]
        if lift is not None: o = o + np.array(lift, np.float32) * (1 - l) ** 3
        if gain is not None: o = o * (1 + (np.array(gain, np.float32) - 1) * l)
    return np.clip(o, 0, 1)

_gr = {}
def grain(img, seed, amt=.022):
    """两像素一格的胶片颗粒，中间调最明显。"""
    h, w = img.shape[:2]
    if (h, w) not in _gr:
        r = np.random.default_rng(7)
        _gr[(h, w)] = [cv2.GaussianBlur(cv2.resize(r.normal(0, 1, (h // 2 + 8, w // 2 + 8)).astype(np.float32), (w + 16, h + 16), interpolation=cv2.INTER_LINEAR), (0, 0), .6)[:h, :w] for _ in range(6)]
    g = _gr[(h, w)][seed % 6]
    if seed % 2: g = g[::-1]
    if seed % 3 == 1: g = g[:, ::-1]
    l = img @ np.array([.2126, .7152, .0722], np.float32)
    return np.clip(img + (g * amt * (.35 + 2.6 * l * (1 - l)))[..., None], 0, 1)

def save(p, img):
    cv2.imwrite(p, (np.clip(img, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])

def unpad(c):
    """留过边的渲染（lib.pad）裁回 16:9，返回 (图, 每边多渲的像素，按 1920 宽算)。"""
    h, w = c.shape[:2]; a = w / h
    if abs(a - 16 / 9) < .004: return c, 0
    p = (1920 - 1080 * a) / (2 * (a - 1)); k = w / (1920 + 2 * p); m = int(round(p * k)); return c[m:h - m, m:w - m], p
