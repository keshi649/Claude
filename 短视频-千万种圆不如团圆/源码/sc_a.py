# 第一段（0~12 秒）：器物。每个函数一个镜头。
from lib import *
import people as pp
R = random.Random

def disc_uv(n, k=.49):
    x, y, z = n.sep(n.co()); return n.xyz(x * k + .5, y * k + .5, 0), x, y, z

def silk(name, col, size=(7, 5), amp=.10, freq=1.6, seed=3, sub=420, sheen=.6, rough=.38, tex='crepe_satin', scale=3.0, loc=(0, 0, 0), flat=0, dirs=None):
    """有褶子的缎子：几组方向不同、被噪声扭过的脊线叠成高度场。flat：圆心附近这么大的半径里压平。"""
    rng = np.random.default_rng(seed)
    nx = sub; ny = int(sub * size[1] / size[0])
    v, f, uv = grid(nx, ny, -size[0] / 2, size[0] / 2, -size[1] / 2, size[1] / 2)
    X, Y = v[:, 0], v[:, 1]; Z = np.zeros(len(v))
    wx = X + .35 * np.sin(Y * 1.3 + 1.1) + .22 * np.sin(X * .9 + Y * .7 + seed); wy = Y + .3 * np.sin(X * 1.1 + .4) + .2 * np.sin(Y * 1.7 - X * .6 + seed)
    for i in range(5):
        a = (dirs[i % len(dirs)] if dirs else rng.uniform(-.5, 1.1)) + rng.normal(0, .12); fr = freq * rng.uniform(.6, 1.9); ph = rng.uniform(0, 6.28)
        u = wx * math.cos(a) + wy * math.sin(a)
        w = np.abs(np.sin(u * fr + ph)); Z += (1 - w) ** 1.7 * amp * rng.uniform(.4, 1) * (.6 + .4 * np.sin(wx * .8 - wy * 1.1 + i))
    if flat:
        r = np.hypot(X, Y); k = np.clip((r - flat) / .55, 0, 1); k = k * k * (3 - 2 * k); Z = Z * (.04 + .96 * k)
    v[:, 2] = Z - Z.min() * 0
    def sh(n):
        t = n.map(n.co('Object'), scale=scale)
        c = n.img(f'{PH}/{tex}/diff.jpg', t); l = n.bw(c)
        b = n.mix(tuple(x * .55 for x in col), tuple(min(1, x * 1.25) for x in col), l)
        nn = n.bump(n.img(f'{PH}/{tex}/disp.' + ('png' if os.path.exists(f'{PH}/{tex}/disp.png') else 'jpg'), t, color=False), .5, .01)
        return n.bsdf(base=b, rough=rough, sheen=sheen, sheenr=.35, sheent=tuple(min(1, x * 1.6 + .12) for x in col), spec=.45, normal=nn, aniso=.5)
    return mesh(name, v, f, mat(name, sh), loc=loc)

def chops(loc, rot, L=2.2, m=None, gap=.075, r0=.021, r1=.012):
    m = m or mat('chop', base=(.10, .035, .02), rough=.25, coat=.6, coatr=.1)
    tip = mat('choptip', base=(.55, .40, .16), rough=.3, metal=.8)
    for i, (dx, da) in enumerate(((-gap / 2, .0), (gap / 2, .035))):
        c, s = math.cos(rot + da), math.sin(rot + da); q = Vector(loc) + Vector((-math.sin(rot) * dx, math.cos(rot) * dx, 0))
        P = [q + Vector((c * t, s * t, 0)) for t in np.linspace(-L / 2, L / 2, 14)]
        tube('chop', P, np.linspace(r1, r0, 14), m, 14)
        tube('chopt', [q + Vector((c * t, s * t, 0)) for t in np.linspace(L / 2 - .32, L / 2 + .01, 5)], r0 * 1.08, tip, 14)

