"""螺钿的贴图：贝片一片片拼的花（R=每片的随机号，G=贝片，B=描金）。python tex_lac.py 输出目录"""
import sys, os
import numpy as np, cv2
import tl
from patterns import *
def canvas(w, h, k): return dict(k=k, w=int(w*k), h=int(h*k), a=np.zeros((int(h*k), int(w*k), 3), 'f4'))
def fill(C, g, v, ch=(0, 1, 2)):
    for q in polys(g):
        x0, y0, x1, y1 = q.bounds; i0, i1 = max(int(x0*C['k'])-2, 0), min(int(x1*C['k'])+3, C['w']); j0, j1 = max(int(C['h']-y1*C['k'])-2, 0), min(int(C['h']-y0*C['k'])+3, C['h'])
        if i1 <= i0 or j1 <= j0: continue
        m = np.zeros((j1-j0, i1-i0), 'u1'); cs = [np.round(np.c_[(np.array(r.coords)[:, 0]*C['k']-i0)*16, (C['h']-np.array(r.coords)[:, 1]*C['k']-j0)*16]).astype('i4') for r in [q.exterior]+list(q.interiors)]; cv2.fillPoly(m, cs, 255, cv2.LINE_AA, 4); m = m[..., None]/255.; S = C['a'][j0:j1, i0:i1]; S[...] = S*(1-m)+np.array(v)*m
RN = np.random.default_rng(12)
def shell(C, g, gap=.008, cells=None, line=True):
    """一片贝壳：外面一道金线，里面缩一点放贝片；大片再裂成几小片"""
    if line: fill(C, g, (0, 0, 1))
    q = g.buffer(-gap)
    if q.is_empty: return
    fill(C, q, (0, 0, 0)); q = g.buffer(-gap*1.7)
    if cells:
        from scipy.spatial import Voronoi
        x0, y0, x1, y1 = q.bounds; n = max(int((x1-x0)*(y1-y0)/cells**2*1.6), 4); p = np.r_[RN.uniform((x0, y0), (x1, y1), (n, 2)), [(-99, -99), (99, -99), (99, 99), (-99, 99)]]; V = Voronoi(p)
        for i in range(n):
            r = V.regions[V.point_region[i]]
            if -1 in r or len(r) < 3: continue
            for s in polys(Polygon(V.vertices[r]).buffer(-gap*.35).intersection(q)): fill(C, s, (RN.random(), 1, 0))
    else: fill(C, q, (RN.random(), 1, 0))
def flower(C, x, y, s, seed, layers=((7, 1., .44, 3), (6, .68, .34, 3), (5, .40, .24, 2))):
    for g, tg, z, a, l, w in sorted(peony(seed, layers=layers), key=lambda q: q[2]): shell(C, place([(g, tg, z)], x, y, s)[0][0], .010*min(1, s*1.6), .16*s+.03)
    fill(C, Point(x, y).buffer(.11*s), (0, 0, 1))
def plum_(C, x, y, s, seed):
    for g, tg, z in place(plum(seed), x, y, s, seed*.7):
        if tg == '瓣': shell(C, g, .014*s+.002)
        else: fill(C, g, (0, 0, 1))
def leaf_(C, x, y, L, rot, bend=.3):
    g, c = leaf(L, L*.24, bend); T = lambda q: af.translate(af.rotate(q, rot, origin=(0, 0), use_radians=True), x, y); shell(C, T(g), .007, L*.22); fill(C, T(ribbon(c[2:-3], .014*L+.003)), (0, 0, 1))
def branch(C, pts, w):
    c = openc(pts, 16); n = len(c); shell(C, ribbon(c, w*(1-.6*np.linspace(0, 1, n))), .008, .10); return c
def bfly(C, x, y, s, rot):
    for g, tg, z in place(butterfly(), x, y, s, rot):
        if tg == '翅': shell(C, g, .010*s+.002, .20*s)
        else: fill(C, g, (0, 0, 1))
