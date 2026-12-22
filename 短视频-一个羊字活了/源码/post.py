"""后期：逐帧图 → 辉光、调色、卡点推近、片尾转场、颗粒、朱印水印 → 1920×1080 成片
python post.py 帧目录 工作目录 出片.mp4 [mix.wav] [步长=1] [宽=1920]
python post.py 帧目录 工作目录 图.png --still 秒       只出一张静帧（封面、检查用）"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from multiprocessing import Pool
import tl
from gait import ease
cv2.setNumThreads(1); FPS = tl.FPS; NF = int(tl.DUR*FPS)
END0, END1 = 24.42, 24.96                              # 满河的灯化成纸上的墨：这段时间里两个镜头叠着
Zs = ['ink', 'type', 'bowl', 'silk', 'lac', 'cut', 'lamp', 'end']
#            辉光强 阈值  对比  饱和  冷暖(+暖) 暗角
LOOK = dict(ink=(.10, .93, 1.05, 1.12, .034, .16), type=(.16, .80, 1.08, 1.08, .020, .24), bowl=(.14, .86, 1.07, 1.10, -.006, .20), silk=(.16, .82, 1.06, 1.12, .014, .18), lac=(.26, .62, 1.10, 1.14, .0, .26), cut=(.14, .86, 1.07, 1.12, .012, .20), lamp=(.42, .55, 1.08, 1.12, .0, .26), end=(.10, .93, 1.05, 1.12, .034, .16))
HITS = [(.5, .9), (3.5, .5), (4., .8), (8.5, .7), (12., .5), (12.5, .5), (16., .4), (16.5, .5), (18., .7), (18.5, .5), (tl.BREAK, 1.2), (22., 1.4), (24., .4), (25., .8)]      # 卡点：轻轻推近一下、边上带点色散
def wts(t):
    w = {z: float(ease(t, tl.Z[z][0]-.2, tl.Z[z][0]+.2) if i else 1.) for i, z in enumerate(Zs)}; o = {}
    for i, z in enumerate(Zs): o[z] = w[z]*(1-(w[Zs[i+1]] if i+1 < len(Zs) else 0))
    o['lamp'] *= 1-float(ease(t, END0, END1)); o['end'] = float(ease(t, END0, END1)) if t > END0 else 0.; s = sum(o.values()); return {k: v/s for k, v in o.items()}
def look(t): w = wts(t); return sum(w[z]*np.array(LOOK[z]) for z in Zs)
lum = lambda a: a[..., 0]*.0722+a[..., 1]*.7152+a[..., 2]*.2126       # BGR
def bloom(a, k, th):
    """几级缩小模糊叠起来的辉光；亮处往暖里偏一点"""
    l = a**2.2; m = np.clip((l.max(-1, keepdims=True)-th**2.2)/(1-th**2.2+.05), 0, 1); b = l*m; h, w = a.shape[:2]; out = np.zeros_like(b)
    for s, g in ((2, .50), (4, .42), (8, .34), (16, .26), (32, .18)):
        q = cv2.GaussianBlur(cv2.resize(b, (max(w//s, 8), max(h//s, 8)), interpolation=cv2.INTER_AREA), (0, 0), 2.2); out += g*cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC)
    return (1-(1-np.clip(l, 0, 1))*(1-np.clip(out*k*np.array([.86, .96, 1.10], 'f4'), 0, 1)))**(1/2.2)
def textmask(text, font, size):
    """一行小字的蒙版：放大四倍描轮廓再缩回来，边缘干净"""
    from fontTools.ttLib import TTFont
    from glyph import _Pen
    f = TTFont(font); cm, gs = f.getBestCmap(), f.getGlyphSet(); k = size*4/f['head'].unitsPerEm; x = 8.; G = []
    for ch in text: pen = _Pen(gs, 6); q = gs[cm[ord(ch)]]; q.draw(pen); G.append([np.round(np.c_[x+np.array(c)[:, 0]*k, size*4.4-np.array(c)[:, 1]*k]*16).astype('i4') for c in pen.c if len(c) > 2]); x += q.width*k
    m = np.zeros((int(size*5.6), int(x)+8), 'u1')
    for g in G: cv2.fillPoly(m, g, 255, cv2.LINE_AA, 4) if g else None
    return cv2.resize(m, (m.shape[1]//4, m.shape[0]//4), interpolation=cv2.INTER_AREA).astype('f4')/255
class Post:
    def __init__(s, frames, work, w=1920):
        s.d, s.w, s.h = frames, w, w*9//16; yy, xx = np.mgrid[0:s.h, 0:s.w].astype('f4'); s.r2 = ((xx/s.w-.5)**2*1.25+(yy/s.h-.5)**2*1.0)*4; s.xy = (xx, yy)
        sl = cv2.imread(work+'/tex/ink_seal.png', 0).astype('f4')/255; ys, xs = np.where(sl > .3); sl = sl[ys.min()-3:ys.max()+4, xs.min()-3:xs.max()+4]; hh = int(116*s.h/1080); s.seal = np.clip(cv2.resize(sl, (int(sl.shape[1]*hh/sl.shape[0]), hh), interpolation=cv2.INTER_AREA)*1.1, 0, 1)
        k = s.w/1920; s.sx, s.sy = int(1824*k)-s.seal.shape[1], int(56*k); s.cred = textmask('画面、音乐、音效：Claude 用代码生成', work+'/fonts/noto-serif-sc-700.ttf', 30*k); s.cx, s.cy = int(98*k), int(968*k)
    def load(s, pre, f):
        for g in range(f, max(f-3, -1), -1):
            a = cv2.imread('%s/%s%04d.png' % (s.d, pre, g))
            if a is not None: return a.astype('f4')/255
        return None
    def raw(s, f):
        t = f/FPS; a = s.load('f', f) if t < END1 else None
        if t <= END0: return a
        b = s.load('e', f)
        if a is None or b is None: return b if b is not None else a
        # 从字的笔画往外铺开：灯先变成墨，纸再漫到四边；交界处有一圈烧着似的亮边
        h, w = b.shape[:2]; ink = (lum(cv2.GaussianBlur(b, (0, 0), 1.2)) < .36).astype('u1'); ink[:int(h*.10)] = 0; ink[:, :int(w*.25)] = 0; ink[:, int(w*.80):] = 0; ink[:int(h*.26), int(w*.72):] = 0; ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((2, 2), 'u1'))
        D = cv2.distanceTransform(1-ink, cv2.DIST_L2, 5)/w; n = np.random.default_rng(5); q = sum(cv2.resize(n.normal(size=(9*2**i, 16*2**i)).astype('f4'), (w, h), interpolation=cv2.INTER_CUBIC)*.5**i for i in range(3)); D = np.clip(D+.020*q, 0, None)
        u = (t-END0)/(END1-END0); r = -.03+.62*u**1.6; m = np.clip((r-D)/.045, 0, 1)[..., None]; m = m*m*(3-2*m); k = min(1, u*8)*(1-u)**.7; d = (D-r)[..., None]; e = np.exp(-np.abs(d)/.045)*np.array([.05, .24, .62], 'f4')*.55*k+np.exp(-(d/.010)**2)*np.array([.52, .86, 1.0], 'f4')*.95*k; q = a*(1-m)+b*m; return np.clip(1-(1-q)*(1-np.clip(e, 0, 1)), 0, 1)
    def frame(s, f):
        t = f/FPS; a = s.raw(f)
        if a is None: return np.zeros((s.h, s.w, 3), 'u1')
        k, th, con, sat, warm, vig = look(t); a = bloom(a, k, th)
        a = cv2.resize(a, (s.w, s.h), interpolation=cv2.INTER_LANCZOS4) if a.shape[1] != s.w else a
        z = sum(g*.016*np.exp(-9*(t-q)) for q, g in HITS if 0 <= t-q < .8); ca = sum(g*np.exp(-11*(t-q)) for q, g in HITS if 0 <= t-q < .6)
        if z > 2e-4 or ca > .02:
            ch = []
            for c, dz in ((0, -.0016), (1, 0.), (2, .0016)): q = 1/(1+z+dz*ca*1.6); M = np.array([[q, 0, s.w/2*(1-q)], [0, q, s.h/2*(1-q)]], 'f4'); ch.append(cv2.warpAffine(a[..., c], M, (s.w, s.h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT))
            a = np.dstack(ch)
        g = cv2.GaussianBlur(a, (0, 0), 1.1*s.w/1920); a = a+(a-g)*.55; a = a+(a-cv2.GaussianBlur(a, (0, 0), 14*s.w/1920))*.10       # 放大以后找回一点锐度和层次
        a = np.clip(a, 0, 1); a = a+(con-1)*1.6*(a-.5)*4*a*(1-a)*.9; L = lum(a)[..., None]; a = L+(a-L)*sat; a = a*(1+warm*np.array([-1.6, 0., 1.2], 'f4')*(1-.4*L)); a = a*(1-vig*np.clip(s.r2-.18, 0, 1)[..., None]**1.15)
        r = np.random.default_rng(f); n = cv2.resize(r.normal(size=(s.h//2, s.w//2)).astype('f4'), (s.w, s.h), interpolation=cv2.INTER_NEAREST)[..., None]; a = a+n*.0075*(1-abs(2*np.clip(L, 0, 1)-1)*.6)
        # 水印：一方小朱印
        y, x = s.sy, s.sx; h, w = s.seal.shape; q = (s.seal*.88)[..., None]*float(1-ease(t, 25.0, 25.3)*.0); reg = a[y:y+h, x:x+w]; hal = cv2.GaussianBlur(np.pad(s.seal, 8), (0, 0), 3.)[8:-8, 8:-8, None]*.45; reg = reg*(1-hal)+hal*np.array([.80, .90, .95]); a[y:y+h, x:x+w] = reg*(1-q)+q*np.array([.075, .085, .74])
        # 片尾左下角一行小字：写明是代码生成的
        q = float(ease(t, 24.98, 25.16))
        if q > 0: y, x = s.cy, s.cx; h, w = s.cred.shape; m = (s.cred*.80*q)[..., None]; a[y:y+h, x:x+w] = a[y:y+h, x:x+w]*(1-m)+m*np.array([.15, .17, .20])
        return (np.clip(a, 0, 1)*255+.5).astype('u1')
P = None
def _init(d, w, W): global P; P = Post(d, w, W)
def _go(f): return P.frame(f).tobytes()
if __name__ == '__main__':
    d, work, out = sys.argv[1:4]
    if '--still' in sys.argv: t = float(sys.argv[sys.argv.index('--still')+1]); cv2.imwrite(out, Post(d, work).frame(int(round(t*FPS)))); sys.exit()
    wav = sys.argv[4] if len(sys.argv) > 4 else None; step = int(sys.argv[5]) if len(sys.argv) > 5 else 1; w = int(sys.argv[6]) if len(sys.argv) > 6 else 1920; crf = os.environ.get('CRF', '19')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{w*9//16}', '-r', str(FPS/step), '-i', '-']+(['-i', wav] if wav else [])+['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow' if w > 1000 else 'veryfast', '-crf', crf, '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']+(['-c:a', 'aac', '-b:a', '256k', '-shortest'] if wav else [])+['-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(int(os.environ.get('JOBS', 3)), _init, (d, work, w)) as pool:
        for b in pool.imap(_go, range(0, NF, step), 4): p.stdin.write(b)
    p.stdin.close(); p.wait(); print('成片', out, round(os.path.getsize(out)/1e6, 1), 'MB')
