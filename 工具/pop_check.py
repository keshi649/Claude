#!/usr/bin/env python3
"""逐帧渲染的片子里找“一帧之间突然变一块”的地方：东西冒出来、消失、变亮变暗。整幅的平均值看不出来的（jump_check.py 会漏），用它找。
做法：相邻两帧先按光流对齐（镜头和主角的移动就抵消了），剩下的差分成 16×9 块；哪一块在这一帧变得多、前后各三帧都不怎么变，就记一笔。
快动作（过门、急转镜头、溅水、该换材质的地方）光流跟不上，也会报出来，所以要看图：每处一行四格，依次是前两帧、这一帧、后一帧。
用法：python3 工具/pop_check.py 帧目录 [前缀=f] [图.png] [看几处=12]     600 帧约一分钟"""
import sys, os, re
import numpy as np, cv2
from multiprocessing import Pool
W, H = 480, 270
def rd(d, pre, k): return cv2.resize(cv2.imread('%s/%s%04d.png' % (d, pre, k)), (W, H), interpolation=cv2.INTER_AREA)
def pair(q):
    d, pre, i = q; cv2.setNumThreads(1); a, b = rd(d, pre, i-1), rd(d, pre, i); y, x = np.mgrid[0:H, 0:W].astype('f4')
    fl = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), None)
    w = cv2.remap(b, x+fl[..., 0], y+fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype('f4')-a
    return np.abs(cv2.resize(cv2.GaussianBlur(w, (0, 0), 3), (16, 9), interpolation=cv2.INTER_AREA)).max(2)
def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    d = sys.argv[1]; pre = sys.argv[2] if len(sys.argv) > 2 else 'f'; out = sys.argv[3] if len(sys.argv) > 3 else None; n = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    fs = sorted(int(m.group(1)) for m in (re.fullmatch(pre+r'(\d+)\.png', q) for q in os.listdir(d)) if m); F = [f for f in fs if f-1 in set(fs)]
    with Pool(max(1, (os.cpu_count() or 2)-1)) as p: M = np.array(p.map(pair, [(d, pre, f) for f in F], chunksize=8))
    R = []
    for i, f in enumerate(F):
        nb = [j for j in range(max(i-3, 0), min(i+4, len(F))) if j != i]; r = M[i]-1.5*M[nb].max(0); R.append((float(np.clip(r, 0, None).sum()), int((r > 4).sum()), float(r.max()), f))
    R.sort(reverse=True); s = np.array([q[0] for q in R]); print('共 %d 对相邻帧；突出量的中位数 %.0f，九成位 %.0f' % (len(F), np.median(s), np.percentile(s, 90)))
    for v, c, m, f in R[:n]: print('  %d → %d（%.2f 秒）：突出的块 %d，合计 %.0f，最大 %.0f' % (f-1, f, f/24, c, v, m))
    if out:
        S = set(fs); rows = []
        for v, c, m, f in R[:n]:
            row = []
            for k in range(f-2, f+2): a = rd(d, pre, k) if k in S else np.zeros((H, W, 3), 'u1'); cv2.putText(a, str(k), (6, 22), 0, .7, (0, 0, 255) if k == f else (0, 255, 255), 2); row.append(a)
            rows.append(np.hstack(row))
        cv2.imwrite(out, np.vstack(rows)); print('图：'+out)
if __name__ == '__main__': main()
