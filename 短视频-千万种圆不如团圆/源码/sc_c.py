# 第二段（12~17 秒）：天地和人间的大圆
from lib import *
from sc_a import silk, disc_uv, chops
from sc_b import sweep
R = random.Random

def ringroof(name, r0, r1, z0, z1, m, ridge=.5, n=720, lift=.012):
    """一圈坡屋顶：外檐 r1、内檐 r0，屋脊在中间。"""
    rm = r0 + (r1 - r0) * ridge; a = np.linspace(0, 1, 10)
    P = [(rm + (r1 - rm) * t, z1 - (z1 - z0) * (t * .86 + .14 * t ** .5) + lift * t ** 4) for t in a[::-1]] + [(rm + (r0 - rm) * t, z1 - (z1 - z0) * (t * .86 + .14 * t ** .5) + lift * t ** 4) for t in a[1:]]
    o = lathe(name, P, m, n); u = [(r1, z0 - .012)] ; return o

def tiles(n, K, rows=60, base=((.050, .046, .044), (.105, .095, .088), (.17, .155, .14)), seed=0, moss=.25):
    """瓦：沿半径一道道筒瓦，横着一排排接缝，颜色一片片不一样。"""
    r, th = n.polar(); a = (th * K).frac(); hump = (a * math.pi).sin(); row = (r * rows).frac()
    p = n.noise(n.xyz(th * 26, r * 5, seed), 1.0, 5, .65); q = n.voro(n.xyz(th * K, r * rows * .5, seed), 1.0, out='Color'); q = n.bw(q)
    c = n.ramp(p * .7 + q * .3, [(.28, base[0]), (.5, base[1]), (.75, base[2])]); c = n.mix(c, (.010, .009, .009), (1 - hump.step(.0, .55)) * .85)
    c = n.mix(c, (.10, .12, .045), n.noise(n.co(), 6, 5, .65).step(.60, .75) * moss)
    return c, n.bump(hump * .8 + row * .2, .9, .010)

