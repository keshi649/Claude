# 一整桌菜：把前面做过的盘子碗原样请上桌，一圈人坐满，只空着一个位子
from lib import *
from sc_a import silk, disc_uv, chops
from people import hand
import sc_a, sc_c, sc_d
R = random.Random

def capture(fn, N, s, x=0, y=0, z=0, rz=0, rmax=1.12, parent=None):
    """跑一遍别的镜头，只留圆里的东西，缩小了摆到 (x, y)。"""
    old = set(bpy.data.objects); fn(N); new = [o for o in bpy.data.objects if o not in old]; e = link(bpy.data.objects.new('g_' + fn.__name__, None)); bpy.context.view_layer.update()
    new = [o.name for o in new]
    for o in new:
        o = bpy.data.objects.get(o)
        if o is None or o.parent is not None: continue
        big = o.type == 'MESH' and max(o.dimensions[:2]) > 3.2
        if o.type in ('LIGHT', 'CAMERA') or big or (o.location.z > -5 and math.hypot(o.matrix_world.translation.x, o.matrix_world.translation.y) > rmax):
            for c in list(o.children): bpy.data.objects.remove(c)
            bpy.data.objects.remove(o)
        else: o.parent = e
    for o in list(e.children):
        if o.type == 'MESH' and len(o.data.vertices):                     # 摆在圆外、原点却在中间的（筷子之类）
            c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3); m = c.mean(0)
            if math.hypot(m[0] * o.scale[0] + o.location.x, m[1] * o.scale[1] + o.location.y) > rmax and o.location.z > -5: bpy.data.objects.remove(o)
    e.scale = (s,) * 3; e.location = (x, y, z); e.rotation_euler = (0, 0, rz); e.parent = parent; return e

