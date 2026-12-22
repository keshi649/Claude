"""整片：python film.py 输出目录 起始帧 结束帧 [宽 采样 步长]
每段布景一个 z_*.py，全都摆在同一个世界里（一镜到底）；一次只装这几帧看得见的布景。"""
import sys, os, time, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
import bl, kit, tl, lamb_mats as LM, lamb_bl
from gait import ease
from lamb_bl import Lamb

ORDER = ['ink', 'type', 'bowl', 'silk', 'lac', 'cut', 'lamp']
SEE = dict(ink=(-1, 4.9), type=(1.3, 10.68), bowl=(6.3, 15.25), silk=(10.7, 17.3), lac=(15.0, 19.0), cut=(17.0, 23.4), lamp=(19.2, 24.7))     # 每段布景什么时候可能被镜头看见
STYLE = [('ink', -1, 4.), ('wood', 4., 8.), ('porcelain', 8., 12.), ('wool', 12., 16.), ('pearl', 16., 18.), ('paper', 18., tl.BREAK), ('lantern', tl.BREAK, 27.)]
GLOW = dict(wood=(1., .55, .18), porcelain=(.35, .65, 1.), wool=(1., .85, .55), pearl=(.5, .95, .85), paper=(1., .25, .15), lantern=(1., .6, .2))
def weight(z, t):
    a, b = tl.Z[z]; w = 1.
    if z != 'ink': w *= float(ease(t, a-.28, a+.22))
    if z != 'lamp': w *= 1-float(ease(t, b-.28, b+.22))
    return w

# ---------- 小羊：什么时候压扁、躺在纸上、换材质 ----------
YG = -.62                                              # 水墨那段：画里的地平线
def flat(t):
    if t < 5: return .012+(1-.012)*float(ease(t, 3.60, 4.10))
    if t < 19: return 1-.97*float(ease(t, 17.80, 18.14))
    return .03+.97*float(ease(t, tl.BREAK-.10, tl.BREAK+.30))
def lay(t): return float(ease(t, 3.50, 4.20))          # 0：躺在纸面上；1：站起来
def edge(tb, t): return tl.x_of(tb)-tl.x_of(t)         # 分界线在小羊身上的位置（世界里不动，小羊穿过去）
def blink(t):
    if t < 1.56: return 1-float(ease(t, 1.40, 1.52))          # 刚从墨里现身时闭着眼，甩着头睁开
    for b in (1.80, 5.3, 9.62, 13.2, 14.7, 19.3, 22.6):
        if abs(t-b) < .10: return 1-abs(t-b)/.10
    return 0.
def extra(t):
    """开场：甩甩头、看珠子、蹲一下再冲出去"""
    e = {}; sh = float(ease(t, 1.15, 1.25)*(1-ease(t, 1.45, 1.62))); e['headroll'] = .30*sh*np.sin(2*np.pi*(t-1.15)*7); e['ear'] = .55*sh*np.sin(2*np.pi*(t-1.15)*7+1.)
    e['crouch'] = float(ease(t, 1.66, 1.88)*(1-ease(t, 1.94, 2.08)))*1.; e['neck'] = -.22*float(ease(t, 1.5, 1.7)*(1-ease(t, 1.95, 2.1)))+.24*float(ease(t, 21.12, 21.40)*(1-ease(t, 21.56, 21.86))); return e
