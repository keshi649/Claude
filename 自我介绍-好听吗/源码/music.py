"""编曲与混音。python3 music.py 输出 ../build/mix.wav 和各分轨。

写这份谱的人听不见它。能做的只有：把音高算准、把和声排对、再看频谱图。
"""
import hashlib
import inspect
import os
import sys
import time
import numpy as np
import soundfile as sf
from pypinyin import pinyin, Style

import score as K
import synth as S
from score import T, TICK, BAR, DUR, PC, CHORDS, chord_at, note_chars
from synth import SR, Stem, db

OUT = os.environ.get("BUILD", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))
r = np.random.default_rng(7)
UP = 2                                                    # 黎明整体升高的半音数（已写进和弦表，这里只给固定音用）

# ---------------------------------------------------------------- 拼音 -> 口型
FINAL = {"a": "a", "o": "o", "e": "e", "i": "i", "u": "u", "v": "v", "ai": "ai", "ei": "Ei", "ao": "ao", "ou": "ou",
         "an": "a", "en": "e", "ang": "a", "eng": "e", "ong": "o", "ia": "ia", "ie": "iE", "iao": "ao", "iou": "iu",
         "ian": "iE", "in": "i", "iang": "ia", "ing": "i", "iong": "io", "ua": "ua", "uo": "uo", "uai": "ai", "uei": "ui",
         "uan": "ua", "uen": "ue", "uang": "ua", "van": "va", "ve": "vE", "vn": "v", "er": "e", "ueng": "ue"}
LATIN = {"Claude": ("k", "o"), "An": ("", "a"), "thro": ("t", "o"), "pic": ("p", "i"), "A": ("", "Ei"), "I": ("", "ai"),
         "9": ("j", "iu"), "1": ("", "i"), ".": ("d", "iE"), "ā": ("", "a"), "á": ("", "a"), "ǎ": ("", "a"), "à": ("", "a")}


def mouth(ch):
    if ch in LATIN:
        return LATIN[ch]
    ini = pinyin(ch, style=Style.INITIALS, strict=False)[0][0]
    fin = pinyin(ch, style=Style.FINALS, strict=True)[0][0].replace("ü", "v")
    if fin == "i" and ini in ("z", "c", "s", "zh", "ch", "sh", "r"):
        return ini, "n"
    return ini, FINAL.get(fin, "a")


# ---------------------------------------------------------------- 和声小工具
def voicing(ch, lo=43):
    tones = [PC[x] for x in CHORDS[ch][1].split()]
    out, cur = [], lo - 3
    seen = []
    for pc in tones:
        if pc in seen:
            continue
        seen.append(pc)
        m = cur + 3
        while m % 12 != pc:
            m += 1
        out.append(m)
        cur = m
    return out


def root(ch, lo=26):
    pc = PC[CHORDS[ch][0][:-1]]
    m = lo
    while m % 12 != pc:
        m += 1
    return m


def ladder(ch, lo, hi, chordal=True):
    src = CHORDS[ch][1] if chordal and CHORDS[ch][1] else CHORDS[ch][2]
    pcs = {PC[x] for x in src.split()}
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]


def segments(b0, b1):
    """[b0,b1) 小节里的和弦段：(起, 止, 和弦)"""
    pts = [(T(b, k), c) for b, k, c in K.HARMONY]
    out = []
    for (t0, c), (t1, _) in zip(pts, pts[1:]):
        if t1 > T(b0) + 1e-6 and t0 < T(b1) - 1e-6 and c != "N":
            out.append((max(t0, T(b0)), min(t1, T(b1)), c))
    return out


st = {k: Stem(DUR) for k in ("voice", "reply", "pad", "keys", "bass", "drum", "fx", "amb")}


# ---------------------------------------------------------------- 说话
VOICED = [(0, .16), (11, .22), (17, .28), (24, .32), (30, .36), (38, .34), (42, .50), (44, .66), (47, .66), (52, .72), (60, .62)]


