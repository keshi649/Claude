# 第三段（17~21 秒）：每个 6 帧的吃食和小物件，最后是一整桌菜
from lib import *
from sc_a import silk, disc_uv, chops
from sc_b import sweep
R = random.Random
def water(n, tint=(.95, .98, 1), rough=0, normal=None):
    k = dict(base=tint, rough=rough, ior=1.33, trans=1, spec=.6)
    if normal is not None: k['normal'] = normal
    return n.mixs(n.bsdf(**k), n.transparent(tuple(.94 * x for x in tint)), n.raypath('Is Shadow Ray'))

# ---------------------------------------------------------------- 食物的零件，圆桌上还要再用
def m_dough(name='dough', c=(.90, .84, .73)): return bpy.data.materials.get(name) or mat(name, lambda n: n.bsdf(base=n.mix(c, tuple(x * .93 for x in c), n.noise(None, 5, 4)), rough=.46, sss=.4, sssr=(1, .72, .5), ssss=.05, spec=.4, normal=n.bump(n.noise(None, 28, 4, .6), .10, .01)))
def bun(name='bun', K=20):
    r = np.linspace(0, 1, 70); z = np.where(r < 1, np.sqrt(np.maximum(0, 1 - r ** 2.6)), 0) * .60; z = z + .035 * np.exp(-((r - .10) / .05) ** 2) - .05 * np.exp(-(r / .045) ** 2)
    pr = np.stack([r, z], -1).tolist() + [(.96, -.08), (.7, -.12), (0, -.12)]
    def fn(Rr, T, Z):
        q = np.clip(Rr, 0, 1); a = T * K + 5.5 * (1 - q) ** 1.3; f = np.exp(-((q - .26) / .26) ** 2) * np.clip(q / .05, 0, 1); w = np.abs(np.sin(a / 2)); return Rr * (1 + .02 * np.sin(T * 3 + 1)), T, Z - .085 * f * (1 - w) ** 1.6 * (Z > 0) + .012 * f
    return lathe(name, pr, m_dough(), 260, fn=fn)
def steamer_ring(name, h=.24, m=None):
    bam = m or bpy.data.materials.get('stm') or phmat('stm', 'bamboo_veneer', scale=1.1, val=.92, tint=(1, .84, .58), rough=.45)
    a = lathe(name, [(.905, .0), (.905, h), (.915, h + .012), (.945, h + .012), (.95, h), (.95, h - .02), (.955, h), (.985, h), (1.0, h - .012), (1.0, .02), (.99, 0)], bam, 256); return a
def dumpling(name='dump'):
    # 半月形：横截面从肚子到捏合的花边
    u = np.linspace(-1, 1, 46); v = np.linspace(0, 1, 26); U, V = np.meshgrid(u, v); bend = .32 * U ** 2; L = .19; belly = np.sqrt(np.clip(1 - np.abs(U) ** 2.4, 0, 1))
    parts = []; F = []
    for s in (-1, 1):
        th = V * math.pi / 2; y = s * .082 * belly * np.cos(th) ** .8 * (1 - .0 * V); z = .118 * belly * np.sin(th) ** .9
        fr = np.clip((V - .80) / .20, 0, 1); ru = .008 * np.sin(U * 27) * fr; y = y * (1 - fr) + (s * .004 + ru) * fr; z = z + .034 * fr * (.6 + .4 * belly) + .003 * np.sin(U * 27 + 1) * fr
        X = L * U * (1 + .05 * fr); Y = y - .085 * (U ** 2) + .02; i0 = sum(len(p) for p in parts); parts.append(np.stack([X, Y, z], -1).reshape(-1, 3)); i = np.arange(U.size).reshape(U.shape) + i0; F.append(np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))
    a, b = i[-1] - i0, i[-1]; F.append(np.stack([a[:-1], a[1:], b[1:], b[:-1]], -1))          # 两片皮在花边顶上封口，不封近看是一条黑缝
    return mesh(name, np.concatenate(parts), np.concatenate(F), m_dough('dumpd', (.92, .87, .76)))
def chili_dry(name='cd'):
    t = np.linspace(0, 1, 20); r = .026 * np.sin(np.pi * np.clip(t * .9 + .08, 0, 1)) ** .7 + .003; P = np.stack([.24 * (t - .5), .03 * np.sin(t * 3), 0 * t], -1)
    return tube(name, P, r, bpy.data.materials.get('cdm') or mat('cdm', lambda n: n.bsdf(base=n.mix((.30, .010, .006), (.13, .004, .003), n.noise(None, 20, 3)), rough=.25, coat=.6)), 10)

