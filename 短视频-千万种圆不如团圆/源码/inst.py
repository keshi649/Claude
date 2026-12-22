# 乐器和声音的合成件：箫、大鼓、大锣、混响，外加从 FluidR3 GM 音色库（MIT 许可）取的古筝、弦乐、合唱、镲。
import os, math, struct, subprocess, tempfile, numpy as np, numba as nb
from scipy import signal
import soundfile as sf
SR = 48000
SF2 = os.environ.get('SF2', '/usr/share/sounds/sf2/FluidR3_GM.sf2')
hz = lambda m: 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
db = lambda x: 10 ** (x / 20)
def rng(s): return np.random.default_rng(s)
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, min(hi, SR * .49)], 'bandpass', fs=SR, output='sos'), x, axis=0)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'lowpass', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'highpass', fs=SR, output='sos'), x, axis=0)
def pan(x, p):
    """单声道放到左右之间：p = -1 左 … 1 右，等功率。"""
    a = (np.clip(p, -1, 1) + 1) * math.pi / 4; return np.stack([x * np.cos(a) * 1.414, x * np.sin(a) * 1.414], -1)
def put(bus, x, t, g=1.0):
    """把一段声音放到总线的第 t 秒。"""
    i = int(round(t * SR)); j = max(0, -i); n = min(len(x) - j, len(bus) - max(i, 0))
    if n > 0: bus[max(i, 0):max(i, 0) + n] += (x[j:j + n] if x.ndim == 2 else x[j:j + n, None] * np.ones((1, 2))) * g
def fade(x, a=.002, b=.02):
    x = np.array(x, float); n, m = max(1, int(a * SR)), max(1, int(b * SR)); w = np.ones(len(x)); w[:n] *= np.linspace(0, 1, n); w[-m:] *= np.linspace(1, 0, m); return x * (w[:, None] if x.ndim == 2 else w)

# ---------------------------------------------------------------- 音色库：写一个小 MIDI 文件交给 fluidsynth
def _vl(n):
    o = [n & 127]; n >>= 7
    while n: o.append((n & 127) | 128); n >>= 7
    return bytes(reversed(o))
def gm(ev, prog, total, drum=False, gain=.55):
    """ev：[(秒, 长, 音高, 力度 0~1)]。返回立体声。每个音色单独渲，方便分轨处理。"""
    ch = 9 if drum else 0; q = [(0, bytes([0xC0 | ch, prog])), (0, bytes([0xB0 | ch, 91, 0])), (0, bytes([0xB0 | ch, 93, 0]))]
    for t, d, m, v in ev:
        a = max(0, int(round(t * 960))); v = int(np.clip(v * 127, 1, 127)); q.append((a, bytes([0x90 | ch, int(m), v]))); q.append((a + max(1, int(round(d * 960))), bytes([0x80 | ch, int(m), 0])))
    q.sort(key=lambda e: (e[0], e[1][0] >> 4 != 8)); b = bytearray(b'\x00\xff\x51\x03\x07\xa1\x20'); last = 0
    for a, m in q: b += _vl(a - last) + m; last = a
    b += _vl(int(total * 960) - min(last, int(total * 960))) + b'\xff\x2f\x00'
    with tempfile.TemporaryDirectory() as d:
        open(f'{d}/a.mid', 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, 480) + b'MTrk' + struct.pack('>I', len(b)) + bytes(b)); subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', str(gain), '-r', str(SR), '-O', 'float', '-T', 'wav', '-F', f'{d}/a.wav', SF2, f'{d}/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); x, _ = sf.read(f'{d}/a.wav', always_2d=True)
    n = int(total * SR); return x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))

