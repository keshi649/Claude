"""封面：五种材质的同一个小怪切成竖条拼起来，缝是烧过去的火线。
先出底图：node render.js --query "test=cover&ov=0" --stills 0,1,2,3,4 --dir out/cover --scale 1
再拼：python cover.py out/cover ../封面.jpg"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
D, OUT = sys.argv[1], sys.argv[2]; W, H = 1920, 1080; S = 2
im = [np.asarray(Image.open(f"{D}/t{k:02d}.00.png").convert("RGB"), dtype=np.float32) / 255 for k in range(5)]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.random.default_rng(5)
CUT = [712, 846, 1027, 1149]; SL = .16  # 切口在画面中线的位置（正中 810 像素里五条都看得到，又不切到眼睛）、倾斜
def jag(k): R = np.random.default_rng(40 + k); Y = np.arange(H); return sum(A * np.interp(Y, np.arange(-1, H // st + 3) * st, R.normal(size=H // st + 4)) for st, A in ((97, 7), (41, 5), (17, 3.2), (7, 1.7), (3, .8)))[:, None].astype(np.float32)
d = [xx - (c - (yy - H / 2) * SL + jag(k)) for k, c in enumerate(CUT)]
y = im[0].copy()
for k in range(4): a = np.clip(d[k] + .5, 0, 1)[..., None]; y = y * (1 - a) + im[k + 1] * a
g = np.zeros((H, W, 3), np.float32)
for k in range(4): # 火线：白热的芯 + 橙色的晕；两边烤焦一点
    q = np.abs(d[k]); y *= (1 - .55 * np.exp(-(q / 16) ** 2))[..., None]
    for w, c, a in ((2.6, (1, .95, .75), 1.5), (9, (1, .55, .12), .9), (34, (1, .26, .03), .34)): g += np.exp(-(q / w) ** 2)[..., None] * np.array(c, np.float32) * a
sp = Image.new("RGB", (W, H)); dr = ImageDraw.Draw(sp)
for _ in range(420): # 从火线上飞出来的火星
    k = r.integers(4); Y = r.random() * H; X = CUT[k] - (Y - H / 2) * SL + r.normal(0, 60); L = r.uniform(3, 22); an = r.normal(-1.1, .5); v = r.random() ** 2; dr.line([X, Y, X + L * np.cos(an), Y + L * np.sin(an)], fill=(255, int(120 + 120 * v), int(30 + 120 * v)), width=int(r.integers(1, 4)))
sp = np.asarray(sp, np.float32) / 255 + 1.3 * np.asarray(sp.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
y = 1 - (1 - np.clip(y, 0, 1)) * np.exp(-(g * .9 + sp * .9)); sh = np.clip((yy - 590) / 230, 0, 1) ** .8; y *= (1 - .86 * sh)[..., None]; y[..., 2] *= 1 - .1 * sh
# 标题：居中，两行，落在正中 3:4 里
B = "/tmp/_kai.ttf" if not os.environ.get("KAI") else os.environ["KAI"]
f = TTFont(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts/kai.woff2")); f.flavor = None; f.save(B)
def line(txt, size, cy, gap):
    F = ImageFont.truetype(B, size * S); m = Image.new("L", (W * S, H * S)); q = ImageDraw.Draw(m); w = [q.textbbox((0, 0), c, font=F) for c in txt]; tot = sum(b[2] - b[0] for b in w) + gap * S * (len(txt) - 1); x = W * S / 2 - tot / 2
    for c, b in zip(txt, w): h0 = b[3] - b[1]; q.text((x - b[0], cy * S - size * S * .56), c, font=F, fill=255); x += b[2] - b[0] + gap * S
    return m.resize((W, H), Image.LANCZOS)
M = [line("一颗火星", 146, 748, 22), line("唤醒三千年", 160, 908, 4)]; m = Image.new("L", (W, H))
for q in M: m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(q)))
a = np.asarray(m, np.float32)[..., None] / 255; out = np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), np.float32)[..., None] / 255; glow = np.asarray(m.filter(ImageFilter.GaussianBlur(26)), np.float32)[..., None] / 255
y = y * (1 - .88 * out); y = 1 - (1 - y) * (1 - np.clip(glow * np.array([1, .42, .08], np.float32) * .75, 0, 1)); y = y * (1 - .88 * out * (1 - a))
v = np.clip((yy - 670) / 310, 0, 1)[..., None]; c = np.array([1, .97, .86], np.float32) * (1 - v) + np.array([1, .80, .40], np.float32) * v; y = y * (1 - a) + c * a
o = Image.fromarray((np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)); o.save(OUT, quality=93, subsampling=0); o.crop((555, 0, 1365, 1080)).resize((270, 360), Image.LANCZOS).save(f"{D}/thumb.png"); bb = m.getbbox(); print("字的范围", bb, "正中 3:4 是 555~1365")
