# 最后一镜：雪夜，白墙上一个亮着灯的月洞门。拖着箱子的人走进去，孩子跑出来。单位是米，圆门半径 2.2 米。
from lib import *
import people as pp
R = random.Random
G = -1.98                      # 雪地的高度（圆心是 0）
RG = 2.2

def path(f):
    """赶路的人第 f 帧在哪：(第几步, 步幅还剩多少, 蹲下多少, 抱多少, 还拉着箱子多少)"""
    tau = f / 12 if f < 84 else 7 + 1.0 * (1 - (1 - min(1, (f - 84) / 22)) ** 2)
    return tau, 1 - ease(f, 86, 106), ease(f, 101, 116), ease(f, 103, 117), 1 - ease(f, 95, 102)
L = .56; PHI = .255; E_ = np.array([.20, .86]); DIR = np.array([-math.sin(PHI), math.cos(PHI)]); S_ = E_ - DIR * 8 * L      # 走 8 步，停在圆门里
def at(f, side=0.0, back=0.0):
    """第 f 帧的位置，side 往右偏多少、back 往后退多少。"""
    d = path(max(f, 0))[0] * L + min(f, 0) / 12 * L - back; return S_ + DIR * d + np.array([math.cos(PHI), math.sin(PHI)]) * side
def kid(f):
    """孩子：第 f 帧的 (x, y)、步子、跑的幅度、抱、转向"""
    t = min(1, max(0, (f - 44) / 66)); e = t if t < .82 else .82 + .18 * (1 - (1 - (t - .82) / .18) ** 2); q = np.array([.05, 7.15]) * (1 - e) + np.array([-.235, 1.17]) * e; return q, (f - 44) / 5.6 if f > 44 else 0, ease(f, 42, 49) * (1 - ease(f, 103, 113)), ease(f, 104, 115), .62 * ease(f, 88, 112)

def bark(): return bpy.data.materials.get('bark') or mat('bark', lambda n: n.bsdf(base=n.mix((.030, .022, .020), (.075, .058, .050), n.noise(None, 30, 5)), rough=.9, normal=n.bump(n.noise(n.map(n.co(), scale=(1, 1, .3)), 40, 4), .8, .01)))
def m_snow(): return bpy.data.materials.get('snow') or mat('snow', lambda n: n.bsdf(base=(.84, .88, .94), rough=.7, sheen=.2, spec=.35, normal=n.bump(n.noise(None, 11, 8, .68) * .6 + n.noise(None, 90, 3) * .15, .55, .03)))

def tree(root, d0, L0, r0, seed, depth=5, flower=0, spread=.62, up=.10, snow=.55):
    """枝条一层层分叉，枝上压雪；flower 是每段小枝上开几朵红梅。"""
    g = np.random.default_rng(seed); br, sn, fl = [], [], []
    def go(p, d, l, r, k):
        n = 7; P = [p]; 
        for i in range(n - 1): d = pp.unit(d + g.normal(0, .13, 3) + np.array([0, 0, up * (.3 if k == depth else 1)])); P.append(P[-1] + d * l / (n - 1))
        P = np.array(P); rr = np.linspace(r, r * .66, n); br.append((P, rr)); hz = math.hypot(d[0], d[1])
        if hz > .35 and r > .004 and g.random() < .9: sn.append((P + np.array([0, 0, 1]) * (rr[:, None] * .75 + .006), rr * .9 + .010 * snow))
        if k <= 1:
            for _ in range(flower): q = g.random(); i = min(n - 2, int(q * (n - 1))); fl.append(P[i] + (P[i + 1] - P[i]) * (q * (n - 1) - i) + g.normal(0, .012, 3))
        if k == 0: return
        for j in range(2 if g.random() < .6 else 3):
            a = pp.unit(d + g.normal(0, spread, 3)); go(P[-1] if j else P[int(n * .6)], a, l * g.uniform(.62, .84), r * .64, k - 1)
    go(np.array(root, float), pp.unit(np.array(d0, float)), L0, r0, depth); return br, sn, fl
def merge(name, items, m, seg=7):
    V, F, k = [], [], 0
    for P, r in items: v, f, uv = pp.tubeVF(P, r, seg, cap=False); V.append(v); F.append(f + k); k += len(v)
    return mesh(name, np.concatenate(V), np.concatenate(F), m)

