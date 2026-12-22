"""第四段 · 丝绣：钻过绣绷，瓷羊长出羊毛；脚下的花一针一针绣开，远处绸子的褶皱就是青绿山水，蝴蝶从绣面上飞起来"""
import numpy as np, bpy
import bl, tl, kit
from bl import material as M
from tl import sm
from patterns import *
from tex_silk import X0 as U0, X1 as U1, Y0 as V0, Y1 as V1, TW
XS, XE = tl.X['silk'], tl.X['lac']; HC, HR = 1.72, 1.24                        # 绣绷的中心高、半径
_r = np.random.default_rng(5); PK = []
for k in range(260):
    x, y = _r.uniform(XS-2, XE+16), _r.uniform(3.9, 17); h = _r.uniform(1.0, 1.9)*(.62+.155*(y-3.9)**.85); r = h*_r.uniform(.72, .98)
    if x-r*.8 < XS+.35*y-.6 or (y < 8 and x+r*.7 > XE-.3+.30*y) or any((x-a)**2+(y-b)**2 < (.70*(r+q))**2 for a, b, q, *_ in PK): continue
    PK.append((x, y, r, h, _r.uniform(0, 6.28), int(_r.integers(7, 12)), _r.uniform(0, 6.28)))
def height(x, y):
    """绸面高低：小羊跑的一条平着，两边起褶，远处一座座顶起来的山"""
    a = np.abs(y); q = sm((a-.55)/.9); h = q*(.055*np.sin(x*1.15+y*.9+.8*np.sin(y*.7))+.040*np.sin(x*2.3-y*1.7+1.)+.04); f = sm((-y-1.5)/2.2); h = h+f*(.16*np.sin(x*.95+y*.5+1.2*np.sin(x*.33))+.05*np.sin(x*2.6-y)-.02)
    b = sm((y-2.0)/2.); h = h+b*(.12+.10*np.sin(x*1.4+y*1.1)+.07*np.sin(x*3.1-y*.6))
    for px, py, r, H, ph, n, p2 in PK:
        dx, dy = x-px, y-py; d = np.hypot(dx, dy); m = d < r*1.75
        if not m.any(): continue
        u = d[m]/r; th = np.arctan2(dy[m], dx[m]); fold = .5+.5*np.cos(n*th+ph+.9*np.sin(2*th+p2)+.35*u); prof = np.exp(-(u*1.55)**1.25); add = H*prof*(1-.34*fold*np.clip(u*1.6, 0, 1)*np.clip(1.9-u, 0, 1))
        h[m] = np.where(add > h[m], .16*h[m]+add, h[m]+.16*add)
    ed = sm((x-(XS-.05+.30*np.clip(y, 0, 40)-.16*np.sin(y*1.7)))/.75); h = h*ed-.16*(1-ed); xe = XE-.35+.30*np.clip(y, 0, 40); e2 = sm((xe-x)/.5); hem = .05*np.exp(-((xe-x-.22)/.16)**2)*(1+.6*np.sin(y*5.+np.sin(y*2))); return h*(.25+.75*e2)+hem*(x < xe+.1)+.012
