# 贴片抠图：python -I work/key.py 名字[:full][:t=12][:h=900] …
#   从四边往里“淹”出背景，再按颜色距离做软边；半透明边缘把底色扣掉；透明处往外渗色，缩小时不露白边
#   full = 不裁边（二乘二的图要留全幅）；h = 输出高度
import sys, cv2, numpy as np
D = "/home/user/Claude/短视频-一颗火星三千年/源码/图/"
def bgmodel(im, m):  # 背景不是纯色的，用二次曲面拟合
    h, w = m.shape; ys, xs = np.nonzero(m); k = max(1, len(ys) // 40000); ys, xs = ys[::k], xs[::k]; f = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1)
    A = f(xs / w - .5, ys / h - .5); yy, xx = np.mgrid[0:h, 0:w]; F = f(xx / w - .5, yy / h - .5).reshape(-1, 6)
    return np.stack([(F @ np.linalg.lstsq(A, im[ys, xs, c], rcond=None)[0]).reshape(h, w) for c in range(3)], -1)
def key(n, full=False, t=14.0, H=None, hole=400):
    im = cv2.imread(f"/home/user/gen/out/{n}.png").astype(np.float32); h, w = im.shape[:2]
    lab = lambda a: cv2.cvtColor(np.clip(a, 0, 255).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    b = np.zeros((h, w), bool); b[:12] = b[-12:] = b[:, :12] = b[:, -12:] = True; med = np.median(im[b], 0); L = lab(im)
    m = b & (np.linalg.norm(L - lab(med[None, None])[0, 0], axis=2) < 14)
    for it in range(2):
        B = np.clip(bgmodel(im, m), 0, 255); d = np.linalg.norm(L - lab(B), axis=2); near = (d < t).astype(np.uint8)
        c, lb, st, _ = cv2.connectedComponentsWithStats(near, connectivity=4); e = np.unique(np.concatenate([lb[0], lb[-1], lb[:, 0], lb[:, -1]])); keep = np.zeros(c, bool); keep[e] = True
        md = np.bincount(lb.ravel(), d.ravel(), c) / np.maximum(np.bincount(lb.ravel(), minlength=c), 1)
        for i in range(1, c):
            if st[i, 4] > hole and md[i] < t * .38: keep[i] = True      # 飘带、弦之间围住的底
        keep[0] = False; m = keep[lb]
    band = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    a = np.where(m, np.clip((d - t * .45) / (t * 1.6), 0, 1) * (d > t * .5), 1.0); a = np.where(band & ~m, np.clip((d - t * .45) / (t * 1.6), 0, 1), a); a = np.where(m & (cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0), 0, a).astype(np.float32)
    a = np.clip((cv2.GaussianBlur(a, (0, 0), .7) - .08) / .86, 0, 1)
    s = np.clip((im - (1 - a[..., None]) * B) / np.maximum(a[..., None], .18), 0, 255); g = med.astype(float)
    if g[1] > max(g[0], g[2]) + 40:   # 绿底：去绿边（只动边上，别碰石绿的飘带）
        ed = cv2.dilate((a < .98).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; mx = np.maximum(s[..., 0], s[..., 2]); s[..., 1] = np.where(ed, np.minimum(s[..., 1], mx * 1.05), s[..., 1])
    # 渗色
    k = (a > .6).astype(np.float32); acc, wt = s * k[..., None], k.copy()
    for r in (2, 5, 12, 30, 80): bl, bw = cv2.GaussianBlur(acc, (0, 0), r), cv2.GaussianBlur(wt, (0, 0), r); f = (wt < .5) & (bw > 1e-4); s = np.where((f & (a < .6))[..., None], bl / np.maximum(bw, 1e-6)[..., None], s); acc = np.where(f[..., None], s, acc); wt = np.where(f, 1, wt)
    o = np.dstack([s, a * 255])
    if not full: ys, xs = np.nonzero(a > .05); p = 10; y0, y1, x0, x1 = max(ys.min() - p, 0), min(ys.max() + p, h), max(xs.min() - p, 0), min(xs.max() + p, w); o = o[y0:y1, x0:x1]
    if H and o.shape[0] > H: o = cv2.resize(o, None, fx=H / o.shape[0], fy=H / o.shape[0], interpolation=cv2.INTER_AREA)
    o[0], o[-1], o[:, 0], o[:, -1] = [o[0] * [1, 1, 1, 0], o[-1] * [1, 1, 1, 0], o[:, 0] * [1, 1, 1, 0], o[:, -1] * [1, 1, 1, 0]]
    cv2.imencode(".png", np.clip(o, 0, 255).astype(np.uint8))[1].tofile(D + n + ".png"); print(n, "底色", med.astype(int)[::-1], "→", o.shape[1], "x", o.shape[0], "不透明占比 %.2f" % (a > .5).mean()); return o
def chk(o, bg=(150, 60, 170)):  # 贴到紫底上看边
    a = o[..., 3:] / 255; return (o[..., :3] * a + np.array(bg) * (1 - a)).astype(np.uint8)
if __name__ == "__main__":
    ims = []
    for a in sys.argv[1:]:
        n, *q = a.split(":"); kw = {x.split("=")[0]: float(x.split("=")[1]) for x in q if "=" in x}; o = key(n, "full" in q, kw.get("t", 14.0), int(kw["h"]) if "h" in kw else None, kw.get("hole", 400)); c = chk(o); ims.append(cv2.resize(c, (int(c.shape[1] * 520 / c.shape[0]), 520)))
    cv2.imwrite("/tmp/key.jpg", np.hstack(ims))