def ground(f, foot, wheel, kidf=()):
    """雪地：起伏、墙根的雪堆、踩出来的脚印、箱子轮子的两道印子。"""
    xs = np.linspace(-1.9, 1.9, 380); ys = np.linspace(-4.6, 2.6, 640); X, Y = np.meshgrid(xs, ys); Z = np.zeros_like(X)
    for (x, y, s) in foot:
        m = (abs(X - x) < .30) & (abs(Y - y) < .40); dx, dy = X[m] - x, Y[m] - y; u = np.hypot((dx * math.cos(PHI) + dy * math.sin(PHI)) / (.066 * s), (-dx * math.sin(PHI) + dy * math.cos(PHI)) / (.170 * s)); Z[m] += -.050 * s * (1 - np.clip((u - .72) / .42, 0, 1) ** 1.0) + .014 * s * np.exp(-((u - 1.35) / .30) ** 2)
    if wheel:
        wy = np.array([w[1] for w in wheel]); wxs = np.array([w[0] for w in wheel]); xc = np.interp(ys, wy, wxs)[:, None]; on = ((ys > wy[0]) & (ys < wy[-1]))[:, None]
        for s in (-1, 1): q = np.abs(X - xc - s * .15); Z += on * (-.022 * (1 - np.clip((q - .012) / .020, 0, 1)) + .006 * np.exp(-((q - .040) / .014) ** 2))
    return X, Y, Z