# ---------------------------------------------------------------- 箫：谐波 + 贴着谐波走的气声，滑音、倚音、气震音都写在音高和气息曲线里
def xiao(notes, total, seed=1, bright=0.0):
    """notes：[(秒, 长, 音高, 力度, 选项)]；选项 grace=先擦一下的邻音（半音数），vib=震音深浅，leg=跟前一个音连着。"""
    n = int(total * SR); t = np.arange(n) / SR; P = np.full(n, np.nan); A = np.zeros(n); chf = np.zeros(n); V = np.zeros(n); g = rng(seed); prev = None
    for k, (t0, d, m, v, o) in enumerate(notes):
        i0, i1 = int(t0 * SR), min(n, int((t0 + d) * SR)); q = (np.arange(i0, min(n, i1 + int(.35 * SR))) - i0) / SR; leg = o.get('leg') and prev is not None; p = np.full(len(q), float(m))
        if leg: p += (prev - m) * (1 - 1 / (1 + np.exp(-(q - .028) / .0075)))
        elif not o.get('grace'): p += -.45 * np.exp(-q / .030)
        if o.get('grace'): gr = o['grace']; w = 1 / (1 + np.exp((q - .075) / .007)); p += gr * w * (1 / (1 + np.exp(-(q - .006) / .003)) if not leg else 1)
        P[i0:i0 + len(q)] = p; at = .045 if leg else o.get('at', .085); env = np.clip(q / at, 0, 1) ** 1.3 if not leg else .72 + .28 * np.clip(q / .05, 0, 1); u = np.clip(q / d, 0, 1); env = env * (.80 + .20 * np.sin(np.pi * np.clip(u * 1.15, 0, 1))) * (1 - .22 * u ** 2); rel = np.clip(1 - (q - d) / o.get('rel', .16), 0, 1) ** 1.6; env = np.where(q > d, env * rel, env)
        e = env * v
        if leg: A[i0:i0 + len(q)] = e
        else: A[i0:i0 + len(q)] = np.maximum(A[i0:i0 + len(q)] * np.clip(1 - q / .05, 0, 1), e)
        c = np.exp(-((q - .018) / .016) ** 2) * v * (.35 if leg else 1); chf[i0:i0 + len(q)] += c; V[i0:i0 + len(q)] = np.clip((q - .20) / .45, 0, 1) * o.get('vib', 1.0); prev = m
    ok = ~np.isnan(P); P = np.interp(t, t[ok], P[ok]); A = lp(A, 45, 1); slow = lp(g.standard_normal(n), 3.0, 2); slow /= slow.std(); fm = np.cumsum(5.0 + .35 * slow) / SR * 2 * np.pi; vib = np.sin(fm) * V; jit = lp(g.standard_normal(n), 14, 2); jit /= jit.std()
    f = hz(P + .17 * vib + .022 * jit + .015 * slow); ph = 2 * np.pi * np.cumsum(f) / SR; a = A * db(1.7 * vib + .35 * jit); reg = np.clip((P - 62) / 24, 0, 1); y = np.zeros(n)
    L = [0, -11.5, -14, -25, -28, -36, -40, -46]
    for h in range(1, 9):
        if h * f.max() > 18000: break
        lv = db(L[h - 1] + bright * (h - 1) * 1.6 - reg * (h - 1) * 1.8); nz = lp(g.standard_normal(n), 55 + 22 * h, 2); nz /= nz.std(); nb_ = lp(g.standard_normal(n), 55 + 22 * h, 2); nb_ /= nb_.std()
        y += lv * a ** (1 + .28 * (h - 1)) * np.sin(h * ph + h * .4) + db(-29 - 2.2 * h) * a ** .75 * (nz * np.sin(h * ph) + nb_ * np.cos(h * ph))
    air = g.standard_normal(n); y += bp(air, 1500, 7500, 1) * a ** .8 * db(-38) + bp(air, 900, 5200, 1) * chf * db(-25) + bp(g.standard_normal(n), 300, 1400, 1) * chf * db(-27); return y

# ---------------------------------------------------------------- 鼓、锣
def dagu(v=1.0, f=74.0, seed=0, long=1.0):
    """大鼓：圆鼓皮的各阶振动，落槌那一下皮子绷紧、音高往下滑。手机喇叭放不出 80 赫兹，靠上面几阶和槌头的声音撑住。"""
    g = rng(seed); n = int(1.9 * SR * long); t = np.arange(n) / SR; y = np.zeros(n)
    for r, a, d in ((1, 1, .52), (1.594, .72, .30), (2.136, .50, .24), (2.296, .42, .22), (2.653, .34, .19), (2.918, .28, .17), (3.156, .24, .15), (3.50, .20, .13), (4.06, .15, .11), (4.60, .11, .09), (5.55, .08, .07)):
        ff = f * r * (1 + g.uniform(-.006, .006)) * (1 + (.16 * v) * np.exp(-t / .026)); y += a * (.55 + .45 * v if r > 2 else 1) * np.sin(2 * np.pi * np.cumsum(ff) / SR + g.uniform(0, .5)) * np.exp(-t / (d * long))
    nz = g.standard_normal(n); y = y * np.clip(t / .0015, 0, 1); y += bp(nz, 180, 900, 1) * np.exp(-t / .020) * 1.5 * v + bp(nz, 900, 3800, 1) * np.exp(-t / .0065) * 1.3 * v ** 1.5 + bp(nz, 2500, 7000, 1) * np.exp(-t / .0025) * .8 * v ** 2; y = np.tanh(y * .85) / .85; return fade(y, .0005, .25) * v