@shot(spp=36, scale=.9)
def steamer(N):
    cam('top', r=1, lens=80, z0=.25, dof=-.02, fstop=2.2); rng = R(3)
    steamer_ring('st')
    def slat(n): x, y, z = n.sep(n.co()); h = ((x * 24).frac() * math.pi).sin(); return n.bsdf(base=n.mix((.20, .11, .04), (.66, .48, .26), h), rough=.6, normal=n.bump(h, .8, .015))
    lathe('fl', [(0, .03), (.91, .03)], mat('slat', slat), 128)
    def gz(n): x, y, z = n.sep(n.co()); w = ((x * 150).sin() * (y * 150).sin()); return n.mixs(n.bsdf(base=(.86, .84, .78), rough=.8, normal=n.bump(w, .5, .006)), n.transparent(), w.abs().step(.3, .75) * .45)
    v, f, uv = grid(120, 120, -.9, .9, -.9, .9); r = np.hypot(v[:, 0], v[:, 1]); k = r[f].min(1) < .90; v[:, :2] *= np.minimum(1, .90 / np.maximum(r, 1e-6))[:, None]; v[:, 2] = .066 + .010 * np.sin(v[:, 0] * 9 + np.sin(v[:, 1] * 5)) + .008 * np.sin(v[:, 1] * 11); mesh('gauze', v, f[k], mat('gz', gz))
    b = bun(); b.scale = (.272,) * 3; b.location = (0, 0, .09)
    for k in range(6): a = k * math.pi / 3 + .28; inst(b, (.578 * math.cos(a), .578 * math.sin(a), .085), (rng.uniform(-.05, .05), rng.uniform(-.05, .05), rng.uniform(0, 6)), .268 + rng.uniform(-.008, .010))
    # 旁边：笼盖和另一屉
    lid = steamer_ring('lid', .16); lid.location = (2.02, .86, 0); lid.scale = (.98,) * 3
    def wv(n): r, th = n.polar(); x, y, z = n.sep(n.co()); a = ((x + y) * 7).frac(); c = ((x - y) * 7).frac(); h = (a * math.pi).sin() * .5 + (c * math.pi).sin() * .5; return n.bsdf(base=n.mix((.28, .15, .05), (.70, .50, .26), h), rough=.5, normal=n.bump(h, .9, .02))
    lathe('ltop', [(0, .24), (.5, .21), (.9, .15)], mat('ltop', wv), 128, loc=(2.02, .86, 0)); tube('hd', smoothprof([(-.13, .23), (-.10, .33), (.10, .33), (.13, .23)], 8) @ np.array([[1, 0, 0], [0, 0, 1]]) + np.array([2.02, .86, 0]), .022, bpy.data.materials['stm'], 12)
    s2 = steamer_ring('st2'); s2.location = (-2.02, -.62, 0); lathe('fl2', [(0, .03), (.91, .03)], bpy.data.materials['slat'], 128, loc=(-2.02, -.62, 0))
    for k in range(6): a = k * math.pi / 3 + .1; inst(b, (-2.02 + .57 * math.cos(a), -.62 + .57 * math.sin(a), .085), (0, 0, rng.uniform(0, 6)), .27)
    plane('tb', 12, phmat('tb', 'wood_table_worn', scale=.32, val=.55)); world(hdri='studio_kominka_02', strength=.30); area((-3, 2.9, 2.4), 260, 1.1, 4700, (0, 0, .1)); area((3, 2, 1.4), 60, .8, 6500, (0, 0, .1))
    e = CAM['obj']; anim(b, 'location', lambda q: (0, 0, .09), N)

