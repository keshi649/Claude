"""第七段 · 花灯夜：纸灯变成了会跑的灯；莲花灯一朵朵踩过去，跳起来吞下珠子，灯芯亮了，烟花开了；满河的灯聚成一个“羊”字"""
import numpy as np, bpy
import bl, tl, kit
from bl import material as M
from tl import sm
from patterns import *
from glyph import glyph
WZ = -.75; XL = [tl.x_of(21.5)+.16, tl.x_of(22.)+.16, tl.x_of(24.)+.05]; XF = tl.x_of(24.); CEN = np.array([-3.75, 2.05])      # “羊”字中心相对小羊的位置（小羊那盏灯落在印章的位置上）
def petal_mesh(name, mat, L=1., W=.42, open_=.9, n=9, m=16):
    """一片莲瓣：根在原点，先往外再往上翘"""
    def fn(u, v): q = 2*u-1; w = W*np.sin(np.pi*np.clip(v*.93+.045, 0, 1)**.80)**.75*(1-.55*v**6); a = open_*(1-.62*v); r = L*(np.sin(open_)*v*.95-.10*v*v); z = L*(.10*v+.62*v*v*np.cos(open_*.55)); return np.c_[r+.10*q*q*np.sin(np.pi*v), q*w, z+.16*q*q*W*2*np.sin(np.pi*v)]
    return bl.grid(name, n, m, fn, mat)
def lotus(name, mp, mc):
    """一盏莲花灯：三圈花瓣、中间的莲蓬是灯台（顶面 z=0，半径约 .5）"""
    P = []; o = petal_mesh('莲瓣', mp); v0, f0 = kit.meshdata(o.data); bpy.data.objects.remove(o)
    for k, (n, s, tilt, r0, z0) in enumerate(((10, .82, .10, .40, -.46), (9, .66, -.22, .36, -.40), (8, .48, -.52, .34, -.32))):
        for i in range(n):
            a = 2*np.pi*(i+.5*k)/n; c, s_ = np.cos(tilt), np.sin(tilt); v = v0*s; v = np.c_[v[:, 0]*c+v[:, 2]*s_, v[:, 1], -v[:, 0]*s_+v[:, 2]*c]+[r0, 0, z0]; P.append((np.c_[v[:, 0]*np.cos(a)-v[:, 1]*np.sin(a), v[:, 0]*np.sin(a)+v[:, 1]*np.cos(a), v[:, 2]], f0, 0))
    me = kit.joinmesh(name, P); me.materials.append(mp); me.materials.append(mc)
    q = bl.lathe(name+'台', [(1e-4, 0), (.42, 0), (.47, -.02), (.45, -.10), (.30, -.42), (1e-4, -.48)], mc, 48); qd = q.data; bpy.data.objects.remove(q); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return me, qd
def yang_points(font, size, sp):
    """“羊”字里均匀撒点：河灯最后站的位置"""
    g = glyph('羊', font, 8, size).buffer(-.10); x0, y0, x1, y1 = g.bounds; rng = np.random.default_rng(2); P = []
    for k in range(40000):
        p = rng.uniform((x0, y0), (x1, y1))
        if all((p[0]-a)**2+(p[1]-b)**2 > sp*sp for a, b in P) and g.contains(Point(*p)): P.append(tuple(p))
    return np.array(P)
