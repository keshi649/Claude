"""贴图：青花碗里外的画、纸、木纹、灯纱……用 cairo 画线，numpy 加浓淡。python tex.py 输出目录 [名字…]"""
import sys, os
import numpy as np, cairo, cv2
from scipy import ndimage as nd
from patterns import *

class Pad:
    """一张灰度画布：值 = 颜料浓度。坐标自定义（原点、每单位像素数），Y 向上"""
    def __init__(s, w, h, ox, oy, k, wrap=0):
        s.w, s.h, s.k, s.ox, s.oy = w, h, k, ox, oy; s.sf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); s.c = cairo.Context(s.sf); s.c.set_source_rgb(0, 0, 0); s.c.paint(); s.c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); s.c.set_line_join(cairo.LINE_JOIN_ROUND); s.c.set_line_cap(cairo.LINE_CAP_ROUND); s.wrap = wrap
    def path(s, g, dx=0.):
        for q in polys(g):
            for r in [q.exterior]+list(q.interiors):
                p = np.array(r.coords); X = s.ox+(p[:, 0]+dx)*s.k; Y = s.oy-p[:, 1]*s.k; s.c.move_to(X[0], Y[0])
                for a, b in zip(X[1:], Y[1:]): s.c.line_to(a, b)
                s.c.close_path()
    def fill(s, g, v):
        for dx in ((0, s.wrap, -s.wrap) if s.wrap else (0,)): s.path(g, dx); s.c.set_source_rgb(v, v, v); s.c.fill()
    def line(s, g, v, w):
        for dx in ((0, s.wrap, -s.wrap) if s.wrap else (0,)): s.path(g, dx); s.c.set_source_rgb(v, v, v); s.c.set_line_width(w*s.k); s.c.stroke()
    def wash(s, g, c, r, v0, v1):
        """分水：从 c 往外由深到浅"""
        for dx in ((0, s.wrap, -s.wrap) if s.wrap else (0,)):
            s.path(g, dx); X, Y = s.ox+(c[0]+dx)*s.k, s.oy-c[1]*s.k; gr = cairo.RadialGradient(X, Y, r*.1*s.k, X, Y, r*s.k); gr.add_color_stop_rgb(0, v0, v0, v0); gr.add_color_stop_rgb(1, v1, v1, v1); s.c.set_source(gr); s.c.fill()
    def arr(s): s.sf.flush(); return np.ndarray((s.h, s.w, 4), np.uint8, s.sf.get_data())[:, :, 0].astype('f4')/255
def heap(a, seed=0, wrap=False):
    """钴料的味道：线边微微晕开、浓淡不匀、浓处发黑点"""
    rng = np.random.default_rng(seed); m = 'wrap' if wrap else 'reflect'
    n = nd.gaussian_filter(rng.normal(size=a.shape).astype('f4'), 14, mode=m); n /= n.std(); f = nd.gaussian_filter(rng.normal(size=a.shape).astype('f4'), 2.2, mode=m); f /= f.std()
    b = nd.gaussian_filter(a, 1.0, mode=m); hal = nd.gaussian_filter(a, 5., mode=m); d = b*(1+.13*n+.07*f)+.10*hal; d += .16*np.clip(f-1.5, 0, 1)*(b > .6); return np.clip(d, 0, 1)
def save(d, name, a): cv2.imwrite(os.path.join(d, name+'.png'), (np.clip(a, 0, 1)*255).astype('u1'))

# ---------- 画法：勾线 + 分水 ----------
def paint_flower(P, x, y, s, rot=0., seed=0, inv=False, **k):
    L = peony(seed, **k); 
    for g, tg, z, a, l, w in sorted(L, key=lambda q: q[2]):
        q = place([(g, tg, z)], x, y, s, rot)[0][0]; P.wash(q, (x, y), s*(1.05-.16*z), .82, .10+.05*z); P.line(q, .97, .022*s)
        for t in (-.32, 0, .32):
            an = a+np.pi/2+rot+t*.42; r0, r1 = s*l*.42, s*l*(.80-.1*abs(t)); P.line(ribbon([(x+r0*np.cos(an), y+r0*np.sin(an)), (x+r1*np.cos(an), y+r1*np.sin(an))], .004*s), .70, .006*s)
    P.fill(Point(x, y).buffer(.085*s), .95)
