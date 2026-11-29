"""《喝牛奶就拉肚子，只能戒奶吗？》声音：旁白配音 + 音效 + 环境声，没有配乐。
对话框和第一集一样配"哔哔"打字音。音效全部按 timeline.json 对齐，用 numpy 合成；
旁白配音（voice_cv3/，CosyVoice 3 合成）按时间轴放上去，说话时音效和环境声让一让。
成片响度约 −16 LUFS，峰值压在 −1.5 dBTP 以下。
用法：python3 audio.py out.wav
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d
from scipy.signal import butter, lfilter, resample_poly, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
TLD = json.load(open(os.path.join(HERE, 'timeline.json'), encoding='utf-8'))
LN = {l['id']: l for l in TLD['lines']}
SC = {s['name']: s for s in TLD['scenes']}
SR = 44100
DUR = TLD['duration']
N = int(SR * DUR)
rng = np.random.default_rng(23)
VOICE_LUFS = -16.0     # 配音单独的响度
BED_LUFS = -23.0       # 音效和环境声的响度（给人声让位）
DUCK = .6              # 说话时音效压低到 40%（约 −8 dB），字头不被音效盖住
MIX_LUFS = -16.0       # 成片的响度


def S(i): return LN[i]['t0']
def CH(i, k): return LN[i]['chunks'][k][0]
def EN(i): return LN[i]['t1']
def SS(n): return SC[n]['t0']
def SE(n): return SC[n]['t1']


sfx = np.zeros((2, N))
amb = np.zeros((2, N))
OS = 4


CUES = []   # 每个音效的（开始时刻, 听得见的时长, 名字），给 工具/sfx_check.py 查有没有压在字上


def place(bus, sig, t, gain=1.0, pan=0.0):
    if bus is sfx and len(sig) and np.max(np.abs(sig)) > 0:
        loud = np.flatnonzero(np.abs(sig) > .1 * np.max(np.abs(sig)))      # 比峰值低 20 dB 以内算听得见
        fr = sys._getframe(1)
        CUES.append((t, (loud[-1] + 1) / SR, f'audio.py 第 {fr.f_lineno} 行'))
    i = int(round(t * SR))
    if i >= N or i + len(sig) <= 0:
        return
    s0 = max(0, -i)
    i = max(0, i)
    j = min(N, i + len(sig) - s0)
    seg_ = sig[s0:s0 + j - i] * gain
    gl, gr = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    bus[0, i:j] += seg_ * gl
    bus[1, i:j] += seg_ * gr


def tvec(d): return np.arange(int(max(d, 1e-3) * SR)) / SR


def lp(x, fc, o=2): return sosfilt(butter(o, fc, 'low', fs=SR, output='sos'), x)


def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)


def noise(d): return rng.standard_normal(int(max(d, 1e-3) * SR))


def mf(m): return 440.0 * 2 ** ((m - 69) / 12)


def pulse_wave(freqs, duty):
    f = np.repeat(freqs, OS)
    ph = np.cumsum(f / (SR * OS)) % 1.0
    x = np.where(ph < duty, 1.0, -1.0) - (2 * duty - 1)
    return resample_poly(x, 1, OS)[:len(freqs)]


def adsr(n, a=.005, d=.08, s=.6, r=.05, gate=None):
    t = np.arange(n) / SR
    gate = gate if gate is not None else n / SR
    env = np.where(t < a, t / max(a, 1e-4), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    return env * np.where(t > gate, np.clip(1 - (t - gate) / max(r, 1e-4), 0, 1), 1)


def square(m, d, duty=.25, vel=.5, a=.004, dec=.1, sus=.55, rel=.04, slide=0.0):
    n = int((d + rel) * SR)
    t = np.arange(n) / SR
    f = mf(m) * (2 ** (slide * np.clip(t / max(d, 1e-3), 0, 1) / 12))
    return pulse_wave(f, duty) * adsr(n, a, dec, sus, rel, d) * vel * .18


def blip(m, d=.05, duty=.5, vel=.5): return square(m, d, duty, vel, a=.001, dec=.03, sus=.4, rel=.02)


def pop_snd(m=84, vel=.5):
    t = tvec(.12)
    f = mf(m) * (1 + 1.5 * np.exp(-t / .02))
    return pulse_wave(f, .5) * np.exp(-t / .04) * vel * .2


def coin(vel=.5): return np.concatenate([blip(83, .06, .5, vel), blip(88, .18, .5, vel)])


def stamp_snd():
    t = tvec(.3)
    return (np.sin(2 * np.pi * 70 * t) * np.exp(-t / .06) * .8 + lp(noise(.3), 1500) * np.exp(-t / .03) * .6) * .3


def whoosh(d=.5, up=True, vel=.5):
    t = tvec(d)
    u = t / d
    fc = (300 + 4000 * u) if up else (4300 - 4000 * u)
    x = noise(d)
    y = np.zeros_like(x)
    k = int(.02 * SR)
    for i in range(0, len(x), k):
        c = fc[min(i, len(fc) - 1)]
        y[i:i + k] = bp(x[max(0, i - 2000):i + k], c * .7, min(c * 1.4, SR / 2 - 100))[-len(y[i:i + k]):]
    return y * np.sin(np.pi * u) * vel * .4


def tape(d=.9):
    t = tvec(d)
    x = pulse_wave(1800 - 1300 * t / d, .5) * .5 + .4 * hp(noise(d), 3000)
    x *= (.6 + .4 * np.sign(np.sin(2 * np.pi * 14 * t)))
    return x * np.minimum(1, t / .03) * np.clip((d - t) / .1, 0, 1) * .16


def buzz(d=.3, m=40):
    return square(m, d, .5, .7, a=.002, dec=.2, sus=.8, rel=.03) + square(m + .3, d, .25, .5, a=.002, dec=.2, sus=.8, rel=.03)


def thud(vel=.7):
    t = tvec(.35)
    return (np.sin(2 * np.pi * 55 * t) * np.exp(-t / .1) + lp(noise(.35), 600) * np.exp(-t / .05) * .7) * vel * .35


def sparkle(d=.8, base=84, vel=.4):
    out = np.zeros(int(d * SR) + SR // 2)
    for i in range(int(d / .05)):
        s = blip(base + int(rng.integers(0, 4)) * 3 + (i % 3) * 5, .04, .25, vel * (1 - i * .05 / d))
        k = int(i * .05 * SR)
        out[k:k + len(s)] += s[:len(out) - k]
    return out


def clank(vel=.5, f=820):
    t = tvec(.25)
    x = (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 2.76 * t) + .4 * np.sin(2 * np.pi * f * 5.4 * t)) * np.exp(-t / .06)
    return (x + .5 * bp(noise(.25), 2000, 8000) * np.exp(-t / .012)) * vel * .2


def scrape(d=1.0, vel=.5):
    """石头/骨头被推着滑动：低沉的摩擦声"""
    t = tvec(d)
    x = bp(noise(d), 120, 900) * (.6 + .4 * np.abs(np.sin(2 * np.pi * 7 * t)))
    return x * np.minimum(1, t / .08) * np.clip((d - t) / .15, 0, 1) * vel * .5


def crunch(vel=.6):
    """咬硬东西：几下短促的碎裂"""
    out = np.zeros(int(.18 * SR))
    for k in range(4):
        L = int((.015 + rng.random() * .02) * SR)
        burst = bp(rng.standard_normal(L), 1000, 5500) * np.exp(-np.arange(L) / (L / 3))
        o = int((k * .035 + rng.random() * .01) * SR)
        out[o:o + L] += burst[:len(out) - o] * (1 - k * .15)
    return out * vel * .2


def slurp(vel=.5):
    """吸溜：带共振的扫频噪声"""
    t = tvec(.35)
    x = noise(.35)
    y = np.zeros_like(x)
    k = int(.01 * SR)
    for i in range(0, len(x), k):
        c = 500 + 1400 * (i / len(x))
        y[i:i + k] = bp(x[max(0, i - 2000):i + k], c, c * 1.6)[-len(y[i:i + k]):]
    return y * np.sin(np.pi * t / .35) * vel * .35


def squeak(vel=.4):
    t = tvec(.09)
    f = 3000 + 1500 * np.sin(np.pi * t / .09)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / .09) * vel * .18


def tick(vel=.4):
    t = tvec(.03)
    return hp(noise(.03), 3000) * np.exp(-t / .006) * vel * .4


def sad_slide(): return square(70, .5, .5, .5, dec=1, sus=1, slide=-7)


def rise(d=1.0, m0=60, m1=79): return square(m0, d, .125, .35, dec=2, sus=1, slide=m1 - m0)


def glitch(d=.4):
    out = np.zeros(int(d * SR))
    k = 0
    while k < len(out):
        L = int(rng.integers(300, 2500))
        s = square(36 + int(rng.integers(0, 40)), L / SR, [.125, .25, .5][int(rng.integers(0, 3))], .5, a=.0005, dec=.01, sus=1, rel=.001)[:L]
        out[k:k + len(s)] += s[:len(out) - k]
        k += L
    return out * .7


def amb_city(d):
    t = tvec(d)
    x = lp(noise(d), 250) * .6 + bp(noise(d), 800, 2000) * .08 * (1 + np.sin(2 * np.pi * .13 * t))
    return x * .07


def amb_savanna(d):
    t = tvec(d)
    wind = bp(noise(d), 300, 1500) * (.5 + .5 * np.sin(2 * np.pi * .17 * t + 1) * np.sin(2 * np.pi * .07 * t))
    x = wind * .05
    k = 0.4
    while k < d - .3:   # 远处的鸟叫
        tt = tvec(.12)
        f = 3200 + 900 * np.sin(np.pi * tt / .12) * (1 if rng.random() < .5 else -1)
        chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / .12) * .03
        i = int(k * SR)
        x[i:i + len(chirp)] += chirp[:len(x) - i]
        if rng.random() < .5:
            x[i + int(.16 * SR):i + int(.16 * SR) + len(chirp)] += chirp[:max(0, len(x) - i - int(.16 * SR))]
        k += 1.2 + rng.random() * 2.2
    return x


def bed(fn, t0, t1, gain=1.0):
    d = t1 - t0 + .6
    x = fn(d)
    env = np.minimum(1, tvec(d) / .4) * np.clip((d - tvec(d)) / .4, 0, 1)
    place(amb, x * env, t0 - .3, gain)


def mixa(*xs):
    """把几段长短不一的声音叠在一起"""
    n = max(len(x) for x in xs)
    out = np.zeros(n)
    for x in xs:
        out[:len(x)] += x
    return out


def poof(vel=.5):
    t = tvec(.4)
    return mixa(bp(noise(.4), 600, 3000) * np.exp(-t / .1) * vel * .3, pop_snd(90, vel * .6))


def spray(d=.45, vel=.4):
    t = tvec(d)
    return hp(noise(d), 3500) * np.minimum(1, t / .02) * np.exp(-t / .25) * vel * .25


def levelup(vel=.5):
    out = np.zeros(int(.8 * SR))
    for k, m in enumerate([72, 76, 79, 84]):
        s = square(m, .1 if k < 3 else .3, .5, vel)
        i = int(k * .09 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return out


def chime(m=88, vel=.4):
    t = tvec(.8)
    f = mf(m)
    return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t / .25) * vel * .15


def bloop(vel=.4):
    t = tvec(.15)
    return np.sin(2 * np.pi * np.cumsum(200 + 600 * t / .15) / SR) * np.sin(np.pi * t / .15) * vel * .25


def giggle(vel=.4):
    out = np.zeros(int(.5 * SR))
    for k in range(5):
        s = blip(84 + (k % 2) * 3 + k, .05, .5, vel)
        out[int(k * .08 * SR):int(k * .08 * SR) + len(s)] += s[:len(out) - int(k * .08 * SR)]
    return out


def step_snd(vel=.3):
    t = tvec(.05)
    return lp(noise(.05), 900) * np.exp(-t / .012) * vel * .5


def evil(vel=.5):
    return mixa(square(40, .2, .5, vel, dec=.3, sus=.9), np.concatenate([np.zeros(int(.28 * SR)), square(39, .3, .5, vel, dec=.3, sus=.9)]))


def amb_room(d):
    t = tvec(d)
    return (lp(noise(d), 250) * .5 + np.sin(2 * np.pi * 60 * t) * .05) * .05


def munch(vel=.4):
    out = np.zeros(int(.16 * SR))
    for k in range(2):
        L = int(.03 * SR)
        o = int(k * .07 * SR)
        out[o:o + L] += bp(rng.standard_normal(L), 600, 3000) * np.exp(-np.arange(L) / (L / 3))
    return out * vel * .3


def cool_glide(d=1.0, f0=900, f1=300, vel=.4):
    """降温：从高往低滑的柔和音"""
    t = tvec(d)
    f = f0 * (f1 / f0) ** (t / d)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + .3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * np.minimum(1, t / .05) * np.clip((d - t) / .25, 0, 1) * vel * .18


def amb_ac(d):
    """空调：低低的嗡嗡声 + 出风"""
    t = tvec(d)
    return (lp(noise(d), 500) * .45 + np.sin(2 * np.pi * 100 * t) * .06 + bp(noise(d), 1000, 3000) * .05) * .06


def amb_bath(d):
    """淋浴：持续的水声 + 水珠"""
    x = bp(noise(d), 1500, 7000) * .045 + lp(noise(d), 400) * .02
    k = .05
    while k < d - .05:
        L = int(.012 * SR)
        drop = np.sin(2 * np.pi * (1800 + rng.random() * 1500) * tvec(.012)) * np.exp(-np.arange(L) / (L / 4)) * .03
        i = int(k * SR)
        x[i:i + L] += drop[:len(x) - i]
        k += .03 + rng.random() * .12
    return x


def rustle(vel=.4):
    """翻身：被子沙沙 + 床吱一声"""
    t = tvec(.45)
    x = bp(noise(.45), 1500, 6000) * np.sin(np.pi * t / .45) * .12
    sq = np.sin(2 * np.pi * (520 + 120 * np.sin(2 * np.pi * 3 * t)) * t) * np.exp(-((t - .25) / .06) ** 2) * .05
    return (x + sq) * vel


def lufs(x):
    """x：(2, n)。K 计权 + 400ms 块 + 绝对 / 相对门限，返回积分响度"""
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    y = lfilter(b2, a2, lfilter(b1, a1, x, axis=1), axis=1)
    blk, hop = int(.4 * SR), int(.1 * SR)
    ms = np.array([np.mean(y[:, i:i + blk] ** 2, axis=1).sum() for i in range(0, y.shape[1] - blk, hop)])
    lk = -0.691 + 10 * np.log10(ms + 1e-12)
    g = ms[lk > -70]
    rel = -0.691 + 10 * np.log10(g.mean()) - 10
    g = g[(-0.691 + 10 * np.log10(g + 1e-12)) > rel]
    return -0.691 + 10 * np.log10(g.mean())


def limit(x, ceil_db=-1.5, hold=.015):
    """前视限幅。峰值在 4 倍过采样后的信号上找（近似真峰值），免得采样点之间冒顶。"""
    ceil = 10 ** (ceil_db / 20)
    up = np.max(np.abs(resample_poly(x, 4, 1, axis=1)), axis=0)
    env = np.max(up[:x.shape[1] * 4].reshape(-1, 4), axis=1)
    g = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
    k = int(hold * SR)
    g = uniform_filter1d(minimum_filter1d(g, size=2 * k + 1), size=k + 1)
    return x * g, -20 * np.log10(g.min()), np.mean(g < .999) * 100


def load_voice(file):
    """读配音（任何格式，用 ffmpeg 解码成 44.1 kHz 单声道），去掉 80 Hz 以下的低频"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', file, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return hp(np.frombuffer(raw, np.float32).astype(np.float64), 80, 2)