@shot(spp=56, scale=1.0, n=1)
def tulou(N):
    cam('top', r=1, lens=46, z0=.30); pad(70); rng = R(7); nr = np.random.default_rng(7)
    def rf(seed, K=460):
        def f(n): c, b = tiles(n, K, 70, seed=seed); return n.bsdf(base=c, rough=.75, normal=b)
        return f
    ringroof('r1', .715, 1.0, .285, .385, mat('rf1', rf(1)), .52)
    ringroof('r2', .49, .60, .115, .150, mat('rf2', rf(2, 300)), .5); ringroof('r3', .315, .415, .10, .135, mat('rf3', rf(3, 220)), .5)
    rid = mat('ridge', lambda n: n.bsdf(base=n.mix((.36, .33, .29), (.20, .18, .16), n.noise(None, 20, 4)), rough=.9)); ring('rd', .863, .0062, rid, 512, 8, z=.388); ring('rd2', .545, .004, rid, 360, 8, z=.152); ring('rd3', .365, .004, rid, 360, 8, z=.137)
    # 屋顶上的隔墙和老虎窗
    for k in range(12):
        a = k * math.pi / 6 + .13; box('fw', (.15, .007, .012), rid, loc=(.935 * math.cos(a), .935 * math.sin(a), .345), rot=(0, .60, a)); box('fw', (.145, .006, .012), rid, loc=(.79 * math.cos(a), .79 * math.sin(a), .345), rot=(0, -.58, a))
    wood = mat('wood', lambda n: n.bsdf(base=n.mix((.10, .045, .02), (.22, .11, .05), ((n.polar()[1] * 260).frac()).step(.2, .5) * n.noise(None, 12, 3)), rough=.8)); earth = phmat('earth', 'worn_plaster_wall', scale=2.0, tint=(.85, .62, .38), val=.9)
    lathe('in', [(.735, 0), (.735, .30)], wood, 256); lathe('out', [(.955, .30), (.965, 0)], earth, 256)
    for z in (.085, .16, .235): ring('fl', .722, .005, wood, 256, 6, z=z)
    for (a, b, h) in ((.505, .585, .12), (.33, .40, .105)): lathe('w', [(a, 0), (a, h)], wood, 200); lathe('w', [(b, h), (b, 0)], wood, 200)
    # 中间的祖堂：一圈小回廊加方厅
    rf4 = mat('rf4', rf(4, 120)); ringroof('r4', .115, .215, .10, .135, rf4, .5, 300); lathe('w4', [(.13, 0), (.13, .10)], wood, 128); lathe('w5', [(.20, .10), (.20, 0)], wood, 128)
    def rows(n): x, y, z = n.sep(n.co()); h = ((x * 210).sin() * .5 + .5); return n.bsdf(base=n.mix((.03, .027, .026), n.mix((.10, .09, .085), (.18, .16, .14), n.noise(None, 14, 4)), h), rough=.75, normal=n.bump(h, .8, .006))
    fl = mat('hall', rows)
    def hall(x, y, w, d, h, rot, m=fl):
        v = [(-w / 2, -d / 2, h), (w / 2, -d / 2, h), (w / 2, 0, h + d * .28), (-w / 2, 0, h + d * .28), (w / 2, d / 2, h), (-w / 2, d / 2, h)]
        o = mesh('hl', v, [(0, 1, 2, 3), (3, 2, 4, 5)], m, smooth=False, loc=(x, y, 0), rot=(0, 0, rot)); box('hw', (w * .92, d * .84, h), earth, loc=(x, y, h / 2), rot=(0, 0, rot)); tube('hr', [(x + math.cos(rot) * t, y + math.sin(rot) * t, h + d * .28) for t in (-w / 2, w / 2)], .004, rid, 6)
    hall(0, .315, .16, .085, .11, 0)
    cy = phmat('court', 'cobblestone_floor_08', scale=3.2, val=.95, tint=(1, .92, .80)); lathe('court', [(0, .004), (.96, .004)], cy, 128)
    # 天井里：晒匾、灯笼、人
    red = mat('chi', lambda n: n.bsdf(base=n.mix((.55, .02, .008), (.75, .07, .01), n.noise(None, 120, 2)), rough=.5)); yel = mat('corn', lambda n: n.bsdf(base=n.mix((.80, .42, .03), (.90, .60, .10), n.noise(None, 120, 2)), rough=.6)); wh = mat('rice', base=(.82, .76, .60), rough=.8); lan = mat('lan', base=(.70, .02, .01), rough=.4, emit=(1, .12, .03), emits=1.4)
    for (r0, cnt) in ((.655, 46), (.455, 22), (.255, 9)):
        for k in range(cnt):
            if rng.random() < .55: a = k * 2 * math.pi / cnt + rng.uniform(-.03, .03); q = r0 + rng.uniform(-.012, .012); lathe('tray', [(0, .012), (.016, .012), (.0175, .016)], rng.choice((red, yel, yel, red, wh)), 14, loc=(q * math.cos(a), q * math.sin(a), 0), scale=rng.uniform(.8, 1.25))
    for k in range(28): a = k * 2 * math.pi / 28; ball('ln', .0085, lan, 10, loc=(.703 * math.cos(a), .703 * math.sin(a), .262))
    ppl = [mat('p%d' % i, base=c, rough=.8) for i, c in enumerate(((.55, .03, .03), (.05, .10, .30), (.70, .68, .62), (.03, .03, .035), (.65, .40, .08), (.10, .28, .20)))]; hair = mat('hair', base=(.012, .010, .010), rough=.5)
    def person(x, y, rot, m):
        lathe('b', [(0, .046), (.006, .045), (.0085, .040), (.0070, .020), (.0055, 0)], m, 10, loc=(x, y, 0), rot=(0, 0, rot), scale=(1.35, .8, 1)); ball('h', .0056, hair, 10, loc=(x, y, .050))
    for k in range(34):
        a = rng.uniform(0, 6.283); q = rng.choice((.655, .655, .455, .26, .05)) + rng.uniform(-.02, .02); person(q * math.cos(a), q * math.sin(a), a, rng.choice(ppl))
    for k in range(26): person(rng.uniform(-.55, .55), -1.10 + rng.uniform(-.05, .05), rng.uniform(0, 6), rng.choice(ppl))
    # 地面：梯田、菜地、小路
    def ter(x, y): return .16 * np.sin(x * 1.15 + .8 * np.sin(y * .9)) + .13 * np.sin(y * 1.5 - x * .6 + 1) + .06 * np.sin(x * 3.1 + y * 2.3)
    v, f_, uv = grid(1800, 1240, -4.2, 4.2, -2.9, 2.9)      # 一格约 2 像素：粗了，梯田的坎会成锯齿台阶
    ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    def land(x, y, riser=True):
        """梯田的高度；三座楼的地基压平。"""
        h = ter(x, y) * 34; st = np.floor(h); z = ((st + (np.clip((h - st - .86) / .14, 0, 1) if riser else 0)) / 34 + .02) * .8; k = ss((np.hypot(x, y) - 1.22) / .5); z = z * k - .004 * (1 - k)
        k = ss((np.hypot(x - 2.36, y - .92) - .64) / .42); z = z * k + .012 * (1 - k); u, w = x + 2.2, y - .55; c, s_ = math.cos(.22), math.sin(.22); k = ss((np.maximum(abs(u * c + w * s_), abs(w * c - u * s_)) - .46) / .38); return z * k - .004 * (1 - k)
    v[:, 2] = land(v[:, 0], v[:, 1])
    def fld(n):
        x, y, z = n.sep(n.co()); hh = n.noise(n.co(), 1.4, 3, .5); pat = n.bw(n.voro(n.map(n.co(), scale=(1.3, 1.9, 9)), 1.0, out='Color')); fur = ((n.noise(n.co(), .55, 1) * 260)).sin() * .5 + .5; g = n.noise(None, 34, 5, .7)
        c = n.ramp(pat, [(.15, (.060, .115, .022)), (.38, (.115, .17, .032)), (.6, (.24, .25, .055)), (.85, (.33, .25, .085))]); c = n.mix(c, n.mix(c, (.35, .4, .3), 1, 'MULTIPLY'), fur * .16); c = n.mix(c, (.035, .055, .015), g.step(.45, .75) * .7)
        slope = n.sep(n.geo('True Normal'))[2]; c = n.mix((.10, .070, .035), c, slope.step(.86, .97))
        r, _ = n.polar(); pav = n.hsv(n.img(f'{PH}/grey_stone_path/diff.jpg', n.map(n.co(), scale=1.4)), s=.8, v=1.0); edge = r + (n.noise(n.co(), 2.2, 4) - .5) * .22; c = n.mix(n.mix(pav, (1, .90, .74), 1, 'MULTIPLY'), c, edge.step(1.13, 1.19))
        pth = (y + 1.02 + (x * 1.4).sin() * .10 + x * x * -.03).abs(); c = n.mix(n.mix((.36, .29, .19), (.25, .20, .13), g), c, pth.step(.050, .062)); return n.bsdf(base=c, rough=.95, normal=n.bump(g + fur * .4, .6, .012))
    mesh('land', v, f_, mat('land', fld))
    # 树：几种树冠，成片地种
    def crown(seed):
        g = np.random.default_rng(seed); u = np.linspace(0, math.pi * .62, 16); th = np.linspace(0, 2 * math.pi, 34, endpoint=False); A, T = np.meshgrid(u, th, indexing='ij'); X, Y, Z = np.sin(A) * np.cos(T), np.sin(A) * np.sin(T), np.cos(A)
        d = 1 + sum(g.uniform(.05, .13) * np.sin(X * g.uniform(3, 9) + g.uniform(0, 6)) * np.sin(Y * g.uniform(3, 9) + g.uniform(0, 6)) * np.sin(Z * g.uniform(2, 6) + 1) for _ in range(9)) + g.normal(0, .045, A.shape)
        i = np.arange(16 * 34).reshape(16, 34); j = np.roll(i, -1, 1); return np.stack([X * d, Y * d, Z * d * .85], -1).reshape(-1, 3), np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
    def lf(n):
        rd = n.info('Random'); g = n.noise(None, 7, 6, .75); c = n.ramp(rd, [(0, (.018, .050, .012)), (.4, (.035, .085, .018)), (.75, (.075, .125, .025)), (.93, (.20, .15, .025)), (1, (.30, .10, .02))]); c = n.mix(n.mix(c, (.25, .3, .25), 1, 'MULTIPLY'), n.hsv(c, v=1.5), g.step(.34, .66)); return n.bsdf(base=c, rough=.8, normal=n.bump(g, 1, .25))
    lm = mat('tree', lf); cr = [mesh('cr%d' % i, *crown(i), lm, loc=(0, 0, -20)) for i in range(5)]
    T = 0
    while T < 2600:
        x, y = rng.uniform(-3.6, 3.6), rng.uniform(-2.5, 2.5); r = math.hypot(x, y)
        dens = .5 + .5 * math.sin(x * 1.9 + 1.2 * math.sin(y * 1.3)) * math.sin(y * 2.1 + .7)
        if r < 1.20 or abs(y + 1.02 + math.sin(x * 1.4) * .10 - x * x * .03) < .10 or rng.random() > dens ** 3.0 + .012 or math.hypot(x - 2.36, y - .92) < .72 or (abs(x + 2.2) < .52 and abs(y - .55) < .50): continue
        z = float(land(np.array(x), np.array(y), False)); s = rng.uniform(.022, .062) * (1.25 if dens > .7 else .8); inst(rng.choice(cr), (x, y, z + s * .5), (0, 0, rng.uniform(0, 6)), (s, s, s * rng.uniform(.8, 1.3))); T += 1
    # 右上角露出另一座圆楼，左边一座方楼
    e = link(bpy.data.objects.new('t2', None))
    for o in (ringroof('q1', .40, .60, .20, .265, mat('rf6', rf(6, 280)), .52), lathe('q2', [(.42, 0), (.42, .21)], wood, 160), lathe('q3', [(0, .004), (.59, .004)], cy, 90), ringroof('q4', .15, .25, .09, .12, mat('rf7', rf(7, 130)), .5), ring('q5', .504, .005, rid, 256, 6, z=.268)): o.parent = e
    e.location = (2.36, .92, .02)
    for k in range(4): a = k * math.pi / 2 + .22; hall(-2.2 + .30 * math.cos(a), .55 + .30 * math.sin(a), .80, .20, .19, a + math.pi / 2)
    box('q6', (.62, .62, .006), cy, loc=(-2.2, .55, .001), rot=(0, 0, .22))
    for (x, y, w, d, a) in ((-1.62, -.62, .20, .11, .4), (-1.86, -.80, .17, .10, .5), (1.52, -.80, .22, .12, -.3), (1.80, -.72, .18, .10, 1.2), (2.05, -.55, .20, .11, -.2), (-1.38, 1.05, .19, .11, .9)): hall(x, y, w, d, .07, a)
    sun((.62, -.42, -.42), 5.4, .012, 4300); world(color=(.30, .45, .72), strength=.75)

