# 第一段后半：文物和手艺（每个 12 帧）
from lib import *
from sc_a import silk, disc_uv, chops
R = random.Random

def sweep(N, a, b, energy, size, color, z=2.2, target=(0, 0, 0), size_y=None):
    """一盏从 a 滑到 b 的灯，扫过表面。"""
    o = area((*a, z), energy, size, color, target, size_y=size_y); o.rotation_mode = 'QUATERNION'
    for f in range(-1, N + 1):
        t = f / max(1, N - 1); p = Vector((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)); o.location = p; o.keyframe_insert('location', frame=f)
        o.rotation_quaternion = (Vector(target) - p).to_track_quat('-Z', 'Y'); o.keyframe_insert('rotation_quaternion', frame=f)
    return o

@shot(spp=32, scale=.85)
def mirror(N):
    cam('top', r=1, lens=100, z0=.09, dof=0, fstop=2)
    silk('silk', (.235, .004, .010), (6.4, 4.2), amp=.24, freq=1.7, seed=6, flat=.98, sub=560, rough=.30, sheen=.12)
    def f(n):
        x, y, z = n.sep(n.co()); r = n.math('SQRT', x * x + y * y + 1e-6); k = n.math('MINIMUM', 1, (1.93 - r) / r); uv = n.xyz(x * k * .49 + .5, y * k * .49 + .5, 0)      # 照片最边上露着白底：r 超过 .965 的地方往回对折着取色
        c = n.img(f'{TEX}/mirror.jpg', uv, ext='EXTEND'); l = n.bw(c)
        metal = l.step(.10, .34); r_ = n.noise(None, 26, 4, .6)
        c2 = n.mix(n.hsv(c, s=.9, v=.9), n.hsv(c, s=1.45, v=1.7), metal)
        return n.bsdf(base=c2, metal=n.lerp(.35, 1, metal), rough=n.lerp(.52, .24, metal) + r_ * .1, normal=n.bump(l, .55, .016), spec=.4)
    prof = [(0, .055), (.86, .055), (.90, .06), (.93, .082), (.96, .09), (.99, .088), (1.0, .075), (1.0, .0), (.97, -.02)]
    lathe('mirror', smoothprof(prof, 6), mat('mir', f), 256)
    # 背面的钮
    lathe('knob', smoothprof([(0, .125), (.05, .118), (.085, .09), (.095, .055)], 8), mat('kn', lambda n: n.bsdf(base=n.mix((.46, .36, .22), (.16, .17, .11), n.noise(None, 22, 5, .65).step(.42, .62)), metal=.85, rough=.42)), 48)
    cord = mat('cord', lambda n: n.bsdf(base=(.42, .008, .012), rough=.55, sheen=.7, normal=n.bump((n.sep(n.co())[0] * 60 + n.sep(n.co())[1] * 60).sin(), .5, .01)))
    t = np.linspace(0, 1, 60)
    tube('c1', np.stack([.09 + 1.75 * t + .05 * np.sin(t * 9), -.02 - 1.15 * t ** 1.4 + .10 * np.sin(t * 7), .10 + .06 * np.exp(-((t - .5) / .2) ** 2) + .03 * np.sin(t * 5)], -1), .017, cord, 12)
    tube('c2', np.stack([.09 + 1.62 * t + .04 * np.sin(t * 8 + 1), -.05 - 1.35 * t ** 1.2 + .08 * np.sin(t * 6 + 2), .10 + .06 * np.exp(-((t - .5) / .2) ** 2) + .03 * np.sin(t * 5 + 1)], -1), .017, cord, 12)
    world(hdri='brown_photostudio_02', strength=.16)
    sweep(N, (-3.4, 1.6), (1.6, 2.9), 330, .55, 4700, 2.0, size_y=2.2); area((3.2, -1.6, 2.6), 26, 1.6, 7500, (0, 0, 0))

@shot(spp=40, scale=.8)
def bi(N):
    cam('top', r=1, lens=100, z0=.05, dof=0, fstop=2)
    def f(n):
        uv, x, y, z = disc_uv(n); c = n.img(f'{TEX}/bi.jpg', uv, ext='EXTEND'); l = n.bw(c); r, th = n.polar()
        cl = n.noise(n.map(n.co(), scale=(1, 1.6, 1)), 1.7, 6, .62, 1.2); ve = n.noise(None, 5, 5, .65, 2.0)
        tr = n.mix((.10, .42, .19), (.62, .86, .40), cl.step(.3, .72)); tr = n.mix(tr, (.75, .42, .13), ve.step(.62, .78) * .55)
        light = l.step(.16, .62) * 1.0 + .10; edge = n.maprange(r, .30, .98, 1.25, .62)
        nn = n.bump(l, .8, .022)
        b = n.bsdf(base=n.mix((.10, .20, .11), n.hsv(c, s=1.5, v=.9), .5), rough=.16, spec=.6, coat=.6, coatr=.06, normal=nn)
        glow = n.emit(tr, light * edge * value(n, lambda q: .55 + .45 * ease(q, -2, 6), N) * 1.25)
        return n.adds(b, glow)
    prof = [(.262, -.05), (.262, .035), (.272, .047), (.30, .05), (.955, .05), (.985, .044), (1.0, .03), (1.0, -.05)]
    lathe('bi', prof, mat('jade', f), 256)
    # 光从背后来：孔里一团暖光，边上一圈光晕
    def g(n):
        r, th = n.polar(); a = n.maprange(r, 0, .27, 1, .55, smooth=True); halo = n.math('EXPONENT', (r - 1.0) * -4.2) * r.step(.99, 1.03)
        s = value(n, lambda q: .5 + .5 * ease(q, -2, 6), N); inside = r.lt(.6)
        rays = n.noise(n.xyz(th * 24, r * .6, 0), 1, 3, .6) * .8 + .55
        c = n.mix((1, .70, .34), (1.0, .93, .74), a); e = (inside * a * 2.6 + (1 - inside) * halo * .55 * rays) * s
        return n.emit(c, e)
    plane('glow', 9, mat('glow', g), loc=(0, 0, -.35))
    cord = mat('cord', base=(.55, .02, .015), rough=.5, sheen=.7); t = np.linspace(0, 1, 40)
    tube('cord', np.stack([.0 + .015 * np.sin(t * 40), .12 + 1.5 * t, .06 + .04 * np.sin(t * 3.1)], -1), .02, cord, 12); tube('cord2', np.stack([.035 + .015 * np.sin(t * 40 + 3), .12 + 1.5 * t, .062 + .04 * np.sin(t * 3.1)], -1), .02, cord, 12)
    world(color=(.012, .016, .02), strength=1); sweep(N, (-3.2, 2.4), (.4, 3.2), 60, .7, 6500, 1.7); area((3, -2, 2), 14, 1.2, 3000, (0, 0, 0))