def compress(x, ratio=3.0, above=6.0, win=.02, smooth=.03):
    """人声压缩：比这句平均响度高出 above dB 的部分按 ratio 压下去，让字与字之间更平，限幅器少干活"""
    p = uniform_filter1d(x * x, size=max(1, int(win * SR))) + 1e-12
    lv = 10 * np.log10(p)
    th = 10 * np.log10(np.mean(x * x) + 1e-12) + above
    g = np.where(lv > th, (th - lv) * (1 - 1 / ratio), 0.0)
    g = uniform_filter1d(minimum_filter1d(g, size=max(1, int(.01 * SR))), size=max(1, int(smooth * SR)))
    return x * 10 ** (g / 20)


def voice_track():
    """把每句配音放到时间轴上；返回 (双声道人声, 说话的时段 0..1)"""
    v = np.zeros(N)
    gate = np.zeros(N)
    for l in TLD['lines']:
        if l['kind'] != 'N' or 'audio' not in l:
            continue
        x = load_voice(os.path.join(HERE, l['audio']))
        a0 = max(0.0, l['a0'] - .05)
        x = x[int(a0 * SR):int((l['a0'] + (l['t1'] - l['t0']) + .3) * SR)].copy()
        fade = int(.03 * SR)
        x[:fade] *= np.linspace(0, 1, fade)
        x[-fade:] *= np.linspace(1, 0, fade)
        x = compress(x)
        # 每句先调到差不多的响度，句与句之间不忽大忽小
        x *= 10 ** ((VOICE_LUFS - lufs(np.vstack([x, x]))) / 20)
        i = int((l['t0'] - .05) * SR)
        if i < 0:                         # 开场不留白时第一句从 0 秒开始：提前的 0.05 秒剪掉
            x, i = x[-i:], 0
        n = max(0, min(len(x), N - i))
        v[i:i + n] += x[:n]
        gate[max(0, int((l['t0'] - .12) * SR)):int((l['t1'] + .15) * SR)] = 1
    env = uniform_filter1d(maximum_filter1d(gate, size=int(.25 * SR)), size=int(.2 * SR))
    v *= 10 ** ((VOICE_LUFS - lufs(np.vstack([v, v]))) / 20)
    return np.vstack([v, v]), np.clip(env, 0, 1)


