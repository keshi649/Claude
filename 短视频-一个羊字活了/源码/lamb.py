"""小羊的网格：距离场拼出身体 → marching cubes → 算顶点属性（羊毛卷、分区、骨骼权重）。
同一只羊换七种材质，靠的就是这些属性。单位：身长约 1.4，朝 +X，Z 向上，镜头在 -Y 一侧。
用法：python lamb.py 输出.npz [格子大小]"""
import sys
import numpy as np
from skimage import measure
from scipy.spatial import cKDTree

V = lambda *a: np.array(a, float)

# ---------- 骨骼（静止姿势的关节位置） ----------
BONES = ['pelvis', 'chest', 'neck', 'head', 'tail',
         'FL1', 'FL2', 'FL3', 'FR1', 'FR2', 'FR3',
         'HL1', 'HL2', 'HL3', 'HR1', 'HR2', 'HR3',
         'earL1', 'earL2', 'earR1', 'earR2']
BI = {n: i for i, n in enumerate(BONES)}
PARENT = {'pelvis': None, 'chest': 'pelvis', 'neck': 'chest', 'head': 'neck', 'tail': 'pelvis',
          'FL1': 'chest', 'FL2': 'FL1', 'FL3': 'FL2', 'FR1': 'chest', 'FR2': 'FR1', 'FR3': 'FR2',
          'HL1': 'pelvis', 'HL2': 'HL1', 'HL3': 'HL2', 'HR1': 'pelvis', 'HR2': 'HR1', 'HR3': 'HR2',
          'earL1': 'head', 'earL2': 'earL1', 'earR1': 'head', 'earR2': 'earR1'}
JOINT = {'pelvis': V(-.18, 0, .60), 'chest': V(.02, 0, .61), 'neck': V(.27, 0, .70), 'head': V(.47, 0, .93),
         'tail': V(-.44, 0, .69)}
FX, FY, HX, HY = .23, .105, -.27, .11
for s, y in (('L', 1), ('R', -1)):
    JOINT['F%s1' % s] = V(FX, y*FY, .49); JOINT['F%s2' % s] = V(FX+.012, y*FY, .275); JOINT['F%s3' % s] = V(FX, y*FY, .075)
    JOINT['H%s1' % s] = V(HX, y*HY, .49); JOINT['H%s2' % s] = V(HX-.055, y*HY, .275); JOINT['H%s3' % s] = V(HX-.015, y*HY, .075)
HS = 1.14        # 头的放大倍数（绕头关节）
def hs(p): return JOINT['head']+(p-JOINT['head'])*HS
def hi(p): return JOINT['head']+(p-JOINT['head'])/HS
EARDIR = {'L': V(-.80, .58, -.02), 'R': V(-.80, -.58, -.02)}
EARBASE = {'L': V(.440, .160, 1.115), 'R': V(.440, -.160, 1.115)}
for s in 'LR':
    d = EARDIR[s]/np.linalg.norm(EARDIR[s])
    JOINT['ear%s1' % s] = hs(EARBASE[s]); JOINT['ear%s2' % s] = hs(EARBASE[s] + d*.15)

# ---------- 距离场 ----------
def ell(p, c, r):
    q = (p-c)/r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q/r, axis=-1)+1e-9
    return k0*(k0-1)/k1
def cone(p, a, b, ra, rb):
    ab = b-a; h = np.clip(((p-a)@ab)/(ab@ab), 0, 1)
    return np.linalg.norm(p-a-h[..., None]*ab, axis=-1) - (ra+(rb-ra)*h)