def bangu(v=1.0, f=520.0, seed=0):
    """板鼓 / 鼓边：短、脆。"""
    g = rng(100 + seed); n = int(.16 * SR); t = np.arange(n) / SR; y = sum(a * np.sin(2 * np.pi * f * r * t + g.uniform(0, 6)) * np.exp(-t / d) for r, a, d in ((1, 1, .018), (1.51, .7, .013), (2.33, .6, .010), (3.7, .4, .006))); y += bp(g.standard_normal(n), 1500, 8000, 1) * np.exp(-t / .004) * 1.2; return fade(y, .0004, .02) * v * .6
def gong(v=1.0, f=98.0, dur=6.0, seed=0, bloom=.22):
    """大锣：六七十个不成倍数的分音，高的先憋着，过一会儿才铺开。"""
    g = rng(200 + seed); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros((n, 2)); F = np.concatenate([[f, f * 1.006, f * 1.48, f * 1.52, f * 2.03, f * 2.61, f * 2.66], f * np.exp(g.uniform(math.log(2.8), math.log(42), 64))])
    for i, ff in enumerate(F):
        r = ff / f; a = r ** -.62 * g.uniform(.5, 1); d = dur * .42 * r ** -.42; on = 1 - np.exp(-t / (.004 + bloom * min(1, (r - 1) / 9) * g.uniform(.4, 1.3))); x = a * np.sin(2 * np.pi * ff * (1 - .004 * np.exp(-t / .5)) * t + g.uniform(0, 6.28)) * np.exp(-t / d) * on; p = g.uniform(-.7, .7) if i > 6 else 0; y += pan(x, p)
    y += pan(bp(g.standard_normal(n), 120, 900, 1) * np.exp(-t / .03) * 1.2, 0); return fade(y / 5.5, .001, .6) * v
def modal(F, D, A, dur, v=1.0, seed=0, strike=.0008, noise=0.0, nb_=(2000, 9000)):
    """敲一下硬东西：几个分音各自衰减。瓷、玉、铜、铃都用它，改频率和衰减就行。"""
    g = rng(300 + seed); n = int(dur * SR); t = np.arange(n) / SR; y = sum(a * np.sin(2 * np.pi * f * t + g.uniform(0, 6.28)) * np.exp(-t / d) for f, d, a in zip(F, D, A)) * np.clip(t / strike, 0, 1)
    if noise: y += bp(g.standard_normal(n), *nb_, 1) * np.exp(-t / .003) * noise
    return fade(y, .0003, min(.05, dur * .2)) * v

# ---------------------------------------------------------------- 混响：分频段衰减的噪声脉冲，左右不相关
def ir(t60=2.4, pre=.018, dark=.5, seed=7, er=.5):
    n = int((t60 * 1.15 + pre) * SR); g = rng(seed); t = np.arange(n) / SR; y = np.zeros((n, 2)); B = [(60, 250, 1.10), (250, 700, 1.0), (700, 1800, .90), (1800, 4500, .90 - .35 * dark), (4500, 11000, .62 - .35 * dark)]
    for lo, hi, k in B: y += bp(g.standard_normal((n, 2)), lo, hi, 2) * np.exp(-6.91 * t / (t60 * k))[:, None] * (1 if lo < 1800 else 1 - .3 * dark)
    y *= (1 - np.exp(-t / .012))[:, None]
    for k in range(10): i = int((.006 + .011 * k + g.uniform(0, .008)) * SR); c = g.integers(0, 2); y[i, c] += er * 12 * (.8 ** k) * g.choice((-1, 1))
    y = np.roll(y, int(pre * SR), 0); y[:int(pre * SR)] = 0; return y / np.sqrt((y ** 2).sum(0)).mean()
def wet(x, h): return np.stack([signal.fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], -1)

@nb.njit(cache=True)
def _env(x, a, r):
    y = np.zeros(len(x)); e = 0.0
    for i in range(len(x)): c = a if x[i] > e else r; e = c * e + (1 - c) * x[i]; y[i] = e
    return y
def comp(x, th=-18.0, ratio=2.0, at=.012, rel=.18, knee=6.0, side=None):
    """总线压缩，左右一起压。"""
    s = np.abs(x if side is None else side).max(1); e = 20 * np.log10(_env(s, math.exp(-1 / (at * SR)), math.exp(-1 / (rel * SR))) + 1e-9); o = e - th; g = np.where(o < -knee / 2, 0, np.where(o > knee / 2, o, (o + knee / 2) ** 2 / (2 * knee))) * (1 / ratio - 1); return x * db(g)[:, None]