# ---------------- 本集的声音 ----------------
def tink(vel=.4, f=2400):
    """短短的"叮" """
    t = tvec(.12)
    return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t / .025) * vel * .16


def stare(vel=.4):
    """问号：低沉的"咚——" """
    t = tvec(.7)
    return (np.sin(2 * np.pi * 49 * t) + .5 * np.sin(2 * np.pi * 98 * t)) * np.exp(-t / .3) * np.minimum(1, t / .01) * vel * .4


def amb_dark(d):
    """黑底的报告 / 舞台：低低的嗡"""
    t = tvec(d)
    return (np.sin(2 * np.pi * 55 * t) * .05 + np.sin(2 * np.pi * 82.4 * t) * .025 + lp(noise(d), 200) * .04) * (.8 + .2 * np.sin(2 * np.pi * .5 * t))


def engine(d, vel=.4):
    """钻井的机器声：低沉的嗡嗡"""
    t = tvec(d)
    x = pulse_wave(np.full(len(t), 55.0), .3) * (.7 + .3 * np.sin(2 * np.pi * 9 * t)) + lp(noise(d), 200) * .5
    return lp(x, 600) * np.minimum(1, t / .3) * np.clip((d - t) / .3, 0, 1) * vel * .25


def moo(d=.5, vel=.5):
    """奶牛叫：哞——（低低的嗓音往下滑，带几个泛音）"""
    t = tvec(d)
    f = 150 - 40 * t / d
    ph = np.cumsum(f) / SR
    x = sum(np.sin(2 * np.pi * ph * h) / h for h in (1, 2, 3, 4, 5))
    x = bp(x, 120, 1400) * (1 + .3 * np.sin(2 * np.pi * 6 * t))
    return x * np.minimum(1, t / .06) * np.clip((d - t) / .12, 0, 1) * vel * .5