@shot(spp=28, scale=.85)
def lacquer(N):
    cam('top', r=1, lens=100, z0=.15, dof=0, fstop=2)
    silk('linen', (.80, .73, .60), (6.4, 4.2), amp=.05, freq=1.0, seed=14, flat=1.05, sheen=.15, rough=.9, tex='rough_linen', scale=1.6, sub=420)
    def f(n):
        uv, x, y, z = disc_uv(n); c = n.img(f'{TEX}/lacquer.jpg', uv, ext='EXTEND'); l = n.bw(c)
        c2 = n.mix(n.hsv(c, h=.497, s=1.25, v=.95), (.52, .028, .018), .35)
        c2 = n.mix((.07, .006, .005), c2, l.step(.02, .16))
        return n.bsdf(base=c2, rough=.26, coat=.6, coatr=.12, spec=.5, normal=n.bump(l.step(.03, .42), .9, .030))
    prof = smoothprof([(0, .035), (.55, .035), (.72, .05), (.84, .095), (.95, .145), (.985, .15), (1.0, .14), (.97, .10), (.80, .02), (.6, 0)], 8)
    lathe('dish', prof, mat('lac', f), 256)
    lattice('win', 5, 5, 6, 6, .16, loc=(-2.2, 2.2, 2.6), rot=(0, 0, .5)).visible_camera = False
    s = sun((.62, -.50, -.62), 3.6, .02, 4700)
    s.rotation_mode = 'XYZ'; e = tuple(s.rotation_euler); anim(s, 'rotation_euler', lambda q: (e[0] + .010 * q, e[1], e[2] + .014 * q), N)
    # 一枝梅
    br = phmat('br', 'dark_wood', scale=2, val=.5)
    P = np.array([(1.18, 1.62, .06), (1.42, 1.05, .07), (1.40, .52, .06), (1.62, .02, .08), (1.60, -.55, .06), (1.86, -1.35, .07)]); P = smoothprof(P[:, :2], 14)
    pts = np.stack([P[:, 0], P[:, 1], .06 + .02 * np.sin(np.arange(len(P)) * .4)], -1); tube('b', pts, np.linspace(.030, .012, len(pts)), br, 10)
    pet = mat('pet', lambda n: n.bsdf(base=n.mix((.92, .62, .66), (.78, .12, .20), n.maprange(n.sep(n.co())[0], 0, .06, 1, 0)), rough=.5, sss=.2, ssss=.02)); stm = mat('stm', base=(.95, .72, .22), rough=.5); rng = R(2)
    pv, pf, _ = grid(8, 8, 0, 1, -1, 1); pv = pv.copy(); u, w = pv[:, 0].copy(), pv[:, 1].copy(); wd = np.sin(np.pi * np.clip(u * .86 + .1, 0, 1)) ** .7 * .036
    pv = np.stack([u * .075, w * wd, .018 * u ** 2 + .012 * w ** 2], -1); base = mesh('pt', pv, pf, pet, loc=(0, 0, -9))
    def flower(x, y, z, s, tilt=(0, 0)):
        rot = rng.uniform(0, 6); q = Euler((tilt[0], tilt[1], 0)).to_matrix().to_4x4()
        for k in range(5): o = inst(base); o.matrix_world = Matrix.Translation((x, y, z)) @ q @ Matrix.Rotation(rot + k * 1.2566, 4, 'Z') @ Matrix.Rotation(-.25, 4, 'Y') @ Matrix.Scale(s, 4)
        for k in range(12):
            a = k * .5236 + rng.random() * .2; L = .034 * s; v = q @ Vector((math.cos(a) * L, math.sin(a) * L, .024 * s)); ball('st', .0042 * s, stm, 8, loc=Vector((x, y, z)) + v)
    for i in (8, 17, 27, 36, 46, 55, 64):
        if i < len(pts): x, y, z = pts[i]; flower(x + rng.uniform(-.05, .05), y + rng.uniform(-.05, .05), z + .03, rng.uniform(1.0, 1.7), (rng.uniform(-.5, .5), rng.uniform(-.5, .5)))
    world(hdri='brown_photostudio_02', strength=.22)