# ---------------------------------------------------------------- 红灯笼
@shot(spp=28, scale=.8, bl=.2)
def lantern(N):
    cam('front', r=1, lens=80, z0=0, dof=0, fstop=.55)
    on = lambda f: .10 + .90 * ease(f, 0, 3.2) * (1 - .22 * math.exp(-max(0, f - 3) * .5) * math.cos(max(0, f - 3) * 1.7))
    K = 28
    def shell(name, r, em, fn=on, squash=1.0, frames=N):
        v = []; a = np.linspace(.17, math.pi - .17, 60); th = np.linspace(0, 2 * math.pi, K * 8, endpoint=False)
        A, T = np.meshgrid(a, th, indexing='ij')
        u = np.abs(((T * K / (2 * math.pi)) % 1) - .5) * 2           # 0 在两根骨中间，1 在骨上
        rr = r * (1 - .034 * np.sin(A) * (1 - u ** 2.2))
        V = np.stack([rr * np.sin(A) * np.cos(T), rr * np.sin(A) * np.sin(T), rr * np.cos(A) * squash], -1).reshape(-1, 3)
        i = np.arange(len(a) * len(th)).reshape(len(a), len(th)); j = np.roll(i, -1, 1)
        F = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
        def sh(n):
            x, y, z = n.sep(n.co()); f = n.facing(.42); w = n.noise(n.map(n.co(), scale=(40, 40, 6)), 4, 5, .6)
            r_, th_ = n.polar(plane='xy'); rib = ((th_ * K).frac() - .5).abs() * 2
            core = (1 - f) ** 1.6
            zz = z / r
            hot = n.mix((.62, .006, .004), (1.0, .125, .016), core * .85, clamp=True)
            hot = n.mix(hot, (1.0, .42, .10), (core ** 4) * n.maprange(zz, -.65, .1, 1, .12) * .7)
            s = value(n, fn, frames) if frames else 1
            e = (core * 1.25 + .16) * (1 - .55 * rib.step(.90, .985)) * (w * .35 + .82) * n.maprange(zz, .95, .2, .35, 1)
            return n.bsdf(base=(.42, .012, .012), rough=.42, sheen=.3, spec=.4, emit=hot, emits=e * s * em)
        return mesh(name, V, F, mat(name, sh))
    big = shell('big', 1.0, 1.75)
    gold = mat('gold', lambda n: n.bsdf(base=(.95, .56, .17), metal=1, rough=n.noise(None, 9, 3) * .25 + .17))
    for s in (1, -1):
        lathe('cap', [(0, s * 1.075), (.30, s * 1.075), (.325, s * 1.06), (.325, s * .985), (.36, s * .975), (.36, s * .93), (.2, s * .92)], gold, 96)
        ring('capr', .335, .014, gold, z=s * 1.02, n=96)
        for k in range(28):
            t = k * 2 * math.pi / 28; ball('d', .012, gold, 12, loc=(.327 * math.cos(t), .327 * math.sin(t), s * 1.035))
    tube('rope', [(0, 0, z) for z in np.linspace(1.07, 3, 6)], .022, mat('rope', base=(.35, .02, .02), rough=.7))
    # 流苏
    tas = mat('tas', base=(.62, .02, .015), rough=.5, sheen=.6)
    rng = R(4); e = []
    lathe('knot', smoothprof([(0, -1.08), (.05, -1.09), (.075, -1.14), (.05, -1.19), (.03, -1.2)], 6), gold, 48)
    for k in range(260):
        a = rng.uniform(0, 6.283); q = math.sqrt(rng.random()); r0 = .045 * q; r1 = (.10 + rng.uniform(0, .035)) * q
        P = [(math.cos(a) * (r0 + (r1 - r0) * t ** .6), math.sin(a) * (r0 + (r1 - r0) * t ** .6), -1.19 - t * 1.2) for t in np.linspace(0, 1, 6)]
        tube('t', P, .0045, tas, 4)
    # 远处一串串灯笼，虚成光斑；下面是湿的石板路
    small = lambda f: .55 + .45 * ease(f, 1, 7)
    mid = shell('mid', .42, 2.6, small, .92); mid.location = (0, 60, 0)
    rng = R(11); pos = []
    for row, sx in ((0, -1), (0, 1)):
        for i in range(9):
            y = 2.6 + i * 2.1; x = sx * (2.55 + .36 * i + rng.uniform(-.12, .12)); z = 1.0 + .1 * i + rng.uniform(-.12, .1)
            pos.append((x, y, z)); pos.append((x * 1.03 + sx * .5, y + .9, z - 1.05 + rng.uniform(-.1, .1)))
    for i, (x, y, z) in enumerate(pos): inst(mid, (x, y, z), (0, 0, rng.uniform(0, 1)), .9)
    mid.location = pos[0]
    wall = phmat('wall', 'old_planks_02', scale=.6, val=.35)
    for s in (-1, 1): box('w', (.3, 26, 9), wall, loc=(s * 5.9, 14, .6), rot=(0, 0, -s * .13))
    plane('st', (30, 60), phmat('stone', 'cobblestone_floor_08', scale=.45, val=.35, rmul=.35, bump=.05, spec=.8), loc=(0, 20, -2.6), sub=2)
    world(color=(.010, .022, .065), strength=1.3)
    area((-4, -3.5, 3.5), 150, 1.5, (.30, .48, 1), (0, 0, .2)); area((3.6, -2.5, 2.6), 60, .8, 3200, (0, 0, .3))
    for i in range(5): point((0, 3 + i * 4.5, -1.2), 60, (1, .30, .08), .5)
    anim(big, 'rotation_euler', lambda f: (0, .0, .02 * math.sin(f * .22)), N)

