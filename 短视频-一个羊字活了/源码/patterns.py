"""纹样库：全部用代码画的矢量图形（shapely 多边形）。
青花（带浓淡的蓝）、螺钿（一片片贝壳）、剪纸（镂空红纸）、刺绣（丝线铺面）都从这里取。
约定：每个纹样返回 [(多边形, 标签, 层号)]，中心在原点，大小约 1。"""
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity as af

TAU = 2*np.pi
def poly(p):
    q = Polygon(p); return q if q.is_valid else q.buffer(0)
def polys(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    return [q for q in getattr(g, 'geoms', []) if q.geom_type == 'Polygon' and q.area > 1e-6]
def place(items, x=0, y=0, s=1., rot=0., flip=False, dz=0):
    out = []
    for g, tag, z in items:
        if flip: g = af.scale(g, -1, 1, origin=(0, 0))
        g = af.scale(g, s, s, origin=(0, 0)); g = af.rotate(g, rot, origin=(0, 0), use_radians=True); out.append((af.translate(g, x, y), tag, z+dz))
    return out
def ribbon(pts, w):
    """沿曲线的变宽带子（笔触、藤蔓）"""
    p = np.array(pts, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9; n = np.c_[-t[:, 1], t[:, 0]]; w = np.broadcast_to(w, len(p))[:, None]/2
    qs = []
    for i in range(len(p)-1):
        q = Polygon([p[i]+n[i]*w[i], p[i+1]+n[i+1]*w[i+1], p[i+1]-n[i+1]*w[i+1], p[i]-n[i]*w[i]]); qs.append(q if q.is_valid else q.buffer(0))
    for i in (0, -1): qs.append(Point(p[i]).buffer(max(w[i][0], 1e-4), 12))
    return unary_union(qs).buffer(1e-4)
def spiral(cx, cy, r0, r1, a0, turns, n=90, d=1):
    u = np.linspace(0, 1, n); r = r0+(r1-r0)*u**1.15; a = a0+d*turns*TAU*u; return np.c_[cx+r*np.cos(a), cy+r*np.sin(a)]

def closed(pts, k=14):
    """闭合的圆滑曲线（Catmull-Rom）：给几个控制点就能画出顺滑的形状"""
    p = np.array(pts, float); n = len(p); out = []; u = np.linspace(0, 1, k, endpoint=False)[:, None]
    for i in range(n):
        a, b, c, d = p[i-1], p[i], p[(i+1) % n], p[(i+2) % n]; out.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(-a+3*b-3*c+d)*u**3))
    return poly(np.concatenate(out))
def openc(pts, k=14):
    p = np.array(pts, float); p = np.r_[[2*p[0]-p[1]], p, [2*p[-1]-p[-2]]]; out = []; u = np.linspace(0, 1, k, endpoint=False)[:, None]
    for i in range(1, len(p)-2):
        a, b, c, d = p[i-1:i+3]; out.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(-a+3*b-3*c+d)*u**3))
    return np.r_[np.concatenate(out), [p[-2]]]

# ---------- 花瓣、花 ----------
def petal(L, W, lobes=3, depth=.10, tip=0., n=64, wav=0., seed=0):
    """一片花瓣：根在原点、朝 +Y 长 L、最宽处半宽 W、边上有几个圆齿"""
    rng = np.random.default_rng(seed); q = np.linspace(-1, 1, n); a = q*np.pi*.5
    x = W*np.sin(a)*(1+.05*np.cos(3*a)); y0 = L*(.50+.50*np.cos(a)**.62)
    lob = np.abs(np.sin((q+1)/2*np.pi*lobes))**.55; y = y0-L*depth*(1-lob)*np.cos(a)**.4+tip*L*np.exp(-(q/.16)**2); x = x*(1+wav*rng.normal(0, .02, n))
    u = np.linspace(0, 1, 22)[1:-1]; xr, yr = x[-1], y[-1]
    s = lambda u: (xr*(1-u)**.55*(1+.10*np.sin(np.pi*u)), yr*(1-u))
    R = np.array([s(k) for k in u]); Lx = np.c_[-R[::-1, 0], R[::-1, 1]]
    return poly(np.r_[np.c_[x, y], R, [[0, 0]], Lx])
