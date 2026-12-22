import cv2, numpy as np
im = cv2.imread("/home/user/gen/out/p2_relief.png"); D = "/home/user/Claude/短视频-一颗火星三千年/源码/图/"
def wr(p, a, q=None): cv2.imencode(p[p.rfind("."):], a, q or [])[1].tofile(p)
L = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
L = np.power(L, 0.6)
g = lambda s, a=L: cv2.GaussianBlur(a, (0, 0), s)
# 沟槽：比周围一圈暗的地方；再加一点边缘，让光沿着纹样的棱走
groove = np.clip((g(16) - g(2.2)) * 6.0, 0, 1)
gx = cv2.Sobel(g(1.6), cv2.CV_32F, 1, 0); gy = cv2.Sobel(g(1.6), cv2.CV_32F, 0, 1); ed = np.clip(np.hypot(gx, gy) * 2.2 - 0.12, 0, 1)
m = np.clip(groove * 0.75 + ed * 0.65, 0, 1); m = np.power(m, 1.4)
wr(D + "p2_gold.png", (m * 255).astype(np.uint8))
wr(D + "p2_relief.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])
v = im.astype(np.float32) / 255; v = v + m[..., None] * np.array([0.12, 0.55, 1.0]) * 0.9
cv2.imwrite("/tmp/gold.png", cv2.resize(np.hstack([np.repeat(m[..., None], 3, 2), np.clip(v, 0, 1)]) * 255, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA))
