# 从用户给的 12×8 像素小怪画一张干净的参考图（白底、大色块）
from PIL import Image, ImageDraw
rows = ["..oooooooo..", "..o#oooo#o..", "oooooooooooo", "oooooooooooo", "..oooooooo..", "..oooooooo..", "..o.o..o.o..", "..o.o..o.o.."]
s = 56; W, H = 1024, 768
im = Image.new("RGB", (W, H), "#F4F1EC"); d = ImageDraw.Draw(im)
ox, oy = (W - 12 * s) // 2, (H - 8 * s) // 2
for y, r in enumerate(rows):
    for x, c in enumerate(r):
        if c != ".": d.rectangle([ox + x * s, oy + y * s, ox + (x + 1) * s - 1, oy + (y + 1) * s - 1], fill="#CB7C5E" if c == "o" else "#171312")
im.save("work/ref_pixel.png")
