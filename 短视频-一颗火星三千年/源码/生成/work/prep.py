# 把出好的图整理成贴图：python -I work/prep.py 名字 …
#   底图 → 图/<名>.jpg；带 b 的 → 再存一张虚的
import sys, cv2, numpy as np
D = "/home/user/Claude/短视频-一颗火星三千年/源码/图/"
def wr(p, a, q=None): cv2.imencode(p[p.rfind("."):], a, q or [])[1].tofile(D + p)
for a in sys.argv[1:]:
    n, *o = a.split(":"); im = cv2.imread(f"/home/user/gen/out/{n}.png")
    wr(n + ".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 94])
    if "b" in o: s = cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); wr(n + "_b.jpg", cv2.GaussianBlur(s, (0, 0), 7), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(n, im.shape)