def slits(L, W, n=3, a=.28, b=.80, w=.045, fan=.55):
    """花瓣上的镂空：几道水滴形的细缝，从根往边散开"""
    out = []
    for i in range(n):
        q = 0 if n == 1 else -1+2*i/(n-1); u = np.linspace(0, 1, 18); y = L*(a+(b-.10*abs(q)-a)*u); x = W*fan*q*(.35+.65*u)
        out.append(ribbon(np.c_[x, y], L*w*np.sin(np.pi*np.clip(u*.92+.04, 0, 1))**.8*(.5+.9*u)+1e-4))
    return out
def peony(seed=0, layers=((6, 1.0, .46, 4), (6, .74, .36, 4), (5, .50, .27, 3), (4, .29, .17, 2)), slit=3, tag='瓣'):
    """牡丹（俯视）：几层花瓣，越往里越小；返回每片花瓣和它的层号、方向"""
    rng = np.random.default_rng(seed); out = []; a0 = rng.uniform(0, TAU)
    for k, (n, L, W, lb) in enumerate(layers):
        for i in range(n):
            a = a0+TAU*i/n+rng.normal(0, .06)+k*.55; L_ = L*rng.uniform(.94, 1.05); W_ = W*rng.uniform(.94, 1.08)
            p = petal(L_, W_, lb, .085, seed=seed*97+i+k*13); out.append((af.rotate(p, a, origin=(0, 0), use_radians=True), tag, k, a, L_, W_))
    return out
def flower_cut(seed=0, gap=.022, slit=3, **k):
    """剪纸牡丹：层与层之间留缝，花瓣上有月牙缝；整朵连成一张纸"""
    P = peony(seed, **k); lay = {}
    for p, tg, z, a, L, W in P: lay.setdefault(z, []).append((p, a, L, W))
    keep = []; above = Polygon()
    for z in sorted(lay, reverse=True):
        got = []
        for i, (p, a, L, W) in enumerate(lay[z]):
            q = p
            for (o, *_r) in lay[z][:i]: q = q.difference(o.buffer(gap*.75))
            q = q.difference(above.buffer(gap)) if not above.is_empty else q
            for s in slits(L, W, max(1, slit-(z > 1)), .52 if z == 0 else .45, .86, .050): q = q.difference(af.rotate(s, a, origin=(0, 0), use_radians=True))
            got.append(q)
        keep += got; above = unary_union([above]+[p for p, *_ in lay[z]])
    g = unary_union(keep); c = Point(0, 0).buffer(.085)
    # 缝不能把纸剪断：用细纸桥把各层连起来
    br = [ribbon([(0, 0), (.93*np.cos(t), .93*np.sin(t))], .020) for t in np.linspace(0, TAU, 9)[:-1]+.2]
    g = unary_union([g, c]+[b.intersection(above) for b in br]); return g.buffer(.004).buffer(-.004)
def leaf(L=1., W=.24, bend=.25, n=40, serr=0):
    """叶子：带弯，可以有锯齿"""
    u = np.linspace(0, 1, n); w = W*np.sin(np.pi*u**.78)**.9*(1-.12*u); c = np.c_[bend*L*np.sin(np.pi*u*.5)**2*.5, L*u]
    if serr: w = w*(1+.16*np.abs(np.sin(u*np.pi*serr)))
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn = np.c_[-t[:, 1], t[:, 0]]; return poly(np.r_[c+nn*w[:, None], (c-nn*w[:, None])[::-1]]), c
def leaf_cut(L=1., W=.24, bend=.25, veins=5, serr=7):
    g, c = leaf(L, W, bend, serr=serr); m = ribbon(c[4:-6], np.linspace(.030, .012, len(c)-10)*L); g = g.difference(m)
    n = len(c)
    for i in range(veins):
        k = int(n*(.20+.58*i/veins)); t = c[min(k+1, n-1)]-c[k]; t /= np.linalg.norm(t); w = W*np.sin(np.pi*(k/n)**.78)
        for sd in (-1, 1):
            d = t*.75+sd*np.array([-t[1], t[0]])*.8; d /= np.linalg.norm(d); u = np.linspace(.18, .86, 9)[:, None]; g = g.difference(ribbon(c[k]+d*w*u*1.15, L*.018*np.sin(np.pi*np.linspace(.1, .95, 9))+1e-4))
    return g
