# 年画：把修好的两块贴回原图，铜钱改成方孔钱，擦掉假字，左右翻转（鱼头朝左，跟浮雕一致）
import cv2, numpy as np
O = "/home/user/gen/out/"; D = "/home/user/Claude/短视频-一颗火星三千年/源码/图/"; S = "/tmp/"
a = cv2.imread(O + "p10_print.png").astype(np.float32); f = cv2.resize(cv2.imread(O + "p10_fix_r.png"), (960, 1088)).astype(np.float32); b = a.copy(); b[:, 960:] = f
m = np.zeros(a.shape[:2], np.float32)
cv2.fillPoly(m, [np.array([[960 + x, y] for x, y in [(240, 574), (300, 574), (392, 562), (400, 640), (372, 700), (330, 770), (330, 905), (236, 905), (236, 700)]])], 1)      # 多出来的尾巴
cv2.fillPoly(m, [np.array([[960 + x, y] for x, y in [(178, 86), (712, 86), (812, 150), (812, 345), (600, 345), (345, 300), (335, 262), (178, 262)]])], 1)                 # 云里的动物
m = cv2.GaussianBlur(m, (0, 0), 2.0)[..., None]; c = a * (1 - m) + b * m
ink = (34, 28, 30); gold = c[300:330, 1230:1260].reshape(-1, 3); gold = (60, 170, 226)
def coin(x, y, rx, ry, an):
    cv2.ellipse(c, (x, y), (rx, ry), an, 0, 360, gold, -1, cv2.LINE_AA); cv2.ellipse(c, (x, y), (rx, ry), an, 0, 360, ink, 4, cv2.LINE_AA); cv2.ellipse(c, (x, y), (int(rx * .80), int(ry * .80)), an, 0, 360, ink, 2, cv2.LINE_AA)
    r = np.deg2rad(an); R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]); q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [rx * .30, ry * .30] @ R.T + [x, y]; cv2.fillPoly(c, [q.astype(np.int32)], (205, 228, 240), cv2.LINE_AA); cv2.polylines(c, [q.astype(np.int32)], True, ink, 3, cv2.LINE_AA)
import sys
if len(sys.argv) > 1: cv2.imwrite(S + "pp.jpg", c[700:1010, 500:1800]); sys.exit()
coin(1522, 811, 39, 35, 12)
def paint(x0, y0, x1, y1, col, fe=3): 
    z = np.zeros(c.shape[:2], np.float32); z[y0:y1, x0:x1] = 1; z = cv2.GaussianBlur(z, (0, 0), fe)[..., None]; n = np.random.default_rng(1).normal(0, 2.0, c.shape[:2])[..., None]; c[:] = c * (1 - z) + (np.array(col, np.float32) + n) * z
leg = np.median(c[812:850, 790:815].reshape(-1, 3), 0); paint(733, 786, 772, 852, leg)
pap = np.median(c[800:820, 1748:1756].reshape(-1, 3), 0); paint(1756, 814, 1786, 846, np.median(c[790:808, 1758:1784].reshape(-1, 3), 0), 2)
# 绒毛：橙 → 奶白（线条不动）；眼睛点高光；莲蓬上的假字换成莲子
z = np.zeros(c.shape[:2], np.float32); cv2.ellipse(z, (972, 238), (152, 98), 0, 0, 360, 1, -1); h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32); k = cv2.GaussianBlur(((h[..., 0] > 4) & (h[..., 0] < 24) & (h[..., 1] > 70)).astype(np.float32) * z, (0, 0), .8)[..., None]
v = np.clip(h[..., 2:] / 250, 0, 1); sat = np.clip((h[..., 1:2] - 150) / 105, 0, 1); cream = np.array([206, 232, 246], np.float32) * (1 - .16 * sat) * v; c = c * (1 - k) + cream * k
for x in (1096, 826): cv2.rectangle(c, (x - 6 + 8, 394), (x + 6 + 8, 412), (236, 244, 250), -1, cv2.LINE_AA)
P = lambda x: 1920 - x
cv2.ellipse(c, (P(1343), 777), (36, 19), 8, 0, 360, (72, 176, 226), -1, cv2.LINE_AA)
for i, (dx, dy) in enumerate([(-22, -3), (-10, -9), (4, -10), (17, -6), (-14, 5), (0, 1), (13, 6), (26, 2), (1, 11)]): cv2.ellipse(c, (P(1343) + dx, 777 + dy), (4, 3), 0, 0, 360, ink, -1, cv2.LINE_AA)
o = np.clip(c[:, ::-1], 0, 255).astype(np.uint8); cv2.imencode(".jpg", o, [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tofile(D + "p10_print.jpg"); cv2.imwrite(S + "pp.jpg", o)
