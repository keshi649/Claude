#!/usr/bin/env python3
"""列出画面里以某点为圆心的每一圈边在哪个半径（盘子、锅、藻井这类有好几圈边的，circle_check.py 会认错圈）。
用法：python3 工具/ring_check.py 图或EXR[@起角-止角] … [--cx 960 --cy 590 --r 400]
按 1920 宽算。每个半径上把整圈（或只取一段角度，0 度朝右、顺时针）的亮度变化平均，列出最明显的几圈；括号里是比周围强几倍。"""
import sys, os, argparse, numpy as np, cv2
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import circle_check as cc
ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('--cx', type=float, default=960); ap.add_argument('--cy', type=float, default=590); ap.add_argument('--r', type=float, default=400); a = ap.parse_args()
th = np.linspace(0, 2 * np.pi, 1440, endpoint=False); rr = np.arange(a.r - 70, a.r + 70, .5)
for p in a.files:
    p, _, ar = p.partition('@'); lo, hi = (float(x) for x in ar.split('-')) if ar else (0, 360); im = cc.load(p); k = im.shape[1] / 1920; t = th[(np.degrees(th) >= lo) & (np.degrees(th) < hi)]
    X = ((a.cx + rr[None] * np.cos(t)[:, None]) * k - .5).astype(np.float32); Y = ((a.cy + rr[None] * np.sin(t)[:, None]) * k - .5).astype(np.float32)
    S = cv2.remap(im, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(np.nan,) * 3); G = np.nanmean(np.abs(np.diff(S, axis=1)).sum(2), 0); R = rr[:-1] + .25; m = np.median(G)
    q = [i for i in range(4, len(G) - 4) if G[i] == G[i - 4:i + 5].max() and G[i] > 1.6 * m]; q = sorted(sorted(q, key=lambda i: -G[i])[:6]); near = min((abs(R[i] - a.r) for i in q), default=99)
    print(f"{'/'.join(p.split('/')[-2:]):28s} 离 {a.r:.0f} 最近差 {near:4.1f}   " + '  '.join(f'{R[i]:.1f}({G[i] / m:.1f})' for i in q))
