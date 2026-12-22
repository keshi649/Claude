"""音色：钟、鼓、锣、镲、瓷、木、火花、脚步、风声、人群……每个函数返回单声道波形（已归一到约 ±1）"""
from dsp import *
from functools import lru_cache
from scipy.signal import lfilter
def ring(x, f, dec): w = 2 * np.pi * f / SR; q = np.exp(-1 / (dec * SR)); return lfilter([np.sin(w)], [1, -2 * q * np.cos(w), q * q], x)  # 一个会响的共振
def metal(d, r, n, lo, hi, dec, tilt=-.5, rise=.01, hold=.03, p=1.0): # 锣镲的“哗”：几百个挤在一起的共振，用一小团噪声去敲
    t = T(d); y = np.zeros(len(t)); f = lo * (hi / lo) ** (np.sort(r.random(n)) ** p); X = [r.standard_normal(len(t)) * np.minimum(1, t / rise) * np.exp(-t / hold) for _ in range(6)]
    for i, v in enumerate(f): dc = dec * (v / lo) ** -.38 * r.uniform(.5, 1.5); y += ring(X[i % 6], v, dc) * v ** (tilt + .5) * r.uniform(.3, 1) / dc ** .5
    return norm(y)
def bell(f=220.0, d=5.0, seed=1, bright=1.0): # 编钟：双音、泛音不齐
    r = rs(seed); R = [0.5, 1, 1.19, 1.52, 2.0, 2.47, 2.92, 3.76, 4.6, 5.8, 7.1, 8.9]; A = [0.35, 1, 0.55, 0.35, 0.5, 0.3, 0.26, 0.2, 0.14, 0.10, 0.07, 0.05]
    y = modal(d, [f * x for x in R], [a * (bright if i > 4 else 1) for i, a in enumerate(A)], [d * 0.42 / (0.6 + 0.35 * x) for x in R], r); y += 0.25 * bp(noise(d, r), 1500, 7000) * env(d, 0.001, 0.02); return norm(y * env(d, 0.002, p=0.6))
def chime(f=1800.0, d=1.8, seed=1): r = rs(seed); R = [1, 2.76, 5.4, 8.93]; return norm(modal(d, [f * x for x in R], [1, 0.45, 0.2, 0.08], [d * 0.35, d * 0.2, d * 0.1, d * 0.05], r) * env(d, 0.001))
def pluck(f=440.0, d=1.2, seed=1, damp=0.5): # 弹拨：弦的拨一下（KS）
    r = rs(seed); n = int(d * SR); P = int(SR / f); b = lp(r.uniform(-1, 1, P), 7000) ; y = np.zeros(n); y[:P] = b; g = 0.9965 ** (440 / f * 0.6 + 0.4)
    for i in range(P, n, P): k = min(P, n - i); prev = y[i - P:i]; s = np.roll(prev, 1); s[0] = y[i - P - 1] if i - P - 1 >= 0 else 0; y[i:i + k] = (g * ((1 - damp * 0.5) * prev + damp * 0.5 * s))[:k]
    return norm(hp(y, 80) * env(d, 0.0005, p=0.7))
def taiko(f=62.0, d=1.6, seed=1, hard=1.0):
    r = rs(seed); t = T(d); gl = lambda t: 1 + 0.9 * np.exp(-t / 0.028); y = modal(d, [f, f * 1.59, f * 2.14, f * 2.65, f * 3.5], [1, 0.5, 0.35, 0.22, 0.12], [0.42, 0.22, 0.16, 0.12, 0.08], r, gl); y += 0.55 * hard * bp(noise(d, r), 250, 2600) * env(d, 0.001, 0.022); return norm(np.tanh(1.7 * y))