def stage(N):
    """不动的布景。"""
    cam('front', r=RG, lens=50, z0=0); rng = R(5); g = np.random.default_rng(3); sm = m_snow()
    # ---- 白墙和圆门
    def wall(n):
        x, y, z = n.sep(n.co()); a = n.noise(None, .55, 6, .62); b = n.noise(n.map(n.co(), scale=(1.5, 1, .8)), 1.3, 7, .70); f = n.noise(None, 16, 6, .7); c = n.mix((.70, .70, .685), (.52, .53, .53), a.step(.40, .72)); c = n.mix(c, (.36, .37, .37), (b * .62 + (z * -.12)).step(.40, .75) * .55); c = n.mix(c, (.27, .28, .28), (z + 1.98 - n.noise(None, 2.2, 6, .62) * 1.3).step(.35, -.45) * .5)
        return n.bsdf(base=c, rough=.92, normal=n.bump(f * .6 + a, .30, .03))
    wm = mat('wallm', wall); th = np.linspace(0, 2 * np.pi, 257)[:-1]; k = 1 / np.maximum(np.abs(np.cos(th)) / 9, np.where(np.sin(th) > 0, np.sin(th) / 3.10, -np.sin(th) / 6)); rr = np.linspace(0, 1, 14)[:, None] ** 1.6; Q = RG * 1.10 + (k - RG * 1.10)[None] * rr; V = np.stack([Q * np.cos(th), 0 * Q, Q * np.sin(th)], -1).reshape(-1, 3); i = np.arange(14 * 256).reshape(14, 256); j = np.roll(i, -1, 1); mesh('wall', V, np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4), wm)
    stone = mat('stone', lambda n: n.bsdf(base=n.mix((.115, .120, .125), (.20, .205, .21), n.noise(None, 7, 6, .65)), rough=.75, normal=n.bump(n.noise(None, 30, 5, .65), .5, .008)))
    def lring(prof, m, nm='rg'): o = lathe(nm, prof, m, 360); o.rotation_euler = (math.pi / 2, 0, 0); return o
    lring([(RG, -.42), (RG, .035), (RG + .015, .05), (RG + .160, .05), (RG + .175, .035), (RG + .175, -.02)], stone); inst(bpy.data.objects['wall'], (0, .42, 0))
    for k_ in range(28): a = k_ * 2 * math.pi / 28 + .1; o = box('jt', (.165, .006, .010), mat('jt', base=(.05, .05, .052), rough=.9) if k_ == 0 else bpy.data.materials['jt'], loc=((RG + .088) * math.cos(a), -.0505, (RG + .088) * math.sin(a)), rot=(0, -a, 0))
    # ---- 墙头：青瓦压着厚雪
    til = mat('til', lambda n: n.bsdf(base=n.mix((.045, .050, .056), (.10, .108, .115), n.noise(None, 9, 5)), rough=.7)); box('band', (18, .20, .07), stone, .01, loc=(0, -.06, 3.0500000000000003)); cap = lathe('cap', smoothprof([(0, .012), (.030, .012), (.044, .020), (.058, .020), (.060, 0), (.060, -.4)], 3), til, 26, loc=(0, 0, 50)); 
    for k_ in range(-40, 41): o = inst(cap, (k_ * .172, -.21, 3.165), (math.pi / 2, 0, 0))
    for k_ in range(-40, 40):
        t = np.linspace(-1, 1, 11); V = [((k_ + .5) * .172 + q * .046, -.20, 3.1350000000000002 - .030 * (1 - q * q)) for q in t] + [((k_ + .5) * .172 + q * .042, -.215, 3.105 - .055 * (1 - abs(q) ** 1.4)) for q in t]; mesh('drip', V, [(a, a + 1, a + 12, a + 11) for a in range(10)], til)
    xs = np.linspace(-9, 9, 900); a = np.linspace(-.25, math.pi, 22); X, A = np.meshgrid(xs, a, indexing='ij'); h = .15 + .030 * np.sin(X * 2.1) + .022 * np.sin(X * 5.3 + 1) + .012 * np.sin(X * 13); sc = .024 * np.abs(np.sin(X * math.pi / .172)); V = np.stack([X, .02 - (.255 + .018 * np.sin(X * 7 + 1)) * np.cos(A), 3.1950000000000003 + sc * np.cos(A) ** 2 + h * np.sin(A) + .02 * np.sin(X * 9 + A * 3)], -1).reshape(-1, 3); i = np.arange(900 * 22).reshape(900, 22); mesh('cs', V, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), sm)
    # ---- 院外雪地（近处细网格每帧重做，这里铺远处的）
    def fld(x, y): 
        d = np.abs(y - .2); mound = .20 * np.exp(-(d / .42) ** 2) * np.clip((np.abs(x) - 1.05) / .7, 0, 1); return .030 * np.sin(x * 1.3 + 1) * np.sin(y * .9) + .018 * np.sin(x * 3.1 + y * 2.0) + mound
    stage.fld = fld; v, f_, uv = grid(420, 420, -9, 9, -6, 12); x, y = v[:, 0], v[:, 1]; inn = (np.abs(x) < 1.84) & (y > -4.55) & (y < 2.53); z = fld(x, y); z -= .5 * inn; z -= .055 * np.exp(-(np.abs(x) / .62) ** 6) * np.clip((y - 2.0) / 1.0, 0, 1) * 0; v[:, 2] = G + z; mesh('land', v, f_, sm)
    # ---- 院子：正屋
    Y = 8.0; red = mat('rw', lambda n: n.bsdf(base=n.mix((.20, .022, .014), (.10, .012, .009), n.noise(n.map(n.co(), scale=(4, 4, .5)), 6, 5)), rough=.45, coat=.25)); dkw = mat('dw', base=(.055, .024, .015), rough=.55); gd = mat('gdw', base=(.90, .58, .20), metal=.8, rough=.35); base = phmat('stp', 'grey_stone_path', scale=.5, val=.6)
    paper = mat('paper', lambda n: n.emit(n.mix((1.0, .50, .17), (1.0, .66, .30), n.noise(None, 1.6, 4)), n.noise(None, 1.1, 3, .5) * 1.0 + .62)); box('plat', (12, 3.4, .34), base, .02, loc=(0, Y + 1.0, G + .17)); 
    for k_ in range(2): box('stp', (3.0, .36, .17 - .0), base, .012, loc=(0, Y - .86 - k_ * .34, G + .17 - k_ * .115))
    v, f_, uv = grid(120, 14, -6, 6, -.36, .36); r_ = np.random.default_rng(8).normal(0, .006, len(v)); 
    for (y0, z0, dd) in ((Y - .52, .345, .30),): v2 = v.copy(); v2[:, 1] = v2[:, 1] / .36 * dd + y0; v2[:, 2] = G + z0 + .05 + r_ - .05 * (np.abs(v2[:, 0]) < .95) * 1.0; mesh('ps', v2, f_, sm)
    col = [-5.2, -3.15, -1.08, 1.08, 3.15, 5.2]; Z0 = G + .34
    for x in col: lathe('col', [(.115, 0), (.115, 2.75)], red, 40, loc=(x, Y, Z0)); lathe('cb', smoothprof([(.115, .16), (.17, .13), (.18, .06), (.165, 0)], 5), base, 40, loc=(x, Y, Z0))
    box('lt', (11, .20, .26), red, .01, loc=(0, Y, Z0 + 2.66)); box('lt2', (11, .05, .035), gd, loc=(0, Y - .11, Z0 + 2.56)); box('lt3', (11, .05, .03), gd, loc=(0, Y - .11, Z0 + 2.76))
    bars = []
    def lat(cx, w, z0, z1, y, nx, nz):
        mesh('pp', [(cx - w / 2, y + .035, z0), (cx + w / 2, y + .035, z0), (cx + w / 2, y + .035, z1), (cx - w / 2, y + .035, z1)], [(0, 1, 2, 3)], paper, smooth=False)
        for q in range(nx + 1): bars.append(((cx - w / 2 + w * q / nx, y, (z0 + z1) / 2), (.024 if q % nx else .055, .045, z1 - z0)))
        for q in range(nz + 1): bars.append(((cx, y, z0 + (z1 - z0) * q / nz), (w, .045, .024 if q % nz else .055)))
    for b in (-2.115, 2.115, -4.17, 4.17):
        box('sill', (1.85, .12, .82), red, .01, loc=(b, Y, Z0 + .41)); 
        for q in (-1, 0, 1): box('pn', (.46, .02, .50), dkw, .01, loc=(b + q * .61, Y - .065, Z0 + .42)); box('pg', (.36, .012, .40), red, .01, loc=(b + q * .61, Y - .075, Z0 + .42))
        for q in (-1, 1): lat(b + q * .46, .90, Z0 + .86, Z0 + 2.46, Y, 5, 8)
    # 开着的两扇门、门里的光
    for s in (-1, 1): lat(s * .86, .34, Z0 + .8, Z0 + 2.46, Y + .02, 2, 8); box('dl', (.36, .06, .72), red, .01, loc=(s * .86, Y + .02, Z0 + .40))
    V, F = [], []; 
    for (c, sz) in bars: k0 = len(V); V += [(c[0] + a * sz[0] / 2, c[1] + b * sz[1] / 2, c[2] + d * sz[2] / 2) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]; F += [tuple(k0 + q for q in t) for t in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    mesh('bars', V, F, dkw, smooth=False)
    def room(n): x, y, z = n.sep(n.co()); return n.emit(n.mix((1.0, .60, .24), (1.0, .80, .46), n.math('EXPONENT', -(((x / .7) ** 2) + ((z - (Z0 + 1.75)) / .7) ** 2))), n.math('EXPONENT', -(((x / 1.3) ** 2) + ((z - (Z0 + 1.7)) / 1.5) ** 2)) * 1.7 + .42)
    mesh('room', [(-3, Y + 3.0, Z0), (3, Y + 3.0, Z0), (3, Y + 3.0, Z0 + 2.8), (-3, Y + 3.0, Z0 + 2.8)], [(0, 1, 2, 3)], mat('room', room), smooth=False); box('fl', (6, 3, .02), mat('ifl', base=(.30, .13, .06), rough=.3), loc=(0, Y + 1.5, Z0 + .0))
    # 屋里：一桌刚摆好的饭、墙上一张斗方“福”、一盏灯
    tb = mat('tb', base=(.46, .018, .014), rough=.7, emit=(.46, .018, .014), emits=.12); lathe('tb', smoothprof([(0, .76), (.30, .76), (.58, .76), (.66, .755), (.68, .70), (.70, .42), (.72, .34)], 5), tb, 80, loc=(.04, Y + 1.7, Z0), fn=lambda Rr, T, Z: (Rr * (1 + np.where(Z < .70, .035 * np.cos(T * 14), 0)), T, Z))
    dm = mat('ds', base=(.86, .86, .83), rough=.2, emit=(.9, .8, .6), emits=.15); fd = [mat('fd%d' % i, base=c, rough=.4, emit=c, emits=.25) for i, c in enumerate(((.62, .10, .03), (.16, .34, .05), (.80, .46, .06), (.70, .30, .12), (.85, .74, .50), (.55, .05, .03)))]
    for k_ in range(6): c_ = (.04 + .42 * math.cos(k_ * 1.05 + .3), Y + 1.7 + .42 * math.sin(k_ * 1.05 + .3), Z0); lathe('ds', smoothprof([(0, .775), (.07, .775), (.125, .815), (.115, .775)], 3), dm, 28, loc=c_); ball('fd', .085, fd[k_], 20, loc=(c_[0], c_[1], Z0 + .80), scale=(1, 1, .55))
    lathe('pot', smoothprof([(0, .76), (.16, .77), (.205, .84), (.20, .92), (.215, .93), (.19, .93), (.17, .90), (0, .90)], 5), mat('pot', base=(.80, .50, .20), metal=1, rough=.3), 40, loc=(.04, Y + 1.7, Z0))
    h = .43; fz = Z0 + 1.66; mesh('fu', [(.02, Y + 2.96, fz - h), (.02 + h, Y + 2.96, fz), (.02, Y + 2.96, fz + h), (.02 - h, Y + 2.96, fz)], [(0, 1, 2, 3)], mat('fu', lambda n: n.emit(n.img(f'{TEX}/fu.png', n.co('UV')), .95)), uv=[(.5, 0), (1, .5), (.5, 1), (0, .5)], smooth=False)
    ball('lamp', .15, mat('lampm', base=(0, 0, 0), emit=(1, .70, .34), emits=2.6), 32, loc=(.02, Y + 1.7, Z0 + 2.36), scale=(1, 1, .82))
    # 春联、横批、灯笼
    rp = mat('rp', lambda n: n.bsdf(base=(.62, .022, .014), rough=.7, emit=(.62, .022, .014), emits=.10)); 
    for s in (-1, 1): 
        box('dui', (.17, .012, 1.35), rp, loc=(s * 1.08, Y - .122, Z0 + 1.45))
        nm = 'dui_r' if s > 0 else 'dui_l'; x0, x1, z0, z1, y0 = s * 1.08 - .085, s * 1.08 + .085, Z0 + .775, Z0 + 2.125, Y - .1295
        mesh(nm, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(0, 1, 2, 3)], mat(nm, lambda n, nm=nm: (lambda c: n.bsdf(base=c, rough=.7, emit=c, emits=.14))(n.img(f'{TEX}/{nm}.png', n.co('UV')))), uv=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    def lant(x, y, z, r, e=1.9):
        n_ = 16; a = np.linspace(.15, math.pi - .15, 30); th = np.linspace(0, 2 * math.pi, n_ * 6, endpoint=False); A, T = np.meshgrid(a, th, indexing='ij'); u = np.abs(((T * n_ / (2 * math.pi)) % 1) - .5) * 2; q = r * (1 - .035 * (1 - u ** 2)); V = np.stack([q * np.sin(A) * np.cos(T), q * np.sin(A) * np.sin(T), q * .86 * np.cos(A)], -1).reshape(-1, 3); i = np.arange(A.size).reshape(A.shape); j = np.roll(i, -1, 1)
        m = bpy.data.materials.get('lan') or mat('lan', lambda n: n.bsdf(base=(.45, .012, .010), rough=.5, emit=n.mix((.85, .030, .012), (1.0, .36, .08), (1 - n.facing(.45)) ** 1.5), emits=((1 - n.facing(.45)) ** 1.4 * 1.5 + .25) * e)); o = mesh('lan', V, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), m, loc=(x, y, z)); 
        for s in (-1, 1): lathe('lc', [(0, s * .90 * r), (.32 * r, s * .90 * r), (.32 * r, s * .80 * r)], gd, 24, loc=(x, y, z))
        tube('ls', [(x, y, z + .88 * r), (x, y, z + .88 * r + .5)], .008, dkw, 6); tube('lt', [(x, y, z - .88 * r), (x, y, z - .88 * r - .28)], .018, rp, 6); ball('lsn', r * .36, sm, 20, loc=(x, y, z + .90 * r), scale=(1, 1, .32)); point((x, y - r * 1.4, z - .1), 9, (1, .36, .12), r * .7)
    lant(-1.62, Y - .62, Z0 + 2.02, .27); lant(1.62, Y - .62, Z0 + 2.02, .27)
    # 屋檐和屋顶上的雪
    xs = np.linspace(-6.4, 6.4, 520); t = np.linspace(0, 1, 40); X, T = np.meshgrid(xs, t, indexing='ij'); lift = .035 * np.abs(X / 6.4) ** 3 * 6; zr = Z0 + 2.62 + lift + 2.35 * T ** 1.22 + (.085 + .035 * np.sin(X * 1.7) + .02 * np.sin(X * 4.1 + T * 5)) * np.clip(T / .06, 0, 1) ** .5 + .020 * np.cos(X * 2 * math.pi / .24) * (.35 + .65 * np.exp(-T * 4)); V = np.stack([X, Y - 1.05 + 3.6 * T, zr], -1).reshape(-1, 3); i = np.arange(X.size).reshape(X.shape); mesh('rsn', V, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), sm)
    box('eav', (12.8, 1.1, .05), dkw, loc=(0, Y - .52, Z0 + 2.76), rot=(.30, 0, 0)); 
    for k_ in range(-26, 27): o = inst(cap, (k_ * .24, Y - 1.06, Z0 + 2.60 + .035 * abs(k_ * .24 / 6.4) ** 3 * 6), (math.pi / 2, 0, 0), 1.05); box('rf', (.07, .9, .07), red, loc=(k_ * .24, Y - .55, Z0 + 2.70), rot=(.30, 0, 0))
    ice = mat('ice', lambda n: n.bsdf(base=(.75, .85, .95), rough=.08, spec=.8, coat=1, alpha=.65)); 
    for k_ in range(46): x = rng.uniform(-5, 5); lathe('ic', [(0, -rng.uniform(.08, .30)), (.008, -.06), (.014, 0)], ice, 8, loc=(x, Y - 1.06, Z0 + 2.56))
    # 院墙和屋后的树影
    box('sw', (.3, 8, 3.2), wm, loc=(-6.6, 4.2, G + 1.6)); box('sw', (.3, 8, 3.2), wm, loc=(6.6, 4.2, G + 1.6)); bk = bark()
    for (x, y, s, sd) in ((-4.6, 12.5, 1.5, 21), (4.4, 13.0, 1.6, 22), (1.2, 14, 1.4, 23)): b, sn, _ = tree((x, y, G + 1.0), (0, 0, 1), 1.5 * s, .10 * s, sd, 6, 0, .55, .12); merge('bt', b, bk, 5); merge('bts', sn, sm, 5)
    # 院里：左边一树红梅，右边石桌和小雪人
    b, sn, fl = tree((-1.95, 4.3, G), (.18, -.05, 1), .85, .070, 4, 6, 3, .66, .05); merge('mt', b, bk, 7); merge('mts', sn, sm, 6); fm = mat('mei', lambda n: n.bsdf(base=(.72, .030, .045), rough=.6, sss=.2, ssss=.01, emit=(.72, .03, .04), emits=.05)); fb = ball('fb', .021, fm, 8, loc=(0, 0, 60))
    for q in fl:
        if q[2] > G + .8: inst(fb, q, (rng.uniform(0, 3), rng.uniform(0, 3), 0), rng.uniform(.7, 1.35))
    sx, sy = 1.72, 4.9; ball('sb1', .30, sm, 48, loc=(sx, sy, G + .24), scale=(1, 1, .92)); ball('sb2', .20, sm, 40, loc=(sx, sy, G + .66)); ct = mat('car', base=(.85, .28, .03), rough=.6); lathe('nose', [(0, .11), (.018, 0)], ct, 12, loc=(sx - .02, sy - .19, G + .67), rot=(math.pi / 2, 0, 0)); ck = mat('coal', base=(.01, .01, .01), rough=.5)
    for s in (-1, 1): ball('eye', .017, ck, 10, loc=(sx + s * .065, sy - .183, G + .73))
    ring('ssc', .150, .036, bpy.data.materials.get('ssc') or mat('ssc', base=(.62, .03, .03), rough=.9, sheen=.5), 60, 12, loc=(sx, sy, G + .50)); 
    for s in (-1, 1): tube('stk', [(sx + s * .16, sy, G + .62), (sx + s * .34, sy - .02, G + .74), (sx + s * .44, sy - .03, G + .86)], .009, bk, 6)
    lathe('hat', smoothprof([(0, .16), (.13, .15), (.15, .02), (.15, 0)], 4), mat('bkt', base=(.60, .09, .05), rough=.45), 40, loc=(sx, sy, G + .82), rot=(.12, .10, 0))
    # ---- 墙外：左上角伸进来一枝压雪的梅
    b, sn, fl = tree((-7.45, -1.25, .60), (1, .02, .30), 2.1, .052, 12, 5, 3, .50, .03); merge('ft', b, bk, 8); merge('fts', sn, sm, 7)
    for q in fl: inst(fb, q, (rng.uniform(0, 3), rng.uniform(0, 3), 0), rng.uniform(.7, 1.3))
    # ---- 灯光：月光从左上方来，屋里的暖光穿过圆门落在雪地上
    world(color=(.020, .034, .075), strength=1.0); sun((.52, .60, -.55), .42, .012, (.46, .62, 1.0))
    area((0, 5.6, 1.45), 420, 1.0, (1.0, .52, .20), (0, -2.2, G - .3), spread=2.4, name='warm'); area((0, Y - .15, Z0 + 1.5), 170, 1.9, (1.0, .56, .23), (0, 0, G + .5), size_y=2.2, name='door'); area((0, 5.0, 1.2), 55, 1.8, (1.0, .66, .36), (0, 8, G + 1.2), name='front'); area((-2.2, -3.4, .8), 16, 1.6, (1.0, .80, .66), (0, .8, G + .7), name='fill'); area((-3.2, 6.6, .6), 60, 1.6, (1.0, .50, .18), (-1.5, 3, G)); area((3.2, 6.6, .6), 60, 1.6, (1.0, .50, .18), (1.5, 3, G))