@shot(spp=36, scale=.8)
def lotus(N):
    cam('top', r=1, lens=90, z0=.03, dof=0, fstop=2.2)
    K = 21; rng = R(4)
    # 荷叶：圆边微微起伏，叶脉从叶心放射
    rr = np.linspace(0, 1, 90); th = np.linspace(0, 2 * np.pi, 360, endpoint=False); A, T = np.meshgrid(rr, th, indexing='ij')
    edge = 1 - .012 * np.sin(T * 5 + .7) - .008 * np.sin(T * 9 + 2) - .004 * np.sin(T * 17)
    Z = .03 + .055 * A ** 2 + .035 * A ** 3 * np.sin(T * 4 + .5) + .022 * A ** 3 * np.sin(T * 7 + 1) - .038 * np.exp(-(A / .16) ** 2)
    vein = np.abs(((T * K / (2 * np.pi)) % 1) - .5) * 2; Z += -.012 * np.clip(1 - (1 - vein) / .10, 0, 1) * np.sin(np.pi * np.clip(A, 0, 1)) ** .5
    V = np.stack([A * edge * np.cos(T), A * edge * np.sin(T), Z], -1).reshape(-1, 3); i = np.arange(90 * 360).reshape(90, 360); j = np.roll(i, -1, 1)
    F = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
    def leaf(n):
        r, t = n.polar(); v = ((t * K).frac() - .5).abs() * 2; main = n.maprange(1 - v, 0, .075 / 1, 1, 0) * n.maprange(r, .9, 1, 1, .2)
        fk = n.noise(n.co(), 3.0, 6, .6); cell = n.voro(n.co(), 26, 'DISTANCE_TO_EDGE'); net = 1 - cell.step(0, .06)
        b = n.ramp(fk, [(.25, (.045, .15, .062)), (.55, (.085, .27, .10)), (.8, (.17, .37, .13))])
        b = n.mix(b, (.36, .52, .20), main * .75); b = n.mix(b, (.19, .38, .15), net * .30); b = n.mix(b, (.42, .50, .18), n.math('EXPONENT', -((r / .055) ** 2)))
        b = n.mix(b, (.30, .30, .08), (r + (fk - .5) * .1).step(.965, 1.0) * .8)
        return n.bsdf(base=b, rough=.42, sheen=.45, sheenr=.4, sheent=(.7, .95, .85), spec=.4, normal=n.bump(net * .3 + main * .8 + n.noise(None, 90, 3) * .25, .4, .012), sss=.06, sssr=(.3, .8, .2), ssss=.02)
    lf = mesh('leaf', V, F, mat('leaf', leaf))
    sm = lambda x, y: .03 + .055 * (x * x + y * y)
    wat = mat('bead', lambda n: n.mixs(n.bsdf(base=(1, 1, 1), rough=0, ior=1.33, trans=1, spec=.7), n.transparent((.86, .95, .88)), n.raypath('Is Shadow Ray')))
    dp = lathe('bead', smoothprof([(0, .62), (.5, .52), (.86, .26), (.98, 0), (.86, -.22), (.5, -.33), (0, -.36)], 8), wat, 48); dp.location = (0, 0, -9)
    for k in range(210):
        a = rng.uniform(0, 6.283); r = math.sqrt(rng.random()) * .95; x, y = r * math.cos(a), r * math.sin(a); s = .006 + .036 * rng.random() ** 4; inst(dp, (x, y, sm(x, y) + s * .28), scale=(s, s, s * .85))
    # 一颗大水珠往叶心滚
    big = inst(dp, scale=1)
    def path(f): t = ease(f, -3, N + 1); return Vector((.62 - .56 * t, .34 - .33 * t, 0))
    def loc(f): p = path(f); return (p.x, p.y, sm(p.x, p.y) + .032 - .03 * math.exp(-(p.length / .16) ** 2))
    anim(big, 'location', loc, N); anim(big, 'scale', lambda f: (.128 + .010 * math.sin(f * .9), .118 - .009 * math.sin(f * .9), .092), N)
    b2 = inst(dp, (-.40, -.36, sm(.4, .36) + .02), scale=(.082, .078, .062)); b3 = inst(dp, (-.52, .28, sm(.52, .28) + .018), scale=(.052, .056, .042))
    # 池水和锦鲤
    def pond(n):
        w = n.noise(n.map(n.co(), scale=(1, 1.5, 1)), 1.6, 3, .5, w=value(n, lambda f: f * .03, N))
        g = n.bsdf(base=(.006, .030, .028), rough=.04, spec=.7, ior=1.33, normal=n.bump(w, .5, .06))
        return n.mixs(g, n.mixs(n.transparent((.60, .74, .68)), n.transparent((.96, 1, .98)), n.raypath('Is Shadow Ray')), .76)      # 光进水不染色，只在看出来的时候偏一点绿，锦鲤才是红白的
    plane('pond', 12, mat('pond', pond), loc=(0, 0, -.02))
    plane('deep', 14, mat('deep', lambda n: n.bsdf(base=n.mix((.004, .022, .020), (.012, .05, .036), n.noise(None, 1.2, 4)), rough=1)), loc=(0, 0, -.9))
    def koi(seed, x, y, rot, s, v, z=-.16):
        # 身子：圆吻、头后最宽，往尾巴收
        t = np.linspace(0, 1, 64) ** 1.6; ph = seed; q_ = np.clip((t - .26) / .74, 0, 1)
        wd = .135 * np.where(t < .26, np.sqrt(np.maximum(0, 1 - np.abs(1 - t / .26) ** 2.3)), 1 - .87 * q_ ** 1.25)
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False); A, T = np.meshgrid(t, a, indexing='ij'); W = np.repeat(wd[:, None], 24, 1)
        mid = lambda k: .055 * np.sin(k * 4.2 + ph) * k
        V = np.stack([.62 - 1.24 * A, mid(A) + W * np.cos(T), W * .82 * np.sin(T)], -1).reshape(-1, 3); i = np.arange(64 * 24).reshape(64, 24); j = np.roll(i, -1, 1)
        def sk(n):
            q = n.noise(n.map(n.co(), loc=(seed * 3.1, 0, 0)), 2.6, 3, .5).step(.47, .52); sc = n.voro(n.co(), 30); X = n.sep(n.co())[0]
            return n.bsdf(base=n.mix((.95, .90, .82), (.92, .13, .015), q), rough=.25, spec=.6, coat=.4, normal=n.bump(sc * X.step(.44, .34), .3, .01), emit=n.mix((.95, .9, .82), (.92, .13, .015), q), emits=.015)
        m = mat('koi', sk); e = link(bpy.data.objects.new('koi', None)); o = mesh('koi', V, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), m); o.parent = e
        ey = mat('eye', base=(.004, .004, .005), rough=.08, coat=1) if 'eye' not in bpy.data.materials else bpy.data.materials['eye']
        for k in (-1, 1): b = ball('eye', .017, ey, 16, loc=(.485, float(mid(.11)) + k * .092, .052)); b.parent = e
        # 鳍：半透明，一根根鳍条，根上带点橘色
        def finm(n, L):
            r, th = n.polar(); ray = ((th * 2 * math.pi * 26).cos() * .5 + .5) * .5 + .5; X = r / L; tip = X.step(.55, 1.02)
            c = n.mix((.95, .38, .12), (.97, .93, .88), X.step(.05, .55)); al = ray * (1 - tip * .75) * .80
            return n.mixs(n.transparent(), n.bsdf(base=c, rough=.35, emit=c, emits=.035), al)
        def fan(x0, y0, a0, L, sp, tail=0, bend=0.):
            g = np.linspace(-1, 1, 33); q = np.linspace(.02, 1, 12); Q, G = np.meshgrid(q, g, indexing='ij')
            R_ = L * ((.62 + .38 * np.abs(G) ** 1.4) if tail else (1 - .30 * np.abs(G - .15) ** 2.2)) * (1 - .035 * np.cos(G * 40) * Q)
            TH = G * sp * (1 - .25 * tail * (1 - Q)) + bend * Q ** 1.5
            P = np.stack([Q * R_ * np.cos(TH), Q * R_ * np.sin(TH), .018 * np.sin(G * 9 + ph) * Q], -1).reshape(-1, 3); ii = np.arange(12 * 33).reshape(12, 33)
            oo = mesh('fin', P, np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4), mat('fin', lambda n: finm(n, L)), loc=(x0, y0, 0), rot=(0, 0, a0)); oo.parent = e
        ye = float(mid(1.0)); fan(-.60, ye, math.pi + .25 * math.cos(4.2 + ph), .46, .46, 1, .22 * math.sin(ph * 2 + 1))
        fan(.27, float(mid(.28)) + .115, 2.20, .27, .50); fan(.27, float(mid(.28)) - .115, -2.20, .27, .50); fan(-.12, float(mid(.6)) + .075, 2.45, .13, .40); fan(-.12, float(mid(.6)) - .075, -2.45, .13, .40)
        # 背鳍倒向一边，贴着脊背
        u = np.linspace(0, 1, 24); xb = .62 - 1.24 * (.34 + .34 * u); yb = mid(.34 + .34 * u); hb = .050 * np.sin(np.pi * u ** .7) ** .6
        P = np.concatenate([np.stack([xb, yb, np.interp(.34 + .34 * u, t, wd) * .82 + .004], -1), np.stack([xb - .03, yb + hb, np.interp(.34 + .34 * u, t, wd) * .82 + .012], -1)]); ii = np.arange(48).reshape(2, 24)
        oo = mesh('dors', P, np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4), mat('dors', lambda n: n.mixs(n.transparent(), n.bsdf(base=(.96, .86, .78), rough=.35), ((n.sep(n.co())[0] * 150).sin() * .5 + .5) * .35 + .35))); oo.parent = e
        e.scale = (s,) * 3; e.rotation_euler = (0, 0, rot); anim(e, 'location', lambda f: (x + math.cos(rot) * v * f, y + math.sin(rot) * v * f, z), N)
    koi(1, 1.35, -.72, 1.95, .62, .016); koi(2.4, -1.62, .55, -.65, .55, .014, -.2); koi(4, -1.25, -1.05, .35, .46, .014, -.26)
    # 边上半张叶子和一朵粉荷花
    o = inst(lf, (2.02, 1.30, -.01), (0, 0, 1), .72); inst(lf, (-2.25, -1.02, -.015), (0, 0, 2.2), .60); inst(lf, (-2.0, 1.62, -.012), (0, 0, 4), .50)
    pet = mat('lp', lambda n: n.bsdf(base=n.ramp(n.sep(n.co())[0] / .42, [(0, (.93, .80, .62)), (.35, (.95, .68, .72)), (1, (.90, .20, .38))]), rough=.45, sss=.25, sssr=(1, .5, .5), ssss=.03))
    pv, pf, _ = grid(14, 9, 0, 1, -1, 1); u, w = pv[:, 0].copy(), pv[:, 1].copy(); wd = np.sin(np.pi * np.clip(u, 0, 1) ** .8) ** .75 * .115
    P0 = np.stack([u * .42, w * wd, .10 * u ** 2 * 1.2 + .28 * (w * wd) ** 2 / .1], -1); bp = mesh('lpet', P0, pf, pet, loc=(0, 0, -9)); c0 = Vector((1.60, -.98, .10))
    for ly, (n_, ti, s) in enumerate(((9, -.12, 1.0), (8, -.52, .92), (6, -.95, .78))):
        for k in range(n_):
            o = inst(bp); o.matrix_world = Matrix.Translation(c0 + Vector((0, 0, ly * .03))) @ Matrix.Rotation(k * 2 * math.pi / n_ + ly * .37, 4, 'Z') @ Matrix.Rotation(ti, 4, 'Y') @ Matrix.Scale(s, 4)
    lathe('pod', smoothprof([(0, .20), (.07, .20), (.085, .18), (.05, .05)], 6), mat('pod', base=(.72, .66, .12), rough=.6), 40, loc=c0)
    for k in range(60): a = rng.uniform(0, 6.28); q = rng.uniform(.09, .15); ball('s', .008, mat('sm', base=(.95, .75, .2), rough=.6) if k == 0 else bpy.data.materials['sm'], 8, loc=c0 + Vector((q * math.cos(a), q * math.sin(a), .16)))
    world(hdri='chinese_garden', strength=.22); area((-3, 2.6, 2.8), 230, .9, 5600, (0, 0, 0)); area((3, 2, 3), 40, 2, 9000, (0, 0, 0))