def smin(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b+(a-b)*h - k*h*(1-h)

def parts(p):
    """每个基本体：(距离, 骨头, 是不是羊毛区)"""
    P = []
    add = lambda d, b, w: P.append((d*(HS if b == 'head' else 1), BI[b], w))
    ph = hi(p)
    add(ell(p, V(.18, 0, .600), V(.255, .225, .240)), 'chest', 1)
    add(ell(p, V(-.185, 0, .605), V(.260, .235, .245)), 'pelvis', 1)
    add(ell(p, V(0, 0, .60), V(.30, .205, .222)), 'chest', 1)
    add(cone(p, V(.29, 0, .70), V(.46, 0, .93), .165, .125), 'neck', 1)
    # 头：圆脑袋 + 短嘴 + 腮
    add(ell(ph, V(.525, 0, 1.075), V(.212, .200, .196)), 'head', 0)
    add(cone(ph, V(.63, 0, 1.005), V(.752, 0, .972), .124, .088), 'head', 0)
    add(ell(ph, V(.625, .075, .985), V(.105, .085, .092)), 'head', 0)
    add(ell(ph, V(.625, -.075, .985), V(.105, .085, .092)), 'head', 0)
    for q, r in ((V(.625, 0, 1.232), .060), (V(.555, .066, 1.250), .066), (V(.555, -.066, 1.250), .066), (V(.470, 0, 1.262), .070), (V(.42, .07, 1.215), .062), (V(.42, -.07, 1.215), .062)):
        add(ell(ph, q, V(r, r, r*.92)), 'head', 1)                          # 云朵刘海
    add(cone(p, V(-.42, 0, .69), V(-.50, 0, .775), .064, .074), 'tail', 1)
    for s, y in (('L', 1), ('R', -1)):
        j1, j2, j3 = JOINT['F%s1' % s], JOINT['F%s2' % s], JOINT['F%s3' % s]
        add(ell(p, j1+V(0, 0, -.015), V(.105, .082, .135)), 'F%s1' % s, 1)
        add(cone(p, j1, j2, .084, .052), 'F%s1' % s, 0)
        add(cone(p, j2, j3+V(0, 0, .03), .052, .044), 'F%s2' % s, 0)
        add(cone(p, j3+V(0, 0, .012), j3+V(.012, 0, -.028), .047, .057), 'F%s3' % s, 0)
        j1, j2, j3 = JOINT['H%s1' % s], JOINT['H%s2' % s], JOINT['H%s3' % s]
        add(ell(p, j1+V(.0, 0, -.005), V(.140, .092, .160)), 'H%s1' % s, 1)
        add(cone(p, j1, j2, .092, .054), 'H%s1' % s, 0)
        add(cone(p, j2, j3+V(0, 0, .03), .053, .044), 'H%s2' % s, 0)
        add(cone(p, j3+V(0, 0, .012), j3+V(.012, 0, -.028), .047, .057), 'H%s3' % s, 0)
    return P

def sdf(p):
    P = parts(p); d = P[0][0]
    for i, (q, b, w) in enumerate(P[1:], 1):
        k = .022 if (w and b == BI['head']) else .085 if b in (BI['pelvis'], BI['chest'], BI['neck'], BI['head']) else (.05 if BONES[b][-1] == '1' or b == BI['tail'] else .028)
        d = smin(d, q, k)
    return np.maximum(d, -(p[..., 2]-.0))     # 蹄底是平的

def build(h=.0085):
    lo, hi_ = V(-.70, -.32, -.03), V(1.02, .32, 1.44)
    n = np.ceil((hi_-lo)/h).astype(int)
    ax = [lo[i]+h*np.arange(n[i]) for i in range(3)]
    vol = np.empty(n, np.float32)
    Y, Z = np.meshgrid(ax[1], ax[2], indexing='ij')
    for i, x in enumerate(ax[0]):
        vol[i] = sdf(np.stack([np.full_like(Y, x), Y, Z], -1))
    v, f, _, _ = measure.marching_cubes(vol, 0., spacing=(h, h, h)); v = v+lo
    # 用距离场的梯度把点贴回表面，顺便得到干净的法线
    def grad(p, e=.004):
        g = np.stack([sdf(p+e*np.eye(3)[k])-sdf(p-e*np.eye(3)[k]) for k in range(3)], -1)/(2*e); return g
    for _ in range(2):
        g = grad(v); v = v - g*(sdf(v)/np.maximum((g*g).sum(-1), .2))[:, None]
    nrm = grad(v); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)+1e-9
    f = f[:, ::-1] if (np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])*nrm[f[:, 0]]).sum() < 0 else f
    return v, f, nrm

def smooth_attr(a, f, n, it):
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); j = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    from scipy.sparse import coo_matrix
    A = coo_matrix((np.ones(len(i)*2), (np.r_[i, j], np.r_[j, i])), shape=(n, n)).tocsr(); A.data[:] = 1
    deg = np.asarray(A.sum(1)).ravel()[:, None]
    for _ in range(it): a = .5*a+.5*(A@a)/deg
    return a