def splash(vel=.5):
    """扑通：一下水声"""
    t = tvec(.45)
    return (bp(noise(.45), 400, 4000) * np.exp(-t / .12) + np.sin(2 * np.pi * np.cumsum(300 + 900 * np.exp(-t / .05)) / SR) * np.exp(-t / .08) * .5) * vel * .4


def shovel_snd(vel=.4):
    """铲土：嚓"""
    t = tvec(.16)
    return (bp(noise(.16), 800, 5000) * np.exp(-t / .04) + lp(noise(.16), 300) * np.exp(-t / .03) * .6) * vel * .4


def wind(d, v0=.2, v1=1.0, vel=.4):
    """呼呼的风：越快越响、越尖（往下掉的时候）"""
    t = tvec(d)
    u = np.clip(v0 + (v1 - v0) * t / d, 0, 1)
    x = bp(noise(d), 200, 1500) * (.4 + .6 * u) + bp(noise(d), 1500, 5000) * u * u * .5
    return x * np.minimum(1, t / .2) * np.clip((d - t) / .3, 0, 1) * vel * .35


def rumble(d, vel=.4):
    """地底下低低的轰隆声"""
    t = tvec(d)
    return lp(noise(d), 120) * (.7 + .3 * np.sin(2 * np.pi * .5 * t)) * np.minimum(1, t / .3) * np.clip((d - t) / .3, 0, 1) * vel * 1.2


