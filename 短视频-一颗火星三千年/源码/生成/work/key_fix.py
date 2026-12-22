# 抠完再修的几张：浪花的白沫补回来、船和羊角圈里的白抠掉、箜篌弦间的绿抠掉、山脚化进雾里
import sys, cv2, numpy as np
sys.path.insert(0, "/home/user/gen/work"); import key as K
D = K.D; rd = lambda n: cv2.imdecode(np.fromfile(D + n + ".png", np.uint8), -1).astype(np.float32)
def wr(n, o): o = np.clip(o, 0, 255).astype(np.uint8); cv2.imencode(".png", o)[1].tofile(D + n + ".png"); print(n, o.shape); return o
el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)); out = []
# 船
K.key("s_boat", t=9, hole=300); out.append(rd("s_boat"))
# 羊角圈
im = cv2.imread("/home/user/gen/out/s_pupmon.png"); K.key("s_pupmon", full=True, t=10, hole=99999); o = rd("s_pupmon"); h, w = im.shape[:2]; m = np.zeros((h + 2, w + 2), np.uint8); a = o[..., 3]
white = (im.min(2) > 246).astype(np.uint8); c, lb, st, ce = cv2.connectedComponentsWithStats(white, connectivity=4)
for i in range(1, c):
    x, y, ww, hh, ar = st[i]; print("  白块", x, y, ww, hh, ar) if ar > 300 else None
    if 300 < ar < 9000 and y > 60 and y + hh < h * .5 and (x + ww < w * .40 or x > w * .60): z = cv2.GaussianBlur(cv2.dilate((lb == i).astype(np.float32), el(1)), (0, 0), .8); a = a * (1 - z)
o[..., 3] = a; ys, xs = np.nonzero(a > 20); o = o[max(ys.min() - 10, 0):ys.max() + 10, max(xs.min() - 10, 0):xs.max() + 10]; out.append(wr("s_pupmon", o))
# 浪：把描线圈住的白沫补成不透明
im = cv2.imread("/home/user/gen/out/s_wave.png").astype(np.float32); K.key("s_wave", full=True, t=8); o = rd("s_wave"); a = o[..., 3] / 255; ink = ((255 - im.min(2)) > 26).astype(np.uint8); H, W = ink.shape; pad = 60; q = cv2.copyMakeBorder(ink, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
cl = cv2.morphologyEx(q, cv2.MORPH_CLOSE, el(26)); t0 = np.nonzero(q.max(1))[0][0] if q[:pad+4].max()==0 else 0; ytop = np.nonzero(ink.sum(1) > 3)[0].min(); c2 = cv2.morphologyEx(q, cv2.MORPH_CLOSE, el(58)); z = np.zeros_like(cl); z[:pad + ytop + 170, pad + 540:pad + 860] = 1; cl = np.maximum(cl, c2 * z); cl = cv2.morphologyEx(cl, cv2.MORPH_OPEN, el(4)); ff = cl.copy(); mk = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8); cv2.floodFill(ff, mk, (5, 5), 2); fill = np.where(ff == 2, 0, 1).astype(np.uint8); c, lb, st, _ = cv2.connectedComponentsWithStats(fill, connectivity=8); big = 1 + np.argmax(st[1:, 4]); body = (lb == big)[pad:-pad, pad:-pad]
body = cv2.GaussianBlur(cv2.erode(body.astype(np.uint8), el(1)).astype(np.float32), (0, 0), 1.0); A = np.maximum(a, body); foam = np.clip(im * [1, .995, .985], 0, 255); o[..., :3] = np.where((body > .02)[..., None], foam, o[..., :3]); yy = np.arange(H)[:, None]; bot = np.nonzero(ink.mean(1) > .5)[0].max(); A = A * (yy < bot - 2); o[..., 3] = A * 255; ys, xs = np.nonzero(A > .1); o = o[max(ys.min() - 10, 0):bot, :]; out.append(wr("s_wave", o))
# 乐器：弦间的绿
o = rd("s_instr"); b, g, r = o[..., 0], o[..., 1], o[..., 2]; mx = np.maximum(b, r); k = ss(60, 105, g - mx) * (g > 150); o[..., 3] *= 1 - k; o[..., 1] = np.where(o[..., 3] < 250, np.minimum(g, mx * 1.06), g); out.append(wr("s_instr", o))
# 山脚
for n, y0, y1 in (("s_peakA", .80, .90), ("s_peakB", .84, .95), ("s_peakC", .895, .955)):
    o = rd(n); h, w = o.shape[:2]; y = np.arange(h)[:, None] / h; x = np.arange(w)[None] / w; wob = .018 * np.sin(x * 23 + 1) + .012 * np.sin(x * 51); o[..., 3] *= 1 - ss(y0, y1, y + wob); 
    if n == "s_peakB": o[..., 3] *= ss(0, .07, x) * ss(0, .07, 1 - x)
    out.append(wr(n, o))
ims = [cv2.resize(K.chk(o), (int(o.shape[1] * 460 / o.shape[0]), 460)) for o in out]; r1 = np.hstack(ims[:4]); r2 = np.hstack(ims[4:]); W = max(r1.shape[1], r2.shape[1]); f = lambda r: cv2.copyMakeBorder(r, 0, 0, 0, W - r.shape[1], cv2.BORDER_CONSTANT); cv2.imwrite("/tmp/key.jpg", np.vstack([f(r1), f(r2)]))