# ---------------------------------------------------------------- 大鼓
@shot(spp=28, scale=.8)
def drum(N):
    cam('top', r=1, lens=70, z0=0, dof=.02, fstop=1.6)
    def skin(n):
        r, th = n.polar(); c = n.noise(n.co(), 2.2, 6, .6); g = n.noise(n.map(n.co(), scale=(5, 26, 1)), 3, 6, .62); sp = n.noise(None, 34, 3, .6)
        b = n.ramp(c * .55 + g * .45, [(.28, (.36, .20, .085)), (.5, (.56, .36, .17)), (.72, (.72, .52, .28))])
        worn = n.maprange(r + (c - .5) * .28, .10, .52, 1, 0, smooth=True)
        b = n.mix(b, (.17, .085, .035), worn * .62); b = n.mix(b, (.20, .10, .045), r.step(.86, 1.0) * .75)
        b = n.mix(b, (.13, .06, .03), sp.step(.62, .74) * .35)
        nn = n.bump(g * .6 + sp * .4, .35, .012)
        return n.bsdf(base=b, rough=n.lerp(.42, .2, worn), sss=.12, sssr=(1, .45, .2), ssss=.05, spec=.5, coat=.5, coatr=.12, normal=nn)
    # 鼓面随每一击往下陷一点，再弹回来
    ro = 1.0; prof = [(r, 0) for r in np.linspace(0, .955, 34)] + [(.975, -.006), (.99, -.02), (1.0, -.05), (1.012, -.12), (1.03, -.24), (1.028, -.30)]
    s = lathe('skin', prof, mat('skin', skin), 256)
    s.shape_key_add(name='b'); k = s.shape_key_add(name='hit', from_mix=False)
    for i, v in enumerate(k.data):
        r = math.hypot(v.co.x, v.co.y); v.co.z -= .05 * max(0, 1 - (r / .96) ** 2)
    def hit(f):
        o = 0
        for h in (0, 12):
            if f >= h: q = f - h; o = math.exp(-q * .42) * math.cos(q * 1.5) if q < 11.5 or h else 0
        return o
    k.slider_min = -1; anim(k, 'value', hit, N)
    red = mat('barrel', lambda n: n.bsdf(base=n.mix((.36, .012, .008), (.17, .006, .005), n.noise(n.map(n.co(), scale=(2, 2, 9)), 3, 5).step(.4, .7)), rough=.22, coat=1, coatr=.05, normal=n.bump(n.noise(None, 14, 3), .08, .01)))
    lathe('barrel', smoothprof([(1.0, -.24), (1.10, -.42), (1.22, -.75), (1.27, -1.2), (1.2, -1.8)], 10), red, 256)
    brass = mat('brass', lambda n: n.bsdf(base=n.mix((.83, .52, .18), (.42, .22, .07), n.noise(None, 30, 3).step(.5, .72)), metal=1, rough=.24))
    st = lathe('stud', [(0, .034), (.012, .033), (.022, .028), (.030, .017), (.034, 0), (.034, -.02)], brass, 24); st.location = (0, 0, -50)
    M = 84
    for k_ in range(M):
        a = 2 * math.pi * k_ / M
        inst(st, (1.024 * math.cos(a), 1.024 * math.sin(a), -.165), (0, 1.36, a), 1.05); a += math.pi / M
        inst(st, (1.04 * math.cos(a), 1.04 * math.sin(a), -.265), (0, 1.36, a), 1.05)
    # 鼓槌
    wood = phmat('stick', 'rosewood_veneer1', scale=1.2, val=1.5, coat=.5)
    head = mat('head', lambda n: n.bsdf(base=n.mix((.50, .33, .17), (.32, .19, .09), n.noise(n.map(n.co(), scale=(9, 9, 2)), 4, 5)), rough=.45, coat=.3))
    L = 2.5
    def stick(sx, hits):
        e = link(bpy.data.objects.new('sk', None))
        pr = smoothprof([(0, .085), (.05, .08), (.082, .035), (.085, -.02), (.06, -.085), (.036, -.13)], 6)
        a = lathe('hd', pr, head, 40); b = tube('sh', [(0, 0, z) for z in np.linspace(-.1, -L, 10)], np.linspace(.030, .042, 10), wood, 20)
        rb = []
        for q in range(5): rb.append(ring('rib', .043, .013, mat('cloth', base=(.5, .01, .01), rough=.6, sheen=.5), 40, 10, z=-1.55 - q * .035))
        for o in [a, b] + rb: o.parent = e
        cx, cy = sx * .30, .06
        def pose(f):
            h = min((abs(f - t) for t in hits), default=9); lift = 1 - math.exp(-h * .34)
            if f > max(hits): lift = 1 - math.exp(-(f - max(hits)) * .5)
            el = .13 + .62 * lift                         # 鼓槌与鼓面的夹角
            d = Vector((sx * .80, -.60, 0)).normalized(); ax = Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el)))
            tip = Vector((cx, cy, .07 + .55 * lift))
            return tip, (-ax).to_track_quat('Z', 'Y').to_euler()
        anim(e, 'location', lambda f: pose(f)[0], N); e.rotation_mode = 'QUATERNION'
        for f in range(-1, N + 1):
            e.rotation_quaternion = pose(f)[1].to_quaternion(); e.keyframe_insert('rotation_quaternion', frame=f)
    stick(-1, [0]); stick(1, [12])
    # 水珠：每一击都从鼓面上跳起来
    wat = mat('water', lambda n: n.mixs(n.bsdf(base=(1, 1, 1), rough=0, ior=1.33, trans=1, spec=.6), n.transparent((.9, .9, .9)), n.raypath('Is Shadow Ray')))
    b0 = ball('drop', 1, wat, 20); b0.location = (0, 0, -60); rng = R(8)
    for h, cx in ((0, -.30), (12, .30)):
        for i in range(190):
            a = rng.uniform(0, 6.283); q = rng.random() ** .6 * .92; x0, y0 = q * math.cos(a), q * math.sin(a)
            dd = math.hypot(x0 - cx, y0 - .06); up = (.165 * math.exp(-dd * 1.0) + .03) * rng.uniform(.35, 1.25); out = .02 * rng.uniform(.2, 1.2) * math.exp(-dd)
            aa = math.atan2(y0 - .06, x0 - cx) + rng.gauss(0, .3); sz = .011 + .027 * rng.random() ** 3
            o = inst(b0, (0, 0, 0), (0, 0, 0), sz)
            def pos(f, x0=x0, y0=y0, up=up, out=out, aa=aa, sz=sz, h=h):
                t = f - h
                if t < 0: return (x0, y0, sz * .5)
                z = up * t - .0052 * t * t
                return (x0 + math.cos(aa) * out * t, y0 + math.sin(aa) * out * t, max(z, 0) + sz * .5) if z > 0 or t < 2 else (x0 + math.cos(aa) * out * t, y0 + math.sin(aa) * out * t, sz * .5)
            anim(o, 'location', pos, N)
    plane('floor', 20, phmat('fl', 'dark_wood', scale=.35, val=.28, rot=.5), loc=(0, 0, -1.9))
    world(color=(.02, .018, .017), strength=1)
    area((-3.4, 2.7, 1.6), 330, 1.1, 4300, (0, 0, 0)); area((3.6, 1.9, 1.3), 110, .7, 2900, (0, 0, 0)); area((.5, -4, 3), 40, 2.5, 7000, (0, 0, 0)); area((.4, 3.6, .9), 300, .8, 7600, (0, 0, .2)); area((-3.6, -1.2, .7), 120, .5, 7000, (0, 0, .2))
    blur(.45)