def bubbles(d, vel=.4):
    """岩浆咕嘟咕嘟"""
    out = np.zeros(int(d * SR))
    k = .05
    while k < d - .1:
        L = int((.04 + rng.random() * .05) * SR)
        f = 120 + rng.random() * 200
        bb = np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.8, L)) / SR) * np.sin(np.pi * np.arange(L) / L)
        i = int(k * SR)
        out[i:i + L] += bb[:len(out) - i] * (.5 + rng.random() * .5)
        k += .08 + rng.random() * .25
    return lp(out, 900) * vel * .25


def flaps(d, vel=.3):
    """翻牌子：一串很轻的咔嗒（连着的，垫在下面）"""
    out = np.zeros(int(d * SR))
    k = 0.0
    while k < d - .03:
        tk = tick(.4)
        i = int(k * SR)
        out[i:i + len(tk)] += tk[:max(0, len(out) - i)] * (.5 + rng.random() * .5)
        k += .045 + rng.random() * .02
    return bp(out, 1500, 6000) * vel


def amb_evening(d):
    """黄昏的院子：远处的城 + 几声鸟叫"""
    return amb_city(d) * .8 + amb_savanna(d) * .45


def amb_night(d):
    """夜里：蛐蛐叫 + 很低的底噪"""
    t = tvec(d)
    x = amb_room(d) * .8
    k = .2
    while k < d - .5:
        L = int(.35 * SR)
        tt = np.arange(L) / SR
        c = np.sin(2 * np.pi * 4300 * tt) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 30 * tt))) * np.sin(np.pi * tt / .35) * .012
        i = int(k * SR)
        x[i:i + L] += c[:len(x) - i]
        k += .6 + rng.random() * .9
    return x


def amb_airport(d):
    """机场大厅：空空的回响 + 远处的人声嗡嗡"""
    t = tvec(d)
    return (lp(noise(d), 400) * .5 + bp(noise(d), 300, 1200) * .25 * (.6 + .4 * np.sin(2 * np.pi * .3 * t))) * .06


def amb_dawn(d):
    """清晨的草原：风 + 鸟叫多一点"""
    return amb_savanna(d) * .8 + amb_room(d) * .4


# ================= 本集新加的声音 =================
def eeg_beep(m=88, d=.12, vel=.5):
    """实验里放的声音：标准音"嘀"（高、短），怪声"嘟"（低一点、长一点）"""
    t = tvec(d)
    return np.sin(2 * np.pi * mf(m) * t) * np.minimum(1, t / .004) * np.clip((d - t) / .02, 0, 1) * vel * .35


def quack(vel=.5):
    """鸭子"嘎"：带鼻音的锯齿波，音高往下掉"""
    d = .24
    t = tvec(d)
    f = 520 * (1 - .25 * t / d)
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1) - 1
    return bp(saw, 700, 2600) * np.exp(-t / .12) * np.minimum(1, t / .01) * vel * .9


def page_flip(vel=.4):
    """日历翻页：纸擦过去的沙沙声，最后"啪"一下"""
    d = .3
    t = tvec(d)
    x = bp(noise(d), 1500, 6000) * np.sin(np.pi * t / d) ** 2 * .5
    L = int(.03 * SR)
    i = int(.24 * SR)
    x[i:i + L] += lp(noise(.03), 2000)[:L] * np.exp(-np.arange(L) / (.006 * SR)) * .8
    return x * vel


def click_snd(vel=.4):
    """手电筒开关：咔嗒"""
    out = np.zeros(int(.06 * SR))
    for o in (0, .025):
        L = int(.008 * SR)
        i = int(o * SR)
        out[i:i + L] += bp(noise(.008), 1500, 5000)[:L] * np.exp(-np.arange(L) / (L / 3))
    return out * vel