def sitter(ang, col, hair=(.012, .010, .010), r=1.255, kid=1.0, reach=(.42, .44), N=24, seed=0, food=None, style='short', grey=False):
    """从头顶看下去的一个人：头发、肩膀、两只伸到桌上的手。"""
    rng = R(seed); e = link(bpy.data.objects.new('p', None)); e.location = (r * math.cos(ang), r * math.sin(ang), 0); e.rotation_euler = (0, 0, ang + math.pi / 2); k = kid
    def kf(n):
        t = n.map(n.co('UV'), scale=(26, 9, 1)) if True else None; u, v, w = n.sep(n.co('UV')); a = (u * 46).frac(); st = ((v * 60 + ((a - .5).abs() * 1.6)).frac() * math.pi).sin() * (a * math.pi).sin(); g = n.noise(None, 9, 4, .6); c = n.mix(tuple(x * .30 for x in col), tuple(min(1, x * 1.15) for x in col), st * .75 + g * .35)
        return n.bsdf(base=c, rough=.92, sheen=.35, sheent=tuple(min(1, x * 1.4 + .06) for x in col), spec=.15, normal=n.bump(st + g * .4, .9, .012))
    kn = mat('knit%d' % seed, kf)
    def add(o): o.parent = e; return o
    # 躯干：肩膀一圈一圈往下
    P = [(.0, .335), (.35, .325), (.72, .275), (.95, .16), (1.0, .02), (.96, -.2), (.94, -.5)]
    add(lathe('torso', smoothprof(P, 6), kn, 64, scale=(.265 * k, .155 * k, k), fn=lambda Rr, T, Z: (Rr * (1 + .06 * np.cos(2 * T)), T, Z + .02 * np.sin(T * 3 + seed)))); add(ring('col', .085, .024, kn, 48, 10, z=.335 * k, scale=(1, .95, 1)))
    sk = bpy.data.materials.get('skin') or mat('skin', lambda n: n.bsdf(base=n.mix((.60, .36, .25), (.52, .28, .19), n.noise(None, 9, 4)), rough=.45, sss=.15, sssr=(1, .35, .2), ssss=.01))
    # 头
    def hr(n):
        x, y, z = n.sep(n.co()); r_ = n.math('SQRT', x * x + y * y); th = n.math('ARCTAN2', y + .02, x); st = n.noise(n.xyz(th.sin() * 14 + r_ * 5, th.cos() * 14 - r_ * 3, r_ * 2.2), 3.2, 5, .72); c2 = tuple(min(1, c * 1.9 + .006) for c in hair); c0 = tuple(c * .35 for c in hair); return n.bsdf(base=n.mix(c0, c2, st.step(.3, .7)), rough=.46, spec=.35, normal=n.bump(st, 1.0, .03))
    hm = mat('hair%d' % seed, hr); H = add(link(bpy.data.objects.new('hd', None))); 
    h = ball('hair', .108, hm, 64); h.scale = (.95, 1.13, 1.0); h.parent = H; f = ball('face', .098, sk, 40); f.location = (0, .024, -.03); f.scale = (.86, 1.0, 1.05); f.parent = H; nz = ball('nose', .016, sk, 14); nz.location = (0, .128, -.045); nz.scale = (.8, 1.2, 1); nz.parent = H
    for s in (-1, 1): ear = ball('ear', .024, sk, 14); ear.location = (s * .096, .012, -.045); ear.scale = (.4, .8, 1.2); ear.parent = H
    if style == 'buns':
        rd = mat('rib%d' % seed, base=(.75, .02, .02), rough=.5)
        for s in (-1, 1): b = ball('bn', .046, hm, 32); b.location = (s * .080, -.015, .055); b.parent = H; q = ring('rb', .036, .010, rd, 32, 8); q.location = (s * .066, -.010, .036); q.rotation_euler = (0, s * .8, 0); q.parent = H
    if style == 'long': b = ball('lh', .115, hm, 40); b.location = (0, -.055, -.10); b.scale = (.95, .72, 1.5); b.parent = H
    if style == 'bun': b = ball('bn', .046, hm, 32); b.location = (0, -.112, .035); b.parent = H; q = tube('pin', [(-.07, -.115, .05), (.07, -.11, .045)], .005, mat('jade%d' % seed, base=(.25, .55, .35), rough=.1), 8); q.parent = H
    ph = rng.uniform(0, 6); anim(H, 'location', lambda q: (.006 * math.sin(q * .22 + ph), .045 * k + .008 * math.sin(q * .16 + ph), .52 * k), N); anim(H, 'rotation_euler', lambda q: (-.30 + .05 * math.sin(q * .2 + ph), .03 * math.sin(q * .25 + ph), .12 * math.sin(q * .15 + ph) + rng.uniform(-.0, .0)), N)
    # 手臂
    for s, L in ((1, reach[0]), (-1, reach[1])):
        a = e_ = None; g = link(bpy.data.objects.new('arm', None)); g.parent = e; wr = Vector((s * .135 * k, L, .062)); pts = smoothprof([(s * .205 * k, .0), (s * .255 * k, .10), (s * .225 * k, .26 * k), (wr.x, wr.y)], 8); z = np.interp(np.linspace(0, 1, len(pts)), [0, .35, .7, 1], [.25 * k, .10, .062, .062]); rr = np.interp(np.linspace(0, 1, len(pts)), [0, .4, .92, 1], [.074 * k, .062 * k, .046 * k, .050 * k]); o = tube('sl', np.c_[pts, z], rr, kn, 20); o.parent = g
        d = Vector((pts[-1][0] - pts[-6][0], pts[-1][1] - pts[-6][1], 0)).normalized(); X = Vector((d.y, -d.x, 0)); M = Matrix(((X.x, d.x, 0, wr.x + d.x * .075 * k), (X.y, d.y, 0, wr.y + d.y * .075 * k), (0, 0, 1, .055), (0, 0, 0, 1))); hnd = hand(Matrix.Identity(4), s, 1.06 * k, sk); hnd.parent = g; B = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1))); hnd.matrix_local = M @ Matrix.Rotation(-.12, 4, 'X') @ Matrix.Diagonal((s * 1.06 * k, 1.06 * k, 1.06 * k, 1)) @ B
        ph2 = rng.uniform(0, 6); anim(g, 'location', lambda q, ph2=ph2, s=s: (.010 * math.sin(q * .3 + ph2), .018 * math.sin(q * .24 + ph2), .004 * math.sin(q * .4 + ph2)), N)
        if s == 1 and L > .46:
            m = mat('cp%d' % seed, base=(.12, .04, .02), rough=.25, coat=.6)
            for j in (-1, 1): c = tube('cs', [(wr.x + d.x * .13 + X.x * .012 * j, wr.y + d.y * .13 + X.y * .012 * j, .085), (wr.x + d.x * .40 + X.x * .003 * j, wr.y + d.y * .40 + X.y * .003 * j, .070)], [.0052, .0032], m, 8); c.parent = g
    return e