def paint_leaf(P, x, y, L, rot, bend=.3, w=.26):
    g, c = leaf(L, L*w, bend); g = af.translate(af.rotate(g, rot, origin=(0, 0), use_radians=True), x, y); R = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]]); c = c@R.T+[x, y]
    P.wash(g, (x, y), L*1.05, .88, .42); P.line(g, .95, .022*L); P.line(ribbon(c[2:-3], .004*L), .06, .020*L)
def paint_fish(P, x, y, s, rot=0., bend=0., flip=False):
    f = fish(bend); T = lambda g: place([(g, '', 0)], x, y, s, rot, flip)[0][0]; c = np.array(T(Point(.05, .10)).coords[0]); t = np.array(T(Point(-.4, 0)).coords[0])
    for g in [f['tail']]+f['fins']: P.wash(T(g), t, s*.75, .85, .28); P.line(T(g), .96, .014*s)
    for g in f['rays']: P.fill(T(g), .85)
    P.wash(T(f['body']), c, s*.62, .80, .20); P.line(T(f['body']), .97, .016*s)
    for g in f['scales']: P.fill(T(g), .93)
    P.fill(T(f['gill']), .95); P.fill(T(f['eye'].buffer(.012)), 0); P.fill(T(f['eye']), 1.)
def paint_cloud(P, x, y, s, flip=False):
    g = place([(cloud(flip), '', 0)], x, y, s)[0][0]; P.wash(g, (x, y-.1*s), s*.9, .85, .30); P.line(g, .95, .014*s)
def ring_scroll(P, r, n, amp, fl, s0=0, thick=.014, leaf_s=1.):
    """绕圈的缠枝"""
    bend = lambda g: __import__('shapely').transform(g, lambda p: np.c_[(r+p[:, 1])*np.cos(p[:, 0]/n*TAU), (r+p[:, 1])*np.sin(p[:, 0]/n*TAU)]); k = n/(TAU*r)
    v, lv, fs = scroll(n, amp*k, 1., flower=fl, thick=thick*k)
    un = lambda g: __import__('shapely').transform(g, lambda p: np.c_[p[:, 0], p[:, 1]/k]); P.fill(bend(un(v)), .90)
    for i, (x, y, q, sg) in enumerate(fs): a = x/n*TAU; paint_flower(P, (r+y/k)*np.cos(a), (r+y/k)*np.sin(a), q/k, seed=s0+i, layers=((7, 1., .42, 3), (6, .66, .32, 3), (4, .36, .22, 2)))
    for g in lv: g = bend(un(g)); P.fill(g, .78); P.line(g, .95, .004)
def border_ring(P, items, n, r0, h, v=.88):
    for g in items: P.fill(__import__('shapely').transform(g, lambda p: np.c_[(r0+p[:, 1]*h)*np.cos(p[:, 0]/n*TAU), (r0+p[:, 1]*h)*np.sin(p[:, 0]/n*TAU)]), v)
def circ(P, r, w, v=.92): P.fill(Point(0, 0).buffer(r+w/2, 128).difference(Point(0, 0).buffer(r-w/2, 128)), v)

