"""把水墨小羊（t = 1.3 秒的姿势）正着拍一张，给“墨流成羊”当目标。python ink_lamb.py 工作目录"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, cv2
import bl, tl, film, lamb_mats as LM
from lamb_bl import Lamb
from tex_ink import BX, BY, T1
W = sys.argv[1]; sc = bl.reset(); L = Lamb(W+'/lamb.npz', 'ink', mats={**LM.common(), **LM.ink()}); s = tl.run.state(T1, film.extra(T1)); L.pose(s['P'], None, 0., s['bell']); L.root.location = (s['x'], film.YG, .012); L.root.rotation_euler = (-np.pi/2, 0, 0); L.root.scale = (1, .012, 1)
for k, o in L.p.items():
    if k[:3] in ('cor', 'bel', 'slo', 'loo', 'gli'): o.hide_render = True
cam = bl.camera(50, None); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2*BX; cam.location = (0, 0, 10); bl.world(lambda t: t.emit((1, 1, 1), 1.)); bl.quality(1386, 24, 3, blur=0, look_='None'); sc.render.resolution_y = int(1386*BY/BX); sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; bl.shot(W+'/_il.png')
a = cv2.imread(W+'/_il.png', -1).astype('f4')/255; d = a[..., 3]*(1-a[..., :3].mean(-1)); cv2.imwrite(W+'/tex/ink_lamb.png', (np.clip(d*1.05, 0, 1)*255).astype('u1')); print('墨羊', a.shape, d.max())