@shot(spp=28, scale=.85)
def roundel(N):
    cam('top', r=1, lens=100, z0=.10, dof=0, fstop=2)
    # 绣布：绷子里绷平，外面松着
    def cl(n):
        x, y, z = n.sep(n.co()); r, th = n.polar(); uv = n.xyz(x * .49 / .955 + .5, y * .49 / .955 + .5, 0)
        c = n.img(f'{TEX}/roundel.jpg', uv, ext='EXTEND'); l = n.bw(c)
        t = n.map(n.co(), scale=5); si = n.img(f'{PH}/crepe_satin/diff.jpg', t); out = n.mix((.004, .008, .034), (.012, .022, .075), n.bw(si))
        inn = n.hsv(c, s=1.30, v=1.10); k = r.lt(.945); st = ((x * 1.7 + y) * 210).sin() * .5 + ((x - y * 1.4) * 190).sin() * .5
        b = n.mix(out, inn, k)
        return n.bsdf(base=b, rough=n.lerp(.5, .38, k), sheen=n.lerp(.06, .35, k), sheent=(.6, .6, .8), aniso=.5, spec=.4, normal=n.bump((l + st * .16) * k + n.bw(si) * (1 - k) * .4, .8, .012))
    v, f, uv = grid(420, 270, -3.2, 3.2, -2.05, 2.05); r = np.hypot(v[:, 0], v[:, 1]); th = np.arctan2(v[:, 1], v[:, 0]); k = np.clip((r - 1.02) / .5, 0, 1); k = k * k * (3 - 2 * k)
    fold = (1 - np.abs(np.sin(th * 7 + .8 * np.sin(r * 2.2) + .6 * np.sin(th * 3)))) ** 1.6 * .20 + .10 * np.sin(v[:, 0] * 1.9 + 1) * np.sin(v[:, 1] * 2.3)
    v[:, 2] = np.where(r < 1.0, .062, 0) * (1 - k) + k * (fold - .02) + .062 * (r >= 1.0) * (1 - k)
    mesh('cloth', v, f, mat('cloth', cl))
    bam = phmat('bam', 'bamboo_veneer', scale=1.2, val=1.05, coat=.5, coatr=.15, proj='BOX')
    lathe('in', [(.945, .02), (.945, .092), (.950, .10), (.968, .10), (.972, .094), (.972, .02)], bam, 256)
    a0 = math.radians(98); g = .035
    lathe('outr', [(.976, -.01), (.976, .092), (.980, .102), (.998, .102), (1.004, .094), (1.004, -.01)], bam, 256, a0=a0, a1=a0 + 2 * math.pi - g * 2)
    br = mat('br', base=(.85, .58, .24), metal=1, rough=.25)
    for s in (0, 1): am = a0 + (.0 if s == 0 else -2 * g); box('lug', (.075, .05, .10), br, .008, loc=(1.035 * math.cos(am), 1.035 * math.sin(am), .055), rot=(0, 0, am))
    ac = a0 - g; c = Vector((1.05 * math.cos(ac), 1.05 * math.sin(ac), .06)); tv = Vector((-math.sin(ac), math.cos(ac), 0)); tube('screw', [c + tv * t for t in np.linspace(-.10, .12, 6)], .013, br, 14); tube('nut', [c + tv * t for t in np.linspace(.10, .15, 4)], .036, br, 6)
    # 针和金线：针往上提
    st = mat('ndl', base=(.9, .9, .92), metal=1, rough=.28, emit=(1, 1, 1), emits=.12); th_m = mat('thr', base=(.95, .62, .10), rough=.35, sheen=.4, metal=.35)
    e = link(bpy.data.objects.new('needle', None)); q = np.linspace(0, .52, 20); nd = tube('ndl', np.stack([q * .62, -q * .55, q * .62], -1), np.interp(q, [0, .06, .45, .52], [.0008, .0052, .0062, .004]), st, 10); nd.parent = e
    base = Vector((.18, -.30, .068)); anim(e, 'location', lambda f_: base + Vector((.62, -.55, .62)) * (.02 + .012 * f_), N)
    P = smoothprof([(.18, -.30), (.42, -.62), (.95, -.72), (1.32, -.42), (1.58, -.62), (1.72, -1.02)], 14); z = np.interp(np.linspace(0, 1, len(P)), [0, .15, .4, .55, .8, 1], [.066, .22, .16, .13, .10, .12]); tube('thread', np.stack([P[:, 0], P[:, 1], z], -1), .0062, th_m, 8)
    # 线轴
    for (x, y, rz, col) in ((1.78, -1.02, .5, (.95, .62, .10)), (1.95, .62, -.4, (.72, .03, .05)), (-1.85, -.86, 1.0, (.06, .42, .36))):
        e2 = link(bpy.data.objects.new('sp', None)); w = lathe('wood', [(0, .20), (.13, .20), (.13, .16), (.05, .15), (.05, -.15), (.13, -.16), (.13, -.20), (0, -.20)], bam, 48); w.parent = e2
        tm = mat('tm', lambda n: n.bsdf(base=col, rough=.35, sheen=.5, aniso=.6, normal=n.bump((n.sep(n.co())[2] * 420).sin(), .6, .006))); t = lathe('th', [(.05, .145), (.108, .135), (.112, 0), (.108, -.135), (.05, -.145)], tm, 64); t.parent = e2; e2.location = (x, y, .20); e2.rotation_euler = (math.pi / 2, 0, rz)
    world(hdri='brown_photostudio_02', strength=.20); sweep(N, (-3.3, .8), (-1.5, 3.0), 250, .7, 4900, 2.1); area((3, -2, 3), 30, 2, 7000, (0, 0, 0))

