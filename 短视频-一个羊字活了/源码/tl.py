"""时间轴：画面、配乐、音效共用。120 BPM，24 fps → 一拍 12 帧；小羊前蹄落地 = 拍子上。"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from gait import Run, sm, ease
FPS, BEAT, DUR = 24, .5, 26.
Z = dict(ink=(0, 4), type=(4, 8), bowl=(8, 12), silk=(12, 16), lac=(16, 18), cut=(18, 20), lamp=(20, 24.5), end=(24.5, 26))
# 前蹄落地时刻；相邻两次隔 1 秒的是大跳（换材质都在腾空或落地那一下）
LANDS = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.5, 5., 5.5, 6., 6.5, 7., 7.5, 8.5, 9., 9.5, 10., 10.5, 11., 11.5, 12.5, 13., 13.5, 14., 14.5, 15., 15.5, 16.5, 17., 17.5, 18.5, 19., 19.5, 20., 20.5, 22., 22.5, 23., 23.5, 24., 24.5, 25., 25.5, 26., 26.5]   # 22.5 之后是站着不动，凑数的
JUMP = {i: h for i, h in ((LANDS.index(3.5), 1.05), (LANDS.index(7.5), .95), (LANDS.index(11.5), 1.0), (LANDS.index(15.5), .85), (LANDS.index(17.5), .85), (LANDS.index(20.5), 1.95))}
HOP = [8.5, 9., 9.5, 10., 10.5, 11., 11.5]            # 踩在碗里的几下
V0 = 3.6                                               # 奔跑速度（单位/秒），一步 1.8
_t = np.arange(-1, DUR+1, 1/240.); _v = np.interp(_t, [2.05, 2.5, 3.2, 21.98, 22.24], [0, 2.9, V0, V0, 0]); _x = np.concatenate([[0], np.cumsum((_v[1:]+_v[:-1])/2/240.)])
x_of = lambda t: float(np.interp(t, _t, _x))
def t_of(x): return float(np.interp(x, _x, _t+1e-9*np.arange(len(_t))))
X = {k: x_of(a) for k, (a, b) in Z.items()}            # 每一段开始时小羊的 x
BREAK = 20.75                                          # 撞破灯笼纸、跳出去的时刻
CATCH, LIT = 21.46, 22.0                               # 跳到最高处吞下珠子；火顺着喉咙滑下去，落地那一下灯亮、烟花开
FIRE = (22.02, 22.25, 22.5, 22.72, 23.0, 23.25, 23.5)  # 烟花
WATER = .30                                            # 碗里水面的高度
def ground(x):
    a = sm((np.asarray(x, float)-(X['bowl']-.9))/2.2)*WATER; b = sm((np.asarray(x, float)-(X['silk']-1.0))/2.4)*WATER; return a-b
run = Run(LANDS, x_of, ground, JUMP, 0., DUR, idle=lambda t: 1-ease(t, 1.95, 2.25)+ease(t, 22.06, 22.30), look=lambda t: (.42*ease(t, 22.25, 22.60)+.66*ease(t, 23.30, 23.85), 0.), pronk=lambda t: ease(t, 8.05, 8.35)*(1-ease(t, 11.75, 12.05)))
def pch(ks):
    """关键点 → 光滑曲线（不过冲）"""
    ks = np.array(ks, float); f = PchipInterpolator(ks[:, 0], ks[:, 1:]); return lambda t: f(np.clip(t, ks[0, 0], ks[-1, 0]))
