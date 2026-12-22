"""丝绣那段的贴图：一针一针铺的花（长短针晕色、盘金勾边），外加“第几秒绣到这里”的时间图。
python tex_silk.py 输出目录 → sk_col.png（颜色+遮罩）、sk_h.png（高低）、sk_t.png（时间）、sk_line.png（底稿线）、几只蝴蝶"""
import sys, os
import numpy as np, cv2
import tl
from patterns import *
PX = 440; X0, X1, Y0, Y1 = tl.X['silk']-.2, tl.X['lac']+.4, -2.9, 3.3          # 绣面范围（世界坐标）
TW = (11., 16.6)                                                                # 时间图 0~1 对应的秒数
class Cloth:
    def __init__(s, w, h, k=PX): s.k = k; s.h, s.w = int(h*k), int(w*k); s.col = np.zeros((s.h, s.w, 3), 'f4'); s.a = np.zeros((s.h, s.w), 'f4'); s.z = np.zeros((s.h, s.w), 'f4'); s.t = np.ones((s.h, s.w), 'f4'); s.ln = np.zeros((s.h, s.w), 'f4')
    def patch(s, g, pad=4):
        """多边形所在的小方块：切片、遮罩、每个像素的坐标、到边的距离"""
        x0, y0, x1, y1 = g.bounds; i0, i1 = max(int(x0*s.k)-pad, 0), min(int(x1*s.k)+pad+1, s.w); j0, j1 = max(int(s.h-y1*s.k)-pad, 0), min(int(s.h-y0*s.k)+pad+1, s.h)
        if i1-i0 < 3 or j1-j0 < 3: return None
        m = np.zeros((j1-j0, i1-i0), 'u1'); cs = []
        for q in polys(g):
            for r in [q.exterior]+list(q.interiors): p = np.array(r.coords); cs.append(np.round(np.c_[(p[:, 0]*s.k-i0)*16, (s.h-p[:, 1]*s.k-j0)*16]).astype('i4'))
        cv2.fillPoly(m, cs, 255, cv2.LINE_AA, 4); X, Y = np.meshgrid((np.arange(i0, i1)+.5)/s.k, (s.h-np.arange(j0, j1)-.5)/s.k); d = cv2.distanceTransform((m > 127).astype('u1'), cv2.DIST_L2, 3)/s.k; return (slice(j0, j1), slice(i0, i1)), m/255., X, Y, d
    def put(s, P, c, h, t):
        sl, m, X, Y, d = P; a = m[..., None]; s.col[sl] = s.col[sl]*(1-a)+np.clip(c, 0, 1)*a; s.z[sl] = s.z[sl]*(1-m)+h*m; s.t[sl] = np.where(m > .4, t, s.t[sl]); s.a[sl] = np.maximum(s.a[sl], m)
    def gold(s, g, w, t, c=(.95, .66, .22)):
        """盘金：沿边压一道金线"""
        for q in polys(g):
            P = s.patch(q.exterior.buffer(w/2))
            if P is None: continue
            sl, m, X, Y, d = P; tw = .5+.5*np.sin((X+Y)*2*np.pi/.022); sh = np.clip(d/(w*.5), 0, 1); s.put(P, np.array(c)*(.55+.55*sh[..., None]*(.6+.4*tw[..., None])), .034+.012*sh+.003*tw, t if np.isscalar(t) else t(X, Y))
    def sketch(s, g):
        for q in polys(g):
            p = np.array(q.exterior.coords); cv2.polylines(s.ln, [np.round(np.c_[p[:, 0]*s.k*16, (s.h-p[:, 1]*s.k)*16]).astype('i4')], True, 1., 2, cv2.LINE_AA, 4)
def hashn(i, s=0): return np.mod(np.sin(i*12.9898+s*78.233)*43758.5453, 1.)
def ramp(t, cols): cols = np.array(cols, float); t = np.clip(t, 0, .9999)*(len(cols)-1); i = t.astype(int); f = (t-i)[..., None]; f = np.clip((f-.35)/.3, 0, 1); return cols[i]*(1-f)+cols[i+1]*f
TH = .0125                                             # 一股线的粗细
def satin(C, g, base, axis, L, cols, t0, dur, seed=0, dome=.030, fan=True):
    """缎纹针铺一片花瓣：线从根往边放射；颜色长短针过渡"""
    P = C.patch(g)
    if P is None: return
    sl, m, X, Y, d = P; dx, dy = X-base[0], Y-base[1]; r = np.hypot(dx, dy); a = np.arctan2(dy, dx)-axis; a = (a+np.pi) % (2*np.pi)-np.pi
    ph = a*L*.62/TH if fan else (-dx*np.sin(axis)+dy*np.cos(axis))/TH; u = r/L if fan else (dx*np.cos(axis)+dy*np.sin(axis))/L; i = np.floor(ph); f = ph-i; j = hashn(i, seed); c = ramp(u+.22*(j-.5), cols); rd = np.sin(np.pi*f)
    c = c*(.62+.42*rd[..., None])*(.90+.20*hashn(i, seed+3)[..., None]); dm = np.sqrt(np.clip(d/(.16*L+.012), 0, 1)); h = dome*dm+.0052*rd; order = np.clip(.5+a/2.2, 0, 1) if fan else np.clip(.5+ph*TH/L, 0, 1); C.put(P, c, h, t0+dur*(order*.8+.2*np.clip(u, 0, 1)))