def alarm2(vel=.4):
    """"嘀嘀"两声警示"""
    return np.concatenate([square(86, .09, .5, vel, dec=.05, sus=.8), np.zeros(int(.05 * SR)), square(86, .09, .5, vel, dec=.05, sus=.8)])


def snore(d, vel=.3):
    """打呼：低低的呼噜，一呼一吸约 3.2 秒"""
    t = tvec(d)
    env = np.clip(np.sin(2 * np.pi * t / 3.2), 0, 1) ** 2
    x = lp(noise(d), 300) * (1 + .6 * np.sin(2 * np.pi * 32 * t)) * env
    return x * vel * .5


def shuffle(d, vel=.3):
    """一张张纸落下来的沙沙声（连着的）"""
    t = tvec(d)
    return bp(noise(d), 2000, 7000) * (.5 + .5 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.minimum(1, t / .1) * np.clip((d - t) / .3, 0, 1) * vel * .25


def amb_hotel(d):
    """酒店房间的夜里：空调嗡嗡 + 远处的车流"""
    return amb_ac(d) * .9 + amb_city(d) * .35


def amb_lab(d):
    """实验室：设备的风扇和电流声"""
    t = tvec(d)
    return (lp(noise(d), 350) * .4 + np.sin(2 * np.pi * 120 * t) * .04 + np.sin(2 * np.pi * 7800 * t) * .004) * .07


def amb_pond(d):
    """夜里的池塘：蛐蛐 + 几声蛙叫 + 水拍岸"""
    x = amb_night(d) * 1.1
    t = tvec(d)
    x += lp(noise(d), 500) * (.5 + .5 * np.sin(2 * np.pi * .35 * t)) * .02
    k = .6
    while k < d - .4:
        L = int(.09 * SR)
        tt = np.arange(L) / SR
        frog = np.sign(np.sin(2 * np.pi * 150 * tt)) * np.exp(-tt / .03) * .02
        for j in range(2):
            i = int((k + j * .12) * SR)
            x[i:i + L] += frog[:len(x) - i]
        k += 1.6 + rng.random() * 1.8
    return x


def amb_cave(d):
    """山洞里的篝火：噼啪 + 低低的风 + 远处一声狼嚎"""
    t = tvec(d)
    x = lp(noise(d), 250) * .03 + bp(noise(d), 300, 900) * .012 * (.6 + .4 * np.sin(2 * np.pi * .2 * t))
    k = .05
    while k < d - .05:
        L = int(.006 * SR)
        i = int(k * SR)
        x[i:i + L] += bp(noise(.006), 1000, 6000)[:L] * np.exp(-np.arange(L) / (L / 3)) * (.04 + .06 * rng.random())
        k += .04 + rng.random() * .25
    h0, hd = 1.2, 2.4
    if d > h0 + hd:
        th = tvec(hd)
        f = 420 + 160 * np.sin(np.pi * th / hd) - 60 * (th / hd)
        how = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * th / hd) ** 2 * .018
        i = int(h0 * SR)
        x[i:i + len(how)] += how
    return x


def amb_morning(d):
    """早上：鸟叫 + 很轻的屋里底噪"""
    return amb_savanna(d) * .7 + amb_room(d) * .5


def growl(d=.4, vel=.5):
    """肚子叫："咕～"，低频、带一点颤"""
    t = tvec(d)
    f = 95 + 25 * np.sin(2 * np.pi * 7 * t) - 30 * t / d
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 + .5 * np.sin(2 * np.pi * 23 * t)) + lp(noise(d), 300) * .4
    return x * np.sin(np.pi * t / d) ** .7 * vel * .5


def amb_office(d):
    """中午的办公室：空调 + 远处的说话声 + 偶尔敲键盘"""
    t = tvec(d)
    x = amb_ac(d) * .8 + bp(noise(d), 300, 1500) * .012 * (.6 + .4 * np.sin(2 * np.pi * .4 * t))
    k = .3
    while k < d - .3:
        n = 3 + int(rng.random() * 6)
        for j in range(n):
            L = int(.012 * SR)
            i = int((k + j * (.09 + rng.random() * .05)) * SR)
            if i + L < len(x):
                x[i:i + L] += bp(noise(.012), 1500, 6000)[:L] * np.exp(-np.arange(L) / (L / 3)) * .025
        k += 1.2 + rng.random() * 2.5
    return x


def amb_clinic(d):
    """安静明亮的屋子：很轻的底噪 + 窗外的鸟叫"""
    return amb_room(d) * .7 + amb_savanna(d) * .35


def amb_brain(d):
    """大脑里：低低的、一起一伏的嗡"""
    t = tvec(d)
    return (np.sin(2 * np.pi * 52 * t) * .05 + np.sin(2 * np.pi * 78 * t) * .025 + lp(noise(d), 180) * .03) * (.7 + .3 * np.sin(2 * np.pi * .6 * t))


