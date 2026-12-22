# 小怪羊年造型的参考图：原来的 12×8 方块身子 + 金色弯羊角 + 头顶一撮白羊毛
from PIL import Image, ImageDraw
import math
rows = ["..oooooooo..", "..o#oooo#o..", "oooooooooooo", "oooooooooooo", "..oooooooo..", "..oooooooo..", "..o.o..o.o..", "..o.o..o.o.."]
s = 58; W, H = 1024, 768; SS = 3
im = Image.new("RGB", (W * SS, H * SS), "#F4F1EC"); d = ImageDraw.Draw(im)
R = lambda x0, y0, x1, y1, c: d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=c)
ox, oy = (W - 12 * s) // 2, 210
for y, r in enumerate(rows):
    for x, c in enumerate(r):
        if c != ".": R(ox + x * s, oy + y * s, ox + (x + 1) * s, oy + (y + 1) * s, "#D07A55" if c == "o" else "#171312")
# 眼睛改成竖着的一格，像原来的小怪
# 角：从头顶两角长出来往外、往下卷的螺旋
def horn(cx, cy, sgn):
    pts = []
    for i in range(121):
        a = i / 120; th = -math.pi / 2 + a * math.pi * 1.75; r = 78 * (1 - .62 * a)
        pts.append((cx + sgn * (math.cos(th) * r + 6), cy + math.sin(th) * r, 27 * (1 - .72 * a)))
    for x, y, w in pts: d.ellipse([(x - w) * SS, (y - w) * SS, (x + w) * SS, (y + w) * SS], fill="#E8B23A")
    for i in range(8, 116, 13):
        x, y, w = pts[i]; x2, y2, _ = pts[min(i + 1, 120)]; a = math.atan2(y2 - y, x2 - x) + math.pi / 2
        d.line([((x + math.cos(a) * w) * SS, (y + math.sin(a) * w) * SS), ((x - math.cos(a) * w) * SS, (y - math.sin(a) * w) * SS)], fill="#B57F1E", width=5 * SS)
horn(ox + 2 * s + 4, oy + 66, -1); horn(ox + 10 * s - 4, oy + 66, 1)
# 白羊毛：几个圆团
for x, y, r in [(-62, 4, 40), (-22, -18, 48), (26, -18, 48), (64, 4, 40), (0, 10, 44)]:
    d.ellipse([(W / 2 + x - r) * SS, (oy - 14 + y - r) * SS, (W / 2 + x + r) * SS, (oy - 14 + y + r) * SS], fill="#FFFFFF")
for x, y, r in [(-62, 4, 40), (-22, -18, 48), (26, -18, 48), (64, 4, 40)]:
    d.arc([(W / 2 + x - r) * SS, (oy - 14 + y - r) * SS, (W / 2 + x + r) * SS, (oy - 14 + y + r) * SS], 200, 330, fill="#DCD6CC", width=4 * SS)
im.resize((W, H), Image.LANCZOS).save("work/ref_horn.png")