@shot(spp=36, scale=.9)
def hotpot(N):
    cam('top', r=1, lens=80, z0=.34, dof=-.10, fstop=2.4); rng = R(12)
    steel = mat('steel', lambda n: n.bsdf(base=(.78, .77, .75), metal=1, rough=n.noise(n.map(n.co(), scale=(1, 1, 8)), 6, 4) * .14 + .14))
    lathe('pot', smoothprof([(.90, .0), (.93, .18), (.935, .31), (.95, .335), (.985, .34), (1.0, .33), (.995, .315), (.96, .30), (.955, .0)], 8), steel, 256)
    t = np.linspace(0, 1, 90); sx = .235 * np.sin((t - .5) * 2 * math.pi) * -1; sy = (t - .5) * 1.86; q = np.stack([sx, sy], -1); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; nrm = np.stack([-d[:, 1], d[:, 0]], -1) * .016
    V = np.concatenate([np.c_[q + nrm, np.full(90, .02)], np.c_[q + nrm, np.full(90, .325)], np.c_[q, np.full(90, .336)], np.c_[q - nrm, np.full(90, .325)], np.c_[q - nrm, np.full(90, .02)]]); F = [(k * 90 + i, k * 90 + i + 1, (k + 1) * 90 + i + 1, (k + 1) * 90 + i) for k in range(4) for i in range(89)]; mesh('div', V, F, steel)
    for s in (-1, 1): tube('hd', [(s * 1.0, -.20, .27), (s * 1.10, -.21, .275), (s * 1.15, -.15, .28), (s * 1.15, .15, .28), (s * 1.10, .21, .275), (s * 1.0, .20, .27)], .032, steel, 14)
    th = np.linspace(0, 2 * np.pi, 241); xs = np.interp(np.sin(th) * .93, sy, sx)
    def soup(name, side, z, m):
        # 半边汤面：外圈半圆 + S 形隔板
        a = np.linspace(math.pi / 2, 3 * math.pi / 2, 100) if side < 0 else np.linspace(-math.pi / 2, math.pi / 2, 100); arc = np.stack([.932 * np.cos(a), .932 * np.sin(a)], -1); L = []
        nY, nX = 150, 110; Y = np.linspace(-.93, .93, nY); div = np.interp(Y, sy, sx); ex = np.sqrt(np.maximum(0, .932 ** 2 - Y ** 2)) * side
        U = np.linspace(0, 1, nX)[:, None]; X = div[None] * (1 - U) + ex[None] * U; YY = np.repeat(Y[None], nX, 0); g = np.random.default_rng(5 if side < 0 else 6); Z = np.full_like(X, z)
        for _ in range(16): cx, cy = g.uniform(.15, .75) * side, g.uniform(-.7, .7); w = g.uniform(.05, .12); Z += g.uniform(.006, .018) * np.exp(-((X - cx) ** 2 + (YY - cy) ** 2) / w ** 2) * np.cos(np.hypot(X - cx, YY - cy) * 60)
        i = np.arange(nX * nY).reshape(nX, nY); mesh(name, np.stack([X, YY, Z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), m); return
    def redm(n):
        o = n.voro(n.co(), 7, 'SMOOTH_F1'); o2 = n.voro(n.co(), 22); g = n.noise(None, 4, 5, .6, 1.0); oil = ((o.step(.30, .42)) * .6 + o2.step(.2, .4) * .4); c = n.mix((.36, .022, .004), (.13, .005, .002), g.step(.35, .65)); c = n.mix(c, (.62, .13, .012), (1 - oil) * .40)
        return n.bsdf(base=c, rough=.05, coat=1, coatr=.02, spec=.6, normal=n.bump(oil + g * .5, .35, .010), emit=c, emits=.05)
    def whm(n): g = n.noise(None, 5, 5, .6, 1.2); o2 = n.voro(n.co(), 18); return n.bsdf(base=n.mix((.88, .82, .68), (.72, .64, .47), g.step(.35, .7)), rough=.08, coat=1, coatr=.03, sss=.3, ssss=.04, normal=n.bump(g + o2 * .3, .3, .010))
    soup('red', -1, .235, mat('red', redm)); soup('white', 1, .235, mat('white', whm))
    zr = .245; cd = chili_dry(); cd.location = (0, 0, -9)
    inside = lambda x, y, s, m=.09: (x * x + y * y) ** .5 < .93 - m and (x - float(np.interp(y, sy, sx))) * s > m
    def drop(o, n_, s, z, sc, tilt=.2, m=.09):
        k = 0
        while k < n_:
            x, y = rng.uniform(-.9, .9), rng.uniform(-.9, .9)
            if inside(x, y, s, m): inst(o, (x, y, z + rng.uniform(-.008, .010)), (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 6.28)), rng.uniform(*sc)); k += 1
    drop(cd, 30, -1, zr, (.75, 1.1)); pc = ball('pc', .013, mat('pc', base=(.10, .025, .012), rough=.5), 10); pc.location = (0, 0, -9); drop(pc, 110, -1, zr - .002, (.7, 1.1), m=.03)
    gar = ball('gar', .032, mat('gar', base=(.85, .72, .48), rough=.35, coat=.5), 20, scale=(1, .7, .7)); gar.location = (0, 0, -9); drop(gar, 9, -1, zr - .012, (.8, 1.1)); 
    def sl(name, c1, c2, r_=.13):
        # 一片肉：圆盘网格，边沿带波浪（用方格网裁圆，边上全是锯齿）
        nr, na = 14, 84; u, a = np.meshgrid(np.linspace(0, 1, nr + 1)[1:], np.linspace(0, 2 * np.pi, na, endpoint=False), indexing='ij'); q = u * (1 + .06 * np.sin(a * 3 + 1) + .035 * np.sin(a * 7 + .5) + .018 * np.sin(a * 12 + 2)); x, y = q * np.cos(a), q * np.sin(a) * .86
        z = .18 * np.sin(x * 3.3) * np.cos(y * 2.6) + .10 * np.sin(x * 7 + 1) + .07 * u ** 4 * np.sin(a * 8 + 1); v = np.concatenate([[(0, 0, .10 * np.sin(1))], np.stack([x, y, z], -1).reshape(-1, 3)]); i_ = np.arange(nr * na).reshape(nr, na) + 1; j_ = np.roll(i_, -1, 1)
        f = [(0, int(i_[0, k]), int(j_[0, k])) for k in range(na)] + np.stack([i_[:-1], i_[1:], j_[1:], j_[:-1]], -1).reshape(-1, 4).tolist()
        return mesh(name, v * r_, f, mat(name, lambda n: n.bsdf(base=n.mix(c1, c2, n.noise(n.map(n.co(), scale=(3, 1, 1)), 14, 5, .6, 1.5).step(.42, .60)), rough=.2, coat=.7, coatr=.08, sss=.2, ssss=.02)), loc=(0, 0, -9))
    beef = sl('beef', (.42, .10, .07), (.86, .62, .52)); drop(beef, 7, -1, zr + .006, (.8, 1.1), .15, .14)
    goji = ball('goji', .019, mat('goji', base=(.72, .045, .015), rough=.25, coat=.6), 16, scale=(1, 1, 1)); goji.location = (0, 0, -9); drop(goji, 26, 1, zr - .004, (.8, 1.15), m=.05)
    juj = ball('juj', .050, mat('juj', lambda n: n.bsdf(base=n.mix((.20, .012, .008), (.10, .006, .004), n.noise(None, 20, 4)), rough=.25, coat=.7, normal=n.bump(n.noise(n.map(n.co(), scale=(1, 3, 1)), 18, 4), .5, .01))), 24); juj.location = (0, 0, -9); drop(juj, 6, 1, zr - .014, (.85, 1.1))
    sc_ = lathe('scal', [(.012, .008), (.022, .010), (.026, 0), (.022, -.010), (.012, -.008), (.010, 0)], mat('scal', lambda n: n.bsdf(base=n.mix((.16, .42, .06), (.62, .75, .32), n.noise(None, 40, 2)), rough=.35)), 24); sc_.location = (0, 0, -9); drop(sc_, 34, 1, zr + .002, (.7, 1.2), .25, .04)
    cap = lathe('mush', smoothprof([(0, .055), (.05, .05), (.095, .025), (.105, 0), (.09, -.008), (0, -.004)], 6), mat('mush', lambda n: n.bsdf(base=n.mix((.20, .105, .05), (.80, .70, .52), ((((n.polar()[1] * 4).frac() - .5).abs() * n.polar()[0]).lt(.0075)) * n.polar()[0].lt(.085)), rough=.4, coat=.3)), 48); cap.location = (0, 0, -9); drop(cap, 5, 1, zr + .004, (.9, 1.1), .15, .12)
    fb = ball('fb', .070, mat('fb', base=(.93, .89, .80), rough=.3, sss=.3, ssss=.03, coat=.4), 32); fb.location = (0, 0, -9); drop(fb, 6, 1, zr - .018, (.9, 1.05), .1, .10)
    # 滚开的泡
    bub = ball('bub', 1, mat('bub', lambda n: n.mixs(n.transparent(), n.bsdf(base=(1, .9, .8), rough=.02, spec=1), n.fresnel(1.5) * .8 + .04)), 16); bub.location = (0, 0, -9)
    for s in (-1, 1):
        for c in range(7):
            cx, cy = rng.uniform(.25, .7) * s, rng.uniform(-.6, .6)
            for k in range(16):
                x, y = cx + rng.gauss(0, .045), cy + rng.gauss(0, .045)
                if inside(x, y, s, .02): z_ = rng.uniform(.006, .020); inst(bub, (x, y, zr - .006), scale=z_)
    # 四周的盘子：肉卷、青菜、豆腐
    wh = mat('wh', base=(.86, .87, .86), rough=.1, coat=.5, coatr=.04)
    def plate(x, y, s): lathe('pl', smoothprof([(0, .02), (.62, .022), (.80, .06), (.98, .10), (1, .095), (.8, .03), (.6, 0)], 8), wh, 128, loc=(x, y, 0), scale=(s, s, s))
    plate(-1.92, .92, .72); plate(1.98, .82, .70); plate(-1.86, -.88, .56); plate(1.88, -.92, .60)
    for q, K, o in ((.44, 15, 0), (.24, 9, .3), (.05, 3, 0)):
        for k in range(K): a = k * 2 * math.pi / K + o; inst(beef, (-1.92 + q * math.cos(a), .92 + q * math.sin(a), .085 + (.44 - q) * .16), (.20 * math.sin(a), -.35 * math.cos(a), a), rng.uniform(.95, 1.15))
    lfm = mat('veg', lambda n: n.bsdf(base=n.mix((.10, .30, .035), (.45, .60, .22), (n.sep(n.co())[1].abs() * 9).step(.0, .22) * -1 + 1), rough=.45, coat=.08, normal=n.bump(n.noise(None, 16, 4), .5, .02)))
    for k in range(26):
        v, f, uv = grid(40, 9, 0, 1, -1, 1); u, w = v[:, 0].copy(), v[:, 1].copy(); wd = np.clip(np.sin(np.pi * u ** .85), 0, 1) ** .75 * .10 + .010 * (1 - u); q = rng.uniform(0, 6); v = np.stack([u * .42, w * wd, .05 * np.sin(u * 3) + .02 * np.sin(u * 14 + q) * np.abs(w) + .10 * (w * wd) ** 2 / .02 * .2], -1); a = rng.uniform(0, 6.28); mesh('vg', v, f, lfm, loc=(1.98 + rng.uniform(-.25, .25) - .18 * math.cos(a), .82 + rng.uniform(-.25, .25) - .18 * math.sin(a), .05 + k * .008), rot=(0, rng.uniform(-.2, .1), a))
    tf = mat('tofu', base=(.90, .86, .74), rough=.35, sss=.4, ssss=.04, coat=.3)
    for i in range(4):
        for k in range(4): box('tf', (.135, .135, .11), tf, .012, loc=(-1.86 + (i - 1.5) * .15 + rng.uniform(-.01, .01), -.88 + (k - 1.5) * .15 + rng.uniform(-.01, .01), .08), rot=(0, 0, rng.uniform(-.08, .08)))
    sh = mat('shrimp', lambda n: n.bsdf(base=n.mix((.80, .26, .12), (.92, .62, .46), ((n.co().n.sep(n.co())[0] * 26).sin() * .5 + .5)), rough=.25, coat=.5, sss=.3, ssss=.03))
    for k in range(9):
        a = k * .698; P = np.linspace(-.3, 3.3, 24); tube('sh', np.stack([.085 * np.cos(P), .085 * np.sin(P), .01 * P], -1), np.interp(np.linspace(0, 1, 24), [0, .1, .4, .9, 1], [.012, .034, .036, .014, .004]), sh, 12, loc=(1.88 + .27 * math.cos(a), -.92 + .27 * math.sin(a), .07), rot=(0, 0, a))
    # 和茶一样：汤面正对天花板，整片反光会让红汤发粉，挡一块只有反射看得见的暗板
    bk = plane('bk', 7, mat('bk', base=(0, 0, 0), spec=0, emit=(1, .9, .8), emits=.012), loc=(0, 0, 5)); bk.visible_camera = bk.visible_diffuse = bk.visible_shadow = bk.visible_transmission = False
    plane('tb', 12, phmat('tb', 'dark_wood', scale=.40, val=.38, rot=.02)); world(hdri='studio_kominka_02', strength=.28); area((-2.6, 3.0, 2.6), 280, 1.1, 4300, (0, 0, .1)); area((3, 1.5, 1.6), 60, .8, 6000, (0, 0, .1))