@shot(spp=48, scale=1.0, n=1)
def temple(N):
    cam('top', r=1, lens=50, z0=.42); pad(70); rng = R(3)
    def blue(K, s):
        def f(n):
            r, th = n.polar(); a = (th * K).frac(); h = (a * math.pi).sin(); row = (r * 64).frac(); p = n.noise(n.xyz(th * 30, r * 7, s), 1, 5, .6); q = n.bw(n.voro(n.xyz(th * K, r * 32, s), 1, out='Color'))
            c = n.ramp(p * .6 + q * .4, [(.25, (.012, .040, .175)), (.5, (.022, .075, .30)), (.78, (.055, .145, .42))]); c = n.mix(c, (.004, .010, .04), (1 - h.step(0, .5)) * .8)
            return n.bsdf(base=c, rough=.24, coat=.7, coatr=.10, spec=.5, normal=n.bump(h * .8 + row * .25, .9, .012))
        return mat('blue%d' % s, f)
    gold = mat('gold', lambda n: n.bsdf(base=(1.0, .66, .20), metal=1, rough=.26)); ge = mat('ge', lambda n: n.bsdf(base=n.mix((.62, .40, .10), (.05, .22, .30), ((n.polar()[1] * 180).frac()).step(.45, .55)), rough=.4))
    def roof(r1, r0, z0, h, K, s):
        t = np.linspace(0, 1, 40); P = np.stack([r0 + (r1 - r0) * t, z0 + h * (1 - t) ** 1.55 + .012 * t ** 6], -1); lathe('roof', P, blue(K, s), 720); ring('eave', r1 - .004, .011, gold, 512, 8, z=z0 + .004)
        st = ball('drip', .0062, gold, 8); st.location = (0, 0, -9)
        for k in range(K): a = (k + .5) * 2 * math.pi / K; inst(st, ((r1 + .001) * math.cos(a), (r1 + .001) * math.sin(a), z0 + .012))
        lathe('under', [(r1 - .02, z0 - .006), (r0 + (r1 - r0) * .55, z0 - .05)], ge, 256)
    roof(1.0, .60, .42, .22, 200, 1); lathe('d1', [(.70, .60), (.70, .72)], ge, 256); roof(.80, .42, .74, .20, 160, 2); lathe('d2', [(.50, .9), (.50, 1.02)], ge, 256); roof(.60, .035, 1.04, .46, 120, 3)
    lathe('top', smoothprof([(0, 1.70), (.035, 1.685), (.055, 1.64), (.048, 1.60), (.030, 1.575), (.050, 1.55), (.066, 1.52), (.072, 1.48)], 8), gold, 96)
    # 三层汉白玉台基
    mb = phmat('mb', 'marble_01', scale=.9, val=1.35, sat=.25, tint=(1, .975, .93), bump=.004, rough=.5); pv = phmat('pv', 'large_grey_tiles', scale=1.1, val=.95, sat=.4, tint=(1, .96, .90), bump=.01)
    rad = (1.30, 1.62, 1.96)
    for i, r in enumerate(rad):
        z = .20 - i * .085; lathe('ter', [(0, z), (r - .02, z), (r, z - .006), (r, z - .09)], mb, 360); ring('rail', r - .035, .0075, mb, 512, 6, z=z + .055); ring('rail2', r - .035, .0055, mb, 512, 6, z=z + .025); M = int(60 * r); p = lathe('post', [(0, .080), (.010, .078), (.012, .062), (.009, .056), (.009, 0)], mb, 10); p.location = (0, 0, -9)
        for k in range(M):
            a = 2 * math.pi * k / M
            if abs(math.remainder(a, math.pi / 4)) > .055: inst(p, ((r - .035) * math.cos(a), (r - .035) * math.sin(a), z))
        for k in range(8):
            a = k * math.pi / 4
            for q in range(7): box('step', (.026, .19, .014), mb, loc=((r + .012 + q * .024) * math.cos(a), (r + .012 + q * .024) * math.sin(a), z - .008 - q * .0125), rot=(0, 0, a))
            for s in (-1, 1): box('side', (.19, .012, .02), mb, loc=((r + .085) * math.cos(a) - s * .10 * math.sin(a), (r + .085) * math.sin(a) + s * .10 * math.cos(a), z - .036), rot=(0, .47, a))
    plane('ground', 16, pv, loc=(0, 0, -.05))
    ppl = [mat('p%d' % i, base=c, rough=.8) for i, c in enumerate(((.60, .03, .03), (.05, .10, .30), (.80, .78, .72), (.03, .03, .035), (.75, .45, .08), (.10, .30, .24), (.75, .30, .35)))]; hair = mat('hair', base=(.012, .010, .010), rough=.5)
    for k in range(230):
        a = rng.uniform(0, 6.283); q = rng.uniform(1.06, 2.75); z = next((.20 - i * .085 for i, r in enumerate(rad) if q < r - .05), -.05)
        if any(abs(q - r) < .06 for r in rad): continue
        x, y = q * math.cos(a), q * math.sin(a); lathe('b', [(0, .040), (.005, .039), (.0072, .034), (.0060, .018), (.0048, 0)], rng.choice(ppl), 8, loc=(x, y, z), rot=(0, 0, rng.uniform(0, 6)), scale=(1.35, .8, 1)); ball('h', .0046, hair, 8, loc=(x, y, z + .043))
    sun((.60, -.50, -.44), 4.8, .010, 4700); world(color=(.32, .48, .80), strength=.55)

