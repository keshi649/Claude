"""水墨那段的贴图。python tex_ink.py 目录 字体.ttf [lamb|flow|paint]
 flow：毛笔“羊”字 + 落款 → 墨散开、流成小羊（逐帧浓度图 ink_XX.png）
 paint：小羊跑过去时晕开的山水（浓度、红色、“第几秒晕到这里”三张图）"""
import sys, os
import numpy as np, cv2
from scipy import ndimage as nd
import tl
from patterns import *
from glyph import glyph
BX, BY = 4.62, 2.90                                    # 纸的半宽、半高（世界坐标，中心在原点）
CHC, CHS = (0., .28), 3.70                             # “羊”字的中心、高
SGX, SGY, SGS = 2.25, -.95, .60                        # 印章中心、边长
K = 220                                                # 每单位像素数
W, H = int(2*BX*K), int(2*BY*K)
T0, T1, NF = .5, 1.30, 24                              # 墨从 0.5 秒流到 1.3 秒，逐帧（24 fps）存图
def raster(g, k=K, ss=1):
    m = np.zeros((int(2*BY*k), int(2*BX*k)), 'u1')
    for q in polys(g): cv2.fillPoly(m, [np.round(np.c_[(np.array(r.coords)[:, 0]+BX)*k*16, (BY-np.array(r.coords)[:, 1])*k*16]).astype('i4') for r in [q.exterior]+list(q.interiors)], 255, cv2.LINE_AA, 4)
    return m.astype('f4')/255
def fbm(shape, s, seed, oct=4, ax=(1, 1)):
    rng = np.random.default_rng(seed); out = np.zeros(shape, 'f4'); a = 1.
    for o in range(oct):
        h, w = max(int(shape[0]/s/ax[1])+3, 3), max(int(shape[1]/s/ax[0])+3, 3); out += a*cv2.resize(rng.normal(size=(h, w)).astype('f4'), (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC); a *= .55; s /= 2.1
        if s < 1.5: break
    return out/out.std()
def dirblur(a, ang, L):
    k = np.zeros((2*L+1, 2*L+1), 'f4'); c = L
    for t in np.linspace(-L, L, 4*L+1): k[int(round(c-t*np.sin(ang))), int(round(c+t*np.cos(ang)))] = 1
    return cv2.filter2D(a, -1, k/k.sum(), borderType=cv2.BORDER_REFLECT)
def char_mask(font):
    """毛笔字：边缘洇开、笔画里有飞白（干笔丝）"""
    g = af.translate(glyph('羊', font, 12, CHS), *CHC); m = raster(g); d = cv2.distanceTransform((m > .5).astype('u1'), cv2.DIST_L2, 5)/K; rng = np.random.default_rng(3); n = rng.normal(size=m.shape).astype('f4')
    hs, vs = dirblur(n, np.radians(6), 60), dirblur(n, np.radians(90), 60); hs, vs = nd.gaussian_filter(hs, .8), nd.gaussian_filter(vs, .8); hs /= hs.std(); vs /= vs.std()
    X, Y = np.meshgrid((np.arange(m.shape[1])+.5)/K-BX, BY-(np.arange(m.shape[0])+.5)/K); f = fbm(m.shape, 60, 5); dry = np.zeros_like(m)
    # 飞白的位置：竖画下半截、长横右半截
    dry = np.maximum(dry, sm_(-.25-Y, 0, 1.1)*sm_(.42-np.abs(X-.05), 0, .1)*(vs+.35*f > .55)); dry = np.maximum(dry, sm_(X-.25, 0, .9)*sm_(.55-np.abs(Y-.05), 0, .2)*(hs+.35*f > .75)); dry = np.maximum(dry, .7*(hs+.3*f > 1.75)*(np.abs(X) > .3))
    e = fbm(m.shape, 9, 6, 2); edge = np.clip((d-.006-.006*e)/.012, 0, 1)*(m > .35); a = edge*(1-.93*nd.gaussian_filter(dry.astype('f4'), .7)); hal = nd.gaussian_filter(m, 7)*.20*(1+.4*f); return np.clip(np.maximum(a*(.93+.05*f), hal*(m < .5)), 0, 1)
def sm_(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
SIGN = '丁未年甜菜出品'
def sign_mask(font):
    s, y = .245, 1.30; g = [af.translate(glyph(c, font, 8, s), SGX+.012*((i*7) % 3-1), y-i*.275) for i, c in enumerate(SIGN)]; return raster(unary_union(g))
def seal_mask(font):
    """印章：朱文竖印“甜菜”（上甜下菜，横竖都不会念反），边上有残破"""
    s = SGS; fr = box(-s*.36, -s*.62, s*.36, s*.62).buffer(.02).difference(box(-s*.36+.040, -s*.62+.040, s*.36-.040, s*.62-.040)); a, b = glyph('甜', font, 8, 1.), glyph('菜', font, 8, 1.)
    fit = lambda g, cy: af.translate(af.scale(g, .29/(g.bounds[2]-g.bounds[0]), .285/(g.bounds[3]-g.bounds[1]), origin=(0, 0)), 0, cy); g = unary_union([fr, fit(a, .158).buffer(.006), fit(b, -.158).buffer(.006)]); m = raster(af.translate(af.rotate(g, 1.5), SGX, SGY)); f = fbm(m.shape, 7, 9, 3); return np.clip(nd.gaussian_filter(m, 1.1)*1.15-.05, 0, 1)*np.clip(1.02-.55*np.clip(f-1.05, 0, 1), 0, 1)
def splat(P, w, sig=1.4):
    """粒子 → 浓度图"""
    x, y = (P[:, 0]+BX)*K-.5, (BY-P[:, 1])*K-.5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x-i, y-j; a = np.zeros(H*W, 'f8')
    for dx, dy, q in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)): ii, jj = i+dx, j+dy; ok = (ii >= 0) & (ii < W) & (jj >= 0) & (jj < H); a += np.bincount((jj*W+ii)[ok], (w*q)[ok], H*W)
    return nd.gaussian_filter(a.reshape(H, W).astype('f4'), sig)