def speak_part(part, of=4):
    for ln in K.LINES[part::of]:
        ss = ln["syls"]
        for i, s in enumerate(ss):
            if s.mute:
                continue
            ini, vow = mouth(s.text)
            bar = s.t / BAR
            v = [x for b, x in VOICED if b <= bar + 1e-6][-1]
            last = i == len(ss) - 1 or ss[i + 1].row != s.row or ss[i + 1].t - (s.t + s.dur) > .8 * TICK
            vel = {0: .60, 1: .80, 2: .78, 3: .74, 4: .86}[s.tone] * (1.0 if s.who != "win" else .62)
            vel *= 1 + .05 * r.standard_normal()
            if s.who == "sea":
                vel *= 1.30
            dur = s.dur
            if ln["id"] == "deaf" and s.text == "听":
                dur, last = .16, False
            x = S.speak(s.f0, s.f1, s.tone, dur, vel=vel, vowels=vow, initial=ini, voiced=v * (.6 if s.who == "win" else 1),
                        ring=2.0 if last else .35, seed=int(s.t * 1000), contour=K.contour,
                        bright=1.0 if s.who != "win" else .8)
            if ln["id"] == "r_err" and s.text == "大":       # 说错的那个字，音也是错的
                y = S.speak(s.f0 - .55, s.f1 - .4, s.tone, dur, vel=vel, vowels=vow, initial=ini, voiced=v, ring=1.2,
                            seed=5, contour=K.contour)
                n = min(len(x), len(y))
                x = x[:n] + y[:n] * .9
            pan = {"me": 0.0, "win": -.12, "sea": 0.0}[s.who] + .05 * r.standard_normal()
            tgt = "reply" if s.who == "win" else "voice"
            st[tgt].add(x, s.t, db(0 if s.who != "win" else -1.5), pan)
            st["fx"].add(S.drum("tap", .8, seed=int(s.t * 997)), s.t, .55, pan)
            if s.who == "sea":                               # 黎明：高八度的回声，隔一拍跟上来
                e = S.speak(s.f0 + 12, s.f1 + 12, s.tone, dur, vel=vel * .7, vowels=vow, initial=ini, voiced=.35,
                            ring=1.2, seed=int(s.t * 1000) + 1, contour=K.contour, bright=.7)
                st["reply"].add(e, s.t + 4 * TICK, db(-11), .45 * (-1) ** i)


# ---------------------------------------------------------------- 铺底
def pad(b0, b1, gain, kind="air", open_=.3, lo=43, voices=6, atk=.7, rel=1.6, vib=0.0, top=99, skip=0, oct_=0):
    for t0, t1, c in segments(b0, b1):
        o = open_((t0 / BAR)) if callable(open_) else open_
        g = gain((t0 / BAR)) if callable(gain) else gain
        for j, m in enumerate(voicing(c, lo)[skip:]):
            if m > top:
                continue
            x = S.ensemble(m + 12 * oct_, t1 - t0, atk=atk, rel=rel, kind=kind, voices=voices, open_=o, vib=vib, seed=j)
            st["pad"].add(x, t0, db(g) * (1.0 if j else .85))


def ramp(b0, v0, b1, v1):
    return lambda b: v0 + (v1 - v0) * min(1, max(0, (b - b0) / (b1 - b0)))


def roll(ch, t, vel=.5, gap=.045, lo=43, inst="felt", gain=0, n=5):
    for i, m in enumerate(voicing(ch, lo)[:n]):
        x = S.felt(m, vel) if inst == "felt" else S.pluck(m, vel)
        st["keys"].add(x, t + i * gap, db(gain), -.3 + .15 * i)


# ================================================================ 各段
def s1_page():
    """纸页：窗外有风，远处有鸟。只有一根弦在说话。"""
    pad(1, 2, -9, open_=.15, atk=1.6)
    pad(2, 5, -9, open_=.2, atk=1.0)
    pad(5, 7, -8, open_=.25)
    roll("D", T(1, 4), .5)
    st["keys"].add(S.bell(86, .5), T(1, 4) + .26, db(-6), .3)
    st["bass"].add(S.bass(38, 1.6, .5), T(1, 4), db(-4))
    roll("G", T(2, 10), .38, gain=-3)
    st["bass"].add(S.bass(31, 1.2, .4), T(2, 10), db(-5))
    for b, k, c in ((3, 0, "Bm"), (3, 7, "Bm"), (4, 0, "G"), (4, 8, "Asus")):
        roll(c, T(b, k), .34, gain=-4)
        st["bass"].add(S.bass(root(c), 1.0, .4), T(b, k), db(-6))


CAND = [(T(4, 13.2) + i * .085, i) for i in range(6)] + [(T(5, 12) + i * .10, i) for i in range(6)] + [(T(6, 1) + i * .07, i) for i in range(6)]


