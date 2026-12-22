#!/usr/bin/env python3
"""切点对拍：每个切镜头的时刻，声音里最近的一次起音差多少毫秒。
用法：python 工具/beat_check.py 音频或成片 秒,秒,秒…    或   … --timeline 源码/timeline.py（读 T0、ORDER、FPS）
起音取频谱通量的峰，时间分辨率约 3 毫秒。差在 ±20 毫秒以内看不出来；正数 = 声音晚于画面。"""
import sys, subprocess, importlib.util, numpy as np
from scipy import signal
a = sys.argv[1:]; SR = 48000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a[0], '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
if '--timeline' in a:
    s = importlib.util.spec_from_file_location('tl', a[a.index('--timeline') + 1]); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); C = [(n, m.T0[n] / m.FPS) for n in m.ORDER if m.T0[n] > 0]
else: C = [(t, float(t)) for t in a[1].split(',')]
H, W = 128, 512; f, t, S = signal.stft(x, SR, 'hann', W, W - H, boundary='zeros'); L = np.log1p(200 * np.abs(S)); fl = np.maximum(np.diff(L, axis=1), 0).sum(0); t = t[1:]; med = np.median(fl); bad = 0; D = []
for n, c in C:
    k = np.where(np.abs(t - c) < .06)[0]; p = k[fl[k].argmax()]; d = (t[p] - c) * 1000; s = fl[p] / med; D.append(d); w = abs(d) > 20 or s < 3; bad += w; print(f'{n:10s} {c:6.2f}s  {d:+6.1f} 毫秒  强度 {s:5.1f}{"   ← 看一下" if w else ""}')
print(f'{len(C)} 刀，平均 {np.mean(D):+.1f}，最大 {max(map(abs, D)):.1f} 毫秒，要看的 {bad} 处')
