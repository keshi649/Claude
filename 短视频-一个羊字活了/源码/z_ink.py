"""第一段 · 宣纸水墨（也是最后一个镜头）：案头一幅“羊”字，红珠撞上去，墨散开、流成一只小羊；小羊往前跑，山水在身后晕开"""
import numpy as np, bpy
import bl, tl, kit
from bl import material as M
from tl import sm
from patterns import *
from tex_ink import BX, BY, T0, T1, NF, SGX, SGY, SGS, SIGN
STAMP = 25.0                                           # 片尾：印章落纸的时刻
def fiber(t, p):
    a = t.noise(t.vm('MULTIPLY', p, (5., 60., 1.)), 1., 3, .6, 1.5); b = t.noise(t.vm('MULTIPLY', p, (60., 5., 1.)), 1., 3, .6, 1.5); return t.add(t.mul(a, .5), t.mul(b, .5))
def build(c, end=False):
    F, T = c.frames, c.T; tx = c.tex; rng = np.random.default_rng(31)
    def seq():          # 逐帧的墨流图：做成一个图片序列
        im = bpy.data.images.load(tx+'/ink_00.png'); im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Non-Color'; return im
    def paper(t):
        p = t.coord('Object'); x, y, z = t.xyz(p); uv = t.vec(t.lin(x, -BX, BX), t.lin(y, -BY, BY)); now = t.value(0., '纸时'); f = fiber(t, p); n = t.noise(p, 1.1, 4, .55); base = t.mix(t.add(t.mul(f, .5), t.mul(n, .5)), (.76, .675, .525), (.93, .872, .745)); fl = t.ss(t.noise(t.vm('MULTIPLY', p, (9., 9., 1.)), 1., 2), .70, .76); base = t.mix(t.mul(fl, .30), base, (.60, .50, .36))
        if end: ch = t.img(tx+'/ink_char.png', uv, 'EXTEND', cs='Non-Color'); D = ch; col = base
        else:
            nd = t.n('ShaderNodeTexImage', [uv], out=None, image=seq(), extension='EXTEND'); iu = nd.image_user; iu.frame_duration = NF; iu.frame_start = int(T0*24); iu.frame_offset = -1; iu.use_auto_refresh = True; iu.use_cyclic = False
            st = t.img(tx+'/ink_char.png', uv, 'EXTEND', cs='Non-Color'); go = t.value(0., '开流'); fl_ = t.value(1., '墨在'); D = t.mul(t.add(t.mul(st, t.sub(1., go)), t.mul(nd.outputs[0], go)), fl_)
            pt = t.n('ShaderNodeSeparateColor', [t.img(tx+'/ink_paint.png', uv, 'EXTEND', cs='Non-Color')], out=None); tm = t.mul(t.img(tx+'/ink_time.png', uv, 'EXTEND', cs='Non-Color'), 5.); on = t.ss(t.sub(t.value(0., '画时'), t.add(tm, t.mul(t.sub(t.noise(p, 14., 3), .5), .10))), 0., .16)
            col = t.mixc('MULTIPLY', t.mul(t.mul(pt.outputs[2], on), 1.), base, (.30, .50, .60)); col = t.mixc('MULTIPLY', t.mul(pt.outputs[1], on), col, (.80, .055, .035)); D = t.m('MAXIMUM', D, t.mul(t.mul(pt.outputs[0], on), .93)) if False else t.sub(1., t.mul(t.sub(1., D), t.sub(1., t.mul(t.mul(pt.outputs[0], on), .93))))
        sl = t.mul(t.img(tx+'/ink_seal.png', uv, 'EXTEND', cs='Non-Color'), t.value(1., '印')); col = t.mixc('MULTIPLY', sl, col, (.72, .030, .020)); c_ = t.ramp(D, [(0, (1, 1, 1)), (.30, (.52, .53, .55)), (.65, (.115, .115, .125)), (1, (.018, .017, .020))]); col = t.mixc('MULTIPLY', 1., col, c_); wet = t.ss(D, .55, .95)
        return t.mixs(.10, t.bsdf(col, t.lin(wet, 0, 1, .82, .30), normal=t.bump(t.add(t.mul(f, .35), t.mul(n, 1.6)), .022, .55), Specular_IOR_Level=.35), t.n('ShaderNodeBsdfTranslucent', [col]))
    m = M('宣纸面', paper); X, Y = np.meshgrid(np.linspace(-BX, BX, 120), np.linspace(-BY, BY, 80), indexing='ij'); Z = .006+.055*np.clip((np.abs(X)-BX+.55)/.55, 0, 1)**2.2*(1+.5*np.sin(Y*2.1))+.012*np.sin(X*1.3+.7)*np.sin(Y*1.1); i = np.arange(9600).reshape(120, 80); bl.mesh('宣纸面', np.stack([X, Y, Z*(sm((np.abs(Y-.15)-1.35)/.6))+.004], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), m)
    kit.keyval(m, '画时', F, [T(f)+.45*(1-float(sm((T(f)-1.9)/1.0))) for f in F])      # 小羊一成形，草和山就在它身边长出来，不等它起跑
    kit.keyval(m, '纸时', F, [T(f) for f in F]); f0 = int(T0*24)
    if not end: kit.keyval(m, '开流', F, [1. if f >= f0 else 0. for f in F]); kit.keyval(m, '墨在', F, [1-float(sm((T(f)-T1+.12)/.14)) for f in F]); kit.keyval(m, '印', F, [1-float(sm((T(f)-.72)/.4)) for f in F])
    else: kit.keyval(m, '印', F, [1. if T(f) >= STAMP else 0. for f in F])
    # 书案：深色木头；左边露一角镇纸，右上角砚台，下面搁着毛笔
    def desk(t): p = t.coord('Object'); g = t.vm('MULTIPLY', p, (.55, 5., 5.)); n = t.noise(g, 1.6, 6, .6, .5); r = t.m('FRACT', t.mul(t.add(n, t.noise(g, .7, 2)), 4.)); c_ = t.ramp(n, [(.3, (.055, .020, .008)), (.55, (.125, .050, .018)), (.75, (.20, .085, .032))]); return t.bsdf(t.mixc('MULTIPLY', .5, c_, t.ramp(r, [(0, (.55, .45, .4)), (.4, (1, 1, 1))])), .22, normal=t.bump(n, .010, .5), Coat_Weight=.5, Coat_Roughness=.08)
    bl.mesh('书案', [(-16, -12, -.03), (tl.X['type']-.72, -12, -.03), (tl.X['type']-.72, 16, -.03), (-16, 16, -.03)], [(0, 1, 2, 3)], M('书案', desk), smooth=False)
    st = M('砚石', lambda t: (lambda n: t.bsdf(t.mix(n, (.020, .021, .026), (.055, .055, .062)), .42, normal=t.bump(n, .01, .5)))(t.noise(t.coord('Object'), 7., 5))); ik = M('墨汁', lambda t: t.bsdf((.004, .004, .005), .03, normal=t.bump(t.noise(t.coord('Object'), 3., 2), .01, .4), Coat_Weight=1.)); br = M('铜镇', lambda t: (lambda n: t.bsdf(t.mix(n, (.34, .17, .05), (.80, .52, .20)), t.lin(n, 0, 1, .42, .20), Metallic=1., normal=t.bump(n, .006, .5)))(t.noise(t.coord('Object'), 9., 5)))
    rr = lambda w, h, r: box(-w/2+r, -h/2+r, w/2-r, h/2-r).buffer(r, 12); ys = kit.extrude('砚', rr(1.5, 1.15, .22).difference(af.translate(rr(1.12, .78, .30), -.06, 0)), .26, .03, 2, st, .26); ox, oy = 3.98, 2.44; kit.inst('砚', ys, (ox, oy, .01), (0, 0, -.16)); kit.inst('砚底', kit.extrude('砚底', rr(1.4, 1.05, .2), .10, 0, 1, st, .10), (ox, oy, .01), (0, 0, -.16)); kit.inst('墨池', kit.extrude('墨池', rr(1.12, .78, .30), .02, 0, 1, ik, .16), (ox-.06, oy+.01, .01), (0, 0, -.16))
    for y, r in ((2.42, .02),): v, fc = kit.rbox(3.3, .30, .24, .045); me = kit.joinmesh('镇纸', [(v, fc, 0)]); me.materials.append(br); kit.inst('镇纸', me, (-2.35, y, .25), (0, 0, r))
    bm = M('笔杆', lambda t: (lambda x: t.bsdf(t.ramp(t.noise(t.vm('MULTIPLY', t.coord('Object'), (22., 22., 1.6)), 1., 4), [(.3, (.42, .22, .07)), (.7, (.74, .50, .22))]), .25, Coat_Weight=.7, Coat_Roughness=.06))(0)); hm = M('笔毫', lambda t: (lambda z: t.bsdf(t.mix(t.ss(z, .05, .32), (.012, .011, .013), (.70, .56, .38)), .5, normal=t.bump(t.noise(t.vm('MULTIPLY', t.coord('Object'), (90., 90., 3.)), 1., 2), .01, 1.)))(t.xyz(t.coord('Object'))[2]))
    pen = bl.link(bpy.data.objects.new('笔', None)); pen.location = (-3.62, -1.72, .085); pen.rotation_euler = (np.radians(90), 0, np.radians(68)); h_ = bl.lathe('笔毫', [(1e-3, 0), (.022, .06), (.055, .20), (.075, .34), (.070, .50), (.060, .56)], hm, 32); g_ = bl.lathe('笔杆', [(.060, .54), (.082, .56), (.082, .72), (.066, .74), (.064, 3.0), (.075, 3.02), (.075, 3.10), (1e-3, 3.12)], bm, 32); h_.parent = g_.parent = pen
    # 撞上去溅起来的墨点：迎着镜头飞起来，再落回纸上
    if not end:
        bk = M('墨珠', lambda t: t.bsdf((.006, .006, .007), .05, Coat_Weight=1.)); sp = bl.sphere('墨珠母', 1., (0, 0, -90), bk, 16, 10).data
        for k in range(190):
            a = rng.uniform(-1.6, 1.9) if k % 3 else rng.uniform(0, 6.28); v = rng.gamma(2.2, 1.6); up = rng.uniform(2.2, 6.0); s = rng.gamma(1.4, .0095)+.005; d0 = rng.uniform(0, .16); p0 = np.array([rng.uniform(-1.4, .9), rng.uniform(-.6, .8), .02]) if k % 2 else np.array([-1.3, -.35, .02]); TT = 2*up/15.; P_, S_ = [], []
            for f in F: q = T(f)-T0-d0; on = 0 <= q <= TT; q = np.clip(q, 0, TT); P_.append((p0[0]+v*np.cos(a)*q, p0[1]+v*np.sin(a)*q, .02+up*q-7.5*q*q)); q2 = T(f)-T0-d0-TT; st = 1.+.22*v; S_.append((s*st, s*.85, s) if on else (s*1.7*(1-min(q2/.5, 1)), s*1.7*(1-min(q2/.5, 1)), s*.05) if q2 > 0 else (0, 0, 0))      # 飞的时候拉长，落下来摊成一点，慢慢洇没
            o = kit.inst('墨珠%d' % k, sp, rot=(0, 0, a)); kit.fkeys(o, 'location', F, P_); kit.fkeys(o, 'scale', F, S_)
    else:               # 片尾：石印章落下来、按住、提走
        sm_ = M('寿山石', lambda t: (lambda n: t.bsdf(t.mix(n, (.52, .20, .07), (.86, .58, .28)), .16, Subsurface_Weight=.25, Subsurface_Scale=.1, Coat_Weight=.6, Coat_Roughness=.05))(t.noise(t.coord('Object'), 3., 5, .6, 1.2))); g = rr(SGS*.76, SGS*1.28, .03); body = kit.extrude('印石', g, .95, .03, 2, sm_, .95); knob = [kit.meshdata(kit.extrude('钮', af.scale(g, 1-.10*k-.02*k*k, 1-.06*k-.03*k*k, origin=(0, 0)), .09, .03, 2, None, 1.03+.08*k)) for k in range(4)]
        me = kit.joinmesh('印章', [(*kit.meshdata(body), 0)]+[(*q, 0) for q in knob]); me.materials.append(sm_); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = kit.inst('印章', me); P_, R_ = [], []
        for f in F:
            t = T(f)-STAMP; h = 6.5*max(-t, 0)**1.25*2.2 if t < 0 else 0. if t < .16 else 9.*(t-.16)**1.7; k_ = min(max(-t, 0)*2.2, 1) if t < 0 else float(sm((t-.16)/.6)); P_.append((SGX+(1.6*k_ if t < 0 else 3.4*k_), SGY-(1.5*k_ if t < 0 else 2.6*k_), .012+h)); R_.append((-.35*k_, .30*k_, np.radians(1.5)+.5*k_))
        kit.fkeys(o, 'location', F, P_); kit.fkeys(o, 'rotation_euler', F, R_)
    # 光：左上角的窗；格子影子、一枝梅影落在纸上，轻轻晃
    d = np.array([.56, -.46, -.72]); L = [(bl.sun('案日', d, 5.6, .8, (1., .86, .64)), 5.6), (bl.area('案天', (-4, 7, 7), (0, 0, 0), 5., 330, (1., .93, .84)), 330)]
    kit.gobo('案窗棂', np.array([1.1, .25, 0])-d*9, (1.1, .25, 0), 15., 11., 6, 4, .13, True, (1, 5, 1, 3)); tw = [openc(q, 12) for q in ([(-3.4, 2.3), (-1.6, 1.5), (.0, 1.55), (1.5, .75), (2.7, .6)], [(-1.6, 1.5), (-.9, .55), (.1, .25)], [(0, 1.55), (.9, 2.1), (1.9, 2.05)])]; g = [ribbon(q, .13*(1-.7*np.linspace(0, 1, len(q)))) for q in tw]
    for q in tw:
        for i in np.linspace(8, len(q)-1, 6).astype(int): x, y = q[i]+rng.normal(0, .08, 2); g += [e[0] for e in place(plum(i), x, y, rng.uniform(.34, .5), i)]
    me = kit.extrude('梅影', unary_union([q for q in g if not q.is_empty]), .01, 0, 1, M('影', lambda t: t.bsdf((.02, .02, .02), .9)), 0); o = kit.inst('梅影', me); bl.look(o, np.array([1.9, .9, 0])-d*4.2, (1.9, .9, 0)); o.rotation_mode = 'XYZ'; e0 = np.array(o.rotation_euler); kit.fkeys(o, 'rotation_euler', F, [e0+[.010*np.sin(T(f)*1.3), .012*np.sin(T(f)*1.7+1), .022*np.sin(T(f)*.9)] for f in F]); o.visible_camera = o.visible_glossy = o.visible_diffuse = False
    return dict(world=((.88, .90, 1.), .48), lights=L)
