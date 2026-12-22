# 封面：一个圆切成 12 瓣，每瓣是片子里的一个镜头；中间留一块放标题。
#   python 封面.py [输出.jpg]      标题落在正中 810 像素宽以内（竖屏 3:4 裁切也完整）
import os, sys, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import comp
from timeline import *
W, H, CX, CY, R = 1920, 1080, 960, 590, 400
# 从正上方起，顺时针：镜头:帧
SEC = [('moon', 40), ('lantern', 16), ('fish', 16), ('mirror', 6), ('bi', 6), ('lacquer', 6), ('lotus', 6), ('roundel', 6), ('tile', 6), ('umbrella', 6), ('coin', 6), ('harvest', 6)]
def text(d, s, y, size, col, track):
    f = ImageFont.truetype(f'{comp.FT}/NotoSerifSC-Black.otf', size); w = [f.getlength(c) for c in s]; x = CX - (sum(w) + track * (len(s) - 1)) / 2
    for c, k in zip(s, w): d.text((x, y), c, font=f, fill=col, anchor='lm'); x += k + track
def main(out):
    n = len(SEC); st = 360 / n; y, x = np.mgrid[0:H, 0:W].astype(np.float32); rr = np.hypot(x - CX, y - CY)
    a = (np.degrees(np.arctan2(x - CX, CY - y)) + 360 + st / 2) % 360; k = np.minimum((a / st).astype(int), n - 1); o = np.zeros((H, W, 3), np.float32)
    for i, (s, f) in enumerate(SEC): o[k == i] = np.clip(comp.frame(T0[s] + f, clean=True), 0, 1)[k == i]
    q = a % st; d = np.radians(np.minimum(q, st - q)) * rr; gold = np.array([.96, .86, .62], np.float32)
    m = np.clip(1.9 - d, 0, 1)[..., None] * .95; o = o * (1 - m) + gold * m                              # 瓣与瓣之间的金线
    ro = 236; sh = np.clip(1 - (rr - ro) / 46, 0, 1)[..., None] ** 2 * .55; o = o * np.where(rr[..., None] > ro, 1 - sh, 1)       # 中间那块压在上面的影子
    disc = np.clip(ro - rr + .5, 0, 1)[..., None]; g = np.clip(rr / ro, 0, 1)[..., None]; paper = np.array([.060, .085, .160], np.float32) * (1 - g ** 2) * 1.35 + np.array([.030, .042, .085], np.float32) * g ** 2; o = o * (1 - disc) + paper * disc
    for r0, w in ((ro, 5.0), (ro - 14, 1.6)):
        m = np.clip(w / 2 + .5 - np.abs(rr - r0), 0, 1)[..., None]; o = o * (1 - m) + gold * m
    im = Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)); S = 3; big = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(big)
    text(dr, '千万种圆', CY - 58, 94, (255, 246, 226, 255), 4); text(dr, '不如团圆', CY + 58, 94, (255, 206, 120, 255), 4)
    im.paste(big, (0, 0), big); im.save(out, quality=94, subsampling=0); print(out, os.path.getsize(out) // 1024, 'KB')
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '封面.jpg'))