def boom(d=3.0, seed=1): # 大爆炸：下潜的低音 + 一团噪声 + 金属
    r = rs(seed); t = T(d); f = 34 + 70 * np.exp(-t / 0.11); lo = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.75); n1 = lp(noise(d, r), 900) * np.exp(-t / 0.35) * 1.6; n2 = bp(noise(d, r), 800, 7000) * np.exp(-t / 0.09) * 0.9; cr = bp(noise(d, r), 90, 420) * np.exp(-t / 0.9) * 0.9
    return norm(np.tanh(1.8 * (lo * 1.15 + n1 + n2 + cr)) * env(d, 0.001, p=0.5))
def debris(d=1.6, n=60, lo=300, hi=2200, seed=1, dec=0.05, spread=0.5): # 碎块落地
    r = rs(seed); y = np.zeros(int((d + 0.5) * SR))
    for _ in range(n):
        t0 = d * r.random() ** (1 / spread * 0.7); f = np.exp(r.uniform(np.log(lo), np.log(hi))); q = 0.16; s = modal(q, [f, f * 1.7, f * 2.6], [1, 0.6, 0.3], [dec, dec * 0.6, dec * 0.4], r) + 0.5 * bp(noise(q, r), f, f * 3) * env(q, 0.0005, 0.008); i = int(t0 * SR); g = r.random() ** 1.5 * (1 - 0.7 * t0 / d); y[i:i + len(s)] += s[:len(y) - i] * g
    return norm(y)
def ceramic(d=1.8, n=110, seed=1): # 瓷器碎
    r = rs(seed); y = np.zeros(int((d + 0.7) * SR)); L = int(0.5 * SR)
    b = bp(noise(0.5, r), 1500, 14000) * env(0.5, 0.0005, 0.045) * 1.6 + bp(noise(0.5, r), 200, 900) * env(0.5, 0.0005, 0.06); y[:L] += b[:L]
    for k in range(n):
        t0 = 0 if k < 14 else d * r.random() ** 2.4; f = np.exp(r.uniform(np.log(1700), np.log(8800))); de = r.uniform(0.02, 0.11); s = modal(0.45, [f, f * 1.51, f * 2.31, f * 0.53], [1, 0.6, 0.35, 0.25], [de, de * 0.7, de * 0.4, de], r); i = int(t0 * SR); g = (0.9 if k < 14 else 0.55 * r.random()) * (1 - 0.6 * t0 / d); y[i:i + len(s)] += s[:len(y) - i] * g
    return norm(np.tanh(1.3 * norm(y) ))
def crack(d=0.5, seed=1, n=26): # 开裂
    r = rs(seed); y = np.zeros(int((d + 0.1) * SR))
    for _ in range(n): t0 = d * r.random() ** 0.8; q = 0.05; s = bp(noise(q, r), r.uniform(700, 2500), r.uniform(3500, 9000)) * env(q, 0.0003, r.uniform(0.002, 0.012)); i = int(t0 * SR); y[i:i + len(s)] += s * r.random() ** 1.2 * (0.4 + t0 / d)
    return norm(y)
def whoosh(d=0.6, f0=400, f1=2400, seed=1, p=1.0, peak=0.6, bw=0.75):
    r = rs(seed); x = stft_sweep(noise(d, r), f0, f1, bw, p); t = T(d) / d; e = np.where(t < peak, (t / peak) ** 2.2, ((1 - t) / (1 - peak)) ** 1.6); return norm(x[:len(e)] * e)
def riser(d=1.0, f0=200, f1=5000, seed=1): r = rs(seed); t = T(d) / d; return norm((stft_sweep(noise(d, r), f0, f1, 0.5, 1.4) + 0.12 * sweep(d, f0 * 0.5, f1 * 0.35, 1.6)) * t ** 2.4)
def shimmer(d=1.5, seed=1, n=40, lo=2200, hi=8000): # 金粉一样的叮叮
    r = rs(seed); y = np.zeros(int((d + 0.6) * SR)); sc = [0, 2, 4, 7, 9]
    for _ in range(n): f = 1174.66 * 2 ** ((sc[r.integers(5)] + 12 * r.integers(0, 3)) / 12); s = modal(0.5, [f, f * 2.76], [1, 0.25], [r.uniform(0.05, 0.2), 0.05], r); i = int(d * r.random() * SR); y[i:i + len(s)] += s[:len(y) - i] * r.random() ** 1.5
    return norm(y)
