"""整片：python film.py 输出目录 起始帧 结束帧 [宽 采样 步长]
每段布景一个 z_*.py，全都摆在同一个世界里（一镜到底）；一次只装这几帧看得见的布景。"""
import sys, os, time, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
import bl, kit, tl, lamb_mats as LM, lamb_bl
from gait import ease
from lamb_bl import Lamb

ORDER = ['ink', 'type', 'bowl', 'silk', 'lac', 'cut', 'lamp']
SEE = dict(ink=(-1, 5.0), type=(2.7, 9.3), bowl=(6.3, 13.5), silk=(10.7, 17.3), lac=(15.0, 19.0), cut=(17.0, 21.2), lamp=(19.3, 24.6))     # 每段布景什么时候可能被镜头看见
STYLE = [('ink', -1, 4.), ('wood', 4., 8.), ('porcelain', 8., 12.), ('wool', 12., 16.), ('pearl', 16., 18.), ('paper', 18., 21.), ('lantern', 21., 27.)]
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
    return .03+.97*float(ease(t, 20.62, 21.05))
def lay(t): return float(ease(t, 3.50, 4.20))          # 0：躺在纸面上；1：站起来
def edge(tb, t): return tl.x_of(tb)-tl.x_of(t)         # 分界线在小羊身上的位置（世界里不动，小羊穿过去）
def blink(t):
    for b in (1.30, 1.72, 5.3, 9.62, 13.2, 14.7, 19.3, 22.6):
        if abs(t-b) < .10: return 1-abs(t-b)/.10
    return 0.
def extra(t):
    """开场：甩甩头、看珠子、蹲一下再冲出去"""
    e = {}; sh = float(ease(t, 1.15, 1.25)*(1-ease(t, 1.45, 1.62))); e['headroll'] = .30*sh*np.sin(2*np.pi*(t-1.15)*7); e['ear'] = .55*sh*np.sin(2*np.pi*(t-1.15)*7+1.)
    e['crouch'] = float(ease(t, 1.66, 1.88)*(1-ease(t, 1.94, 2.08)))*1.; e['neck'] = -.22*float(ease(t, 1.5, 1.7)*(1-ease(t, 1.95, 2.1))); return e
def lamb(c, style, a, b):
    m = {**LM.common(), **getattr(LM, style)()}; F, T = c.frames, c.T; st0 = style != 'ink' and any(abs(T(f)-a) < .45 for f in F); st1 = style != 'lantern' and any(abs(T(f)-b) < .45 for f in F)
    L = Lamb(c.npz, style, mats=m); ed0 = [edge(a, T(f)) if st0 else -9. for f in F]; ed1 = [edge(b, T(f)) if st1 else 9. for f in F]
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
    if style == 'wool':
        lamb_bl.wool_coat(L, LM.fleece()); L.coat = [q for q in L.coat]
        for o, md, sid in L.coat:
            if st0:
                for f, e in zip(F, ed0): md[sid] = float(np.clip((1.15-e)/2.05, 0, 1)); o.keyframe_insert('modifiers["%s"]["%s"]' % (md.name, sid), frame=f)
            if st1: kit.hidekeys(o, F, [e > -.2 for e in ed1])
            kit.linear(o)
    return L

# ---------- 红珠子 ----------
LEAD, BR = 1.8, .112
def bead_at(t):
    """红珠子的位置（全片一张表）"""
    if t < 2.35:               # 纸上：从左边滚进来，0.5 秒撞在字上，弹到右边等着
        k = np.array([(-.5, -7.8, -.9), (0, -5.2, -.80), (.5, -1.55, -.42), (.62, -.6, -1.55), (.9, 1.2, -1.45), (1.3, 2.05, -.62), (1.6, 2.15, -.50), (2.0, 2.25, -.48), (2.35, tl.x_of(2.35)+LEAD+.55, -.46)]); p = tl.pch([tuple(q) for q in k])(t); return np.array([p[0], p[1], BR+.01])
    u = float(ease(t, 3.4, 3.9)); x = tl.x_of(t)+LEAD+.55*(1-float(ease(t, 2.35, 3.2))); q = ((t-.25)/tl.BEAT) % 1; hop = 4*q*(1-q); hp, base = .62, .52
    if t < 8: hp, base = .42, .02
    if 8 <= t < 11.8: hp, base = .62, .52
    if t >= 11.8: hp, base = .38, .02
    if t >= 18: hp, base = .55, .02
    return np.array([x, -.46*(1-u), BR+.01+(base+hp*hop)*u])

