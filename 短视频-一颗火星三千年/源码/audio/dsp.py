"""合成音效用的小工具：全部现场算出来，没有采样。"""
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve
SR = 48000
def rs(seed): return np.random.default_rng(seed)
def T(d): return np.arange(int(d * SR)) / SR
def noise(d, r): return r.standard_normal(int(d * SR))
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [max(lo, 20) / (SR / 2), min(hi, SR / 2 - 200) / (SR / 2)], "band", output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, min(f, SR / 2 - 200) / (SR / 2), output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f / (SR / 2), "high", output="sos"), x)
def env(d, a=0.005, dec=None, p=1.0):
    t = T(d); e = np.minimum(1, t / max(a, 1e-4)); return e * (np.exp(-t / dec) if dec else np.power(np.clip(1 - t / d, 0, 1), p))
def norm(x, g=1.0): m = np.max(np.abs(x)) + 1e-9; return x / m * g
def modal(d, fs, amps, decs, r=None, glide=None):
    """一组会衰减的泛音：钟、瓷、木头都用它。glide：音高随时间的倍数曲线"""
    t = T(d); y = np.zeros_like(t); r = r or rs(1)
    for f, a, de in zip(fs, amps, decs):
        if f > SR / 2 - 500: continue
        ph = 2 * np.pi * f * t if glide is None else 2 * np.pi * f * np.cumsum(glide(t)) / SR
        y += a * np.sin(ph + r.uniform(0, 6.28)) * np.exp(-t / de)
    return y
def sweep(d, f0, f1, p=1.0): t = T(d) / d; f = f0 * (f1 / f0) ** (t ** p); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def svf(x, fc, q=1.5):
    """中心频率会动的带通（状态变量滤波器，分块算）"""
    n = len(x); fc = np.broadcast_to(fc, n) if np.ndim(fc) else np.full(n, fc); y = np.zeros(n); lo = bd = 0.0; k = 1 / q
    f = 2 * np.sin(np.pi * np.clip(fc, 30, 9000) / SR)
    for i in range(n): hi = x[i] - lo - k * bd; bd += f[i] * hi; lo += f[i] * bd; y[i] = bd
    return y
def stft_sweep(x, f0, f1, bw=0.7, p=1.0, N=2048):
    """宽一点的扫频带通，用短时傅里叶做，快"""
    h = N // 4; w = np.hanning(N); pad = np.concatenate([np.zeros(N), x, np.zeros(N)]); out = np.zeros_like(pad); fr = np.fft.rfftfreq(N, 1 / SR); n = (len(pad) - N) // h
    for i in range(n):
        k = np.clip((i * h - N / 2) / max(len(x), 1), 0, 1) ** p; fc = f0 * (f1 / f0) ** k; X = np.fft.rfft(pad[i * h:i * h + N] * w); X *= np.exp(-0.5 * (np.log2(np.maximum(fr, 1) / fc) / bw) ** 2); out[i * h:i * h + N] += np.fft.irfft(X) * w
    return out[N:N + len(x)] / 1.5
_ir = {}
def reverb(x, size=1.2, wet=0.3, bright=6000, pre=0.012):
    """x: (n,) 或 (n,2) → (n+尾巴,2)"""
    k = (size, bright)
    if k not in _ir:
        r = rs(int(size * 100)); d = size * 1.6; t = T(d); ir = np.stack([lp(hp(r.standard_normal(len(t)), 160), bright) * np.exp(-t * 6.9 / size) for _ in range(2)], 1); ir /= np.sqrt((ir ** 2).sum(0)); _ir[k] = ir
    ir = _ir[k]; s = x if x.ndim == 2 else np.stack([x, x], 1); p = int(pre * SR)
    y = np.stack([fftconvolve(s[:, c], ir[:, c]) for c in range(2)], 1); o = np.zeros((len(y) + p, 2)); o[p:] = y * wet; o[:len(s)] += s; return o
def pan(x, p): # p：-1 左 … 1 右，可以是数组
    a = (np.asarray(p) + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
class Mix:
    def __init__(s, dur): s.b = np.zeros((int((dur + 6) * SR), 2)); s.log = []
    def add(s, t, x, g=1.0, p=0.0, name=""):
        if x.ndim == 1: x = pan(x, p)
        i = int(round(t * SR)); x = x * g
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(s.b) - i); s.b[i:i + n] += x[:n]
        if name: s.log.append((t, name))
