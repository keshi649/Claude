# 预览：python sheet.py 输出.jpg [--w 960] [--col 3] [--ring] 镜头[:帧] …   把渲染好的 EXR 冲印后拼成一张
import sys, os, glob, argparse, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
from grades import G
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('names', nargs='+'); ap.add_argument('--w', type=int, default=960); ap.add_argument('--col', type=int, default=2)
ap.add_argument('--ring', action='store_true'); ap.add_argument('--dir', default=os.environ.get('YUAN_OUT', 'out'))
a = ap.parse_args(); T = []
for s in a.names:
    n, _, f = s.partition(':'); ps = [f'{a.dir}/{n}/{int(f):04d}.exr'] if f else sorted(p for p in glob.glob(f'{a.dir}/{n}/*.exr') if 'part' not in p)
    for p in ps:
        if not os.path.exists(p): print('没有', p); continue
        c = look.unpad(look.read(p))[0]; im = look.grade(c, **G.get(n, {}))
        im = cv2.resize(im, (a.w, a.w * 9 // 16), interpolation=cv2.INTER_AREA if im.shape[1] > a.w else cv2.INTER_CUBIC)
        im = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8).copy()
        if a.ring: cv2.circle(im, (int(960 * a.w / 1920), int(590 * a.w / 1920)), int(400 * a.w / 1920), (255, 0, 255), 1, cv2.LINE_AA)
        cv2.putText(im, f'{n} {os.path.basename(p)[:4]}', (8, 20), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); T.append(im)
while len(T) % a.col: T.append(np.zeros_like(T[0]))
cv2.imwrite(a.out, np.vstack([np.hstack(T[i:i + a.col]) for i in range(0, len(T), a.col)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