def limit(x, ceil=-1.0, look=.004, rel=.09):
    """真峰值限幅：4 倍过采样找峰，提前把增益压下来。"""
    c = db(ceil); pk = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1); pk = pk[:len(x) * 4].reshape(-1, 4).max(1); need = np.minimum(1, c / np.maximum(pk, 1e-9)); L = int(look * SR); from_ = np.lib.stride_tricks.sliding_window_view(np.pad(need, (L, L), constant_values=1), 2 * L + 1).min(1); inv = _env(1 / from_, 0.0, math.exp(-1 / (rel * SR))); g = 1 / np.maximum(inv, 1); w = np.hanning(L | 1); g = np.convolve(np.pad(g, (L // 2, L // 2), mode='edge'), w / w.sum(), 'valid')[:len(x)]; return x * np.minimum(g, 1)[:, None]
def lufs(x):
    """BS.1770 响度（整段、带门限）。"""
    a = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0); a = signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], a, axis=0); w, h = int(.4 * SR), int(.1 * SR); c = np.concatenate([[0], np.cumsum((a ** 2).sum(1))]); k = np.arange(0, len(x) - w, h); z = (c[k + w] - c[k]) / w; l = -.691 + 10 * np.log10(z + 1e-12); z1 = z[l > -70]; th = -.691 + 10 * np.log10(z1.mean()) - 10; return -.691 + 10 * np.log10(z[l > max(th, -70)].mean())

# ---------------------------------------------------------------- 古筝：一条会衰减的弦（Karplus–Strong），指甲在弦的八分之一处拨
@nb.njit(cache=True)
def _ks(exc, D, g, b):
    n = len(D); N = int(D.max()) + 8; buf = np.zeros(N); y = np.zeros(n); l = 0.0
    for i in range(n):
        r = i - D[i]; k = int(math.floor(r)); u = r - k
        p0 = buf[(k - 1) % N] if k >= 1 else 0.0; p1 = buf[k % N] if k >= 0 else 0.0; p2 = buf[(k + 1) % N] if k + 1 >= 0 else 0.0; p3 = buf[(k + 2) % N] if k + 2 >= 0 else 0.0; s = p1 + .5 * u * (p2 - p0 + u * (2 * p0 - 5 * p1 + 4 * p2 - p3 + u * (3 * (p1 - p2) + p3 - p0)))
        l = s * (1 - b) + l * b; v = (exc[i] if i < len(exc) else 0.0) + g * l; buf[i % N] = v; y[i] = v
    return y
def zheng(m, v=.8, dur=2.2, up=0.0, yin=0.0, seed=0, bright=1.0):
    """一根筝弦。up：先弹低 up 个半音再按上去（上滑音）；yin：余音里的吟（颤）。"""
    g = rng(1000 + seed + int(m * 7)); n = int(dur * SR); t = np.arange(n) / SR; f = hz(m); c = m + .16 * v * np.exp(-t / .045)
    if up: c = c - up * (1 - 1 / (1 + np.exp(-(t - .13) / .020)))
    if yin: c = c + yin * .22 * np.clip((t - .22) / .3, 0, 1) * np.sin(2 * np.pi * 5.4 * t)
    F = hz(c); q = 12 / (8.686 * f * (2 * math.pi * f / SR) ** 2); b = float(np.clip(.66 - .30 * v * bright, .05, min(.75, (2 * q + 1 - math.sqrt(4 * q + 1)) / (2 * q)))); P = SR / F; D = P - b / (1 - b); L = int(SR / f); e = g.standard_normal(L * 2); e = lp(lp(e, 700 + 2600 * v ** 1.5 * bright + f, 1), 1600 + 5200 * v * bright + f, 1); e[:L] *= np.linspace(1, .4, L); e[L:] = 0; k = max(1, int(L * .125)); e2 = e.copy(); e2[k:] -= .9 * e[:-k]
    T60 = np.clip(8.5 * 2 ** (-(m - 50) / 17), 1.5, 9); y = _ks(e2, D, 10 ** (-3 / (f * T60)), b); y /= np.abs(y[:int(.2 * SR)]).max() + 1e-9
    body = y + .55 * bp(y, 150, 260, 1) + .45 * bp(y, 380, 620, 1) + .25 * bp(y, 1100, 1900, 1); nail = bp(g.standard_normal(n), 2600, 9000, 1) * np.exp(-t / .0020) * .16 * v; return fade(hp(body, f * .6, 1) + nail, .0004, min(.35, dur * .3)) * v * .8
