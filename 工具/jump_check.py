"""查逐帧渲染的图有没有突然跳光、跳色（分批渲染时最容易出：灯的位置、随机种子按“这一批的帧”算，接缝处就会跳）。
做法：每帧缩成 96×54，算整幅的平均亮度和颜色，跟前后两帧连成的直线比；偏得多、又比邻近几帧的正常起伏大得多，就记下来。
用法：python3 工具/jump_check.py 帧目录 [前缀=f] [接缝帧号,接缝帧号…]     给了接缝就再单独打印接缝处的差"""
import sys, os, re
import numpy as np, cv2
from multiprocessing.pool import ThreadPool
d = sys.argv[1]; pre = sys.argv[2] if len(sys.argv) > 2 else 'f'; cuts = [int(q) for q in sys.argv[3].split(',')] if len(sys.argv) > 3 else []
fs = sorted(int(m.group(1)) for m in (re.fullmatch(pre+r'(\d+)\.png', n) for n in os.listdir(d)) if m)
def one(f): a = cv2.imread('%s/%s%04d.png' % (d, pre, f)); return cv2.resize(a, (96, 54), interpolation=cv2.INTER_AREA).astype('f4').reshape(-1, 3).mean(0)
with ThreadPool(4) as p: M = np.array(p.map(one, fs))
st = np.diff(M, axis=0); n = np.abs(st).max(1)                       # 相邻两帧差多少（0~255）
out = []
for i in range(1, len(fs)-2):
    nb = np.r_[n[max(0, i-4):i], n[i+1:i+5]]; base = np.median(nb); jump = np.abs(st[i]-(st[i-1]+st[i+1])/2).max()
    if jump > 2.2 and n[i] > 3*max(base, .6): out.append((fs[i], fs[i+1], n[i], base))
print('共 %d 帧；突然跳的 %d 处' % (len(fs), len(out)))
for a, b, x, base in out: print('  %d → %d（%.2f 秒）：差 %.1f，邻近平常 %.1f' % (a, b, b/24, x, base))
for c in cuts:
    if c in fs and fs.index(c) > 0: i = fs.index(c)-1; print('  接缝 %d：差 %.1f，前后各是 %.1f、%.1f' % (c, n[i], n[max(i-1, 0)], n[min(i+1, len(n)-1)]))