@shot(spp=28, scale=.8)
def tile(N):
    cam('front', r=1, lens=75, z0=0, dof=0, fstop=1.6)
    def gl(n):
        x, y, z = n.sep(n.co()); uv = n.xyz(x * .49 + .5, y * .49 + .5, 0); c = n.img(f'{TEX}/tile.jpg', uv, ext='EXTEND'); l = n.bw(c)
        return n.bsdf(base=n.hsv(c, s=1.25, v=1.05), rough=.18, coat=.7, coatr=.05, spec=.5, normal=n.bump(l, .9, .035))
    face = lathe('face', smoothprof([(0, .0), (.80, .0), (.86, .015), (.90, .05), (.97, .06), (1.0, .04), (1.0, -.10)], 8), mat('tile', gl), 200); face.rotation_euler = (math.pi / 2, 0, 0)
    def yl(t0, seed):
        """黄琉璃。t0 越小，积的雪越多：筒瓦上只有星星点点，瓦沟里铺着一层。"""
        def f(n):
            k = n.noise(None, 3.5, 6, .65); d = n.noise(None, 22, 4, .6); q = n.map(n.co(), loc=(seed, 0, 0)); s = n.noise(q, 1.0, 5, .55) * .86 + n.noise(q, 11, 5, .7) * .14
            b = n.ramp(k, [(.3, (.42, .17, .02)), (.5, (.78, .42, .045)), (.75, (.90, .60, .10))]); b = n.mix(b, (.12, .07, .03), d.step(.60, .75) * .5); m = s.step(t0, t0 + .10); gr = n.noise(None, 90, 4, .7)
            return n.bsdf(base=n.mix(b, (.93, .95, .98), m), rough=n.lerp(.2, .9, m), coat=(1 - m) * .7, coatr=.06, sss=m * .15, sssr=(.6, .8, 1), ssss=.04, normal=n.bump(k * .3 + d * .1 + s.step(t0 - .02, t0 + .22) * 1.4 + gr * m * .25, .9, .05))
        return mat('yl%d' % seed, f)
    ylm = yl(.66, 3); yb = yl(.40, 9); D = 2.62
    def dig(n):
        x, y, z = n.sep(n.co()); u = (x / D).frac() - .5; w = z + .98; a = n.math('ARCTAN2', w, u * D); r = n.math('SQRT', (u * D) ** 2 + w * w)
        orn = ((a * 5).cos() * .5 + .5) * n.maprange(r, .26, .20, 0, 1) * n.maprange(r, .05, .09, 0, 1) + (1 - ((r - .30) * 30).abs()).sat() * .8 + (1 - (r * 16)).sat()
        k = n.noise(None, 3.5, 6, .65); b = n.mix(n.ramp(k, [(.3, (.42, .17, .02)), (.5, (.74, .38, .04)), (.75, (.86, .55, .09))]), (.30, .11, .015), (1 - orn).sat() * .45)
        return n.bsdf(base=b, rough=.2, coat=.7, coatr=.06, normal=n.bump(orn, .9, .05))
    dim = mat('di', dig)
    for s in (-1, 1, -2, 2):
        o = inst(face, (s * D, 0, 0), (math.pi / 2, (.12, -.2, .3, 0)[s % 4], 0))
    # 筒瓦、板瓦、滴水。瓦当厚到 y=.10，板瓦和滴水的前沿要退到它后面，不然两个尖角会戳到瓦当前面来
    for s in range(-2, 3):
        th = np.linspace(-.05, math.pi + .05, 40); ys = np.linspace(0, 9, 60); T, Y = np.meshgrid(th, ys); r = 1.0 + .03 * (np.floor(Y / 1.8) % 2) * 0 - .04 * ((Y / 1.8) % 1)
        V = np.stack([s * D + r * np.cos(T), Y, r * np.sin(T) + Y * .42], -1).reshape(-1, 3); i = np.arange(60 * 40).reshape(60, 40)
        mesh('tong', V, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), ylm)
    for s in range(-2, 2):
        cx = (s + .5) * D; u = np.linspace(-1, 1, 41); ys = np.linspace(.105, 9, 50); U, Y = np.meshgrid(u, ys); V = np.stack([cx + U * .72, Y, -.42 - .34 * np.cos(U * math.pi / 2) + (Y - .14) * .42], -1).reshape(-1, 3); i = np.arange(50 * 41).reshape(50, 41)
        mesh('ban', V, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), yb)
        # 滴水：如意形的垂片
        t = np.linspace(-1, 1, 61); top = -.42 - .34 * np.cos(t * math.pi / 2); bot = top - (.62 * (1 - np.abs(t) ** 1.5) + .06 + .07 * np.cos(t * 3 * math.pi)); q = np.linspace(0, 1, 14)[:, None]; zz = top[None] * (1 - q) + bot[None] * q; V = np.stack([np.repeat((cx + t * .72)[None], 14, 0), .17 - .05 * q + 0 * zz, zz], -1).reshape(-1, 3); ii = np.arange(14 * 61).reshape(14, 61)
        o = mesh('di', V, np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4), dim); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .06
    # 冰凌
    ice = mat('ice', lambda n: n.mixs(n.bsdf(base=(.92, .97, 1), rough=.05, ior=1.31, trans=1, normal=n.bump(n.noise(n.map(n.co(), scale=(6, 6, 1)), 3, 3), .4, .02)), n.transparent((.8, .9, 1)), n.raypath('Is Shadow Ray')))
    rr = R(5)
    edge = lambda t: -.42 - .34 * math.cos(t * math.pi / 2) - (.62 * (1 - abs(t) ** 1.5) + .06 + .07 * math.cos(t * 3 * math.pi))       # 滴水的下沿
    for s in range(-2, 2):
        for sg in (-1, 1):
            for (o_, L) in ((.40, .16), (.46, .26), (.51, .15), (.56, .30), (.605, .20)):      # 顶端藏在滴水后面，只露出垂下来的一截
                o_ += rr.uniform(-.012, .012); L *= rr.uniform(.75, 1.2); w = rr.uniform(.75, 1.1); lathe('ice', smoothprof([(0, -L), (.007, -L * .86), (.016, -L * .5), (.026, -L * .12), (.031, .05), (.026, .10)], 5), ice, 24, loc=((s + .5) * D + sg * o_, .185, edge(o_ / .72) + .02), scale=(w, w * .8, 1))
    box('eave', (14, 6, .5), phmat('ev', 'dark_wood', scale=.6, val=.25, tint=(1, .35, .25)), loc=(0, 3.4, -1.65), rot=(.35, 0, 0))
    world(hdri='snowy_forest', strength=.55, cam_color=(.16, .24, .36)); sun((.55, .62, -.55), 2.6, .02, 5000); area((-3, -4, 1), 60, 2, 8000, (0, 0, 0))