def lamb(c, style, a, b):
    m = {**LM.common(), **getattr(LM, style)()}; F, T = c.frames, c.T; st0 = style != 'ink' and any(abs(T(f)-a) < .45 for f in F); st1 = style != 'lantern' and any(abs(T(f)-b) < .45 for f in F)
    L = Lamb(c.npz, style, mats=m)
    if [q[0] for q in STYLE].index(style) % 2:          # 前后两只羊的表面错开一点点：完全重合时，光线穿过透明的那层会把另一层也漏掉
        for k in ('body', 'hornL', 'hornR', 'earL', 'earR'):
            me = L.p[k].data; n = len(me.vertices); co, nn = np.empty(3*n), np.empty(3*n); me.vertices.foreach_get('co', co); me.vertices.foreach_get('normal', nn); me.vertices.foreach_set('co', co+.0032*nn); me.update()
    ed0 = [edge(a, T(f)) if st0 else -9. for f in F]; ed1 = [edge(b, T(f)) if st1 else 9. for f in F]
    for k in ('body', 'horn', 'ear'):
        nm = STYLE[[s[0] for s in STYLE].index(style)+1][0] if style != 'lantern' else style
        if st0: kit.clip_mat(m[k], True, GLOW[style]); kit.keyval(m[k], '界起', F, ed0)
        if st1: kit.clip_mat(m[k], False, GLOW[nm]); kit.keyval(m[k], '界止', F, ed1)
    for f in F:
        t = T(f); s = tl.run.state(t, extra(t)); L.pose(s['P'], f, blink(t), s['bell']); u = lay(t); L.root.location = (s['x'], YG*(1-u), s['z']*u+.012*(1-u)); L.root.rotation_euler = (-np.pi/2*(1-u), 0, 0); L.root.scale = (1, flat(t), 1)
        for q in ('location', 'rotation_euler', 'scale'): L.root.keyframe_insert(q, frame=f)
    for o in [L.rig, L.root]+[q[0] for q in L.follow.values()]: kit.linear(o)
    # 眼睛、项圈这些小东西：分界线扫到了就整个换过去
    X = dict(eye=.62, glint=.66, lid=.62, cord=.36, bell=.50, slot=.50, loop=.48, horn=.5, ear=.4)
    for k, o in L.p.items():
        kind = next((q for q in X if k.startswith(q)), None)
        if st0 or st1: x = X.get(kind, None); on = [(e0 < 1.15 and e1 > -.75) if (x is None or kind in ('horn', 'ear')) else (e0 < x < e1) for e0, e1 in zip(ed0, ed1)]; kit.hidekeys(o, F, on)
    if style == 'ink':
        for k in ('body', 'horn', 'ear', 'lid'): kit.keyval(m[k], '现', F, [float(ease(T(f), 1.12, 1.27)) for f in F]); kit.keyval(m[k], '底', F, [.95*float(ease(T(f), 1.16, 1.34)) for f in F])
        for k, o in L.p.items():
            t0 = next((q for p_, q in (('eye', 1.20), ('gli', 1.20), ('lid', 1.20), ('cord', 1.34), ('bell', 1.42), ('slot', 1.42), ('loop', 1.42)) if k.startswith(p_)), None)
            if t0: kit.hidekeys(o, F, [T(f) >= t0 and (e1 > X.get(k.rstrip('LR01'), .5)) for f, e1 in zip(F, ed1)])
            elif T(F[0]) < 1.1 and not st1: kit.hidekeys(o, F, [T(f) >= 1.10 for f in F])                              # 还没现身就整只藏起来：几十层透明面叠着会算成黑块
    if style == 'lantern':          # 吞下珠子之前只是一盏没点的纸灯；火从嘴里滑到肚子，落地时整只亮起来
        lit = [.30+float(ease(T(f), tl.LIT-.02, tl.LIT+.10))*(2.0+1.8*np.exp(-3.*max(T(f)-tl.LIT-.1, 0))) for f in F]; q = tl.pch([(tl.CATCH, .88, .955), (tl.CATCH+.14, .60, .88), (tl.CATCH+.28, .40, .68), (tl.LIT, .02, .56)]); P_ = np.array([q(T(f)) for f in F]); lit = [2.7]*len(F) if os.environ.get('COVER') else lit; fk = [float(ease(T(f), tl.CATCH, tl.CATCH+.05))*(1.+.6*float(ease(T(f), tl.LIT, tl.LIT+.1))) for f in F]
        for k in ('body', 'horn', 'ear', 'lid'): kit.keyval(m[k], '灯芯', F, lit); kit.keyval(m[k], '火x', F, P_[:, 0]); kit.keyval(m[k], '火z', F, P_[:, 1]); kit.keyval(m[k], '火强', F, fk)
    if style == 'wool':
        lamb_bl.wool_coat(L, LM.fleece()); L.coat = [q for q in L.coat]
        for o, md, sid, sid2 in L.coat:
            if st0:
                sk = getattr(md.properties.inputs, sid); kit.fkeys(o, sk.path_from_id()+'.value', F, [float(np.clip((1.15-e)/2.05, 0, 1)) for e in ed0])
            if st1: sk = getattr(md.properties.inputs, sid2); kit.fkeys(o, sk.path_from_id()+'.value', F, [float(e) for e in ed1]); kit.hidekeys(o, F, [e > -.85 for e in ed1])          # 毛跟着分界线从头往尾收，不许整身一起消失
            kit.linear(o)
    return L

