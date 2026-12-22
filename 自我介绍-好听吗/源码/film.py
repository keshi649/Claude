"""总装与渲染。
  python3 film.py still 12.3 45.6 …         出静帧到 build/still_*.png
  python3 film.py sheet 起 止 张数 [列数]     连续帧拼成一张图
  python3 film.py render [起 止]              按两秒一段并行渲染到 build/seg/，已有的段跳过
  python3 film.py clip 起 止 输出.mp4         出一小段带声音的样片
"""
import os
import subprocess
import sys
import time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from gfx import *
import score as K
from score import T, DUR


def scene(t):
    """每一刻归哪一幕管"""
    if t < T(23, 7.5):
        from act1 import act1 as f
    elif t < T(35):
        from act2 import act2 as f
    elif t < T(51, 13):
        from act3 import act3 as f
    else:
        from act4 import act4 as f
    return f(t)


def raw(t):
    """没做后期的线性画面，给"代码拼出画面"那一场用"""
    return scene(t)[0].b[..., :3]


FPS = 60
SEG = 120                                                    # 每段多少帧
FRAMES = int(round(DUR * FPS))
SHUTTER = .62                                                # 快门开着的时间，占一帧的多少


def blur_steps(t):
    """镜头甩得快的时候，一帧里多拍几次再平均，才有真的拖影"""
    v = 0.0
    if T(23, 7.5) <= t < T(35):
        from act2 import speed
        v = speed(t)
    elif T(51, 13) <= t < T(53, 2):
        from act4 import speed
        v = speed(t)
    return int(np.clip(np.ceil(v * SHUTTER / 8.0), 1, 14))


def frame(t, blur=True):
    n = blur_steps(t) if blur else 1
    cv, fin = scene(t)
    if n > 1:
        for k in range(1, n):
            cv.b += scene(t + k / n * SHUTTER / FPS)[0].b
        cv.b /= n
    return cv.finish(seed=int(round(t * FPS)), **fin)


def _seg(i):
    """渲染第 i 段，先写临时文件，写完再改名"""
    out = f"{BUILD}/seg/{i:03d}.mkv"
    tmp = f"{BUILD}/seg/{i:03d}.tmp.mkv"
    t0 = time.time()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "7", "-pix_fmt", "yuv444p",
                          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-threads", "1", tmp], stdin=subprocess.PIPE)
    for f in range(i * SEG, min(FRAMES, (i + 1) * SEG)):
        p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f"第 {i} 段编码失败")
    os.replace(tmp, out)
    return i, time.time() - t0


def render(t0=0.0, t1=DUR):
    os.makedirs(f"{BUILD}/seg", exist_ok=True)
    a, b = int(t0 * FPS) // SEG, int(np.ceil(min(FRAMES, t1 * FPS) / SEG))
    todo = [i for i in range(a, b) if not os.path.exists(f"{BUILD}/seg/{i:03d}.mkv")]
    s = time.time()
    with ProcessPoolExecutor(4) as ex:
        for n, (i, dt) in enumerate(ex.map(_seg, todo), 1):
            e = time.time() - s
            print(f"第 {i} 段 {dt:.0f}s   {n}/{len(todo)}   已用 {e:.0f}s，还要约 {e / n * (len(todo) - n):.0f}s", flush=True)


def _still(a):
    t, w = a
    t0 = time.time()
    im = frame(t)[..., ::-1]
    dt = time.time() - t0
    return (im if w == W else cv2.resize(im, (w, w * H // W), interpolation=cv2.INTER_AREA)), dt


def label(im, s):
    im = im.copy()
    cv2.putText(im, s, (9, 23), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, s, (9, 23), cv2.FONT_HERSHEY_SIMPLEX, .55, (90, 220, 255), 1, cv2.LINE_AA)
    return im


def segs(ids):
    os.makedirs(f"{BUILD}/seg", exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        for i, dt in ex.map(_seg, ids):
            print(f"第 {i} 段 {dt:.0f}s", flush=True)


def clip(t0, t1, out, w=W):
    ts = np.arange(int(t0 * FPS), int(t1 * FPS)) / FPS
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{w * H // W}", "-r", str(FPS), "-i", "-", "-ss", str(ts[0]), "-t", str(len(ts) / FPS), "-i", f"{BUILD}/mix.wav",
                          "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for im, _ in ex.map(_still, [(float(t), w) for t in ts], chunksize=4):
            p.stdin.write(np.ascontiguousarray(im).tobytes())
    p.stdin.close()
    p.wait()


def main():
    cmd, *a = sys.argv[1:]
    if cmd == "render":
        render(*map(float, a))
    if cmd == "segs":
        segs([int(x) for x in a])
    if cmd == "clip":
        clip(float(a[0]), float(a[1]), a[2], *map(int, a[3:]))
    if cmd == "still":
        ts = [float(x) for x in a]
        with ProcessPoolExecutor(4) as ex:
            for t, (im, dt) in zip(ts, ex.map(_still, [(t, W) for t in ts])):
                cv2.imwrite(f"{BUILD}/still_{t:.2f}.png", im)
                print(f"{t:.2f}  {dt:.2f}s")
    if cmd == "sheet":
        t0, t1, n = float(a[0]), float(a[1]), int(a[2])
        cols = int(a[3]) if len(a) > 3 else 6
        w = 1800 // cols
        ts = np.linspace(t0, t1, n)
        with ProcessPoolExecutor(4) as ex:
            r = list(ex.map(_still, [(float(t), w) for t in ts]))
        ims = [label(im, f"{t:.2f} b{t / K.BAR:.2f}") for t, (im, _) in zip(ts, r)]
        while len(ims) % cols:
            ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(f"{BUILD}/sheet.png", np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
        print(f"平均每帧 {np.mean([d for _, d in r]):.2f}s")


if __name__ == "__main__":
    main()
