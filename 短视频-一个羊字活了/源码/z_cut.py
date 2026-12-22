"""第六段 · 剪纸：红纸一层层立起来；镜头往后一退，原来是一盏灯笼的肚子；小羊撞破窗花纸跳出去"""
import numpy as np, bpy
import bl, tl, kit
from bl import material as M
from tl import sm
from patterns import *
from z_lac import arch, WC, WR
XA, XR = tl.X['cut'], tl.x_of(tl.BREAK); H = 4.5; YB = 4.7                       # 左墙、右边窗花纸、顶高、背板
def red(t, k=1., tr=.22):
    p = t.coord('Object'); n = t.noise(p, 26., 5, .65); c = t.mix(n, (.42*k, .010*k, .010*k), (.70*k, .026*k, .020*k)); return t.mixs(tr, t.bsdf(c, .72, normal=t.bump(n, .006, .6), Sheen_Weight=.1), t.n('ShaderNodeBsdfTranslucent', [(.95*k, .06*k, .03*k, 1)]))
def cream(t):
    p = t.coord('Object'); n = t.noise(p, 9., 6, .68); f = t.noise(t.vm('MULTIPLY', p, (3., 30., 30.)), 3., 3, .6); return t.bsdf(t.mix(t.add(t.mul(n, .6), t.mul(f, .4)), (.80, .72, .60), (.95, .90, .80)), .85, normal=t.bump(t.add(n, f), .010, .5))
