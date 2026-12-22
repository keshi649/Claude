"""混音：配乐剪接 + 五条音效总线 → 母带。用法：python mix.py <配乐目录> <输出.wav>
配乐是 ACE-Step 1.5 生成的几段（不进仓库），这里只管剪哪一段、放在哪一秒。"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import resample_poly
from dsp import SR, reverb, lp, hp, bp
import sfx
D, TAIL = 45.5, 6; N = int((D + TAIL) * SR); M = sys.argv[1]; OUT = sys.argv[2]
SRC = {}
def src(n):
    if n not in SRC: x, r = sf.read(os.path.join(M, n + ".wav")); assert r == SR; SRC[n] = x if x.ndim == 2 else np.stack([x, x], 1)
    return SRC[n]
def put(bus, n, t0, t1, at, g=1.0, fi=.006, fo=.02, stop=0.0, echo=0.0):
    """把 n 的第 at 秒放到第 t0 秒，响到 t1；stop：结尾像唱片被按住；echo：断掉之后留一口混响"""
    x = src(n); a = int(at * SR); m = int((t1 - t0) * SR); y = x[a:a + m].copy()
    if len(y) < m: y = np.pad(y, ((0, m - len(y)), (0, 0)))
    if stop:
        k = int(stop * SR); u = np.arange(k) / k; pos = a + m + np.cumsum((1 - u) ** 1.3); i = np.minimum(pos.astype(int), len(x) - 2); f = (pos - i)[:, None]; z = x[i] * (1 - f) + x[i + 1] * f; y = np.concatenate([y, z * ((1 - u) ** .8)[:, None]])
    i = int(fi * SR); j = int(fo * SR); y[:i] *= np.linspace(0, 1, i)[:, None]
    if not stop: y[-j:] *= np.linspace(1, 0, j)[:, None]
    s = int(round(t0 * SR)); e = min(N, s + len(y)); bus[s:e] += y[:e - s] * g
    if echo: q = y[-int(.35 * SR):].copy(); q[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))[:, None]; w = reverb(q, 1.8, 1.0); w[:len(q)] -= q; p = e - len(q); r = min(N, p + len(w)); bus[p:r] += w[:r - p] * g * echo
def curve(K): t = np.arange(N) / SR; return np.interp(t, [k[0] for k in K], [k[1] for k in K])[:, None]
db = lambda v: 10 ** (v / 20)

def music():
    A = np.zeros((N, 2)); B = np.zeros((N, 2)); C = np.zeros((N, 2)); E = .012
    # 秦 → 明：g1 第 0 小节 = 第 4 秒（炸开那一下）；8 小节乐句正好到第 20 秒，句尾的休止落在小怪回头愣住
    at = lambda t: .441 + (t - 4.0)
    put(A, "g1", 4.0 - E, 6.0, at(4.0) - E, db(-1.0), stop=.16, echo=.55)      # 陶俑一齐看过来：音乐断掉
    put(A, "g1", 7.0 - E, 23.5, at(7.0) - E, db(0), stop=.55, echo=.5)          # 陶壳崩开：接着跑。瓶子一倒：又断掉
    # 逃命、瓶子越晃越快：垫战鼓
    put(B, "g2", 7.0 - E, 9.0, 0.0, db(-4), fi=.004, fo=.25)
    put(B, "g2", 20.0, 23.5, 16.0, db(-9), fi=1.6, fo=.05)
    # 皮影戏：对着招式的锣鼓是现敲的（sfx.py），底下再垫一层
    put(B, "g2", 25.5, 30.45, 0.0, db(-7), fi=.004, fo=.08)
    put(B, "o3", 25.5, 30.45, .25 + 2 * 2.0, db(-.5), fi=.004, fo=.08)          # 一层真的锣鼓班子：第 2 小节起
    # 今 → 年画 → 闭眼：f1 按原位放，最后一个和弦在 42.5 秒，眼睛正好合上
    put(C, "f1", 30.5 - E, D + 2, 30.489 - E, db(0), fi=.006, fo=2.0)
    A *= curve([(0, 1), (9.0, 1), (9.6, .92), (13.7, .92), (13.95, .62), (14.45, .62), (14.6, 1.05), (18.2, 1.05), (19.3, .85), (20.0, .70), (20.6, .86), (22, .92), (23.4, 1.08), (24.5, 1), (D + TAIL, 1)])
    C *= curve([(0, 1), (38.3, 1), (38.5, .86), (40.4, .86), (41.30, .80), (41.44, .42), (42.40, .36), (42.47, .92), (44, .92), (45.4, .55), (D + TAIL, 0)])
    return A, B, C

def squash(x, th=-13, ratio=1.5, att=.02, rel=.22): # 轻轻压一下总线
    h = 48; e = np.sqrt((x[: len(x) // h * h].reshape(-1, h, 2) ** 2).mean((1, 2)) + 1e-9); L = 20 * np.log10(e); s = np.empty_like(L); y = -90.0; a, r = np.exp(-h / SR / att), np.exp(-h / SR / rel)
    for i, v in enumerate(L): k = a if v > y else r; y = k * y + (1 - k) * v; s[i] = y
    g = -np.maximum(0, s - th) * (1 - 1 / ratio); g = np.interp(np.arange(len(x)), (np.arange(len(g)) + .5) * h, g); return x * db(g)[:, None]
def limit(x, ceil=-1.2, look=.004, rel=.06): # 按 4 倍过采样的真峰值限幅
    c = db(ceil); u = np.abs(resample_poly(x, 4, 1, axis=0)).max(1); pk = u[: len(x) * 4].reshape(-1, 4).max(1); g = np.minimum(1, c / np.maximum(pk, 1e-9)); w = int(look * SR) | 1; g = minimum_filter1d(g, 2 * w + 1); r = int(rel * SR) | 1
    slow = uniform_filter1d(minimum_filter1d(g, r), r); g = np.minimum(uniform_filter1d(g, w), slow); return x * g[:, None], 20 * np.log10(g.min())
def loud(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]
    f = lambda k: float(r.split(k)[1].split()[0]); return f("I:"), f("LRA:"), f("Peak:")

if __name__ == "__main__":
    S = sfx.build(); b = {k: m.b[:N] for k, m in S.items()}; b = {k: np.pad(v, ((0, N - len(v)), (0, 0))) for k, v in b.items()}
    A, B, C = music()
    # 大的撞击一响，配乐让一让
    e = np.abs(b["big"]).max(1); e = uniform_filter1d(np.maximum.reduce([np.roll(e, k) * v for k, v in ((0, 1), (1200, .85), (3600, .6), (7200, .35))]), int(.03 * SR)); duck = 1 - np.minimum(.52, .62 * e)[:, None]
    mus = (A * db(-5.0) + B * db(-4.5) + C * db(-2.0)); mus = mus * duck; mus = hp(mus.T, 32).T
    R = lambda x, size, wet, bright: reverb(x, size, wet, bright)[:N]
    fx = b["dry"] * 1.0 + R(b["hall"], 2.6, .38, 5200) + R(b["room"], .75, .24, 6500) + R(b["air"], 1.7, .22, 7000) + R(b["big"], 1.3, .12, 4200)
    fx = hp(fx.T, 30).T * db(-1.5)
    y = squash(mus + fx); y = y[: int(D * SR)]
    # 首尾相接：最后 0.02 秒落到零附近，循环播放时不爆音
    k = int(.004 * SR); y[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.03 * SR); y[-k:] *= np.linspace(1, 0, k)[:, None]
    tgt = float(os.environ.get("LUFS", -15.5)); g = 1.0
    for _ in range(4):
        z, red = limit(y * g); sf.write(OUT, z, SR, subtype="PCM_24"); I, LRA, TP = loud(OUT); g *= db(tgt - I)
        if abs(I - tgt) < .1: break
    P = np.abs(np.fft.rfft(z.mean(1))) ** 2; F = np.fft.rfftfreq(len(z), 1 / SR); print(f"响度 {I:.1f} LUFS，动态 {LRA:.1f}，真峰值 {TP:.1f} dBTP，限幅最多压 {red:.1f} dB，60 Hz 以下占 {P[F < 60].sum() / P.sum() * 100:.0f}%")
    for n, v in (("mus", mus), ("fx", fx)): sf.write(OUT.replace(".wav", f"_{n}.wav"), (v[: int(D * SR)] * g).clip(-1, 1), SR, subtype="PCM_16")