def build(c):
    F, T = c.frames, c.T; tx = c.tex
    # 绸面
    nx, ny = 620, 460; gx = np.linspace(XS-.6, XE+17, nx); gy = np.r_[np.linspace(-5.2, 3.6, 220), np.linspace(3.6, 18, ny-219)[1:]]; X, Y = np.meshgrid(gx, gy, indexing='ij'); Z = height(X.ravel(), Y.ravel()).reshape(X.shape); i = np.arange(nx*ny).reshape(nx, ny); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); xe = XE-.35+.30*np.clip(Y, 0, 40); keep = (X[:-1, :-1] < xe[:-1, :-1]) & (X[:-1, :-1] > XS-.55+.26*np.clip(Y[:-1, :-1], 0, 40)); f = f[keep]
    def silk(t):
        p = t.coord('Object'); x, y, z = t.xyz(p); uv = t.vec(t.lin(x, U0, U1), t.lin(y, V0, V1)); im = [n for n in ('sk_col', 'sk_h', 'sk_t', 'sk_line')]; now = t.value(0., '绣时')
        ins = t.mul(t.mul(t.m('GREATER_THAN', x, U0+.01), t.m('LESS_THAN', x, U1-.01)), t.mul(t.m('GREATER_THAN', y, V0+.01), t.m('LESS_THAN', y, V1-.01)))
        cimg = bpy.data.images.load(tx+'/sk_col.png', check_existing=True); nd = t.n('ShaderNodeTexImage', [uv], out=None, image=cimg, extension='EXTEND'); cimg.alpha_mode = 'CHANNEL_PACKED'; hh = t.img(tx+'/sk_h.png', uv, 'EXTEND', cs='Non-Color'); tm = t.img(tx+'/sk_t.png', uv, 'EXTEND', cs='Non-Color'); ln = t.img(tx+'/sk_line.png', uv, 'EXTEND', cs='Non-Color')
        dt = t.sub(now, tm); on = t.mul(t.mul(nd.outputs[1], t.ss(dt, 0., .004)), ins); fr = t.mul(t.mul(t.mul(nd.outputs[1], ins), t.ss(dt, .026, .0)), t.ss(dt, -.001, .002))
        # 底色：谷底浅水绿 → 石绿 → 山头石青，山脊压金线
        n = t.noise(p, 1.4, 3); zz = t.add(z, t.mul(t.sub(n, .5), .55)); base = t.ramp(t.lin(zz, .15, 2.7), [(0, (.060, .300, .215)), (.12, (.035, .270, .185)), (.30, (.012, .215, .150)), (.48, (.008, .140, .200)), (.68, (.008, .055, .240)), (1, (.030, .110, .420))])
        con = t.m('ABSOLUTE', t.sub(t.m('FRACT', t.mul(t.add(z, t.mul(n, .25)), 2.4)), .5)); gl = t.mul(t.ss(con, .050, .028), t.ss(z, .55, .8)); twl = t.add(.5, t.mul(t.m('SINE', t.mul(t.add(x, t.mul(y, .7)), 170.)), .5)); base = t.mix(t.mul(gl, t.add(.55, t.mul(twl, .45))), base, (.95, .68, .24))
        base = t.mix(t.mul(t.mul(ln, ins), .75), base, (.93, .96, .86)); wv = t.add(t.m('SINE', t.mul(x, 330.)), t.m('SINE', t.mul(y, 330.))); bs = t.mixc('MULTIPLY', .30, base, t.ramp(t.lin(wv, -2, 2), [(0, (.70, .74, .72)), (1, (1, 1, 1))]))
        h = t.add(t.mul(t.mul(hh, on), .06), t.mul(wv, .0006)); nm = t.bump(h, 1., 1.); col = t.mix(on, bs, nd.outputs[0]); s = t.bsdf(col, t.mix(on, (.30,)*3, (.44,)*3), normal=nm, Sheen_Weight=.06, Sheen_Roughness=.3, Specular_IOR_Level=.5, Anisotropic=.4)
        return t.adds(s, t.emit((1., .80, .42), t.mul(fr, 1.1)))
    m = M('绸', silk); o = bl.mesh('绸面', np.stack([X, Y, Z], -1).reshape(-1, 3), f, m); kit.keyval(m, '绣时', F, [(T(f_)-TW[0])/(TW[1]-TW[0]) for f_ in F])
    # 绣绷：内外两圈竹圈、铜螺丝、绷边上一圈绣好的梅枝
    def bamboo(t): p = t.coord('Object'); n = t.noise(t.vm('MULTIPLY', p, (30, 3, 3)), 2., 4); return t.bsdf(t.ramp(n, [(.3, (.62, .36, .13)), (.7, (.86, .60, .28))]), .28, Coat_Weight=.6, Coat_Roughness=.08)
    mb = M('竹圈', bamboo); a = np.linspace(0, 2*np.pi, 128, endpoint=False); ring = lambda R_, x: np.c_[np.full(128, x), R_*np.cos(a), R_*np.sin(a)+HC]
    for nm, R_, x, r in (('内圈', HR, 0., .055), ('外圈', HR+.095, .0, .050)): bl.tube(nm, ring(R_, XS+x), r, mb, 14, closed=True)
    br = M('铜件', lambda t: t.bsdf((.92, .64, .26), .22, Metallic=1.)); bl.tube('螺丝', [(XS, -.17, HC+HR+.20), (XS, .17, HC+HR+.20)], .026, br, 12)
    for y in (-.17, .17): o_ = bl.sphere('螺帽%s' % y, .052, (XS, y, HC+HR+.20), br, 20, 12)
    bw, fw = kit.rbox(.34, .62, .16, .03); me = kit.joinmesh('绷座', [(bw, fw, 0)]); me.materials.append(mb); kit.inst('绷座', me, (XS, 0, HC-HR-.02))
    # 绷面：一层半透明的绡，中间被小羊撞出来的洞（只留靠边一圈）
    def gauze(t): x, y, z = t.xyz(t.coord('Object')); r = t.m('SQRT', t.add(t.mul(y, y), t.mul(z, z))); n = t.noise(t.coord('Object'), 5., 3); w = t.add(t.m('SINE', t.mul(y, 260.)), t.m('SINE', t.mul(z, 260.))); a_ = t.mul(t.ss(t.add(r, t.mul(t.sub(n, .5), .18)), .90, 1.02), t.lin(w, -1.6, 1.6, .25, .62)); return t.mixs(a_, t.n('ShaderNodeBsdfTransparent', []), t.mixs(.5, t.bsdf((.93, .97, .95), .35), t.n('ShaderNodeBsdfTranslucent', [(.95, .98, .96, 1)])))
    g_ = bl.mesh('绡', [(0, 0, 0)]+[(0, HR*np.cos(q), HR*np.sin(q)) for q in a], [(0, i_+1, (i_+1) % 128+1) for i_ in range(128)], M('绡', gauze), smooth=False); g_.location = (XS, 0, HC)
    def thread(cols, k=95.):
        def f_(t): p = t.coord('Object'); x, y, z = t.xyz(p); w = t.m('SINE', t.mul(t.m('SQRT', t.add(t.mul(x, x), t.mul(y, y))), 1.)); r = t.n('ShaderNodeObjectInfo', out=None).outputs['Random']; an = t.n('ShaderNodeMath', [y, x], operation='ARCTAN2'); s = t.m('SINE', t.mul(an, k)); rr = t.m('SQRT', t.add(t.mul(x, x), t.mul(y, y))); c_ = t.ramp(t.mul(rr, 1.05), [(i/(len(cols)-1), q) for i, q in enumerate(cols)]); return t.bsdf(t.mixc('MULTIPLY', .45, c_, t.ramp(t.lin(s, -1, 1), [(0, (.5, .5, .5)), (1, (1, 1, 1))])), .40, normal=t.bump(s, .004, .8), Sheen_Weight=.4)
        return f_
    mp = [M('绣瓣%d' % i, thread(q)) for i, q in enumerate(([(.70, .05, .18), (.96, .40, .52), (1., .82, .84)], [(.95, .55, .60), (1., .90, .86), (1., .98, .95)], [(.85, .30, .04), (.98, .62, .16), (1., .88, .50)]))]; ml = M('绣叶', thread([(.02, .20, .10), (.07, .42, .20), (.35, .66, .34)], 40.)); fl = []
    for i in range(3): P = peony(40+i, layers=((6, 1., .48, 3), (5, .68, .36, 3), (4, .38, .22, 2))); me = [kit.extrude('瓣', q[0], .03, .012, 1, mp[i], .03+.035*q[2]) for q in P]; V, Fc, o_ = [], [], 0; J = kit.joinmesh('绷花%d' % i, [(*kit.meshdata(q), 0) for q in me]); J.materials.append(mp[i]); fl.append(J)
    lf = kit.extrude('绷叶', leaf(1., .26, .3)[0], .02, .008, 1, ml, .0); rng = np.random.default_rng(9)
    for k in range(26):          # 两段花：左下一大簇，右上一小簇
        up = k % 3 == 0; an = np.radians((62 if up else 232)+rng.normal(0, 15 if up else 30)); R_ = HR+rng.uniform(-.13, .07); s = rng.uniform(.10, .15)*(1.35 if k % 5 == 1 else 1); p = np.array([XS, R_*np.cos(an), HC+R_*np.sin(an)])
        for side in (0, 1): kit.inst('绷花_%d_%d' % (k, side), fl[int(rng.integers(3))], p+np.array([.075 if side else -.075, 0, 0]), (0, np.pi/2*(1 if side else -1), rng.uniform(0, 6)), s)
        for j in range(2): kit.inst('绷叶_%d_%d' % (k, j), lf, p, (0, np.pi/2, an+rng.uniform(-1.2, 1.2)+np.pi*j), s*1.9)
    # 山间的云：一朵朵绣好的祥云飘着
    mc = M('绣云', lambda t: (lambda x, y, z: t.bsdf(t.mixc('MULTIPLY', .35, t.mix(t.lin(y, -.2, .3), (.80, .94, .94), (1., .99, .97)), t.ramp(t.lin(t.m('SINE', t.mul(y, 210.)), -1, 1), [(0, (.6, .6, .6)), (1, (1, 1, 1))])), .45, normal=t.bump(t.m('SINE', t.mul(y, 210.)), .004, .7), Sheen_Weight=.2, Emission_Color=(.90, .97, .95, 1), Emission_Strength=.10))(*t.xyz(t.coord('Object'))))
    cl = kit.extrude('祥云', cloud(), .09, .035, 3, mc, .045)
    for k in range(20): x, y = rng.uniform(XS+1.2, XE+9), rng.uniform(3.0, 9.5); x = min(x+.3*y, XE-1.6+.3*y); z = rng.uniform(.9, 1.5)+.17*(y-3); o_ = kit.inst('云%d' % k, cl, (x, y, z), (np.pi/2, 0, 0), rng.uniform(.8, 1.5)*(1 if y < 6 else 1.5)); kit.fkeys(o_, 'location', F, [(x+.25*T(f_)-3.5, y, z+.06*np.sin(T(f_)*1.3+k)) for f_ in F])
    # 蝴蝶：贴在绣面上的，小羊一到就飞起来
    def wing(i):
        def f_(t): uv = t.coord('UV'); im = bpy.data.images.load(tx+'/bf%d_col.png' % i, check_existing=True); im.alpha_mode = 'CHANNEL_PACKED'; nd = t.n('ShaderNodeTexImage', [uv], out=None, image=im, extension='CLIP'); h = t.img(tx+'/bf%d_h.png' % i, uv, 'CLIP', cs='Non-Color'); s = t.adds(t.mixs(.25, t.bsdf(nd.outputs[0], .38, normal=t.bump(h, .03, 1.), Sheen_Weight=.4), t.n('ShaderNodeBsdfTranslucent', [nd.outputs[0]])), t.emit(nd.outputs[0], .10)); return t.mixs(nd.outputs[1], t.n('ShaderNodeBsdfTransparent', []), s)
        return f_
    mw = [M('蝶%d' % i, wing(i)) for i in range(4)]; wg = {}
    for i in range(4):
        for sg in (-1, 1): u = np.array([0, .3, .6, .85])*sg; V = [(q, y, .10*(abs(q)/.85)**2) for q in u for y in (-.85, .65)]; UV = [((q+.85)/1.7, (y+.85)/1.5) for q in u for y in (-.85, .65)]; ob = bl.mesh('翅%d%d' % (i, sg), V, [(2*j, 2*j+2, 2*j+3, 2*j+1) for j in range(3)], mw[i], uv=UV); wg[i, sg] = ob.data; bpy.data.objects.remove(ob)
    for k in range(17):
        x0 = rng.uniform(XS+.9, XE-1.2); sg0 = -1 if k % 5 == 2 else 1; y0 = sg0*rng.uniform(.95, 1.9); ta = tl.t_of(x0)-rng.uniform(.25, .75); s = rng.uniform(.17, .28); r = bl.link(bpy.data.objects.new('蝶身%d' % k, None)); i = int(rng.integers(4)); a0 = rng.uniform(0, 6.28); w = rng.uniform(9, 12); dirx = rng.uniform(1.4, 3.4); pp, rr, fa = [], [], []
        for f_ in F:
            q = max(T(f_)-ta, 0.); e = 1-np.exp(-1.8*q); px = x0+dirx*q*e; py = y0+sg0*(.40*np.abs(np.sin(1.1*q+a0)))*e; pz = .06+e*(.95+.32*np.sin(2.3*q+a0))+.05*np.sin(w*2*q)*e; pp.append((px, py, max(pz, .05)))
            rr.append((.75*e, .25*np.sin(2.1*q+a0)*e, a0-(a0+1.25+.3*np.sin(1.7*q))*e)); fa.append(np.radians(6+e*(38+36*np.sin(w*T(f_)*2.2+a0))))
        r.scale = (s,)*3; kit.fkeys(r, 'location', F, pp); kit.fkeys(r, 'rotation_euler', F, rr)
        for sg in (-1, 1): o_ = kit.inst('翼%d_%d' % (k, sg), wg[i, sg]); o_.parent = r; kit.fkeys(o_, 'rotation_euler', F, [-sg*q for q in fa], 1)
    # 红线：线球一路滚，一路放线
    xs = np.linspace(XS+.4, XE+.2, 500); p = np.c_[xs, .10*np.sin(xs*2.1)+.05*np.sin(xs*5.3), np.full(500, .022)]; mr = M('红线', lambda t: t.mixs(t.m('LESS_THAN', t.xyz(t.coord('Object'))[0], t.value(0., '线头')), t.n('ShaderNodeBsdfTransparent', []), t.bsdf((.72, .020, .024), .5, Sheen_Weight=.5))); bl.tube('红线', p, .013, mr, 8); kit.keyval(mr, '线头', F, [tl.x_of(T(f_))+1.8 for f_ in F])
    # 远处的绢底：淡金色的天，一轮红日
    def sky(t): x, y, z = t.xyz(t.coord('Object')); w = t.add(t.m('SINE', t.mul(x, 60.)), t.m('SINE', t.mul(z, 60.))); c_ = t.ramp(t.lin(z, 0, 11), [(0, (.62, .80, .70)), (.35, (.90, .84, .62)), (1, (.86, .62, .34))]); return t.emit(t.mixc('MULTIPLY', .12, c_, t.ramp(t.lin(w, -2, 2), [(0, (.7, .7, .7)), (1, (1, 1, 1))])), .62)
    bl.mesh('绢天', [(XS+5, 21, -1), (XE+22, 21, -1), (XE+22, 21, 14), (XS+5, 21, 14)], [(0, 1, 2, 3)], M('绢天', sky), smooth=False)
    q_ = np.linspace(0, 2*np.pi, 80, endpoint=False); bl.mesh('红日', np.c_[XE-1.5+1.9*np.cos(q_), np.full(80, 20.8), 5.6+1.9*np.sin(q_)], [tuple(range(80))], M('红日', lambda t: t.emit((.85, .055, .030), .9)), smooth=False)
    d = np.array([.60, -.62, -.62]); L = [(bl.sun('绣日', d, 3.4, 1.2, (1., .90, .74)), 3.4)]; xm = tl.x_of((11.8+16.)/2); L += [(bl.area('绣主', (xm-5, 6.5, 8.), (xm+1, .5, 0), 4., 560, (1, .95, .88)), 560), (bl.area('绣补', (xm+6, -8, 6.), (xm, 0, .3), 6., 330, (.90, .95, 1.)), 330), (bl.area('绣脸', (xm+3.4, -5.2, 3.0), (xm+.7, 0, .85), 2.2, 210, (1., .95, .88)), 210)]
    mg = kit.gobo_mat('绣窗棂料', F, [float(tl.sm((T(f)-10.70)/.55)) for f in F])          # 也挡着青花桌上的日光
    for k, xc in enumerate(np.arange(XS+1, XE+1, 6.2)): q = np.array([xc, .8, 0]); kit.gobo('绣窗棂%d' % k, q-d*11, q, 6.2, 8., 4, 5, .13, mat=mg)
    # 天：一整幅旧绢，金褐底子，云气淡淡的，托着青绿的山
    def sky(t):
        p = t.coord('Object'); u, v, _ = t.xyz(t.coord('UV')); q = t.vec(t.mul(u, 9.), t.mul(v, 5.), 0.); n = t.noise(t.vm('MULTIPLY', q, (1., 3.4, 1.)), 1.1, 5, .58, .5); w_ = t.add(t.m('SINE', t.mul(u, 2600.)), t.m('SINE', t.mul(v, 900.))); c_ = t.mix(t.ss(n, .34, .66), (.44, .27, .115), (.80, .61, .335)); c_ = t.mix(t.mul(t.ss(v, .55, .10), .55), c_, (.93, .82, .60)); c_ = t.mixc('MULTIPLY', .10, c_, t.ramp(t.lin(w_, -2, 2), [(0, (.6, .6, .6)), (1, (1, 1, 1))]))
        return t.mixs(t.value(1., '亮度'), t.n('ShaderNodeBsdfTransparent', []), t.emit(c_, .62))          # 没轮到它时是透明的，不能是一块黑布
    ms = M('绢天', sky); ms.cycles.emission_sampling = 'NONE'; xb = tl.x_of(14.); bk = bl.grid('绢天', 60, 6, lambda u, v: np.stack([xb+26*np.sin((u-.5)*3.5), 26*np.cos((u-.5)*3.5), -3+20*v], 1), ms); bk.visible_diffuse = bk.visible_shadow = False
    kit.ride(['绣主', '绣补', '绣脸'], F, T, 11.8, 16.); return dict(world=((.55, .74, .78), .32), lights=L, glow=[(ms, '亮度', 1.)])
