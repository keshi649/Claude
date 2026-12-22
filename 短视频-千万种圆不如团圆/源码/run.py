# 渲染镜头：python run.py [--f 0,5,11 | --f all] [--spp 16] [--scale .35] [--out 目录] 镜头…
# 场景在 sc_*.py 里，一个函数一个镜头。出线性 EXR，冲印在 comp.py。
import sys, os, glob, time, argparse, traceback, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, bpy
from timeline import DUR
# 机位的运动：(俯拍转多少度, 正拍变焦多少倍)。圆不动，动的是圆以外的世界
MOVE = dict(lantern=(0, 1.16), drum=(2.2, 1), clay=(2.0, 1), fish=(2.4, 1), mirror=(2.4, 1), bi=(0, 1), lacquer=(2.2, 1), lotus=(2.2, 1), roundel=(2.4, 1), tile=(0, 1.22), umbrella=(-2.0, 1), fan=(1.8, 1), coin=(2.6, 1), bowl=(2.2, 1),
            ink=(1.0, 1), harvest=(2.2, 1), wheel=(0, 1.05), steamer=(1.8, 1), tangyuan=(1.8, 1), tea=(1.8, 1), orange=(1.8, 1), bike=(0, 1.10), clock=(0, 1.12), toy=(0, 1.10), table=(3.0, 1))
# 布景和光都不动的，只渲一帧、四周多渲几像素，转动留给合成（lib.pad / comp.turn）
STILL = dict(hotpot=24, mooncake=24, dumpling=24)
ap = argparse.ArgumentParser()
ap.add_argument('names', nargs='+'); ap.add_argument('--f', default='mid'); ap.add_argument('--spp', type=int); ap.add_argument('--scale', type=float)
ap.add_argument('--out', default=os.environ.get('YUAN_OUT', 'out')); ap.add_argument('--redo', action='store_true'); ap.add_argument('--no-denoise', action='store_true')
a = ap.parse_args()
for p in sorted(glob.glob(os.path.join(lib.HERE, 'sc_*.py'))): importlib.import_module(os.path.basename(p)[:-3])
names = list(lib.SC) if a.names == ['all'] else a.names
for n in names:
    fn, o = lib.SC[n]; N = o.get('n') or (1 if n in STILL else DUR[n.split('_')[0]])
    fr = {'mid': [N // 2], 'all': range(N)}.get(a.f) or [int(x) for x in a.f.split(',')]
    d = f'{a.out}/{n}'; os.makedirs(d, exist_ok=True)
    todo = [f for f in fr if a.redo or not os.path.exists(f'{d}/{f:04d}.exr')]
    if not todo: continue
    t = time.time()
    try:
        s = lib.reset(); upd = fn(N)
        if n in STILL: lib.pad(STILL[n])
        elif n in MOVE: lib.move(N, *MOVE[n])
        tb = time.time() - t
        if a.no_denoise: s.cycles.use_denoising = False
        ts = []
        for f in todo:
            s.frame_set(f)
            if upd: upd(f)
            p = f'{d}/{f:04d}.exr'
            ts.append(lib.render(p[:-4] + '.part.exr', a.spp or o['spp'], a.scale or o['scale'], transparent=o.get('alpha', False)))
            os.replace(p[:-4] + '.part.exr', p)
            if len(todo) > 6: print(f'{n} {f} {ts[-1]:.1f}s', flush=True)
        print(f'[{n}] 搭景 {tb:.1f}s，{len(todo)} 帧，每帧 {sum(ts)/len(ts):.1f}s', flush=True)
    except Exception:
        traceback.print_exc(); print('失败', n, flush=True)
