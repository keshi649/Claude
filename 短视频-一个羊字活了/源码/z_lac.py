"""第五段 · 螺钿：灯一下暗了，黑漆地面像镜子；小羊落脚，贝壳花一圈圈亮起来；从月洞窗里跳出去"""
import numpy as np, bpy
import bl, tl, kit
from bl import material as M
from tl import sm
from tex_lac import FW, FH, SW, SH
XA, XB = tl.X['lac'], tl.X['cut']; WC, WR = 1.50, 1.34                         # 月洞窗的中心高、半径
LIT = [16.5, 17., 17.5]
def nacre(t, hue, seedv, p):
    """贝壳的虹彩：每片一个底色，跟着看的角度变"""
    lw = t.n('ShaderNodeLayerWeight', [.40], out=None).outputs[1]; w = t.noise(t.vm('ADD', t.scale(p, 5.), t.scale(t.vec(1., 1., 1.), t.mul(seedv, 40.))), 1., 3, .6, 1.4); h = t.m('FRACT', t.add(t.add(t.mul(hue, .62), t.mul(w, .55)), t.mul(lw, .55)))
    c = t.ramp(h, [(0, (.02, .80, .50)), (.17, (.02, .50, .95)), (.34, (.22, .16, 1.)), (.50, (.85, .10, .85)), (.66, (1., .20, .32)), (.83, (1., .72, .18)), (1, (.02, .80, .50))]); return t.mix(t.lin(w, .40, .80, .03, .28), c, (.95, .97, 1.))
def lacquer(t, img, uv, lit, p, inside=1., base=.035):
    """黑漆 + 贝片 + 描金；lit：点亮的程度"""
    im = t.n('ShaderNodeSeparateColor', [t.img(img, uv, 'EXTEND', cs='Non-Color')], out=None); hue, g, au = im.outputs[0], t.mul(im.outputs[1], inside), t.mul(im.outputs[2], inside); c = nacre(t, hue, hue, p); n = t.noise(p, 1.3, 2)
    black = t.bsdf(t.mix(n, (.0035, .0025, .0035), (.010, .0045, .0055)), .05, Specular_IOR_Level=.62, Coat_Weight=.6, Coat_Roughness=.02); sh = t.bsdf(c, .24, Metallic=.75, Coat_Weight=1., Coat_Roughness=.03, Emission_Color=c, Emission_Strength=t.add(base, t.mul(lit, 1.35)))
    gold = t.bsdf((1., .70, .26), .22, Metallic=1., Emission_Color=(1., .55, .16, 1), Emission_Strength=t.mul(lit, .55)); return t.mixs(au, t.mixs(g, black, sh), gold)
def rings(t, x, y, F, T, name, k=5.4):
    """从落脚点荡开的亮圈：圈过处点亮，之后留着余光"""
    g = 0.
    for i, tt in enumerate(LIT):
        ti = t.value(-9., '%s%d' % (name, i)); dx = t.sub(x, float(tl.x_of(tt)+.2)); r = t.m('SQRT', t.add(t.mul(dx, dx), t.mul(y, y))); d = t.sub(t.mul(ti, k), r); peak = t.m('EXPONENT', t.mul(t.mul(t.sub(d, .35), t.sub(d, .35)), -3.2)); stay = t.mul(t.ss(d, 0, .5), .20); g = t.add(g, t.mul(t.add(peak, stay), t.m('GREATER_THAN', ti, 0.)))
    return g
def arch(name, x, y0, y1, z1, mat, thick=.0, hole=True, seg=96):
    """带圆洞的墙（x = 常数的平面）"""
    from shapely.geometry import box, Point; g = box(y0, -.4, y1, z1); g = g.difference(Point(0, WC).buffer(WR, seg)) if hole else g; me = kit.extrude(name, g, max(thick, .002), .0, 1, mat, thick/2); return kit.inst(name, me, (x, 0, 0), (np.pi/2, 0, np.pi/2))