def build(c):
    F, T = c.frames, c.T; r1, r2, r3 = M('红纸', red), M('红纸深', lambda t: red(t, .62)), M('红纸浅', lambda t: red(t, 1.25, .35)); cp = M('宣纸', cream)
    def pale(a, b, e=.12): return lambda t: (lambda n: t.adds(t.mixs(.3, t.bsdf(t.mix(n, a, b), .8, normal=t.bump(n, .006, .6)), t.n('ShaderNodeBsdfTranslucent', [(*b, 1)])), t.emit(t.mix(n, a, b), e)))(t.noise(t.coord('Object'), 26., 5, .65))      # 灯箱里的纸透着光，不会发灰
    w1, w2, w3 = M('白纸', pale((.95, .84, .70), (1., .95, .86), .20)), M('粉纸', pale((.92, .30, .18), (1., .46, .30), .14)), M('洒金纸', pale((.95, .58, .20), (1., .76, .36), .16)); w4 = M('浅粉纸', pale((.96, .48, .42), (1., .70, .62), .15)); rng = np.random.default_rng(17)
    gd = M('灯金', lambda t: (lambda n: t.bsdf(t.mix(n, (.80, .46, .14), (1., .74, .34)), .28, Metallic=1.))(t.noise(t.coord('Object'), 8., 3))); g2 = M('洒金', lambda t: t.bsdf((.95, .56, .16), .42, Metallic=.45, Emission_Color=(1., .45, .10, 1), Emission_Strength=.07)); wd = M('灯木', lambda t: (lambda n: t.bsdf(t.mix(n, (.13, .012, .008), (.30, .030, .016)), .22, Coat_Weight=.8, Coat_Roughness=.08))(t.noise(t.vm('MULTIPLY', t.coord('Object'), (1., 9., 9.)), 2., 4)))
    # 地面、背板（透着光）、左墙的纸面
    bl.mesh('纸地', [(XA+.02, -2.3, 0), (XR, -2.3, 0), (XR, YB, 0), (XA+.02, YB, 0)], [(0, 1, 2, 3)], cp, smooth=False)
    def back(t): p = t.coord('Object'); x, y, z = t.xyz(p); n = t.noise(p, 3., 5, .65); d = t.m('SQRT', t.add(t.m('POWER', t.sub(x, XA+6.1), 2.), t.m('POWER', t.sub(z, 2.5), 2.))); g = t.ss(d, 6.5, .8); cc = t.mix(n, (.92, .80, .62), (1., .92, .78)); return t.adds(t.bsdf(cc, .9), t.emit(t.mix(g, (1., .66, .36), (1., .88, .64)), t.mul(t.add(.16, t.mul(g, .40)), t.value(1., '灯芯'))))
    mb = M('背板', back); bl.mesh('背板', [(XA+.02, YB, 0), (XR, YB, 0), (XR, YB, H), (XA+.02, YB, H)], [(0, 1, 2, 3)], mb, smooth=False); bk = [1-.0*sm(T(f)-20.5) for f in F]; kit.keyval(mb, '灯芯', F, bk)
    arch('纸墙', XA+.03, -2.05, YB, H, cp, .10); rg = Point(0, 0).buffer(WR+.34, 80).difference(Point(0, 0).buffer(WR+.02, 80)); n_ = 28
    for i in range(n_): a = TAU*i/n_; R_ = WR+.18; rg = rg.difference(af.translate(af.rotate(closed([(-.11, 0), (0, .055), (.11, 0), (0, -.055)]), a+np.pi/2, origin=(0, 0), use_radians=True), R_*np.cos(a), R_*np.sin(a)))
    rg = unary_union([rg]+[Point((WR+.36)*np.cos(TAU*i/40), (WR+.36)*np.sin(TAU*i/40)).buffer(.085, 14) for i in range(40)]); kit.inst('窗边花', kit.extrude('窗边花', rg, .02, .003, 1, r1, .01), (XA+.095, 0, WC), (np.pi/2, 0, np.pi/2))
    # 一层层立起来的剪纸：(图形, x, y, 大小, 材质)
    G = {}
    def mesh_of(key, fn, mat, d=.016):
        if key not in G: G[key] = kit.extrude(key, fn(), d, .003, 1, mat, d/2)
        return G[key]
    def pop(name, me, x, y, s, lead=None, z=0., flip=1, tilt=0.):
        o = kit.inst(name, me, (x, y, z), s=(s*flip, s, s)); t0 = tl.t_of(x-.0)-(lead if lead is not None else rng.uniform(.62, 1.0)); A = []
        for f in F: q = max(T(f)-t0, 0); e = 1-np.exp(-7.5*q)*np.cos(13*q) if q > 0 else 0; A.append((np.pi/2*e, 0, tilt+.03*np.sin(T(f)*2+x)*e))
        kit.fkeys(o, 'rotation_euler', F, A); return o
    W = XR-XA
    for i, x in enumerate(np.arange(XA+.2, XR-3.7, 2.35)): pop('远山%d' % i, mesh_of('山%d' % (i % 3), lambda i=i: hill(3.4, 1.9, i % 3, 3), w3), x, 3.95, 1.05+.12*(i % 2), .9)
    for i, x in enumerate(np.arange(XA+.05, XR-2.7, 2.0)): pop('近山%d' % i, mesh_of('丘%d' % (i % 3), lambda i=i: hill(2.8, .95, 10+i % 3, 4), w2), x, 2.75, 1.0, .85)
    for i, (x, s) in enumerate(((1.5, 1.), (5.2, 1.12), (8.4, .92))): pop('亭%d' % i, mesh_of('亭', pavilion, r1), XA+x, 2.2+.2*(i % 2), s, .8)
    for i, (x, y, s, fl) in enumerate(((.55, 1.75, .92, 1), (3.35, 1.95, 1.1, -1), (6.9, 1.8, 1.02, 1), (9.2, 2.0, .9, -1))): pop('松%d' % i, mesh_of('松', pine, w3), XA+x, y, s, None, 0., fl)
    # 花丛：茎 + 花 + 叶连成一张纸
    def bush(seed):
        q = np.random.default_rng(seed); g = []
        for k in range(3): a = (-.55, .0, .55)[k]+q.normal(0, .06); L = q.uniform(.55, .85); cc = openc([(0, 0), (a*.4, L*.5), (a, L)], 14); g.append(ribbon(cc, .035)); g.append(place([(flower_cut(seed*5+k), '', 0)], a, L+.16, .27+.05*(k == 1), k)[0][0]); lf = leaf_cut(.40, .11, .3); g += [af.translate(af.rotate(lf, s*52, origin=(0, 0)), *cc[len(cc)//3+4*k]) for s in (-1, 1)]
        return unary_union(g+[box(-.35, 0, .35, .035)])
    for i in range(3): mesh_of('丛%d' % i, lambda i=i: bush(i+1), w4); mesh_of('前丛%d' % i, lambda i=i: bush(i+7), r2)
    for i, x in enumerate(np.arange(XA+.8, XR-.4, .98)): pop('花丛%d' % i, G['丛%d' % (i % 3)], x+rng.uniform(-.2, .2), 1.05+rng.uniform(-.12, .15), rng.uniform(.72, 1.0), None, 0, rng.choice([-1, 1]))
    for i, x in enumerate(np.arange(XA+.6, XR-.3, 1.9)): pop('前花%d' % i, G['前丛%d' % (i % 3)], x, -2.22+rng.uniform(-.06, .06), rng.uniform(.40, .52), .55, -.06, rng.choice([-1, 1]))
    # 太阳、云、喜鹊、挂着的窗花
    sun = Point(0, 0).buffer(.86, 80)
    for r in (.62, .42): sun = sun.difference(Point(0, 0).buffer(r+.022, 60).difference(Point(0, 0).buffer(r-.022, 60)).difference(unary_union([ribbon([(0, 0), (np.cos(a), np.sin(a))], .07) for a in np.linspace(0, TAU, 9)[:-1]+r])))
    sun = unary_union([sun]+[af.rotate(poly([(.93, -.055), (1.30, 0), (.93, .055)]), a, origin=(0, 0), use_radians=True) for a in np.linspace(0, TAU, 33)[:-1]]+[Point(0, 0).buffer(.955, 80).difference(Point(0, 0).buffer(.90, 80))]); o = kit.inst('纸日', kit.extrude('纸日', sun, .02, .003, 1, r1, .01), (XA+6.2, 4.35, 2.9), (np.pi/2, 0, 0), 1.12); kit.fkeys(o, 'rotation_euler', F, [(np.pi/2, T(f)*.35, 0) for f in F])
    cl = kit.extrude('纸云', cloud(), .016, .003, 1, w3, .008); bd = kit.extrude('纸鹊', bird(), .016, .003, 1, r1, .008); th = M('挂线', lambda t: t.bsdf((.35, .02, .015), .7))
    for i in range(11): x, y, z = XA+.6+i*.95+rng.uniform(-.2, .2), rng.uniform(2.5, 4.1), rng.uniform(2.5, 3.9); o = kit.inst('纸云%d' % i, cl, (x, y, z), (np.pi/2, 0, 0), rng.uniform(.5, .85)); kit.fkeys(o, 'location', F, [(x+.12*np.sin(T(f)*1.1+i), y, z+.05*np.sin(T(f)*1.7+i)) for f in F]); bl.tube('云线%d' % i, [(x, y, z), (x, y, H)], .006, th, 5)
    for i in range(7): x0, y, z, ph = XA+1.+i*1.35, rng.uniform(1.4, 3.3), rng.uniform(1.75, 2.9), rng.uniform(0, 6); o = kit.inst('鹊%d' % i, bd, s=rng.uniform(.38, .55)); kit.fkeys(o, 'location', F, [(x0+1.5*(T(f)-18.2-.25*i), y, z+.16*np.sin(T(f)*3+ph)) for f in F]); kit.fkeys(o, 'rotation_euler', F, [(np.pi/2+.35*np.sin(T(f)*11+ph), 0, .10*np.sin(T(f)*3+ph)) for f in F])
    # 地面边上一条回纹
    mv = unary_union(meander(int(W/.36), 1.)); mv = af.scale(mv, .36, .30, origin=(0, 0)); me = kit.extrude('回纹', unary_union([mv, box(0, -.10, W, -.05), box(0, .33, W, .38)]), .012, .0, 1, r1, .013)
    for y in (-1.25, .52): kit.inst('回纹%s' % y, me, (XA+.05, y-(0 if y < 0 else 0), 0))
    # 灯笼的木框：上下横梁、右边立柱、角花、流苏、檐
    def beam(nm, a, b, w, m_): a, b = np.array(a, float), np.array(b, float); d_ = np.abs(b-a); sx, sy, sz = [max(q, w) for q in d_]; v, f = kit.rbox(sx, sy, sz, .02); me_ = kit.joinmesh(nm, [(v, f, 0)]); me_.materials.append(m_); kit.inst(nm, me_, ((a[0]+b[0])/2, (a[1]+b[1])/2, max(a[2], b[2])+(w/2 if d_[2] < w else 0)))
    for y in (-2.42, YB+.1):
        beam('下梁%s' % y, (XA-.3, y, -.10), (XR+.22, y, -.10), .24, wd); beam('下梁金%s' % y, (XA-.3, y-.13*np.sign(1-y), .015), (XR+.22, y-.13*np.sign(1-y), .015), .035, gd); beam('上梁%s' % y, (XA-.3, y, H+.10), (XR+.22, y, H+.10), .26, wd); beam('柱%s' % y, (XR+.10, y, -.3), (XR+.10, y, H+.3), .22, wd)
        for z in (.25, H-.25): beam('柱箍%s%s' % (y, z), (XR+.10, y, z), (XR+.10, y, z+.10), .27, gd)
    beam('侧下梁', (XR+.10, -2.4, -.10), (XR+.10, YB, -.10), .24, wd); beam('侧上梁', (XR+.10, -2.4, H+.10), (XR+.10, YB, H+.10), .26, wd); beam('腰梁', (XA-.3, -2.45, -.62), (XR+.3, -2.45, -.62), .16, wd)
    fr = unary_union(meander(int((W+.4)/.44), 1.)); me = kit.extrude('挂落', unary_union([af.scale(fr, .44, .40, origin=(0, 0)), box(0, -.04, W+.4, .02)]), .05, .006, 1, g2, .025); kit.inst('挂落下', me, (XA-.2, -2.42, -.56), (np.pi/2, 0, 0)); kit.inst('挂落上', me, (XA-.2, -2.42, H-.44), (np.pi/2, 0, 0))
    cn = place([(cloud(), '', 0)], 0, 0, .62)[0][0]; me = kit.extrude('角花', cn, .06, .010, 1, g2, .03)
    for z, s in ((.42, 1), (H-.75, 1)): kit.inst('角花%s' % z, me, (XR-.55, -2.42, z), (np.pi/2, 0, 0), (-1, s, 1))
    # 檐：出挑的琉璃瓦坡顶
    def tile(t): x, y, z = t.xyz(t.coord('Object')); w = t.m('ABSOLUTE', t.m('SINE', t.mul(x, 13.))); return t.bsdf(t.mix(w, (.10, .035, .006), (.95, .58, .14)), .16, normal=t.bump(w, .05, 1.), Coat_Weight=1., Coat_Roughness=.05)
    mt = M('瓦', tile); bl.grid('檐', 40, 14, lambda u, v: np.c_[XA-.6+u*(W+1.7), -3.3+v*3.4, H+.30+1.15*v**1.6+.55*np.clip((u-.82)/.18, 0, 1)**2*(1-v)], mt); bl.tube('檐口', [(XA-.6+u*(W+1.7), -3.32, H+.27+.55*max((u-.82)/.18, 0)**2) for u in np.linspace(0, 1, 60)], .07, gd, 10)
    # 流苏
    ts = M('流苏', lambda t: (lambda w: t.bsdf(t.mix(w, (.35, .012, .010), (.80, .05, .03)), .5, normal=t.bump(w, .01, .8), Sheen_Weight=.5))(t.lin(t.m('SINE', t.mul(t.n('ShaderNodeMath', [t.xyz(t.coord('Object'))[1], t.xyz(t.coord('Object'))[0]], operation='ARCTAN2'), 26.)), -1, 1))); tm = bl.lathe('流苏母', [(1e-3, 0), (.035, -.01), (.05, -.06), (.03, -.10), (.055, -.14), (.075, -.40), (.085, -.75), (1e-3, -.75)], ts, 32); bpy.context.scene.collection.objects.unlink(tm); bm = bl.sphere('灯珠', .06, mat=gd, seg=24, rings=12); bpy.context.scene.collection.objects.unlink(bm)
    for i, (x, y, z) in enumerate([(XR+.12, -2.45, -.72)]+[(XA+.4+k*1.6, -2.45, -.72) for k in range(int(W/1.6))]+[(XR+1.05, -3.3, H+.72)]): o = kit.inst('流苏%d' % i, tm.data, (x, y, z-.10), s=1.2); kit.fkeys(o, 'rotation_euler', F, [(.10*np.sin(T(f)*2.6+i), .13*np.sin(T(f)*2.2+i*.7), 0) for f in F]); kit.inst('珠%d' % i, bm.data, (x, y, z-.03))
    # 右边那张窗花纸：先被珠子打个洞，再被小羊撞成碎片
    from scipy.spatial import Voronoi
    pn = box(-2.3, 0, YB, H).difference(place([(chuanghua(), '', 0)], 1.2, 2.2, 1.5)[0][0].buffer(0).symmetric_difference(Point(1.2, 2.2).buffer(1.44, 64)).intersection(Point(1.2, 2.2).buffer(1.44, 64))); P0 = np.r_[rng.normal((0, 1.5), (.75, .75), (70, 2)), rng.uniform((-2.3, 0), (YB, H), (40, 2)), [(-60, -60), (60, -60), (60, 60), (-60, 60)]]; V = Voronoi(P0); tb = tl.t_of(XR-tl.V0*.0-1.8)
    for i in range(110):
        rg_ = V.regions[V.point_region[i]]
        if -1 in rg_ or not rg_: continue
        q = Polygon(V.vertices[rg_]).buffer(0).intersection(pn); p = P0[i]
        if q.is_empty or q.area < 1e-3: continue
        q = af.translate(q, -p[0], -p[1]); me = kit.extrude('碎%d' % i, q, .012, 0, 1, r3 if i % 4 else r1, .006); o = kit.inst('碎%d' % i, me); d = np.hypot(p[0], p[1]-1.75); bead_ = np.hypot(p[0], p[1]-.36) < .36; go = tb if bead_ else tl.BREAK-.10+.05*max(d-.9, 0); hit = d < 1.45 or bead_; v = np.array([rng.uniform(2.2, 5.5)*np.exp(-.35*d), 1.7*p[0]+rng.normal(0, .5), 1.6*(p[1]-1.4)+rng.uniform(.2, 1.8)]); w = rng.uniform(-7, 7, 3); L_, R_ = [], []
        for f in F:
            u = max(T(f)-go, 0) if hit else 0; k = (1-np.exp(-1.5*u))/1.5; L_.append((XR+.02+v[0]*k, p[0]+v[1]*k, max(p[1]+v[2]*k-1.1*u*u, -.72))); R_.append((np.pi/2+w[0]*k, w[1]*k, np.pi/2+w[2]*k))
        kit.fkeys(o, 'location', F, L_); kit.fkeys(o, 'rotation_euler', F, R_)
    xm = tl.x_of((18.+20.4)/2); L = [(bl.area('纸主', (xm-3.5, -6.5, 6.2), (xm+.8, .6, .6), 2.2, 760, (1., .93, .82)), 760), (bl.area('纸补', (xm+6, -7, 3.5), (xm+.5, 0, 1), 5., 260, (1., .88, .78)), 260)]
    lp = bl.area('灯里', (XR-3.2, 1.2, H-.15), (XR-3.4, .6, 0), 2.6, 0, (1., .62, .28)); lp.data.shape = 'SQUARE'; free = [(lp, [330*float(sm((T(f)-19.4)/.7)) for f in F])]
    xq = tl.x_of((19.2+20.9)/2); lq = bl.area('灯里补', (xq-1.0, -2.15, 1.5), (xq+.3, 0, .55), 1.6, 0, (1., .80, .62)); free.append((lq, [62*float(sm((T(f)-19.55)/.5))*(1-float(sm((T(f)-20.70)/.25))) for f in F])); kit.ride(['灯里补'], F, T, 19.2, 20.9)      # 镜头拉远以后，补一盏跟着小羊走的灯，别让它黑下去
    kit.ride(['纸主', '纸补'], F, T, 18., 20.4); return dict(world=((1., .88, .74), .52), lights=L, free=free)
