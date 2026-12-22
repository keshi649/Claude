# 青花底纹：把龙抠出来单独存（要绕着瓶子追小怪），底纹左右接成无缝的一圈
import cv2, numpy as np
O, D, T = "/home/user/gen/out/", "/home/user/Claude/短视频-一颗火星三千年/源码/图/", "/tmp/"
im = cv2.imread(O + "p7_pattern.png"); h, w = im.shape[:2]; mn = im.min(2)
ink = (mn < 226).astype(np.uint8); roi = np.zeros_like(ink); cv2.fillPoly(roi, [np.array([(600, 150), (2200, 150), (2200, 330), (1900, 500), (1870, 690), (1560, 745), (1180, 742), (900, 700), (870, 660), (690, 610), (668, 540), (600, 520)])], 1)
c, lb, st, ce = cv2.connectedComponentsWithStats(ink * roi, connectivity=8); big = [i for i in range(1, c) if st[i, 4] > 12]; m = np.isin(lb, big).astype(np.uint8)
closed = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); ff = np.pad(closed, 1); fm = np.zeros((h + 4, w + 4), np.uint8); inv = (ff == 0).astype(np.uint8).copy(); cv2.floodFill(inv, fm, (0, 0), 2); solid = (inv != 2)[1:-1, 1:-1].astype(np.uint8)
solid = cv2.morphologyEx(solid, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) | m
white = ((solid > 0) & (mn >= 226)).astype(np.uint8); c2, l2, s2, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
for i in range(1, c2):
    if s2[i, 4] > 8000: hole = cv2.dilate((l2 == i).astype(np.uint8), np.ones((3, 3), np.uint8)); solid[(hole > 0) & (mn >= 200)] = 0   # 尾巴圈里那块白
a = cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 1.0); ys, xs = np.nonzero(solid); y0, y1, x0, x1 = ys.min() - 8, ys.max() + 8, xs.min() - 8, xs.max() + 8
o = np.dstack([im, np.clip(a * 1.15, 0, 1) * 255]).astype(np.uint8)[y0:y1, x0:x1]; cv2.imencode(".png", o)[1].tofile(D + "p7_dragon.png"); print("龙", o.shape, (x0, y0, x1, y1))
# 擦掉龙
er = cv2.dilate(solid | (ink * roi), np.ones((9, 9), np.uint8)); im2 = im.copy(); im2[er > 0] = (254, 253, 252); im2 = np.where(cv2.GaussianBlur(er.astype(np.float32), (0, 0), 3)[..., None] > .02, cv2.GaussianBlur(im2, (0, 0), 1), im2)
# 只取框里面 + 上面的花边；横着接缝：重叠 260 像素，找差别最小的一条缝
t = im2[28:1050, 72:2500].astype(np.float32); H, W = t.shape[:2]; k = 260; L, R = t[:, :k], t[:, -k:]; e = ((L - R) ** 2).sum(2); e[:112] *= .3
acc = e.copy()
for y in range(1, H):
    p = np.pad(acc[y - 1], 1, constant_values=1e12); acc[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
s = [int(np.argmin(acc[-1, 20:-20])) + 20]
for y in range(H - 2, -1, -1): a0 = max(8, s[-1] - 1); s.append(a0 + int(np.argmin(acc[y, a0:min(k - 8, s[-1] + 2)])))
s = np.array(s[::-1]); xx = np.arange(k)[None]; mk = np.clip((xx - s[:, None]) / 5 + .5, 0, 1)[..., None]   # 1 → 用左边那份（开头），0 → 用右边（结尾）
tile = t[:, :W - k].copy(); tile[:, :k] = L * mk + R * (1 - mk); tile = np.clip(tile, 0, 255).astype(np.uint8); cv2.imencode(".jpg", tile, [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tofile(D + "p7_pattern.jpg"); print("底纹", tile.shape)
v = np.hstack([tile[:, -500:], tile[:, :700]]); d = (o[..., :3] * (o[..., 3:] / 255.) + np.array((60, 160, 90)) * (1 - o[..., 3:] / 255.)).astype(np.uint8); d = cv2.resize(d, (1200, int(d.shape[0] * 1200 / d.shape[1]))); cv2.imwrite(T + "pat.jpg", np.vstack([v, d]))