def T_(x, lead): return (tl.t_of(x)-lead-TW[0])/(TW[1]-TW[0])
PINK = [(.60, .03, .16), (.86, .16, .32), (.97, .46, .56), (1., .80, .82), (1., .95, .92)]; WHITE = [(.86, .34, .42), (.98, .72, .70), (1., .93, .88), (1., .99, .95)]; ORA = [(.78, .16, .02), (.96, .42, .06), (1., .70, .20), (1., .90, .55)]; YEL = [(.80, .40, .02), (.98, .72, .10), (1., .92, .45)]; BLU = [(.05, .12, .50), (.14, .34, .78), (.50, .70, .95), (.90, .95, 1.)]; VIO = [(.26, .06, .42), (.52, .22, .72), (.80, .58, .92), (.97, .90, 1.)]
GRN = [(.02, .16, .10), (.05, .32, .17), (.16, .52, .24), (.46, .72, .34)]; TEA = [(.01, .17, .20), (.03, .34, .36), (.18, .56, .52), (.60, .82, .72)]
def flower(C, x, y, s, seed, cols, t0, layers=None, gold=True):
    k = dict(layers=layers) if layers else {}; L = sorted(peony(seed, **k), key=lambda q: q[2]); D = .42/(TW[1]-TW[0]); n = max(q[2] for q in L)+1
    for g, tg, z, a, l, w in L:
        q = place([(g, tg, z)], x, y, s)[0][0]; C.sketch(q); t = t0+D*z/n; satin(C, q, (x, y), a+np.pi/2, s*l, cols, t, D/n*1.2, seed+z)
        if gold: C.gold(q, .0125, t+D/n)
    c = Point(x, y).buffer(.10*s); P = C.patch(c)
    if P: sl, m, X, Y, d = P; k_ = np.hypot(np.mod(X/.03, 1)-.5, np.mod(Y/.03, 1)-.5); C.put(P, np.array([1., .74, .18])*(1.15-k_[..., None]), .045-.02*k_, t0+D)      # 花心打籽
def leaf_s(C, x, y, L, rot, cols, t0, w=.26, bend=.3, seed=0):
    g, c = leaf(L, L*w, bend); g = af.translate(af.rotate(g, rot, origin=(0, 0), use_radians=True), x, y); R = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]]); c = c@R.T+[x, y]; C.sketch(g); P = C.patch(g); D = .30/(TW[1]-TW[0])
    if P is None: return
    sl, m, X, Y, d = P; q = np.stack([X, Y], -1).reshape(-1, 2); from_ = __import__('scipy.spatial', fromlist=['cKDTree']).cKDTree(c); dd, k = from_.query(q); tg = np.gradient(c, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); v = q-c[k]; sd = np.sign(tg[k, 0]*v[:, 1]-tg[k, 1]*v[:, 0]); al = k/len(c)*L; ph = (al-dd*.9)/TH; i = np.floor(ph); f = ph-i; rd = np.sin(np.pi*f)
    u = dd/(L*w); col = ramp(np.clip(.15+u*.75+.18*(hashn(i, seed)-.5)+.18*(sd > 0), 0, 1), cols)*(.62+.42*rd[:, None]); h = .022*np.sqrt(np.clip(d.ravel()/.03, 0, 1))+.0050*rd-.010*np.exp(-(dd/.008)**2); S = X.shape; C.put(P, col.reshape(*S, 3), h.reshape(S), (t0+D*(k/len(c))).reshape(S)); C.gold(ribbon(c[2:-3], .002), .010, t0+D)
def vine(C, pts, w, t0, cols=((.20, .10, .03), (.42, .24, .08))):
    c = openc(pts, 20); g = ribbon(c, w); P = C.patch(g)
    if P is None: return
    sl, m, X, Y, d = P; tw = .5+.5*np.sin((X*.8+Y)*2*np.pi/.03); C.put(P, np.array(cols[0])*(1-tw[..., None])+np.array(cols[1])*tw[..., None], .018+.006*tw, t0+.1*(X-X.min())/(np.ptp(X)+1e-6))
def cloud_s(C, x, y, s, flip, t0, cols=((.95, .97, .98), (.72, .88, .90), (.40, .68, .74))):
    g = place([(cloud(flip), '', 0)], x, y, s)[0][0]; C.sketch(g); P = C.patch(g)
    if P is None: return
    sl, m, X, Y, d = P; ph = Y/TH+3*np.sin(X*5); i = np.floor(ph); rd = np.sin(np.pi*(ph-i)); C.put(P, ramp(np.clip((y+.3*s-Y)/(.7*s)+.2*(hashn(i)-.5), 0, 1), cols)*(.66+.38*rd[..., None]), .024*np.sqrt(np.clip(d/.03, 0, 1))+.005*rd, t0+.08*(X-X.min())/np.ptp(X)); C.gold(g, .014, t0+.08)
