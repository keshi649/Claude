"""成片自查。
  python3 check_film.py pops 文件或段号…      找单帧跳变（闪一下、跳一下）、黑帧、冻住的画面
  python3 check_film.py strip 文件 时刻 张数    从某一刻起逐帧拼成长条，看动得顺不顺
  python3 check_film.py sheet 文件 起 止 列数   每秒一帧的总览
  python3 check_film.py sync 成片.mp4          量声画对得齐不齐
"""
import os
import subprocess
import sys
import numpy as np
import cv2
from concurrent.futures import ProcessPoolExecutor

BUILD = os.environ["BUILD"]


def frames(path, w, h, ss=None, dur=None, fps=None, gray=False):
    c = ["ffmpeg", "-v", "error"] + (["-ss", f"{ss:.4f}"] if ss is not None else []) + (["-t", f"{dur:.4f}"] if dur else []) + ["-i", path]
    vf = (f"fps={fps}," if fps else "") + f"scale={w}:{h}:flags=area"
    c += ["-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray" if gray else "bgr24", "-threads", "1", "-"]
    raw = subprocess.run(c, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape((-1, h, w) if gray else (-1, h, w, 3))


def pops(a):
    """每帧和前一帧差多少；比前后几帧都大得多的，就是跳了一下"""
    path, off = a
    f = frames(path, 216, 384).astype(np.float32)
    d = np.abs(np.diff(f, axis=0)).mean((1, 2, 3))
    # 分块看：小范围的闪烁平均到全图就看不见了
    g = np.abs(np.diff(f, axis=0)).mean(3).reshape(len(f) - 1, 16, 24, 9, 24).mean((2, 4))
    out = []
    for i in range(2, len(d) - 2):
        near = np.median(np.r_[d[max(0, i - 5):i], d[i + 1:i + 6]])
        nb = np.median(np.concatenate([g[max(0, i - 5):i], g[i + 1:i + 6]]), 0)
        ex = (g[i] - nb).max()
        if d[i] > near * 2.5 + .8 or ex > 34:
            y, x = np.unravel_index(np.argmax(g[i] - nb), nb.shape)
            out.append((off + (i + 1) / 60, float(d[i]), float(near), float(ex), int(x * 120 + 60), int(y * 120 + 60)))
    m = f.mean((1, 2, 3))
    return path, out, float(m.min()), float(m.max()), int((d < 1e-6).sum())


def main():
    cmd, *a = sys.argv[1:]
    if cmd == "pops":
        jobs = [(p, 0.0) if os.path.exists(p) else (f"{BUILD}/seg/{int(p):03d}.mkv", int(p) * 2.0) for p in a]
        with ProcessPoolExecutor(4) as ex:
            for p, o, lo, hi, still in ex.map(pops, jobs):
                print(f"{os.path.basename(p)}  亮度 {lo:.0f}~{hi:.0f}  完全不动的帧 {still}  跳变 {len(o)}")
                for q in o:
                    print("    %.3fs  差 %.1f（附近 %.1f）  局部 %.0f @ (%d, %d)" % q)
    if cmd == "strip":
        t, n = float(a[1]), int(a[2])
        cols = int(a[3]) if len(a) > 3 else 8
        w = 1800 // cols
        f = frames(a[0], w, w * 16 // 9, t, n / 60 + .001)[:n]
        f = list(f) + [np.zeros_like(f[0])] * (-len(f) % cols)
        cv2.imwrite(f"{BUILD}/strip.png", np.vstack([np.hstack(f[i:i + cols]) for i in range(0, len(f), cols)]))
    if cmd == "sheet":
        t0, t1, cols = float(a[1]), float(a[2]), int(a[3])
        w = 1800 // cols
        f = [x.copy() for x in frames(a[0], w, w * 16 // 9, t0, t1 - t0, 1)]
        for i, x in enumerate(f):
            cv2.putText(x, f"{t0 + i:.0f}s", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(x, f"{t0 + i:.0f}s", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (90, 220, 255), 1, cv2.LINE_AA)
        f += [np.zeros_like(f[0])] * (-len(f) % cols)
        cv2.imwrite(f"{BUILD}/sheet.png", np.vstack([np.hstack(f[i:i + cols]) for i in range(0, len(f), cols)]))
    if cmd == "sync":
        sync(a[0])


def sync(path):
    """拿几句话的头一个字来量：画面上第一次出现一个橙色的整字，和声音里这个音第一次响，差多少毫秒"""
    import score as K
    sr = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    for lid, box in (("hello", (90, 690, 260, 870)), ("iam", (90, 820, 260, 970)), ("deaf", (100, 690, 260, 880)), ("hear", (100, 170, 216, 326)), ("ask", (110, 790, 236, 946))):
        s = K.BY_ID[lid]["syls"][0]
        f = frames(path, 540, 960, s.t - .3, .7)[:, box[1] // 2:box[3] // 2, box[0] // 2:box[2] // 2].astype(np.float32)
        d = np.abs(f[..., 2] - f[..., 0])
        k = np.flatnonzero((d > 90).sum((1, 2)) > 500)          # 光标带着辉光也就三百来个像素，整字都在七百以上
        tv = (np.ceil((s.t - .3) * 60) + k[0]) / 60 if len(k) else np.nan
        i0 = int((s.t - .12) * sr)
        y = x[i0:i0 + int(.3 * sr)]
        # 用这个音自己的频率附近的能量找起音
        w = 480
        e = np.array([np.abs(np.dot(y[i:i + w] * np.hanning(w), np.exp(-2j * np.pi * 440 * 2 ** ((s.f0 - 69) / 12) * np.arange(w) / sr))) for i in range(0, len(y) - w, 48)])
        j = np.flatnonzero(e > e[:40].max() * 2 + .15 * e.max())
        ta = s.t - .12 + (j[0] * 48 + w / 2) / sr if len(j) else np.nan
        print(f"{lid}  谱上 {s.t:.3f}s  画面 {tv:.3f}s  声音 {ta:.3f}s  画面比声音晚 {(tv - ta) * 1000:+.0f} ms")


if __name__ == "__main__":
    main()
