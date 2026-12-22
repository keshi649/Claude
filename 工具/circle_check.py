#!/usr/bin/env python3
"""量画面里的圆：圆心和半径离目标差多少像素（同一个圆贯穿全片的"圆形匹配剪辑"用）。

用法：python3 工具/circle_check.py 图或EXR… [--cx 960 --cy 590 --r 400] [--tol 40]
每张图沿 720 个方向取一条径向亮度，在目标半径上下 tol 像素里找最陡的一处，
再用 RANSAC 拟合圆。输出：圆心偏移 dx dy、半径差 dr（都按 1920 宽算）、多少方向落在这个圆上。
落点比例低于两成的，说明那个镜头的圆边太虚或太乱，要用眼睛再看一遍。
"""
import sys, argparse, numpy as np, cv2

def load(p):
    if p.endswith('.exr'):
        import OpenEXR
        c = OpenEXR.File(p).parts[0].channels; a = c.get('RGBA') or c.get('RGB')
        a = np.asarray(a.pixels, np.float32)[..., :3] if a is not None else np.stack([np.asarray(c[k].pixels, np.float32) for k in 'RGB'], -1)
        h, w = a.shape[:2]; q = w / h
        if abs(q - 16 / 9) > .004:                                   # 留过边的渲染，裁回 16:9
            m = (1920 - 1080 * q) / (2 * (q - 1)); k = w / (1920 + 2 * m); m = int(round(m * k)); a = a[m:h - m, m:w - m]
        a = np.maximum(a, 0); return a / (a + .18)
    return cv2.imread(p)[..., ::-1].astype(np.float32) / 255

def fit(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); s = np.linalg.lstsq(A, b, rcond=None)[0]; return s[0], s[1], np.sqrt(max(s[2] + s[0] ** 2 + s[1] ** 2, 0))

def measure(im, cx=960, cy=590, r=400, tol=40, n=720, seed=0):
    h, w = im.shape[:2]; k = w / 1920; im = cv2.GaussianBlur(im, (0, 0), max(1.0 * k, .5)); th = np.linspace(0, 2 * np.pi, n, endpoint=False); rr = np.arange(r - tol, r + tol + .01, .5)
    X = ((cx + rr[None] * np.cos(th)[:, None]) * k - .5).astype(np.float32); Y = ((cy + rr[None] * np.sin(th)[:, None]) * k - .5).astype(np.float32); S = cv2.remap(im, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(-1, -1, -1))
    d = 3; G = np.abs(S[:, 2 * d:] - S[:, :-2 * d]).sum(2); G[(S[:, 2 * d:].min(2) < 0) | (S[:, :-2 * d].min(2) < 0)] = 0; rc = rr[d:-d]; C = []
    for i in range(n):                                               # 每个方向最多留三个局部峰
        g = G[i]; pk = [j for j in range(1, len(g) - 1) if g[j] >= g[j - 1] and g[j] > g[j + 1] and g[j] > .05]; pk.sort(key=lambda j: -g[j])
        for j in pk[:3]: C.append((i, cx + rc[j] * np.cos(th[i]), cy + rc[j] * np.sin(th[i]), g[j]))
    if len(C) < 30: return None
    C = np.array(C); P = C[:, 1:3]; rng = np.random.default_rng(seed); best = None
    for _ in range(1500):
        q = P[rng.choice(len(P), 3, replace=False)]; x, y, R = fit(q)
        if abs(x - cx) > tol or abs(y - cy) > tol or abs(R - r) > tol: continue
        e = np.abs(np.hypot(P[:, 0] - x, P[:, 1] - y) - R) < 2.0; s = len(np.unique(C[e, 0])) + .02 * C[e, 3].sum()
        if best is None or s > best[0]: best = (s, e)
    if best is None: return None
    e = best[1]
    for _ in range(3): x, y, R = fit(P[e]); e = np.abs(np.hypot(P[:, 0] - x, P[:, 1] - y) - R) < 2.0
    return x - cx, y - cy, R - r, len(np.unique(C[e, 0])) / n

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('--cx', type=float, default=960); ap.add_argument('--cy', type=float, default=590); ap.add_argument('--r', type=float, default=400); ap.add_argument('--tol', type=float, default=40)
    a = ap.parse_args(); print(' dx     dy     dr    落点   文件')
    for f in a.files:
        m = measure(load(f), a.cx, a.cy, a.r, a.tol); print('  —— 找不到圆 ——          ' + f if m is None else f'{m[0]:+5.1f}  {m[1]:+5.1f}  {m[2]:+5.1f}  {m[3]*100:4.0f}%   {f}')