def bowl_in(kind, n=2048):
    P = Pad(n, n, n/2, n/2, n/2*.985)
    if kind == 'fish':
        for r in np.linspace(.40, .10, 4):           # 水波
            for a in np.linspace(0, TAU, 9)[:-1]: P.line(LineString([(r*np.cos(a+t)*(1+.03*np.sin(9*t)), r*np.sin(a+t)*(1+.03*np.sin(9*t))) for t in np.linspace(0, .5, 24)]).buffer(.001), .35, .005)
        paint_fish(P, .02, .19, .50, .15, .35); paint_fish(P, -.02, -.19, .50, np.pi+.15, .35)
        for a in np.linspace(.4, TAU+.4, 7)[:-1]: paint_leaf(P, .44*np.cos(a), .44*np.sin(a), .13, a+2.2, .5, .16); paint_leaf(P, .44*np.cos(a+.08), .44*np.sin(a+.08), .10, a+1.4, -.4, .16)
        circ(P, .53, .012); circ(P, .56, .006); ring_scroll(P, .715, 6, .085, .50, 3); circ(P, .87, .006); border_ring(P, meander(44), 44, .895, .055); circ(P, .975, .018)
    elif kind == 'peony':
        for a in np.linspace(0, TAU, 9)[:-1]: paint_leaf(P, .22*np.cos(a), .22*np.sin(a), .24, a-np.pi/2, .35 if int(a*10) % 2 else -.35, .30)
        paint_flower(P, 0, 0, .34, seed=4); circ(P, .53, .012); circ(P, .56, .006); border_ring(P, lotus_band(28), 28, .60, .22); circ(P, .59, .008); circ(P, .86, .006); border_ring(P, meander(44), 44, .895, .055); circ(P, .975, .018)
    elif kind == 'cloud':
        for a, s in zip(np.linspace(0, TAU, 6)[:-1]+.3, (.27, .23, .27, .24, .25)): paint_cloud(P, .29*np.cos(a), .29*np.sin(a), s, a > 3)
        circ(P, .53, .012); circ(P, .56, .006); ring_scroll(P, .74, 8, .075, .52, 11); circ(P, .90, .006); circ(P, .975, .030)
    elif kind == 'ice':                               # 冰梅：蓝地白梅
        P.c.set_source_rgb(.80, .80, .80); P.c.paint(); rng = np.random.default_rng(4); pts = rng.uniform(-1, 1, (150, 2))
        from scipy.spatial import Voronoi
        V = Voronoi(pts)
        for a, b in V.ridge_vertices:
            if a >= 0 and b >= 0: P.line(LineString([V.vertices[a], V.vertices[b]]).buffer(.0005), 1., .009)
        for i in range(24):
            a, r = rng.uniform(0, TAU), .93*np.sqrt((i+.5)/24); a = i*2.39996; s = rng.uniform(.15, .22)
            for g, tg, z in place(plum(i), r*np.cos(a), r*np.sin(a), s, rng.uniform(0, 6)):
                if tg == '瓣': P.fill(g, .0); P.line(g, .55, .006)
                else: P.fill(g, .75)
        circ(P, .975, .03, 1.)
    return heap(P.arr(), 1)
def bowl_out(kind, w=4608, h=512):
    """碗外壁：横向一圈（宽 9、高 1 的坐标），上下有边饰"""
    P = Pad(w, h, 0, h, h, wrap=9.); P.fill(box(-1, .93, 10, .955), .9); P.fill(box(-1, .10, 10, .125), .9); P.fill(box(-1, .06, 10, .072), .9)
    if kind in ('fish', 'cloud'):
        for j in range(3, -1, -1):
            for i in range(19):
                c = (i*.5+(.25 if j % 2 else 0), .125+.10*j); 
                for r in np.linspace(.25, .05, 5): q = Point(*c).buffer(r, 40).intersection(box(-2, .125, 12, 2)); P.fill(q, 0); P.wash(q, (c[0], c[1]+.05), .25, .55, .18); P.line(q, .92, .012)
        for i in range(6): (paint_fish(P, .75+1.5*i, .70, .36, .1*(-1)**i, .2) if kind == 'fish' else paint_cloud(P, .75+1.5*i, .70, .34, i % 2))
    elif kind == 'peony':
        v, lv, fs = scroll(9, .24, 1., flower=.52, thick=.026); T = lambda g: af.translate(g, 0, .52); P.fill(T(v), .9)
        for i, (x, y, q, sg) in enumerate(fs): paint_flower(P, x, y+.52, q, seed=i+30, layers=((7, 1., .42, 3), (6, .68, .33, 3), (4, .38, .23, 2)))
        for g in lv: P.fill(T(g), .75); P.line(T(g), .95, .008)
    else:
        P.fill(box(-1, .125, 10, .93), .80); rng = np.random.default_rng(8)
        for i in range(60): a = (rng.uniform(0, 9), rng.uniform(.13, .93)); th = rng.uniform(0, 3.14); P.line(LineString([a, (a[0]+.4*np.cos(th), np.clip(a[1]+.4*np.sin(th), .13, .92))]).buffer(.001), 1., .014)
        for i in range(27):
            for g, tg, z in place(plum(i), 9*(i+.5)/27, .53+.24*np.sin(i*2.4), rng.uniform(.17, .25), rng.uniform(0, 6)):
                g = g.intersection(box(-2, .13, 12, .925)); P.fill(g, .0 if tg == '瓣' else .75)
                if tg == '瓣': P.line(g, .5, .008)
    return heap(P.arr(), 2, True)

if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True); want = sys.argv[2:]
    for k in ('fish', 'peony', 'cloud', 'ice'):
        if not want or 'bowl' in want: save(d, 'in_'+k, bowl_in(k)); save(d, 'out_'+k, bowl_out(k))
