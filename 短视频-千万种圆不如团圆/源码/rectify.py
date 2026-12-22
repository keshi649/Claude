# 博物馆照片 → 圆形文物摆正成正方形贴图（圆正好内切，半径 = 边长 × 0.49）
import cv2, numpy as np, os, sys, json
A = os.environ.get('YUAN_ASSETS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'))
OUT = f'{A}/tex'; os.makedirs(OUT, exist_ok=True)
S = 2400
# 名字: (照片, 初始椭圆 (cx, cy, rx, ry) 占宽/高的比例, 向内收多少)
L = {
 'bi':      ('cma_1952.567', (.50, .52, .325, .357), .996),
 'mirror':  ('cma_1973.74',  (.485, .52, .42, .43), .985),
 'dragonmirror': ('cma_1995.367', (.475, .49, .425, .425), .995),
 'lacquer': ('cma_1977.6',   (.50, .56, .42, .352), .997),
 'peach':   ('cma_1930.639', (.495, .50, .445, .447), .997),
 'fish':    ('met_39638',    (.497, .505, .30, .405), .997),
 'yellow':  ('met_42526',    (.497, .52, .277, .37), .997),
 'tile':    ('met_49228',    (.50, .51, .26, .355), .985),
 'fan':     ('met_36172',    (.50, .47, .425, .383), .99),
 'roundel': ('met_70251',    (.50, .50, .49, .485), .985),
}
def fit(name):
    f, (cx, cy, rx, ry), k = L[name]
    im = cv2.imread(f'{A}/museum/{f}.jpg'); h, w = im.shape[:2]
    s = 700 / max(h, w); sm = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); hh, ww = sm.shape[:2]
    m = np.full((hh, ww), cv2.GC_BGD, np.uint8); c = (int(cx * ww), int(cy * hh)); a = (int(rx * ww), int(ry * hh))
    cv2.ellipse(m, c, (int(a[0] * 1.10), int(a[1] * 1.10)), 0, 0, 360, cv2.GC_PR_BGD, -1)
    cv2.ellipse(m, c, (int(a[0] * 1.00), int(a[1] * 1.00)), 0, 0, 360, cv2.GC_PR_FGD, -1)
    cv2.ellipse(m, c, (int(a[0] * .92), int(a[1] * .92)), 0, 0, 360, cv2.GC_FGD, -1)
    cv2.grabCut(sm, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    fg = ((m == 1) | (m == 3)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    cs = max(cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    (ex, ey), (d1, d2), ang = cv2.fitEllipse(cv2.convexHull(cs))
    e = ((ex / s, ey / s), (d1 / s * k, d2 / s * k), ang)
    return im, e
def warp(im, e, S=S):
    (cx, cy), (d1, d2), ang = e; t = np.deg2rad(ang); r = .49 * S
    y, x = np.mgrid[0:S, 0:S].astype(np.float32); x = (x - S / 2) / r; y = (y - S / 2) / r
    u = x * np.cos(t) + y * np.sin(t); v = -x * np.sin(t) + y * np.cos(t)     # 椭圆自己的轴
    u *= d1 / 2; v *= d2 / 2
    X = cx + u * np.cos(t) - v * np.sin(t); Y = cy + u * np.sin(t) + v * np.cos(t)
    return cv2.remap(im, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_AREA if d1 > 2 * S else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
def close_gap(t, x0=1180, half=130, reach=340):
    """团花是左右两片拼的，中间露着一条底布：逐行量出缝的左右边，把两片往中间拉合（离缝越远挪得越少）。"""
    S = t.shape[0]; ch = t.astype(int).max(2) - t.astype(int).min(2); lo = cv2.GaussianBlur((ch < 16).astype(np.float32), (1, 9), 0) > .5; ys, Ls, Rs = [], [], []
    for y in range(60, S - 60, 4):
        r = lo[y, x0 - half:x0 + half]; best = (0, 0, 0); i = 0
        while i < len(r):
            if r[i]:
                j = i
                while j < len(r) and r[j]: j += 1
                if j - i > best[0]: best = (j - i, i, j)
                i = j
            i += 1
        if 14 < best[0] < 90: ys.append(y); Ls.append(best[1] + x0 - half); Rs.append(best[2] + x0 - half)
    ys = np.array(ys, float); rng = np.random.default_rng(0)
    def line(v):                                                    # 直线，去掉离群的行
        v = np.array(v, float); best = None
        for _ in range(800):
            i = rng.choice(len(v), 2, replace=False)
            if abs(ys[i[0]] - ys[i[1]]) < 300: continue
            k = (v[i[1]] - v[i[0]]) / (ys[i[1]] - ys[i[0]]); e = np.abs(v - (v[i[0]] + k * (ys - ys[i[0]]))) < 5
            if best is None or e.sum() > best.sum(): best = e
        return np.polyfit(ys[best], v[best], 1), best.mean()
    (l, a), (r, b) = line(Ls), line(Rs); Y, X = np.mgrid[0:S, 0:S].astype(np.float32); L_ = np.polyval(l, Y) - 7; R_ = np.polyval(r, Y) + 7; c = (L_ + R_) / 2; q = np.clip(1 - np.abs(X - c) / reach, 0, 1) ** 2; X2 = np.where(X < c, X - (c - L_) * q, X + (R_ - c) * q); print('缝', f'上 {np.polyval(l, 200):.0f}~{np.polyval(r, 200):.0f}，下 {np.polyval(l, 2200):.0f}~{np.polyval(r, 2200):.0f}，合用的行 {a:.0%}/{b:.0%}'); return cv2.remap(t, X2.astype(np.float32), Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
if __name__ == '__main__':
    th = []
    for n in (sys.argv[1:] or L):
        im, e = fit(n); t = warp(im, e); t = close_gap(t) if n == 'roundel' else t; cv2.imwrite(f'{OUT}/{n}.jpg', t, [cv2.IMWRITE_JPEG_QUALITY, 95])
        (cx, cy), (a, b), g = e; print(n, f'圆心 {cx:.0f},{cy:.0f} 轴 {a:.0f}×{b:.0f} 扁率 {min(a,b)/max(a,b):.3f}')
        o = cv2.resize(t, (400, 400), interpolation=cv2.INTER_AREA); cv2.circle(o, (200, 200), 196, (255, 0, 255), 1); th.append(o)
    while len(th) % 5: th.append(np.zeros_like(th[0]))
    cv2.imwrite(f'{OUT}/_check.jpg', np.vstack([np.hstack(th[i:i + 5]) for i in range(0, len(th), 5)]))
