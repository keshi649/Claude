# 夜里的摩天轮：站在江边，对岸是虚成光斑的城。
from lib import *
R = random.Random

@shot(spp=36, scale=.9)
def wheel(N):
    cam('front', r=1, lens=58, z0=0, soft=(60, 22)); rng = R(5); K = 36; e = link(bpy.data.objects.new('wh', None)); rot = lambda f: .0105 * f; anim(e, 'rotation_euler', lambda f: (0, rot(f), 0), N)
    up = lambda o: (setattr(o, 'rotation_euler', (math.pi / 2, 0, 0)), setattr(o, 'parent', e), o)[2]
    st = mat('st', base=(.55, .57, .62), metal=.7, rough=.35)
    def hue(n, t): return n.ramp(t, [(0, (.10, .30, 1.0)), (.22, (.45, .10, 1.0)), (.45, (1.0, .06, .42)), (.62, (1.0, .22, .06)), (.80, (.75, .08, .70)), (1, (.10, .30, 1.0))])
    def led(n):
        r, th = n.polar(); t = (th / (2 * math.pi) + 1 + value(n, lambda f: f * .022, N)).frac(); b = ((th * 72 / (2 * math.pi)).frac() - .5).abs() * 2; ch = ((th * 6 / (2 * math.pi) - value(n, lambda f: f * .16, N, 'ch')).frac()); return n.emit(hue(n, t), (1 - b.step(.55, .80)) * (ch ** 3 * 9 + 3.2))
    def led2(n):
        r, th = n.polar(); t = (th / (2 * math.pi) + 1 + value(n, lambda f: f * .022, N)).frac(); ch = (r * 2.2 - value(n, lambda f: f * .13, N, 'ch')).frac(); return n.emit(n.mix(hue(n, t), (1, .85, .8), ch ** 6 * .5), (ch ** 3 * 5.5 + .7) * n.maprange(r, .05, .95, .8, 1.2))
    L1, L2 = mat('led', led), mat('led2', led2)
    for y in (-.055, .055):
        for r_, w in ((1.0, .0085), (.905, .006)): o = up(ring('rim', r_, w, st, 288, 8)); o.location = (0, y, 0)
        o = up(ring('lr', .9925, .0070, L1, 576, 8)); o.location = (0, y - .010, 0); o = up(ring('lr2', .905, .0040, L1, 576, 6)); o.location = (0, y - .008, 0); o = up(ring('lr3', .52, .0040, L1, 360, 6)); o.location = (0, y - .006, 0)
        V = []; F = []
        for k in range(K):
            a = k * 2 * math.pi / K; d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]) * .0030; k0 = len(V); V += [d * .07 - q, d * .07 + q, d * .985 + q, d * .985 - q]; F.append((k0, k0 + 1, k0 + 2, k0 + 3))
        o = up(mesh('sp', V, F, L2, smooth=False)); o.location = (0, y - .004, 0); P = []
        for k in range(K * 2 + 1): a = k * math.pi / K; r_ = 1.0 if k % 2 else .905; P.append((r_ * math.cos(a), r_ * math.sin(a), 0))
        o = up(tube('zz', P, .0032, st, 6)); o.location = (0, y, 0)
    for k in range(K): a = k * 2 * math.pi / K; o = tube('ax', [(math.cos(a), -.06, math.sin(a)), (math.cos(a), .06, math.sin(a))], .006, st, 8); o.parent = e
    o = up(lathe('hub', smoothprof([(0, .10), (.05, .10), (.075, .07), (.08, 0), (.075, -.07), (.05, -.10), (0, -.10)], 5), st, 60)); o = up(lathe('hubl', [(0, .108), (.052, .108)], mat('hl', base=(0, 0, 0), emit=(1, .82, .55), emits=7), 48)); o.location = (0, -.0, 0)
    o = up(ring('hr', .064, .005, L1, 90, 6)); o.location = (0, -.104, 0)
    # 座舱：始终竖直挂着，窗里亮着暖光
    gl = mat('gl', lambda n: n.emit(n.mix((1, .55, .20), (1, .74, .42), n.info('Random')), n.info('Random') * 2.0 + 1.3)); sh = mat('sh', base=(.82, .84, .88), rough=.3, coat=.6)
    g = link(bpy.data.objects.new('cab', None)); body = lathe('cb', smoothprof([(0, .034), (.020, .032), (.030, .020), (.032, .0), (.030, -.020), (.022, -.032), (0, -.034)], 5), sh, 32); win = lathe('cw', [(.0325, .013), (.0335, .0), (.0325, -.013)], gl, 32); arm = tube('ca', [(0, 0, .034), (0, 0, .062)], .0035, st, 6)
    for o in (body, win, arm): o.location = (0, 60, 0)
    for k in range(K):
        a = k * 2 * math.pi / K + math.pi / K; c = link(bpy.data.objects.new('c', None)); anim(c, 'location', lambda f, a=a: (1.0 * math.cos(a - rot(f)), 0, 1.0 * math.sin(a - rot(f)) - .058), N)
        for o in (body, win, arm): q = inst(o); q.parent = c
    # 支架：两个人字
    for y in (-.13, .13):
        for s in (-1, 1): tube('leg', [(0, y * .7, 0), (s * .47, y * 1.5, -1.30)], [.016, .024], st, 14)
        tube('lx', [(-.30, y * 1.25, -.83), (.30, y * 1.25, -.83)], .010, st, 10)
    # 岸边的平台、栏杆上的灯串、几棵缠着灯的树
    dk = mat('dk', base=(.03, .032, .04), rough=.6); box('dock', (9, 1.1, .12), dk, loc=(0, .15, -1.30)); bul = ball('bl', .0075, mat('bm', base=(0, 0, 0), emit=(1, .62, .26), emits=9), 8, loc=(0, 60, 0))
    for k in range(150): x = -3 + k * .04; inst(bul, (x, -.36, -1.135 - .022 * abs(math.sin(x * 5))))
    for k in range(26): x = -3 + k * .24; tube('ps', [(x, -.36, -1.24), (x, -.36, -1.13)], .004, dk, 6)
    for x in (-2.35, -1.75, 1.62, 2.30):
        for q in range(230): h = rng.random() ** .8; w = .24 * (1 - (h - .35) ** 2 * 1.6) * (h > .22) + .012; a = rng.uniform(0, 6.283); inst(bul, (x + w * math.cos(a) * rng.uniform(.3, 1), .10 + w * math.sin(a), -1.24 + h * .72), scale=rng.uniform(.5, .95))
    # 江水：长长的倒影
    plane('river', (400, 220), mat('rv', lambda n: n.bsdf(base=(.004, .008, .018), rough=.10, spec=.9, ior=1.33, normal=n.bump(n.noise(n.map(n.co(), scale=(.5, 2.6, 1)), 1.6, 4, .6, w=value(n, lambda f: f * .06, N)), .7, .10))), loc=(0, 111, -1.42))
    # 对岸的城：几百扇窗，虚成光斑
    cs = [(1, .50, .16), (1, .72, .38), (1, .80, .60), (.35, .60, 1.0), (1, .16, .12), (.95, .22, .60), (.30, 1.0, .75)]; bs = [ball('b%d' % i, .20, mat('bk%d' % i, base=(0, 0, 0), emit=c, emits=26), 8, loc=(0, -400, 0)) for i, c in enumerate(cs)]
    for t in range(46):
        x = rng.uniform(-68, 68); h = rng.uniform(1.5, 17) * (1.0 if abs(x) > 14 else .75); w = rng.uniform(1.2, 3.4); y = rng.uniform(62, 96); box('bd', (w * 2, 2, h + 2), dk, loc=(x, y + 1.4, -1.4 + h / 2))
        for q in range(int(6 + h * 2.4)): inst(bs[rng.choice((0, 0, 1, 1, 2, 2, 3, 4, 5, 6))], (x + rng.uniform(-w, w), y, -1.0 + rng.random() * h), scale=rng.uniform(.25, .80))
    for q in range(130): inst(bs[rng.choice((0, 1, 1, 2))], (rng.uniform(-72, 72), rng.uniform(56, 62), -1.15), scale=rng.uniform(.4, .8))
    world(hdri='qwantani_dusk_2_puresky', strength=.11, rot=2.4, sat=1.5); area((-2.5, -4, 1.5), 26, 2, (.55, .62, 1.0), (0, 0, 0)); area((2.4, -3, -1), 14, 1.5, (1, .55, .30), (0, 0, -.3)); blur(.5)
