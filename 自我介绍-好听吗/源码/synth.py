"""乐器。全部是算出来的波形，没有一段录音。"""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
TAU = 2 * np.pi
rng = np.random.default_rng(20261222)


def hz(m):
    return 440.0 * 2 ** ((np.asarray(m, dtype=np.float64) - 69) / 12)


def db(x):
    return 10 ** (x / 20)


def smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def filt(x, kind, f, order=2):
    sos = butter(order, np.asarray(f) / (SR / 2), kind, output="sos")
    return sosfilt(sos, x, axis=0)


class Stem:
    """一条立体声轨。"""
    def __init__(self, dur):
        self.n = int(dur * SR) + SR * 6
        self.a = np.zeros((self.n, 2), dtype=np.float32)

    def add(self, x, t, gain=1.0, pan=0.0):
        """pan: -1 左 .. 1 右，等功率。"""
        i = int(round(t * SR))
        if i < 0:
            x, i = x[-i:], 0
        if i >= self.n:
            return
        x = x[: self.n - i]
        if x.ndim == 1:
            th = (pan + 1) * np.pi / 4
            self.a[i:i + len(x), 0] += (x * (gain * np.cos(th) * 1.414)).astype(np.float32)
            self.a[i:i + len(x), 1] += (x * (gain * np.sin(th) * 1.414)).astype(np.float32)
        else:
            self.a[i:i + len(x)] += (x * gain).astype(np.float32)


# ---------------------------------------------------------------- 说话的弦
def body(f):
    """琴身的共鸣：几个宽峰，高处慢慢滚降。"""
    lf = np.log2(np.maximum(f, 20.0))
    g = np.ones_like(lf)
    for fc, w, a in ((235, .30, .75), (470, .28, .45), (930, .35, .30), (2300, .45, .42)):
        g += a * np.exp(-((lf - np.log2(fc)) / w) ** 2)
    return g / (1 + (f / 7800.0) ** 2.0)


VOWEL = {   # 前三个共振峰（取偏高的声道）
    "a": (860, 1320, 2850), "o": (540, 920, 2700), "e": (560, 1450, 2650), "E": (560, 2050, 2900),
    "i": (330, 2550, 3300), "u": (370, 780, 2600), "v": (330, 2050, 2600), "n": (300, 1500, 2600),
}


def formant(f, F):
    g = 0.0
    for fc, bw, a in zip(F, (120, 160, 240), (1.0, .62, .34)):
        g = g + a / (1 + ((f - fc) / bw) ** 2)
    return g + 0.05


