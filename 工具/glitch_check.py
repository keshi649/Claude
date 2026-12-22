#!/usr/bin/env python3
"""查同一个镜头里有没有坏帧：某一帧和前后都差得特别多（渲坏、闪一下、串了别的镜头），或者好几帧一模一样（漏渲、卡住）。
用法：python3 工具/glitch_check.py 成片.mp4 --timeline 源码/timeline.py（读 T0、DUR、ORDER、FPS）
缩到 320×180 比相邻帧的平均差。每镜打印中位数和最大值；“突”= 这一帧到前后两帧的差都超过中位数的 3 倍，而前后两帧之间差得不多。"""
import sys, subprocess, importlib.util, numpy as np
sys.dont_write_bytecode = True; a = sys.argv[1:]; W, H = 320, 180
s = importlib.util.spec_from_file_location('tl', a[a.index('--timeline') + 1]); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
b = subprocess.run(['ffmpeg', '-v', 'error', '-i', a[0], '-vf', f'scale={W}:{H}:flags=area', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
F = np.frombuffer(b, np.uint8).reshape(-1, H, W, 3).astype(np.float32); print(f'{len(F)} 帧'); bad = 0
for n in m.ORDER:
    t0, d = m.T0[n], m.DUR[n]; f = F[t0:t0 + d]; q = np.abs(np.diff(f, axis=0)).mean((1, 2, 3)); md = float(np.median(q)); note = []
    for i in range(1, d - 1):
        if q[i - 1] > 3 * md + .3 and q[i] > 3 * md + .3 and np.abs(f[i + 1] - f[i - 1]).mean() < .6 * min(q[i - 1], q[i]): note.append(f'第 {i} 帧突（{(t0 + i) / m.FPS:.2f} 秒）')
    same = [i + 1 for i in range(d - 1) if q[i] < .02]
    if same: note.append(f'{len(same)} 帧和前一帧一样（{same[0]}…）')
    if q.max() > max(6 * md, 3): note.append(f'第 {int(q.argmax()) + 1} 帧跳变（亮灯、敲击这类动作是正常的，别的要看）')
    bad += len(note); print(f'{n:9s} {t0 / m.FPS:6.2f}s {d:3d} 帧  中位 {md:5.2f}  最大 {q.max():6.2f} @{int(q.argmax()) + 1}  {"；".join(note)}')
print(f'要看的 {bad} 处')