@lru_cache(None)
def sizzle(d=2.0, seed=1, rate=900, dec=0.8, lo=2600, hi=12500, grain=.55, bed=.45): # 铁花噼里啪啦：细密的沙沙声 + 一粒一粒崩开的脆响
    r = rs(seed); n = int(d * SR); y = np.zeros(n); k = r.poisson(rate * d); i = (r.random(k) ** 1.4 * n).astype(int); np.add.at(y, np.clip(i, 0, n - 1), r.standard_normal(k) * r.random(k) ** 3); w = np.clip(1 + .9 * norm(lp(noise(d, r), 25)), .1, 2); y = norm(bp(y, lo, hi)) + bed * norm(bp(noise(d, r), lo, hi) * w); c = np.zeros(n + 4000)
    for _ in range(int(rate * d / 26)): q = .02; f = r.uniform(3000, 9000); s = bp(noise(q, r), f * .7, f * 1.5) * env(q, .0001, r.uniform(.0006, .0025)); j = int(r.random() ** 1.3 * n); c[j:j + len(s)] += s * r.random() ** 2.5
    return norm((y + grain * norm(c[:n])) * np.exp(-T(d) / dec) * env(d, .004, p=.4))
@lru_cache(None)
def firework(d=2.4, seed=1): # 远处的烟花：嘭（带回声），隔一会儿才噼里啪啦散开
    r = rs(seed); t = T(d); f = 40 + 75 * np.exp(-t / .035); b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .20) + 1.5 * norm(lp(noise(d, r), 700)) * np.exp(-t / .10) + .5 * norm(bp(noise(d, r), 600, 3500)) * np.exp(-t / .030); y = np.tanh(1.5 * b)
    for dl, g, lo in ((.17, .34, 420), (.31, .22, 300), (.52, .14, 240)): k = int(dl * SR); y[k:] += lp(y[:-k], lo) * g * 1.6
    c = np.zeros(len(t) + 4000); n = int(130 + 60 * r.random())
    for _ in range(n): t0 = .20 + abs(r.normal(.42, .30)); q = .028; fc = r.uniform(1100, 5200); s = bp(noise(q, r), fc * .55, fc * 1.8) * env(q, .0002, r.uniform(.0015, .005)); j = int(t0 * SR); (c[j:j + len(s)].__iadd__(s * r.uniform(.15, 1) ** 1.6) if j + len(s) < len(c) else None)
    return norm(y + .62 * norm(c[:len(t)]) + .10 * norm(bp(noise(d, r), 2500, 9000) * np.clip((t - .1) / .2, 0, 1) * np.exp(-np.maximum(0, t - .3) / .35)))
def step(seed=1, f=170, soft=1.0): r = rs(seed); d = 0.09; return norm(modal(d, [f, f * 1.9], [1, 0.3], [0.018, 0.01], r) + 0.35 * soft * bp(noise(d, r), 400, 2600) * env(d, 0.001, 0.010))
def thud(d=0.5, seed=1, f=70): r = rs(seed); t = T(d); return norm(np.tanh(1.5 * (np.sin(2 * np.pi * np.cumsum(f + 90 * np.exp(-t / 0.02)) / SR) * np.exp(-t / 0.10) + 0.7 * lp(noise(d, r), 600) * np.exp(-t / 0.05))))
@lru_cache(None)
def dagong(d=3.2, f=165, seed=1): # 京剧大锣：一声“仓”，音高往下掉，后面跟着一片哗哗的金属声
    r = rs(seed); t = T(d); gl = lambda t: 1 + .17 * np.exp(-t / .16); R = [1, 1.43, 1.74, 2.13, 2.61, 3.02, 3.55, 4.1, 4.9]
    tone = norm(modal(d, [f * 1.55 * x for x in R], [1, .75, .9, .6, .65, .5, .42, .3, .22], [.62 / (.75 + .22 * x) for x in R], r, gl)); wash = metal(d, r, 150, f * 3.2, 9500, .75, -.75, .022, .06); hit = lp(noise(d, r), 900) * np.exp(-t / .012); low = np.sin(2 * np.pi * np.cumsum(f * .62 * (1 + .25 * np.exp(-t / .05))) / SR) * np.exp(-t / .22)
    return norm((tone * .85 + wash * .95 + norm(hit) * .5 + low * .55) * env(d, .001, p=.7))