def speak(f0, f1, tone, dur, vel=.8, vowels="a", initial="", voiced=.35, ring=None, seed=0, contour=None, bright=1.0):
    """一个字。f0->f1 是音高（MIDI），按声调滑过去；vowels 是韵母的口型；voiced 是像人声的那层有多少。"""
    r = np.random.default_rng(seed)
    ring = 1.5 if ring is None else ring
    n = int((dur + ring) * SR)
    t = np.arange(n) / SR
    glide = min(dur, .62 if tone == 3 else .46)
    sh = contour(tone, np.clip(t / max(glide, .05), 0, 1), glide)
    p = f0 + (f1 - f0) * sh
    # 长音后半段微微揉弦
    vib = smooth((t - .32) / .5) * (.16 if dur > .5 else .05)
    p = p + vib * np.sin(TAU * 5.3 * t + r.uniform(0, 6)) + .015 * np.sin(TAU * .9 * t + r.uniform(0, 6))
    f = hz(p)
    ph = np.cumsum(f) / SR
    # 被下一个字按住之后收掉
    rel = np.where(t < dur, 1.0, np.exp(-(t - dur) / (.10 if ring < 1.0 else .55)))

    # 一、拨弦：泛音各自衰减，越高的越快
    soft = initial in ("m", "n", "l", "r", "y", "w", "")
    atk = .0035 if soft else .0014
    K = int(min(30, 9500 / f.max()))
    x = np.zeros(n)
    fm = float(np.mean(f[: int(.2 * SR)]))
    t1 = 2.3 * (440 / fm) ** .45
    for k in range(1, K + 1):
        a = abs(np.sin(np.pi * k * .137)) / k ** 1.05 * np.exp(-(k - 1) / ((9.5 + 11 * vel) * bright))
        tau = t1 / (1 + .27 * (k - 1) + .011 * (k - 1) ** 2) / 6.9
        env = .78 * np.exp(-t / tau) + .22 * np.exp(-t / (tau * 2.6))
        st = k * np.sqrt(1 + 6e-5 * k * k)
        x += a * env * body(f * k) * np.sin(TAU * ph * st + r.uniform(-.3, .3))
    x *= 1 - np.exp(-t / atk)
    # 指甲碰弦、琴板的一声"笃"
    m = int(.05 * SR)
    nz = r.standard_normal(m) * np.exp(-np.arange(m) / SR / .0045)
    nz = filt(nz, "bandpass", (1800, 6500)) * (.10 if soft else .24) * vel
    kn = np.sin(TAU * 205 * np.arange(m) / SR) * np.exp(-np.arange(m) / SR / .011) * .10
    x[:m] += nz + kn
    if initial in ("s", "sh", "x", "z", "zh", "j", "c", "ch", "q", "f", "h", "t", "k", "p"):
        m = int(.085 * SR)                         # 擦音、送气音：一点点气
        w = np.hanning(m) * r.standard_normal(m)
        lo, hi = (4200, 9000) if initial in ("s", "x", "z", "j", "c", "q") else (2000, 6000)
        x[:m] += filt(w, "bandpass", (lo, hi)) * .055 * (0.4 + voiced)
    x *= rel * vel

    # 二、口型：同一条音高线，用韵母的共振峰去塑形，很轻地垫在弦后面
    if voiced > 0:
        v = vowels or "a"
        q = np.clip(t / max(dur, .08), 0, 1)
        if len(v) == 1:
            F = [np.full(n, z, dtype=np.float64) for z in VOWEL[v]]
        else:
            u = smooth((q - .25) / .55)
            F = [VOWEL[v[0]][i] * (1 - u) + VOWEL[v[-1]][i] * u for i in range(3)]
        env = smooth(t / .045) * np.where(t < dur * .72, 1.0, np.exp(-(t - dur * .72) / (.07 + .16 * dur)))
        y = np.zeros(n)
        for k in range(1, int(min(16, 4800 / f.max())) + 1):
            y += formant(f * k, F) / k ** .55 * np.sin(TAU * ph * k + r.uniform(0, TAU))
        breath = filt(r.standard_normal(n), "bandpass", (900, 5200)) * .035
        y = (y * .50 + breath) * env * vel
        x = x * (1 - .25 * voiced) + y * voiced
    return x * .30


# ---------------------------------------------------------------- 别的乐器
_cache = {}


def pluck(m, vel=.6, t60=2.4, bright=.7, seed=0):
    """不滑音的弦，拿来铺琶音。按音高缓存。"""
    key = (round(float(m), 2), round(vel, 1), t60, bright)
    if key in _cache:
        return _cache[key]
    f = float(hz(m))
    n = int(min(t60 * 1.3, 4.5) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, int(min(24, 9000 / f)) + 1):
        a = abs(np.sin(np.pi * k * .19)) / k ** 1.15 * np.exp(-(k - 1) / (9 * bright * (.5 + vel)))
        tau = t60 * (440 / f) ** .35 / (1 + .30 * (k - 1) + .015 * (k - 1) ** 2) / 6.9
        x += a * np.exp(-t / tau) * float(body(np.array([f * k]))[0]) * np.sin(TAU * f * k * np.sqrt(1 + 8e-5 * k * k) * t)
    x *= 1 - np.exp(-t / .0022)
    x[-2000:] *= np.linspace(1, 0, 2000)
    _cache[key] = x * vel * .22
    return _cache[key]