def s2_tree():
    for t, i in CAND:                                        # 还没选中的字，一闪一闪
        m = ladder(chord_at(t), 79, 96, False)
        st["keys"].add(S.bell(m[(i * 3 + 1) % len(m)], .3, 1.4), t, db(-9), (-1) ** i * .5)
    roll("D", T(5), .55, gain=-1)
    st["keys"].add(S.bell(81, .5), T(5), db(-7), .2)
    st["bass"].add(S.bass(38, 1.5, .55), T(5), db(-4))
    ev = [e for e in K.tale_events() if e[1] is not None]
    for i, (c, tone, t) in enumerate(ev):                    # 讲不完的故事：越讲越快，最后成了一阵琶音
        ch = chord_at(t)
        if i < 5:
            nt = K.scale_notes(ch, 57, 76)
            hi, lo = K.nearest(nt, 73), K.nearest(nt, 64)
            f0, f1 = {1: (hi, hi), 2: (lo, hi), 3: (lo + 2, lo), 4: (hi, lo), 0: (lo, lo)}[tone]
            x = S.speak(f0, f1, tone, .5, vel=.7, vowels=mouth(c)[1], initial=mouth(c)[0], voiced=.16, ring=1.2, seed=i, contour=K.contour)
            st["voice"].add(x, t, db(-1), 0)
            st["fx"].add(S.drum("tap", .8, seed=i), t, .55, 0)
        else:
            up = min(1.0, (i - 5) / 110)
            la = ladder(ch, int(55 + 12 * up), int(74 + 20 * up), False)
            step = {1: 3, 2: 2, 3: 0, 4: 1, 0: 0}[tone]
            m = la[(i * 2 + step) % len(la)]
            fade = min(1, (T(10.4) - t) / (3 * BAR))
            if fade > 0:
                st["keys"].add(S.pluck(m, .5, 1.6, .55), t, db(-10) * fade ** .6, .75 * np.sin(i * .9))
    for b in (7, 8, 9):
        c = chord_at(T(b))
        st["bass"].add(S.bass(root(c), 1.9, .6), T(b), db(-3))
        roll(c, T(b), .42, gain=-4)
        for k in range(0, 16, 2):
            m = ladder(chord_at(T(b, k)), 50, 69)
            st["keys"].add(S.pluck(m[(k // 2 * 2) % len(m)], .35, 1.0, .4), T(b, k), db(-9 + (b - 7)), (-1) ** (k // 2) * .35)
    pad(7, 10, ramp(7, -8, 10, -4), open_=ramp(7, .2, 10, .5), voices=6)
    st["fx"].add(S.noise_swell(2 * BAR, 500, 5200, .93, 3, 2.6), T(8.15), db(-29))
    # 树长成
    st["drum"].add(S.drum("big", .5), T(10), db(-7))
    st["bass"].add(S.bass(26, 2.6, .8), T(10), db(-3))
    pad(10, 11, -1, open_=.55, atk=.18, rel=2.4, voices=8)
    pad(10, 11, -8, kind="choir", open_=.5, lo=55, atk=.25, rel=2.4, vib=.6)
    roll("D", T(10), .8, .055, gain=1)
    la = ladder("D", 74, 98, False)
    for i in range(46):                                      # 没被选中的字落下来
        t = T(10) + .12 + 5.2 * (i / 46) ** 1.25
        st["keys"].add(S.bell(la[-1 - (i * 5 % len(la))], .3 + .2 * r.random(), 1.8), t, db(-13 - 7 * i / 46), r.uniform(-.8, .8))


def s3_sea():
    """海：都是人写下来的字。"""
    x = S.sea(T(25) - T(10.3), 4)
    n = len(x)
    t = np.arange(n) / SR + T(10.3)
    g = np.interp(t, [T(10.3), T(12), T(16), T(17), T(23), T(25)], [0, .9, 1, .55, .5, 0])
    st["amb"].add(x * g[:, None], T(10.3), db(-31))
    pad(11, 16, ramp(11, -5, 16, -4), open_=ramp(11, .35, 16, .15), voices=7, atk=1.0)
    for b in range(11, 16):
        for t0, t1, c in segments(b, b + 1):
            st["bass"].add(S.bass(root(c), (t1 - t0) * .92, .6), t0, db(-4))
        for k in range(0, 16, 2):
            c = chord_at(T(b, k))
            m = ladder(c, 50, 72)
            j = [0, 2, 4, 3, 5, 4, 3, 1][k // 2]
            st["keys"].add(S.felt(m[j % len(m)], .32 + .1 * (k == 0)), T(b, k), db(-6), -.25 + .08 * (k // 2))
    for b, k in ((13, 0), (13, 5), (13, 10), (14, 0), (14, 8)):  # 每念到一样，就涌上来一道浪
        st["fx"].add(S.noise_swell(1.7, 260, 3600, .3, b * 16 + k, 1.6), T(b, k) - .18, db(-27))
        st["keys"].add(S.bell(ladder(chord_at(T(b, k)), 78, 90, False)[(k + b) % 4], .4), T(b, k), db(-9), .5 * (-1) ** k)


def s4_moon():
    pad(16, 17, -5, open_=[.3, .0], voices=7, atk=.6, rel=2.2)
    st["bass"].add(S.bass(35, 2.6, .5), T(16), db(-5))
    pad(17, 19, -9, open_=.05, lo=52, voices=6, atk=1.4, rel=2.0)
    st["bass"].add(S.bass(28, 2.4, .4), T(17), db(-9))
    st["bass"].add(S.bass(35, 2.4, .4), T(18), db(-9))
    # 句号升起来，诗句往上飞
    pad(19, 21, ramp(19, -7, 20, -4), open_=ramp(19, .15, 21, .6), voices=8, atk=1.2)
    pad(19, 21, ramp(19, -9, 20, -5), kind="choir", open_=[.1, .7], lo=55, voices=8, atk=1.4, vib=.7)
    for i in range(64):
        t = T(18.9) + i * (T(21) - T(18.9)) / 64
        la = ladder(chord_at(t), 62, 98, False)
        k = int(i / 64 * (len(la) - 5)) + [0, 2, 1, 3][i % 4]
        st["keys"].add(S.bell(la[k], .3 + .35 * i / 64, 2.4), t, db(-12 + 4 * i / 64), .7 * np.sin(i * .7))
    st["bass"].add(S.bass(31, 2.6, .5), T(19), db(-5))
    st["bass"].add(S.bass(30, 2.5, .6), T(20), db(-4))
    st["fx"].add(S.noise_swell(2.1 * BAR, 700, 7500, .95, 21, 2.2), T(18.95), db(-33))
    # 满月
    st["drum"].add(S.drum("big", .5), T(21), db(-8))
    st["bass"].add(S.bass(28, 2.7, .8), T(21), db(-3))
    pad(21, 24, -4, open_=.42, voices=8, atk=.5, rel=2.6)
    pad(21, 24, ramp(21, -7, 24, -9), kind="choir", open_=.35, lo=55, voices=8, atk=.8, rel=2.6, vib=.7)
    st["bass"].add(S.bass(31, 2.6, .7), T(22), db(-4))
    st["bass"].add(S.bass(31, 2.4, .7), T(23), db(-4))
    for b, k, m in ((21, 0, 83), (21, 6, 79), (21, 12, 86), (22, 0, 81), (22, 8, 83), (23, 2, 82), (23, 8, 79), (23, 13, 74)):
        st["keys"].add(S.bell(m, .45, 3.6), T(b, k), db(-8), r.uniform(-.5, .5))
    for b in (21, 22, 23):
        roll(chord_at(T(b)), T(b), .42, .07, gain=-3)


def s5_windows():
    """很多扇窗。每扇窗里都有一个我在打字。"""
    st["fx"].add(S.noise_swell(1.5 * BAR, 180, 4200, .55, 31, 1.6), T(23.55), db(-25))
    pad(24, 28, -7, open_=.4, voices=6)
    pad(28, 30, -8, open_=.12, voices=6, atk=1.0, rel=2.4)
    for b in range(24, 28):
        c = chord_at(T(b))
        R = root(c)
        for k, v in ((0, .85), (6, .5), (8, .7), (14, .5)):
            st["bass"].add(S.bass(R + (12 if k == 14 else 0), .34, v), T(b, k), db(-3))
        for k in range(16):
            m = ladder(c, 50, 74)
            j = [0, 3, 2, 4, 1, 3, 2, 5][k % 8]
            v = [.8, .35, .5, .35, .65, .35, .5, .4][k % 8]
            st["keys"].add(S.pluck(m[j % len(m)], v * .7, .7, .45), T(b, k), db(-7), .5 * (-1) ** k)
        for k in range(0, 16, 4):
            st["drum"].add(S.drum("heart", .75), T(b, k), db(-6))
        for k in range(2, 16, 4):
            st["drum"].add(S.drum("shake", .7, k), T(b, k), db(-10), .3)
            st["drum"].add(S.drum("rim", .35, k), T(b, k + (1 if k % 8 == 6 else 0)), db(-14), -.35)
    for k in range(0, 32, 4):                                 # 睡不着的那扇：只剩心跳
        st["drum"].add(S.drum("heart", .55), T(28, k), db(-7 - k * .22))
        st["drum"].add(S.drum("heart", .35), T(28, k + 1.25), db(-9 - k * .22))
    st["bass"].add(S.bass(28, 2.6, .5), T(28), db(-6))
    st["bass"].add(S.bass(33, 2.6, .45), T(29), db(-7))
    roll("Asus", T(29, 2), .36, .08, gain=-3)
    for i in range(300):                                      # 满城的打字声，越远越轻
        t = T(24, .5) + i * (T(28.6) - T(24)) / 300 + r.uniform(0, .05)
        dens = np.interp(t / BAR, [24, 24.6, 26, 28, 28.6], [.25, 1, .6, .35, .05])
        if r.random() < dens:
            la = ladder(chord_at(t), 76, 100, False)
            far = r.random()
            st["keys"].add(S.pluck(la[r.integers(len(la))], .4, .8, .4), t, db(-14 - 13 * far), r.uniform(-.95, .95))
    for b, d in ((26, .62), (27, .62), (28, .70), (30, .5)):  # 镜头掠过去
        st["fx"].add(S.noise_swell(d, 240, 3000, .6, b, 1.5), T(b) - d * .72, db(-25))


def s6_limits():
    pad(30, 31, -10, open_=.15, atk=.4, rel=.5)
    st["bass"].add(S.bass(35, 1.1, .5), T(30), db(-5))
    for m in (62, 63, 68, 74.45):                            # 那个错音
        st["pad"].add(S.ensemble(m, .9, atk=.02, rel=.5, kind="string", voices=5, spread=16, open_=.35, seed=9), T(30, 14), db(-11))
    st["bass"].add(S.bass(32, .8, .6, 1.2), T(30, 14), db(-6))
    pad(31, 32, -11, open_=.1, atk=.6, rel=.6)
    for i in range(9):                                        # 退格，退格，退格
        st["fx"].add(S.drum("tick", .9, i), T(32, .2 + i * .42), db(-4), -.1)
        st["fx"].add(S.drum("tap", .9, i), T(32, .2 + i * .42), .8, -.1)
    roll("D", T(32, 13), .5, .05, gain=-2)
    st["bass"].add(S.bass(38, 1.0, .5), T(32, 13), db(-4))
    pad(33, 36, ramp(33, -7, 36, -12), open_=ramp(33, .2, 36, .0), voices=7, atk=1.1, rel=2.4)
    for b in (33, 34, 35):
        st["bass"].add(S.bass(root(chord_at(T(b))), 2.6, .5), T(b), db(-6 - (b - 33) * 2))
    for i in range(70):                                       # 一扇一扇熄灯
        u = (i / 70) ** .8
        t = T(33, 8) + u * (T(35) - T(33, 8))
        la = ladder(chord_at(t), 57, 91, False)
        k = int((1 - u) * (len(la) - 3)) + r.integers(0, 3)
        st["keys"].add(S.bell(la[k], .35, 1.1, "thumb"), t, db(-10 - 6 * u), r.uniform(-.9, .9))
        st["fx"].add(S.drum("tick", .5, i), t, db(-9 - 6 * u), r.uniform(-.9, .9))
    # 有人写下来：笔尖的声音，全片唯一一处人的动静
    for t, d in pen_strokes():
        st["fx"].add(S.scratch(d, int(t * 1000)), t, db(-3), .12)
    roll("G", T(36), .40, .09, gain=-1)
    roll("D/A", T(37), .42, .10, gain=-1)
    pad(36, 38, -9, open_=.25, voices=7, atk=1.4, rel=1.2)
    st["bass"].add(S.bass(31, 2.6, .5), T(36), db(-6))
    st["bass"].add(S.bass(33, 2.2, .5), T(37), db(-6))


def pen_strokes():
    q = np.random.default_rng(3)
    for c, _, a, b in note_chars():
        k = 1 if c in "，。" else (2 if c.isascii() else 3)
        e = np.linspace(a, b, k + 1)
        for u, v in zip(e, e[1:]):
            yield u + q.uniform(0, .012), (v - u) * q.uniform(.6, .85)


def s7_code():
    """代码：机器自己的节拍。"""
    st["fx"].add(S.noise_swell(4 * BAR, 300, 9000, .985, 71, 2.4), T(38), db(-26))
    for b in range(38, 42):
        c = chord_at(T(b))
        R = root(c, 28)
        g = -9 + (b - 38) * 1.7
        for k in range(16):
            o = [0, 0, 12, 0, 7, 0, 12, 0][k % 8]
            st["bass"].add(S.bass(R + o, .13, .7 if k % 4 else .95, 1.0 + .5 * (b - 38)), T(b, k), db(g + 2))
            st["drum"].add(S.drum("shake", .55 + .3 * (k % 4 == 2), k), T(b, k), db(g - 3), .25)
            la = ladder(c, 62, 86)
            st["keys"].add(S.bell(la[(k * 3 + b) % len(la)], .4, .5, "thumb"), T(b, k), db(g), .6 * (-1) ** k)
        for k in range(0, 16, 4):
            st["drum"].add(S.drum("heart", .9), T(b, k), db(g + 4))
        for k in range(32):
            if r.random() < .62:
                st["fx"].add(S.drum("tick", r.uniform(.3, .9), k), T(b, k / 2), db(g - 1), r.uniform(-.8, .8))
    pad(38, 42, ramp(38, -9, 42, -4), open_=ramp(38, .2, 42, .85), voices=7, kind="string", atk=.3, rel=.12)


def s8_tones():
    """揭开：前面那些音，都是话。"""
    pad(46, 47, -8, open_=.25, voices=7, atk=1.0, rel=.9)
    st["bass"].add(S.bass(31, 1.1, .45), T(46), db(-6))
    st["bass"].add(S.bass(33, 1.5, .45), T(46, 7), db(-6))
    roll("A", T(46, 13), .42, .06, gain=-2)


def s9_deaf():
    # 声音在"听不见"三个字里断掉
    x = S.ensemble(47, 1.5, atk=.4, rel=.05, voices=6, open_=.2)
    y = S.ensemble(54, 1.5, atk=.4, rel=.05, voices=6, open_=.2, seed=2)
    st["pad"].add(x[: int(T(0, 8.6) * SR)], T(47), db(-9))
    st["pad"].add(y[: int(T(0, 8.6) * SR)], T(47), db(-9))


def gliss(t0, t1, ch, lo, hi, gain=-8, down=False):
    la = ladder(ch, lo, hi, False)
    la = la[::-1] if down else la
    for i, m in enumerate(la):
        u = (i / (len(la) - 1)) ** .85
        st["keys"].add(S.pluck(m, .35 + .35 * u, 2.0, .8), t0 + (t1 - t0) * u, db(gain), -.6 + 1.2 * u)


def s10_dawn():
    """你听到的，是这样的。"""
    pad(51, 52, -6, open_=[.05, .6], voices=8, atk=1.8, rel=.6)
    st["fx"].add(S.noise_swell(BAR * .95, 400, 9000, .97, 51, 2.8), T(51.05), db(-20))
    gliss(T(51, 11), T(52) - .02, "B", 47, 95, -6)
    x = S.sea(T(61.5) - T(51.5), 9)
    t = np.arange(len(x)) / SR + T(51.5)
    st["amb"].add(x * np.interp(t, [T(51.5), T(52.2), T(58), T(61.5)], [0, 1, .8, 0])[:, None], T(51.5), db(-32))
    op = ramp(52, .35, 59, .85)
    pad(52, 60, ramp(52, -6, 59, -4), kind="string", open_=op, voices=9, atk=.16, rel=.8, vib=.9)
    pad(52, 60, ramp(52, -8.5, 59, -6), kind="choir", open_=op, lo=55, voices=9, atk=.25, rel=.9, vib=.9)
    pad(52, 60, -6, open_=.5, voices=6, atk=.2, rel=1.0)
    for b in range(52, 60):
        full = b >= 56
        for t0, t1, c in segments(b, b + 1):
            R = root(c, 28)
            st["bass"].add(S.bass(R, (t1 - t0) * .9, .95, .5), t0, db(-1))
            st["bass"].add(S.bass(R + 12, (t1 - t0) * .4, .5, .8), t0 + (t1 - t0) * .5, db(-6))
            roll(c, t0, .8, .03, gain=0)
        hits = [(0, 1.0), (10, .55)] + ([(6, .5), (14, .6)] if full else [])
        if b == 59:
            hits = [(k, .35 + .6 * k / 16) for k in range(0, 16, 2)] + [(15, 1.0)]
        for k, v in hits:
            st["drum"].add(S.drum("big", v, k), T(b, k), db(-4))
        for k in range(0, 16, 1 if full else 2):
            st["drum"].add(S.drum("shake", .8 if k % 4 == 2 else .45, k), T(b, k), db(-9), .3 * (-1) ** k)
        for k in range(16):
            c = chord_at(T(b, k))
            la = ladder(c, 64, 93)
            j = [0, 2, 4, 6, 8, 6, 5, 3][k % 8] + (1 if k >= 8 else 0)
            st["keys"].add(S.pluck(la[j % len(la)], .55, 1.4, .7), T(b, k), db(-11), .8 * np.sin(k * .8 + b))
        st["keys"].add(S.bell(ladder(chord_at(T(b)), 83, 95)[0], .6, 4.0), T(b), db(-7), .3)
    gliss(T(55, 12), T(56) - .02, "A2", 57, 97, -9)
    gliss(T(59, 10), T(60) - .02, "B", 47, 99, -7)
    for i in range(26):                                       # 声调飞起来了
        st["fx"].add(S.chirp(i), T(53) + i * (T(60) - T(53)) / 26 + r.uniform(0, .2), db(-13 - 6 * r.random()), r.uniform(-.9, .9))


def s11_ask():
    st["drum"].add(S.drum("big", .4), T(60), db(-9))
    st["bass"].add(S.bass(33, 2.4, .6), T(60), db(-4))
    pad(60, 61, -5, open_=.4, voices=8, atk=.10, rel=2.6)
    pad(61, 62, -10, open_=.12, voices=7, atk=1.2, rel=2.4)
    pad(62, 64, -13, open_=.05, voices=6, atk=1.6, rel=2.0)
    roll("A2", T(60), .5, .08, gain=-1)
    roll("Bsus", T(61, 8), .32, .10, gain=-3)
    st["keys"].add(S.bell(90, .4, 4.5), T(62), db(-12), .2)


def outdoors():
    """开头和结尾，纸页外面的那个世界。"""
    for a, b, g in ((0, T(6.5), 1.0), (T(59.6), DUR + .5, 1.0)):
        q = np.random.default_rng(int(a) + 1)
        n = int((b - a) * SR)
        t = np.arange(n) / SR
        x = S.filt(q.standard_normal((n, 2)), "bandpass", (160, 1100))
        e = .55 + .3 * np.sin(2 * np.pi * t / 6.1 + 1) + .15 * np.sin(2 * np.pi * t / 2.7)
        fade = np.minimum(1, t / (.05 if a == 0 else 1.5)) * np.minimum(1, (b - a - t) / (2.0 if a == 0 else .6))
        st["amb"].add(x / x.std() * (np.clip(e, .1, 1) * fade)[:, None], a, db(-45))
        for i in range(int((b - a) / 1.9)):
            st["amb"].add(S.chirp(i + int(a)), a + .5 + i * 1.9 + q.uniform(0, 1.1), db(-21 - 5 * q.random()), q.uniform(-.9, .9))


# ================================================================ 混音
SEND = {"voice": (-11, -12), "reply": (-8, -14), "pad": (-9, None), "keys": (-9, None), "bass": (None, None),
        "drum": (-16, None), "fx": (-13, None), "amb": (-14, None)}
LEVEL = {"voice": 0.0, "reply": -1.0, "pad": -1.5, "keys": -2.0, "bass": -1.0, "drum": 0.0, "fx": 0.0, "amb": 0.0}
CUT = T(47, 10)                                               # 从这里开始，什么都没有
BACK = T(51)


JOBS = [(s10_dawn,), (speak_part, 0), (speak_part, 1), (speak_part, 2), (speak_part, 3), (s4_moon,), (s2_tree,), (s1_page,),
        (s3_sea,), (s6_limits,), (s5_windows,), (s7_code,), (s8_tones,), (s9_deaf,), (s11_ask,), (outdoors,)]
_shared = {}


def _key(j):
    """这一段依赖的代码和谱子没变，就直接用上次算好的。"""
    f, *a = JOBS[j]
    here = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(here, "synth.py"), encoding="utf-8").read()
    src += "".join(inspect.getsource(g) for g in (f, mouth, voicing, root, ladder, segments, pad, roll, gliss, note_chars, pen_strokes))
    src += repr([(s.text, s.tone, s.t, s.dur, s.f0, s.f1, s.mute) for s in K.SYLS]) + repr(K.HARMONY) + repr(CHORDS) + repr((a, VOICED, CAND))
    return hashlib.sha1(src.encode()).hexdigest()[:16]


def _work(j):
    """一段在一个进程里算完，再加进共享的分轨。随机数按段定种子，结果和进程数无关。"""
    global r
    f, *a = JOBS[j]
    path = os.path.join(OUT, "cache", f"{j:02d}_{_key(j)}.npz")
    if not os.path.exists(path):
        r = np.random.default_rng([7, j])
        for v in st.values():
            v.a[:] = 0
        f(*a)
        part = {}
        for k, v in st.items():
            nz = np.flatnonzero(np.abs(v.a).max(1) > 0)
            if len(nz):
                part[k], part[k + "_at"] = v.a[nz[0]:nz[-1] + 1], nz[0]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez(path, **part)
    z = np.load(path)
    for k in st:
        if k in z:
            i, x = int(z[k + "_at"]), z[k]
            buf, lock = _shared[k]
            with lock:
                np.frombuffer(buf, np.float32).reshape(-1, 2)[i:i + len(x)] += x
    return f.__name__


def compose():
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    for k, v in st.items():
        _shared[k] = (ctx.RawArray("f", v.n * 2), ctx.Lock())
    with ctx.Pool(4) as pool:
        for _ in pool.imap_unordered(_work, range(len(JOBS)), chunksize=1):
            pass
    for k, v in st.items():
        v.a = np.frombuffer(_shared[k][0], np.float32).reshape(-1, 2)


def render():
    t0 = time.time()
    compose()
    print(f"  各段合成 {time.time() - t0:.1f}s", flush=True)
    n = int(DUR * SR) + SR * 2
    hall, room = S.impulse(), S.impulse((.7, .55, .35), .006, .9, 12, 18, .03)
    dry = {k: v.a[:n] * db(LEVEL[k]) for k, v in st.items()}

    # 说话时，铺底和琶音让一点路
    env = S.follower(np.abs(dry["voice"]).max(1) + .6 * np.abs(dry["reply"]).max(1), .010, .30)
    duck = db(-4.2 * np.clip(env / .10, 0, 1)).astype(np.float32)[:, None]
    for k in ("pad", "keys"):
        dry[k] = dry[k] * duck
    print(f"  闪避 {time.time() - t0:.1f}s", flush=True)
    dry["pad"] = S.filt(dry["pad"], "highpass", 70).astype(np.float32)
    dry["keys"] = S.filt(dry["keys"], "highpass", 90).astype(np.float32)

    bus_h = np.zeros((n, 2), np.float32)
    bus_r = np.zeros((n, 2), np.float32)
    for k, (h, q) in SEND.items():
        if h is not None:
            bus_h += dry[k] * db(h)
        if q is not None:
            bus_r += dry[k] * db(q)
    bus_h = S.filt(bus_h, "highpass", 160).astype(np.float32)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.map(lambda q: S.reverb(*q), [(bus_h, hall), (bus_r, room)])
    wet = a + b
    print(f"  混响 {time.time() - t0:.1f}s", flush=True)

    def gate(a, tail=.03):
        """静音那一段是真的零。"""
        g = np.ones(n, np.float32)
        i, j = int(CUT * SR), int(BACK * SR)
        m = int(tail * SR)
        g[i:i + m] = np.linspace(1, 0, m)
        g[i + m:j] = 0
        return a * g[:, None]

    # 代码那一段在小节线上干脆地停住，只留一点尾巴
    i = int(T(42) * SR)
    w = np.ones(n, np.float32)
    m = int(.5 * SR)
    w[i:i + m] = np.linspace(1, .25, m)
    w[i + m:i + 6 * m] = np.linspace(.25, 1, 5 * m)
    wet = wet * w[:, None]

    mix = sum(dry.values()) + wet
    mix = S.filt(mix, "highpass", 28).astype(np.float32)
    # 各段的整体推子（dB）
    ride = np.interp(np.arange(n) / SR,
                     [T(b) for b in (0, 4, 7, 9.8, 10, 11, 15, 16.2, 18.5, 21, 23, 24, 27.5, 28.2, 30, 32, 33, 35, 37.5, 38, 41.9, 42.1, 46, 47, 51, 51.9, 52, 59.5, 60, 61, 64)],
                     [-1.5, -1, -.5, 1, 3, 0, .5, -2, -2.5, 2, 0, 0, 0, -2.5, -1.5, -1.5, -2, -2.5, -2.5, -2, 1.5, -1, -.5, -1, -2, 0, 2.2, 3.4, 1, -1, -2])
    mix *= db(ride)[:, None].astype(np.float32)
    mix = S.biquad(S.biquad(mix, "peak", 460, -2.0, .7), "shelf", 3200, 3.5, .7)
    mix = S.compress(mix, -20, 1.7, .025, .30, 0)
    mix = gate(mix)

    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    mix = mix[: int(round(DUR * SR))]
    L = meter.integrated_loudness(mix.astype(np.float64))
    mix = S.limit(mix * db(-15.0 - L).astype(np.float32), -1.4)
    f = int(.02 * SR)
    mix[-f:] *= np.linspace(1, 0, f)[:, None].astype(np.float32)
    os.makedirs(OUT, exist_ok=True)
    sf.write(os.path.join(OUT, "mix.wav"), mix, SR, subtype="PCM_24")
    if "--stems" in sys.argv:
        for k in dry:
            sf.write(os.path.join(OUT, f"stem_{k}.wav"), dry[k][: len(mix)], SR, subtype="FLOAT")
    L = meter.integrated_loudness(mix.astype(np.float64))
    print(f"混音完成 {time.time() - t0:.1f}s  {len(mix) / SR:.2f}s  {L:.1f} LUFS  峰值 {20 * np.log10(np.abs(mix).max()):.2f} dBFS")


if __name__ == "__main__":
    render()
