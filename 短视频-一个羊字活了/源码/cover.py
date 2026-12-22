"""封面：封面机位的静帧（COVER=1 渲的第 512 帧）+ 片名。片名放在横向正中，主页按 3:4 从中间裁也看得全。
python cover.py 帧目录 工作目录 封面.jpg [检查图.png]      检查图：主页格子的样子（中间 3:4，缩到 270×360）"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from post import Post
from glyph import glyph
from patterns import polys
W, H = 1920, 1080
def raster(ch, font, x, y, size, m):
    for q in polys(glyph(ch, font, 14, 1.)): cv2.fillPoly(m, [np.round(np.c_[x+np.array(r.coords)[:, 0]*size, y-np.array(r.coords)[:, 1]*size]*16).astype('i4') for r in [q.exterior]+list(q.interiors)], 255, cv2.LINE_AA, 4)
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def main():
    d, work, out = sys.argv[1:4]; a = Post(d, work).frame(512).astype('f4')/255; ma = work+'/fonts/ma-shan-zheng-400.ttf'
    # 顶上压暗一点，托住字
    yy = np.linspace(0, 1, H)[:, None, None]; a = a*(1-.42*np.clip(1-yy/.46, 0, 1)**.8)
    m = np.zeros((H, W), 'u1'); r = np.zeros((H, W), 'u1')
    for ch, x, y, s, t in (('羊', 706, 206, 296, r), ('字', 900, 210, 166, m), ('活', 1074, 210, 178, m), ('了', 1238, 212, 160, m)): raster(ch, ma, x, y, s, t)
    k = np.clip(m.astype('f4')+r, 0, 255)/255; sh = np.clip(blur(k, 16)*1.5+blur(k, 5)*.9, 0, .92)[..., None]; a = a*(1-sh)+sh*np.array([.10, .02, .05])
    g = np.linspace(0, 1, H)[:, None, None]*np.array([-.25, -.45, -.10])+np.array([.86, 1.02, 1.05]); f = (m/255.)[..., None]; a = a*(1-f)+f*np.clip(g, 0, 1)
    f = (r/255.)[..., None]; e = np.clip(blur(r/255., 26)*1.2, 0, 1)[..., None]*.55; a = 1-(1-a)*(1-e*np.array([.05, .16, .95])); a = a*(1-f)+f*np.array([.16, .20, .95])
    a = (np.clip(a, 0, 1)*255).astype('u1'); cv2.imwrite(out, a, [cv2.IMWRITE_JPEG_QUALITY, 93])
    if len(sys.argv) > 4: c = a[:, (W-H*3//4)//2:(W+H*3//4)//2]; cv2.imwrite(sys.argv[4], np.hstack([cv2.resize(a, (640, 360), interpolation=cv2.INTER_AREA), cv2.resize(c, (270, 360), interpolation=cv2.INTER_AREA)]))
if __name__ == '__main__': main()