@shot(spp=64, scale=1.0, n=1)
def caisson(N):
    cam('top', r=1, lens=42, z0=0); pad(120)
    # 仰望藻井：机位朝下看一口往下沉的井，等于抬头往上看
    red = mat('red', lambda n: n.bsdf(base=n.mix((.30, .018, .010), (.14, .008, .006), n.noise(None, 7, 4)), rough=.35, coat=.4, coatr=.15)); gold = mat('gold', lambda n: n.bsdf(base=n.mix((1.0, .60, .17), (.55, .27, .07), n.noise(None, 16, 5, .65).step(.45, .7)), metal=1, rough=n.noise(None, 9, 3) * .2 + .22)); blue = mat('blue', lambda n: n.bsdf(base=n.mix((.012, .075, .20), (.02, .16, .17), n.noise(None, 6, 3)), rough=.4, coat=.3)); grn = mat('grn', base=(.02, .16, .10), rough=.4, coat=.3); dk = mat('dk', base=(.03, .012, .010), rough=.6)
    K, L = 18, 14
    lathe('shell', [(1.0 - .84 * t, -.02 - 1.25 * t ** .8) for t in np.linspace(0, 1, 40)] + [(0, -1.30)], dk, 200)
    def cube(m, name): return box(name, (1, 1, 1), m, .06, loc=(0, 0, 60))
    cb = {n: cube(m, n) for n, m in (('red', red), ('gold', gold), ('blue', blue), ('grn', grn))}
    for i in range(L):
        t = i / (L - 1); r = .955 - .775 * t; z = -.05 - 1.20 * t ** .82; s = r * 2 * math.pi / K
        for k in range(K):
            a = 2 * math.pi * (k + i * .30) / K; c, q = math.cos(a), math.sin(a); X = Matrix.Translation((r * c, r * q, z)) @ Matrix.Rotation(a + .42, 4, 'Z')
            def put(o, x, y, zz, sx, sy, sz): e = inst(o); e.matrix_world = X @ Matrix.Translation((x * s, y * s, zz * s)) @ Matrix.Diagonal((sx * s, sy * s, sz * s, 1))
            # 一朵斗拱：伸出来的拱、两边的升、顶上的小斗，外沿描金
            put(cb['red'], 0, 0, 0, .74, .16, .13); put(cb['gold'], -.34, 0, .075, .10, .175, .03); put(cb['blue'], .02, 0, .12, .20, .60, .11); put(cb['gold'], .02, 0, .185, .215, .62, .02)
            for y in (-.27, .27): put(cb['grn'], .02, y, .235, .17, .15, .10); put(cb['gold'], .02, y, .292, .18, .16, .018)
            put(cb['red'], .02, 0, .24, .15, .14, .11); put(cb['gold'], .02, 0, .30, .16, .15, .02)
    # 井心：一颗明珠和一圈莲瓣
    lathe('cen', [(0, -1.235), (.15, -1.235), (.165, -1.20), (.18, -1.20), (.185, -1.25)], gold, 128); pv, pf, _ = grid(10, 9, 0, 1, -1, 1); u, w = pv[:, 0], pv[:, 1]; wd = np.sin(np.pi * np.clip(u * .9 + .06, 0, 1)) ** .7 * .030; pt = mesh('pt', np.stack([.05 + u * .085, w * wd, .02 * np.sin(u * 3.1) - .012 * w ** 2], -1), pf, red, loc=(0, 0, 60))
    for k in range(14): inst(pt, (0, 0, -1.215), (0, 0, k * 2 * math.pi / 14))
    ball('pearl', .052, mat('pearl', base=(.95, .85, .62), rough=.1, coat=1, emit=(1, .72, .32), emits=1.6), 48, loc=(0, 0, -1.19))
    # 外框：圆口描金，方井四角彩画
    for r, w in ((1.0, .016), (1.045, .010), (1.10, .020)): ring('rg', r, w, gold, 360, 12, z=.02)
    def pan(n):
        C = .62; x, y, z = n.sep(n.co()); u, v = (x / C + .5).frac() - .5, (y / C + .5).frac() - .5; q = u.abs().max(v.abs()); r = n.math('SQRT', u * u + v * v); a = n.math('ARCTAN2', v, u); g = n.noise(None, 9, 5, .6)
        beam = q.step(.425, .432); line = (1 - ((q - .415).abs() * 110).sat()).max((1 - ((q - .455).abs() * 130).sat())); ringg = (1 - ((r - .315).abs() * 90).sat()).max(1 - ((r - .285).abs() * 130).sat())
        pet = (a * 8).cos() * .5 + .5; flo = (1 - (r - .13 - pet * .10).step(0, .018)) ; fl2 = 1 - (r - .05 - ((a * 8 + math.pi).cos() * .5 + .5) * .045).step(0, .012); core = 1 - r.step(.030, .038); cl = (1 - ((q - .37).abs() * 40).sat()) * ((a * 4).cos() * -.5 + .5).step(.75, .95)
        c = n.mix((.010, .070, .070), (.010, .035, .11), r.step(.30, .32)); c = n.mix(c, (.26, .018, .012), flo * r.lt(.29)); c = n.mix(c, (.012, .10, .085), fl2); c = n.mix(c, (.20, .014, .010), beam); gl = (line.max(ringg).max(core).max(cl).max((flo * (1 - (r - .115 - pet * .10).step(0, .018)) * -1 + flo) * r.lt(.29))).sat() * (g.step(.25, .5) * .5 + .5)
        return n.bsdf(base=n.mix(c, (1, .60, .20), gl), metal=gl, rough=.46, normal=n.bump(gl * .6 + beam * 1.0, .7, .03))
    lathe('pan', [(1.0, .0), (1.05, .0), (3.2, .0)], mat('pan', pan), 200)
    world(color=(.05, .035, .025), strength=1)
    area((-1.9, 1.9, 1.5), 85, .8, 3300, (0, 0, -.7)); area((2.4, -1.8, 1.5), 40, .7, 4600, (0, 0, -.6)); point((0, 0, -.42), 26, kelvin(2900), .16); area((0, 0, 3.2), 45, 1.2, 3600, (0, 0, -1))