@shot(spp=44, scale=.9)
def tangyuan(N):
    cam('top', r=1, lens=85, z0=.52, dof=-.18, fstop=2.0); rng = R(5)
    def ce(n):
        r, th = n.polar(); k = r.step(.955, .965); c = n.mix((.56, .74, .66), (.82, .58, .22), k); return n.bsdf(base=c, metal=k, rough=n.lerp(.12, .25, k), coat=.6, coatr=.04, spec=.5)
    out = [(.42, .0), (.48, .06), (.72, .22), (.92, .42), (.99, .51), (1.0, .52)]; inn = [(.985, .522), (.95, .47), (.80, .29), (.55, .15), (0, .10)]
    lathe('bowl', smoothprof(out + inn, 8), mat('ce', ce), 256)
    lathe('soup', [(0, .335), (.4, .335), (.842, .335)], mat('soup', lambda n: water(n, (1, .93, .74), 0, n.bump(n.noise(None, 4, 3, w=value(n, lambda f: f * .06, N)), .35, .012))), 128)
    tm = mat('ty', lambda n: n.bsdf(base=(.95, .92, .86), rough=.18, sss=.6, sssr=(1, .85, .7), ssss=.09, coat=.6, coatr=.05, spec=.5, normal=n.bump(n.noise(None, 6, 3), .12, .015))); b = ball('ty', .232, tm, 72); pos = [(0, 0)] + [(.475 * math.cos(k * math.pi / 3 + .35), .475 * math.sin(k * math.pi / 3 + .35)) for k in range(6)]
    for k, (x, y) in enumerate(pos):
        ph = rng.uniform(0, 6); o = b if k == 0 else inst(b); o.scale = (1, 1, .90); anim(o, 'location', lambda f, x=x, y=y, ph=ph: (x + .008 * math.sin(f * .5 + ph), y + .008 * math.cos(f * .5 + ph), .305 + .006 * math.sin(f * .6 + ph)), N)
    # 桂花和枸杞
    os_ = mat('osm', base=(.93, .56, .06), rough=.4); pv, pf, _ = grid(5, 5, 0, 1, -1, 1); u, w = pv[:, 0].copy(), pv[:, 1].copy(); pt = mesh('op', np.stack([u * .028, w * .010 * np.sin(np.pi * np.clip(u * .8 + .2, 0, 1)), .004 * u], -1), pf, os_, loc=(0, 0, -9)); n_ = 0
    while n_ < 90:
        x, y = rng.uniform(-.8, .8), rng.uniform(-.8, .8)
        if math.hypot(x, y) > .79 or any(math.hypot(x - a, y - c) < .20 for a, c in pos): continue
        rz = rng.uniform(0, 6)
        for k in range(4): inst(pt, (x, y, .341), (0, 0, rz + k * math.pi / 2), rng.uniform(.8, 1.2))
        n_ += 1
    gj = ball('gj', .030, mat('gj', base=(.70, .04, .015), rough=.2, coat=.7), 16); gj.scale = (1.4, .8, .8); gj.location = (0, 0, -9)
    for x, y, r_ in ((.24, .02, .4), (-.23, -.09, 1.2), (.05, .25, 2.2), (-.70, .30, .9), (.66, -.42, 2.0), (.1, -.74, .1)): inst(gj, (x, y, .345), (0, 0, r_), (1.4, .8, .8))
    # 勺子里舀起一颗
    wp = mat('sp', lambda n: n.bsdf(base=(.62, .78, .70), rough=.1, coat=.6, coatr=.04)); e = link(bpy.data.objects.new('spoon', None)); v, f, uv = grid(40, 40, -1, 1, -1, 1); r = np.hypot(v[:, 0], v[:, 1]); a = np.arctan2(v[:, 1], v[:, 0]); m = np.maximum(np.abs(v[:, 0]), np.abs(v[:, 1])); x, y = m * np.cos(a), m * np.sin(a); bw = mesh('sb', np.stack([x * .36, y * .27, .17 * m ** 2.2], -1), f, wp); s = bw.modifiers.new('s', 'SOLIDIFY'); s.thickness = .02; bw.parent = e
    hd = tube('sh', [(.33, 0, .15), (.45, 0, .22), (.75, 0, .36), (1.05, 0, .47), (1.12, 0, .49)], [.045, .05, .055, .06, .04], wp, 20); hd.scale = (1, 1.15, 1); hd.parent = e; o = inst(b, (-.02, 0, .15)); o.parent = e
    e.location = (1.66, -.52, .14); e.rotation_euler = (0, 0, .42)
    silk('cl', (.42, .022, .020), (6.4, 4.2), amp=.05, freq=1.3, seed=31, flat=.6, sheen=.12, rough=.75, tex='rough_linen', scale=1.5, sub=360)
    for (x, y) in ((-1.82, 1.12), (-2.00, .82), (-1.64, .82)): inst(b, (x, y, .27), scale=.78)
    lathe('dish', smoothprof([(0, .03), (.40, .035), (.52, .09), (.55, .10), (.50, .03), (.3, 0)], 8), wp, 96, loc=(-1.82, .92, .07)); world(hdri='studio_kominka_02', strength=.32); area((-3, 2.8, 2.6), 230, 1.0, 5000, (0, 0, .2)); area((3, 1.6, 1.8), 40, .9, 7000, (0, 0, .2))

