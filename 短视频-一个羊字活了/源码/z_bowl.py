"""第三段 · 青花：碗浮在白釉上，小羊一碗一碗地蹦，珠子敲在碗沿上"""
import numpy as np, bpy
import bl, tl, kit
from tl import sm
from bl import material as M
HX = [tl.x_of(t) for t in tl.HOP]; RB, HB = .885, .62
KIND = ['fish', 'peony', 'ice', 'cloud', 'peony', 'fish', 'ice']
def cobalt(t, d): return t.ramp(d, [(0, (.86, .89, .925)), (.16, (.62, .71, .88)), (.42, (.17, .29, .66)), (.72, (.030, .075, .36)), (1, (.010, .022, .17))])
def glaze(kind, tex, inside):
    def f(t):
        if inside: x, y, z = t.xyz(t.coord('Object')); uv = t.vec(t.add(t.mul(x, .5/RB*.985), .5), t.add(t.mul(y, .5/RB*.985), .5)); d = t.img('%s/in_%s.png' % (tex, kind), uv, 'EXTEND', cs='Non-Color')
        else: d = t.img('%s/out_%s.png' % (tex, kind), t.coord('UV'), 'REPEAT', cs='Non-Color')
        n = t.noise(t.coord('Object'), 5., 2); return t.bsdf(cobalt(t, d), .07, normal=t.bump(n, .012, .35), Specular_IOR_Level=.62)
    return M('青花_%s_%s' % (kind, '里' if inside else '外'), f)
def bowl_meshes(tex):
    a = np.linspace(0, 1, 22); wall = [(.40+.485*np.sin(q*np.pi/2)**1.05, .085+.525*q**1.55) for q in a]
    out = [(.30, .075), (.32, .0), (.375, .0), (.385, .06)]+wall+[(RB, HB-.002), (RB-.008, HB+.004)]; inn = [(RB-.008, HB+.004), (RB-.020, HB-.004)]+[(r-.030, z+.012) for r, z in wall[::-1]]+[(.34, .095), (.20, .088), (1e-4, .086)]
    R = {}
    for k in ('fish', 'peony', 'cloud', 'ice'):
        o = bl.lathe('碗外_'+k, out, glaze(k, tex, 0), 120); i = bl.lathe('碗里_'+k, inn, glaze(k, tex, 1), 120); bpy.context.scene.collection.objects.unlink(o); bpy.context.scene.collection.objects.unlink(i); R[k] = (o.data, i.data)
    # 赏瓶、梅瓶
    v1 = [(1e-4, 0), (.42, 0), (.45, .08), (.62, .5), (.80, 1.0), (.84, 1.35), (.70, 1.75), (.42, 2.05), (.30, 2.35), (.28, 2.9), (.34, 3.2), (.44, 3.32), (.42, 3.34), (.30, 3.2)]
    v2 = [(1e-4, 0), (.36, 0), (.40, .1), (.50, .7), (.78, 1.5), (.92, 2.0), (.86, 2.45), (.55, 2.75), (.26, 2.86), (.24, 2.98), (.32, 3.06), (.30, 3.08), (.2, 3.0)]
    for nm, p, k in (('瓶1', v1, 'peony'), ('瓶2', v2, 'ice')):
        from scipy.interpolate import splprep, splev
        tck, _ = splprep(np.array(p).T, s=0, k=2); q = np.array(splev(np.linspace(0, 1, 70), tck)).T; q[:, 0] = np.maximum(q[:, 0], 1e-4); o = bl.lathe(nm, q, glaze(k, tex, 0), 80); bpy.context.scene.collection.objects.unlink(o); R[nm] = (o.data,)
    return R
def put(name, datas, loc, s=1., rot=(0, 0, 0), parent=None):
    r = bl.link(bpy.data.objects.new(name, None)); r.location = loc; r.scale = (s,)*3; r.rotation_euler = rot
    for d in datas: o = bl.link(bpy.data.objects.new(name+d.name, d)); o.parent = r
    return r