def build(c):
    F, T = c.frames, c.T; tx = c.tex; ms = []
    x0, y0 = XA-1.1, -2.7
    def flo(t): p = t.coord('Object'); x, y, z = t.xyz(p); u, v = t.mul(t.sub(x, x0), 1/FW), t.mul(t.sub(y, y0), 1/FH); return lacquer(t, tx+'/lac_floor.png', t.vec(u, v), rings(t, x, y, F, T, '亮'), p)
    m = M('漆地', flo); ms.append(m); bl.mesh('漆地', [(x0, y0-2, -.004), (XB, y0-2, -.004), (XB, y0+FH, -.004), (x0+.30*(FH+y0), y0+FH, -.004)], [(0, 1, 2, 3)], m, smooth=False)
    # 六扇折屏：一树梅花、一轮贝壳月亮
    n, w = 4, SW/6; sx, sy = XA+.75, 3.25; an = np.radians(15); V, Fc, UV = [], [], []; x, y = sx, sy
    for k in range(n):
        s = 1 if k % 2 else -1; x2, y2 = x+w*np.cos(an), y+s*w*np.sin(an); b = len(V); V += [(x, y, .10), (x2, y2, .10), (x2, y2, .10+SH), (x, y, .10+SH)]; UV += [((k+1)/6, 0), ((k+2)/6, 0), ((k+2)/6, 1), ((k+1)/6, 1)]; Fc.append((b, b+1, b+2, b+3)); x, y = x2, y2
    def scr(t): p = t.coord('Object'); uv = t.coord('UV'); x, y, z = t.xyz(p); return lacquer(t, tx+'/lac_screen.png', uv, rings(t, x, t.add(t.mul(y, 1.), t.mul(z, .8)), F, T, '亮'), p, 1., .07)
    m2 = M('折屏', scr); ms.append(m2); bl.mesh('折屏', V, Fc, m2, smooth=False, uv=UV); gd = M('屏金边', lambda t: t.bsdf((.95, .62, .22), .25, Metallic=1., Emission_Color=(1., .5, .12, 1), Emission_Strength=.05))
    for q in range(n):
        a, b = np.array(V[4*q]), np.array(V[4*q+1]); up = np.array([0, 0, SH])
        for i, (p1, p2) in enumerate(((a, b), (a+up, b+up), (a, a+up), (b, b+up))): bl.tube('屏边%d_%d' % (q, i), [p1, (p1+p2)/2, p2], .030, gd, 6)
    for m_ in ms:
        for i, tt in enumerate(LIT): kit.keyval(m_, '亮%d' % i, F, [T(f)-tt if T(f) > tt else -9. for f in F])
    # 月洞窗：黑漆墙，洞边一圈贝片和金线
    def wall(t):
        p = t.coord('Object'); u, v, z = t.xyz(p); dv = t.sub(v, WC); r = t.m('SQRT', t.add(t.mul(u, u), t.mul(dv, dv))); an_ = t.mul(t.n('ShaderNodeMath', [dv, u], operation='ARCTAN2'), 36/(2*np.pi)); i = t.m('FLOOR', an_); fr = t.m('FRACT', an_); hue = t.n('ShaderNodeTexWhiteNoise', [t.vec(i, 1., 2.)]); band = t.mul(t.mul(t.ss(r, WR+.07, WR+.08), t.ss(r, WR+.27, WR+.26)), t.mul(t.ss(fr, .05, .08), t.ss(fr, .95, .92))); au = t.m('MAXIMUM', t.ss(t.m('ABSOLUTE', t.sub(r, WR+.045)), .020, .014), t.ss(t.m('ABSOLUTE', t.sub(r, WR+.295)), .016, .010)); c = nacre(t, hue, hue, p); black = t.bsdf((.006, .004, .005), .06, Coat_Weight=.6, Coat_Roughness=.02)
        return t.mixs(au, t.mixs(band, black, t.bsdf(c, .24, Metallic=.7, Emission_Color=c, Emission_Strength=.45)), t.bsdf((1., .70, .26), .22, Metallic=1., Emission_Color=(1., .5, .14, 1), Emission_Strength=.15))
    arch('漆墙', XB-.10, -2.05, 11., 5.4, M('漆墙', wall), .16)
    # 贝壳薄片在空中打转
    rng = np.random.default_rng(4); fk = M('飞贝', lambda t: (lambda r: (lambda c_: t.bsdf(c_, .22, Metallic=.7, Emission_Color=c_, Emission_Strength=.55))(nacre(t, r, r, t.coord('Object'))))(t.n('ShaderNodeObjectInfo', out=None).outputs['Random'])); me = []
    for k in range(5): a = np.sort(rng.uniform(0, 2*np.pi, 7)); me.append(bl.mesh('贝片%d' % k, np.r_[[(0, 0, .10)], np.c_[np.cos(a)*rng.uniform(.6, 1.1, 7), np.sin(a)*rng.uniform(.6, 1.1, 7), np.zeros(7)]], [(0, i+1, (i+1) % 7+1) for i in range(7)], fk).data); bpy.data.objects.remove(bpy.data.objects['贝片%d' % k])
    for k in range(90):
        tt = LIT[k % 3]; x1 = tl.x_of(tt)+.2; a = rng.uniform(0, 6.28); v = rng.uniform(.7, 2.6); up = rng.uniform(1.6, 3.4); w_ = rng.uniform(-6, 6, 3); s = rng.uniform(.016, .050); o = kit.inst('飞贝%d' % k, me[k % 5], s=s); P, R_ = [], []
        for f in F: q = max(T(f)-tt, 0); P.append((x1+v*np.cos(a)*(1-np.exp(-1.6*q))/1.1+1.2*q, v*np.sin(a)*(1-np.exp(-1.6*q))/1.1, max(.02+up*(1-np.exp(-2.2*q))/1.7-.16*q*q, -.05) if q > 0 else -.3)); R_.append(w_*q+a)
        kit.fkeys(o, 'location', F, P); kit.fkeys(o, 'rotation_euler', F, R_)
    # 光：一束冷白打在小羊身上，背后两片彩色柔光；漆面上映得出来
    xm = tl.x_of((15.9+18.)/2); L = [(bl.area('漆主', (xm-2.5, -4.5, 6.5), (xm+.6, 0, .5), 2.6, 300, (.90, .95, 1.)), 300), (bl.area('漆轮廓', (xm-5., 3., 4.2), (xm+.3, 0, .7), 1.6, 340, (.50, .88, 1.)), 340), (bl.area('漆暖', (xm+6.5, 2.2, 3.2), (xm+.3, 0, .6), 1.4, 300, (1., .50, .72)), 300)]
    def card(nm, loc, tg, w_, h, col, e):
        m_ = M(nm, lambda t: t.emit(col, t.mul(t.value(1., '亮度'), t.ss(t.m('ABSOLUTE', t.sub(t.xyz(t.coord('UV'))[1], .5)), .5, .1, 0., e)))); m_.cycles.emission_sampling = 'NONE'; o = bl.mesh(nm, [(-w_/2, -h/2, 0), (w_/2, -h/2, 0), (w_/2, h/2, 0), (-w_/2, h/2, 0)], [(0, 1, 2, 3)], m_, smooth=False, uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); bl.look(o, loc, tg); o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False; return m_
    G = [(card('光片1', (xm-7, -5, 5), (xm, 0, .6), 3.0, 6, (.45, .85, 1.), 2.2), '亮度', 1.), (card('光片2', (xm+8, -4, 4), (xm, 0, .6), 2.4, 6, (1., .55, .85), 1.8), '亮度', 1.), (card('光片3', (xm, -7, 7), (xm, 0, .6), 6, 2.0, (.95, .98, 1.), 1.4), '亮度', 1.)]
    kit.ride(['漆主', '漆轮廓', '漆暖', '光片1', '光片2', '光片3'], F, T, 15.9, 18.); return dict(world=((.10, .16, .30), .10), lights=L, glow=G)