def mooncake_mesh(name, S=460, m=None, wh=False):
    import cv2; img = bpy.data.images.load(f'{TEX}/mooncake_h.png', check_existing=True); img.colorspace_settings.name = 'Non-Color'; w, h = img.size; a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., 0]
    rr = np.concatenate([np.linspace(0, .975, 330), [.985, .995, 1.0, 1.0, .985, .95]]); th = np.linspace(0, 2 * np.pi, 960, endpoint=False); A, T = np.meshgrid(rr, th, indexing='ij'); sc = 1 - .035 * (.5 - .5 * np.cos(T * 24)) * np.clip((A - .80) / .2, 0, 1); X, Y = A * sc * np.cos(T), A * sc * np.sin(T)
    Z = .30 + .085 * cv2.remap(a, ((A * np.cos(T) * .49 + .5) * w - .5).astype(np.float32), ((A * np.sin(T) * .49 + .5) * h - .5).astype(np.float32), cv2.INTER_LINEAR); 
    for k, z in zip(range(1, 7), (0, .06, .24, .32, .345, .355)): Z[-k] = z
    i = np.arange(A.size).reshape(A.shape); j = np.roll(i, -1, 1)
    def ck(n):
        uv, x, y, z = disc_uv(n); hh = n.img(f'{TEX}/mooncake_h.png', uv, color=False, ext='EXTEND'); r, _ = n.polar(); g = n.noise(None, 4.5, 6, .62); f = n.noise(None, 55, 4, .65)
        g2 = n.noise(None, 1.7, 5, .6); c = n.ramp(hh * .50 + g * .30 + g2 * .20, [(.20, (.56, .29, .085)), (.36, (.47, .20, .048)), (.52, (.33, .110, .024)), (.70, (.19, .050, .011)), (.90, (.10, .024, .006))]); c = n.mix(c, (.10, .035, .012), f.step(.60, .78) * .35); c = n.mix(c, (.72, .42, .13), z.step(.24, .06) * .7); return n.bsdf(base=c, rough=n.lerp(.58, .36, hh), coat=.22, coatr=.22, sss=.10, sssr=(1, .5, .2), ssss=.02, normal=n.bump(f + g * .6, .45, .010))
    return mesh(name, np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), m or mat('cake', ck))

