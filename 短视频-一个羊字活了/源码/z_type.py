"""第二段 · 活字：满桌的木活字像浪一样起伏，在小羊脚下一个个升起来；字里都有一只“羊”（活字是反的）"""
import os
import numpy as np, bpy
import bl, tl, kit
from bl import material as M
from glyph import glyph
from tl import sm
CH = '羊羊羊美美善善羔羔姜義養羌恙群祥鲜洋翔羚羲羹着详样福春吉羊美善'
P_ = .52; X0, X1 = tl.X['type']-.75, tl.X['bowl']-.2          # 字盘从哪里开始、到哪里没进釉里
def wood(t):
    r = t.n('ShaderNodeObjectInfo', out=None).outputs['Random']; p = t.vm('ADD', t.coord('Object'), t.scale(t.vec(1., .7, .3), t.mul(r, 40.))); g = t.vm('MULTIPLY', p, (2.2, 11., 3.))
    n = t.noise(g, 1.6, 4, .6, .4); f = t.noise(t.vm('MULTIPLY', p, (9., 130., 60.)), 1., 2); c = t.ramp(n, [(.28, (.33, .150, .052)), (.5, (.56, .300, .115)), (.74, (.74, .450, .200))])
    c = t.mixc('MULTIPLY', .5, c, t.ramp(f, [(.35, (.55, .46, .40)), (.62, (1, 1, 1))])); c = t.mixc('MULTIPLY', 1., c, t.ramp(t.m('FRACT', t.mul(r, 7.31)), [(0, (.62, .55, .50)), (.5, (1, .95, .88)), (1, (1.0, .82, .66))]))
    x, y, z = t.xyz(t.coord('Object')); c = t.mixc('MULTIPLY', t.ss(z, -.25, -1.2), c, (.10, .08, .07)); c = t.scale(c, .74); return t.bsdf(c, t.lin(f, .3, .7, .36, .55), normal=t.bump(t.add(t.mul(n, .4), f), .006, .7), Coat_Weight=.18, Coat_Roughness=.3)
def inked(t):
    p = t.coord('Object'); r = t.n('ShaderNodeObjectInfo', out=None).outputs['Random']; n = t.noise(t.vm('ADD', p, t.scale(t.vec(1., 1., 1.), t.mul(r, 30.))), 15., 4, .62); w = t.ss(n, .60, .70)
    red = t.m('GREATER_THAN', r, .955); c = t.mix(red, (.020, .015, .014), (.55, .020, .014)); g = t.value(0., '金圈总'); q = t.n('ShaderNodeNewGeometry', out=None).outputs['Position']; x, y, z = t.xyz(q)
    for nm in 'AB':       # 小羊落脚，一圈金光从字面上荡开
        ti = t.value(9., '圈时'+nm); d = t.sub(x, t.value(0., '圈心'+nm)); rr = t.m('SQRT', t.add(t.mul(d, d), t.mul(y, y))); e = t.sub(rr, t.mul(ti, 4.6)); g = t.add(g, t.mul(t.m('EXPONENT', t.mul(t.mul(e, e), -5.)), t.mul(t.m('EXPONENT', t.mul(ti, -2.2)), t.value(1., '圈强'+nm))))
    b = t.bsdf(t.mix(w, c, (.30, .15, .065)), t.lin(n, .3, .7, .20, .45), Specular_IOR_Level=.6); return t.adds(b, t.emit((1., .40, .07), t.mul(g, 1.9)))