def butterfly_tex(cols, seed, n=512):
    """一只蝴蝶（左右两翼展开）：颜色 + 遮罩 + 高低"""
    C = Cloth(1.7, 1.5, n/1.7); I = butterfly(); ox, oy = .85, .85
    for g, tg, z in sorted(I, key=lambda q: q[2]):
        q = af.translate(g, ox, oy)
        if tg == '翅': sg = 1 if g.centroid.x > 0 else -1; satin(C, q, (ox+sg*.02, oy+.02*(1 if z == 0 else -1)), np.arctan2(g.centroid.y, g.centroid.x), .92 if z == 0 else .72, cols if z == 0 else cols[::-1], 0, 0, seed+z); C.gold(q, .022, 0)
        else: P = C.patch(q); C.put(P, np.broadcast_to(np.array((1., .8, .3) if tg == '斑' else (.10, .05, .03)), P[1].shape+(3,)), .04, 0)
    return C
def save(d, n, C):
    a = np.dstack([C.col[..., ::-1]*255, C.a*255]).round().astype('u1'); cv2.imwrite('%s/%s_col.png' % (d, n), a); cv2.imwrite('%s/%s_h.png' % (d, n), (np.clip(C.z/.06, 0, 1)*65535).astype('u2'))
if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); C = Cloth(X1-X0, Y1-Y0); rng = np.random.default_rng(21); pts = []
    def free(x, y, r, k=1.): return all((x-a)**2+(y-b)**2 > (r+q)**2*k for a, b, q in pts)
    SET = [PINK, WHITE, ORA, PINK, BLU, VIO, WHITE, YEL]; n = 0
    for tr in range(5000):          # 大花在路两边，小花撒在路上
        x, y = rng.uniform(X0+.9, X1-.7), rng.uniform(Y0+.35, Y1-.45); big = abs(y+.05) > .92; s = rng.uniform(.34, .62) if big else rng.uniform(.10, .17)
        if not free(x, y, s*(1.05 if big else 1.7)): continue
        pts.append((x, y, s)); t0 = T_(x, rng.uniform(.45, .95)); X, Y = x-X0, y-Y0; cols = SET[int(rng.integers(len(SET)))]
        if big:
            for k in range(int(rng.integers(3, 6))): a = rng.uniform(0, TAU); leaf_s(C, X+.62*s*np.cos(a), Y+.62*s*np.sin(a), s*rng.uniform(.75, 1.05), a-np.pi/2+rng.uniform(-.4, .4), GRN if rng.random() < .6 else TEA, t0-.03, .27, rng.uniform(-.5, .5), n+k)
            flower(C, X, Y, s, n, cols, t0)
        else:
            for k in range(2): a = rng.uniform(0, TAU); leaf_s(C, X+.5*s*np.cos(a), Y+.5*s*np.sin(a), s*1.1, a-np.pi/2, GRN, t0-.02, .3, .2, n+k)
            flower(C, X, Y, s, n, cols, t0, ((5, 1., .48, 3), (5, .55, .28, 2)), gold=False)
        n += 1
        if n > 150: break
    for tr in range(400):           # 空档里填祥云和散叶
        x, y = rng.uniform(X0+.8, X1-.6), rng.uniform(Y0+.25, Y1-.3); s = rng.uniform(.30, .46)
        if abs(y) > .8 and free(x, y, s*.62): pts.append((x, y, s*.6)); cloud_s(C, x-X0, y-Y0, s, rng.random() < .5, T_(x, rng.uniform(.5, .9)))
    for tr in range(900):
        x, y = rng.uniform(X0+.6, X1-.5), rng.uniform(Y0+.2, Y1-.2)
        if free(x, y, .07): pts.append((x, y, .07)); leaf_s(C, x-X0, y-Y0, rng.uniform(.12, .2), rng.uniform(0, TAU), GRN if rng.random() < .5 else TEA, T_(x, rng.uniform(.4, .9)), .3, .3, tr)
    save(d, 'sk', C); cv2.imwrite(d+'/sk_t.png', (np.clip(cv2.GaussianBlur(C.t, (3, 3), 0), 0, 1)*65535).astype('u2')); cv2.imwrite(d+'/sk_line.png', (np.clip(C.ln, 0, 1)*255).astype('u1')); print('绣面', C.w, C.h, '花', n, len(pts))
    for i, cols in enumerate(([(1., .80, .30), (1., .45, .12), (.75, .10, .06)], [(.75, .92, 1.), (.20, .55, .90), (.04, .14, .50)], [(1., .96, .86), (1., .62, .66), (.80, .12, .30)], [(1., .95, .55), (.98, .70, .12), (.60, .22, .03)])): save(d, 'bf%d' % i, butterfly_tex(cols, i))