@shot(spp=28, scale=.8)
def umbrella(N):
    cam('top', r=1, lens=70, z0=0, dof=0, fstop=2.4)
    K = 36
    def f(n):
        uv, x, y, z = disc_uv(n, .495); c = n.img(f'{TEX}/umbrella.png', uv, ext='EXTEND'); r, th = n.polar(); rib = ((th * K).frac() - .5).abs() * 2
        dark = rib.step(.80, .99); c = n.mix(c, n.mix(c, (.25, .1, .05), .6, 'MULTIPLY'), dark * .8)
        w = n.noise(None, 40, 4); return n.bsdf(base=n.hsv(c, s=1.05, v=1.0), rough=.22, coat=.9, coatr=.05, sss=.08, sssr=(1, .3, .1), ssss=.02, spec=.5, normal=n.bump(w, .12, .01))
    rr = np.linspace(.03, 1, 40); th = np.linspace(0, 2 * np.pi, K * 8, endpoint=False); A, T = np.meshgrid(rr, th, indexing='ij'); u = np.abs(((T * K / (2 * np.pi)) % 1) - .5) * 2
    R_ = A * (1 - .010 * (1 - u ** 2) * A ** 6); Z = -.36 * A - .10 * A ** 3 - .016 * (1 - u ** 2) * A
    V = np.stack([R_ * np.cos(T), R_ * np.sin(T), Z + .46], -1).reshape(-1, 3); V[:, 2] -= 0; i = np.arange(40 * K * 8).reshape(40, K * 8); j = np.roll(i, -1, 1)
    e = link(bpy.data.objects.new('um', None)); o = mesh('um', V, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), mat('um', f)); o.parent = e
    rib = mat('rib', base=(.16, .06, .03), rough=.35, coat=.4)
    for k in range(K):
        a = (k) * 2 * math.pi / K + 0; t = np.linspace(.05, 1.03, 10); b = tube('rib', np.stack([t * math.cos(a), t * math.sin(a), .463 - .36 * t - .10 * t ** 3], -1), .0045, rib, 6); b.parent = e
    cap = lathe('cap', smoothprof([(0, .62), (.022, .61), (.03, .56), (.05, .50), (.085, .47), (.11, .43)], 6), mat('cap', base=(.10, .03, .02), rough=.3, coat=.6), 48); cap.parent = e
    cam_o = CAM['obj']
    anim(e, 'rotation_euler', lambda f_: (0, 0, .115 * f_), N)
    # 甩出去的水珠
    wat = mat('bead', lambda n: n.mixs(n.bsdf(base=(1, 1, 1), rough=0, ior=1.33, trans=1, spec=.7), n.transparent((.9, .95, 1)), n.raypath('Is Shadow Ray')))
    b0 = ball('b', 1, wat, 16); b0.location = (0, 0, -9); rng = R(6)
    for k in range(200):
        t0 = rng.uniform(-9, N); a = rng.uniform(0, 6.283); vt = rng.uniform(.060, .105); vr = rng.uniform(.012, .035); sz = rng.uniform(.0045, .0125); o = inst(b0, scale=sz)
        def pos(q, t0=t0, a=a, vt=vt, vr=vr):
            t = max(0, q - t0); aa = a + .115 * min(q, t0); x, y = math.cos(aa), math.sin(aa); return (x * (1.0 + vr * t) - y * vt * t, y * (1.0 + vr * t) + x * vt * t, .02 - .004 * t * t)
        anim(o, 'location', pos, N)
    # 伞面上的雨珠，跟着转
    for k in range(320):
        a = rng.uniform(0, 6.283); q = math.sqrt(rng.uniform(.03, .98)); sz = .004 + .013 * rng.random() ** 3; o = inst(b0, (q * math.cos(a), q * math.sin(a), .463 - .36 * q - .10 * q ** 3), scale=(sz, sz, sz * .6)); o.parent = e
    # 湿石板
    d = f'{PH}/slate_floor' if False else f'{PH}/grey_stone_path'
    def gr(n):
        t = n.map(n.co(), scale=.36); c = n.img(f'{d}/diff.jpg', t); h = n.img(f'{d}/disp.' + ('png' if os.path.exists(f'{d}/disp.png') else 'jpg'), t, color=False); pud = (n.noise(None, .9, 4, .55) - n.bw(h) * .55).step(.10, .26)
        rp = n.voro(n.co(), 7, w=value(n, lambda q: q * .12, N)); rip = ((rp * 34) - value(n, lambda q: q * .8, N)).sin() * n.maprange(rp, 0, .5, 1, 0)
        nn = n.bump(n.bw(h) * (1 - pud) + rip * pud * .10, .8, .06)
        return n.bsdf(base=n.mix(n.mix(n.hsv(c, s=.35, v=.55), (.75, .9, 1.05), 1, 'MULTIPLY'), (.02, .03, .04), pud * .75), rough=n.lerp(.24, .03, pud), spec=.7, normal=nn)
    plane('ground', 16, mat('ground', gr), loc=(0, 0, -1.3))
    world(hdri='kloppenheim_02_puresky', strength=.75, sat=.5); area((-3.5, 3.2, 3), 190, 2.6, 7600, (0, 0, 0)); area((3, -1, 1), 10, 1, 3500, (0, 0, .2))
    blur(.5)

