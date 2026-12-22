"""音效层：每一下都对着画面里的动作（时刻从镜头代码里抄来的）。build() 返回五条总线和一张落点表。"""
import numpy as np
from kit import *
D = 45.5
def P(deg, octv=4): return 440 * 2 ** (([0, 2, 4, 7, 9][deg % 5] + 12 * (deg // 5) + 12 * (octv - 4) - 7) / 12)  # D 宫五声：D E F# A B
def fade(x, a=0.0, b=0.0):
    n = len(x); e = np.ones(n); i = min(int(a * SR), n); j = min(int(b * SR), n)
    if i: e[:i] *= np.linspace(0, 1, i) ** 1.5
    if j: e[-j:] *= np.linspace(1, 0, j) ** 1.5
    return x * (e if x.ndim == 1 else e[:, None])
def fly(x, a, b): return pan(x, np.linspace(a, b, len(x)))
def swell(x, p=2.0): return norm(x * np.linspace(0, 1, len(x)) ** p)
def tight(x, d): return fade(x[:int(d * SR)], 0, min(.03, d / 3))
def irons(seed, k=1.0): # 一泼铁水：木板击打 + 铁水炸开 + 满天的噼啪
    r = rs(seed); d = 1.9; y = np.zeros(int(d * SR)); a = thud(.5, seed, 64); y[:len(a)] += a * .9; b = banzi(420, seed); y[:len(b)] += b * .5; n = bp(noise(d, r), 300, 5200) * env(d, .003, .10) * .30; s = sizzle(d, seed + 3, 1500, .55) * .62; return norm(y + n + s) * k
def gallop(seed, g=1.0): # 鹿蹄：哒哒嗒
    y = np.zeros(int(.5 * SR))
    for t, a, f in ((0, 1, 330), (.125, .62, 410), (.25, .8, 370)): s = step(seed + int(t * 80), f, .5); i = int(t * SR); y[i:i + len(s)] += s * a
    return y * g

def build():
    dry, hall, room, air, big = [Mix(D) for _ in range(5)]
    # ================= 商：大殿 0~5 =================
    hall.add(0, fade(drone(4.5, 55.0, 3), .35, .5), .24); hall.add(0, fade(drone(4.5, 82.4, 5), 1.0, .5), .10)
    dry.add(0, fade(fire(4.1, 2), .1, .5), .16, -.3); hall.add(0, fade(wind(4.3, 260, 4), .2, .5), .10)
    hall.add(.03, chime(P(8, 5), 1.6, 3), .20, .6, "第一声亮"); big.add(.0, taiko(46, 1.6, 1, .35), .40); hall.add(.0, bell(P(0, 2), 3.2, 14, .5), .26)
    # 火星：擦着镜头飞过 → 左边两盏灯 → 贴地 → 右边两盏灯 → 右上角扎下去
    K = [0, .15, .45, .76, 1.10, 1.42, 1.70, 2.27]; X = [.95, .55, -.35, -.75, 0, .78, .70, 0]; course = lambda t0, d: np.interp(t0 + T(d), K, X)
    dry.add(.0, fly(whoosh(.62, 700, 5200, 11, 1.0, .24, .7), .95, -.45), .66, 0, "火星擦着镜头飞过去"); dry.add(.02, fly(swell(whoosh(.34, 240, 900, 13, 1, .4), .5), .8, -.1), .40)
    y = whoosh(2.2, 1700, 5200, 15, 1.0, .5, .5); hall.add(.08, pan(y, course(.08, len(y) / SR)[:len(y)]), .20); y = sizzle(2.15, 16, 420, 2.2); hall.add(.12, pan(y, np.interp(.12 + np.arange(len(y)) / SR, K, X)), .22, 0, "一路掉火渣")
    y = shimmer(2.0, 4, 60); hall.add(.1, pan(y, np.interp(.1 + np.arange(len(y)) / SR, K, X)), .16)
    for k, (t, q) in enumerate(((.72, -.45), (.79, -.7), (1.36, .5), (1.44, .65))): n = bp(noise(.55, rs(170 + k)), 110, 1500) * env(.55, .02, .13); hall.add(t, norm(n), .34, q, "灯火蹿一下" if k == 0 else ""); hall.add(t + .02, chime(P(5 + k, 5), 1.0, 171 + k), .07, q)
    hall.add(1.42, whoosh(.76, 260, 2600, 12, 1.2, .76), .30, 0, "镜头推近")
    hall.add(2.27, bell(P(3, 3), 5.5, 7, .9), .62, 0, "火星落在青铜上"); hall.add(2.27, bell(P(0, 3), 5, 8, .7), .36); hall.add(2.27, sizzle(.8, 5, 700, .3), .28); big.add(2.27, taiko(52, 1.8, 2, .5), .45)
    hall.add(2.31, shimmer(1.2, 9, 60), .20); hall.add(2.4, fade(rumble(1.62, 6, 110), .8, .02), .30, 0, "金光漫过纹路")
    hall.add(2.99, grind(.16, 3), .34, -.25, "眼睛开一条缝"); hall.add(3.17, grind(.13, 4), .38, .2); hall.add(3.25, chime(P(5, 5), 1.0, 5), .26, 0, "睁开")
    dry.add(3.455, banzi(1500, 34), .15, 0, "眨眼"); dry.add(3.505, banzi(1750, 35), .12)
    hall.add(3.45, crack(.55, 3, 60), .62, -.2, "裂开"); hall.add(3.56, crack(.43, 4, 50), .5, .3); hall.add(3.3, riser(.70, 160, 6500, 5), .34); hall.add(3.45, fade(rumble(.56, 9, 140), .3, .01), .62)
    big.add(4.0, boom(3.0, 2), 1.0, 0, "炸开"); big.add(4.0, taiko(44, 2.0, 4), .7); hall.add(4.0, dagong(3.4, 110, 6), .34); hall.add(4.02, ceramic(1.1, 60, 9), .16); hall.add(4.03, debris(1.3, 70, 420, 2600, 3, .09, .6), .42, 0, "青铜碎块"); hall.add(4.05, shimmer(1.0, 12, 70), .18)
    dry.add(4.40, banzi(1700, 3), .14, 0, "眨眼"); dry.add(4.45, pop(700, 3), .15)
    dry.add(4.60, whoosh(.44, 300, 3000, 14, 1.3, .8), .5, 0, "冲向镜头")
    # ================= 秦：俑坑 5~9 =================
    dry.add(4.99, whistle(.26, 1500, 520, 2), .13, 0, "从天上掉下来"); big.add(5.25, thud(.6, 3, 58), .95, 0, "落地"); big.add(5.25, taiko(56, 1.6, 6), .45); room.add(5.26, bp(noise(.9, rs(4)), 160, 1800) * env(.9, .01, .22), .11, 0, "扬尘")
    for t, p in ((5.60, -.5), (5.86, .5)): dry.add(t, whoosh(.16, 700, 2200, int(t * 10), 1, .5), .17, p, "扭头看"); dry.add(t + .10, banzi(1250, 7), .15, p)
    room.add(6.0, fade(wind(1.0, 220, 7), .05, .1), .12)
    for t, p in ((6.125, 0), (6.25, .5), (6.375, -.5)): room.add(t - .05, grind(.10, int(t * 100)), .30, p); room.add(t, banzi(620 + 90 * p, int(t * 7)), .62, p, "陶俑的眼珠子转过来"); big.add(t, taiko(88, .5, int(t * 9), .8), .28)
    dry.add(6.43, pop(880, 5), .34, 0, "小怪一哆嗦"); dry.add(6.46, rattle(.16, 26, 34, 4), .06)
    room.add(6.52, crack(.32, 8, 46), .42, 0, "变成陶"); room.add(6.50, riser(.32, 500, 2600, 6), .12); dry.add(6.66, gulp(3), .46, 0, "咽口水"); room.add(6.80, bubble(1250, 3), .30, .3, "一滴汗")
    big.add(7.0, debris(.9, 70, 260, 1500, 8, .05, .6), .62, 0, "陶壳崩开"); big.add(7.0, taiko(60, 1.6, 8), .75); room.add(7.0, crack(.18, 12, 30), .6); room.add(7.02, bp(noise(.8, rs(14)), 180, 2200) * env(.8, .01, .2), .10)
    for i in range(14): room.add(7.25 + i * .125, step(i + 3, 175 if i % 2 else 205), (.34 if i % 2 else .25) * min(1, .4 + i * .12), -.12, "跑" if i == 0 else "")
    HEEL = (.50, .625, .75, .875, 1.0, 1.0, 1.125, 1.25, 1.25, 1.375, 1.5, 1.5, 1.625, 1.75); FRONT = (.44, .56, .69, .81, .90, 1.06, 1.12, 1.19, 1.31, 1.40, 1.47, 1.56)
    for i, u in enumerate(HEEL): dry.add(7.0 + u - .22, fly(arrow(.24, i % 5), -.95, -.35), .20 if i % 2 else .27); room.add(7.0 + u, stick(i % 6), .40 if i % 2 == 0 else .27, -.4, "冷箭追着脚后跟扎" if i == 0 else "")
    for i, u in enumerate(FRONT): dry.add(7.0 + u - .26, fly(arrow(.28, 7 + i % 4), -.8, .5), .17); room.add(7.0 + u, stick(6 + i % 5), .17, .3 + .04 * (i % 6), "一波从头顶飞过去" if i == 0 else "")
    room.add(8.60, whoosh(.55, 500, 3600, 21, 1.1, .72), .32, 0, "撞进墙里"); room.add(8.95, debris(.7, 60, 700, 3200, 22, .03, .7), .22)
    # ================= 唐：壁画 9~14 =================
    big.add(9.0, taiko(66, 1.4, 11), .42); room.add(9.0, shimmer(1.6, 23, 70), .24, 0, "颜料化开")
    for i, n in enumerate([5, 7, 8, 9, 10, 9, 8, 10, 12]): t = 9.0 + i * .25; room.add(t, pluck(P(n, 4), 1.3, 40 + i, .35), .30, -.15 + .03 * i, "一步一朵莲花" if i == 0 else ""); room.add(t, chime(P(n, 5), 1.1, i), .10, .1); dry.add(t, bubble(520 + 40 * i, i), .16)
    for i in range(15): dry.add(9.0 + i * .125, step(i + 30, 260), .10, -.12)
    for i in range(7): room.add(10.5 + i * .5, gallop(60 + i), .30 if i > 1 else .16 + .08 * i, -.5 + .15 * min(i, 3), "鹿蹄" if i == 0 else "")
    for i in range(7): room.add(10.5 + i * .5, chime(P(7, 6), .5, 70 + i), .045, -.2)
    dry.add(10.85, whoosh(.45, 420, 2000, 24, 1, .5), .28, 0, "翻身上鹿"); room.add(11.3, thud(.3, 9, 120), .34); room.add(11.3, chime(P(8, 5), 1.4, 9), .16)
    dry.add(12.72, whoosh(.8, 320, 1500, 25, 1, .45), .26, 0, "鹿跃起来"); room.add(12.75, shimmer(1.0, 26, 34), .13)
    dry.add(13.40, whoosh(.55, 1700, 340, 26, .8, .8), .34, 0, "往下一扎"); big.add(13.92, splash(1.9, 27, .5, .35, .28, .7, .02), .62, 0, "扎进颜料里"); big.add(13.92, taiko(58, 1.2, 28, .6), .40); room.add(14.0, bubble(420, 5), .22, -.3); room.add(14.12, bubble(620, 6), .18, .3); room.add(14.2, bubble(820, 7), .14)
    # ================= 宋：千里江山 14~20 =================
    dry.add(14.18, whistle(.32, 1300, 560, 5), .09); big.add(14.5, thud(.5, 12, 84), .72, 0, "落在画轴上"); room.add(14.5, banzi(430, 9), .5)
    x = roll(4.75, 3); room.add(14.55, fade(x, .15, .4), .30, 0, "画轴滚起来"); room.add(14.55, fade(paper(4.6, 6), .3, .6), .05)
    for i in range(18): t = 14.85 + i * .07; room.add(t, pluck(P(i % 15, 3 if i < 15 else 4), 1.0, 90 + i, .3), .15 + .006 * i, -.7 + 1.4 * ((i % 2) * .5 + i / 36), "山一座座立起来" if i == 0 else ""); room.add(t, pop(260 + 22 * i, i), .12, -.5 if i % 2 else .5)
    for k, t in enumerate((16.5, 17.5)): room.add(t - .5, whoosh(.5, 380, 1700, 31 + k, 1, .5), .24, 0, "蹦一下" if k == 0 else "转个圈"); room.add(t, banzi(470, 12 + k), .42); big.add(t, thud(.35, 14 + k, 96), .32)
    for i in range(34):
        t = 14.75 + i * .125
        if not (15.95 < t < 16.5 or 16.95 < t < 17.5): room.add(t, step(i + 60, 300, .4), .13 if i % 2 else .09)
    for t, p, g in ((15.6, .6, .15), (16.9, -.6, .12), (18.1, .3, .10)): air.add(t, crane(int(t * 10)), g, p, "鹤叫")
    air.add(17.6, fly(whoosh(.9, 900, 2400, 33, 1, .5), -.7, .7), .10)
    n = noise(2.35, rs(41)); sea = lp(n, 900) * np.linspace(0, 1, len(n)) ** 1.7 + .55 * bp(noise(2.35, rs(42)), 900, 6500) * np.linspace(0, 1, len(n)) ** 2.6
    room.add(18.2, fade(norm(sea), 0, .14), 1.35, 0, "大浪卷过来"); room.add(18.4, swell(rumble(1.6, 43, 80), 1.6), .85); dry.add(19.28, pop(900, 8), .30, 0, "回头一看，愣住"); dry.add(19.32, gulp(8), .22)
    dry.add(19.72, swell(whoosh(.30, 300, 2400, 39, 1.2, .95), 1.5), .40, 0, "浪头从上面压下来"); big.add(19.98, splash(2.8, 44, .28, .30, .50, 1.3, .03), .95, 0, "拍在镜头上"); big.add(20.0, boom(1.8, 45), .36); room.add(20.02, splash(2.2, 46, .5, 0, .4, 1.1, .05), .42)
    # ================= 明：青花瓶 20~25.5 =================
    dry.add(20.55, fade(sum(np.sin(2 * np.pi * f * T(2.9)) * a for f, a in ((P(3, 4), 1), (P(3, 5), .35), (P(8, 5), .16))) / 1.5, .5, .15), .035, 0, "瓷的嗡嗡声")
    for i in range(19): dry.add(20.75 + i * .125, modal(.12, [1900 + 160 * (i % 3), 3300], [1, .4], [.02, .012], rs(i)), .16 if i % 2 else .11, .15, "在瓷面上跑" if i == 0 else "")
    room.add(21.32, roar(1.25, 3), .40, -.55, "龙追上来"); room.add(22.42, roar(1.0, 9), .44, -.35); dry.add(21.3, whoosh(.7, 260, 900, 34, 1, .5), .24, -.5)
    room.add(21.55, rattle(1.9, 2.4, 13, 5), .44, 0, "瓶子越晃越快"); big.add(21.75, fade(rumble(1.7, 46, 100), 1.0, .05), .28)
    dry.add(23.45, grind(.3, 11), .20, 0, "倒了"); dry.add(23.5, whistle(.98, 1750, 330, 7), .17, 0, "往下掉"); dry.add(23.6, swell(whoosh(.9, 240, 1200, 35, 1, .96), 1.4), .26)
    # 盖碗的盖子跟着跳、橘子滚下桌
    for n in range(14, 32):
        lt = (n * np.pi - .4) / 25; k = min(1, max(0, float(np.interp(lt, [1.5, 2.6, 3.0, 3.45], [0, .83, 1.0, .83]))))
        if 1.75 < lt < 3.75: room.add(20 + lt, modal(.22, [2650 + 130 * (n % 3), 4300, 6900], [1, .5, .25], [.05, .03, .02], rs(n)), .24 * k * k, -.5, "碗盖跳起来" if n == 15 else "")
    room.add(23.2, thud(.3, 25, 130), .30, .35, "橘子滚下来"); room.add(23.42, thud(.2, 26, 150), .16, .3)
    for t, q in ((24.62, -.4), (24.72, .45), (24.98, -.35), (25.10, .5)): room.add(t, thud(.22, int(t * 50), 140), .20, q)
    big.add(24.5, ceramic(2.2, 150, 11), .85, 0, "碎了"); big.add(24.5, boom(2.2, 47), .62); big.add(24.5, taiko(50, 1.8, 48), .5); room.add(24.52, debris(1.2, 60, 1500, 5200, 49, .05, .5), .24)
    dry.add(24.58, whistle(.34, 500, 1150, 8), .07, 0, "小怪飞起来"); room.add(24.62, shimmer(.8, 36, 50), .16)
    dry.add(24.90, swell(whoosh(.60, 420, 3800, 37, 1.3, .95), 1.6), .48, 0, "一块碎片冲向镜头"); dry.add(25.46, ceramic(.5, 18, 50), .20)
    # ================= 清：皮影戏 25.5~30.5（锣鼓点） =================
    big.add(25.5, dagong(2.6, 172, 2), .60, 0, "仓——开戏"); big.add(25.5, bo(.9, 3, .2), .34); room.add(25.5, fire(5.0, 12), .16, .4)
    da = lambda t, g, s=0: room.add(t, banzi(930 + 60 * (s % 3), 100 + s % 8), g * 1.35, .12)            # 单皮鼓
    cai = lambda t, g, s=0: room.add(t, tight(bo(.5, 200 + s % 6, .07), .3), g * 1.5, -.3)               # 才
    tai = lambda t, g, s=0: room.add(t, tight(xiaoluo(.6, 700 + 12 * (s % 3), s % 6), .45), g * 1.45, .3)  # 台
    cang = lambda t, g, s=0: (big.add(t, dagong(2.2, 165, s), g), big.add(t, bo(.8, 300 + s, .16), g * .62), big.add(t, taiko(66, 1.0, 310 + s), g * .8))
    for i in range(11): da(25.625 + i * .125, .16 + .022 * i, i)
    for i, t in enumerate((25.75, 26.0, 26.25, 26.5)): cai(t, .20 + .02 * i, i)
    for i, t in enumerate((25.875, 26.125, 26.375, 26.625)): tai(t, .20 + .02 * i, i)
    dry.add(25.72, whoosh(.45, 500, 1800, 51, 1, .5), .20, -.6, "小怪上场"); dry.add(26.12, whoosh(.45, 600, 2300, 52, 1, .5), .22, .6, "孙悟空上场")
    for i in range(6): da(26.70 + i * .05, .20 + .03 * i, i)
    hitw = lambda t, g, s: (room.add(t, banzi(760, s), g), room.add(t, modal(.5, [1350, 2220, 3480, 5100], [1, .7, .5, .3], [.12, .09, .06, .04], rs(s)), g * .26), room.add(t, sizzle(.7, s, 600, .2), g * .34))
    for k, (t, g) in enumerate(((27.0, .62), (27.5, .62), (28.0, .66), (29.0, .84))): cang(t, g, k); hitw(t, .55, 60 + k); dry.add(t - .14, whoosh(.15, 700, 2600, 61 + k, 1, .85), .26, 0, "一锣一招" if k == 0 else "")
    for a in (27.0, 27.5): tai(a + .125, .24, 1); cai(a + .25, .26, 2); tai(a + .375, .26, 3)
    dry.add(28.02, whoosh(.36, 500, 2200, 66, 1, .5), .26, .3, "翻跟头"); dry.add(28.36, whoosh(.4, 600, 2600, 67, 1, .5), .26, -.3)
    for i, t in enumerate((28.25, 28.5, 28.75)): cai(t, .26, i + 5); tai(t + .125, .26, i + 5)
    for i in range(8): da(28.5 + i * .0625, .16 + .03 * i, i)
    dry.add(29.03, riser(.62, 180, 2600, 68), .36, 0, "金箍棒变大"); room.add(29.05, rattle(.6, 14, 30, 69), .10)
    i = 0; t = 29.25
    while t < 30.42: (cai if i % 2 else tai)(t, .20 + .012 * i, i); da(t, .20 + .01 * i, i); i += 1; t += .125 if i < 4 else .0834 if i < 9 else .0625
    dry.add(29.52, whoosh(.52, 220, 1500, 70, 1.2, .72), .60, 0, "一棒扫过去"); big.add(29.95, thud(.6, 71, 50), .50)
    room.add(29.5, sizzle(1.1, 72, 900, .8), .28, 0, "火星四溅"); room.add(29.86, fade(fire(.8, 73), .1, .1), .55, 0, "幕布烧穿"); dry.add(29.75, riser(.75, 240, 7000, 74), .36)
    # ================= 今：打铁花 30.5~35 =================
    big.add(30.5, boom(2.6, 75), .80, 0, "铁花炸开"); big.add(30.5, bo(1.6, 76, .5), .30)
    for k, (t, p) in enumerate(((30.52, -.35), (31.0, .45), (31.5, -.55), (32.0, .1), (32.5, .3), (33.0, -.5), (33.5, .55), (34.0, -.15), (34.5, .35))): air.add(t, irons(80 + k), .92 if k < 4 else .74, p, "一泼铁花" if k == 0 else "")
    air.add(30.5, fade(crowd(2.4, 1, 46), .03, .4), .44, 0, "人群哇——"); air.add(32.3, fade(crowd(2.7, 2, 50), .3, .5), .36); air.add(34.9, fade(crowd(2.8, 3, 50), .2, .6), .34); air.add(36.9, fade(crowd(2.0, 4, 40), .3, .5), .22)
    big.add(30.84, thud(.5, 90, 70), .50, 0, "落地"); dry.add(31.04, pop(620, 9), .16, 0, "看呆"); dry.add(31.90, pop(430, 10), .28, 0, "蹦起来"); dry.add(31.92, whoosh(.5, 400, 2200, 91, 1, .6), .26)
    dry.add(32.42, fly(whoosh(.85, 240, 1400, 92, 1, .5), -.8, .1), .46, 0, "鱼灯冲进来"); dry.add(32.7, fade(paper(2.2, 14), .2, .5), .05)
    dry.add(34.62, riser(.42, 300, 5200, 93), .30, 0, "冲上天")
    # ================= 满城烟花 35~38.5 =================
    for k, (t, x) in enumerate(((35.0, -13), (35.5, 13), (36.0, -5), (36.5, 17), (36.75, -18), (37.0, 5), (37.25, -10), (37.5, 12), (37.75, -15), (38.0, 0))): air.add(t, firework(2.4, 100 + k), (.74 if k in (0, 9) else .54), float(np.clip(x / 20, -.8, .8)), "烟花" if k == 0 else "")
    for t, a, b in ((35.35, -.5, .5), (36.35, .6, -.5), (37.2, -.6, 0)): dry.add(t, fly(whoosh(.8, 260, 1500, int(t * 10), 1, .5), a, b), .26, 0, "鱼灯绕圈" if a == -.5 else "")
    dry.add(37.95, pop(560, 11), .16, 0, "抱住鱼")
    # ================= 年画 38.5~43 =================
    for k, t in enumerate((38.5, 39.0, 39.5, 40.0)): dry.add(t - .16, whoosh(.17, 1500, 420, 110 + k, 1, .9), .34); big.add(t, stamp(k + 1), .95, 0, ["墨线版", "红版", "黄版", "绿版"][k]); big.add(t, taiko(62, 1.2, 120 + k), .62); room.add(t + .05, paper(.24, k + 1), .22, [0, -.4, .4, 0][k]); room.add(t, banzi(300, k), .30)
    room.add(40.12, shimmer(1.0, 121, 56), .20, 0, "活过来")
    for i, n in enumerate((5, 7, 8, 10)): room.add(40.125 + i * .0625, chime(P(n, 5), 1.2, 130 + i), .13)
    dry.add(40.5, stamp(9), .40, .55, "盖章"); room.add(40.53, chime(P(12, 5), 1.0, 135), .20, .1, "眨一下眼")
    hall.add(40.74, fly(whoosh(.70, 1500, 5200, 11, 1.0, .85, .5), .8, 0), .22, 0, "那颗火星又飞来了"); hall.add(40.78, fly(shimmer(.62, 4, 26), .8, 0), .17)
    hall.add(41.42, bell(P(3, 3), 5.0, 7, .9), .50, 0, "同一声钟"); hall.add(41.42, bell(P(0, 3), 4.6, 8, .7), .30); big.add(41.42, taiko(52, 1.8, 2, .5), .36); hall.add(41.42, fade(sizzle(1.3, 140, 900, .7), 0, .3), .34, 0, "从里往外烧"); hall.add(41.45, fade(fire(1.5, 141), .1, .5), .40); hall.add(41.6, fade(swell(dagong(1.2, 98, 9)[::-1].copy(), .4), 0, .02), .10)
    hall.add(42.07, grind(.16, 21), .32, .2, "眼皮落下来"); hall.add(42.52, grind(.14, 22), .36, -.2); hall.add(42.65, thud(.4, 23, 92), .50, 0, "合上")
    # ================= 归位 43~45.5 =================
    hall.add(42.86, whoosh(.6, 1800, 260, 150, .8, .3), .20, 0, "退出来"); hall.add(43.0, bell(P(0, 2), 4.0, 12, .5), .66, 0, "余音"); big.add(43.0, taiko(46, 2.4, 14, .5), .62, 0, "最后一声大鼓"); hall.add(43.0, bell(P(3, 2), 3.6, 15, .5), .30)
    hall.add(42.7, fade(drone(2.8, 55.0, 3), .5, .30), .24); hall.add(42.7, fade(drone(2.8, 82.4, 5), .6, .30), .10); dry.add(42.7, fade(fire(2.8, 2), .4, .25), .16, -.3); hall.add(42.7, fade(wind(2.8, 260, 4), .4, .3), .10)
    hall.add(43.75, chime(P(5, 5), 1.7, 160), .15, .3, "甜菜 出品"); hall.add(44.0, chime(P(8, 5), 1.5, 161), .11, .3)
    return dict(dry=dry, hall=hall, room=room, air=air, big=big)
if __name__ == "__main__":
    import time; t0 = time.time(); B = build(); L = sorted(x for m in B.values() for x in m.log)
    for t, n in L: print(f"{t:6.2f}  {n}")
    for k, m in B.items(): print(k, "峰", round(float(np.abs(m.b).max()), 2), "均方", round(float(np.sqrt((m.b ** 2).mean())), 4))
    print("用时", round(time.time() - t0, 1), "秒,", len(L), "处有名字的落点")