def stool(ang, r, pull=0, rz=0):
    m = bpy.data.materials.get('stool') or phmat('stool', 'rosewood_veneer1', scale=1.2, val=.75, coat=.5); e = link(bpy.data.objects.new('stl', None)); a = lathe('seat', smoothprof([(0, .0), (.185, .0), (.200, -.012), (.198, -.04), (.17, -.05)], 5), m, 90); a.parent = e
    c = lathe('cush', smoothprof([(0, .035), (.10, .034), (.165, .022), (.178, .004), (.17, -.004)], 5), mat('cush', lambda n: n.bsdf(base=(.52, .016, .014), rough=.8, sheen=.4, normal=n.bump(n.noise(None, 60, 3), .3, .004))), 80); c.parent = e
    for k in range(4): t = k * math.pi / 2 + .4; q = tube('leg', [(.15 * math.cos(t), .15 * math.sin(t), -.04), (.19 * math.cos(t), .19 * math.sin(t), -.52)], .020, m, 10); q.parent = e
    e.location = ((r + pull) * math.cos(ang), (r + pull) * math.sin(ang), -.30); e.rotation_euler = (0, 0, rz); return e

@shot(spp=32, scale=.85)
def table(N):
    rng = R(3); sus = link(bpy.data.objects.new('susan', None)); anim(sus, 'rotation_euler', lambda f: (0, 0, .0075 * f), N)
    P = lambda a, r: (r * math.cos(a), r * math.sin(a)); T = .030
    capture(SC['hotpot'][0], N, .275, 0, 0, T, .2, 1.18, sus)
    ds = [(SC['fish'][0], .195), (SC['steamer'][0], .160), (SC['dumpling'][0], .185), (SC['tangyuan'][0], .130), (SC['mooncake'][0], .105), (SC['harvest'][0], .0)]
    A = [k * 2 * math.pi / 9 + .32 for k in range(9)]
    capture(ds[0][0], N, .200, *P(A[0], .515), T, 1.2, 1.02, sus); capture(ds[1][0], N, .158, *P(A[2], .515), T, 0, 1.02, sus); capture(ds[2][0], N, .178, *P(A[4], .515), T, 0, 1.02, sus); capture(ds[3][0], N, .140, *P(A[6], .51), T, 0, 1.02, sus)
    wh = mat('pwh', base=(.86, .87, .86), rough=.1, coat=.5, coatr=.04)
    def plate(x, y, s, m=wh): o = lathe('pl', smoothprof([(0, .02), (.62, .022), (.80, .07), (.98, .13), (1, .125), (.8, .04), (.6, 0)], 8), m, 110, loc=(x, y, T), scale=(s, s, s)); o.parent = sus; return o
    def put(o): o.parent = sus; return o
    # 红烧肉
    x, y = P(A[1], .50); plate(x, y, .135); pk = mat('pork', lambda n: n.bsdf(base=n.mix(n.mix((.22, .035, .010), (.40, .10, .030), n.noise(None, 20, 3)), (.62, .30, .13), ((n.sep(n.co())[2] * 34).sin() * .5 + .5) * .5), rough=.12, coat=1, coatr=.05))
    for k in range(26): a, q = rng.uniform(0, 6.28), math.sqrt(rng.random()) * .072; put(box('pk', (.034, .034, .030), pk, .006, loc=(x + q * math.cos(a), y + q * math.sin(a), T + .022 + rng.random() * .035 * (1 - q / .09)), rot=(rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3))))
    # 一盘虾
    x, y = P(A[3], .50); plate(x, y, .135); sh = bpy.data.materials['shrimp']
    for q, K in ((.082, 13), (.045, 7)):
        for k in range(K): a = k * 2 * math.pi / K; t = np.linspace(-.3, 3.3, 18); put(tube('sh', np.stack([.024 * np.cos(t), .024 * np.sin(t), .003 * t], -1), np.interp(np.linspace(0, 1, 18), [0, .1, .4, .9, 1], [.003, .0095, .010, .004, .001]), sh, 10, loc=(x + q * math.cos(a), y + q * math.sin(a), T + .022 + (.09 - q) * .25), rot=(0, 0, a)))
    # 清炒青菜
    x, y = P(A[5], .50); plate(x, y, .135); vm = bpy.data.materials['veg']; vg = [o for o in bpy.data.objects if o.name.startswith('vg')]
    for k in range(30):
        u_, f_, _ = grid(12, 7, 0, 1, -1, 1); u, w = u_[:, 0], u_[:, 1]; wd = np.sin(np.pi * np.clip(u * .8 + .16, 0, 1)) ** .8 * .024; a = rng.uniform(0, 6.28); put(mesh('vv', np.stack([u * .10, w * wd, .015 * np.sin(u * 3) + .006 * np.sin(u * 14 + k) * np.abs(w)], -1), f_, vm, loc=(x + rng.uniform(-.05, .05) - .05 * math.cos(a), y + rng.uniform(-.05, .05) - .05 * math.sin(a), T + .02 + k * .0016), rot=(rng.uniform(-.3, .3), rng.uniform(-.2, .2), a)))
    # 春卷、砂糖橘
    x, y = P(A[7], .50); plate(x, y, .130); rm = mat('sr', lambda n: n.bsdf(base=n.mix((.70, .36, .09), (.46, .17, .03), n.noise(None, 26, 5, .7)), rough=.35, coat=.4, normal=n.bump(n.noise(None, 60, 4), .5, .003)))
    for k in range(9): lay = 0 if k < 5 else 1 if k < 8 else 2; i = k - (0, 5, 8)[lay]; o = put(tube('sr', [(-.052, 0, 0), (-.048, 0, 0), (0, 0, 0), (.048, 0, 0), (.052, 0, 0)], [.010, .0165, .0175, .0165, .010], rm, 14, loc=(x + (i - (4, 2, 0)[lay] / 2) * .036, y, T + .028 + lay * .030), rot=(0, 0, 1.57 + rng.uniform(-.08, .08))))
    x, y = P(A[8], .50); plate(x, y, .120, mat('cd', base=(.45, .66, .58), rough=.12, coat=.5)); om = mat('om', lambda n: n.bsdf(base=n.mix((.92, .30, .015), (.95, .42, .03), n.noise(None, 7, 3)), rough=.32, coat=.4, coatr=.15, normal=n.bump(n.voro(None, 110), .25, .003))); lf = mat('olf', base=(.05, .20, .03), rough=.3, coat=.4)
    for k, (a, q, h) in enumerate([(i * 2 * math.pi / 6, .060, .040) for i in range(6)] + [(i * 2.094 + .3, .030, .082) for i in range(3)] + [(0, 0, .040), (0, 0, .118)]):
        o = put(ball('or', .031, om, 28, loc=(x + q * math.cos(a), y + q * math.sin(a), T + h), scale=(1, 1, .86))); t = rng.uniform(0, 6); put(mesh('ol', [(0, 0, 0), (.018, .010, .004), (.042, 0, .002), (.018, -.010, .004)], [(0, 1, 2, 3)], lf, loc=(o.location.x, o.location.y, o.location.z + .027), rot=(0, -.2, t)))
    # 转盘和桌面
    wood = phmat('tw', 'rosewood_veneer1', scale=1.1, val=.95, coat=.8, coatr=.06, rough=.3); lz = put(lathe('lazy', smoothprof([(0, T), (.62, T), (.69, T), (.705, T - .002), (.715, T - .010), (.715, .012)], 4), phmat('lz', 'rosewood_veneer1', scale=1.6, val=1.45, coat=1, coatr=.04, rough=.25), 200)); put(ring('lr', .709, .0045, mat('gd', base=(.92, .62, .22), metal=1, rough=.25), 256, 8, z=T))
    lathe('top', smoothprof([(0, 0), (.90, 0), (.955, 0), (.975, -.001), (.990, -.006), (1.0, -.022), (.988, -.046), (.95, -.06)], 5), wood, 256); ring('tr', .945, .004, mat('gd2', base=(.92, .62, .22), metal=1, rough=.3), 256, 8, z=0)
    # 八副碗筷
    seats = [math.pi / 2 + k * math.pi / 4 for k in range(8)]; empty = 5                       # 右下那个位子空着
    bw = mat('bw', lambda n: n.bsdf(base=n.mix((.88, .89, .88), (.05, .11, .38), (n.polar()[0] - .92).abs().lt(.035)), rough=.1, coat=.6)); rice = mat('rice', lambda n: n.bsdf(base=(.90, .88, .82), rough=.5, sss=.3, ssss=.01, normal=n.bump(n.voro(n.map(n.co(), scale=(1, 1, 1)), 24), .9, .05)))
    bp = lathe('bw', smoothprof([(.45, 0), (.80, .35), (1, .70), (.97, .70), (.75, .35), (0, .12)], 6), bw, 80, loc=(0, 0, -9)); rp = lathe('rc', smoothprof([(0, .78), (.5, .72), (.88, .50)], 6), rice, 60, loc=(0, 0, -9)); cp = lathe('cup', smoothprof([(.0, .10), (.6, .10), (.8, .9), (.86, 1.5), (.92, 1.5), (.86, .8), (.66, 0)], 4), mat('gls', lambda n: n.mixs(n.bsdf(base=(1, 1, 1), rough=.02, trans=1, ior=1.3), n.transparent(), n.raypath('Is Shadow Ray'))), 48, loc=(0, 0, -9)); jm = lathe('jc', [(0, 1.1), (.80, 1.1)], mat('jc', base=(.80, .30, .02), rough=.05, coat=1), 40, loc=(0, 0, -9))
    for k, a in enumerate(seats):
        c, s = math.cos(a), math.sin(a); t = Vector((-s, c, 0)); b = Vector((c, s, 0)) * .845; i1 = inst(bp, b - t * .02, scale=.062); 
        if k != 2: inst(rp, b - t * .02, scale=.062)
        p = Vector((c, s, 0)) * .815 + t * .115; inst(cp, p, scale=.030); inst(jm, p, scale=.030)
        if k in (empty, 0, 3): chops(tuple(Vector((c, s, 0)) * .85 - t * .115 + Vector((0, 0, .012))), a, .25, gap=.014, r0=.0050, r1=.0030)
    # 坐着的人
    G = [(0, (.20, .018, .022), (.26, .25, .245), 'short', 1.0, (.30, .50)), (1, (.045, .085, .14), (.014, .011, .010), 'short', 1.0, (.50, .34)), (2, (.42, .35, .26), (.020, .013, .010), 'long', .96, (.36, .52)), (3, (.62, .20, .04), (.016, .012, .010), 'buns', .78, (.34, .35)), (4, (.045, .095, .065), (.012, .010, .010), 'short', 1.02, (.52, .34)), (6, (.55, .52, .47), (.03, .018, .012), 'bun', .95, (.35, .50)), (7, (.13, .055, .10), (.36, .355, .35), 'bun', .95, (.48, .34))]
    for k, col, hr, st, kd, rc in G: sitter(seats[k], col, hr, 1.262 if kd > .8 else 1.20, kd, rc, N, seed=k + 1, style=st); stool(seats[k], 1.27)
    stool(seats[empty], 1.27, .085, .3)
    cam('top', r=1, lens=52, z0=0, soft=(-.52, 13)); plane('floor', 14, phmat('fl', 'stone_tiles_02', scale=.42, val=.55, sat=.6, tint=(1, .88, .74), rough=.35, bump=.01), loc=(0, 0, -.83))
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    world(hdri='studio_kominka_02', strength=.12); o = area((0, 0, 3.2), 52, 1.6, 3500, (0, 0, 0)); o.visible_glossy = False                     # 头顶一盏大灯，不在汤面上留反光
    area((-3.2, 2.9, 1.9), 90, .8, 3300, (0, 0, 0)); area((.4, 2.7, 2.3), 40, .8, 3400, (0, 0, 0)); area((3.6, -1.8, 2.0), 34, 1.1, 6800, (0, 0, 0))
    bpy.context.scene.render.use_motion_blur = False