def attributes(v, f, nrm, spacing=.115, seed=7):
    P = parts(v); n = len(v)
    # 骨骼权重
    D = np.full((n, len(BONES)), 9.)
    wool_d, skin_d = np.full(n, 9.), np.full(n, 9.)
    for d, b, w in P:
        D[:, b] = np.minimum(D[:, b], d)
        if w: wool_d = np.minimum(wool_d, d)
        else: skin_d = np.minimum(skin_d, d)
    dm = D.min(1, keepdims=True)
    W = np.maximum(0, 1-(D-dm)/.085)**2; W /= W.sum(1, keepdims=True)
    W = smooth_attr(W, f, n, 14); W[W < .01] = 0; W /= W.sum(1, keepdims=True)
    wool = np.clip((skin_d-wool_d)/.03+.35, 0, 1)
    wool = smooth_attr(wool[:, None], f, n, 4)[:, 0]
    # 羊毛卷：在羊毛区均匀撒种子，每个种子一个螺旋（像石狮子头上的螺髻）
    rng = np.random.default_rng(seed)
    cand = np.where(wool > .5)[0]; rng.shuffle(cand)
    seeds, tree_pts = [], []
    grid = {}
    sp = spacing
    for i in cand:
        p = v[i]; c = tuple((p/sp).astype(int)); ok = True
        for a in range(-1, 2):
            for b in range(-1, 2):
                for e in range(-1, 2):
                    for q in grid.get((c[0]+a, c[1]+b, c[2]+e), ()):
                        if ((v[q]-p)**2).sum() < sp*sp: ok = False; break
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok: seeds.append(i); grid.setdefault(c, []).append(i)
    S = np.array(seeds)
    # 几轮 Lloyd，让卷子大小更匀
    cp = v[S].copy(); vw = v[wool > .3]
    for _ in range(6):
        _, idx = cKDTree(cp).query(vw)
        cp = np.stack([np.bincount(idx, vw[:, k], len(cp))/np.maximum(np.bincount(idx, minlength=len(cp)), 1) for k in range(3)], 1)
    _, S = cKDTree(v).query(cp)
    sv, sn = v[S], nrm[S]
    down = V(-.55, 0, -.75); t = down-(sn@down)[:, None]*sn; t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9
    b = np.cross(sn, t); sgn = np.where(rng.random(len(S)) < .5, -1., 1.); rot = rng.uniform(-.7, .7, len(S))
    d, idx = cKDTree(sv).query(v, k=2)
    i0 = idx[:, 0]; q = v-sv[i0]
    x = (q*t[i0]).sum(1); y = (q*b[i0]).sum(1)*sgn[i0]
    r = np.hypot(x, y); th = np.arctan2(y, x)+rot[i0]
    pitch = .030
    ph = r/pitch - th/(2*np.pi)
    edge = np.clip((d[:, 1]-d[:, 0])/2/.016, 0, 1)            # 卷和卷之间的沟
    dome = np.sqrt(np.clip(1-(r/(sp*.78))**2, 0, 1))
    ridge = .5+.5*np.cos(2*np.pi*ph)
    at = {'wool': wool, 'ridge': ridge, 'edge': edge*edge*(3-2*edge), 'dome': dome,
          'cellrnd': rng.random(len(S))[i0], 'cellr': np.clip(r/(sp*.7), 0, 1)}
    # 蹄子、鼻头、嘴线、鼻孔、腮红
    hoof = np.zeros(n)
    for s in 'LR':
        for l in 'FH':
            j = JOINT['%s%s3' % (l, s)]
            m = np.exp(-((v[:, 0]-j[0])**2+(v[:, 1]-j[1])**2)/.11**2); hoof = np.maximum(hoof, m*np.clip((.082-v[:, 2])/.012, 0, 1))
    at['hoof'] = np.clip(hoof*1.6, 0, 1)
    vh = hi(v); ay = np.abs(vh[:, 1])
    def curve(pts, w):
        pts = np.array(pts, float); best = np.full(n, 9.); u = np.c_[vh[:, 0], ay, vh[:, 2]]
        for a, b_ in zip(pts[:-1], pts[1:]):
            ab = b_-a; h = np.clip(((u-a)@ab)/(ab@ab), 0, 1); best = np.minimum(best, np.linalg.norm(u-a-h[:, None]*ab, axis=1))
        return np.clip(1.6-best/w, 0, 1)
    at['nose'] = np.clip(1.5-np.sqrt(((vh[:, 0]-.838)/.032)**2+(vh[:, 1]/.046)**2+((vh[:, 2]-1.000)/.024)**2)*.9, 0, 1)
    at['mouth'] = np.maximum(curve([(.842, 0, .985), (.838, 0, .945), (.822, .030, .925), (.785, .068, .922), (.745, .096, .938)], .0058),
                             curve([(.836, .021, 1.003), (.830, .029, 1.010)], .0060))
    at['blush'] = np.exp(-((vh[:, 0]-.665)**2+(ay-.150)**2+(vh[:, 2]-.975)**2)/.050**2)
    return at, W, dict(pos=sv, nrm=sn, tan=t, sgn=sgn, rot=rot, W=W[S], wool=wool[S])