@shot(spp=28, scale=.85)
def fan(N):
    cam('top', r=1, lens=100, z0=.16, dof=0, fstop=2)
    plane('wall', 14, phmat('wall', 'white_plaster_02', scale=.35, bump=.012, val=1.75, sat=.35, tint=(1.0, .97, .92), rough=.85))
    def f(n):
        x, y, z = n.sep(n.co()); uv = n.xyz(x * .49 / .965 + .5, y * .49 / .965 + .5, 0); c = n.img(f'{TEX}/fan.jpg', uv, ext='EXTEND')
        wv = ((x * 460).sin() + (y * 460).sin()) * .5
        return n.bsdf(base=n.hsv(c, s=1.15, v=1.22), rough=.55, sheen=.3, normal=n.bump(wv, .10, .003), emit=c, emits=.10)
    lathe('silk', [(0, .15), (.5, .152), (.972, .15)], mat('fs', f), 200)
    bam = mat('fb', lambda n: n.bsdf(base=n.mix((.16, .055, .03), (.07, .022, .014), n.noise(n.map(n.co(), scale=(3, 3, 3)), 6, 5)), rough=.25, coat=.7, coatr=.08))
    ring('rim', .982, .020, bam, 256, 16, z=.152)
    H = np.linspace(0, 1, 30); tube('handle', np.stack([np.zeros(30), -1.0 - H * 1.2, np.full(30, .15)], -1), np.interp(H, [0, .05, .3, 1], [.050, .040, .034, .040]), bam, 24); ball('jd', .052, mat('jd', base=(.35, .62, .42), rough=.12, coat=.6, sss=.3, ssss=.05), 40, loc=(0, -1.02, .16), scale=(1.6, .8, .8))
    # 竹影：灯前挂几枝竹叶，随风晃
    blk = mat('blk', base=(0, 0, 0), rough=1); rng = R(12); lv, lf = [], []
    def leaf(x, y, z, a, L, w):
        i = len(lv); t = np.linspace(0, 1, 7); wd = np.sin(np.pi * t ** .7) * w
        for q, d_ in zip(t, wd): lv.append((x + math.cos(a) * L * q - math.sin(a) * d_, y + math.sin(a) * L * q + math.cos(a) * d_, z)); lv.append((x + math.cos(a) * L * q + math.sin(a) * d_, y + math.sin(a) * L * q - math.cos(a) * d_, z))
        for k in range(6): lf.append((i + 2 * k, i + 2 * k + 1, i + 2 * k + 3, i + 2 * k + 2))
    e = link(bpy.data.objects.new('bam', None))
    for (x0, y0, a0) in ((-2.9, .9, .15), (-3.0, 1.9, -.25), (-2.6, -.3, .35), (-1.4, 2.4, -.95), (.4, 2.6, -1.2), (2.7, 1.7, 3.6), (-2.8, -1.3, .55)):
        x, y, a = x0, y0, a0
        for s in range(9):
            x2, y2 = x + math.cos(a) * .20, y + math.sin(a) * .20; i = len(lv); nx, ny = -math.sin(a) * .008, math.cos(a) * .008; lv.extend([(x - nx, y - ny, 0), (x + nx, y + ny, 0), (x2 + nx, y2 + ny, 0), (x2 - nx, y2 - ny, 0)]); lf.append((i, i + 1, i + 2, i + 3)); x, y = x2, y2; a += rng.gauss(0, .10)
            if s > 1:
                for k in range(rng.choice((2, 3, 3))): leaf(x, y, rng.uniform(-.02, .02), a + rng.choice((-1, 1)) * rng.uniform(.25, .75), rng.uniform(.38, .62), rng.uniform(.028, .042))
    o = mesh('leaves', lv, lf, blk, smooth=False); o.parent = e; o.visible_camera = False
    anim(e, 'location', lambda f_: (-1.35 + .035 * math.sin(f_ * .30), 1.35 + .022 * math.sin(f_ * .37 + 1), 2.1), N); anim(e, 'rotation_euler', lambda f_: (0, 0, .035 * math.sin(f_ * .26 + .5)), N)
    sun((.54, -.52, -.66), 4.6, .018, 5200); world(hdri='studio_kominka_02', strength=.5)
    # 流苏
    tas = mat('tas', base=(.10, .30, .25), rough=.5, sheen=.6)
    for k in range(80): q = R(k); a = q.uniform(-.05, .05); tube('t', [(.05 + .02 * q.random() + a * t * 3 + .10 * t, -1.10 - t * .8, .06 + .02 * q.random()) for t in np.linspace(0, 1, 6)], .004, tas, 4)

@shot(spp=36, scale=.85)
def coin(N):
    cam('top', r=1, lens=100, z0=.10, dof=0, fstop=1.6)
    S = 640; img = bpy.data.images.load(f'{TEX}/coin_h.png'); img.colorspace_settings.name = 'Non-Color'; w, h = img.size; px_ = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., 0]; mk = bpy.data.images.load(f'{TEX}/coin_mask.png'); mk = np.array(mk.pixels[:], np.float32).reshape(h, w, 4)[..., 0]
    def smp(a, x, y):
        import cv2; return cv2.remap(a, ((x * .49 + .5) * w - .5).astype(np.float32), ((y * .49 + .5) * h - .5).astype(np.float32), cv2.INTER_LINEAR)
    rr = np.concatenate([np.linspace(.20, .985, 420), [.996, 1.0, 1.0]]); th = np.linspace(0, 2 * np.pi, 1100, endpoint=False); A, T = np.meshgrid(rr, th, indexing='ij')
    sq = .236 / np.maximum(np.abs(np.cos(T)), np.abs(np.sin(T))); A2 = np.where(A < 1, sq + (A - .20) / .80 * (1 - sq), A); X, Y = A2 * np.cos(T), A2 * np.sin(T)
    Z = .03 + .070 * smp(px_, X * .998, Y * .998); Z[0] = -.02; Z[-3] -= .008; Z[-2] -= .03; Z[-1] = -.02
    V = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(A.size).reshape(A.shape); j = np.roll(i, -1, 1)
    def br(n):
        uv, x, y, z = disc_uv(n); hh = n.img(f'{TEX}/coin_h.png', uv, color=False, ext='EXTEND'); p = n.noise(None, 3.2, 7, .66); p2 = n.noise(None, 13, 6, .65); top = hh.step(.55, .92); g = (p * .6 + p2 * .4 - top * .13)
        b = n.ramp(p2, [(.3, (.10, .055, .025)), (.6, (.26, .15, .06)), (.8, (.42, .26, .11))]); b = n.mix(b, (.72, .48, .21), top * .55)
        pat = n.ramp(p2 * .5 + p * .5, [(.3, (.022, .10, .075)), (.5, (.07, .235, .18)), (.68, (.20, .40, .32))]); k = g.step(.42, .55)
        return n.bsdf(base=n.mix(b, pat, k), metal=n.lerp(.95, .05, k), rough=n.lerp(.30, .78, k), normal=n.bump(p2 + n.noise(None, 60, 4) * .4, .45, .014))
    ob = mesh('coin', V, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), mat('br', br))
    plane('table', 12, phmat('wood', 'old_planks_02', scale=.30, val=.38, bump=.03, tint=(1, .85, .7)))
    # 旁边几摞，同一个模子
    rng = R(4)
    ul = [inst(ob, (-2.15 - .02 * k + rng.uniform(-.05, .05), 1.25 - k * .02 + rng.uniform(-.05, .05), .01 + .11 * k), (rng.uniform(-.03, .03), rng.uniform(-.03, .03), rng.uniform(0, 6)), .92) for k in range(4)]
    for k in range(5): inst(ob, (2.12 + rng.uniform(-.08, .08), -.98 + rng.uniform(-.08, .08), .01 + .11 * k), (rng.uniform(-.05, .05), rng.uniform(-.05, .05), rng.uniform(0, 6)), .92)
    inst(ob, (1.72, .95, .06), (.10, -.08, 1), .92)
    world(hdri='brown_photostudio_02', strength=.10); lt = sweep(N, (-3.6, -1.6), (-.6, 3.4), 520, .5, 4300, 2.5, size_y=1.6)
    # 左上那摞正好在扫光的镜面反射位置，会白成一片：不让这盏灯照它，另给一盏侧光
    ex = bpy.data.collections.new('ex')
    for o in ul: ex.objects.link(o)
    for q in ex.collection_objects: q.light_linking.link_state = 'EXCLUDE'
    lt.light_linking.receiver_collection = ex; area((-5.4, 2.6, 2.2), 260, .8, 4300, (-2.1, 1.2, .3)); area((3, -2.2, 2.4), 18, 1.4, 8000, (0, 0, 0))

