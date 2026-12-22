#!/usr/bin/env python3
"""三维渲染的帧里找“麻点”：细线、小东西虚焦以后采样不够，降噪也抹不掉，留下一撮撮黑白点。
python3 工具/speck_check.py 帧目录 前缀 起:止[:步] 图.png [挑几处=24]
做法：3×3 中值滤波会抹掉、而且方向杂乱的东西，才算麻点；花纹和水波比三个像素宽，线条方向一致，都不算。
挑最厉害的几处抠出来放大拼图，自己看：水面的闪光、毛、金粉也会被挑出来，那些不用管。"""
import sys, os
import numpy as np, cv2
from multiprocessing import Pool
B = 24
def one(a):
    q = '%s/%s%04d.png' % a; f = a[2]
    if not os.path.exists(q): return []
    g = cv2.cvtColor(cv2.imread(q), cv2.COLOR_BGR2GRAY); h, w = g.shape; q = np.minimum(cv2.absdiff(g, cv2.medianBlur(g, 3)).astype('f4'), 40.); s = cv2.GaussianBlur(g.astype('f4'), (0, 0), 1.); dx, dy = cv2.Sobel(s, cv2.CV_32F, 1, 0), cv2.Sobel(s, cv2.CV_32F, 0, 1)
    m = lambda z: cv2.resize(z[:h//B*B, :w//B*B], (w//B, h//B), interpolation=cv2.INTER_AREA); xx, yy, xy = m(dx*dx), m(dy*dy), m(dx*dy); coh = np.sqrt((xx-yy)**2+4*xy**2)/(xx+yy+1e-3); r = m(q)*(1-coh)**1.5; o = []
    for _ in range(3): y, x = np.unravel_index(r.argmax(), r.shape); o.append((float(r[y, x]), f, int(x*B+B/2), int(y*B+B/2))); r[max(y-3, 0):y+4, max(x-3, 0):x+4] = 0
    return o
def main():
    d, p = sys.argv[1:3]; k = [int(v) for v in sys.argv[3].split(':')]; n = int(sys.argv[5]) if len(sys.argv) > 5 else 24; cv2.setNumThreads(1)
    with Pool(int(os.environ.get('JOBS', 3))) as P: R = sorted(sum(P.map(one, [(d, p, f) for f in range(k[0], k[1]+1, k[2] if len(k) > 2 else 1)], 8), []), reverse=True)
    K = []
    for r in R:          # 同一处接连几帧只留一张
        if all(abs(r[1]-q[1]) > 6 or np.hypot(r[2]-q[2], r[3]-q[3]) > 160 for q in K): K.append(r)
        if len(K) >= n: break
    I = []
    for v, f, x, y in K:
        im = cv2.copyMakeBorder(cv2.imread('%s/%s%04d.png' % (d, p, f)), 60, 60, 60, 60, cv2.BORDER_REPLICATE)[y:y+120, x:x+120]; im = cv2.resize(im, (240, 240), interpolation=cv2.INTER_NEAREST); cv2.putText(im, '%d %.1f' % (f, v), (4, 18), 0, .5, (0, 0, 0), 3); cv2.putText(im, '%d %.1f' % (f, v), (4, 18), 0, .5, (0, 255, 255), 1); I.append(im)
    I += [np.zeros((240, 240, 3), 'u1')]*(-len(I) % 8); cv2.imwrite(sys.argv[4], np.vstack([np.hstack(I[i:i+8]) for i in range(0, len(I), 8)])); print('\n'.join('第 %d 帧 (%d, %d)  %.2f' % (f, x, y, v) for v, f, x, y in K[:12]))
if __name__ == '__main__': main()
