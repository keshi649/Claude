#!/usr/bin/env python3
"""三维片逐帧降噪以后会不会“冒泡”（平的地方一闪一闪）。
python3 工具/flicker_check.py 帧目录 前缀 起,起,… [连着几帧=5] [图.png]
做法：把前一帧、后一帧按光流对齐到中间这一帧，看中间这帧比两边的平均多出来多少。
镜头和东西在动不算（对齐掉了），多出来的才是闪。只在平的地方量，边缘对不齐会误报。
参考：闪的中位数 < 1（满分 255）看不出来；> 2 肉眼能看见一层东西在爬。"""
import sys, os
import numpy as np, cv2
def load(d, p, f): a = cv2.imread('%s/%s%04d.png' % (d, p, f)); return None if a is None else cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA)
def warp(src, flow): h, w = flow.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype('f4'); return cv2.remap(src, x+flow[..., 0], y+flow[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
def main():
    d, p = sys.argv[1:3]; S = [int(q) for q in sys.argv[3].split(',')]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 5; pic = sys.argv[5] if len(sys.argv) > 5 else None; V = []; cv2.setNumThreads(1)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for s in S:
        A = [load(d, p, f) for f in range(s, s+n)]
        if any(a is None for a in A): print(s, '缺帧，跳过'); continue
        G = [cv2.cvtColor(a, cv2.COLOR_BGR2GRAY) for a in A]; R = []; M = []
        for k in range(1, n-1):
            w = [warp(A[j], dis.calc(G[k], G[j], None)).astype('f4') for j in (k-1, k+1)]; e = np.abs(A[k].astype('f4')-(w[0]+w[1])/2).mean(2); g = cv2.GaussianBlur(G[k], (0, 0), 1.5).astype('f4')
            edge = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)); ok = (edge < 14) & (np.abs(w[0]-w[1]).mean(2) < 12); ok[:12] = ok[-12:] = False; ok[:, :12] = ok[:, -12:] = False; R.append(e); M.append(ok)
        e = np.concatenate([r[m] for r, m in zip(R, M)]); print('%4d~%d  平的地方占 %2d%%  闪 中位 %.2f  九成 %.2f  九九 %.2f %s' % (s, s+n-1, 100*np.mean(M), np.median(e), np.percentile(e, 90), np.percentile(e, 99), '← 看得见' if np.median(e) > 2 else ''), flush=True)
        V.append(np.hstack([cv2.resize(A[1], (640, 360)), cv2.cvtColor(np.clip(cv2.resize(R[0]*M[0], (640, 360))*20, 0, 255).astype('u1'), cv2.COLOR_GRAY2BGR)]))
    if pic and V: cv2.imwrite(pic, np.vstack(V))
if __name__ == '__main__': main()