def wave(x, y, t):
    """字盘的起伏：近处低、远处高；落脚处荡开一圈圈浪；前面的字赶在小羊到之前升起来"""
    a = np.abs(y); A = .10+.95*sm((y-1.0)/3.6)+.05*(y < -.8); ph = 2*np.pi*(t/1.-x*.115+y*.13); hs = np.abs(np.modf(np.sin(x*12.9898+y*78.233)*4375.8545)[0]); h = A*(.5+.5*np.sin(ph))**1.3+.42*sm((y-1.4)/3.)*hs+.30*sm((y-4.5)/6)*(.5+.5*np.sin(x*.9+y*.6+t*.8)); h = np.minimum(h, 1.38)      # 远处的字升得有高有低，像一座城
    h = np.where(a < .8, 0., h); h = np.where(y < -.8, -.10-.13*(-y-.8)+.10*np.sin(ph), h)
    for tt in tl.LANDS:
        if 4. < tt < 8.3 and 0 < t-tt < 1.6: q = t-tt; r = np.hypot(x-tl.x_of(tt)-.2, y); h = h+.34*np.exp(-2.0*q)*np.exp(-((r-4.6*q)/.55)**2)*np.where(a < .8, .35, 1.)-.085*np.exp(-9*q)*np.exp(-(r/.42)**2)
    return h
def doufang(c, ch):
    """刚印出来的斗方：字的蒙版（印在纸上，字是正的）。几批同时渲染时先写临时文件再改名，免得读到半张"""
    p = '%s/dou_%s.png' % (c.tex, ch)
    if not os.path.exists(p):
        import cv2; from patterns import polys
        k = 448; m = np.zeros((k, k), 'u1')
        for q in polys(glyph(ch, c.work+'/fonts/ma-shan-zheng-400.ttf', 6, .60)): cv2.fillPoly(m, [np.round(np.c_[np.array(r.coords)[:, 0]+.5, .5-np.array(r.coords)[:, 1]]*k*16).astype('i4') for r in [q.exterior]+list(q.interiors)], 255, cv2.LINE_AA, 4)
        tmp = '%s/tmp%d_%d.png' % (c.tex, os.getpid(), ord(ch)); cv2.imwrite(tmp, m); os.replace(tmp, p)
    return p
def paper(c, ch, red):
    def f(t):
        p = t.coord('Object'); x, y, z = t.xyz(p); d = t.img(doufang(c, ch), t.vec(t.add(x, .5), t.add(y, .5), 0.), 'EXTEND', cs='Non-Color'); n = t.noise(p, 9., 5, .62); fb = t.noise(t.vm('MULTIPLY', p, (4., 40., 4.)), 3., 3); e = t.add(t.m('ABSOLUTE', x), t.m('ABSOLUTE', y)); bd = t.mul(t.ss(e, .600, .606), t.ss(e, .632, .626)); fl = t.ss(t.voro(p, 26., 'F1'), .10, .07); w = t.m('MAXIMUM', d, bd)
        if red: base = t.mix(n, (.42, .010, .008), (.72, .030, .018)); gold = t.mix(n, (.92, .55, .16), (1., .78, .34)); k = t.m('MAXIMUM', w, t.mul(fl, .75)); c_ = t.mix(k, base, gold); em = t.emit(c_, t.lin(k, 0., 1., .10, .30))
        else: base = t.mix(t.add(t.mul(n, .5), t.mul(fb, .5)), (.74, .64, .48), (.94, .86, .70)); c_ = t.mix(bd, t.mix(t.mul(d, t.ss(n, .20, .38, .7, 1.)), base, (.020, .016, .015)), (.55, .03, .02)); em = t.emit(c_, .07)
        return t.adds(t.mixs(.32, t.bsdf(c_, .62, normal=t.bump(fb, .004, .5)), t.n('ShaderNodeBsdfTranslucent', [c_])), em)
    return M('斗方%s%d' % (ch, red), f)
def rise(x, y, t):
    ta = np.array([tl.t_of(q) for q in x])-.16*np.clip(y, 0, 6); return 1-sm((t-(ta-1.35))/.55)