@shot(spp=24, scale=.85)
def ink(N):
    cam('top', r=1, lens=85, z0=0)
    prog = lambda f: ease(f, -2.5, N - 2.5) * 1.02
    def paper(n):
        x, y, z = n.sep(n.co()); W_ = 4.8; u = x / W_ + .5; v = (y - (.546 - .5) * 2.7 * 1) / 2.7 + .5; v = (y + (1080 - 590) / 400) / 2.7
        t = n.node('ShaderNodeTexImage', image=bpy.data.images.load(f'{TEX}/ink.png', check_existing=True), extension='CLIP'); t.image.colorspace_settings.name = 'Non-Color'; n.put(n.xyz(u, v, 0), t.inputs[0]); s = n.node('ShaderNodeSeparateColor'); n.put(Sk(n, t.outputs[0]), s.inputs[0]); a, o = Sk(n, s.outputs[0]), Sk(n, s.outputs[1])
        p = value(n, prog, N, 'p'); shown = (a * 1.18).step(.0, .93) * (p - o).step(-.002, .004); fresh = shown * (1 - (p - o).step(.0, .42))
        fib = n.noise(n.map(n.co(), scale=(1, 7, 1)), 26, 5, .7); cl = n.noise(None, 3, 5, .6); b = n.mix((.80, .755, .665), (.90, .865, .79), fib * .6 + cl * .4); b = n.mix(b, (.60, .50, .34), n.noise(n.map(n.co(), scale=(1, 3, 1)), 60, 2).step(.70, .76) * .30)
        c = n.mix(b, (.0010, .0010, .0014), shown); return n.bsdf(base=c, rough=n.lerp(.92, .22, fresh), spec=(1 - shown) * .2 + fresh * .22 + .01, normal=n.bump(fib + shown * -.4, .22, .006))
    v, f, uv = grid(200, 120, -4, 4, -2.6, 2.6); v[:, 2] = .012 * np.sin(v[:, 0] * 1.7 + 1) * np.sin(v[:, 1] * 2.1); mesh('paper', v, f, mat('paper', paper))
    # 毛笔：笔肚蘸满墨，笔杆往外斜
    e = link(bpy.data.objects.new('br', None)); e2 = link(bpy.data.objects.new('br2', None)); e2.parent = e
    hair = mat('hair', lambda n: n.bsdf(base=n.mix((.012, .011, .012), (.30, .22, .13), n.maprange(n.sep(n.co())[2], .26, .44, 0, 1)), rough=.22, coat=.6, coatr=.12, normal=n.bump((n.polar()[1] * 90).sin(), .5, .008))); bam = phmat('bam', 'bamboo_veneer', scale=1.0, val=.85, coat=.5, tint=(1, .82, .60)); horn = mat('horn', base=(.02, .015, .012), rough=.15, coat=1)
    h = lathe('h', smoothprof([(.004, .0), (.030, .035), (.062, .11), (.078, .21), (.072, .32), (.064, .43)], 8), hair, 48); hn = lathe('hn', smoothprof([(.066, .42), (.074, .44), (.078, .52), (.066, .60)], 6), horn, 48); st = tube('st', [(0, 0, z) for z in np.linspace(.58, 3.4, 12)], .058, bam, 32); tp = lathe('tp', smoothprof([(.058, 3.38), (.066, 3.42), (.05, 3.52), (0, 3.55)], 6), horn, 40)
    for o in (h, hn, st, tp): o.parent = e2
    e2.rotation_euler = (0, .50, 0)                   # 往圆外侧倒
    a0 = math.radians(118)
    def pos(f): a = a0 - min(1, prog(f)) * 2 * math.pi; lift = max(0, prog(f) - 1) * 6; return a, (1.0 * math.cos(a), 1.0 * math.sin(a), .004 + lift)
    anim(e, 'location', lambda f: pos(f)[1], N); anim(e, 'rotation_euler', lambda f: (0, 0, pos(f)[0] - .5), N)
    # 砚台和镇纸压在边上
    sl = mat('sl', lambda n: n.bsdf(base=n.mix((.016, .016, .018), (.04, .038, .04), n.noise(None, 8, 5)), rough=.35, spec=.5, normal=n.bump(n.noise(None, 40, 3), .1, .01)))
    lathe('yan', smoothprof([(0, .06), (.30, .06), (.36, .09), (.40, .16), (.47, .165), (.50, .14), (.50, 0)], 8), sl, 128, loc=(-1.98, 1.08, 0)); lathe('mo', [(0, .078), (.325, .078)], mat('mo', base=(.004, .004, .005), rough=.02, coat=1), 90, loc=(-1.98, 1.08, 0))
    box('zhen', (.17, 1.55, .13), phmat('zz', 'rosewood_veneer1', scale=1.0, val=.8, coat=.6), .02, loc=(2.06, -.32, .065), rot=(0, 0, .05))
    world(hdri='studio_kominka_02', strength=.55); area((-3.4, 2.6, 2.6), 250, 1.2, 5000, (0, 0, 0)); area((3, 1, 4), 30, 2, 7500, (0, 0, 0)); blur(.16)