# ---------------------------------------------------------------- 陶轮
@shot(spp=28, scale=.8)
def clay(N):
    cam('top', r=1, lens=80, z0=.62, dof=-.1, fstop=1.4)
    def wet(n):
        x, y, z = n.sep(n.co()); r, th = n.polar()
        s = n.noise(n.map(n.co(), scale=(1.2, 1.2, 3)), 2.4, 6, .6); k = n.noise(n.xyz(r * 26 + th * 1.0, th * .8, z * 22), 1.0, 5, .55); fine = n.noise(None, 60, 3)
        b = n.ramp(s, [(.3, (.21, .155, .12)), (.55, (.36, .275, .215)), (.75, (.47, .375, .30))])
        slur = n.noise(n.xyz(r * 9 + th * 3, th * 5, z * 6), 1.0, 4, .6).step(.5, .68)
        b = n.mix(b, (.56, .47, .39), slur * .55)
        nn = n.bump(k * .8 + fine * .12 + slur * .3, .55, .02)
        return n.bsdf(base=b, rough=n.lerp(.34, .12, slur), spec=.6, coat=.8, coatr=.07, normal=nn)
    clay_m = mat('clay', wet)
    w = lambda z: .012 * np.sin(z * 58) + .006 * np.sin(z * 113 + 1)
    out = [(1.0 - .23 * (1 - t) ** 1.6 + w(t), .05 + t * .56) for t in np.linspace(0, 1, 60)]
    rim = [(1.0 + w(1), .615), (.99, .635), (.965, .645), (.94, .64), (.925, .62)]
    inn = [(.915 - .60 * (1 - t) ** 2.3 + w(t + .02) * 1.4, .10 + t * .51) for t in np.linspace(1, 0, 80)]
    bot = [(r, .095 + .012 * math.sin(r * 60)) for r in np.linspace(.30, 0, 26)]
    def wob(rr, th, z):
        k = np.clip(z / .6, 0, 1) ** 2; return rr * (1 + .006 * k * np.sin(th * 2 + 1) + .004 * k * np.sin(3 * th) + .0025 * np.sin(th * 1 + z * 60)), th, z + .006 * k * np.sin(th * 2)
    pot = lathe('pot', out + rim + inn + bot, clay_m, 256, fn=wob)
    hub = lathe('hub', [(0, .055), (1.18, .055), (1.32, .03), (1.62, .022), (1.66, .0), (1.66, -.1)], clay_m, 256)
    bat = lathe('bat', [(0, 0), (1.9, 0), (1.93, -.02), (1.93, -.12)], phmat('bat', 'rusty_metal_02', scale=.6, val=.45, rough=.3), 256, loc=(0, 0, -.004))
    spin = lambda f: (0, 0, .36 * f)
    for o in (pot, hub, bat): anim(o, 'rotation_euler', spin, N)
    # 溅到转盘上的泥点
    rng = R(3)
    dr = ball('spl', 1, clay_m, 16); dr.location = (0, 0, -9)
    for i in range(130):
        a = rng.uniform(0, 6.283); r = rng.uniform(1.35, 1.88); sz = .008 + .03 * rng.random() ** 3
        o = inst(dr, (r * math.cos(a), r * math.sin(a), .0), (0, 0, a), (sz * rng.uniform(1, 2.2), sz, sz * .5)); o.parent = bat
    basin = lathe('basin', [(2.15, -.4), (2.2, .16), (2.24, .2), (2.3, .2), (2.34, .14), (2.36, -.4)], phmat('bas', 'worn_plaster_wall', scale=.5, val=.35, rough=.35, tint=(.75, .62, .5)), 200)
    plane('floor', 14, phmat('fl', 'old_planks_02', scale=.4, val=.35), loc=(0, 0, -.42))
    # 两只手从两边拢住坯子，拇指搭在口沿上
    def skn(n):
        x, y, z = n.sep(n.co()); mud = (n.noise(None, 34, 5, .62) + n.maprange(z, .0, -.16, -.16, .16)).step(.45, .58)
        b = n.mix((.50, .285, .185), (.40, .31, .245), mud); l = n.noise(None, 120, 4, .6)
        return n.bsdf(base=b, rough=n.lerp(.42, .16, mud), sss=.12, sssr=(1, .3, .15), ssss=.004, coat=mud * .7, coatr=.08, normal=n.bump(l * .5 + mud * .7, .5, .0018))
    sk = mat('skin', skn); lin = phmat('linen', 'rough_linen', scale=1.1, val=.42, sat=.5, tint=(.55, .68, .95), bump=.03, rough=.95); S = 5.4
    j = lambda f, k: .007 * math.sin(f * .9 + k)
    for sd in (-1, 1):
        yaw = -sd * .16; Zx = sd; M = Matrix(((0, 0, Zx, 0), (0, 1, 0, 0), (-Zx, 0, 0, 0), (0, 0, 0, 1))); h = pp.hand(Matrix.Identity(4), sd, S, sk, 4.6, .035); base = h.matrix_world.copy(); e = link(bpy.data.objects.new('he', None)); e.rotation_euler = (0, 0, yaw); h.parent = e; h.matrix_local = M @ base
        anim(e, 'location', lambda f, sd=sd: (sd * (1.13 + j(f, sd)), -.60 + j(f, sd + 2), .37 + j(f, 1)), N)
        P = [(0, -.02, 0), (sd * .01, -.22, .01), (sd * .05, -.55, .03), (sd * .16, -1.1, .10), (sd * .34, -2.0, .22)]; o = tube('slv', smoothprof([p_[:2] for p_ in P], 1).tolist() and P, [.20, .215, .25, .32, .40], lin, 40); o.parent = e
        for q in range(3): c = tube('cuff', [(sd * .002 * k_, -.05 - .05 * q + .028 * math.sin(k_), 0) for k_ in range(2)], .0, lin, 6) if False else ring('cuff', .205 + .006 * q, .030, lin, 60, 12); c.rotation_euler = (math.pi / 2, 0, 0); c.location = (0, -.04 - .055 * q, 0); c.parent = e
    world(hdri='old_room', strength=.10); area((-3.2, 2.8, 2.3), 230, 1.5, 5600, (0, 0, .3)); area((3.4, 1.0, 1.7), 60, 1, 3000, (0, 0, .3))
    blur(.35)

