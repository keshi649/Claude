# 底图二次处理：夜景去掉画死的火花，城市夜空去掉画死的烟花，书房虚化并抹掉字，兵马俑量眼白
import cv2, numpy as np, sys
O = "/home/user/gen/out/"; D = "/home/user/Claude/短视频-一颗火星三千年/源码/图/"; S = "/tmp/"
def wr(p, a, q=94): cv2.imencode(p[p.rfind("."):], np.clip(a, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])[1].tofile(D + p)
el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); ss = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
def night():
    im = cv2.imread(O + "p9_night.png"); h, w = im.shape[:2]; op = cv2.morphologyEx(im, cv2.MORPH_OPEN, el(7)); op = cv2.GaussianBlur(op, (0, 0), 5); y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    m = ss(1040, 1130, x) * ss(1720, 1600, x) * ss(-1, 0, y) * ss(610, 575, y); core = np.exp(-(((x - 1383) / 46) ** 2 + ((y - 560) / 70) ** 2)); m = m * (1 - .0 * core); o = im * (1 - m[..., None]) + op * m[..., None]; g = np.exp(-(((x - 1383) / 90) ** 2 + ((y - 540) / 110) ** 2)); o *= (1 - .45 * g)[..., None]; wr("p9_night.jpg", o); return o
def city():
    im = cv2.imread(O + "p9b_sky.png").astype(np.float32); h, w = im.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); a = im.copy()
    # 天：左右两边没有烟花的列，中位数取成竖直渐变
    cols = np.r_[20:250, 2290:2540]; prof = np.median(im[:, cols], 1); prof = cv2.GaussianBlur(prof[:, None], (1, 0), 14)[:, 0]; sky = np.repeat(prof[:, None], w, 1); n = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, (h // 8, w // 8)).astype(np.float32), (0, 0), 12); n = cv2.resize(n / np.abs(n).max(), (w, h)); sky *= (1 + .10 * n)[..., None]
    op = cv2.morphologyEx(im, cv2.MORPH_OPEN, el(9)); op = cv2.GaussianBlur(op, (0, 0), 9); fx = ss(590, 640, x) * ss(2230, 2180, x); mid = fx * ss(250, 300, y) * ss(470, 430, y); a = a * (1 - mid[..., None]) + op * mid[..., None]
    for x0, y0, y1, r in ((1246, 290, 556, 13), (1663, 330, 482, 12), (1905, 320, 612, 17)):
        for yy in range(y0, y1):
            xs = int(x0 + (0 if x0 != 1905 else -9 * (yy - 330) / 280 + 6)); l, q = xs - r, xs + r; A, B = a[yy, l - 6:l].mean(0), a[yy, q:q + 6].mean(0); k = np.linspace(0, 1, 2 * r)[:, None]; a[yy, l:q] = A * (1 - k) + B * k
        a[y0:y1, x0 - r - 14:x0 + r + 14] = cv2.GaussianBlur(a[y0:y1, x0 - r - 14:x0 + r + 14], (0, 0), 2.2)
    # 水里那团画死的烟花倒影
    q = np.exp(-(((x - 1215) / 210) ** 4 + ((y - 930) / 150) ** 4)); wa = cv2.GaussianBlur(cv2.morphologyEx(np.clip(a, 0, 255).astype(np.uint8), cv2.MORPH_OPEN, el(13)).astype(np.float32), (0, 0), 7); a = a * (1 - q[..., None]) + wa * .85 * q[..., None]
    top = ss(330, 280, y + 20 * n) * (1 - fx) + ss(452, 350, y + 34 * n) * fx; a = a * (1 - top[..., None]) + sky * top[..., None]; wr("p9b_sky.jpg", a); return a
def study():
    im = cv2.imread(O + "p8_study.png").astype(np.float32); a = im.copy(); h, w = a.shape[:2]
    for x0, y0, x1, y1 in ((655, 140, 745, 560), (1205, 145, 1285, 560), (238, 95, 295, 225)):   # 挂轴上的字：换成空白的旧绢
        z = a[y0:y1, x0:x1]; bg = cv2.GaussianBlur(cv2.morphologyEx(z.astype(np.uint8), cv2.MORPH_CLOSE, el(17)).astype(np.float32), (0, 0), 9); m = cv2.GaussianBlur(np.pad(np.ones((y1 - y0 - 12, x1 - x0 - 12), np.float32), 6), (0, 0), 3)[..., None]; a[y0:y1, x0:x1] = z * (1 - m) + bg * m
    s = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); wr("p8_study.jpg", cv2.GaussianBlur(s, (0, 0), 3.2)); wr("p8_study_b.jpg", cv2.GaussianBlur(s, (0, 0), 9)); return cv2.resize(cv2.GaussianBlur(s, (0, 0), 3.2), (w, h))
def faces():
    im = cv2.imread(O + "p4c_a.png"); wr("p4c_faces.jpg", im); L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); h, w = im.shape[:2]; W = np.zeros((h, w), np.float32); C = [(416, 432), (562, 436), (882, 436), (1036, 440), (1388, 434), (1534, 432)]; res = []
    for i, (cx, cy) in enumerate(C):
        x0, x1, y0, y1 = cx - 62, cx + 62, cy - 46, cy + 46; z = L[y0:y1, x0:x1]; c = np.hypot(z[..., 1], z[..., 2]); m = ((c < 21) & (z[..., 0] > 46)).astype(np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, el(2)), cv2.MORPH_CLOSE, el(8)); n, lb, st, ce = cv2.connectedComponentsWithStats(m); k = 1 + np.argmax(st[1:, 4]); m = (lb == k).astype(np.uint8); cnt = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len); m = cv2.drawContours(np.zeros_like(m), [cv2.convexHull(cnt)], -1, 1, -1); ys, xs = np.nonzero(m); W[y0:y1, x0:x1] = np.maximum(W[y0:y1, x0:x1], cv2.GaussianBlur(cv2.erode(m, el(1)).astype(np.float32), (0, 0), 1.3))
        ex, ey, hw, hh = x0 + (xs.min() + xs.max()) / 2, y0 + (ys.min() + ys.max()) / 2, (xs.max() - xs.min()) / 2, (ys.max() - ys.min()) / 2; res.append([round(ex / w, 4), round(1 - ey / h, 4), round(hw / w, 4), round(hh / h, 4)]); print("眼", i, round(ex), round(ey), "半宽高", hw, hh)
    cv2.imencode(".png", (W * 255).astype(np.uint8))[1].tofile(D + "p4c_faces_w.png"); print("EYE4 =", res); return np.dstack([im[..., 0] * (1 - W), im[..., 1], im[..., 2]])
R = {k: globals()[k]() for k in sys.argv[1:]}
rs = [cv2.resize(v.astype(np.uint8), (int(v.shape[1] * 620 / v.shape[0]), 620)) for v in R.values()]; W = max(r.shape[1] for r in rs); cv2.imwrite(S + "prep2.jpg", np.vstack([cv2.copyMakeBorder(r, 0, 8, 0, W - r.shape[1], cv2.BORDER_CONSTANT) for r in rs]))