def peony_leaf(s=1.):
    """牡丹叶：三裂"""
    return unary_union([af.translate(af.rotate(leaf_cut(1., .20, b, 4, 5), r, origin=(0, 0)), 0, 0) for r, b in ((0, .0), (38, -.2), (-38, .2))]).buffer(.002) if s == 1. else af.scale(peony_leaf(), s, s, origin=(0, 0))
def cloud(flip=False):
    """祥云：几个卷头连着一条飘带"""
    parts = []
    for x, y, r, d, a in ((-.30, .06, .20, 1, 2.6), (.02, .17, .25, -1, .4), (.34, .04, .18, -1, .3)):
        parts.append(Point(x, y).buffer(r, 40))
    base = ribbon(np.c_[np.linspace(-.62, 1.05, 60), -.10-.06*np.sin(np.linspace(0, 5.2, 60))], .15*np.sin(np.pi*np.linspace(.12, .985, 60))**.6)
    g = unary_union(parts+[base, box(-.35, -.14, .40, .06)]).buffer(.03).buffer(-.03)
    for x, y, r, d, a in ((-.30, .06, .20, 1, 2.6), (.02, .17, .25, -1, .4), (.34, .04, .18, -1, .3)):
        sp = spiral(x, y, r*.10, r*.74, a, 1.55, d=d); g = g.difference(ribbon(sp, np.linspace(r*.10, r*.17, len(sp))))
    g = g.difference(ribbon(np.c_[np.linspace(-.42, .72, 40), -.105-.055*np.sin(np.linspace(.6, 4.2, 40))], .030*np.sin(np.pi*np.linspace(.05, .95, 40))))
    return af.scale(g, -1, 1, origin=(0, 0)) if flip else g
def plum(seed=0):
    rng = np.random.default_rng(seed); out = []; a0 = rng.uniform(0, TAU)
    for i in range(5):
        a = a0+TAU*i/5; p = poly(np.array([(.27*np.cos(t)*(1+.05*np.cos(2*t)), .30*np.sin(t)+.36) for t in np.linspace(0, TAU, 40)])); out.append((af.rotate(p, a, origin=(0, 0), use_radians=True).difference(Point(0, 0).buffer(.12)), '瓣', i))
    out.append((Point(0, 0).buffer(.085), '蕊', 9))
    for i in range(10):
        a = a0+TAU*(i+.5)/10; r = .25 if i % 2 else .19; out.append((ribbon([(.10*np.cos(a), .10*np.sin(a)), (r*np.cos(a), r*np.sin(a))], .014), '蕊', 9)); out.append((Point(r*np.cos(a), r*np.sin(a)).buffer(.024), '蕊', 10))
    return out
def butterfly():
    """蝴蝶（展翅俯视），左右对称"""
    up = closed([(.02, .02), (.07, .20), (.22, .42), (.44, .60), (.66, .63), (.74, .50), (.66, .30), (.46, .13), (.22, .03)]); lo = closed([(.02, -.01), (.20, .01), (.40, -.06), (.52, -.22), (.46, -.40), (.36, -.46), (.34, -.62), (.27, -.70), (.23, -.52), (.14, -.34), (.05, -.16)])
    hu = [Point(.52, .42).buffer(.080), ribbon(openc([(.12, .16), (.24, .30), (.38, .38)]), .030), ribbon(openc([(.14, .09), (.30, .17), (.50, .23)]), .026), ribbon(openc([(.30, .46), (.46, .56), (.62, .57)]), .022)]; hl = [Point(.36, -.22).buffer(.065), ribbon(openc([(.09, -.08), (.16, -.20), (.24, -.36)]), .026)]
    R = [(up.difference(unary_union(hu)), '翅', 0), (lo.difference(unary_union(hl)), '翅', 1), (Point(.52, .42).buffer(.044), '斑', 2), (Point(.36, -.22).buffer(.034), '斑', 2)]; out = R+[(af.scale(g, -1, 1, origin=(0, 0)), t, z) for g, t, z in R]
    out += [(ribbon(np.c_[np.zeros(24), np.linspace(-.36, .17, 24)], .075*np.sin(np.pi*np.linspace(.08, .95, 24))), '身', 3)]
    for sg in (1, -1): c = openc([(0, .16), (sg*.05, .30), (sg*.15, .42), (sg*.21, .43)]); out.append((ribbon(c, .013), '身', 3)); out.append((Point(sg*.21, .43).buffer(.016), '身', 3))
    return out