def build(c):
    F, T = c.frames, c.T; font = c.work+'/fonts/noto-serif-sc-700.ttf'; mw, mi = M('活字木', wood), M('活字墨', inked); B = {}
    for ch in sorted(set(CH)):
        g = __import__('shapely').affinity.scale(glyph(ch, font, 5, .43), -1, 1, origin=(0, 0)); me = kit.extrude('字'+ch, g, .055, .0045, 1); v, f = kit.meshdata(me); bv, bf = kit.rbox(P_-.022, P_-.022, 1.45, .010); bv[:, 2] -= .050; q = kit.joinmesh('活字'+ch, [(bv, bf, 0), (v, f, 1)]); q.materials.append(mw); q.materials.append(mi); B[ch] = q
    rng = np.random.default_rng(3); I = []
    for i in range(int((X1+5-X0)/P_)):
        for j in range(-6, 23):
            x, y = X0+(i+.5)*P_, j*P_; edge = X1-.55+.27*y
            if x > edge+1.6: continue
            I.append((x, y, edge-x))
    I = np.array(I); r = rng.random(len(I)); sink = np.where(I[:, 2] < .9, (sm((.9-I[:, 2])/2.3))*(.75+.8*r), 0)*np.where(np.abs(I[:, 1]) < .8, .9, 1.)
    Zt = np.array([wave(I[:, 0], I[:, 1], T(f))*np.clip(I[:, 2]/2.2, 0, 1)+.035*(r-.5)*(np.abs(I[:, 1]) > .8)-1.30*rise(I[:, 0], I[:, 1], T(f))-sink for f in F]); ch = [CH[int(k)] for k in rng.integers(len(CH), size=len(I))]
    # 小羊正好踩到的字：每一下都是“羊”
    for tt in tl.LANDS:
        if 4 < tt < 7.6: k = int(np.argmin(np.hypot(I[:, 0]-tl.x_of(tt)-.24, I[:, 1]))); ch[k] = '羊'
    for k in range(len(I)): o = kit.inst('块%d' % k, B[ch[k]], (I[k, 0], I[k, 1], 0), (rng.normal(0, .012), rng.normal(0, .012), rng.normal(0, .02))); kit.fkeys(o, 'location', F, Zt[:, k], 2)
    # 被踩得蹦起来的字：在空中翻个身，把字面亮给镜头，再落回去
    G = 6.4; n_ = 0; FL = [t for t in tl.LANDS if 4.4 < t < 7.2]
    for ch_ in '羊美善祥福群鲜羔':
        g = __import__('shapely').affinity.scale(glyph(ch_, font, 5, .43), -1, 1, origin=(0, 0)); v, f = kit.meshdata(kit.extrude('飞字_'+ch_, g, .055, .0045, 1)); bv, bf = kit.rbox(P_-.022, P_-.022, .70, .016); bv[:, 2] -= .050; q = kit.joinmesh('飞字'+ch_, [(bv+[0, 0, .33], bf, 0), (v+[0, 0, .33], f, 1)]); q.materials.append(mw); q.materials.append(mi); B['飞'+ch_] = q
    for a in FL:
        for k in range(5):
            y0 = (-rng.uniform(1.25, 2.1) if k == 0 else rng.uniform(1.0, 4.2)); v0 = rng.uniform(3.7, 5.1)+.12*max(y0, 0); D = 2*v0/G; x0 = tl.x_of(a)+rng.uniform(-.2, 2.3); vx = min(rng.uniform(1.0, 2.8), (X1-.9-x0)/D); t0 = a+.02+.05*max(y0, 0)
            tilt, sp_, yaw, r0, ci, sc_ = rng.uniform(.95, 1.35), rng.uniform(-2.2, 2.2), rng.uniform(-.5, .5), rng.uniform(.3, .8)*rng.choice([-1, 1]), int(rng.integers(8)), rng.uniform(1., 1.22)      # 先把随机数都抽完再判断看不看得见：分批渲时每批才对得上
            if x0+vx*D > X1-.7 or not any(-.1 < T(f)-t0 < D+.1 for f in F): continue
            w = kit.inst('飞%d' % n_, B['飞'+'羊美善祥福群鲜羔'[ci]], s=sc_); n_ += 1; Q = [T(f)-t0 for f in F]
            kit.fkeys(w, 'location', F, [(x0+vx*q, y0+.25*q*np.sign(y0), -.45+v0*q-G/2*q*q) for q in Q]); kit.fkeys(w, 'rotation_euler', F, [(tilt*np.sin(np.pi*np.clip(q/D, 0, 1))**.7, r0*np.sin(np.pi*np.clip(q/D, 0, 1)), yaw+sp_*(q-D/2)*.45) for q in Q]); kit.hidekeys(w, F, [0. < q < D for q in Q])
    # 刚印好的斗方：小羊快到时从字上揭起来，往上飘，正面转向镜头
    cu = lambda u, v: (lambda a, b: np.stack([(a-b)*.7071, (a+b)*.7071, .16*((a-b)**2*.5-.08)+.05*np.sin(4.*(a+b)+1.)], 1))(u-.5, v-.5); so = bl.grid('斗方形', 18, 18, cu); so.hide_render = True; N = 17
    for i in range(N):
        ch_, red = '羊福羊春祥羊吉美羊善福'[i % 11], i % 5 not in (1, 3); me = bpy.data.meshes.get('斗方_%s%d' % (ch_, red)) or so.data.copy(); me.name = '斗方_%s%d' % (ch_, red)
        if not me.materials: me.materials.append(paper(c, ch_, red))
        x0 = X0+.6+(X1-X0-1.6)*(i+rng.uniform(-.25, .25))/(N-1); y0 = (rng.uniform(1.5, 2.3), rng.uniform(3.6, 5.6), rng.uniform(2.5, 3.5))[i % 3]; t0 = tl.t_of(x0)-rng.uniform(.35, .75); s = rng.uniform(.70, .94)*(1+.06*y0); z0 = float(wave(np.array([x0]), np.array([y0]), t0)[0])+.12; up = rng.uniform(.30, .95)+.12*y0; ph = rng.uniform(0, 6, 4); vx = rng.uniform(.3, 1.3)
        w = kit.inst('斗方%d' % i, me); Q = [max(T(f)-t0, 0) for f in F]
        kit.fkeys(w, 'location', F, [(x0+vx*q+.12*np.sin(1.9*q+ph[0]), y0+.15*np.sin(1.4*q+ph[1]), z0+up*float(sm(q/1.05))+.20*q+.08*np.sin(2.7*q+ph[2])) for q in Q]); kit.fkeys(w, 'rotation_euler', F, [(1.20*float(sm(q/.55))+.20*np.sin(2.9*q+ph[0]), .26*np.sin(2.3*q+ph[1]), .30*np.sin(1.1*q+ph[2])+.10) for q in Q]); kit.fkeys(w, 'scale', F, [[s*float(np.clip((T(f)-t0+.12)/.12, 1e-3, 1))]*3 for f in F]); kit.hidekeys(w, F, [T(f) > t0-.12 for f in F])
    bl.mesh('字盘底', [(X0-.05, -4, -1.42), (X1+4, -4, -1.42), (X1+4, 13, -1.42), (X0-.05, 13, -1.42)], [(0, 1, 2, 3)], M('盘底', lambda t: t.bsdf((.035, .017, .008), .7)), smooth=False)
    # 后墙：一排排字柜抽屉 + 透光的窗
    def cab(t):
        x, y, z = t.xyz(t.coord('Object')); u, v = t.mul(x, .9), t.mul(z, 1.5); fx, fy = t.m('FRACT', u), t.m('FRACT', v); e = t.m('MINIMUM', t.m('MINIMUM', fx, t.sub(1., fx)), t.m('MINIMUM', fy, t.sub(1., fy))); n = t.noise(t.vm('MULTIPLY', t.coord('Object'), (1., 1., 9.)), 2., 3); rn = t.n('ShaderNodeTexWhiteNoise', [t.vec(t.m('FLOOR', u), t.m('FLOOR', v), 0)])
        cc = t.mixc('MULTIPLY', 1., t.ramp(n, [(.3, (.10, .042, .016)), (.7, (.25, .115, .045))]), t.mix(rn, (.55, .5, .45), (1, 1, 1))); cc = t.mix(t.ss(e, .05, .02), cc, (.010, .005, .003)); k = t.m('SQRT', t.add(t.m('POWER', t.sub(fx, .5), 2.), t.m('POWER', t.mul(t.sub(fy, .5), .6), 2.))); return t.mixs(t.value(1., '柜现'), t.n('ShaderNodeBsdfTransparent', []), t.mixs(t.ss(k, .062, .052), t.bsdf(cc, .5), t.bsdf((.9, .6, .22), .25, Metallic=1.)))
    bl.mesh('字柜', [(X0-8, 13.5, -2), (X1+10, 13.5, -2), (X1+10, 13.5, 9), (X0-8, 13.5, 9)], [(0, 1, 2, 3)], M('字柜', cab), smooth=False)
    bpy.data.objects['字柜'].visible_shadow = False; left = [1-float(sm((T(f)-10.06)/.54)) for f in F]; kit.keyval(bpy.data.materials['字柜'], '柜现', F, left)          # 出画以后还映在青花碗的水里：慢慢淡掉再卸，不然水面一下子亮一块
    for j, nm in enumerate('AB'):
        P = [[(a, tl.x_of(a)+.2) for i, a in enumerate(tl.LANDS) if i % 2 == j and 4. < a < 8.2 and a <= T(f)] for f in F]; kit.keyval(mi, '圈心'+nm, F, [q[-1][1] if q else 0. for q in P]); kit.keyval(mi, '圈时'+nm, F, [T(f)-q[-1][0] if q else 9. for f, q in zip(F, P)])
        last = max(a for i, a in enumerate(tl.LANDS) if i % 2 == j and 4. < a < 8.2); kit.keyval(mi, '圈强'+nm, F, [1.-float(sm((T(f)-q[-1][0]-.80)/.18)) if q and q[-1][0] < last else 1. for f, q in zip(F, P)])          # 再落脚时这一圈会挪到新的地方：挪之前要先灭干净，不然一下子黑一大片
    # 光：夕阳从左后方穿过窗棂，斜斜打在字面上
    d = np.array([.66, -.52, -.55]); L = [(bl.sun('活字日', d, 11., .9, (1., .74, .45)), 11.), (bl.area('活字补', (tl.x_of(6.)-4, -8, 6), (tl.x_of(6.), 0, 0), 6, 620, (1., .88, .76)), 620)]
    mg = kit.gobo_mat('活字窗棂料', F, [float(sm((T(f)-1.45)/1.1))*q for f, q in zip(F, left)])          # 也挡着案头的日光：1.45 秒起影子慢慢显出来
    for k, xc in enumerate(np.arange(X0, X1+4, 6.2)): p = np.array([xc, 1.5, 0]); kit.gobo('活字窗棂%d' % k, p-d*11, p, 6.2, 8.5, 4, 5, .16, mat=mg)
    mote = M('浮尘', lambda t: t.emit((1., .80, .50), 2.2)); sp = bl.sphere('尘母', 1., (0, 0, -90), mote, 8, 6).data
    for k in range(70): p0 = np.array([rng.uniform(X0, X1+2), rng.uniform(-3.5, 6), rng.uniform(.3, 3.2)]); o = kit.inst('尘%d' % k, sp, p0, s=rng.uniform(.006, .016)); a = rng.uniform(0, 6, 3); kit.fkeys(o, 'location', F, [p0+.22*np.sin(np.array([.9, .7, .6])*T(f)+a) for f in F])
    return dict(world=((.66, .52, .42), .62), lights=L)