@lru_cache(None)
def xiaoluo(d=0.7, f=720, seed=1): # 小锣：“台”，音高往上翘
    r = rs(seed); gl = lambda t: 1 - .13 * np.exp(-t / .055); R = [1, 1.52, 2.2, 2.9, 3.8, 5.1]; return norm(norm(modal(d, [f * x for x in R], [1, .6, .55, .4, .3, .2], [.20, .15, .12, .09, .07, .05], r, gl)) + .32 * metal(d, r, 60, f * 2.4, 11000, .13, -.5, .002, .008) + .25 * bp(noise(d, r), 1500, 8000) * env(d, .0005, .006))
@lru_cache(None)
def bo(d=0.9, seed=1, dec=0.16): # 铙钹：“才”
    r = rs(seed); return norm(metal(d, r, 170, 420, 13500, dec * 2.4, -.35, .0015, .010, .85) + .35 * norm(metal(d, r, 24, 380, 1500, dec * 1.6, -.4, .001, .004)) + .22 * bp(noise(d, r), 2500, 12000) * env(d, .0005, dec * .35))
def banzi(f=1150, seed=1): r = rs(seed); d = 0.12; return norm(modal(d, [f, f * 1.47, f * 2.09, f * 3.1], [1, .7, .5, .3], [.018, .012, .009, .006], r) + 0.4 * bp(noise(d, r), 1500, 7000) * env(d, 0.0004, 0.004))
@lru_cache(None)
def crowd(d=2.5, seed=1, n=46, up=1.0): # 人群“哇——”：每个人一把嗓子（声门脉冲 + 共鸣峰 + 气声），再加拍手和口哨
    r = rs(seed); N = int(d * SR); y = np.zeros(N); t = T(d); V = [(760, 1180, 2700), (640, 1000, 2500), (430, 780, 2450), (560, 1700, 2650)]
    for i in range(n):
        f0 = r.uniform(170, 300) if i % 2 else r.uniform(280, 520); a = r.uniform(0, .30) * d; L = r.uniform(.45, .95) * (d - a); u = np.clip((t - a) / L, 0, 1); k = (u > 0) & (u < 1); gl = 1 + up * (.35 * np.sin(np.pi * np.clip(u * 1.15, 0, 1)) - .10 * u); jit = 1 + .012 * lp(noise(d, r), 18) * 40 + .018 * np.sin(2 * np.pi * r.uniform(4.5, 6.5) * t + r.uniform(0, 6)); ph = np.cumsum(f0 * gl * jit) / SR % 1
        g = np.where(ph < .6, np.sin(np.pi * ph / .6) ** 2, 0); g = np.diff(g, prepend=0) * SR / f0 / 9; s = g + noise(d, r) * .16 * (.4 + .6 * (ph < .5)); F = r.uniform(.92, 1.18); v = V[r.integers(4)]; q = sum(w * ring(s, fc * F, 1 / (np.pi * b)) * b / 900 for fc, b, w in ((v[0], 90, 1), (v[1], 110, .8), (v[2], 160, .45), (3600, 220, .22))); y += q / (np.std(q[k]) + 1e-9) * k * np.sin(np.pi * u) ** .55 * r.uniform(.25, 1)
    y /= np.std(y); c = np.zeros(N + SR)
    for _ in range(int(n * .6)): # 拍手
        hz = r.uniform(3.6, 5.6); t0 = r.uniform(0, .4) * d; fc = r.uniform(900, 2100); g = r.uniform(.2, 1)
        while t0 < d - .1: q = .05; s = bp(noise(q, r), fc * .6, fc * 2.4) * env(q, .0004, .007); i = int(t0 * SR); c[i:i + len(s)] += s * g * r.uniform(.6, 1); t0 += 1 / hz * r.uniform(.9, 1.1)
    c = c[:N] / np.std(c[:N]); w = np.zeros(N)
    for _ in range(2): a = r.uniform(.15, .55) * d; q = r.uniform(.35, .6); tt = T(q); f = r.uniform(1900, 2500) * (1 + .35 * np.sin(np.pi * tt / q)); s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / q) ** .5; i = int(a * SR); m = min(len(s), N - i); w[i:i + m] += s[:m]
    return norm((y + .55 * c + .30 * w) * np.minimum(1, t / .12) * np.clip((d - t) / (.35 * d), 0, 1))