@shot(spp=36, scale=.85)
def bowl(N):
    cam('top', r=1, lens=85, z0=.62, dof=-.25, fstop=2.2)
    def gz(n):
        r, th = n.polar(); x, y, z = n.sep(n.co())
        v1 = n.voro(n.xyz(x * 1.0, y * 1.0, 0), 5.2, rand=1); v2 = n.voro(n.xyz(x + 3, y, 0), 10.5, rand=1); w = n.noise(None, 6, 4, .6)
        s1 = 1 - (v1 + (w - .5) * .12).step(.20, .235); h1 = 1 - (v1 + (w - .5) * .1).step(.23, .60); s2 = 1 - v2.step(.15, .18); h2 = 1 - v2.step(.18, .52); fade = n.maprange(r, .78, .97, 1, 0, smooth=True)
        halo = ((h1 * (1 - s1)).max(h2 * (1 - s2) * .7)) * fade; spot_ = (s1.max(s2)) * fade
        c = n.mix((.006, .007, .012), (.02, .09, .42), halo); c = n.mix(c, (.16, .50, .72), (halo ** 3) * .7); c = n.mix(c, (.20, .17, .13), spot_ * .85)
        rust = r.step(.90, .99) * n.noise(n.xyz(th * 60, r * 4, 0), 1, 4, .6).step(.35, .62); c = n.mix(c, (.20, .075, .025), rust * .8); c = n.mix(c, (.30, .13, .05), r.step(.975, .99) * .7)
        return n.bsdf(base=c, rough=.10, coat=1, coatr=.02, spec=.7, film=280 + halo * 260, filmi=1.7, metal=halo * .55, emit=n.mix((.02, .09, .42), (.1, .45, .8), halo), emits=halo * value(n, lambda f: .10 + .16 * ease(f, 0, 9), N))
    out = [(.36, 0), (.42, .06), (.62, .24), (.86, .48), (.985, .60), (1.0, .62)]; inn = [(.985, .625), (.95, .56), (.80, .38), (.55, .19), (.30, .10), (0, .075)]
    lathe('bowl', smoothprof(out + inn, 10), mat('gz', gz), 256)
    # 水面：半碗清水
    wat = lambda n: n.mixs(n.bsdf(base=(.9, .97, 1), rough=0, ior=1.33, trans=1, spec=.7, normal=n.bump(((n.polar()[0] - value(n, lambda f: .05 + .05 * f, N)) * 46).sin() * n.math('EXPONENT', -(((n.polar()[0] - value(n, lambda f: .04 + .045 * f, N)) / .12) ** 2)) + n.noise(None, 2.5, 2) * .4, .8, .012)), n.transparent((.9, .95, 1)), n.raypath('Is Shadow Ray'))
    lathe('wat', [(0, .30), (.695, .30)], mat('wat', wat), 128)
    silk('cloth', (.50, .53, .56), (6.4, 4.2), amp=.05, freq=1.1, seed=21, flat=.8, sheen=.1, rough=.95, tex='rough_linen', scale=1.4, sub=420)
    # 茶筅、木勺
    bam = phmat('bam', 'bamboo_veneer', scale=1.6, val=1.1)
    e = link(bpy.data.objects.new('whisk', None)); h = lathe('h', [(0, .55), (.13, .55), (.14, .53), (.14, .02), (.15, 0)], bam, 48); h.parent = e
    tm = mat('tine', base=(.80, .60, .32), rough=.5)
    for k in range(90):
        a = k * 2 * math.pi / 90; q = 1 if k % 2 else .55; P = [(r * math.cos(a), r * math.sin(a), z) for r, z in ((.13, .02), (.17 * q + .04, -.15), (.23 * q + .03, -.34), (.21 * q + .02, -.48), (.17 * q, -.52))]; o = tube('t', smoothprof([(math.hypot(p[0], p[1]), p[2]) for p in P], 4) @ np.array([[math.cos(a), math.sin(a), 0], [0, 0, 1]]), .0055, tm, 4); o.parent = e
    e.rotation_euler = (math.radians(90), 0, math.radians(28)); e.location = (1.78, .62, .19)
    P = smoothprof([(-1.75, .95), (-1.60, .30), (-1.66, -.4), (-1.52, -1.0)], 16); tube('scoop', np.stack([P[:, 0], P[:, 1], .05 + .03 * np.sin(np.linspace(0, 3, len(P)))], -1), np.interp(np.linspace(0, 1, len(P)), [0, .12, .2, 1], [.055, .06, .028, .03]), bam, 14, scale=(1, 1, .8))
    world(hdri='lythwood_room', strength=.30); area((-3.3, 2.7, 2.6), 210, 1.0, 5400, (0, 0, .2)); area((2.8, -2.6, 2.4), 20, 1.5, 3000, (0, 0, .2))