def felt(m, vel=.5, t60=4.0):
    """垫了毛毡的琴槌：闷、近、没有棱角。"""
    key = ("felt", round(float(m), 2), round(vel, 1), t60)
    if key in _cache:
        return _cache[key]
    f = float(hz(m))
    n = int(min(5.5, t60 * 1.25) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    B = 3.2e-4 * (f / 260) ** 1.2
    for k in range(1, int(min(16, 5200 / f)) + 1):
        a = np.exp(-(k - 1) / (2.2 + 2.4 * vel)) / k ** .55
        tau = t60 * (260 / f) ** .5 / (1 + .38 * (k - 1)) / 6.9
        env = .7 * np.exp(-t / (tau * .55)) + .3 * np.exp(-t / (tau * 1.9))
        fk = f * k * np.sqrt(1 + B * k * k)
        x += a * env * (np.sin(TAU * fk * t) + .6 * np.sin(TAU * fk * 1.0007 * t + 1.1))
    x *= 1 - np.exp(-t / .006)
    m0 = int(.06 * SR)
    th = filt(rng.standard_normal(m0) * np.exp(-np.arange(m0) / SR / .012), "lowpass", 420)
    x[:m0] += th * .9 * vel
    x[-3000:] *= np.linspace(1, 0, 3000)
    _cache[key] = x * vel * .17
    return _cache[key]


def bell(m, vel=.5, t60=3.2, kind="glass"):
    key = ("bell", kind, round(float(m), 2), round(vel, 1), t60)
    if key in _cache:
        return _cache[key]
    f = float(hz(m))
    n = int(t60 * 1.2 * SR)
    t = np.arange(n) / SR
    if kind == "glass":
        parts = ((1, 1, 1), (2.0, .32, .7), (2.756, .22, .42), (5.404, .10, .2), (8.93, .045, .1))
    else:                                           # 拇指琴
        parts = ((1, 1, 1), (2.0, .12, .5), (5.6, .10, .12), (9.1, .04, .06))
    x = np.zeros(n)
    for r, a, d in parts:
        if f * r < 14000:
            x += a * np.exp(-t / (t60 * d / 6.9 * (880 / f) ** .3)) * np.sin(TAU * f * r * t)
    x *= 1 - np.exp(-t / .0018)
    x[-2000:] *= np.linspace(1, 0, 2000)
    _cache[key] = x * vel * .20
    return _cache[key]


def table(amps, seed=1, N=4096):
    r = np.random.default_rng(seed)
    k = np.arange(1, len(amps) + 1)
    t = np.arange(N) / N
    w = (np.asarray(amps)[:, None] * np.sin(TAU * k[:, None] * t + r.uniform(0, TAU, len(amps))[:, None])).sum(0)
    w /= np.sqrt(np.mean(w ** 2))
    return np.append(w, w[0])


def osc(tab, ph):
    N = len(tab) - 1
    q = (ph % 1.0) * N
    i = q.astype(np.int64)
    fr = q - i
    return tab[i] * (1 - fr) + tab[i + 1] * fr


def ensemble(m, dur, atk=.8, rel=1.4, kind="air", voices=6, spread=9, vib=.0, open_=0.0, seed=0):
    """一群略微走音的声部，铺底 / 弦乐 / 人声合唱都用它，差别只在泛音怎么分布。立体声。"""
    r = np.random.default_rng(seed * 977 + int(m * 10))
    f = float(hz(m))
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    K = int(max(3, min(40, 7000 / f)))
    k = np.arange(1, K + 1)
    if kind == "air":
        dark = 1 / k ** 1.9 * np.exp(-(f * k) / 900)
        lite = 1 / k ** 1.3 * np.exp(-(f * k) / 2100)
    elif kind == "string":
        dark = 1 / k ** 1.05 * np.exp(-(f * k) / 1500) * body(f * k)
        lite = 1 / k ** 1.0 * np.exp(-(f * k) / 3800) * body(f * k)
    else:                                           # choir
        dark = formant(f * k, VOWEL["o"]) / k ** .8
        lite = formant(f * k, VOWEL["a"]) / k ** .7
    A, B = table(dark, 3 + seed), table(lite, 3 + seed)
    mix = np.clip(open_ if np.isscalar(open_) else np.interp(t, np.linspace(0, dur, len(open_)), open_), 0, 1)
    out = np.zeros((n, 2))
    for v in range(voices):
        det = r.normal(0, spread) if v else 0
        lfo = .0009 * np.sin(TAU * r.uniform(.11, .33) * t + r.uniform(0, 6))
        vb = vib * .0058 * np.sin(TAU * r.uniform(4.9, 5.8) * t + r.uniform(0, 6)) * smooth(t / .7)
        ph = np.cumsum(f * 2 ** (det / 1200) * (1 + lfo + vb)) / SR + r.uniform()
        w = osc(A, ph) * (1 - mix) + osc(B, ph) * mix
        am = 1 + .18 * np.sin(TAU * r.uniform(.15, .5) * t + r.uniform(0, 6))
        th = (np.clip(r.normal(0, .55), -.95, .95) + 1) * np.pi / 4
        out[:, 0] += w * am * np.cos(th)
        out[:, 1] += w * am * np.sin(th)
    env = smooth(t / atk) * np.where(t < dur, 1.0, .5 + .5 * np.cos(np.pi * np.clip((t - dur) / rel, 0, 1)))
    return out * env[:, None] * (.055 / np.sqrt(voices))


def bass(m, dur, vel=.8, drive=.25):
    f = float(hz(m))
    n = int((dur + .25) * SR)
    t = np.arange(n) / SR
    env = (1 - np.exp(-t / .012)) * (.65 + .35 * np.exp(-t / .5)) * np.where(t < dur, 1, np.exp(-(t - dur) / .06))
    x = np.sin(TAU * f * t) + .34 * np.sin(TAU * 2 * f * t + .4) + .13 * np.sin(TAU * 3 * f * t + 1.0) + .05 * np.sin(TAU * 5 * f * t)
    x = np.tanh(x * (1 + drive)) / (1 + drive)
    return x * env * vel * .25


def drum(kind, vel=.8, seed=0):
    r = np.random.default_rng(seed + 5)
    if kind == "heart":                            # 很软的一下，像心跳
        t = np.arange(int(.42 * SR)) / SR
        f = 46 + 42 * np.exp(-t / .028)
        x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / .105) * (1 - np.exp(-t / .004))
        return x * vel * .55
    if kind == "big":                              # 大鼓
        t = np.arange(int(1.6 * SR)) / SR
        f = 58 + 46 * np.exp(-t / .035)
        x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / .34)
        for q, a, d in ((1.59, .34, .16), (2.14, .22, .11), (2.65, .13, .08), (3.6, .08, .05)):
            x += a * np.sin(TAU * 62 * q * t + r.uniform(0, 6)) * np.exp(-t / d)
        s = filt(r.standard_normal(len(t)) * np.exp(-t / .030), "bandpass", (180, 2600))
        return (x * (1 - np.exp(-t / .0022)) + s * .55) * vel * .5
    if kind == "rim":
        t = np.arange(int(.12 * SR)) / SR
        x = sum(a * np.sin(TAU * f * t) for f, a in ((820, 1), (1330, .6), (2210, .35))) * np.exp(-t / .013)
        return (x + filt(r.standard_normal(len(t)) * np.exp(-t / .006), "highpass", 2500) * .5) * vel * .16
    if kind == "shake":
        t = np.arange(int(.11 * SR)) / SR
        e = np.minimum(t / .018, 1) * np.exp(-np.maximum(t - .018, 0) / .022)
        return filt(r.standard_normal(len(t)), "bandpass", (5200, 12500)) * e * vel * .12
    if kind == "tap":                              # 落一个字，很轻的一声
        t = np.arange(int(.05 * SR)) / SR
        x = np.sin(TAU * r.uniform(1050, 1500) * t) * np.exp(-t / .004) * .5
        return (x + filt(r.standard_normal(len(t)) * np.exp(-t / .0035), "bandpass", (1400, 5200))) * vel * .10
    if kind == "tick":                             # 代码里的一格
        t = np.arange(int(.03 * SR)) / SR
        return filt(r.standard_normal(len(t)) * np.exp(-t / .0022), "bandpass", (3000, 9500)) * vel * .13
    raise ValueError(kind)