@lru_cache(None)
def splash(d=2.4, seed=1, wet=.35, low=.35, tau=.38, tail=1.0, att=.03): # 大浪拍下来：四段各自抖动的“哗”，加很多很多小气泡
    r = rs(seed); t = T(d); y = np.zeros(len(t))
    for lo, hi, g, a in ((250, 700, .8, .8), (700, 1800, 1., 1.), (1800, 4500, .9, 1.2), (4500, 11000, .55, 1.35)):
        w = np.clip(1 + .8 * norm(lp(noise(d, r), 45)) + .4 * norm(lp(noise(d, r), 8)), .05, 4); y += g * norm(bp(noise(d, r), lo, hi) * w * np.minimum(1, t / att) * (np.exp(-t / (tau * a)) + .32 * np.exp(-t / (tail * a))))
    n = int(900 * d); b = np.zeros(len(t) + 4000); t0 = np.where(r.random(n) < .6, r.exponential(tau, n), r.exponential(tail, n)) + att * r.random(n)
    for k in range(n):
        f = 500 * 13 ** (r.random() ** 1.1); de = r.uniform(.002, .010) * (1500 / f) ** .5; q = min(.06, de * 6); tt = T(q); j = int(t0[k] * SR)
        if j + len(tt) < len(b): b[j:j + len(tt)] += np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * r.random() * tt / q)) / SR + r.uniform(0, 6)) * np.exp(-tt / de) * np.minimum(1, tt / .0005) * r.random() ** 2.5
    return norm((norm(y) + wet * norm(b[:len(t)]) + low * norm(lp(noise(d, r), 170) * np.exp(-t / .2) * np.minimum(1, t / .015))) * np.clip((d - t) / (.3 * d), 0, 1))
def bubble(f=600, seed=1): q = 0.11; return norm(np.sin(2 * np.pi * np.cumsum(f * (1 + 1.3 * (T(q) / q) ** 1.5)) / SR) * env(q, 0.004, 0.03))
def pop(f=520, seed=1): r = rs(seed); q = 0.14; return norm(np.sin(2 * np.pi * np.cumsum(f * (0.55 + 0.75 * np.minimum(1, T(q) / 0.03))) / SR) * env(q, 0.002, 0.035) + 0.25 * bp(noise(q, r), 900, 5000) * env(q, 0.0005, 0.006))
def gulp(seed=1): q = 0.24; t = T(q); f = 210 - 90 * np.sin(np.pi * np.minimum(1, t / 0.16)) + 60 * (t > 0.16); return norm(lp(2 * (np.cumsum(f) / SR % 1) - 1, 520) * env(q, 0.02, p=0.8))
@lru_cache(None)
def grind(d=0.3, seed=1): # 石头磨石头：一下一下地蹭
    r = rs(seed); n = int(d * SR); x = np.zeros(n); t0 = 0.0
    while t0 < d: j = int(t0 * SR); m = min(n - j, int(r.uniform(.003, .012) * SR)); x[j:j + m] += r.standard_normal(m) * np.linspace(1, .1, m) * r.uniform(.3, 1); t0 += r.uniform(.008, .026)
    y = sum(w * norm(ring(x, fc, 1 / (np.pi * b))) for fc, b, w in ((170, 60, .8), (310, 80, 1), (690, 160, .7), (1350, 300, .5), (2700, 700, .35))); return norm((y + .5 * norm(bp(noise(d, r), 60, 220))) * env(d, .02, p=.4))