# ---------- 红珠子 ----------
LEAD, BR = 1.8, .112
def mouth(t, dx=0.):
    """小羊嘴边那一点（世界坐标 x、z）"""
    s = tl.run.state(t, extra(t)); p = np.array(s['P']['head'])@np.array([.88+dx, 0, .955, 1.]); return s['x']+p[0], float(s['z'])+p[2]
def bead_at(t):
    """红珠子的位置（全片一张表）"""
    if t < 2.35:               # 纸上：从左边滚进来，0.5 秒撞在字上，弹到右边等着
        k = np.array([(-.5, -7.8, -.9), (0, -5.2, -.80), (.5, -1.55, -.42), (.62, -.6, -1.55), (.9, 1.2, -1.45), (1.3, 2.05, -.62), (1.6, 2.15, -.50), (2.0, 2.25, -.48), (2.35, tl.x_of(2.35)+LEAD+.55, -.46)]); p = tl.pch([tuple(q) for q in k])(t); return np.array([p[0], p[1], BR+.01])
    u = float(ease(t, 3.4, 3.9)); x = tl.x_of(t)+LEAD+.55*(1-float(ease(t, 2.35, 3.2))); q = ((t-.25)/tl.BEAT) % 1; hop = 4*q*(1-q); hp, base = .62, .52
    if t < 8: hp, base = .42, .02
    if 8 <= t < 11.8: hp, base = .62, .52
    if t >= 11.8: hp, base = .38, .02
    if t >= 18: hp, base = .55, .02
    if t > 20.55: k = [(20.55, tl.x_of(20.55)+LEAD, .55), (20.75, tl.x_of(20.75)+1.95, .95), (21.05, tl.x_of(21.05)+1.78, 2.25), (21.30, tl.x_of(21.30)+1.36, 3.02), (tl.CATCH, *mouth(tl.CATCH, .07)), (tl.CATCH+.06, *mouth(tl.CATCH+.06, -.06))]; q = tl.pch(k)(t); return np.array([q[0], 0., q[1]])      # 珠子高高抛起来，小羊跳到最高处一口吞下
    return np.array([x, -.46*(1-u), BR+.01+(base+hp*hop)*u])

