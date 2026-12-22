"""把成片拼成大图通看：每张只放 12 帧，横屏每帧 800 像素宽（竖屏 400），左上角标时刻。
review.sh 每秒 1 帧、每张 24 帧，看节奏和构图够用；接缝、重影、飘着的硬边在小图里看不出来，成片定稿前用这个再看一遍。
用法：python3 工具/bigsheet.py 成片.mp4 输出目录 [每秒几帧，默认 3.33] [从第几秒] [到第几秒]
输出 b00.jpg、b01.jpg …（45 秒的横屏片子 13 张）。依赖 ffmpeg、numpy、Pillow。"""
import os, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw

f, out = sys.argv[1:3]
rate = float(sys.argv[3]) if len(sys.argv) > 3 else 10 / 3
p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "default=nw=1", f], capture_output=True, text=True, check=True).stdout
v = dict(x.split("=", 1) for x in p.split()); w, h = int(v["width"]), int(v["height"]); n, d = map(int, v["r_frame_rate"].split("/")); fps = n / d
a = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
b = float(sys.argv[5]) if len(sys.argv) > 5 else float(v["duration"])
step = max(1, round(fps / rate)); W = 800 if w > h else 400; H = round(W * h / w / 2) * 2; cols, per = (3, 12) if w > h else (6, 12)
os.makedirs(out, exist_ok=True)
raw = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", f, "-vf", f"select='not(mod(n\\,{step}))',scale={W}:{H}:flags=area", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
i, page = 0, 0
while True:
    fr = []
    while len(fr) < per:
        buf = raw.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        im = Image.fromarray(np.frombuffer(buf, np.uint8).reshape(H, W, 3)); g = ImageDraw.Draw(im); s = f"{a + i * step / fps:.2f}"
        g.text((9, 7), s, fill=(0, 0, 0)); g.text((8, 6), s, fill=(255, 255, 0)); fr.append(im); i += 1
    if not fr:
        break
    rows = (len(fr) + cols - 1) // cols; sheet = Image.new("RGB", (cols * W + (cols - 1) * 4, rows * (H + 4)))
    for k, im in enumerate(fr):
        sheet.paste(im, ((k % cols) * (W + 4), (k // cols) * (H + 4)))
    sheet.save(os.path.join(out, f"b{page:02d}.jpg"), quality=88); page += 1
print(f"{i} 帧，{page} 张，在 {out}")
