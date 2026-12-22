"""眼睛表：算出每一帧小羊的眼睛在画面哪里，从渲好的帧里抠出来拼成一张图。
花瓣、纸片哪一帧糊在眼睛上，眨眼对不对，一眼就能看出来（逐帧翻或者看缩略图都会漏）。
WORK=工作目录 python eyes.py 帧目录[,备用帧目录] 图.png 起 止 [一行几格=32]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); W = os.environ['WORK']
import numpy as np, cv2
import film, kit, tl
D = np.load(W+'/lamb.npz'); E = [D['eyeR'][:3], D['eyeL'][:3]]
C = kit.Cam.__new__(kit.Cam); C.run = tl.run; C.f = tl.pch([(t, *v) for t, v in film.CAM])          # 只要镜头的公式，不进 Blender 场景
def cam(t):
    p, tg, lens, fs, roll = C.at(t, None); q = t-max((a for a in tl.run.lands if a <= t), default=-9.); dz = -.020*np.exp(-11*q)*np.sin(34*q)*(t > 2.); w = np.array([np.sin(t*1.9+.4)+.5*np.sin(t*4.3), 0, np.sin(t*2.3)+.5*np.sin(t*5.1+1.)])*.010          # 和 kit.Cam.key 里的手持晃动一致
    p, tg = p+w+[0, 0, dz], np.array(tg)+[0, 0, dz*.7]+w*.4; fw = tg-p; fw /= np.linalg.norm(fw); r = np.cross(fw, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, fw); c, s = np.cos(roll), np.sin(roll); return p, fw, r*c+u*s, u*c-r*s, lens
def proj(P, t, w=1440):
    """世界坐标 → 画面里的 (x, y)，和离镜头多远"""
    p, fw, r, u, lens = cam(t); d = np.asarray(P, float)-p; z = d@fw; k = lens/36*w; return w/2+k*(d@r)/z, w*9/32-k*(d@u)/z, z
def eye(t):
    """离镜头近的那只眼睛的世界坐标（3.6 秒以前小羊还躺在纸上，不准）"""
    s = tl.run.state(t, film.extra(t)); H = np.array(s['P']['head']); Q = [(H@np.r_[e, 1.])[:3]+[s['x'], 0, float(s['z'])] for e in E]; p = cam(t)[0]; return min(Q, key=lambda q: np.linalg.norm(q-p))
if __name__ == '__main__':
    dirs, out, a0, a1 = sys.argv[1].split(','), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); n = int(sys.argv[5]) if len(sys.argv) > 5 else 32; c = 58; I = []
    for f in range(a0, a1+1):
        b = np.zeros((c, c, 3), 'u1'); a = next((q for q in (cv2.imread('%s/f%04d.png' % (d, f)) for d in dirs) if q is not None), None)
        if a is not None:
            x, y, z = proj(eye(f/tl.FPS), f/tl.FPS, a.shape[1]); h = int(np.clip(300/z, 20, 52)*a.shape[1]/1440); a = cv2.copyMakeBorder(a, 80, 80, 80, 80, cv2.BORDER_CONSTANT); x, y = int(x)+80, int(y)+80; q = a[max(y-h, 0):y+h, max(x-h, 0):x+h]
            if q.size: b = cv2.resize(q, (c, c), interpolation=cv2.INTER_AREA)
        cv2.putText(b, str(f), (2, 10), 0, .36, (0, 0, 255), 1); I.append(b)
    I += [np.zeros((c, c, 3), 'u1')]*(-len(I) % n); cv2.imwrite(out, np.vstack([np.hstack(I[k:k+n]) for k in range(0, len(I), n)]))