def rumble(d=1.0, seed=1, f=90): r = rs(seed); return norm(lp(noise(d, r), f, 3) * (0.7 + 0.3 * np.sin(2 * np.pi * 11 * T(d))))
def roll(d=5.0, seed=1): # 木轴在桌上滚
    r = rs(seed); t = T(d); n = bp(noise(d, r), 70, 520); am = 0.55 + 0.45 * np.sin(2 * np.pi * 5.2 * t) ** 2; return norm(n * am + 0.25 * bp(noise(d, r), 900, 3200) * am ** 2)
@lru_cache(None)
def roar(d=1.6, seed=1): # 龙吟：粗的声门脉冲，一半是气声，带喉咙里的抖
    r = rs(seed); t = T(d); u = t / d; j = norm(lp(noise(d, r), 30)); f = (52 + 46 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)) ** .8) * (1 + .10 * j); ph = np.cumsum(f) / SR; g = (ph % 1) ** 2 - .33 + .5 * ((ph * .5) % 1) - .25; am = .55 + .45 * np.sin(2 * np.pi * np.cumsum(27 + 6 * j) / SR); s = g * 1.0 + noise(d, r) * .42 * ((ph % 1) < .55); s = np.tanh(2.2 * s) * am; k = 1 + .35 * np.sin(np.pi * u)
    y = sum(w * norm(ring(s, fc, 1 / (np.pi * b))) for fc, b, w in ((300, 110, 1), (560, 150, .9), (980, 200, .55), (2300, 420, .24))) + .8 * norm(lp(s, 190)) + .30 * norm(bp(noise(d, r), 900, 5200)) * am; return norm(np.tanh(1.6 * norm(y)) * np.minimum(1, t / .10) * np.clip((d - t) / (.45 * d), 0, 1) ** 1.2)
def crane(seed=1): # 鹤叫两声
    y = np.zeros(int(0.9 * SR)); r = rs(seed)
    for k, t0 in enumerate([0, 0.42]): q = 0.34; t = T(q); f = 860 * (1 + 0.16 * np.sin(np.pi * t / q)) * (1 + 0.012 * np.sin(2 * np.pi * 38 * t)); s = 2 * (np.cumsum(f) / SR % 1) - 1; s = bp(s, 900, 4200) * env(q, 0.02, p=0.7) * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * t)); i = int(t0 * SR); y[i:i + len(s)] += s
    return norm(y)
def rattle(d, f0, f1, seed=1): # 瓶底磕桌子，越磕越快（f0→f1 次/秒）
    r = rs(seed); y = np.zeros(int((d + 0.3) * SR)); t = 0.0
    while t < d: q = 0.2; f = r.uniform(880, 1050); s = modal(q, [f, f * 1.62, f * 2.9, f * 0.31], [1, 0.5, 0.25, 0.8], [0.045, 0.03, 0.015, 0.03], r); i = int(t * SR); y[i:i + len(s)] += s[:len(y) - i] * r.uniform(0.6, 1); t += 1 / (f0 * (f1 / f0) ** (t / d))
    return norm(y)