@shot(spp=48, scale=1.0, n=1, alpha=True)
def port(N):
    """空间站的舷窗框，窗里透明，地球在合成时放进去。"""
    cam('front', r=1, lens=60, z0=0)
    al = lambda c, r_: mat('al', lambda n: n.bsdf(base=n.mix(c, tuple(x * .55 for x in c), n.noise(None, 5, 6, .65).step(.45, .8) * .5), metal=.85, rough=n.noise(None, 14, 4) * .22 + r_, normal=n.bump(n.noise(n.map(n.co(), scale=(1, 1, 30)), 9, 3), .08, .004)))
    m1 = al((.50, .52, .55), .24); m2 = al((.16, .17, .19), .38)
    def rot(o): o.rotation_euler = (math.pi / 2, 0, 0); return o
    rot(lathe('r1', smoothprof([(1.0, -.42), (1.0, -.10), (1.015, -.02), (1.05, .0)], 6).tolist() + [(1.12, .0), (1.13, .03), (1.22, .03), (1.24, .0)], m1, 360)); rot(lathe('r2', [(1.24, -.05), (1.26, .06), (1.42, .06), (1.45, .03), (1.46, -.06)], m2, 360)); rot(lathe('gl', [(1.0, -.12), (.985, -.13), (.985, -.20), (1.0, -.21)], m2, 360))
    bolt = lathe('bolt', [(0, .022), (.018, .022), (.026, .016), (.026, 0)], m1, 6); bolt.location = (0, 50, 0); bolt.rotation_euler = (math.pi / 2, 0, 0)
    for k in range(24): a = 2 * math.pi * (k + .5) / 24; inst(bolt, (1.34 * math.cos(a), -.06, 1.34 * math.sin(a)), (math.pi / 2, a, 0), 1.15); a += math.pi / 24; inst(bolt, (1.175 * math.cos(a), -.03, 1.175 * math.sin(a)), (math.pi / 2, a, 0), .62)
    # 舱壁：软包和扎带
    def wall(n):
        x, y, z = n.sep(n.co()); q = ((x * 1.15 + .5).frac() - .5).abs().max(((z * 1.15 + .35).frac() - .5).abs()); puff = 1 - q.step(.36, .5); f = n.noise(None, 90, 2) * .2
        return n.bsdf(base=n.mix((.42, .45, .47), (.60, .63, .64), puff), rough=.75, sheen=.2, normal=n.bump(puff + f * .2, .9, .09))
    v, f, uv = grid(4, 4, -4, 4, -3, 3); V = np.stack([v[:, 0], np.full(len(v), .03), v[:, 1]], -1); th = np.linspace(0, 2 * np.pi, 200, endpoint=False); O = np.concatenate([np.stack([1.44 * np.cos(th), 0 * th + .03, 1.44 * np.sin(th)], -1), np.stack([4 * np.cos(th), 0 * th + .03, 4 * np.sin(th)], -1)]); i = np.arange(200); mesh('wall', O, np.stack([i, (i + 1) % 200, (i + 1) % 200 + 200, i + 200], -1), mat('wall', wall))
    hr = mat('hr', base=(.03, .11, .32), rough=.35, coat=.5)
    for s in (-1, 1):
        x = s * 1.95; tube('hand', smoothprof([(0, -.62), (-.22, -.58), (-.24, -.5), (-.24, .5), (-.22, .58), (0, .62)], 8) @ np.array([[0, 1, 0], [0, 0, 1]]) + np.array([x, 0, -.05]), .040, hr, 16)
    # 一个红色的中国结飘在窗前
    red = mat('red', lambda n: n.bsdf(base=(.62, .012, .012), rough=.42, sheen=.6, normal=n.bump((n.sep(n.co())[0] * 160 + n.sep(n.co())[2] * 160).sin(), .4, .004))); e = link(bpy.data.objects.new('knot', None)); s = .30; P = []
    for k in range(4):
        for t in np.linspace(-1, 1, 14): q = -1 + 2 * (k + .5) / 4; P.append((t * 1.0 + 0, .05 * math.cos(t * math.pi * 4 + k * math.pi), q) if k % 2 == 0 else (-t * 1.0, .05 * math.cos(t * math.pi * 4 + k * math.pi), q))
    a = np.array(P); w1 = tube('w1', smoothprof(a[:, [0, 2]], 3) @ np.array([[1, 0, 0], [0, 0, 1]]), .11, red, 10); w2 = tube('w2', smoothprof(a[:, [2, 0]], 3) @ np.array([[1, 0, 0], [0, 0, 1]]) + np.array([0, .10, 0]), .11, red, 10); w1.parent = w2.parent = e
    for sx, sz in ((1, 1), (-1, 1), (1, -1), (-1, -1)): t = np.linspace(0, 2 * np.pi, 30); o = tube('lp', np.stack([sx * (1.0 + .20 * (1 - np.cos(t)) * .8), .03 * np.sin(t), sz * (.75) + .30 * np.sin(t)], -1), .085, red, 10, closed=True); o.parent = e
    e.rotation_euler = (0, math.pi / 4, 0); e.scale = (.155,) * 3; e.location = (-.46, -.55, -.40)
    q = R(2)
    for k in range(70): a = q.uniform(-1, 1); L = q.uniform(.85, 1.05); tube('ts', [(-.46 + .012 * a + a * .10 * t + .06 * math.sin(t * 2.2), -.55 + q.uniform(-.02, .02) * t, -.40 - .26 - t * .46 * L) for t in np.linspace(0, 1, 7)], .0048, red, 4)
    tube('str', [(-.46 + .10 * math.sin(t * 3), -.55, -.40 + .24 + t * .34) for t in np.linspace(0, 1, 12)], .014, red, 8)
    world(color=(.05, .055, .065), strength=1); area((-3.2, -4, 3.0), 170, 1.8, 6200, (0, 0, 0)); area((.3, 2.4, -.8), 26, 2.2, (.45, .68, 1.0), (0, 0, 0)); area((3.5, -3, -1), 40, 1, 3300, (0, 0, 0))