@shot(spp=32, scale=.9)
def mooncake(N):
    cam('top', r=1, lens=95, z0=.36, dof=0, fstop=1.6); rng = R(6); c = mooncake_mesh('cake')
    inst(c, (2.16, .98, .02), (0, 0, .5), .92); inst(c, (-2.12, -1.02, .02), (0, 0, 1.4), .92)
    pl = mat('pl', lambda n: n.bsdf(base=(.010, .040, .036), rough=.32, coat=.25, coatr=.12, normal=n.bump(n.noise(None, 5, 3), .05, .02)))
    lathe('plate', smoothprof([(0, .0), (1.20, .0), (1.36, .05), (1.44, .075), (1.45, .06), (1.3, -.03), (1.0, -.05)], 8), pl, 256); ring('pr', 1.442, .008, mat('gd', base=(.9, .6, .22), metal=1, rough=.25), 256, 8, z=.074)
    os_ = mat('osm', base=(.93, .56, .06), rough=.4); pv, pf, _ = grid(5, 5, 0, 1, -1, 1); u, wq = pv[:, 0].copy(), pv[:, 1].copy(); pt = mesh('op', np.stack([u * .040, wq * .015 * np.sin(np.pi * np.clip(u * .8 + .2, 0, 1)), .006 * u], -1), pf, os_, loc=(0, 0, -9))
    for k in range(70):
        a, q = rng.uniform(0, 6.283), rng.uniform(1.06, 2.4); x, y = q * math.cos(a), q * math.sin(a); z = .012 if q < 1.2 else .06 if q < 1.46 else -.03; rz = rng.uniform(0, 6); s = rng.uniform(.9, 1.4)
        for i in range(4): inst(pt, (x, y, z), (0, 0, rz + i * math.pi / 2), s)
    plane('tb', 12, phmat('tb', 'rosewood_veneer1', scale=.35, val=.35, rot=.1), loc=(0, 0, -.05)); world(hdri='studio_kominka_02', strength=.14); area((-3.2, 2.6, 1.7), 250, .8, 4300, (0, 0, .2)); area((3, 2, 2), 36, .9, 6800, (0, 0, .2))

