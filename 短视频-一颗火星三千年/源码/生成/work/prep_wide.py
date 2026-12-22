# 大殿底图：① 旗子上的假字抹掉 ② 正面方框里换成小怪那块浮雕 ③ 抹掉鼎底下的小蜡烛 ④ 放大一倍存（推镜头时浮雕还是清楚的）
import cv2, numpy as np
O, D, T = "/home/user/gen/out/", "/home/user/Claude/短视频-一颗火星三千年/源码/图/", "/tmp/"
im = cv2.imread(O + "p1_wide.png"); h, w = im.shape[:2]
src = im.copy(); R = np.random.default_rng(3)
def banner(P, er=5):   # 旗面里每一行取“不是金字”的底色，竖着抹匀，再加一点布纹；金边不动
    p = np.zeros((h, w), np.uint8); cv2.fillPoly(p, [np.array(P)], 1); p = cv2.erode(p, np.ones((1, er * 2 + 1), np.uint8)); p = cv2.erode(p, np.ones((er, 1), np.uint8)); ys = np.nonzero(p.any(1))[0]; rows = []
    for y in ys: q = src[y][p[y] > 0].astype(float); l = q.sum(1); rows.append(np.median(q[l <= np.percentile(l, 45)], 0) if len(q) else rows[-1])
    rows = cv2.GaussianBlur(np.array(rows, np.float32)[:, None], (1, 41), 9)[:, 0]
    for y, c in zip(ys, rows): xs = np.nonzero(p[y])[0]; im[y, xs] = np.clip(c + R.normal(0, 1.6, (len(xs), 1)) + 2.5 * np.sin(xs * .55 + y * .05)[:, None], 0, 255)
banner([(431, 66), (465, 114), (443, 428), (419, 392)]); banner([(479, 136), (503, 174), (490, 526), (467, 480)]); banner([(400, 2), (425, 42), (395, 380), (385, 364)], 4)
big = cv2.resize(im, (w * 2, h * 2), interpolation=cv2.INTER_LANCZOS4)
x0, y0, x1, y1 = [v * 2 for v in (857, 393, 1078, 668)]; pw, ph = x1 - x0, y1 - y0
r = cv2.imread(O + "p2_relief.png"); ch = 1010; cw = int(ch * pw / ph); cx = 958; c = r[40:40 + ch, cx - cw // 2:cx - cw // 2 + cw]; c = cv2.resize(c, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32)
t = big[y0:y1, x0:x1].astype(np.float32); L = lambda a: cv2.cvtColor(np.clip(a, 0, 255) / 255, cv2.COLOR_BGR2LAB); A, B = L(c), L(t)
for k in range(3): s = min(1.35, max(.7, B[..., k].std() / A[..., k].std())); A[..., k] = (A[..., k] - A[..., k].mean()) * s + B[..., k].mean()
lo = cv2.GaussianBlur(B[..., 0], (0, 0), 60); A[..., 0] += (lo - lo.mean()) * .8   # 跟着原图的明暗走
c = cv2.cvtColor(np.clip(A, [0, -127, -127], [100, 127, 127]).astype(np.float32), cv2.COLOR_LAB2BGR) * 255
f = np.zeros((ph, pw), np.float32); f[14:-14, 14:-14] = 1; f = cv2.GaussianBlur(f, (0, 0), 6)[..., None]; big = big.astype(np.float32); big[y0:y1, x0:x1] = t * (1 - f) + c * f; big = np.clip(big, 0, 255).astype(np.uint8)
# 鼎肚子底下模型画了一根十几个像素的小蜡烛，成片里是一个不动的小黄点：用右边同样高的墙面盖住
y0, y1, x0, x1, dx = 1566, 1636, 1968, 2020, 62; f = np.zeros((y1 - y0, x1 - x0), np.float32); f[9:-9, 9:-9] = 1; f = cv2.GaussianBlur(f, (0, 0), 4)[..., None]
t = big[y0:y1, x0:x1].astype(np.float32); c = big[y0:y1, x0 + dx:x1 + dx].astype(np.float32); rim = lambda a: np.concatenate([a[:, :5].reshape(-1, 3), a[:, -5:].reshape(-1, 3), a[-5:].reshape(-1, 3)])
big[y0:y1, x0:x1] = np.clip(t * (1 - f) + (c + np.median(rim(t), 0) - np.median(rim(c), 0)) * f, 0, 255)
cv2.imencode(".jpg", big, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(D + "p1_wide.jpg"); s = cv2.resize(big, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); cv2.imencode(".jpg", cv2.GaussianBlur(s, (0, 0), 7), [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(D + "p1_wide_b.jpg")
a = cv2.resize(big[300:1900, 1200:2600], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); b = cv2.resize(big[0:1100, 640:1060], None, fx=800 / 1100, fy=800 / 1100, interpolation=cv2.INTER_AREA); e = cv2.resize(cv2.imread(O + 'p1_wide.png')[0:550, 1450:1650], (291, 800)); cv2.imwrite(T + 'pw.jpg', np.hstack([a[:, :100], cv2.resize(b, None, fx=1, fy=1), e]))