@shot(spp=28, scale=.85)
def harvest(N):
    cam('top', r=1, lens=85, z0=.15, dof=0, fstop=3.2); rng = R(9)
    bam = phmat('bam', 'bamboo_veneer', scale=1.0, val=.95, tint=(1, .86, .62))
    def weave(n):
        x, y, z = n.sep(n.co()); a = ((x + y) * 9).frac(); b = ((x - y) * 9).frac(); h = (a * math.pi).sin() * .5 + (b * math.pi).sin() * .5; return n.bsdf(base=n.mix((.30, .17, .06), (.72, .50, .25), h), rough=.6, normal=n.bump(h, .9, .02))
    wv = mat('weave', weave)
    def tray(x, y, s): e = link(bpy.data.objects.new('tr', None)); a = lathe('t', [(0, .03), (.93, .03), (.955, .05)], wv, 128); b = lathe('rim', smoothprof([(.94, .02), (.945, .13), (.965, .16), (.99, .155), (1.0, .13), (1.0, .0)], 6), bam, 256); a.parent = b.parent = e; e.location = (x, y, 0); e.scale = (s,) * 3; return e
    tray(0, 0, 1); 
    for k in range(40): a = k * 2 * math.pi / 40; box('tie', (.075, .012, .018), wv, loc=(.972 * math.cos(a), .972 * math.sin(a), .162), rot=(0, 0, a))
    # 辣椒
    def chili(seed, L, bend):
        t = np.linspace(0, 1, 26); r = .040 * np.clip(t / .07, 0, 1) ** .5 * (1 - t ** 2.6) ** .8 + .002; a = bend * t ** 1.4; x = np.cumsum(np.cos(a)) / 26 * L; y = np.cumsum(np.sin(a)) / 26 * L; return np.stack([x - L * .45, y, 0 * t], -1), r
    def chm(n): rd = n.info('Random'); c = n.ramp(rd, [(0, (.33, .006, .004)), (.5, (.56, .014, .006)), (.85, (.70, .045, .008)), (1, (.26, .006, .004))]); return n.bsdf(base=n.mix(c, (.12, .002, .002), n.noise(None, 6, 3).step(.55, .8) * .6), rough=.20, coat=.7, coatr=.07, spec=.5, normal=n.bump(n.noise(n.map(n.co(), scale=(3, 14, 14)), 3, 4), .35, .012))
    cm = mat('chili', chm); gm = mat('stem', base=(.12, .22, .04), rough=.5); proto = []
    for k in range(5): P, r = chili(k, .40 + .05 * k, .5 + .28 * k); o = tube('ch', P, r, cm, 12, loc=(0, 0, -9)); st = tube('st', [P[0] + np.array([-.075 + .02 * k * .3, .015 * k - .03, .0]) , P[0] + np.array([-.03, .0, 0]), P[0] + np.array([.012, 0, 0])], [.006, .008, .026], gm, 8, loc=(0, 0, -9)); proto.append((o, st))
    def put(x, y, z, s=1): 
        p = rng.choice(proto); rz, rx, ry = rng.uniform(0, 6.283), rng.uniform(0, 6.283), rng.uniform(-.22, .22); M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(s, 4); r = []
        for o in p: i = inst(o); i.matrix_world = M; r.append(i)
        return r, M
    n_ = 0
    while n_ < 620:
        a, q = rng.uniform(0, 6.283), math.sqrt(rng.random()) * .795; z = .07 + .19 * rng.random() * (1 - (q / .95) ** 4) + .02; put(q * math.cos(a), q * math.sin(a), z, rng.uniform(.85, 1.1)); n_ += 1
    # 还在往下落的几根
    for k in range(9):
        a, q = rng.uniform(0, 6.283), rng.uniform(0, .6); x, y = q * math.cos(a), q * math.sin(a); r, M = put(x, y, .3); t0 = rng.uniform(1, 11); w = rng.uniform(-.5, .5)
        for i in r:
            i.rotation_mode = 'QUATERNION'
            for f in range(-1, N + 1):
                t = f - t0; z = .27 + (max(0, -t) * .20 + .012 * max(0, -t) ** 2); m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(w * min(0, t), 4, 'Y') @ M.to_3x3().to_4x4(); i.location = m.translation; i.rotation_quaternion = m.to_quaternion(); i.keyframe_insert('location', frame=f); i.keyframe_insert('rotation_quaternion', frame=f)
    # 旁边：玉米、南瓜、黄豆
    kern = lathe('kern', smoothprof([(0, .030), (.020, .026), (.028, .010), (.020, -.02), (0, -.03)], 4), mat('kn', lambda n: n.bsdf(base=n.ramp(n.info('Random'), [(0, (.80, .36, .02)), (.6, (.92, .54, .05)), (1, (.95, .68, .16))]), rough=.3, coat=.4, sss=.1, ssss=.02)), 10); kern.location = (0, 0, -9)
    tray(-2.12, .55, 1.02)
    for k in range(1500): a, q = rng.uniform(0, 6.283), math.sqrt(rng.random()) * .87; inst(kern, (-2.12 + q * math.cos(a), .55 + q * math.sin(a), .06 + rng.random() * .06), (rng.uniform(0, 6), rng.uniform(0, 6), 0), rng.uniform(.9, 1.25))
    pk = mat('pk', lambda n: n.bsdf(base=n.mix((.84, .25, .02), (.62, .13, .015), ((n.polar()[1] * 11).frac() - .5).abs().step(.34, .5) * .8 + n.noise(None, 5, 5).step(.55, .8) * .3), rough=.32, coat=.35, coatr=.15))
    def pumpkin(x, y, s, rz):
        o = lathe('pk', smoothprof([(0, .30), (.10, .33), (.34, .36), (.56, .20), (.60, -.02), (.50, -.22), (0, -.3)], 8), pk, 220, fn=lambda R_, T, Z: (R_ * (1 - .10 * np.abs(np.cos(T * 5.5)) ** 6), T, Z)); o.location = (x, y, .28 * s); o.scale = (s,) * 3; o.rotation_euler = (.1, .08, rz)
        st = tube('ps', [(0, 0, .28), (.01, .01, .40), (.06, .03, .47), (.13, .04, .50)], [.075, .045, .038, .045], mat('pst', base=(.20, .17, .07), rough=.8), 10); st.parent = o
    pumpkin(1.72, .92, .86, .3); pumpkin(1.98, -.30, .72, 1.2); pumpkin(1.52, -1.12, .62, 2.0); pumpkin(2.45, .40, .6, .5)
    # 玉米棒
    cob = link(bpy.data.objects.new('cob', None)); 
    def corn(x, y, rz, s=1):
        e = link(bpy.data.objects.new('cob', None)); c = lathe('cb', smoothprof([(0, .42), (.05, .38), (.075, .2), (.082, -.1), (.075, -.36), (0, -.4)], 5), bpy.data.materials['kn'], 24); c.parent = e
        for i in range(25):
            z = -.36 + i * .030; r = .088 * (1 - max(0, (z - .1) / .36) ** 2 * .6)
            for k in range(14): a = 2 * math.pi * (k + .0) / 14; o = inst(kern, (r * math.cos(a), r * math.sin(a), z), (0, math.pi / 2, a), (.62, .62, .62)); o.parent = e
        e.location = (x, y, .10); e.rotation_euler = (math.pi / 2, 0, rz); e.scale = (s,) * 3
    for x, y, rz in ((-1.55, -.92, .9), (-1.92, -.98, 1.25), (-1.28, -1.12, .55), (-2.28, -.90, 1.7)): corn(x, y, rz, 1.1)
    plane('floor', 12, phmat('fl', 'old_planks_02', scale=.30, val=.62, rot=math.pi / 2, tint=(1, .88, .72), bump=.03)); sun((.52, -.46, -.62), 4.2, .012, 4500); world(color=(.36, .50, .75), strength=.45); blur(.4)