@shot(spp=44, scale=.9)
def tea(N):
    cam('top', r=1, lens=85, z0=.80, dof=-.15, fstop=2.0); rng = R(8)
    wh = mat('wh', lambda n: n.bsdf(base=(.88, .89, .87), rough=.10, coat=.6, coatr=.03, sss=.1, ssss=.02))
    out = [(.36, .0), (.38, .08), (.44, .12), (.70, .34), (.90, .62), (.985, .79), (1.0, .80)]; inn = [(.985, .803), (.95, .76), (.84, .56), (.60, .26), (0, .16)]; lathe('cup', smoothprof(out + inn, 8), wh, 256)
    ring('gl', .990, .009, mat('gd', base=(.92, .64, .24), metal=1, rough=.22), 256, 8, z=.800)
    def t_(n):
        r, _ = n.polar(); a, p = value(n, lambda f: math.exp(-f * .10), N), value(n, lambda f: .12 + .055 * f, N); w = ((r - p) * 44).sin() * n.math('EXPONENT', -(((r - p * .8) / (p * .5)) ** 2)) * a; nn = n.bump(w * .16 + n.noise(None, 3, 2) * .06, .5, .005)
        c = n.ramp(r, [(0, (.30, .070, .005)), (.50, (.47, .135, .010)), (.80, (.74, .30, .035)), (.93, (.90, .56, .17))]); return n.bsdf(base=c, rough=.03, spec=.42, normal=nn, emit=c, emits=.30)
    lathe('tea', [(0, .66), (.5, .66), (.915, .66), (.925, .668)], mat('tea', t_), 160)
    # 茶面正对着天花板，整片反光会让茶汤发白：头顶挡一块只有反射看得见的暗板，板上开一扇窗
    def sky(n):
        x, y, z = n.sep(n.co()); u, v = (x - .30).abs(), (y - .34).abs(); w = (1 - u.step(.36, .40)) * (1 - v.step(.30, .34)) * u.step(.016, .034) * v.step(.016, .034); return n.bsdf(base=(0, 0, 0), spec=0, emit=n.mix((.0004, .0003, .0002), (1, .93, .80), w), emits=5.5)
    bk = plane('bk', 12, mat('bk', sky), loc=(0, 0, 5)); bk.visible_camera = bk.visible_diffuse = bk.visible_shadow = bk.visible_transmission = False
    lf = mat('lf', lambda n: n.bsdf(base=n.mix((.09, .06, .012), (.20, .15, .03), n.noise(None, 9, 3)), rough=.3, coat=.5)); pv, pf, _ = grid(20, 6, 0, 1, -1, 1); u, w = pv[:, 0].copy(), pv[:, 1].copy(); L = mesh('leaf', np.stack([u * .30, w * .045 * np.sin(np.pi * np.clip(u * .9 + .06, 0, 1)) + .03 * np.sin(u * 5), .010 * np.sin(u * 9)], -1), pf, lf, loc=(0, 0, -9))
    for x, y, a, s in ((-.30, .22, .4, 1.0), (.22, -.38, 2.2, .85), (.36, .30, 4.0, .7), (-.46, -.30, 5.2, .75)): o = inst(L, scale=s); anim(o, 'location', lambda f, x=x, y=y: (x + .006 * f, y + .004 * f, .668), N); anim(o, 'rotation_euler', lambda f, a=a: (0, 0, a + .03 * f), N)
    lathe('saucer', smoothprof([(.40, .02), (.80, .03), (1.05, .06), (1.20, .10), (1.22, .09), (1.1, .03), (.5, .0)], 8), phmat('sc', 'rosewood_veneer1', scale=1.0, val=.55, coat=.5), 200, loc=(0, 0, -.02)); lathe('lid', smoothprof([(0, .34), (.13, .33), (.16, .28), (.13, .25), (.30, .22), (.62, .10), (.84, .0), (.85, .02)], 8), wh, 160, loc=(1.92, .88, .02))
    sl = phmat('sl', 'slate_floor', scale=.5, val=.30, bump=.03, rough=.35); plane('tb', 12, sl, loc=(0, 0, -.03))
    dry = mat('dry', lambda n: n.bsdf(base=n.mix((.012, .010, .008), (.05, .035, .018), n.info('Random')), rough=.5)); lathe('dish', smoothprof([(0, .03), (.42, .035), (.55, .10), (.57, .10), (.5, .02)], 8), mat('dw', base=(.30, .15, .07), rough=.5), 90, loc=(-1.92, .86, 0)); ls = []
    for i in range(6): t = np.linspace(0, 1, 9); g = R(i); a = g.uniform(1, 4); ls.append(tube('dl', np.stack([.12 * (t - .5), .02 * np.sin(t * a * 2), .012 * np.sin(t * a * 3)], -1), .011 * np.sin(np.pi * np.clip(t * .8 + .1, 0, 1)), dry, 6, loc=(0, 0, -9)))
    for k in range(420): a, q = rng.uniform(0, 6.283), math.sqrt(rng.random()) * .40; inst(rng.choice(ls), (-1.92 + q * math.cos(a), .86 + q * math.sin(a), .06 + rng.random() * .10 * (1 - q)), (rng.uniform(0, 6), rng.uniform(-.4, .4), rng.uniform(0, 6)), rng.uniform(.8, 1.2))
    world(hdri='studio_kominka_02', strength=.20); area((-3.4, 3.4, 2.4), 300, .9, 5000, (0, 0, .4)); area((3, 1.6, 2), 50, .9, 7000, (0, 0, .4))


def gailian(name, r=1.0, z=0):
    """盖帘：两层高粱秆十字交叉，圆边，麻线缝着。"""
    def st(n):
        x, y, z_ = n.sep(n.co()); u = (x * 21); a = u.frac(); h = (a * math.pi).sin(); idr = n.noise(n.xyz(u.floor() * 7.3, y * 1.2, 0), 1.0, 4, .6); c = n.ramp(idr, [(.25, (.52, .33, .13)), (.5, (.74, .55, .28)), (.8, (.86, .70, .42))]); c = n.mix(c, (.40, .10, .05), n.noise(n.xyz(u.floor() * 3.1, y * 2, 5), 1, 3).step(.62, .75) * .6); c = n.mix(c, (.12, .06, .02), (1 - h.step(0, .5)) * .8)
        s_ = ((y.abs() * 3.4).frac() - .5).abs(); th = (1 - s_.step(.012, .022)) * (a - .5).abs().step(.2, .0); c = n.mix(c, (.80, .74, .60), th); return n.bsdf(base=c, rough=.42, coat=.25, coatr=.2, normal=n.bump(h + th * .3, 1.0, .018))
    m = bpy.data.materials.get('gl') or mat('gl', st); return lathe(name, [(0, .04), (.985, .04), (1.0, .03), (1.0, .0), (.98, -.01)], m, 256, scale=(r, r, r), loc=(0, 0, z))


def _dumplings(e=None, rng=None, s=1.0, scale=1.0):
    d = bpy.data.objects.get('dump') or dumpling(); d.location = (0, 0, -9); out = []
    for r, K, o in ((.845, 15, 0), (.565, 10, .2), (.285, 5, .1)):
        for k in range(K): a = k * 2 * math.pi / K + o; i = inst(d, (r * math.cos(a), r * math.sin(a), .042), (rng.uniform(-.04, .04), rng.uniform(-.04, .04), a - math.pi / 2 + rng.uniform(-.07, .07)), rng.uniform(.94, 1.03) * s); i.parent = e; out.append(i)
    i = inst(d, (0, .015, .042), (0, 0, .3), .95 * s); i.parent = e; return out