def fish(bend=.0):
    """鲤鱼（侧视，头朝 +X）：身子、尾、鳍、眼、鳃、一排排鳞"""
    ctrl_u = [(.53, .015), (.44, .105), (.26, .175), (.04, .190), (-.20, .125), (-.42, .050)]; ctrl_d = [(-.42, -.045), (-.20, -.110), (.04, -.165), (.26, -.160), (.44, -.090)]
    b = closed(ctrl_u+ctrl_d); tail = closed([(-.36, .035), (-.52, .10), (-.68, .25), (-.90, .33), (-.84, .15), (-.72, .0), (-.84, -.15), (-.90, -.33), (-.68, -.25), (-.52, -.10), (-.36, -.035)])
    dor = closed([(.20, .165), (.10, .30), (-.06, .345), (-.13, .27), (-.24, .245), (-.26, .115), (0, .16)]); pec = closed([(.22, -.13), (.17, -.27), (.05, -.36), (.0, -.30), (.06, -.18), (.12, -.13)]); an = closed([(-.18, -.10), (-.24, -.22), (-.34, -.26), (-.34, -.16), (-.32, -.07)])
    scales = []
    for i in range(11):
        for j in range(-4, 5):
            x = .20-.055*i; y = .052*j+(.026 if i % 2 else 0); a = np.linspace(np.pi*.5, np.pi*1.5, 12); l = LineString(np.c_[x+.034*np.cos(a), y+.030*np.sin(a)]).buffer(.0045)
            if b.buffer(-.018).contains(l): scales.append(l)
    B = lambda g: g if not bend else __import__('shapely').transform(g, lambda P: np.c_[P[:, 0], P[:, 1]+bend*(P[:, 0]-.1)**2*np.sign(.1-P[:, 0])])
    return dict(body=B(b), tail=B(tail), fins=[B(q) for q in (dor, pec, an)], eye=B(Point(.395, .050).buffer(.027)), gill=B(ribbon([(.25+.06*np.cos(t), .005+.135*np.sin(t)) for t in np.linspace(-1.15, 1.15, 20)], .014)), scales=[B(q) for q in scales],
                rays=[B(ribbon(np.linspace((-.44, .012*k), (-.80, .070*k), 10), .008)) for k in (-3, -2, -1, 1, 2, 3)])

# ---------- 缠枝：一条主藤，两边长卷须、叶子和花 ----------
def scroll(n=4, amp=.30, pitch=1.0, seed=0, flower=.40, thick=.030, leaves=True):
    """横向缠枝纹，周期 pitch；返回 (藤, 叶, 花位置)"""
    u = np.linspace(0, n*pitch, n*60+1); main = np.c_[u, amp*np.sin(np.pi*u/pitch)]; vines = [ribbon(main, thick)]; lv = []; fl = []
    for i in range(n):
        sg = 1 if i % 2 == 0 else -1; cx, cy = (i+.5)*pitch, -sg*amp*.10; fl.append((cx, cy-sg*amp*.05, flower*pitch*.5, sg))
        for dx, tr, r in ((-.42, .95, .15), (.42, .95, .15)):
            a0 = np.pi/2*sg*-1; sp = spiral((i+.5+dx*1.02)*pitch, sg*amp*1.18, .015*pitch, r*pitch, a0+(np.pi if dx > 0 else 0), tr, d=-sg*np.sign(dx)); vines.append(ribbon(sp, np.linspace(thick*1.5, thick*.65, len(sp))))
        if leaves:
            for q in (.10, .32, .68, .90):
                x = (i+q)*pitch; y = amp*np.sin(np.pi*x/pitch); t = np.arctan2(np.cos(np.pi*x/pitch)*np.pi*amp/pitch, 1); sd = sg if q in (.32, .68) else -sg
                g, _ = leaf(.20*pitch, .055*pitch, .3*sd); lv.append(af.translate(af.rotate(g, t-np.pi/2+sd*.95, origin=(0, 0), use_radians=True), x, y))
    return unary_union(vines), lv, fl
def meander(n, h=1.):
    """回纹：n 个单元，单元宽 1、高 h"""
    k = [(0, 0), (.86, 0), (.86, .86), (.18, .86), (.18, .30), (.56, .30), (.56, .56), (.36, .56)]; out = []
    for i in range(n): out.append(LineString([(x+i, y*h) for x, y in k]).buffer(.062, cap_style=3, join_style=2)); out.append(LineString([(i+.86, 0), (i+1, 0)]).buffer(.062, cap_style=3))
    return out