def whistle(d=1.0, f0=1500, f1=420, seed=1): t = T(d); f = f0 * (f1 / f0) ** (t / d); r = rs(seed); return norm((np.sin(2 * np.pi * np.cumsum(f * (1 + 0.006 * np.sin(2 * np.pi * 7 * t))) / SR) + 0.25 * stft_sweep(noise(d, r), f0, f1, 0.12)[:len(t)]) * np.minimum(1, t / 0.12) * np.clip((d - t) / 0.05, 0, 1))
@lru_cache(None)
def fire(d=4.0, seed=1): # 灯火、火盆：呼呼的底 + 细碎的噼啪
    r = rs(seed); n = int(d * SR); fl = np.clip(1 + .8 * norm(lp(noise(d, r), 6)), .3, 3); y = sizzle(d, seed + 50, 500, 1e9, 1500, 12000, .9, .5) + .22 * norm(bp(noise(d, r), 60, 380) * fl); c = np.zeros(n + 6000)
    for _ in range(int(5 * d)): q = .02; fc = r.uniform(900, 4000); s = bp(noise(q, r), fc * .6, fc * 2) * env(q, .0001, r.uniform(.0006, .002)); j = int(r.random() * n); c[j:j + len(s)] += s * r.random() ** 1.5
    return norm(y + .8 * norm(c[:n]))
def wind(d=4.0, f=500, seed=1): r = rs(seed); t = T(d); return norm(stft_sweep(noise(d, r), f, f * 1.3, 0.8)[:len(t)] * (0.7 + 0.3 * np.sin(2 * np.pi * 0.31 * t + seed)))
def drone(d=4.0, f=55.0, seed=1): t = T(d); r = rs(seed); return norm(sum(np.sin(2 * np.pi * f * k * t * (1 + r.uniform(-1, 1) * 0.0012) + r.uniform(0, 6)) / k ** 1.3 * (0.75 + 0.25 * np.sin(2 * np.pi * r.uniform(0.07, 0.2) * t + r.uniform(0, 6))) for k in range(1, 8)))
@lru_cache(None)
def stamp(seed=1): # 套版：厚木版“嗒”地压到纸上
    r = rs(seed); d = .55; t = T(d); lo = np.sin(2 * np.pi * np.cumsum(78 + 130 * np.exp(-t / .010)) / SR) * np.exp(-t / .07); w = norm(modal(d, [212, 337, 505, 748, 1130, 1690], [1, .9, .7, .5, .35, .22], [.055, .045, .034, .025, .016, .010], r)); return norm(lo + .95 * w + .55 * norm(bp(noise(d, r), 500, 4200)) * np.exp(-t / .009) + .20 * norm(bp(noise(d, r), 1500, 7000)) * np.exp(-t / .05))
def paper(d=0.35, seed=1): r = rs(seed); return norm(bp(noise(d, r), 1800, 9500) * (0.4 + 0.6 * np.abs(lp(noise(d, r), 60)) * 25) * env(d, 0.03, p=1.2))
def arrow(d=.30, seed=1): r = rs(seed); t = T(d) / d; x = stft_sweep(noise(d, r), 3600, 900, .45, .8); return norm((x[:len(t)] + .25 * np.sin(2 * np.pi * np.cumsum(1500 * (1 - .45 * t)) / SR) * np.std(x)) * np.minimum(1, t / .5) ** 1.5 * np.clip((1 - t) / .12, 0, 1))  # 箭：嗖
def stick(seed=1): # 箭扎进土里：咄，尾巴嗡嗡地抖
    r = rs(seed); d = .6; t = T(d); f = r.uniform(46, 60); b = np.sin(2 * np.pi * f * t) ; q = norm(modal(d, [196, 402, 655], [1, .6, .35], [.10, .06, .03], r)) * (.35 + .65 * np.abs(b)); return norm(.9 * np.sin(2 * np.pi * np.cumsum(95 + 150 * np.exp(-t / .008)) / SR) * np.exp(-t / .035) + .7 * norm(bp(noise(d, r), 400, 3600)) * np.exp(-t / .006) + .42 * q)