def _dumpling(N):
    cam('top', r=1, lens=90, z0=.04, dof=.05, fstop=2.0); rng = R(2); gailian('g'); _dumplings(None, rng, 1.0)
    fl = phmat('board', 'kitchen_wood', scale=.35, val=.55, rot=.08)
    def wd(n):
        d = f'{PH}/wood_table_worn'; v = n.map(n.co(), scale=.34, rot=(0, 0, .06)); c = n.hsv(n.img(f'{d}/diff.jpg', v), s=.9, v=.50); f = n.noise(None, 1.1, 5, .6) * .6 + n.noise(None, 30, 6, .75) * .4; r, _ = n.polar(); k = (f - r * .02).step(.50, .60) * .85; return n.bsdf(base=n.mix(c, (.88, .85, .79), k), rough=n.lerp(.5, .95, k), normal=n.bump(f, .5, .02))
    plane('tb', 12, mat('fl', wd)); pin = mat('pin', lambda n: n.bsdf(base=n.mix((.62, .40, .20), (.74, .53, .30), n.noise(n.map(n.co(), scale=(14, 1.2, 14)), 2, 5, .6)), rough=.42, coat=.15)); P = np.linspace(0, 1, 40); tube('pin', np.stack([1.62 + .30 * (P - .5), -1.5 + 2.7 * P, .10 * np.ones(40)], -1), np.interp(P, [0, .02, .15, .5, .85, .98, 1], [.03, .055, .072, .092, .072, .055, .03]), pin, 28)
    ds = m_dough(); 
    for x, y, r_ in ((-1.70, .82, .27), (-1.98, .40, .27), (-1.62, .28, .26)): lathe('wrap', smoothprof([(0, .030), (r_ * .8, .022), (r_, .010), (r_, 0)], 5), ds, 60, loc=(x, y, .002 + .012 * rng.random()))
    ball('dg', .34, ds, 60, loc=(-1.78, -.78, .16), scale=(1.15, 1, .62)); b = lathe('bowl', smoothprof([(.25, 0), (.42, .16), (.50, .30), (.485, .30), (.38, .15), (0, .07)], 8), mat('bw', base=(.80, .84, .86), rough=.1, coat=.6), 128, loc=(2.18, .96, 0))
    v, f, uv = grid(70, 70, -.42, .42, -.42, .42); r = np.hypot(v[:, 0], v[:, 1]); k = r[f].max(1) < .42; g = np.random.default_rng(4); v[:, 2] = .20 + .10 * np.clip(1 - (r / .42) ** 2, 0, 1) + g.normal(0, .014, len(v)); mesh('fill', v, f[k], mat('fill', lambda n: n.bsdf(base=n.ramp(n.bw(n.voro(n.co(), 28, out='Color')), [(.2, (.40, .15, .11)), (.5, (.55, .27, .19)), (.62, (.16, .34, .05)), (.9, (.24, .46, .09))]), rough=.3, coat=.5, normal=n.bump(n.voro(n.co(), 28), .8, .03))), loc=(2.18, .96, 0)); world(hdri='studio_kominka_02', strength=.34); area((-3, 2.9, 2.2), 240, 1.0, 5000, (0, 0, 0)); area((3, 1, 2), 30, 1, 7000, (0, 0, 0))
SC['dumpling'] = (_dumpling, dict(spp=32, scale=.9))     # 函数 dumpling 是一只饺子，镜头单独登记

@shot(spp=40, scale=.9)
def orange(N):
    cam('top', r=1, lens=95, z0=.05, dof=0, fstop=1.6); rng = R(4)
    def sl(n, glow=1.0):
        uv, x, y, z = disc_uv(n); c = n.img(f'{TEX}/orange.png', uv, ext='EXTEND'); h = n.img(f'{TEX}/orange_h.png', uv, color=False, ext='EXTEND'); r, _ = n.polar(); e = n.mix(c, (c * 1), 1); lit = value(n, lambda f: .75 + .25 * ease(f, 0, 4), N)
        return n.bsdf(base=c, rough=.10, coat=.9, coatr=.04, spec=.5, sss=.3, sssr=(1, .4, .1), ssss=.03, normal=n.bump(h, .8, .016), emit=n.hsv(c, s=1.12, v=1), emits=n.maprange(r, .1, 1, 1.15, .55) * lit * glow)
    m = mat('sl', sl); s = lathe('slice', smoothprof([(0, .046), (.90, .046), (.965, .045), (1.0, .015), (.99, -.03)], 6), m, 256); m2 = mat('sl2', lambda n: sl(n, .55))
    for x, y, q, rz in ((-2.02, .86, .92, 1), (2.06, -.80, .95, 2), (1.92, 1.36, .70, 3), (-1.85, -1.22, .78, 5)): o = lathe('s2', smoothprof([(0, .046), (.90, .046), (.965, .045), (1.0, .015), (.99, -.03)], 6), m2, 200, loc=(x, y, -.12), rot=(rng.uniform(-.08, .08), rng.uniform(-.08, .08), rz), scale=(q,) * 3)
    wt = mat('w', lambda n: water(n)); dp = lathe('dp', smoothprof([(0, .62), (.5, .52), (.86, .26), (.98, 0), (.86, -.12), (0, -.12)], 8), wt, 40); dp.location = (0, 0, -9)
    for k in range(150): a, q = rng.uniform(0, 6.283), math.sqrt(rng.random()) * .97; s_ = .006 + .030 * rng.random() ** 4; inst(dp, (q * math.cos(a), q * math.sin(a), .047), scale=(s_, s_ * rng.uniform(.85, 1.1), s_ * .8))
    def dk(n): r, _ = n.polar(); g = n.noise(None, 8, 5); return n.bsdf(base=(.010, .010, .012), rough=.12, spec=.6, normal=n.bump(n.voro(n.co(), 9), .2, .01), emit=(1, .32, .03), emits=n.math('EXPONENT', (r - 1) * -3.4) * .22)
    plane('tb', 12, mat('dk', dk), loc=(0, 0, -.17)); world(color=(.012, .014, .018), strength=1); area((-3, 2.6, 2.2), 130, .8, 6200, (0, 0, 0)); area((3, 1.8, 1.2), 50, .6, 7500, (0, 0, 0))