# ---------------------------------------------------------------- 元青花鱼盘
@shot(spp=36, scale=.85)
def fish(N):
    cam('top', r=1.0, lens=100, z0=.16, dof=0, fstop=2)
    plane('table', 12, phmat('wood', 'dark_wood', scale=.45, bump=.02, val=.62, rot=.03))
    def f(n):
        uv, x, y, z = disc_uv(n); c = n.hsv(n.img(f'{TEX}/fish.jpg', uv, ext='EXTEND'), s=1.18, v=1.12)
        return n.bsdf(base=c, rough=.10, coat=.7, coatr=.03, spec=.5)
    prof = smoothprof([(0, .03), (.35, .03), (.62, .035), (.70, .07), (.80, .12), (.90, .145), (.985, .16), (1.0, .155), (.99, .13), (.88, .10), (.72, .02), (.5, 0)], 8)
    lathe('plate', prof, mat('china', f), 256)
    # 一滴水落在盘心，水波一圈一圈荡出去
    def wat(n):
        r, th = n.polar(); front = value(n, lambda f: .06 + .040 * (f + 3), N, 'front'); amp = value(n, lambda f: math.exp(-f * .045), N, 'amp')
        env = (-(((r - front * .72) / (front * .42)) ** 2)); env = n.math('EXPONENT', env)
        w = ((r - front) * 58).sin() * env * amp
        amb = n.noise(None, 3.2, 2, .4, w=value(n, lambda f: f * .02, N, 'w'))
        nn = n.bump(w * .55 + amb * .5, 1.0, .017)
        g = n.bsdf(base=(.93, .985, 1), rough=0, ior=1.33, trans=1, spec=.6, normal=nn)
        return n.mixs(g, n.transparent((.93, .97, .98)), n.raypath('Is Shadow Ray'))
    lathe('water', [(0, .112), (.4, .112), (.792, .112)], mat('water', wat), 128)
    wat2 = mat('bead', lambda n: n.mixs(n.bsdf(base=(1, 1, 1), rough=0, ior=1.33, trans=1), n.transparent((.9, .9, .9)), n.raypath('Is Shadow Ray')))
    # 水滴弹起来
    jet = lathe('jet', smoothprof([(0, .05), (.022, .042), (.03, .0), (.022, -.035), (0, -.045)], 6), wat2, 40)
    anim(jet, 'location', lambda f: (0, 0, .13 + .115 * f - .0062 * f * f), N)
    rng = R(5); b0 = ball('b', 1, wat2, 20); b0.location = (0, 0, -9)
    for i in range(16):
        a = rng.uniform(0, 6.283); v = rng.uniform(.008, .022); u = rng.uniform(.03, .062); sz = rng.uniform(.006, .014); o = inst(b0, scale=sz)
        anim(o, 'location', lambda f, a=a, v=v, u=u: (math.cos(a) * (.03 + v * f), math.sin(a) * (.03 + v * f), max(.112, .12 + u * f - .0045 * f * f)), N)
    chops((1.62, .02, .085), math.radians(96), 2.5)
    lathe('rest', smoothprof([(0, .06), (.07, .055), (.09, .03), (.08, 0)], 6), mat('rst', base=(.75, .8, .85), rough=.1, coat=.5), 40, loc=(1.50, .98, 0), scale=(2.0, .8, 1))
    # 左上角一只小碟
    def g2(n):
        r, th = n.polar(); k = n.noise(None, 9, 3)
        c = n.mix((.80, .845, .86), (.03, .075, .30), ((r - .40).abs() < 0) if False else r.step(.395, .40) * (1 - r.step(.413, .418)))
        c = n.mix(c, (.03, .075, .30), r.step(.352, .355) * (1 - r.step(.359, .362)))
        return n.bsdf(base=c, rough=.1, coat=.6, coatr=.03)
    lathe('dish', smoothprof([(0, .02), (.24, .022), (.33, .06), (.425, .10), (.43, .095), (.33, .04), (.25, 0)], 8), mat('dish', g2), 128, loc=(-1.86, 1.02, 0))
    lathe('soy', [(0, .058), (.30, .058)], mat('soy', base=(.035, .008, .003), rough=.02, coat=1), 64, loc=(-1.86, 1.02, 0))
    world(hdri='studio_small_09', strength=.22); area((-3.5, 2.4, 3.0), 270, 1.3, 5200, (0, 0, 0)); area((3, -2, 4), 40, 3, 7500, (0, 0, 0))
    blur(.4)