def curl(P, t, seed, s=1.):
    """旋涡流场（几层正弦叠起来，处处不散不聚）"""
    rng = np.random.default_rng(seed); v = np.zeros_like(P)
    for k in range(14): q = rng.normal(size=2)*rng.uniform(.8, 2.6)*s; ph, w = rng.uniform(0, 6.28), rng.uniform(-3, 3); c = np.cos(P@q+ph+w*t)/np.linalg.norm(q)**.6; v += np.c_[-q[1]*c, q[0]*c]*.30
    return v
def ot(A, B, it=90, seed=1):
    """切片最优传输：把 A 的点一个个对到 B 上，谁也不多走冤枉路"""
    rng = np.random.default_rng(seed); X = A.copy()
    for k in range(it): a = rng.uniform(0, np.pi); u = np.array([np.cos(a), np.sin(a)]); ix, ib = np.argsort(X@u), np.argsort(B@u); d = np.empty(len(X)); d[ix] = (B@u)[ib]-(X@u)[ix]; X += np.outer(d, u)*(1. if k < it*.7 else .6)
    from scipy.spatial import cKDTree
    return X
def sample(m, n, seed):
    rng = np.random.default_rng(seed); p = np.clip(m, 0, 1).ravel().astype('f8'); p[p < .04] = 0; i = rng.choice(len(p), n, p=p/p.sum()); return np.c_[(i % W+rng.random(n))/K-BX, BY-(i//W+rng.random(n))/K]
def flow(d, font):
    ch, sg = char_mask(font), sign_mask(font); src = np.maximum(ch, sg*.95); np.save(d+'/ink_src.npy', src.astype('f2')); cv2.imwrite(d+'/ink_char.png', (src*255).astype('u1')); lamb = cv2.imread(d+'/ink_lamb.png', 0).astype('f4')/255; lamb = cv2.resize(lamb, (W, H), interpolation=cv2.INTER_AREA)
    N = 620000; A, B = sample(src, N, 1), sample(lamb, N, 2); Bt = ot(A, B); hit = np.array([-1.35, -.35]); r = np.linalg.norm(A-hit, axis=1); rng = np.random.default_rng(4); jit = rng.normal(size=N); delay = np.clip(r/4.6, 0, 1)*.34+.03*np.abs(jit); w0, w1 = src.sum()/N, lamb.sum()/N; out = A-hit; out /= np.linalg.norm(out, axis=1, keepdims=True)+.3; spd = rng.gamma(2., .5, N)
    global one
    def one(f):
        t = f/24; T = T1-T0; u = np.clip((t/T-delay)/(1-delay), 0, 1); s = u**2.1*(3.1-2.1*u) if False else np.clip(u, 0, 1)**1.7; s = s*s*(3-2*s) if False else s; e = sm_(u, .0, 1.); burst = np.sin(np.pi*np.clip(u, 0, 1))**1.2
        P = A*(1-e)[:, None]+Bt*e[:, None]; P = P+out*(burst*(1-e)*(.38+.62*spd))[:, None]+curl(P, t*2.2, 7)*(burst*.52)[:, None]+curl(P*2.6, t*3., 8)*(burst*.13)[:, None]
        ww = np.full(N, 1.)*(w0*(1-e)+w1*e); b_ = float(burst.mean()); a = splat(P, ww, 1.3+1.5*b_); wet = nd.gaussian_filter(a, 7.); a = 1-np.exp(-(1.9+.9*b_)*(a*(1-.35*b_)+.35*b_*wet)); a = a*(1+.18*b_*fbm(a.shape, 70, 40+f//3, 3)); k = float(sm_(t, 0., .07)); a = a*k+src*(1-k); a = np.clip((a-.05)*1.12, 0, 1); cv2.imwrite('%s/ink_%02d.png' % (d, f), (a*255).astype('u1'))
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool: pool.map(one, range(NF), 1)
    print('墨流', NF, '帧', W, H)

# ---------- 山水 ----------
class Paint:
    """浓度 D（墨）、R（红）、C（青绿淡彩）、时间 T（第几秒晕到这里，/5 存进 16 位图）"""
    def __init__(s): s.D = np.zeros((H, W), 'f4'); s.R = np.zeros((H, W), 'f4'); s.C = np.zeros((H, W), 'f4'); s.T = np.full((H, W), 5., 'f4'); s.X, s.Y = np.meshgrid((np.arange(W)+.5)/K-BX, BY-(np.arange(H)+.5)/K)
    def ink(s, a, t, ch='D'):
        A = getattr(s, ch); A[:] = 1-(1-A)*(1-np.clip(a, 0, 1)); m = a > .015; s.T[m] = np.minimum(s.T[m], (t if np.isscalar(t) else t[m]))
    def stroke(s, pts, w, d, t0, t1, dry=.0, ch='D', seed=0, bleed=1.2):
        """一笔：沿曲线从 t0 画到 t1"""
        c = np.array(pts, float); g = ribbon(c, w); x0, y0, x1, y1 = g.bounds; i0, i1, j0, j1 = [int(v) for v in ((x0-.05+BX)*K, (x1+.05+BX)*K, (BY-y1-.05)*K, (BY-y0+.05)*K)]; i0, j0 = max(i0, 0), max(j0, 0); i1, j1 = min(i1, W), min(j1, H)
        if i1-i0 < 3 or j1-j0 < 3: return
        m = np.zeros((j1-j0, i1-i0), 'u1'); [cv2.fillPoly(m, [np.round(np.c_[((np.array(q.exterior.coords)[:, 0]+BX)*K-i0)*16, ((BY-np.array(q.exterior.coords)[:, 1])*K-j0)*16]).astype('i4')], 255, cv2.LINE_AA, 4) for q in polys(g)]; m = nd.gaussian_filter(m.astype('f4')/255, bleed)
        S = (slice(j0, j1), slice(i0, i1)); from scipy.spatial import cKDTree
        _, k = cKDTree(c).query(np.c_[s.X[S].ravel(), s.Y[S].ravel()]); u = (k/len(c)).reshape(m.shape); n = s.n2[S]; a = m*d*(1+.30*s.n1[S])*(1-dry*np.clip(n*1.2+u*1.1-.6, 0, 1)); T = t0+(t1-t0)*u; A = getattr(s, ch); A[S] = 1-(1-A[S])*(1-np.clip(a, 0, 1)); q = a > .02; s.T[S] = np.where(q, np.minimum(s.T[S], T), s.T[S])
def tx(x): return tl.t_of(max(x, .02))                 # 小羊跑到 x 的时刻
def paint(d, font):
    P = Paint(); P.n1 = fbm((H, W), 90, 1, 4); P.n2 = fbm((H, W), 5, 2, 2); X, Y = P.X, P.Y; rng = np.random.default_rng(11); arr = np.interp(X, np.linspace(-BX, BX, 300), [min(max(tx(q)-.62, 1.92+.10*abs(q-.4)), 3.4) for q in np.linspace(-BX, BX, 300)]).astype('f4'); wob = .10*P.n1
    # 远山：一层层淡墨，山脊浓、往下化开；带一点花青
    for k, (y0, amp, dk, sd) in enumerate(((1.62, .62, .30, 3), (1.18, .55, .42, 7), (.80, .42, .55, 12))):
        q = np.random.default_rng(sd); xs = np.linspace(-BX, BX, W); r = np.full(W, y0)
        for c in np.arange(-5, 5.5, 1.15-.12*k): h, w = q.uniform(.35, 1.)*amp, q.uniform(.34, .62); r = np.maximum(r, y0+h*np.exp(-np.abs((xs-c-q.uniform(-.3, .3))/w)**1.7))
        r = r+.030*np.interp(xs, np.linspace(-BX, BX, 70), q.normal(size=70))+.012*np.interp(xs, np.linspace(-BX, BX, 210), q.normal(size=210)); r = nd.gaussian_filter1d(r, 5); dep = r[None, :]-Y; a = np.where(dep > 0, dk*(np.exp(-dep/(.20+.05*k))*.85+.30*np.exp(-dep/.75)), 0)*(1+.28*P.n1); a = nd.gaussian_filter(np.clip(a, 0, 1).astype('f4'), 1.6); P.ink(a, arr+wob+.10*(2-k)+.16*np.clip(dep, 0, 1)); P.ink(a*.55*(k < 2), arr+wob+.2, 'C')
        cr = np.clip(P.n2*.9+.8*P.n1-.6, 0, 1)*np.where((dep > .02) & (dep < .55), np.exp(-dep/.22), 0)*dk; P.ink(nd.gaussian_filter(cr.astype('f4'), .8), arr+wob+.18)      # 皴：山腰上一片片枯墨
    # 地面：几笔枯笔、草
    for i in range(16): x = -4.4+i*.6+rng.uniform(-.2, .2); y = -.66+rng.uniform(-.10, .03); L = rng.uniform(.5, 1.1); u = np.linspace(0, 1, 14); P.stroke(np.c_[x+L*u, y+.03*np.sin(u*3+i)-.015*u], .035*np.sin(np.pi*u)**.5+.004, .55, tx(x)-.55, tx(x)-.35, .9)
    for i in range(80):
        x = rng.uniform(-4.4, 4.45); y = -.68+rng.uniform(-.16, .02)
        for j in range(3): a = rng.uniform(-.5, .5); h = rng.uniform(.08, .24); u = np.linspace(0, 1, 8); P.stroke(np.c_[x+a*h*u**1.6, y+h*u], .014*(1-u)+.002, .8, tx(x)-.5+.03*j, tx(x)-.35, .2)
    # 竹：右边一丛
    for i, (x, h, ln) in enumerate(((3.80, 2.95, .10), (4.16, 2.65, -.12), (3.50, 2.25, .18))):
        t0 = tx(3.0)-.75+.07*i; n = 7
        for k in range(n):
            y0, y1 = -.85+h*k/n, -.85+h*(k+1)/n-.03; f = lambda y: x+ln*(y+.85)**1.5*.35; P.stroke([(f(y), y) for y in np.linspace(y0, y1, 6)], .062*(1-.05*k)+.012*np.array([1, .3, 0, 0, .3, 1]), .80-.05*k, t0+.055*k, t0+.055*(k+1), .5)
            if k > 0:
                for sd in ((-1, 1) if k % 2 else (1, -1))[:1+(k > 2)]:      # 节上横出小枝，枝头几片“个”字叶
                    a0 = rng.uniform(.25, .75); L0 = rng.uniform(.22, .46); ex, ey = f(y1)+sd*L0*np.cos(a0), y1+L0*np.sin(a0); P.stroke([(f(y1), y1), (f(y1)+sd*L0*.5*np.cos(a0), y1+L0*.6*np.sin(a0)), (ex, ey)], .014, .8, t0+.055*k+.08, t0+.055*k+.13)
                    for j in range(4): a = (-.35, -.95, -1.45, -2.1)[j]+rng.normal(0, .12); a = a if sd > 0 else -np.pi-a; L = rng.uniform(.26, .46); u = np.linspace(0, 1, 12); P.stroke(np.c_[ex+L*np.cos(a)*u, ey+L*np.sin(a)*u-.05*u*u], .066*np.sin(np.pi*np.clip(u**.8*.92+.06, 0, 1))**1.2, rng.uniform(.55, 1.), t0+.055*k+.14+.02*j, t0+.055*k+.24+.02*j, .15)
    # 梅：从左上角探下来的老枝，点红花
    def br(pts, w, t0, t1): c = openc(pts, 14); P.stroke(c, w*(1-.72*np.linspace(0, 1, len(c)))*(1+.25*np.interp(np.arange(len(c)), np.arange(0, len(c), 5), rng.normal(size=len(np.arange(0, len(c), 5))))), .92, t0, t1, .55); return c
    Q = lambda *p: [(x+1.35, y) for x, y in p]; B = [br([(-4.7, 2.9)]+Q((-4.7, 2.62), (-3.7, 2.05), (-2.9, 2.15), (-2.1, 1.55), (-1.1, 1.62), (-.2, 1.15)), .17, 1.85, 2.40), br(Q((-2.9, 2.15), (-2.3, 2.55), (-1.5, 2.6)), .08, 2.05, 2.35), br(Q((-2.1, 1.55), (-1.9, 1.10), (-1.35, .98)), .07, 2.15, 2.45), br(Q((-3.7, 2.05), (-3.5, 1.45), (-3.1, 1.1)), .08, 2.0, 2.35), br(Q((-1.1, 1.62), (-.7, 1.95), (-.1, 2.02)), .055, 2.25, 2.5)]
    for c in B:
        for i in np.linspace(6, len(c)-1, 9).astype(int):
            x, y = c[i]+rng.normal(0, .07, 2); s = rng.uniform(.15, .25); t0 = 2.25+.28*i/len(c)+rng.uniform(0, .25)
            for k in range(5): a = 2*np.pi*k/5+rng.uniform(0, 1); u = np.linspace(0, 1, 6); P.stroke(np.c_[x+s*.42*np.cos(a)*(.4+u*.9), y+s*.42*np.sin(a)*(.4+u*.9)], s*.42*np.sin(np.pi*np.clip(.18+.7*u, 0, 1)), rng.uniform(.55, .95), t0+.02*k, t0+.02*k+.05, .15, 'R', bleed=2.2)
            for k in range(6): a = 2*np.pi*k/6; P.stroke([(x, y), (x+.09*np.cos(a), y+.09*np.sin(a))], .008, .85, t0+.12, t0+.16)
    # 太阳、归鸟、小船、亭子
    r = np.hypot(X-2.18, Y-2.02); P.ink(np.clip((.36-r)/.02, 0, 1)*.82*(1+.18*P.n1), 2.2+.5*np.clip(r, 0, 1), 'R')
    for i in range(7): x, y = 1.35+.27*i, 1.40+.12*abs(i-2.4)+rng.uniform(-.04, .04); s = .085-.004*i; u = np.linspace(-1, 1, 12); P.stroke(np.c_[x+s*u, y+s*(.55*np.abs(np.sin(u*1.9))-.25*u*u)], .015*(1-np.abs(u))**.5+.003, .9, 2.35+.05*i, 2.42+.05*i)
    pv = af.translate(af.scale(pavilion(), .26, .26, origin=(0, 0)), 2.70, .56); m = nd.gaussian_filter(raster(pv), 1.3); P.ink(m*.85*(1+.2*P.n2), 2.30+.35*np.clip(Y-.55, 0, 1))
    # 水面：横着的水纹、一只小船、荷叶和一朵红荷
    for i in range(46): y = -.98-1.75*rng.random()**1.15; x = rng.uniform(-3.4, 4.3); L = rng.uniform(.25, .95)*(1+.35*(-.9-y)); u = np.linspace(0, 1, 16); P.stroke(np.c_[x+L*u, y+.012*np.sin(u*9+i)], .016*np.sin(np.pi*u)**.6*(1+.5*(-.9-y))+.002, rng.uniform(.25, .55), max(tx(x)-.5, 1.95)+.05*rng.random(), max(tx(x)-.3, 2.1)+.1, .75)
    bx, by = -.95, -1.16; u = np.linspace(0, 1, 24); P.stroke(np.c_[bx-.42+.84*u, by-.13*np.sin(np.pi*u)+.05*(2*u-1)**2], .055*np.sin(np.pi*np.clip(u*.94+.03, 0, 1))**.5+.006, .92, 2.05, 2.2, .1); c = openc([(bx-.16, by-.02), (bx-.10, by+.17), (bx+.04, by+.20), (bx+.17, by+.13), (bx+.20, by-.02)], 10); P.stroke(c, .03, .75, 2.12, 2.24, .2); P.stroke([(bx+.30, by-.03), (bx+.31, by+.12), (bx+.32, by+.20)], np.array([.075, .06, .035]), .85, 2.15, 2.25); P.stroke([(bx+.24, by+.21), (bx+.32, by+.25), (bx+.40, by+.20)], np.array([.01, .045, .01]), .9, 2.2, 2.26); P.stroke([(bx+.24, by+.05), (bx+.52, by+.34), (bx+.80, by+.50)], .009, .8, 2.2, 2.3)
    for i, (x, y, s) in enumerate(((3.35, -1.42, .52), (2.62, -1.70, .44), (4.10, -1.74, .50), (1.95, -1.28, .30), (3.05, -2.10, .46), (-2.35, -1.62, .46), (-3.05, -1.30, .36), (-1.70, -1.98, .40), (.35, -2.05, .36))):
        a = np.arctan2((Y-y)/.42, X-x); r_ = np.hypot(X-x, (Y-y)/.42)/s; e = 1+.07*np.sin(5*a+i)+.05*np.sin(3*a+2*i); t0 = max(tx(max(x-1., 0))-.35, 2.0)+.05*i % .3; vein = .30*np.clip(1-np.abs(np.sin(a*5.5+i))/.10, 0, 1)*np.clip(r_*3, 0, 1); m = nd.gaussian_filter((np.clip((e-r_)/.05, 0, 1)*(.42+.42*r_**1.5-vein)*(1+.26*P.n1)).astype('f4'), 1.2); P.ink(np.clip(m, 0, 1), t0+.22*np.clip(r_, 0, 1.2)); P.ink(np.clip(m*.6, 0, 1), t0+.22*np.clip(r_, 0, 1.2), 'C')
    for x, y, h, t0 in ((3.02, -1.62, .62, 2.45), (-2.72, -1.72, .55, 2.15)):
        P.stroke([(x, y), (x+.03, y+h*.6), (x-.01, y+h)], .022, .8, t0, t0+.12, .3); u = np.linspace(0, 1, 14)
        for k in range(7): a = np.pi/2+(k-3)*.36; L = .30-.02*abs(k-3); P.stroke(np.c_[x-.01+L*np.cos(a)*u, y+h-.03+L*np.sin(a)*u+.03*u*u], .115*np.sin(np.pi*np.clip(u*.9+.05, 0, 1))**.9, .50+.12*(k % 2), t0+.12+.02*k, t0+.22+.02*k, .1, 'R', bleed=1.8)
    # 蹄印溅开的墨花
    for tt in (2.0, 2.5, 3., 3.5):
        x0 = tl.x_of(tt)+.24
        for k in range(34): a = rng.uniform(0, 6.28); r_ = rng.gamma(2., .09); x, y = x0+r_*np.cos(a)*1.3, -.63+r_*np.sin(a)*.6; s = rng.uniform(.006, .026)*(1.3-min(r_, 1)); P.ink(np.clip((s-np.hypot(X-x, Y-y))/.006, 0, 1)*.85, tt+.10*r_) if k < 16 else P.stroke([(x, y), (x+.02*np.cos(a), y+.01)], s, .8, tt+.1*r_, tt+.1*r_+.02)
    sl = seal_mask(font); cv2.imwrite(d+'/ink_seal.png', (sl*255).astype('u1')); T = nd.gaussian_filter(P.T, .8)
    cv2.imwrite(d+'/ink_paint.png', (np.clip(np.dstack([P.C, P.R, P.D]), 0, 1)*255).astype('u1')); cv2.imwrite(d+'/ink_time.png', (np.clip(T/5, 0, 1)*65535).astype('u2')); print('山水', W, H)
if __name__ == '__main__':
    d, font, w = sys.argv[1], sys.argv[2], sys.argv[3]; {'flow': flow, 'paint': paint}[w](d, font)