def wave(C, x0, x1, y0, n, r):
    for j in range(n-1, -1, -1):
        for i in range(int((x1-x0)/r)+2):
            c = (x0+i*r+(r/2 if j % 2 else 0), y0+j*r*.26); fill(C, Point(*c).buffer(r*.52, 24), (0, 0, 0))
            for q in range(3): R_ = r*.5*(1-q*.3); fill(C, Point(*c).buffer(R_, 24).difference(Point(*c).buffer(R_-r*.060, 24)), (RN.random(), .42, 0))
def cloudy(C, x, y, s, flip): shell(C, place([(cloud(flip), '', 0)], x, y, s)[0][0], .009, .16*s)
FW, FH, FK = 9.6, 7.2, 300; SW, SH, SK = 9.6, 3.7, 300
def floor():
    C = canvas(FW, FH, FK); rng = np.random.default_rng(3); pts = []
    for tr in range(3000):
        big = len(pts) < 17; x, y = rng.uniform(.3, FW-.3), rng.uniform(.2, FH-.2); s = rng.uniform(.42, .70) if big else rng.uniform(.13, .24)
        if any((x-a)**2+(y-b)**2 < (s*1.12+q)**2 for a, b, q in pts): continue
        pts.append((x, y, s))
        if big:
            for k in range(6): a = rng.uniform(0, TAU); leaf_(C, x+.8*s*np.cos(a), y+.8*s*np.sin(a), s*.72, a-np.pi/2+rng.uniform(-.5, .5))
            flower(C, x, y, s, tr % 97)
        elif rng.random() < .22: bfly(C, x, y, s*1.7, rng.uniform(0, 6))
        else: plum_(C, x, y, s*1.5, tr % 53)
        if len(pts) > 120: break
    return C['a']
def screen():
    C = canvas(SW, SH, SK); rng = np.random.default_rng(8); fill(C, Point(6.4, 2.62).buffer(.70, 64), (0, 0, 1)); shell(C, Point(6.4, 2.62).buffer(.67, 64), .006, .13); wave(C, -.3, SW+.3, -.02, 5, .56)
    for x, y, s, f in ((5.35, 2.35, .62, 0), (7.35, 2.95, .72, 1), (2.2, 3.15, .60, 0), (8.6, 2.2, .55, 1), (.6, 2.6, .5, 1)): cloudy(C, x, y, s, f)
    tips = []
    for P_, w in (([(-.2, .2), (.7, .9), (1.3, 1.7), (2.3, 2.1), (3.4, 2.75), (4.7, 2.95)], .20), ([(1.3, 1.7), (1.5, 2.5), (1.2, 3.2), (1.5, 3.6)], .11), ([(2.3, 2.1), (3.1, 1.9), (3.9, 2.1), (4.7, 1.85)], .10), ([(3.4, 2.75), (3.7, 3.2), (4.3, 3.5)], .08), ([(9.8, .3), (9.0, 1.1), (8.3, 1.5), (7.4, 1.6), (6.7, 1.3)], .16), ([(8.3, 1.5), (8.1, 2.1), (7.6, 2.4)], .08)): c = branch(C, P_, w); tips += [tuple(c[i]) for i in np.linspace(len(c)*.25, len(c)-1, 8).astype(int)]
    for i, (x, y) in enumerate(tips):
        for k in range(2): plum_(C, x+rng.normal(0, .13), y+rng.normal(0, .13), rng.uniform(.20, .36), i*2+k)
    for x, y, s, r in ((5.2, 1.45, .42, .5), (3.0, 1.2, .34, -.6), (6.0, 1.75, .30, -.3), (8.0, 3.25, .30, .9), (4.95, .95+1.45, .24, .2)): bfly(C, x, y, s, r)
    return C['a']
if __name__ == '__main__':
    d = sys.argv[1]
    for n, a in (('lac_floor', floor()), ('lac_screen', screen())): cv2.imwrite('%s/%s.png' % (d, n), (np.clip(a[..., ::-1], 0, 1)*255).astype('u1')); print(n, a.shape)