# ---------- 镜头 ----------
CAM = [ # t,   偏移x  y   z   距离  方位  俯仰  焦距 光圈 翻滚
    (0.0,  (0., .30, 0., 11.4,  0, 89, 50, 1.8, -2.5)), (.5, (0., .28, 0., 10.8, 0, 89, 50, 1.8, -2.)), (1.35, (.35, .02, 0., 7.4, 0, 88.5, 50, 1.8, 0)), (2.0, (.55, .02, 0., 6.9, 0, 87, 50, 1.8, 0)), (3.05, (1.05, .02, 0., 7.6, 0, 82, 50, 1.6, 0)),
    (3.55, (1.05, 0, .25, 7.5, -4, 66, 50, 1.2, 0)), (4.05, (.95, 0, .70, 7.0, -12, 40, 50, 1.0, 0)), (4.6, (.95, 0, .55, 6.5, -13, 28, 50, .95, 0)), (5.8, (1.0, 0, .42, 6.1, 8, 33, 50, .95, 0)), (7.0, (1.0, 0, .48, 6.0, 24, 27, 50, .95, 0)),
    (7.7, (.95, 0, .66, 6.9, 14, 18, 50, .95, 0)), (8.6, (.95, 0, .52, 6.8, 14, 24, 50, .95, 0)), (10.2, (.90, 0, .50, 6.4, 18, 25, 50, .95, 0)), (11.3, (.90, 0, .60, 6.6, 20, 18, 50, .95, 0)),
    (12.0, (.60, 0, .72, 5.7, 36, 12, 50, .95, 0)), (12.8, (.85, 0, .60, 6.0, 18, 15, 50, .95, 0)), (13.9, (.80, 0, .60, 5.4, 6, 13, 50, .95, 0)), (14.7, (.55, 0, .74, 4.1, 28, 9, 50, 1.1, 0)), (15.5, (.90, 0, .62, 6.0, 14, 13, 50, .95, 0)),
    (16.5, (1.0, 0, .55, 6.4, -4, 9, 50, .95, 0)), (17.4, (.95, 0, .62, 6.0, 14, 9, 50, .95, 0)), (18.0, (.60, 0, .80, 5.9, 32, 8, 50, 1.0, 0)), (18.6, (1.0, 0, .80, 6.6, 6, 5, 50, 1.2, 0)), (19.4, (1.1, 0, .90, 7.2, 0, 4, 50, 1.4, 0)),
    (20.3, (1.3, 0, 1.3, 14., 8, 5, 50, 1.6, 0)), (21.1, (1.2, 0, .9, 11., 16, 8, 50, 1.2, 0)), (22.0, (.7, 0, 1.0, 6.6, 12, 6, 50, .95, 0)), (22.6, (.7, 0, 1.3, 7.6, 4, 7, 45, 1.1, 0)), (23.4, (.4, 1., .6, 13., 0, 50, 45, 1.6, 0)), (24.2, (0., 1.3, 0., 19., 0, 88, 50, 2.5, 0)), (24.6, (0., 1.3, 0., 18.6, 0, 89, 50, 2.5, 0)),
]
class Ctx: pass
def main():
    out, f0, f1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); w = int(sys.argv[4]) if len(sys.argv) > 4 else 480; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 8; step = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    c = Ctx(); c.work = W = os.environ.get('WORK', '/tmp/claude-0/s/908184175694/scratchpad/work'); c.tex = W+'/tex'; t0 = time.time(); c.frames = list(range(f0-1, f1+2)); c.T = lambda f: f/tl.FPS; c.sc = bl.reset(); F, T = c.frames, c.T
    c.npz = W+('/lamb.npz' if w > 700 else '/lamb_lo.npz'); a, b = T(f0), T(f1); only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None; env = {}
    for z in ORDER:
        if a <= SEE[z][1] and b >= SEE[z][0] and (not only or z in only) and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'z_%s.py' % z)): env[z] = importlib.import_module('z_'+z).build(c)
    for s, x, y in STYLE:
        if a < y+.40 and b > x-.40: lamb(c, s, x, y)
    bd = bl.sphere('红珠', BR, mat=kit.bead_mat(), seg=48, rings=24); kit.fkeys(bd, 'location', F, [bead_at(T(f)) for f in F]); kit.fkeys(bd, 'rotation_euler', F, [(0, tl.x_of(T(f))/BR*.35, 0) for f in F])
    if any(tl.x_of(T(f))+LEAD > tl.X['silk'] and T(f) < 16.4 for f in F) and 'silk' in env:
        b2 = bl.sphere('线球', BR, mat=kit.bead_mat('thread'), seg=48, rings=24); kit.fkeys(b2, 'location', F, [bead_at(T(f)) for f in F]); kit.fkeys(b2, 'rotation_euler', F, [(.4, tl.x_of(T(f))/BR*.35, .3) for f in F]); on = [tl.X['silk'] < bead_at(T(f))[0] < tl.X['lac'] for f in F]; kit.hidekeys(b2, F, on); kit.hidekeys(bd, F, [not q for q in on])
    cam = kit.Cam(tl.run, CAM)
    for f in F: t = T(f); s = tl.run.state(t); u = lay(t); fp = np.array([s['x']+.45, YG*(1-u)-.12*u, (s['z']+.9)*u]); cam.key(f, t, fp)
    kit.linear(cam.ob); kit.linear(cam.ob.data)
    # 灯光和天光随段落交接
    tot = [max(1e-3, sum(weight(z, T(f)) for z in env)) for f in F]; W_ = {z: [weight(z, T(f))/q for f, q in zip(F, tot)] for z in env}
    for z, e in env.items():
        for ob, k in e.get('lights', []): kit.fkeys(ob.data, 'energy', F, [k*q if np.isscalar(k) else k[i]*q for i, q in enumerate(W_[z])])
        for m, nm, k in e.get('glow', []): kit.keyval(m, nm, F, [(k*q if np.isscalar(k) else k[i]*q) for i, q in enumerate(W_[z])])
    def wfn(t):
        g = t.lin(t.xyz(t.coord('Generated'))[2], -.1, .9); rgb = [t.value(.5, '天%s' % q) for q in 'RGB']; k = t.value(.3, '天强'); return t.n('ShaderNodeBackground', [t.scale(t.vec(*rgb), t.lin(g, 0, 1, .75, 1.15)), k])
    wd = bl.world(wfn); C = np.array([sum(W_[z][i]*np.array(env[z]['world'][0]) for z in env) for i in range(len(F))]); K = [sum(W_[z][i]*env[z]['world'][1] for z in env) for i in range(len(F))]
    for i, q in enumerate('RGB'): kit.keyval(wd, '天'+q, F, C[:, i])
    kit.keyval(wd, '天强', F, K); bl.quality(w, spp, 3, fast=w < 700, blur=.32); os.makedirs(out, exist_ok=True); print('BUILD', round(time.time()-t0, 1), list(env), flush=True)
    for f in range(f0, f1+1, step):
        p = '%s/f%04d.png' % (out, f); t = time.time(); c.sc.frame_set(f); bl.shot(p); print('FRAME', f, round(time.time()-t, 1), flush=True)
if __name__ == '__main__': main()