def actors(N):
    sm = m_snow(); T = pp.Traveller(1); C = pp.Case(1); K = pp.Child(1); E1 = pp.Elder(1, 1.52, (.20, .035, .09), (.20, .195, .19), (.55, .50, .42)); E2 = pp.Elder(1, 1.64, (.05, .07, .10), (.13, .125, .12), None, False, (.30, .06, .05)); E1.e.location = (-.50, 7.25, G + .345); E2.e.location = (.50, 7.42, G + .345); E2.pose(0, .03); near = [None]
    Rz = lambda a: Matrix.Rotation(a, 4, 'Z'); foot = []
    for k in range(-3, 9):                                                         # 每只脚踩下去的地方和时刻
        q = S_ + DIR * ((k + .30) * L + .02) + np.array([math.cos(PHI), math.sin(PHI)]) * (.095 if k % 2 else -.095); foot.append((next((f for f in range(0, 130) if path(f)[0] >= k - .02), 999), *q))
    def upd(f):
        tau, amp, cr, hg, pull = path(f); q = at(f); T.e.matrix_world = Matrix.Translation((q[0], q[1], G - .012)) @ Rz(PHI + .46 * ease(f, 84, 106)) @ Matrix.Translation((0, -tau * L, 0)); T.pose(tau, L, cr, hg, pull, amp, f)
        cs = lambda t: at(t, .30, .90 - .10 * (1 - path(max(t, 0))[4])); c = cs(f); C.place(c[0], c[1], -.625 * pull, G - .012); C.e.rotation_euler = (-.625 * pull, 0, PHI)
        kp, kt, run, kh, rz = kid(f); K.e.location = (kp[0], kp[1], G + (.345 if kp[1] > 7.0 else max(0, .345 * (kp[1] - 6.55) / .45) if kp[1] > 6.55 else 0)); K.e.rotation_euler = (0, 0, rz); K.pose(kt, .5, run, kh, f); E1.pose(ease(f, 22, 36) * (1 - ease(f, 120, 134)), .05, f * .42)
        X, Y, Z = ground(f, [(a, b, 1.0) for t, a, b in foot if t <= f - 1], [cs(t) for t in range(-60, f + 1)]); g = stage.fld(X, Y); V = np.stack([X, Y, G + g + Z], -1).reshape(-1, 3); i = np.arange(X.size).reshape(X.shape); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        if near[0]: m = near[0].data; bpy.data.objects.remove(near[0]); bpy.data.meshes.remove(m)
        near[0] = mesh('near', V, F, sm)
    return upd

def border(x0, y0, x1, y1):
    """只渲这一块（1080p 像素），其余的像素从整幅背景里来。"""
    r = bpy.context.scene.render; r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H

@shot(spp=32, scale=1, n=1)
def gatebg(N):
    """整幅背景，一帧就够（人走开了的空镜）。"""
    stage(N); u = actors(144); u(143)

@shot(spp=24, scale=1)
def gate(N):
    """只渲有人的那一块，合成时贴回背景里。"""
    stage(N); u = actors(N); border(*GATE_BOX); return u
GATE_BOX = (800, 440, 1580, 1080)