def amb_home(d):
    """晚上的家：屋里的底噪 + 很轻的锅碗声"""
    x = amb_room(d) * .9
    k = .8
    while k < d - .3:
        L = int(.05 * SR)
        tt = np.arange(L) / SR
        c = np.sin(2 * np.pi * (2600 + rng.random() * 1200) * tt) * np.exp(-tt / .012) * .006
        i = int(k * SR)
        x[i:i + L] += c[:len(x) - i]
        k += 1.5 + rng.random() * 2.5
    return x


def amb_market(d):
    """夜市：人声嗡嗡 + 远处烤串的滋滋声 + 偶尔一声吆喝似的起伏"""
    t = tvec(d)
    murmur = bp(noise(d), 250, 1200) * .05 * (.6 + .4 * np.sin(2 * np.pi * .3 * t) * np.sin(2 * np.pi * .11 * t))
    sizzle = hp(noise(d), 4000) * .012 * (.5 + .5 * np.abs(np.sin(2 * np.pi * 1.7 * t)))
    return murmur + sizzle + amb_city(d) * .3


def amb_sea(d):
    """傍晚的海：一阵阵的浪"""
    t = tvec(d)
    return lp(noise(d), 700) * .06 * (.45 + .55 * np.sin(2 * np.pi * t / 4.2) ** 2) + lp(noise(d), 150) * .02


SPK_PITCH = {'你': 76}


def dialog_beeps():
    """对话框逐字打出的"哔哔"声（和第一集一样）"""
    for l in TLD['lines']:
        if l['kind'] != 'D':
            continue
        m, n = SPK_PITCH.get(l['who'], 74), len(l['text'])
        for i, ch in enumerate(l['text']):
            if ch in '，。…！？：、 ～' or i % 2:
                continue
            place(sfx, blip(m + (i * 7 % 5) - 2, .035, .5, .45), l['t0'] + .08 + i * (l['typed'] - l['t0'] - .08) / n, .55)


# ================= 按时间轴排音效（与 scenes*.js 对应） =================
# 短促的音效（盖章、弹出、叮、咚）只放在旁白开口之前、停顿里、对话框的时候；
# 夜市、会议室、海浪、办公室、家里的环境声和价格条、柱子的滑音垫在说话下面。
# ================= 牛奶这一集新加的声音 =================
def amb_gut(d, wet=1.0):
    """肚子里面：低低的、湿乎乎的涌动 + 时不时一声很轻的咕嘟"""
    t = tvec(d)
    x = lp(noise(d), 180) * (.6 + .4 * np.sin(2 * np.pi * .4 * t)) * .5 + np.sin(2 * np.pi * 55 * t) * .03 * (1 + np.sin(2 * np.pi * .9 * t))
    x = x * .09
    k = .5
    while k < d - .4:
        L = int(.25 * SR)
        tt = np.arange(L) / SR
        f = 120 + 160 * tt / .25
        blob = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / .08) * .035 * wet
        i = int(k * SR)
        x[i:i + L] += blob[:len(x) - i]
        k += .8 + rng.random() * 1.5
    return x


def snip(vel=.4):
    """剪刀"咔嚓"：两下很短的金属声"""
    out = np.zeros(int(.14 * SR))
    for k, f in ((0, 3200), (.06, 2600)):
        L = int(.02 * SR)
        o = int(k * SR)
        out[o:o + L] += bp(rng.standard_normal(L), f - 800, f + 1200) * np.exp(-np.arange(L) / (L / 5))
    return out * vel * .6


def gulp(n=3, vel=.4):
    """咕咚咕咚喝下去"""
    out = np.zeros(int((.25 * n + .1) * SR))
    for k in range(n):
        L = int(.12 * SR)
        tt = np.arange(L) / SR
        f = 260 - 120 * tt / .12
        g_ = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / .04) + lp(rng.standard_normal(L), 900) * .3 * np.exp(-tt / .03)
        o = int(k * .25 * SR)
        out[o:o + L] += g_
    return out * vel * .35


def pour(d=.8, vel=.4):
    """倒奶：一股连着的水流声"""
    t = tvec(d)
    x = bp(noise(d), 500, 2600) * (.6 + .4 * np.sin(2 * np.pi * 9 * t)) * np.minimum(1, t / .06) * np.clip((d - t) / .2, 0, 1)
    return x * vel * .22


def door_chime(vel=.4):
    """便利店的门铃"叮咚"（两个音）"""
    return np.concatenate([square(88, .16, .5, vel * .6, dec=.2, sus=.3), square(84, .3, .5, vel * .6, dec=.3, sus=.2)])