def build(c):
    B = bowl_meshes(c.tex); F, T = c.frames, c.T
    # 水面：不折射，只反光，看得见碗底的画
    def water(t):
        x, y, z = t.xyz(t.coord('Object')); r = t.m('SQRT', t.add(t.mul(x, x), t.mul(y, y))); q = t.value(9., '落水'); w = t.sub(r, t.mul(q, 1.5)); fade = t.m('EXPONENT', t.mul(q, -2.6))
        h = t.mul(t.mul(t.m('SINE', t.mul(w, 38.)), t.m('EXPONENT', t.mul(t.mul(w, w), -14.))), fade); h = t.add(h, t.mul(t.noise(t.vec(x, y, t.mul(q, .8)), 5., 2), .10)); nm = t.bump(h, .030, 1.)
        fr = t.n('ShaderNodeFresnel', out=None); fr.inputs[0].default_value = 1.38; t.set(fr.inputs['Normal'], nm); gl = t.n('ShaderNodeBsdfAnisotropic', out=None); gl.inputs['Roughness'].default_value = .02; t.set(gl.inputs['Normal'], nm)
        return t.mixs(t.mul(fr.outputs[0], .55), t.n('ShaderNodeBsdfTransparent', [(.80, .92, .97, 1)]), gl.outputs[0])
    c.bowls = []
    for k, (x, kd, tl_) in enumerate(zip(HX, KIND, tl.HOP)):
        r = put('主碗%d' % k, B[kd], (x, 0, -.10), 1., (0, 0, .6*k+.3)); w = bl.lathe('水%d' % k, [(1e-4, 0), (.4, 0), (.795, 0)], None, 64); m = M('碗水%d' % k, water); w.data.materials.append(m); w.parent = r; w.location = (0, 0, .435); c.bowls.append(r)
        q = [T(f)-tl_ for f in F]; bob = [0 if a < 0 else -.115*np.exp(-3.4*a)*np.sin(9.5*a)*min(1, a/.05) for a in q]; kit.keys(r, 'location', F, [-.10+b for b in bob], 2); kit.keys(r, 'rotation_euler', F, [.02*np.sin(T(f)*2.1+k)+(0 if a < 0 else .10*np.exp(-2.6*a)*np.sin(8*a)) for f, a in zip(F, q)], 1)
        kit.keyval(m, '落水', F, [a if a >= 0 else 9. for a in q])
    # 碗里的小金鱼：绕着圈游，小羊一落水就吓得一窜；水面上漂着落梅
    gf = M('金鱼身', lambda t: (lambda n: t.adds(t.bsdf(t.mix(t.ss(n, .44, .60), (1., .16, .02), (1., .72, .42)), .25, Coat_Weight=.6), t.emit((1., .16, .03), .16)))(t.noise(t.vm('ADD', t.coord('Object'), t.scale(t.vec(1., .6, 0.), t.mul(t.n('ShaderNodeObjectInfo', out=None).outputs['Random'], 30.))), 3.6, 3))); gn = M('金鱼鳍', lambda t: t.adds(t.mixs(.30, t.n('ShaderNodeBsdfTransparent', []), t.bsdf((1., .34, .12), .4)), t.emit((1., .22, .05), .10))); km_ = kit.koi_mesh('小金鱼', (gf, gn)); rg = np.random.default_rng(5)
    def school(root, z, n, rad, t_hit, nm):
        for j in range(n):
            r0, a0, sg, s = rad*rg.uniform(.80, 1.08), rg.uniform(0, 6.28), rg.choice([-1, 1]), rg.uniform(.33, .43); o = kit.inst('%s鱼%d' % (nm, j), km_, s=s); o.parent = root; L, R = [], []
            for f in F:
                q = T(f)-t_hit; d = float(sm(q/.10)*np.exp(-1.6*max(q, 0))) if q > 0 else 0.; a = a0+sg*(1.15*T(f)+(1.5*(1-np.exp(-3.*q)) if q > 0 else 0.)); r = r0+.05*np.sin(1.7*T(f)+a0)+.07*d; L.append((r*np.cos(a), r*np.sin(a), z)); R.append((0, 0, a+sg*(np.pi/2+.10)+.20*np.sin((9.+9*d)*T(f)+a0)))
            kit.fkeys(o, 'location', F, L); kit.fkeys(o, 'rotation_euler', F, R)
    for k, r in enumerate(c.bowls): school(r, .395, (2, 3, 2)[k % 3], .50, tl.HOP[k], '碗%d' % k)
    kit.petals('落梅', kit.petal_mats('梅', [(.80, .06, .07), (.95, .30, .30), (1., .62, .58)]), 170, F, T, (tl.X['bowl']-1.5, tl.X['silk']+3., -3.4, 6.5, .2, 5.4), 31, (.085, .150), span=(6.8, 13.5), move={k: (0, 0, 9) for k in (12, 49, 84, 112)})
    # 四周的碗和瓶子
    rng = np.random.default_rng(11); pts = [(x, 0, .95) for x in HX]; x0, x1 = tl.X['bowl']-1.5, tl.X['silk']+3.5
    def ok(x, y, r): return all((x-a)**2+(y-b)**2 > (r+q+.03)**2 for a, b, q in pts)
    n = 0
    for i in range(6000):
        far = rng.random(); y = rng.uniform(-3.3, 11.); x = rng.uniform(x0, x1+max(0, y)*.6); s = rng.uniform(.42, 1.30) if y > 1.2 else rng.uniform(.34, .62); r = .9*s
        if abs(y) < .95+r or (y < 1 and (x > tl.X['silk']-.9 or x < tl.X['bowl']+.6)) or (x < tl.X['bowl']-.2+r+.27*y) or x > tl.X['silk']-.35+.30*max(y, 0)-r or not ok(x, y, r): continue
        if y > 5. and rng.random() < .30:
            k = ('瓶1', '瓶2')[int(rng.integers(2))]; pts.append((x, y, .8)); put('瓶%d' % n, B[k], (x, y, -.12), rng.uniform(.85, 1.25), (0, 0, rng.uniform(0, 6)))
        else:
            pts.append((x, y, r)); o = put('碗%d' % n, B[('fish', 'peony', 'cloud', 'ice')[int(rng.integers(4))]], (x, y, -.10*s), s, (rng.uniform(-.05, .05), rng.uniform(-.05, .05), rng.uniform(0, 6)))
            if s > .74 and y < 5 and n % 5 != 0: w = bl.lathe('旁水%d' % n, [(1e-4, 0), (.4, 0), (.795, 0)], bpy.data.materials.get('旁水') or M('旁水', water), 48); w.parent = o; w.location = (0, 0, .435); school(o, .395, 1+n % 2, .46, 99., '旁%d' % n)
        n += 1
        if n > 130: break
    # 白釉的“湖面”：漂着几缕化开的青花料，被踩得一圈圈荡开
    def lake(t):
        p = t.coord('Object'); x, y, z = t.xyz(p); wt = t.value(0., '湖时间'); q = t.vm('ADD', p, t.vec(t.mul(wt, .10), t.mul(wt, -.05), 0)); wn = t.noise(q, .55, 3, .55, out=1); q2 = t.vm('ADD', q, t.scale(t.vm('SUBTRACT', wn, (.5, .5, .5)), 3.2)); n = t.noise(q2, .9, 5, .55, .6)
        ln = t.ss(t.m('ABSOLUTE', t.sub(n, .5)), .040, .0); patch = t.ss(t.noise(p, .33, 2), .46, .62); d = t.mul(t.add(t.mul(ln, .62), t.mul(t.ss(n, .56, .72), .55)), patch); h = t.mul(t.noise(t.vm('ADD', p, t.vec(0, 0, t.mul(wt, .5))), 1.6, 2), .6)
        for nm in ('A', 'B'):
            cx = t.value(0., '圈心'+nm); ti = t.value(9., '圈时'+nm); dx = t.sub(x, cx); r = t.m('SQRT', t.add(t.mul(dx, dx), t.mul(y, y))); w = t.sub(r, t.add(.80, t.mul(ti, 2.3))); h = t.add(h, t.mul(t.mul(t.m('SINE', t.mul(w, 17.)), t.m('EXPONENT', t.mul(t.mul(w, w), -5.5))), t.mul(t.m('EXPONENT', t.mul(ti, -2.4)), 1.5)))
        return t.bsdf(t.mixc('MULTIPLY', 1., cobalt(t, d), (.78, .90, .97)), .045, normal=t.bump(h, .050, 1.), Specular_IOR_Level=.55)
    m = M('釉湖', lake); xe = tl.X['bowl']-1.35; xs = tl.X['silk']+.42; bl.mesh('釉湖', [(xe-.27*9, -9, 0), (xs, -9, 0), (xs, 0, 0), (xs+9., 30, 0), (xe+.27*30, 30, 0)], [(0, 1, 2, 3, 4)], m, smooth=False); c.lake = m; kit.keyval(m, '湖时间', F, [T(f) for f in F])
    for j, nm in enumerate('AB'):
        cx, ti = [], []
        for f in F:
            past = [(a, x) for i, (a, x) in enumerate(zip(tl.HOP, HX)) if i % 2 == j and a <= T(f)]; cx.append(past[-1][1] if past else 0.); ti.append(T(f)-past[-1][0] if past else 9.)
        kit.keyval(m, '圈心'+nm, F, cx); kit.keyval(m, '圈时'+nm, F, ti)
        for n_ in m.node_tree.nodes:
            pass
    drop = M('釉滴', lambda t: t.bsdf(t.mix(t.n('ShaderNodeObjectInfo', out=None).outputs['Random'], (.80, .87, .94), (.10, .22, .62)), .04, Specular_IOR_Level=.7))
    for k, (x, tt) in enumerate(zip(HX, tl.HOP)):
        if any(-.05 < T(f)-tt < .9 for f in F): kit.droplets('溅%d' % k, drop, tt, F, T, 60, 20+k, (x, 0, .33), (1.7, 4.2), r=(.016, .052), spread=1.2, floor=0.)
    # 光：窗在后面偏左，前面一点补光；反光里能看到窗棂
    xm = tl.x_of((7.5+12.2)/2); wi = []
    L = [(bl.area('主光', (xm-6, 7.5, 8.5), (xm+1, 0, 0), 4., 1650, (1, .95, .86)), 1650), (bl.area('补光', (xm+7, -7, 6.), (xm, 0, .3), 5., 400, (.90, .95, 1.)), 400)]
    for nm, loc, tg, w, h, e, n in (('窗1', (xm-9, 17, 7.5), (xm, -2, .3), 9, 8, .22, 5), ('窗2', (xm+4, 18, 8), (xm+3, -2, .3), 9, 8, .22, 5), ('窗3', (xm-7, -9, 9), (xm, 0, .3), 5, 5, 3.4, 4)): kit.window(nm, loc, tg, w, h, e, nx=n, ny=n)
    kit.ride(['主光', '补光', '窗1', '窗2', '窗3'], F, T, 7.5, 12.2); return dict(world=((.52, .66, .84), .42), lights=L)