def build(c):
    F, T = c.frames, c.T; rng = np.random.default_rng(23); out = {}
    # 水
    def water(t):
        p = t.coord('Object'); x, y, z = t.xyz(p); w = t.value(0., '水时'); q = t.vm('ADD', t.vm('MULTIPLY', p, (1., .55, 1.)), t.vec(t.mul(w, .22), t.mul(w, -.12), t.mul(w, .35))); h = t.add(t.mul(t.noise(q, 1.7, 3, .5), 1.), t.mul(t.noise(q, 7., 2), .16))
        for i, xl in enumerate(XL): ti = t.value(9., '落灯%d' % i); dx = t.sub(x, float(xl)); r = t.m('SQRT', t.add(t.mul(dx, dx), t.mul(y, y))); e = t.sub(r, t.add(.9, t.mul(ti, 2.2))); h = t.add(h, t.mul(t.mul(t.m('SINE', t.mul(e, 13.)), t.m('EXPONENT', t.mul(t.mul(e, e), -3.5))), t.mul(t.m('EXPONENT', t.mul(ti, -1.8)), .7)))
        return t.bsdf((.004, .010, .024), .035, normal=t.bump(h, .055, 1.), Specular_IOR_Level=.75)
    mw = M('夜河', water); bl.mesh('夜河', [(52, -26, WZ), (130, -26, WZ), (130, 90, WZ), (52, 90, WZ)], [(0, 1, 2, 3)], mw, smooth=False); kit.keyval(mw, '水时', F, [T(f) for f in F])
    LT = [21.5, 22., 22.5]
    for i in range(3): kit.keyval(mw, '落灯%d' % i, F, [T(f)-LT[i] if T(f) > LT[i] else 9. for f in F])
    # 莲花灯
    def pet(t): uv = t.coord('UV') ; z = t.xyz(t.coord('Object'))[2]; k = t.lin(z, -.5, .35); cc = t.ramp(k, [(0, (1., .42, .10)), (.4, (.95, .12, .16)), (1, (.98, .36, .46))]); e = t.lin(z, -.55, .30, .85, .10); lw = t.n('ShaderNodeLayerWeight', [.4], out=None).outputs[1]; return t.adds(t.mixs(.4, t.bsdf(cc, .5), t.n('ShaderNodeBsdfTranslucent', [cc])), t.emit(cc, t.mul(e, t.sub(1.1, t.mul(lw, .5)))))
    def core(t): z = t.xyz(t.coord('Object')); r = t.m('SQRT', t.add(t.mul(z[0], z[0]), t.mul(z[1], z[1]))); v = t.voro(t.coord('Object'), 11., 'F1'); c_ = t.mix(t.ss(v, .18, .30), (1., .26, .03), (1., .58, .16)); return t.adds(t.bsdf(c_, .5), t.emit(c_, .85))
    mp, mc = M('莲瓣', pet), M('莲台', core); me, qd = lotus('莲灯', mp, mc); LO = []
    for i, (xl, s) in enumerate(zip(XL, (1.25, 1.25, 1.30))):
        r = bl.link(bpy.data.objects.new('大莲%d' % i, None)); r.location = (xl, 0, 0)
        for d_ in (me, qd): o = kit.inst('大莲%d_%s' % (i, d_.name), d_); o.parent = r; o.scale = (s, s, 1.05)
        q = [T(f)-LT[i] for f in F]; away = [0 if i == 2 else -(9.-i*1.5)*float(sm((T(f)-22.6)/1.5)) for f in F]; kit.fkeys(r, 'location', F, [(xl+aw, -.30*abs(aw), (0 if a < 0 else -.13*np.exp(-2.8*a)*np.sin(8*a))+.02*np.sin(T(f)*1.7+i)) for f, a, aw in zip(F, q, away)]); LO.append(r)
    # 小河灯：先散在四周漂，最后聚成“羊”
    P = yang_points(c.work+'/fonts/ma-shan-zheng-400.ttf', 6.15, .40); cen = np.array([XF, 0])+CEN; n = len(P); out['n'] = n
    order = np.argsort(np.arctan2(P[:, 1], P[:, 0]))
    for k, i in enumerate(order):
        tgt = cen+P[i]; a = 2*np.pi*k/n+rng.normal(0, .25); R_ = rng.uniform(3.2, 10.); st = np.array([XF-1.5+R_*1.15*np.cos(a), 3.6+R_*.80*np.sin(a)+1.8])
        if abs(st[1]) < 1.35 and st[0] < XF+2.5: st[1] = 1.5+rng.uniform(0, 1.2)
        if st[1] < -1.35: st[1] = -1.6-.35*(-1.6-st[1]) ; st[0] += 1.
        s = rng.uniform(.27, .34); dl = rng.uniform(0, .28); r = bl.link(bpy.data.objects.new('河灯%d' % k, None)); ph = rng.uniform(0, 6); L_ = []
        for f in F: t_ = T(f); u = float(sm((t_-22.65-dl)/1.18)); dr = np.array([.10*(t_-20), .06*np.sin(t_*.8+ph)]); p = (st+dr)*(1-u)+tgt*u; bend = np.sin(np.pi*u)*.8; d_ = tgt-st; p = p+bend*np.array([-d_[1], d_[0]])*.16; L_.append((*p, WZ+.17+.015*np.sin(t_*2.1+ph)))
        kit.fkeys(r, 'location', F, L_)
        for d_ in (me, qd): o = kit.inst('河灯%d_%s' % (k, d_.name), d_, s=s); o.parent = r; o.rotation_euler = (0, 0, ph)
    # 红灯笼：一串串挂着
    def lan(t): x, y, z = t.xyz(t.coord('Object')); an = t.n('ShaderNodeMath', [y, x], operation='ARCTAN2'); rib = t.ss(t.m('ABSOLUTE', t.m('SINE', t.mul(an, 9.))), .16, .05); lw = t.n('ShaderNodeLayerWeight', [.45], out=None).outputs[1]; core_ = t.m('POWER', t.sub(1., lw), 1.6); r_ = t.n('ShaderNodeObjectInfo', out=None).outputs['Random']; c_ = t.mix(core_, (.70, .010, .006), (1., .13, .018)); c_ = t.mix(t.m('GREATER_THAN', r_, .80), c_, t.mix(core_, (1., .26, .02), (1., .56, .13))); return t.adds(t.bsdf(c_, .5), t.emit(c_, t.mul(t.add(.14, t.mul(core_, .95)), t.sub(1., t.mul(rib, .7)))))
    ml = M('红灯笼', lan); gd = M('灯帽', lambda t: t.bsdf((1., .62, .20), .3, Metallic=1., Emission_Color=(1., .45, .10, 1), Emission_Strength=.12)); tq = M('灯穗', lambda t: t.bsdf((.75, .04, .02), .6, Emission_Color=(.8, .05, .02, 1), Emission_Strength=.15)); u = np.linspace(0, 1, 24)
    def obj(nm, prof, m, seg=36): o = bl.lathe(nm, prof, m, seg); d_ = o.data; bpy.data.objects.remove(o); return d_
    A = [obj('灯笼身', [(max(.50*np.sin(np.pi*(.10+.80*q))**.62, .01), -.40*np.cos(np.pi*q)) for q in u], ml), obj('灯笼帽', [(1e-3, .47), (.22, .47), (.24, .40), (.20, .36), (.0, .36)], gd, 24), obj('灯笼底', [(1e-3, -.47), (.20, -.47), (.24, -.40), (.18, -.35), (.0, -.35)], gd, 24), obj('灯穗身', [(1e-3, -.47), (.03, -.52), (.06, -.58), (.07, -1.0), (1e-3, -1.0)], tq, 12)]
    B_ = [obj('长灯身', [(max(.30*np.sin(np.pi*(.08+.84*q))**.35, .01), -.62*np.cos(np.pi*q)) for q in u], ml)]+[bpy.data.meshes['灯笼帽'].copy(), bpy.data.meshes['灯笼底'].copy(), bpy.data.meshes['灯穗身'].copy()]
    for d_, dz in zip(B_[1:], (.20, -.20, -.20)):
        v, f_ = kit.meshdata(d_); v = v+[0, 0, dz]; d_.vertices.foreach_set('co', v.astype('f4').ravel())
    wire = M('灯绳', lambda t: t.bsdf((.02, .01, .008), .8)); k = 0
    for row, (y, z0, sag, s, dx) in enumerate(((2.6, 3.9, .35, .62, 1.75), (4.6, 4.1, .5, .72, 1.9), (7.0, 4.7, .6, .85, 2.2), (10.5, 5.6, .8, 1.0, 2.5), (15., 7.4, 1., 1.25, 3.0), (21., 9.6, 1.2, 1.5, 3.4))):
        xa, xb = tl.x_of(tl.BREAK)+1.6+.25*y, XF+7+.75*y; X = np.arange(xa, xb, dx); X = X[(np.abs(X-(XF+.9+.10*y)) > 1.3+.17*y) | (row == 0)]; zz = lambda x: z0-sag*np.abs(np.sin((x-xa)*np.pi/(dx*3.)))+.12*row*0; bl.tube('灯绳%d' % row, [(x, y, zz(x)+.55*s) for x in np.linspace(xa-1, xb, 80)], .010+.002*row, wire, 5)
        for x in X:
            r = bl.link(bpy.data.objects.new('灯%d' % k, None)); r.scale = (s*rng.uniform(.85, 1.1),)*3; r.location = (x+rng.uniform(-.2, .2), y+rng.uniform(-.3, .3), zz(x)-.05); ph = rng.uniform(0, 6)
            for d_ in (A if rng.random() < .68 else B_): o = kit.inst('灯%d_%s' % (k, d_.name), d_); o.parent = r
            kit.fkeys(r, 'rotation_euler', F, [(.05*np.sin(T(f)*1.5+ph), .07*np.sin(T(f)*1.2+ph*2), 0) for f in F]); k += 1
    # 鱼灯
    fs = fish(.25); def_ = lambda t: (lambda x, y, z: (lambda c_: t.adds(t.bsdf(c_, .5), t.emit(c_, .62)))(t.mix(t.lin(x, -.8, .45), (1., .06, .010), (1., .42, .06))))(*t.xyz(t.coord('Object'))); mf = M('鱼灯', def_); md = M('鱼灯骨', lambda t: t.bsdf((.35, .04, .01), .5)); fb = kit.joinmesh('鱼灯', [(*kit.meshdata(kit.extrude('鱼身', fs['body'], .26, .10, 3, None, .13)), 0), (*kit.meshdata(kit.extrude('鱼尾', unary_union([fs['tail']]+fs['fins']), .06, .02, 1, None, .03)), 0), (*kit.meshdata(kit.extrude('鱼鳞', unary_union(fs['scales']+[fs['gill'], fs['eye']]+fs['rays']), .285, .0, 1, None, .1425)), 1)]); fb.materials.append(mf); fb.materials.append(md)
    for i, (x, y, z, s) in enumerate(((XF-5.2, 3.4, 1.7, 1.25), (XF+2.9, 4.4, 2.0, 1.5), (XF-1.2, 7.5, 2.4, 1.7), (XF+7.5, 7.0, 2.6, 1.8), (XF+4.8, 2.6, .75, .95))):
        o = kit.inst('鱼灯%d' % i, fb, (x, y, z), (np.pi/2, 0, 0), s); kit.fkeys(o, 'location', F, [(x+.35*(T(f)-21), y+.2*np.sin(T(f)*.9+i), z+.16*np.sin(T(f)*1.6+i*1.3)) for f in F]); kit.fkeys(o, 'rotation_euler', F, [(np.pi/2, .10*np.sin(T(f)*1.6+i*1.3+.6), .22*np.sin(T(f)*2.4+i)) for f in F])
    # 远处：亮着窗的楼台、拱桥、月亮、孔明灯、星星
    dk = M('夜楼', lambda t: t.bsdf((.012, .010, .018), .8)); wm = M('楼窗', lambda t: t.emit((1., .36, .07), .95)); pv = kit.extrude('夜亭', pavilion(), .10, 0, 1, dk, .05); lt = kit.extrude('亭灯', unary_union([box(-.78, .16, .78, 1.24), box(-.40, 1.6, .40, 1.86)]), .02, 0, 1, wm, -.03)
    for i in range(15): x = XF-21+i*4.1+rng.uniform(-.8, .8); y, s_ = rng.uniform(40, 56), rng.uniform(2.2, 4.4); kit.inst('夜亭%d' % i, pv, (x, y, WZ), (np.pi/2, 0, 0), (s_*rng.uniform(.9, 1.3), s_, s_)); kit.inst('亭灯%d' % i, lt, (x, y+.2, WZ), (np.pi/2, 0, 0), (s_, s_, s_))
    br = poly([(-6, 0), (-5, .5)]+[(x, 2.4*np.cos(x/5*np.pi/2)+.4) for x in np.linspace(-4.5, 4.5, 24)]+[(5, .5), (6, 0)]).difference(unary_union([Point(x, 0).buffer(r, 30) for x, r in ((-2.9, .85), (0, 1.45), (2.9, .85))])); kit.inst('拱桥', kit.extrude('拱桥', br, .6, 0, 1, dk, .3), (XF+14, 34, WZ), (np.pi/2, 0, 0), 1.5)
    for i in range(15): x = -6.5+13*i/14; kit.inst('桥灯%d' % i, A[0], (XF+14+x*1.1, 33.4, WZ+1.6+3.0*np.cos(np.clip(x/7*np.pi/2, -1.57, 1.57))), s=.34)
    mo = bl.sphere('月', 2.6, (XF+13.5, 62, 21.5), M('月', lambda t: (lambda n: t.emit(t.mix(n, (1., .72, .38), (1., .90, .66)), .95))(t.ss(t.noise(t.coord('Object'), .55, 4, .6), .35, .65))), 64, 32)
    st = M('星', lambda t: t.emit((.8, .88, 1.), t.mul(t.n('ShaderNodeObjectInfo', out=None).outputs['Random'], 6.))); sd = bl.sphere('星母', 1., (0, 0, -90), st, 8, 6).data
    for i in range(130): kit.inst('星%d' % i, sd, (XF+rng.uniform(-45, 60), 80, rng.uniform(6, 60)), s=rng.uniform(.05, .15))
    km = M('孔明灯', lambda t: (lambda z: (lambda c_: t.emit(c_, t.lin(z, -.5, .6, 1.5, .35)))(t.mix(t.lin(z, -.5, .6), (1., .50, .10), (1., .14, .02))))(t.xyz(t.coord('Object'))[2])); kd = obj('孔明身', [(.30, -.5), (.40, .1), (.38, .42), (.22, .60), (1e-3, .64)], km, 20)
    for i in range(58): x, y, z, v = XF+rng.uniform(-22, 34), rng.uniform(17, 52), rng.uniform(1.5, 20), rng.uniform(.45, .95); o = kit.inst('孔明%d' % i, kd, s=rng.uniform(.55, 1.0)); kit.fkeys(o, 'location', F, [(x+.3*np.sin(T(f)*.6+i), y, z+v*(T(f)-20)) for f in F])
    # 烟花：每一发是几十根往外窜、往下垂的光丝
    def fw(col):
        def f_(t): u_, r_ = t.attr('u'), t.attr('r'); ti = t.value(-1., '花时'); fr = t.mul(t.sub(1., t.m('EXPONENT', t.mul(ti, -3.4))), 1.03); head = t.mul(t.ss(t.sub(fr, u_), .0, .02), t.ss(t.sub(u_, t.sub(fr, t.add(.10, t.mul(ti, .42)))), -.10, .16)); fade = t.mul(t.m('EXPONENT', t.mul(ti, -1.55)), t.m('GREATER_THAN', ti, 0.)); sp = t.mul(t.ss(t.noise(t.vec(t.mul(u_, 30.), t.mul(r_, 90.), t.mul(ti, 14.)), 1., 1), .48, .60), 1.9); tw = t.add(1., t.mul(t.ss(ti, .5, 1.), t.sub(sp, 1.))); c_ = t.mix(t.ss(t.sub(fr, u_), .0, .22), (1., .95, .85), col); return t.adds(t.n('ShaderNodeBsdfTransparent', []), t.emit(c_, t.mul(t.mul(head, fade), t.mul(tw, 5.5))))
        return f_
    for b, (tt, x, y, z, R_, col, nr) in enumerate(((22.28, XF+1.6, 30, 10.4, 6.4, (1., .42, .05), 130), (22.52, XF-6.5, 33, 9.5, 5.4, (1., .07, .04), 100), (22.72, XF+10.5, 32, 10.2, 6.0, (1., .50, .10), 110), (22.95, XF-1.5, 34, 13., 6.6, (.10, .50, 1.), 100), (23.12, XF+6., 29, 7.5, 4.6, (1., .10, .26), 90), (23.35, XF-9.5, 29, 8., 5., (1., .55, .10), 90), (23.6, XF+3, 33, 11, 6.4, (1., .30, .05), 110))):
        V, Fc, U_, RR = [], [], [], []; o_ = 0
        for i in range(nr):
            zz = 1-2*(i+.5)/nr; a = i*2.39996; d_ = np.array([np.sqrt(1-zz*zz)*np.cos(a), np.sqrt(1-zz*zz)*np.sin(a), zz])*R_*rng.uniform(.86, 1.06); q = np.linspace(.02, 1, 15); c_ = np.array([x, y, z])+d_*q[:, None]-np.array([0, 0, 1.])*(1.7*q**2.6)[:, None]; sd_ = np.cross(np.gradient(c_, axis=0), [0, 1., .12]); sd_ /= np.linalg.norm(sd_, axis=1, keepdims=True)+1e-9; w = .050*(1-.45*q)[:, None]
            V += [c_+sd_*w, c_-sd_*w]; m_ = len(q); Fc += [(o_+j, o_+j+1, o_+m_+j+1, o_+m_+j) for j in range(m_-1)]; U_ += [q, q]; RR += [np.full(2*m_, rng.random())]; o_ += 2*m_
        m = M('烟花%d' % b, fw(col)); m.cycles.emission_sampling = 'NONE'; bl.mesh('烟花%d' % b, np.concatenate(V), Fc, m, smooth=False, attrs={'u': np.concatenate(U_), 'r': np.concatenate(RR)}); kit.keyval(m, '花时', F, [T(f)-tt for f in F])
    # 灯羊自己是个光源；吞下珠子那一下大亮
    amp = [float(sm((T(f)-tl.BREAK)/.4))*(1.+2.4*float(sm((T(f)-22.26)/.16))*(.62+.38*np.exp(-2.4*max(T(f)-22.4, 0)))) for f in F]; pl = bl.point('羊灯', (0, 0, 0), 0, (1., .56, .22), .16); kit.fkeys(pl, 'location', F, [(tl.run.state(T(f))['x']+.05, 0, tl.run.state(T(f))['z']+tl.run.body(T(f))['z']+.62) for f in F]); pl.visible_camera = pl.visible_glossy = False
    flash = [sum(np.exp(-3.2*(T(f)-tt))*(T(f) > tt) for tt in (22.28, 22.52, 22.72, 22.95, 23.12, 23.35, 23.6)) for f in F]; fl = bl.area('烟花照', (XF+2, 16, 12), (XF, 0, 0), 9., 0, (1., .62, .34)); mn = bl.area('月照', (XF+7, 9, 11), (XF-1, 0, 0), 5., 300, (.50, .66, 1.))
    c.lit = amp; free = [(pl, [26*q for q in amp]), (fl, [1500*q for q in flash])]; return dict(world=((.055, .10, .26), .22), lights=[(mn, 300), (bl.area('夜补', (XF-5, -8, 6), (XF-1, 0, .3), 5., 90, (.65, .72, 1.)), 90)], free=free)
