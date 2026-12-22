"""逐帧找"只闪一帧"的坏帧、忽然的跳变、停住不动的帧。拼图和抽帧都看不出来的毛病（切点漏出上一个镜头、某一帧少画了东西）靠它找。
做法：每帧缩到 240 宽，量和前一帧、隔一帧的平均差（0~255）。坏帧 = 跟前后两帧都差很多，而前后两帧彼此很像。
跳变 = 比前后 13 帧的中位数大 3 倍以上，应该都是硬切或撞击，对着镜头表看一眼。
用法：python3 工具/blip_check.py 成片.mp4        （分段渲染时可以把几个片段按顺序都写上，当成一条量）
要 numpy、ffmpeg。45 秒的 1080p 约 20 秒。《一颗火星，唤醒三千年》：0 处坏帧，跳变都在硬切上。"""
import subprocess
import sys

import numpy as np

F, fps = [], 30.0
for f in sys.argv[1:]:
    w, h, r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                              '-of', 'csv=p=0', f], capture_output=True, text=True, check=True).stdout.strip().split(',')[:3]
    a, b = map(int, r.split('/')); fps = a / b; W = 240; H = 2 * round(W * int(h) / int(w) / 2)
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True, check=True).stdout
    F.append(np.frombuffer(b, np.uint8).reshape(-1, H, W, 3))
n = sum(len(x) for x in F); A = np.concatenate(F)
d1, d2, L = np.zeros(n), np.zeros(n), np.zeros(n)
for i in range(n):
    x = A[i].astype(np.float32); L[i] = x.mean()
    if i > 0: d1[i] = np.abs(x - A[i - 1]).mean()
    if i > 1: d2[i] = np.abs(x - A[i - 2]).mean()
s = lambda i: f'{i / fps:.2f}'
print(f'{n} 帧，{n / fps:.2f} 秒；平均亮度 {L.mean():.0f}，最暗 {L.min():.0f}（{s(L.argmin())} 秒），最亮 {L.max():.0f}（{s(L.argmax())} 秒）')
bad = [i for i in range(1, n - 1) if min(d1[i], d1[i + 1]) > 6 and d2[i + 1] < .55 * min(d1[i], d1[i + 1])]
print(f'只闪一帧的：{len(bad)} 处')
for i in bad: print(f'  {s(i)} 秒（第 {i} 帧）和前一帧差 {d1[i]:.1f}、和后一帧差 {d1[i + 1]:.1f}，前后两帧只差 {d2[i + 1]:.1f}')
m = [np.median(d1[max(0, i - 6):i + 7]) for i in range(n)]
print('跳变（应该都是硬切或撞击）：', '  '.join(f'{s(i)}({d1[i]:.0f})' for i in range(1, n) if d1[i] > 14 and d1[i] > 3.2 * m[i]) or '没有')
z = [i for i in range(1, n) if d1[i] < .25]
print(f'几乎没动的帧：{len(z)}', [float(s(i)) for i in z[:20]])