def lotus_band(n):
    """莲瓣纹：一圈并排的尖拱"""
    out = []
    for i in range(n):
        u = np.linspace(-1, 1, 40); y = 1-np.abs(u)**1.9; o = poly(np.r_[np.c_[i+.5+u*.47, y*.92+.03*np.exp(-(u/.12)**2)], [[i+.97, 0], [i+.03, 0]]]); inn = af.scale(o, .80, .84, origin=(i+.5, 0)); out.append(o.difference(inn)); c = af.scale(o, .42, .50, origin=(i+.5, 0)); out.append(c)
    return out
def wave_scale(nx, ny, rings=4):
    """海水纹（青海波）：一层层同心半圆"""
    out = []; cover = Polygon()
    for j in range(ny):
        row = []
        for i in range(nx+1):
            x = i+(.5 if j % 2 else 0)
            for r in range(rings): R_ = .5*(1-r/rings*.92); row.append((Point(x, j*.25).buffer(R_, 32).difference(Point(x, j*.25).buffer(R_-.045, 32)), j))
        out += row
    return out

# ---------- 剪纸：山、松、亭、鸟、窗花 ----------
def hill(w=3., h=1.6, seed=0, peaks=3):
    """剪纸的山：几座圆峰，里面一道道月牙镂空"""
    rng = np.random.default_rng(seed); x = np.linspace(0, w, 160); cs = [((i+.5+rng.uniform(-.2, .2))*w/peaks, w/peaks*rng.uniform(.55, .8), h*(1. if i == peaks//2 else rng.uniform(.55, .85))) for i in range(peaks)]
    y = np.max([hh*np.exp(-np.abs((x-c)/r)**2.2) for c, r, hh in cs], 0)*np.clip(np.minimum(x, w-x)/.12, 0, 1)**.5+.05; g = poly(np.r_[np.c_[x, y], [[w, 0], [0, 0]]])
    for c, r, hh in cs:
        for j, k in enumerate((.80, .62, .44, .27)):
            for sd in (-1, 1):
                q = np.linspace(.10, .80, 16); X = c+sd*q*r*(1.05-.1*j); Y = hh*k*np.exp(-np.abs(q)**2.)+.02; g = g.difference(ribbon(np.c_[X, Y], .052*h*np.sin(np.pi*np.linspace(.04, .96, 16))+1e-4))
    return unary_union([g.buffer(-.004), box(0, 0, w, .10)])
def pine(seed=0):
    """剪纸的松树：弯干，几簇扇形松针"""
    rng = np.random.default_rng(seed); c = openc([(0, 0), (.06, .45), (-.10, .9), (.08, 1.35), (.0, 1.75)], 14); g = [ribbon(c, .13*(1-.55*np.linspace(0, 1, len(c))))]
    for x, y, r in ((-.42, .92, .34), (.44, 1.12, .36), (-.34, 1.46, .32), (.34, 1.66, .30), (-.02, 1.98, .34)):
        g.append(ribbon([(x, y), (0 if abs(x) > .1 else .0, y-.12)], .06)); f = Point(x, y).buffer(r, 40).intersection(box(-9, y-.07, 9, 9))
        for a in np.linspace(.14, np.pi-.14, 9): f = f.difference(ribbon([(x+r*.32*np.cos(a), y+r*.32*np.sin(a)), (x+r*.90*np.cos(a), y+r*.90*np.sin(a))], np.array([.012, .040])*r/.32))
        g.append(f)
    g += [ribbon([(0, 0), (.04, .05)], .13), ribbon(c[-30:], .06)]; return unary_union(g)
def pavilion():
    """剪纸的亭子：两重翘檐、花窗、栏杆"""
    def roof(w, y, h):
        u = np.linspace(-1, 1, 50); top = np.c_[u*w*.42*(1+.0*u), y+h*(1-np.abs(u)**1.6)*.0+h*np.ones(50)]; low = np.c_[u*w, y+.30*h*np.abs(u)**3.2]; return poly(np.r_[low, [[w*1.06, y+.42*h], [w*.44, y+h], [-w*.44, y+h], [-w*1.06, y+.42*h]]])
    g = [roof(1.0, 1.25, .34), roof(.62, 1.86, .34), poly([(-.12, 2.18), (.12, 2.18), (.0, 2.46)]), Point(0, 2.48).buffer(.055), box(-.44, 1.58, .44, 1.88), box(-.85, 0, .85, .14), box(-.80, .34, .80, .39)]
    for x in (-.72, -.26, .26, .72): g.append(box(x-.045, 0, x+.045, 1.32))
    for x in np.linspace(-.66, .66, 13): g.append(box(x-.014, .1, x+.014, .38))
    for x0, x1 in ((-.72, -.26), (.26, .72)): g += [box(x0, 1.12, x1, 1.17), box(x0, .86, x1, .90), box((x0+x1)/2-.015, .86, (x0+x1)/2+.015, 1.17)]; g += [LineString([(x0, 1.17), (x1, .88)]).buffer(.013), LineString([(x0, .88), (x1, 1.17)]).buffer(.013)]
    g = unary_union(g)
    for x in np.linspace(-.34, .34, 5): g = g.difference(box(x-.05, 1.64, x+.05, 1.80))
    for w, y in ((.86, 1.38), (.52, 2.0)):
        for x in np.linspace(-w*.75, w*.75, 9): g = g.difference(ribbon([(x*.72, y+.15), (x, y+.02)], [.020, .034]))
    return g
def bird():
    """喜鹊：展翅"""
    b = closed([(.62, .10), (.50, .20), (.34, .20), (.12, .12), (-.18, .02), (-.44, -.02), (-.20, -.12), (.10, -.10), (.36, -.02), (.52, .06)]); tail = unary_union([ribbon(openc([(-.34, .0), (-.70, -.02+.05*k), (-1.08, -.06+.12*k)]), .075) for k in (-1, 0, 1)]); wing = closed([(.26, .10), (.10, .42), (-.22, .74), (-.62, .86), (-.44, .62), (-.52, .50), (-.30, .40), (-.34, .26), (-.10, .20), (-.02, .06)]); w2 = af.scale(af.rotate(wing, 24, origin=(.2, .1)), .8, .8, origin=(.2, .1)); beak = poly([(.60, .14), (.76, .10), (.60, .07)])
    for k in range(4): a = .55+k*.17; wing = wing.difference(ribbon([(.10-.10*k, .18+.02*k), (-.14-.12*k, .50+.06*k)], .026)); 
    return unary_union([b.difference(Point(.50, .135).buffer(.022)).difference(ribbon([(.24, .10), (.02, .03), (-.18, -.03)], .022)), tail, wing, beak, af.translate(w2, .10, .02).difference(b.buffer(.02))])
def chuanghua(n=8, seed=0):
    """团花窗花：n 折对称，半径 1"""
    w = np.pi/n; S = poly([(0, 0)]+[(1.05*np.cos(a), 1.05*np.sin(a)) for a in np.linspace(-w, w, 24)]); g = Point(0, 0).buffer(1., 96); lob = unary_union([Point(np.cos(2*np.pi*(i+.5)/(2*n)), np.sin(2*np.pi*(i+.5)/(2*n))).buffer(.105, 20) for i in range(2*n)]); g = unary_union([g.buffer(-.03), lob]); hol = []
    for i in range(n):
        a = 2*np.pi*i/n; R = lambda q, a=a: af.rotate(q, a, origin=(0, 0), use_radians=True)
        hol += [R(closed([(.30, 0), (.42, .085), (.58, .0), (.42, -.085)])), R(Point(.70, 0).buffer(.045)), R(ribbon([(.80, -.16), (.845, 0), (.80, .16)], [.01, .055, .01])), R(ribbon(openc([(.46, .15), (.60, .115), (.72, .17), (.66, .235)]), .036)), R(ribbon(openc([(.46, -.15), (.60, -.115), (.72, -.17), (.66, -.235)]), .036)), R(ribbon([(.14, 0), (.24, 0)], .035)), R(Point(.945, 0).buffer(.030))]
        b = a+np.pi/n; Q = lambda q, b=b: af.rotate(q, b, origin=(0, 0), use_radians=True); hol += [Q(ribbon([(.24, 0), (.42, 0)], [.03, .012])), Q(closed([(.80, 0), (.87, .05), (.94, 0), (.87, -.05)]))]
    return g.difference(unary_union(hol))
