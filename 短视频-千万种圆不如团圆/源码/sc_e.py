# 第三段后半：路上的圆，和一整桌菜
from lib import *
from sc_a import silk, disc_uv, chops
from sc_b import sweep
import sc_d
R = random.Random

@shot(spp=32, scale=.9)
def bike(N):
    cam('front', r=1, lens=70, z0=0, dof=0, fstop=1.6)
    rub = mat('rub', lambda n: n.bsdf(base=(.018, .017, .016), rough=.75, normal=n.bump(((n.polar(plane='xy')[1] * 220).frac() - .5).abs(), .5, .01))); chr_ = mat('chr', base=(.80, .80, .82), metal=1, rough=.16); blk = mat('blk', base=(.012, .012, .013), rough=.25, coat=.8); wh = mat('ww', base=(.72, .68, .58), rough=.6)
    e = link(bpy.data.objects.new('wh', None)); L = []
    L.append(ring('tire', .955, .045, rub, 256, 20)); L.append(ring('ww', .918, .030, wh, 256, 14)); L.append(lathe('rim', smoothprof([(.905, -.028), (.880, -.030), (.862, -.016), (.862, .016), (.880, .030), (.905, .028)], 4), chr_, 256))
    K = 36
    for k in range(K):
        a = 2 * math.pi * k / K; s = 1 if k % 2 else -1; off = (1 if (k // 2) % 2 else -1) * .95; h = a + off; z = s * .055; L.append(tube('sp', [(.062 * math.cos(h), .062 * math.sin(h), z), (.875 * math.cos(a), .875 * math.sin(a), s * .008)], .0050, chr_, 6))
    L.append(lathe('hub', smoothprof([(.0, -.11), (.024, -.11), (.030, -.07), (.070, -.062), (.070, -.050), (.030, -.040), (.030, .040), (.070, .050), (.070, .062), (.030, .07), (.024, .11), (0, .11)], 3), chr_, 40)); L.append(tube('val', [(.80, 0, 0), (.87, 0, 0)], .008, chr_, 8)); L.append(box('rf', (.09, .035, .018), mat('rf', base=(.8, .22, .02), rough=.2, emit=(.8, .2, .02), emits=.3), .006, loc=(-.35, .42, .05), rot=(0, 0, 2.3)))
    for o in L: o.parent = e
    e.rotation_mode = 'QUATERNION'; q0 = Euler((math.pi / 2, 0, 0)).to_quaternion()
    for f in range(-1, N + 1): e.rotation_quaternion = q0 @ Euler((0, 0, -.16 * f)).to_quaternion(); e.keyframe_insert('rotation_quaternion', frame=f)
    # 前叉、挡泥板、车架、支架
    P = smoothprof([(0, 0), (-.05, .22), (-.16, .62), (-.30, 1.12), (-.44, 1.62)], 8)
    for s in (-1, 1): tube('fork', np.stack([P[:, 0], np.full(len(P), s * .125), P[:, 1]], -1), .030, blk, 14); tube('stay', [(0, s * .12, 0), (.42, s * .10, .93)], .008, chr_, 8); tube('stay', [(0, s * .12, 0), (.80, s * .10, .62)], .008, chr_, 8)
    a = np.linspace(-.05, 2.25, 70); r0 = 1.06; V = []; 
    for t in a:
        for w in np.linspace(-1, 1, 9): V.append(((r0 - .035 * w * w) * math.cos(t), w * .085, (r0 - .035 * w * w) * math.sin(t)))
    i = np.arange(70 * 9).reshape(70, 9); mesh('fender', V, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), blk).modifiers.new('s', 'SOLIDIFY').thickness = .008
    tube('down', [(-.36, 0, 1.34), (-1.6, 0, .30), (-2.9, 0, -.80)], .036, blk, 16); tube('top', [(-.40, 0, 1.50), (-7, 0, 1.55)], .030, blk, 16)      # 要长到影子也出画
    # 白墙和石板路，墙上是车轮的影子
    def wl(n):
        x, y, z = n.sep(n.co()); g = n.noise(None, 1.3, 6, .65); f = n.noise(n.map(n.co(), scale=(1, 1, 1)), 9, 6, .7); base = n.mix((.80, .77, .70), (.62, .60, .55), g.step(.45, .75)); base = n.mix(base, (.16, .19, .16), (y + 2.05 - f * .9).step(.35, -.25) * .75)
        return n.bsdf(base=base, rough=.9, normal=n.bump(f + g, .35, .03))
    w = plane('wall', (14, 7), None, loc=(0, 1.15, 1.0), rot=(math.pi / 2, 0, 0)); w.data.materials.append(mat('wall', wl))
    plane('road', (14, 8), phmat('road', 'grey_stone_path', scale=.42, val=.62, sat=.4, bump=.05, tint=(1, .94, .86)), loc=(0, -2.85, -1.0))
    sun((.50, .74, -.36), 6.0, .010, 3900); world(color=(.30, .42, .66), strength=.65); blur(.45)

@shot(spp=32, scale=.9)
def clock(N):
    cam('front', r=1, lens=85, z0=0, dof=0, fstop=1.1)
    f_ = lambda n: n.img(f'{TEX}/clock.png', n.xyz(n.sep(n.co())[0] * .49 + .5, n.sep(n.co())[1] * .49 + .5, 0), ext='EXTEND')
    def face(n): c = f_(n); r, _ = n.polar(); return n.bsdf(base=n.mix((.012, .012, .014), (.86, .85, .80), c), rough=.35, emit=n.mix((0, 0, 0), (1, .95, .84), c), emits=n.maprange(r, .2, 1, .95, .62))
    def rot(o, a=0): o.rotation_euler = (math.pi / 2, 0, a); return o
    rot(lathe('face', [(0, 0), (.5, 0), (.975, 0)], mat('face', face), 200)); st = mat('st', lambda n: n.bsdf(base=(.07, .085, .10), metal=.6, rough=n.noise(None, 8, 4) * .2 + .22, coat=.4)); rot(lathe('case', smoothprof([(.955, .0), (.965, .05), (.985, .085), (1.0, .08), (1.02, .06), (1.09, .02), (1.11, -.06), (1.11, -.5)], 6), st, 256))
    gl = rot(lathe('glass', [(0, .062), (.5, .060), (.96, .045)], mat('gl', lambda n: n.mixs(n.transparent(), n.bsdf(base=(1, 1, 1), rough=.02, spec=1), n.fresnel(1.5) * .9)), 128))
    bk = mat('bk', base=(.012, .012, .014), rough=.4); rd = mat('rd', base=(.72, .018, .012), rough=.35)
    def hand(L, w, m, y, ang, tail=.18, tip=None):
        o = mesh('hand', [(-w, 0, -tail), (w, 0, -tail), (w * (tip or .72), 0, L), (-w * (tip or .72), 0, L)], [(0, 1, 2, 3)], m, smooth=False, loc=(0, -y, 0)); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .008; 
        if callable(ang): anim(o, 'rotation_euler', lambda f: (0, ang(f), 0), N)
        else: o.rotation_euler = (0, ang, 0)
        return o
    m_ = 59 * 2 * math.pi / 60; hand(.56, .038, bk, .014, 11.983 * 2 * math.pi / 12); hand(.86, .028, bk, .022, m_)
    sec = lambda f: 2 * math.pi * (56 / 60 + (f // 3) / 60 + (.12 / 60 if f % 3 == 0 else 0)); h = hand(.62, .009, rd, .030, sec, .26, 1); d = rot(lathe('sd', [(0, .004), (.060, .004), (.060, -.004)], rd, 40)); d.parent = h; d.location = (0, 0, .66); rot(lathe('pin', [(0, .042), (.034, .040), (.036, .0)], rd, 40))
    # 站台：钢架、灯、远处的人，全虚掉
    for s in (-1, 1): tube('br', [(s * .42, .25, 1.0), (s * .42, .25, 3)], .035, st, 14)
    box('beam', (12, .35, .30), st, .02, loc=(0, .25, 1.72)); la = mat('la', base=(0, 0, 0), emit=(1, .80, .52), emits=9.0); cl = mat('cl', base=(0, 0, 0), emit=(.60, .78, 1.0), emits=6.0); rng = R(4); sp = ball('b', .10, la, 16, loc=(0, -50, 0)); sp2 = ball('b2', .10, cl, 16, loc=(0, -50, 0))
    for s in (-1, 1):
        for k in range(12): y = 3 + k * 1.7; inst(sp, (s * (2.3 + .10 * k), y, 1.45 - .02 * k), scale=(2.0, .5, .25)); inst(sp2, (s * (4.6 + .3 * k), y + 1, .55), scale=.7)
        for k in range(14): y = 4 + k * 1.5; box('col', (.18, .18, 6), st, loc=(s * (3.1 + .06 * k), y, -.6))
    for k in range(40): inst(rng.choice((sp, sp2, sp)), (rng.uniform(-9, 9), rng.uniform(16, 30), rng.uniform(-2.6, 1.4)), scale=rng.uniform(.4, 1.3))
    plane('fl', (30, 50), phmat('fl', 'granite_tile', scale=.35, val=.5, rough=.12, bump=.004), loc=(0, 20, -3.0)); box('train', (2.0, 40, 2.3), mat('tr', lambda n: n.bsdf(base=(.75, .78, .82), rough=.2, coat=.6, emit=(1, .82, .55), emits=((n.sep(n.co())[2] - .25).abs().lt(.32)) * ((n.sep(n.co())[1] * .8).frac() - .5).abs().lt(.32) * 3.0)), loc=(-4.7, 24, -1.75)); box('roof', (30, 60, .2), mat('rf', base=(.05, .06, .08), rough=.8), loc=(0, 20, 3.4))
    world(color=(.030, .055, .115), strength=1); area((-2.6, -3.4, 2.6), 110, 1.4, 5200, (0, 0, 0)); area((3.5, -1, -1), 40, 1, (.5, .7, 1), (0, 0, 0))

@shot(spp=32, scale=.85)
def tunnel(N):
    cam('front', r=1, lens=26, z0=0); v0 = .34
    def wl(n):
        x, y, z = n.sep(n.co()); g = n.noise(n.map(n.co(), scale=(3, .5, 3)), 2.5, 6, .65); a = n.math('ARCTAN2', z, x); pan = ((a * 3.0).frac() - .5).abs().step(.47, .49).max(((y * .9).frac() - .5).abs().step(.47, .49)); return n.bsdf(base=n.mix(n.mix((.030, .034, .040), (.075, .080, .088), g), (.03, .03, .03), pan), rough=.35, spec=.6, normal=n.bump(g - pan, .5, .03))
    # 圆形隧道，洞口正好是那个圆；灯带一圈圈往后掠
    y = np.linspace(-9, 0, 60); th = np.linspace(0, 2 * np.pi, 128, endpoint=False); Y, T = np.meshgrid(y, th, indexing='ij'); i = np.arange(60 * 128).reshape(60, 128); j = np.roll(i, -1, 1); e = link(bpy.data.objects.new('mv', None)); mesh('tube', np.stack([np.cos(T), Y, np.sin(T)], -1).reshape(-1, 3), np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4), mat('wl', wl))
    lm = mat('lm', base=(0, 0, 0), emit=(.70, .88, 1.0), emits=3.2); lw = mat('lw', base=(0, 0, 0), emit=(1.0, .68, .34), emits=4.0); th2 = np.linspace(.10, math.pi - .10, 60); G = 1.5
    for k in range(9): o = tube('arc', [(.975 * math.cos(t), -k * G - .3, .975 * math.sin(t)) for t in th2], .012, lm, 6); o.parent = e
    for s in (-1, 1):
        for k in range(20): o = box('lp', (.02, .30, .05), lw, loc=(s * .955, -k * G * .5 - .3, -.18)); o.parent = e
    anim(e, 'location', lambda f: (0, -v0 * f, 0), N)
    # 道床、钢轨
    slab = phmat('sl', 'large_grey_tiles', scale=1.2, val=.35, rough=.35); plane('bed', (1.4, 60), slab, loc=(0, 20, -.72)); rl = mat('rl', base=(.70, .72, .75), metal=1, rough=.18)
    for x in (-.30, .30): box('rail', (.028, 60, .05), rl, loc=(x, 20, -.695))
    for k in range(60): o = box('slp', (.95, .16, .03), mat('slp', base=(.12, .12, .12), rough=.7) if k == 0 else bpy.data.materials['slp'], loc=(0, -9 + k * .5, -.715)); o.parent = e
    # 洞外：雪野、群山、朝阳
    def mt(seed, y, h, base, col, w=60):
        g = np.random.default_rng(seed); xs = np.linspace(-w, w, 500); z = np.zeros(500)
        for o in range(8): fr = .035 * 2 ** o; z += (1 - np.abs(np.sin(xs * fr * 3.1 + g.uniform(0, 6)))) * .5 ** o
        z = base + h * z; V = np.concatenate([np.stack([xs, np.full(500, y), np.full(500, -8.)], -1), np.stack([xs, np.full(500, y), z], -1)]); q = np.arange(499); m = mat('mt%d' % seed, lambda n: n.emit(n.mix(col, tuple(min(1, c * 1.7 + .06) for c in col), (n.sep(n.geo())[2] + n.noise(n.geo(), .35, 7, .7) * h * 1.2).step(base + h * .85, base + h * 1.7)), 1)); mesh('mt', V, np.stack([q, q + 1, q + 501, q + 500], -1), m, smooth=False)
    mt(1, 58, 4.0, .6, (.42, .46, .62)); mt(2, 42, 2.6, -.3, (.24, .29, .44), 45); mt(3, 28, 1.3, -.9, (.10, .14, .24), 32)
    plane('snow', (120, 60), mat('sn', lambda n: n.emit(n.mix((.66, .72, .92), (1.05, .86, .70), n.noise(n.map(n.geo(), scale=(.3, .05, 1)), 1, 5, .6)), .95)), loc=(0, 30.2, -.80))
    def sky(n): x, y, z = n.sep(n.co()); return n.emit(n.mix(n.ramp((z + 1) / 22, [(0, (1.6, .95, .50)), (.22, (1.15, .78, .62)), (.55, (.52, .62, .92)), (1, (.20, .36, .78))]), (4, 2.6, 1.3), n.math('EXPONENT', -(((x - 3.2) ** 2 + (z - 3.6) ** 2) / 1.7))), 1.25)
    v, f, uv = grid(2, 2, -80, 80, -12, 45); mesh('sky', np.stack([v[:, 0], np.full(4, 70.), v[:, 1]], -1), f, mat('sky', sky)); area((0, .5, .2), 9, 1.6, 5200, (0, -4, 0)); world(color=(.006, .008, .012), strength=1); blur(.9)

@shot(spp=32, scale=.9)
def toy(N):
    cam('front', r=1, lens=80, z0=0, dof=0, fstop=.9)
    def rot(o): o.rotation_euler = (math.pi / 2, 0, 0); return o
    def fc(n): uv, x, y, z = disc_uv(n); c = n.img(f'{TEX}/toy.png', uv, ext='EXTEND'); return n.bsdf(base=n.hsv(c, s=1.1, v=1.0), rough=.38, coat=.35, coatr=.15, sss=.05, normal=n.bump(n.noise(None, 45, 4, .6), .12, .006))
    rot(lathe('face', [(0, .012), (.6, .010), (.955, .0)], mat('fc', fc), 200)); red = mat('red', lambda n: n.bsdf(base=n.mix((.50, .014, .010), (.24, .008, .006), n.noise(None, 9, 5).step(.45, .7)), rough=.22, coat=1, coatr=.05)); rot(lathe('rim', smoothprof([(.950, .004), (.958, .028), (.985, .030), (1.0, .010), (1.005, -.05), (1.03, -.30), (1.005, -.55)], 5), red, 256))
    br = mat('br', base=(.92, .62, .22), metal=1, rough=.25); st = ball('st', .021, br, 16, loc=(0, 90, 0))
    for k in range(40): a = 2 * math.pi * k / 40; inst(st, (.978 * math.cos(a), -.030, .978 * math.sin(a)))
    wood = phmat('hd', 'rosewood_veneer1', scale=1.0, val=1.4, coat=.7); H = np.linspace(0, 1, 24); tube('hd', np.stack([0 * H, 0 * H + .22, -1.0 - 1.4 * H], -1), np.interp(H, [0, .04, .10, .2, .6, 1], [.10, .10, .055, .060, .070, .075]), wood, 28); cord = mat('cord', base=(.75, .05, .03), rough=.6, sheen=.5); bd = mat('bd', lambda n: n.bsdf(base=n.mix((.82, .10, .04), (.90, .66, .20), ((n.sep(n.co())[2] * 9).frac() - .5).abs().step(.40, .44)), rough=.2, coat=1, coatr=.04))
    for s in (-1, 1):
        # 两颗弹丸甩起来
        for f in range(-1, N + 1): pass
        b = ball('bd', .105, bd, 36); ang = lambda f, s=s: (.95 if s < 0 else -.35) * math.cos(f * .95 + (0 if s < 0 else .6)) + (.15 if s < 0 else .1)
        A = Vector((s * 1.03, .22, .0)); L = .78
        def pos(f, s=s, A=A, ang=ang): t = ang(f); return A + Vector((s * L * math.cos(t), -.28 * abs(math.sin(t * .8)), L * math.sin(t)))
        anim(b, 'location', lambda f, pos=pos: pos(f), N); c = tube('cd', [(0, 0, z) for z in np.linspace(0, 1, 6)], .012, cord, 8); c.rotation_mode = 'QUATERNION'; c.location = A
        for f in range(-1, N + 1): d = pos(f) - A; c.rotation_quaternion = d.to_track_quat('Z', 'Y'); c.scale = (1, 1, d.length); c.keyframe_insert('rotation_quaternion', frame=f); c.keyframe_insert('scale', frame=f)
        ball('eye', .035, br, 20, loc=A)
    # 背景：花布和窗光
    fl = mat('fl', lambda n: n.bsdf(base=n.mix(n.mix((.05, .26, .24), (.02, .13, .14), n.noise(None, .8, 3)), n.mix((.80, .10, .16), (.92, .55, .55), n.voro(n.co(), 1.15).step(.10, .22)), (1 - n.voro(n.co(), 1.15).step(.30, .34))), rough=.8, sheen=.3)); plane('bg', (18, 10), fl, loc=(0, 3.4, 0), rot=(math.pi / 2, 0, 0)); world(hdri='studio_kominka_02', strength=.32); area((-3, -3.2, 2.6), 230, 1.2, 4600, (0, 0, 0)); area((3.2, -1.2, 1), 60, .8, 6500, (0, 0, 0)); area((-3, 1, 3), 110, 1.4, 3400, (0, 3.4, 0)); blur(.5)