def build():
    # —— 环境声 ——
    bed(amb_morning, 0, S('h3') - .12, 1.0)                  # 早上的厨房
    bed(amb_lab, S('h3') - .12, S('h4') - .12, 1.0)
    bed(amb_brain, S('h4') - .12, S('h5') - .12, .7)          # 深色的 100 人格子
    bed(amb_room, S('h5') - .12, SE('hook'), .9)              # 旧相册
    bed(amb_gut, SS('scissors'), S('n2') - .12, 1.0)          # 小肠里
    bed(amb_morning, S('n2') - .12, S('n3') - .12, .7)        # 婴儿房、孩子们
    bed(amb_cave, S('n3') - .12, S('n4') - .12, 1.0)          # 原始人的营地
    bed(amb_gut, S('n4') - .12, S('n5') - .12, 1.2)           # 大肠
    bed(amb_ac, S('n5') - .12, SE('scissors'), 1.0)           # 便利店的冷柜
    bed(amb_savanna, SS('europe'), S('e2') - .12, 1.0)        # 牧场
    bed(amb_room, S('e2') - .12, CH('e2', 3) - .25, .8)       # 陶罐和基因
    place(amb, wind(EN('e2') - CH('e2', 3) + .8, .4, 1.0, .5), CH('e2', 3) - .3, 1.0)     # 饥荒的风
    bed(amb_gut, SS('cup'), SE('cup'), 1.0)
    # 攻略卡只垫屋里的底噪：早上的鸟叫（3~4 kHz 的啾啾）会盖住"空腹"的 f，逐句转写听成了"空诉"
    bed(amb_room, SS('guide'), SE('guide'), .9)
    bed(amb_morning, SS('end'), DUR, .9)
    dialog_beeps()

    # —— 开头 ——
    place(sfx, growl(1.0, .5), 0.0, .7)                               # 肚子"咕～"（低频、连着的，垫在第一句下面）
    place(sfx, stamp_snd(), S('h2') - .35, .6)                         # 盖章：整个落在对话框里，不压"错"字
    place(sfx, whoosh(.4, False, .4), EN('h2') + .05, .45)             # 切到实验室
    place(sfx, tink(.35, 2000), EN('h3') + .08, .4)                   # 监测屏"嘀"一声，切到 100 人的格子
    place(sfx, rise(.8, 60, 67), CH('h4', 2) - .1, .08)                # 3 个变红（连着的滑音）
    place(sfx, rise(1.0, 60, 76), CH('h4', 4) - .1, .1)                # 68 个变红
    place(sfx, whoosh(.35, True, .4), EN('h4') + .05, .45)             # 切到旧相册

    # —— 剪刀 ——
    place(sfx, whoosh(.45, True, .45), SS('scissors') - .25, .45)      # 圆形转场钻进肚子里
    place(sfx, snip(.5), EN('n1') + .06, .55)                          # 咔嚓（这句念完的停顿里）
    place(sfx, munch(.5), S('n3') - .36, .6)                           # 原始人啃肉（句前停顿里）
    place(sfx, bubbles(EN('n4') - CH('n4', 3) + .3, .5), CH('n4', 3) - .1, .7)      # 细菌放气：咕嘟咕嘟（低频、连着的）
    place(sfx, growl(EN('n4') - CH('n4', 4) + .3, .55), CH('n4', 4) - .05, .8)       # 胀、咕噜、拉：肚子叫（低频、连着的）
    place(sfx, door_chime(.45), S('n5') - .42, .5)                     # 便利店的门铃

    # —— 欧洲 ——
    place(sfx, glitch(.4), SS('europe') - .2, .4)
    place(sfx, moo(.45, .5), SS('europe') + .08, .5)                   # 牛"哞"（旁白开口之前）
    place(sfx, pour(EN('e1') - S('e1'), .45), S('e1'), .5)             # 一桶奶往嘴里倒（连着的水流声）
    place(sfx, whoosh(.35, False, .4), S('e2') - .33, .4)              # 切到陶罐
    place(sfx, rumble(1.5, .5), CH('e2', 3) - .2, .6)                  # 闷雷（低频）

    # —— 你的一杯 ——
    place(sfx, whoosh(.35, True, .4), SS('cup') - .2, .4)
    place(sfx, snip(.45), EN('r1') + .06, .5)
    place(sfx, bubbles(EN('r2') - CH('r2', 3) + .3, .6), CH('r2', 3) - .1, .8)      # 一大瓶冲下来：咕嘟咕嘟

    # —— 攻略卡 ——
    place(sfx, whoosh(.35, True, .45), S('g1') - .5, .5)
    for t0 in (S('g2'), S('g3'), S('g4')):
        place(sfx, coin(.4), t0 - .36, .45)

    # —— 结尾 ——
    place(sfx, gulp(3, .5), S('d3') + .1, .6)                          # 咕咚咕咚喝一杯（对话框的时候，不配音）
    place(sfx, sparkle(.9, 84, .3), SS('card') + .05, .5); place(sfx, pop_snd(84), SS('card') + .1, .5)


def main(out):
    build()
    mix = sfx + amb
    mix = mix * 10 ** ((BED_LUFS - lufs(mix)) / 20)
    voice, env = voice_track()
    mix = mix * (1 - DUCK * env) + voice
    gain = MIX_LUFS - lufs(mix)
    mix, red, share = limit(mix * 10 ** (gain / 20))
    wavfile.write(out, SR, (mix.T * 32767).astype(np.int16))
    print(f'写出 {out}  {DUR:.2f}s  增益 {gain:+.1f} dB  限幅最多 {red:.1f} dB（{share:.2f}% 采样）  积分响度 {lufs(mix):.1f} LUFS')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0] if args else 'out/audio.wav')