def noise_swell(dur, lo, hi, peak=.6, seed=0, power=2.0):
    """一阵风 / 一道浪：立体声、左右不相关。"""
    r = np.random.default_rng(seed + 99)
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    e = np.where(t < peak, (t / peak) ** power, ((1 - t) / (1 - peak)) ** 1.4)
    x = r.standard_normal((n, 2))
    return filt(x, "bandpass", (lo, hi)) * e[:, None]


def sea(dur, seed=0):
    """海：几层慢慢起伏的噪声。"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for lo, hi, g, per in ((60, 420, 1.0, 7.3), (350, 1500, .55, 5.1), (1400, 5200, .22, 3.9)):
        x = filt(r.standard_normal((n, 2)), "bandpass", (lo, hi))
        for c in (0, 1):
            e = .5 + .28 * np.sin(TAU * t / per + r.uniform(0, 6)) + .22 * np.sin(TAU * t / (per * 1.73) + r.uniform(0, 6))
            out[:, c] += x[:, c] * np.clip(e, .04, 1) ** 1.6 * g
    return out / np.sqrt(np.mean(out ** 2))


def chirp(seed=0):
    """远处一只鸟。"""
    r = np.random.default_rng(seed + 400)
    out = []
    for _ in range(r.integers(2, 5)):
        d = r.uniform(.045, .10)
        t = np.arange(int(d * SR)) / SR
        f0 = r.uniform(3100, 4300)
        shape = r.integers(0, 4)
        u = t / d
        f = f0 * (1 + .22 * [u * 0, u, 4 * (u - .5) ** 2 - .5, -u][shape])
        out.append(np.sin(TAU * np.cumsum(f) / SR) * np.sin(np.pi * u) ** 1.5)
        out.append(np.zeros(int(r.uniform(.03, .09) * SR)))
    return np.concatenate(out) * .2


def scratch(dur, seed=0):
    """笔尖擦过纸面。"""
    r = np.random.default_rng(seed + 700)
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    e = np.sin(np.pi * t) ** .7 * (0.75 + .25 * np.sin(TAU * r.uniform(30, 60) * t * dur))
    x = filt(r.standard_normal(n), "bandpass", (r.uniform(1500, 2300), r.uniform(5200, 7600)))
    return x * e * .10


# ---------------------------------------------------------------- 空间与母带
def impulse(t60=(3.2, 2.5, 1.2), pre=.020, length=3.6, seed=11, early=14, espan=.085):
    r = np.random.default_rng(seed)
    n = int(length * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for (lo, hi), T6, g in zip(((60, 420), (420, 2600), (2600, 9500)), t60, (.9, 1.0, .55)):
        x = filt(r.standard_normal((n, 2)), "bandpass", (lo, hi))
        out += x * (np.exp(-6.9 * t / T6) * g)[:, None]
    out *= smooth(t / .03)[:, None]
    for _ in range(early):
        i = int(r.uniform(.006, espan) * SR)
        th = r.uniform(0, np.pi / 2)
        g = 7.0 * np.exp(-i / SR / .05) * r.choice([-1, 1])
        out[i, 0] += g * np.cos(th)
        out[i, 1] += g * np.sin(th)
    out = np.concatenate([np.zeros((int(pre * SR), 2)), out])
    return out / np.sqrt((out ** 2).sum() / 2)


def reverb(a, ir):
    out = np.zeros_like(a, dtype=np.float32)
    for c in (0, 1):
        out[:, c] = fftconvolve(a[:, c], ir[:, c])[: len(a)].astype(np.float32)
    return out


def biquad(a, kind, fc, gain, q=.8):
    """搁架和峰值均衡（RBJ 公式）。"""
    A, w = 10 ** (gain / 40), TAU * fc / SR
    c, al = np.cos(w), np.sin(w) / (2 * q)
    if kind == "peak":
        b0, b1, b2, a0, a1, a2 = 1 + al * A, -2 * c, 1 - al * A, 1 + al / A, -2 * c, 1 - al / A
    else:                                           # 高频搁架
        z = 2 * np.sqrt(A) * al
        b0, b1, b2 = A * ((A + 1) + (A - 1) * c + z), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - z)
        a0, a1, a2 = (A + 1) - (A - 1) * c + z, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - z
    return sosfilt(np.array([[b0, b1, b2, a0, a1, a2]]) / a0, a, axis=0).astype(np.float32)


def follower(x, atk, rel, hop=48):
    """峰值包络，按 1 ms 一格算，再插回去。"""
    m = len(x) // hop
    p = np.abs(x[: m * hop]).reshape(m, hop).max(1)
    a, b = np.exp(-hop / SR / atk), np.exp(-hop / SR / rel)
    e, out = 0.0, np.empty(m)
    for i, v in enumerate(p):
        e = v + (e - v) * (a if v > e else b)
        out[i] = e
    return np.interp(np.arange(len(x)), np.arange(m) * hop + hop / 2, out)


def compress(a, thr=-18, ratio=2.0, atk=.02, rel=.25, makeup=0):
    e = follower(np.abs(a).max(1), atk, rel)
    lv_ = 20 * np.log10(np.maximum(e, 1e-6))
    g = np.where(lv_ > thr, (thr - lv_) * (1 - 1 / ratio), 0) + makeup
    return a * db(g)[:, None].astype(np.float32)


def limit(a, ceil=-1.2, look=.004, rel=.09):
    """先看后压的限幅，按 4 倍过采样估真峰值。"""
    from scipy.signal import resample_poly
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    pk = np.zeros(len(a))
    for c in (0, 1):
        up = np.abs(resample_poly(a[:, c], 4, 1))[: len(a) * 4].reshape(-1, 4).max(1)
        pk = np.maximum(pk, up)
    g = np.minimum(1.0, db(ceil) / np.maximum(pk, 1e-9))
    w = int(look * SR) * 2 + 1
    g = minimum_filter1d(g, w)
    # 释放：慢慢回来
    hop = 24
    m = len(g) // hop
    gm = g[: m * hop].reshape(m, hop).min(1)
    k = np.exp(-hop / SR / rel)
    s, out = 1.0, np.empty(m)
    for i, v in enumerate(gm):
        s = v if v < s else v + (s - v) * k
        out[i] = s
    gi = np.interp(np.arange(len(g)), np.arange(m) * hop + hop / 2, out)
    gi = uniform_filter1d(np.minimum(gi, g), int(look * SR))
    return a * gi[:, None].astype(np.float32)