# ---------- 镜头 ----------
CAM = [ # t,   偏移x  y   z   距离  方位  俯仰  焦距 光圈 翻滚
    (0.0,  (0., .30, 0., 11.4,  0, 89, 50, 1.8, -2.5)), (.5, (0., .28, 0., 10.8, 0, 89, 50, 1.8, -2.)), (1.35, (.32, .05, 0., 7.2, 0, 88.5, 50, 1.8, 0)), (1.85, (.45, .05, 0., 6.8, 0, 88, 50, 1.8, 0)), (2.65, (.42, .42, 0., 10.4, 0, 86, 50, 2.2, 0)), (3.05, (.70, .30, 0., 9.6, 0, 80, 50, 2., 0)),
    (3.55, (1.0, 0, .25, 7.6, -4, 63, 50, 1.2, 0)), (4.05, (.95, 0, .70, 7.0, -12, 40, 50, 1.0, 0)), (4.6, (.95, 0, .60, 6.6, -13, 25, 50, .95, 0)), (5.8, (1.0, 0, .62, 6.5, 6, 20, 50, .95, 0)), (7.0, (1.0, 0, .62, 6.3, 22, 18, 50, .95, 0)),
    (7.7, (.95, 0, .66, 6.9, 14, 18, 50, .95, 0)), (8.6, (.95, 0, .52, 6.8, 14, 24, 50, .95, 0)), (10.2, (.90, 0, .50, 6.4, 18, 25, 50, .95, 0)), (11.3, (.90, 0, .60, 6.6, 20, 18, 50, .95, 0)),
    (12.0, (.45, 0, .62, 5.9, 47, 11, 50, 1.1, 0)), (12.75, (.80, 0, .60, 5.9, 24, 14, 50, .95, 0)), (13.9, (.80, 0, .60, 5.4, 6, 13, 50, .95, 0)), (14.7, (.55, 0, .74, 4.1, 28, 9, 50, 1.1, 0)), (15.5, (.90, 0, .62, 6.0, 14, 13, 50, .95, 0)),
    (16.5, (1.0, 0, .55, 6.4, -4, 9, 50, .95, 0)), (17.4, (.95, 0, .62, 6.0, 14, 9, 50, .95, 0)), (18.0, (.60, 0, .80, 5.9, 32, 8, 50, 1.0, 0)), (18.6, (1.0, 0, .80, 6.6, 6, 5, 50, 1.2, 0)), (19.15, (1.1, 0, .86, 6.9, 2, 4, 50, 1.4, 0)),
    (19.95, (1.5, 0, 1.15, 12.6, 6, 5, 50, 1.6, 0)), (20.72, (1.1, 0, .85, 8.2, 14, 6, 50, 1.2, 0)), (21.1, (1.0, 0, 1.05, 7.9, 15, -2, 47, 1.2, 0)), (tl.CATCH, (.62, 0, 1.18, 6.9, 13, -8, 45, 1.2, 0)), (21.98, (.75, 0, .95, 6.5, 8, 1, 43, 1.1, 0)), (22.4, (1.0, 0, 1.68, 7.3, 5, -5, 35, 1.1, 0)), (23.0, (.6, 0, 1.75, 8.0, 2, -4, 35, 1.2, 0)), (23.5, (-1.4, 1.2, .5, 13., 0, 42, 42, 1.6, 0)), (24.05, (-3.75, 2.07, -.55, 19.2, 0, 88.5, 50, 2.5, -1.)), (24.6, (-3.75, 2.07, -.55, 18.6, 0, 89, 50, 2.5, -2.)),
]
CAM_END = [(24.0, (0., .30, 0., 12.35, 0, 89, 50, 1.8, -3.2)), (24.6, (0., .30, 0., 12.1, 0, 89, 50, 1.8, -3.0)), (26., (0., .30, 0., 11.4, 0, 89, 50, 1.8, -2.5))]          # 最后一格接得上第一格
if os.environ.get('COVER'): CAM = [(a, (.50, 0, 1.98, 7.4, 9, -10, 40, 1.4, 0)) for a in (20., 21., 22., 23.)]; tl.FIRE = (20.98, 21.12, 21.05, 21.16, 21.0, 21.08, 20.92)          # 封面另摆一个机位：小羊居中、月亮衬在身后、烟花提前开
def drift(z, before, F, T):
    """纸灯笼是盏漂在水上的灯：小羊跳出去以后，连灯带碎纸往左漂走，给俯拍腾地方"""
    if z != 'cut' or T(F[-1]) < 22.1: return
    r = bl.link(bpy.data.objects.new('灯船', None))
    for o in list(bpy.data.objects):
        if o.name not in before and o is not r and o.parent is None: o.parent = r
    kit.fkeys(r, 'location', F, [(-11.5*float(ease(T(f), 22.15, 23.9)), 0, .02*np.sin(T(f)*1.5)*float(ease(T(f), 21.5, 22.5))) for f in F])