# ---------- 附件：耳朵、角、眼睛、项圈、铃铛 ----------
def ear(side, nu=34, nv=15):
    y = 1 if side == 'L' else -1; d = EARDIR[side]/np.linalg.norm(EARDIR[side])
    face = V(.42, y*.88, -.10); face -= d*(face@d); face /= np.linalg.norm(face); fwd = np.cross(d, face)
    L = .315; vs, fs, u_, in_ = [], [], [], []
    for back in (0, 1):
        for i in range(nu):
            u = i/(nu-1); w = .080*(np.sin(np.pi*min(1, u**.66*.985+.012)))**.72+.004
            for j in range(nv):
                q = -1+2*j/(nv-1)
                c = EARBASE[side]+d*L*u - V(0, 0, 1)*.075*u*u + fwd*w*q
                cup = -.034*(1-q*q)*(1-.55*u)*min(1, u*5)
                th = .0085*(1-q**4)**.5*(1-u**6)
                c = c+face*(cup+(-th if back else th)); vs.append(c); u_.append(u); in_.append((1-q*q)**.7*(0 if back else 1)*min(1, u*6)*(1-u**4))
        o = back*nu*nv
        for i in range(nu-1):
            for j in range(nv-1):
                a, b, c, e = o+i*nv+j, o+(i+1)*nv+j, o+(i+1)*nv+j+1, o+i*nv+j+1
                fs.append((a, b, c, e) if not back else (e, c, b, a))
    n0 = nu*nv
    for i in range(nu-1):
        for j in (0, nv-1):
            a, b = i*nv+j, (i+1)*nv+j; fs.append((a, a+n0, b+n0, b) if j == 0 else (b, b+n0, a+n0, a))
    return hs(np.array(vs)), fs, np.array(u_), np.array(in_)

def horn(side, nseg=46, nr=16):
    y = 1 if side == 'L' else -1; fr = np.linspace(0, 1, nseg); L = .255; ds = L/(nseg-1)
    p = V(.515, y*.088, 1.225); pts = []
    for u in fr:
        al = np.radians(84+88*u**1.15); lean = .34*(1-u)+.16*u
        d = V(np.cos(al), y*lean, np.sin(al)); d /= np.linalg.norm(d); pts.append(p.copy()); p = p+d*ds
    pts = np.array(pts); tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    vs, fs, ring = [], [], []
    for i, u in enumerate(fr):
        r = (.041*(1-u)**.70+.004)*(1+.070*np.cos(u*2*np.pi*8))
        s = V(0, 1, 0)-tan[i]*tan[i][1]; s /= np.linalg.norm(s); b = np.cross(tan[i], s)
        for k in range(nr):
            a = 2*np.pi*k/nr; vs.append(pts[i]+r*(np.cos(a)*s+np.sin(a)*b)); ring.append(.5+.5*np.cos(u*2*np.pi*8))
    for i in range(nseg-1):
        for k in range(nr): a, b = i*nr+k, i*nr+(k+1) % nr; fs.append((a, b, b+nr, a+nr))
    fs.append(tuple((nseg-1)*nr+k for k in range(nr)))
    return hs(np.array(vs)), fs, np.array(ring)

def eyes():
    """在脑袋表面找眼窝：沿方位角射线走到表面"""
    out = {}
    c = hs(V(.545, 0, 1.045))
    for s, y in (('L', 1), ('R', -1)):
        az, el = np.radians(53), np.radians(6); d = V(np.cos(az)*np.cos(el), y*np.sin(az)*np.cos(el), np.sin(el))
        t = np.linspace(.08, .34, 400); q = c+t[:, None]*d; k = np.argmax(sdf(q) > 0); p = q[k]
        out[s] = (p-d*.034, d)
    return out

if __name__ == '__main__':
    out = sys.argv[1]; h = float(sys.argv[2]) if len(sys.argv) > 2 else .0085
    v, f, nrm = build(h); at, W, seeds = attributes(v, f, nrm)
    e = eyes()
    np.savez(out, v=v.astype('f4'), f=f.astype('i4'), n=nrm.astype('f4'), W=W.astype('f4'),
             **{'a_'+k: a.astype('f4') for k, a in at.items()}, **{'s_'+k: a.astype('f4') for k, a in seeds.items()},
             eyeL=np.r_[e['L'][0], e['L'][1]], eyeR=np.r_[e['R'][0], e['R'][1]])
    print('顶点', len(v), '面', len(f), '羊毛卷', len(seeds['pos']), '眼睛', e['R'][0].round(3))
