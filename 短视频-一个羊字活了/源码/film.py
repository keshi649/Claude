"""整片：python film.py 输出目录 起始帧 结束帧 [宽 采样 步长 布景…]
每段布景一个 z_*.py；一次只装这几帧用得到的布景。"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
import bl, kit, tl, lamb_mats as LM, lamb_bl
from lamb_bl import Lamb

LEAD, BR = 1.8, .112
def bead_at(t):
    """红珠子的位置（全片一张表）"""
    x = tl.x_of(t)+LEAD; u = ((t-.25)/tl.BEAT) % 1; return np.array([x, 0., .52+BR+.62*4*u*(1-u)])
CAM = [ # t,   偏移x  y   z   距离  方位  俯仰  焦距 光圈 翻滚
    (7.6,  (.95, 0, .62, 7.0,  12, 17, 50, .95, 0)),
    (8.6,  (.95, 0, .52, 6.8,  14, 24, 50, .95, 0)),
    (10.2, (.90, 0, .50, 6.4,  18, 25, 50, .95, 0)),
    (11.6, (.90, 0, .60, 6.9,  10, 19, 50, .95, 0)),
    (12.4, (.90, 0, .70, 6.9,  10, 15, 50, .95, 0)),
]
class Ctx: pass
def setup(f0, f1, zones, W):
    c = Ctx(); c.work = W; c.tex = W+'/tex'; c.frames = list(range(f0-1, f1+2)); c.T = lambda f: f/tl.FPS; c.sc = bl.reset(); c.common = LM.common()
    c.npz = W+'/lamb.npz' if os.path.exists(W+'/lamb.npz') else W+'/lamb_lo.npz'
    return c
def lamb(c, style, name=None):
    L = Lamb(c.npz, name or style, mats={**c.common, **getattr(LM, style)()}); 
    for f in c.frames:
        st = tl.run.state(c.T(f)); L.pose(st['P'], f, blink(c.T(f)), st['bell']); L.root.location = (st['x'], 0, st['z']); L.root.keyframe_insert('location', frame=f)
    for o in [L.rig, L.root]+[q[0] for q in L.follow.values()]: kit.linear(o)
    return L
def blink(t):
    for b in (1.72, 5.3, 9.62, 13.2, 14.7, 19.3, 22.6):
        if abs(t-b) < .10: return 1-abs(t-b)/.10
    return 0.
def main():
    out, f0, f1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); w = int(sys.argv[4]) if len(sys.argv) > 4 else 480; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 12; step = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    W = os.environ.get('WORK', '/tmp/claude-0/s/908184175694/scratchpad/work'); t0 = time.time(); c = setup(f0, f1, None, W)
    import z_bowl
    env = z_bowl.build(c); L = lamb(c, 'porcelain')
    bd = bl.sphere('红珠', BR, mat=kit.bead_mat(), seg=48, rings=24); kit.keys(bd, 'location', c.frames, [bead_at(c.T(f)) for f in c.frames]); kit.linear(bd)
    cam = kit.Cam(tl.run, CAM)
    for f in c.frames: st = tl.run.state(c.T(f)); cam.key(f, c.T(f), (st['x']+.45, -.12, st['z']+.9))
    kit.linear(cam.ob); col, k = env['world']; bl.world(lambda t: t.n('ShaderNodeBackground', [t.ramp(t.lin(t.xyz(t.coord('Generated'))[2], -.1, .9), [(0, tuple(.75*q for q in col)), (.35, col), (1, tuple(1.15*q for q in col))]), k]))
    bl.quality(w, spp, 3, fast=w < 700); os.makedirs(out, exist_ok=True); print('BUILD', round(time.time()-t0, 1), flush=True)
    for f in range(f0, f1+1, step):
        p = '%s/f%04d.png' % (out, f)
        t = time.time(); c.sc.frame_set(f); bl.shot(p); print('FRAME', f, round(time.time()-t, 1), flush=True)
if __name__ == '__main__': main()