class Ctx: pass
def main():
    out, f0, f1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); w = int(sys.argv[4]) if len(sys.argv) > 4 else 480; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 8; step = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    c = Ctx(); c.work = W = os.environ.get('WORK', '/tmp/claude-0/s/908184175694/scratchpad/work'); c.tex = W+'/tex'; t0 = time.time(); c.frames = list(range(f0-1, f1+2)); c.T = lambda f: f/tl.FPS; c.sc = bl.reset(); F, T = c.frames, c.T
    c.npz = W+('/lamb.npz' if w > 700 else '/lamb_lo.npz'); a, b = T(f0), T(f1); only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None; env = {}
    END = a > 24.99*0+tl.DUR; f0, f1 = (f0-1000, f1-1000) if END else (f0, f1)
    if END: c.frames = F = list(range(f0-1, f1+2)); import z_ink; env['ink'] = z_ink.build(c, True)          # 帧号 +1000：片尾那个镜头（回到纸上）
    for z in ORDER:
        if not END and a <= SEE[z][1] and b >= SEE[z][0] and (not only or z in only) and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'z_%s.py' % z)): n0 = set(o.name for o in bpy.data.objects); env[z] = importlib.import_module('z_'+z).build(c); drift(z, n0, F, T)
    for s, x, y in STYLE:
        if not END and a < y+.40 and b > x-.40: lamb(c, s, x, y)
    bd = bl.sphere('红珠', BR, mat=kit.bead_mat(), seg=48, rings=24); kit.fkeys(bd, 'location', F, [bead_at(T(f)) for f in F]); kit.fkeys(bd, 'rotation_euler', F, [(0, tl.x_of(T(f))/BR*.35, 0) for f in F])
    if any(tl.x_of(T(f))+LEAD > tl.X['silk'] and T(f) < 16.4 for f in F) and 'silk' in env:
        b2 = bl.sphere('线球', BR, mat=kit.bead_mat('thread'), seg=48, rings=24); kit.fkeys(b2, 'location', F, [bead_at(T(f)) for f in F]); kit.fkeys(b2, 'rotation_euler', F, [(.4, tl.x_of(T(f))/BR*.35, .3) for f in F]); on = [tl.X['silk'] < bead_at(T(f))[0] < tl.X['lac'] for f in F]; kit.hidekeys(b2, F, on); kit.hidekeys(bd, F, [not q for q in on])
    kit.fkeys(bd, 'scale', F, [[1-float(ease(T(f), tl.CATCH, tl.CATCH+.07))]*3 for f in F]) if T(F[-1]) > 21.2 else None
    kit.keyval(bd.data.materials[0], '珠亮', F, [.10+.62*float(ease(T(f), 20.35, 20.80)) for f in F])                              # 到了夜里，珠子自己发亮
    if END: bd.hide_render = True
    cam = kit.Cam(tl.run, CAM_END if END else CAM); cam.X = 0. if END else None
    for f in F: t = T(f); s = tl.run.state(t); u = 0. if END else lay(t); fp = np.array([(0. if END else s['x'])+.45, YG*(1-u)-.12*u, (s['z']+.9)*u]); cam.key(f, t, fp)
    kit.linear(cam.ob); kit.linear(cam.ob.data)
    # 灯光和天光随段落交接
    tot = [max(1e-3, sum(weight(z, T(f)) for z in env)) for f in F]; W_ = {z: [1. if END else weight(z, T(f))/q for f, q in zip(F, tot)] for z in env}
    for z, e in env.items():
        for ob, k in e.get('lights', []): kit.fkeys(ob.data, 'energy', F, [k*q if np.isscalar(k) else k[i]*q for i, q in enumerate(W_[z])])
        for ob, k in e.get('free', []): kit.fkeys(ob.data, 'energy', F, k)
        for m, nm, k in e.get('glow', []): kit.keyval(m, nm, F, [(k*q if np.isscalar(k) else k[i]*q) for i, q in enumerate(W_[z])])
    def wfn(t):
        g = t.lin(t.xyz(t.coord('Generated'))[2], -.1, .9); sky = lambda a: t.n('ShaderNodeBackground', [t.scale(t.vec(*[t.value(.5, a+q) for q in 'RGB']), t.lin(g, 0, 1, .75, 1.15)), t.value(.3, a+'强')])
        return t.mixs(t.n('ShaderNodeLightPath', out=None).outputs['Is Camera Ray'], sky('天'), sky('望'))
    wd = bl.world(wfn); C = np.array([sum(W_[z][i]*np.array(env[z]['world'][0]) for z in env) for i in range(len(F))]); K = [sum(W_[z][i]*env[z]['world'][1] for z in env) for i in range(len(F))]
    # 宫灯外面就是夜河：镜头直接看见的天，一露出来就该是夜空，不能跟着段落的环境光从白慢慢变黑
    nt = [('lamp' in env) and T(f) > 19.02 for f in F]; CS = np.array([env['lamp']['world'][0] if n else q for n, q in zip(nt, C)]); KS = [env['lamp']['world'][1] if n else q for n, q in zip(nt, K)]
    for a, c_, k_ in (('天', C, K), ('望', CS, KS)):
        for i, q in enumerate('RGB'): kit.keyval(wd, a+q, F, c_[:, i])
        kit.keyval(wd, a+'强', F, k_)
    bl.quality(w, spp, 3, fast=w < 700, blur=.32, prefilter='ACCURATE' if 'lamp' in env else 'FAST');          # 夜里到处是虚焦的灯和细绳：辅助图不先降噪，月亮上会留下一撮撮黑点
    c.sc.cycles.transparent_max_bounces = 32 if T(F[0]) < 1.5 else 8; os.makedirs(out, exist_ok=True); print('BUILD', round(time.time()-t0, 1), list(env), flush=True)
    if os.environ.get('THREADS'): c.sc.render.threads_mode = 'FIXED'; c.sc.render.threads = int(os.environ['THREADS'])
    for f in range(f0, f1+1, step):
        p = '%s/%s%04d.png' % (out, 'e' if END else 'f', f); t = time.time()
        if os.environ.get('SKIP') and os.path.exists(p) and os.path.getsize(p) > 1000: continue          # 断点续渲
        c.sc.frame_set(f); bl.shot(p); print('FRAME', f, round(time.time()-t, 1), flush=True)
if __name__ == '__main__': main()
