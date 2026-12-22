# 《千万种圆，不如团圆》渲染公共库（Blender 5.3 的 bpy 模块 + Cycles）
# 核心约定：每个镜头里都有同一个圆——圆心 (960, 590)、半径 400 像素（1920×1080）。
#   top 机位：从正上方往下看，圆躺在 z = z0 的水平面上，画面上方 = +Y。
#   front 机位：正对着看，圆立在 y = y0 的竖直面上，画面上方 = +Z。
import bpy, math, os, sys, random, time
import numpy as np
from mathutils import Vector, Matrix, Euler

W, H = 1920, 1080
CX, CY, RP = 960.0, 590.0, 400.0
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get('YUAN_ASSETS', os.path.join(HERE, 'assets'))
PH = os.path.join(ASSETS, 'ph')
TEX = os.path.join(ASSETS, 'tex')          # texgen.py 画出来的贴图
MUS = os.path.join(ASSETS, 'museum')       # 博物馆开放藏品照片
MB = os.path.join(ASSETS, 'misc')
os.makedirs(TEX, exist_ok=True)

# ---------------------------------------------------------------- 场景
def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed); np.random.seed(seed)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .03
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3
    c.transmission_bounces = 6; c.volume_bounces = 0; c.transparent_max_bounces = 12
    c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0
    c.blur_glossy = .5
    s.render.use_persistent_data = True
    s.render.resolution_x = W; s.render.resolution_y = H
    s.render.film_transparent = False
    s.view_settings.view_transform = 'Raw'
    w = bpy.data.worlds.new('w'); s.world = w
    w.use_nodes = True
    return s

def coll():
    return bpy.context.scene.collection

def link(o):
    coll().objects.link(o); return o

# ---------------------------------------------------------------- 锁圆机位
CAM = {}
def cam(kind='top', r=1.0, lens=85, z0=0.0, dof=None, fstop=2.8, rp=None, cy=None, roll=0, soft=None):
    """半径 r（场景单位）的圆，正好投成 (960,590) 处半径 400 像素。z0：圆所在的深度。
    soft=(离焦平面多远, 糊成多少像素)：按想要的虚化程度反算光圈，盖过 fstop。"""
    rp = rp or RP; cy = CY if cy is None else cy
    d = lens * r * W / (36.0 * rp)
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.sensor_width = 36
    cd.clip_start = d * .002; cd.clip_end = d * 200
    cd.shift_y = (cy - H / 2) / W
    o = link(bpy.data.objects.new('cam', cd))
    if kind == 'top':
        o.location = (0, 0, z0 + d); o.rotation_euler = (0, 0, roll)
    else:
        o.location = (0, z0 - d, 0); o.rotation_euler = (math.pi / 2, 0, 0)
    if soft:
        D, q = soft; L = lens / 1000; dof = dof or 0; s_ = d + dof; fstop = L * L * abs(D) / (s_ * abs(s_ + D)) / .036 * W / q
    if dof is not None:
        cd.dof.use_dof = True; cd.dof.focus_distance = d + dof; cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 7; cd.dof.aperture_rotation = .3
    bpy.context.scene.camera = o
    CAM.update(kind=kind, d=d, r=r, lens=lens, obj=o, z0=z0, u=r / rp)   # u：每像素多少场景单位
    return o

def move(N, roll=0., zoom=1.):
    """镜头里那点运动，圆始终不动。roll：俯拍时机位绕光轴慢慢转，共转多少度；
    zoom：正拍时一边后退一边换长焦（>1），圆的大小不变，背景在圆后面涨缩。"""
    o = CAM['obj']; cd = o.data; d0, L0, z0 = CAM['d'], CAM['lens'], CAM['z0']; fd, fs = cd.dof.focus_distance, cd.dof.aperture_fstop
    for f in range(-1, N + 1):
        u = (f + .5) / N - .5
        if roll:
            o.rotation_euler[2] = math.radians(roll * u); o.keyframe_insert('rotation_euler', index=2, frame=f)
        if zoom != 1:
            k = zoom ** u; d = d0 * k; cd.lens = L0 * k; cd.keyframe_insert('lens', frame=f)
            o.location = (0, 0, z0 + d) if CAM['kind'] == 'top' else (0, z0 - d, 0); o.keyframe_insert('location', frame=f)
            if cd.dof.use_dof: cd.dof.focus_distance = fd + d - d0; cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.aperture_fstop = fs * k; cd.dof.keyframe_insert('aperture_fstop', frame=f)

def px(x, y, depth=0.0):
    """屏幕像素 (x, y) 在离圆面 depth（朝镜头为正）的平面上对应的场景坐标。"""
    k = CAM['u'] * (CAM['d'] - depth) / CAM['d']
    a = (x - CX) * k; b = (CY - y) * k
    # 机位在圆心正前方，移轴只挪画面，所以圆心不随深度动
    if CAM['kind'] == 'top': return Vector((a, b, CAM['z0'] + depth))
    return Vector((a, CAM['z0'] - depth, b))

# ---------------------------------------------------------------- 节点小语言
class Sk:
    __slots__ = ('n', 's')
    def __init__(self, n, s): self.n = n; self.s = s
    def __add__(a, b): return a.n.math('ADD', a, b)
    __radd__ = __add__
    def __sub__(a, b): return a.n.math('SUBTRACT', a, b)
    def __rsub__(a, b): return a.n.math('SUBTRACT', b, a)
    def __mul__(a, b): return a.n.math('MULTIPLY', a, b)
    __rmul__ = __mul__
    def __truediv__(a, b): return a.n.math('DIVIDE', a, b)
    def __rtruediv__(a, b): return a.n.math('DIVIDE', b, a)
    def __pow__(a, b): return a.n.math('POWER', a, b)
    def __neg__(a): return a.n.math('MULTIPLY', a, -1)
    def sin(a): return a.n.math('SINE', a)
    def cos(a): return a.n.math('COSINE', a)
    def abs(a): return a.n.math('ABSOLUTE', a)
    def frac(a): return a.n.math('FRACT', a)
    def floor(a): return a.n.math('FLOOR', a)
    def sat(a): return a.n.math('ADD', a, 0, clamp=True)
    def gt(a, b): return a.n.math('GREATER_THAN', a, b)
    def lt(a, b): return a.n.math('LESS_THAN', a, b)
    def min(a, b): return a.n.math('MINIMUM', a, b)
    def max(a, b): return a.n.math('MAXIMUM', a, b)
    def step(a, lo, hi, c=0, d=1): return a.n.maprange(a, lo, hi, c, d, smooth=True)

class NT:
    def __init__(self, tree, clear=True):
        self.t = tree
        if clear: tree.nodes.clear()
    def node(self, typ, **p):
        n = self.t.nodes.new(typ)
        for k, v in p.items(): setattr(n, k, v)
        return n
    def put(self, val, sock):
        if val is None: return
        if isinstance(val, Sk): self.t.links.new(val.s, sock); return
        if isinstance(val, (tuple, list, np.ndarray)):
            v = list(val)
            try: n = len(sock.default_value)
            except TypeError: sock.default_value = v[0]; return
            if n == 4 and len(v) == 3: v = v + [1.0]
            sock.default_value = v[:n]
        else:
            try: sock.default_value = val
            except (TypeError, ValueError):
                n = len(sock.default_value); sock.default_value = [val] * 3 + ([1.0] if n == 4 else [])
    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.put(a, n.inputs[0])
        if b is not None: self.put(b, n.inputs[1])
        if c is not None: self.put(c, n.inputs[2])
        return Sk(self, n.outputs[0])
    def vm(self, op, a, b=None, scale=None):
        n = self.node('ShaderNodeVectorMath', operation=op)
        self.put(a, n.inputs[0])
        if b is not None: self.put(b, n.inputs[1])
        if scale is not None: self.put(scale, n.inputs[3])
        return Sk(self, n.outputs[1] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs[0])
    def co(self, kind='Object'):
        return Sk(self, self.node('ShaderNodeTexCoord').outputs[kind])
    def geo(self, out='Position'):
        return Sk(self, self.node('ShaderNodeNewGeometry').outputs[out])
    def info(self, out='Random'):
        return Sk(self, self.node('ShaderNodeObjectInfo').outputs[out])
    def attr(self, name, out='Color'):
        return Sk(self, self.node('ShaderNodeAttribute', attribute_name=name).outputs[out])
    def sep(self, v):
        n = self.node('ShaderNodeSeparateXYZ'); self.put(v, n.inputs[0])
        return [Sk(self, o) for o in n.outputs]
    def xyz(self, x=0, y=0, z=0):
        n = self.node('ShaderNodeCombineXYZ')
        for v, s in zip((x, y, z), n.inputs): self.put(v, s)
        return Sk(self, n.outputs[0])
    def map(self, v, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        n = self.node('ShaderNodeMapping'); self.put(v, n.inputs[0])
        if isinstance(scale, (int, float)): scale = (scale,) * 3
        self.put(loc, n.inputs[1]); self.put(rot, n.inputs[2]); self.put(scale, n.inputs[3])
        return Sk(self, n.outputs[0])
    def noise(self, v=None, scale=5, detail=4, rough=.5, dist=0, w=None, col=False, lac=2.0):
        n = self.node('ShaderNodeTexNoise', noise_dimensions='4D' if w is not None else '3D')
        if v is not None: self.put(v, n.inputs['Vector'])
        if w is not None: self.put(w, n.inputs['W'])
        self.put(scale, n.inputs['Scale']); self.put(detail, n.inputs['Detail'])
        self.put(rough, n.inputs['Roughness']); self.put(dist, n.inputs['Distortion']); self.put(lac, n.inputs['Lacunarity'])
        return Sk(self, n.outputs[1 if col else 0])
    def voro(self, v=None, scale=5, feature='F1', out='Distance', rand=1, w=None, metric='EUCLIDEAN'):
        n = self.node('ShaderNodeTexVoronoi', feature=feature, voronoi_dimensions='4D' if w is not None else '3D')
        if feature not in ('DISTANCE_TO_EDGE', 'N_SPHERE_RADIUS'): n.distance = metric
        if v is not None: self.put(v, n.inputs['Vector'])
        if w is not None: self.put(w, n.inputs['W'])
        self.put(scale, n.inputs['Scale']); self.put(rand, n.inputs['Randomness'])
        return Sk(self, n.outputs[out])
    def ramp(self, f, stops, interp='LINEAR'):
        n = self.node('ShaderNodeValToRGB'); cr = n.color_ramp; cr.interpolation = interp
        while len(cr.elements) < len(stops): cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
        for e, (p, c) in zip(cr.elements, stops):
            c = (c, c, c) if isinstance(c, (int, float)) else c
            e.color = (*c[:3], 1)
        self.put(f, n.inputs[0]); return Sk(self, n.outputs[0])
    def mix(self, a, b, f=.5, blend='MIX', clamp=False):
        n = self.node('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        n.clamp_result = clamp
        self.put(f, n.inputs[0]); self.put(a, n.inputs[6]); self.put(b, n.inputs[7])
        return Sk(self, n.outputs[2])
    def lerp(self, a, b, f):
        n = self.node('ShaderNodeMix', data_type='FLOAT')
        self.put(f, n.inputs[0]); self.put(a, n.inputs[2]); self.put(b, n.inputs[3])
        return Sk(self, n.outputs[0])
    def maprange(self, v, a, b, c=0, d=1, clamp=True, smooth=False):
        n = self.node('ShaderNodeMapRange', clamp=clamp, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        self.put(v, n.inputs[0])
        for i, x in enumerate((a, b, c, d)): self.put(x, n.inputs[i + 1])
        return Sk(self, n.outputs[0])
    def img(self, path, v=None, color=True, ext='REPEAT', proj='FLAT', alpha=False, blend=.2, interp='Linear'):
        im = bpy.data.images.load(path, check_existing=True)
        im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
        n = self.node('ShaderNodeTexImage', image=im, extension=ext, projection=proj, interpolation=interp)
        if proj == 'BOX': n.projection_blend = blend
        if v is not None: self.put(v, n.inputs[0])
        return Sk(self, n.outputs[1 if alpha else 0])
    def hsv(self, c, h=.5, s=1, v=1, f=1):
        n = self.node('ShaderNodeHueSaturation')
        for val, i in ((h, 0), (s, 1), (v, 2), (f, 3), (c, 4)): self.put(val, n.inputs[i])
        return Sk(self, n.outputs[0])
    def bw(self, c):
        n = self.node('ShaderNodeRGBToBW'); self.put(c, n.inputs[0]); return Sk(self, n.outputs[0])
    def bump(self, h, strength=1, dist=.01, normal=None):
        n = self.node('ShaderNodeBump'); self.put(strength, n.inputs['Strength']); self.put(dist, n.inputs['Distance'])
        self.put(h, n.inputs['Height'])
        if normal is not None: self.put(normal, n.inputs['Normal'])
        return Sk(self, n.outputs[0])
    def nmap(self, c, strength=1):
        n = self.node('ShaderNodeNormalMap'); self.put(strength, n.inputs[0]); self.put(c, n.inputs[1])
        return Sk(self, n.outputs[0])
    def fresnel(self, ior=1.45):
        n = self.node('ShaderNodeFresnel'); self.put(ior, n.inputs[0]); return Sk(self, n.outputs[0])
    def facing(self, blend=.5):
        n = self.node('ShaderNodeLayerWeight'); self.put(blend, n.inputs[0]); return Sk(self, n.outputs[1])
    P = dict(base='Base Color', metal='Metallic', rough='Roughness', ior='IOR', alpha='Alpha', normal='Normal',
             sss='Subsurface Weight', sssr='Subsurface Radius', ssss='Subsurface Scale', spec='Specular IOR Level',
             tint='Specular Tint', aniso='Anisotropic', arot='Anisotropic Rotation', tangent='Tangent',
             trans='Transmission Weight', coat='Coat Weight', coatr='Coat Roughness', coatn='Coat Normal', coatt='Coat Tint',
             sheen='Sheen Weight', sheenr='Sheen Roughness', sheent='Sheen Tint', emit='Emission Color', emits='Emission Strength',
             film='Thin Film Thickness', filmi='Thin Film IOR', drough='Diffuse Roughness')
    def bsdf(self, **k):
        n = self.node('ShaderNodeBsdfPrincipled')
        for a, v in k.items(): self.put(v, n.inputs[self.P[a]])
        return Sk(self, n.outputs[0])
    def emit(self, c, s=1):
        n = self.node('ShaderNodeEmission'); self.put(c, n.inputs[0]); self.put(s, n.inputs[1]); return Sk(self, n.outputs[0])
    def translucent(self, c, normal=None):
        n = self.node('ShaderNodeBsdfTranslucent'); self.put(c, n.inputs[0])
        if normal is not None: self.put(normal, n.inputs[1])
        return Sk(self, n.outputs[0])
    def transparent(self, c=(1, 1, 1)):
        n = self.node('ShaderNodeBsdfTransparent'); self.put(c, n.inputs[0]); return Sk(self, n.outputs[0])
    def mixs(self, a, b, f=.5):
        n = self.node('ShaderNodeMixShader'); self.put(f, n.inputs[0]); self.put(a, n.inputs[1]); self.put(b, n.inputs[2])
        return Sk(self, n.outputs[0])
    def adds(self, a, b):
        n = self.node('ShaderNodeAddShader'); self.put(a, n.inputs[0]); self.put(b, n.inputs[1]); return Sk(self, n.outputs[0])
    def raypath(self, out='Is Camera Ray'):
        return Sk(self, self.node('ShaderNodeLightPath').outputs[out])
    def out(self, surf=None, vol=None, disp=None):
        n = self.node('ShaderNodeOutputMaterial')
        if surf is not None: self.put(surf, n.inputs[0])
        if vol is not None: self.put(vol, n.inputs[1])
        if disp is not None: self.put(disp, n.inputs[2])
    # 极坐标：以物体原点为圆心，返回 (半径, 角度 0~1)
    def polar(self, v=None, plane='xy'):
        x, y, z = self.sep(v if v is not None else self.co())
        a, b = {'xy': (x, y), 'xz': (x, z)}[plane]
        r = self.math('SQRT', a * a + b * b)
        th = self.math('ARCTAN2', b, a) / (2 * math.pi) + .5
        return r, th

def mat(name, fn=None, **k):
    """mat('名字', base=…, rough=…) 或 mat('名字', lambda n: 着色器)。"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = NT(m.node_tree)
    n.out(fn(n) if fn else n.bsdf(**k))
    return m

def phmat(name, asset, scale=1.0, rot=0, bump=.02, nstr=1.0, tint=None, hue=.5, sat=1, val=1, rough=None, proj='BOX',
          coords='Object', metal=None, extra=None, rmul=1.0, spec=None, coat=0, coatr=.1):
    """Poly Haven 的 PBR 贴图材质，默认按物体坐标盒状投影，scale 是每单位重复几次。"""
    d = os.path.join(PH, asset)
    def f(n):
        v = n.map(n.co(coords), rot=(0, 0, rot), scale=scale)
        def tex(k, c=False):
            for x in ('jpg', 'png'):
                p = f'{d}/{k}.{x}'
                if os.path.exists(p): return n.img(p, v, color=c, proj=proj)
        c = tex('diff', True)
        if hue != .5 or sat != 1 or val != 1: c = n.hsv(c, hue, sat, val)
        if tint: c = n.mix(c, tint, 1, 'MULTIPLY')
        r = tex('rough'); r = .5 if r is None else r
        if rmul != 1.0 and isinstance(r, Sk): r = (r * rmul).sat()
        if rough is not None: r = rough
        h = tex('disp'); nn = None
        if h is not None and bump: nn = n.bump(h, nstr, bump)
        me = tex('metal')
        k = dict(base=c, rough=r, normal=nn)
        if metal is not None: k['metal'] = metal
        elif me is not None: k['metal'] = me
        if spec is not None: k['spec'] = spec
        if coat: k.update(coat=coat, coatr=coatr)
        if extra: k.update(extra(n, c, r))
        return n.bsdf(**k)
    return mat(name, f)

# ---------------------------------------------------------------- 几何
def mesh(name, v, f, m=None, smooth=True, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), uv=None):
    me = bpy.data.meshes.new(name)
    v = np.asarray(v, np.float32)
    if isinstance(f, np.ndarray) and f.ndim == 2:
        nl = f.shape[1]; nf = len(f)
        me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
        me.loops.add(nf * nl); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
        me.polygons.add(nf)
        me.polygons.foreach_set('loop_start', np.arange(0, nf * nl, nl, dtype=np.int32))
        me.polygons.foreach_set('loop_total', np.full(nf, nl, np.int32))
        me.update(calc_edges=True); me.validate()
    else:
        me.from_pydata(v.tolist(), [], [list(map(int, x)) for x in f]); me.update()
    if uv is not None:
        l = me.uv_layers.new(name='UVMap')
        idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', idx)
        l.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if m: me.materials.append(m)
    o = link(bpy.data.objects.new(name, me))
    o.location = loc; o.rotation_euler = rot
    o.scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    return o

def inst(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, name=None):
    """同一份网格的另一个摆放。"""
    n = bpy.data.objects.new(name or o.name + '_i', o.data)
    n.location = loc; n.rotation_euler = rot
    n.scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    return link(n)

def grid(nx, ny, x0=-1, x1=1, y0=-1, y1=1, z=None):
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys); Z = np.zeros_like(X) if z is None else (z(X, Y) if callable(z) else z)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(nx * ny).reshape(ny, nx)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    uv = np.stack([(X - x0) / (x1 - x0), (Y - y0) / (y1 - y0)], -1).reshape(-1, 2)
    return v, f, uv

def plane(name, size=10, m=None, loc=(0, 0, 0), rot=(0, 0, 0), sub=2, z=None):
    sx, sy = (size, size) if isinstance(size, (int, float)) else size
    v, f, uv = grid(sub, sub, -sx / 2, sx / 2, -sy / 2, sy / 2, z)
    return mesh(name, v, f, m, uv=uv, loc=loc, rot=rot, smooth=sub > 2)

def lathe(name, prof, m=None, n=192, a0=0, a1=2 * math.pi, fn=None, **k):
    """prof：[(r, z)…] 绕 z 轴转一圈。fn(r, th, z) 可以再改形状。"""
    p = np.asarray(prof, float); full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    th = np.linspace(a0, a1, n, endpoint=not full)
    Rr = np.repeat(p[:, :1], n, 1); Z = np.repeat(p[:, 1:2], n, 1); T = np.repeat(th[None], len(p), 0)
    if fn: Rr, T, Z = fn(Rr, T, Z)
    v = np.stack([Rr * np.cos(T), Rr * np.sin(T), Z], -1).reshape(-1, 3)
    i = np.arange(len(p) * n).reshape(len(p), n)
    j = np.roll(i, -1, 1) if full else i[:, 1:]
    a = i if full else i[:, :-1]
    f = np.stack([a[:-1], j[:-1], j[1:], a[1:]], -1).reshape(-1, 4)
    uv = np.stack([T / (2 * math.pi), np.repeat(np.linspace(0, 1, len(p))[:, None], n, 1)], -1).reshape(-1, 2)
    return mesh(name, v, f, m, uv=uv, **k)

def smoothprof(pts, n=12):
    """折线轮廓按 Catmull-Rom 变圆滑。"""
    P = np.asarray(pts, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(P) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
        o.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.vstack(o + [P[-2][None]])

def tube(name, pts, rad=.01, m=None, seg=10, closed=False, cap=True, **k):
    """沿折线扫一根管子；rad 可以是数或每点一个。"""
    P = np.asarray(pts, float); n = len(P); rad = np.broadcast_to(np.asarray(rad, float), (n,))
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    up = np.array([0, 0, 1.]) if abs(T[0] @ [0, 0, 1]) < .9 else np.array([1., 0, 0])
    N = np.zeros_like(P); a = np.cross(T[0], up); a /= np.linalg.norm(a); N[0] = a
    for i in range(1, n):
        a = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = a / (np.linalg.norm(a) + 1e-12)
    B = np.cross(T, N); th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    v = (P[:, None] + rad[:, None, None] * (np.cos(th)[None, :, None] * N[:, None] + np.sin(th)[None, :, None] * B[:, None])).reshape(-1, 3)
    i = np.arange(n * seg).reshape(n, seg); j = np.roll(i, -1, 1)
    if closed: f = np.stack([i, j, np.roll(j, -1, 0), np.roll(i, -1, 0)], -1).reshape(-1, 4)
    else: f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    f = f.tolist() if cap and not closed else f
    if cap and not closed: f += [i[0][::-1].tolist(), i[-1].tolist()]
    return mesh(name, v, f, m, **k)

def ring(name, r, rad, m=None, n=256, seg=16, z=0, **k):
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return tube(name, np.stack([r * np.cos(th), r * np.sin(th), np.full(n, z)], -1), rad, m, seg, closed=True, **k)

def box(name, size, m=None, bevel=0, **k):
    x, y, z = [s / 2 for s in size]
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh(name, v, f, m, smooth=False, **k)
    if bevel: bev(o, bevel)
    return o

def bev(o, w=.01, seg=3, ang=.6):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = ang
    for p in o.data.polygons: p.use_smooth = True
    return o

def ball(name, r=1, m=None, seg=64, **k):
    p = [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, seg // 2 + 1)]
    return lathe(name, p, m, seg, **k)

def append_ph(asset, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    """把 Poly Haven 的 .blend 模型接进来，挂在一个空物体下。"""
    p = f'{PH}/{asset}/{asset}.blend'
    with bpy.data.libraries.load(p, link=False) as (a, b): b.objects = a.objects
    e = link(bpy.data.objects.new(asset, None))
    for o in b.objects:
        if o is None or o.type not in ('MESH', 'EMPTY', 'CURVE'): continue
        link(o)
        if o.parent is None: o.parent = e
    e.location = loc; e.rotation_euler = rot
    e.scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    return e

# ---------------------------------------------------------------- 灯光
def world(color=(0, 0, 0), strength=1, hdri=None, rot=0, tilt=0, cam_color=None, sat=1):
    w = bpy.context.scene.world; n = NT(w.node_tree)
    o = n.node('ShaderNodeOutputWorld'); b = n.node('ShaderNodeBackground')
    if hdri:
        f = [x for x in os.listdir(f'{PH}/{hdri}') if x.endswith(('.hdr', '.exr'))][0]
        im = bpy.data.images.load(f'{PH}/{hdri}/{f}', check_existing=True)
        e = n.node('ShaderNodeTexEnvironment', image=im)
        n.put(n.map(n.co('Generated'), rot=(tilt, 0, rot)), e.inputs[0]); c = Sk(n, e.outputs[0])
        if sat != 1: c = n.hsv(c, s=sat)
        n.put(c, b.inputs[0])
    else: n.put(color, b.inputs[0])
    b.inputs[1].default_value = strength
    s = Sk(n, b.outputs[0])
    if cam_color is not None:
        b2 = n.node('ShaderNodeBackground'); n.put(cam_color, b2.inputs[0])
        s = n.mixs(s, Sk(n, b2.outputs[0]), n.raypath())
    n.put(s, o.inputs[0])

def kelvin(k):
    """色温 → 线性 RGB（亮度归一）。"""
    t = k / 100
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -.1332
    g = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.12 * (t - 60) ** -.0755
    b = 255 if t >= 66 else (0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04)
    c = [max(0, min(255, x)) / 255 for x in (r, g, b)]; c = [x ** 2.2 for x in c]
    l = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    return tuple(x / l for x in c)

def _light(typ, name, loc, energy, color, target, **k):
    l = bpy.data.lights.new(name, typ); l.energy = energy
    l.color = kelvin(color) if isinstance(color, (int, float)) else color
    for a, v in k.items(): setattr(l, a, v)
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
def area(loc, energy=100, size=1, color=(1, 1, 1), target=(0, 0, 0), size_y=None, spread=math.pi, name='area'):
    o = _light('AREA', name, loc, energy, color, target, size=size, spread=spread)
    if size_y: o.data.shape = 'RECTANGLE'; o.data.size_y = size_y
    return o
def sun(direction, strength=3, angle=.01, color=5500, name='sun'):
    d = Vector(direction)
    return _light('SUN', name, -d * 10, strength, color, (0, 0, 0), angle=angle)
def spot(loc, energy=100, color=(1, 1, 1), target=(0, 0, 0), size=.6, blend=.5, radius=.05, name='spot'):
    return _light('SPOT', name, loc, energy, color, target, spot_size=size, spot_blend=blend, shadow_soft_size=radius)
def point(loc, energy=50, color=(1, 1, 1), radius=.05, name='point'):
    return _light('POINT', name, loc, energy, color, None, shadow_soft_size=radius)

def lattice(name, w, h, nx, ny, t=.05, m=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """窗格子，挡在太阳前面打影子用。"""
    v, f = [], []
    def bar(x0, x1, y0, y1):
        i = len(v); v.extend([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]); f.append((i, i + 1, i + 2, i + 3))
    for i in range(nx + 1):
        x = -w / 2 + w * i / nx; bar(x - t / 2, x + t / 2, -h / 2, h / 2)
    for j in range(ny + 1):
        y = -h / 2 + h * j / ny; bar(-w / 2, w / 2, y - t / 2, y + t / 2)
    return mesh(name, v, f, m or mat('blk', base=(0, 0, 0), rough=1), smooth=False, loc=loc, rot=rot)

# ---------------------------------------------------------------- 出图
def render(path, spp=64, scale=1.0, frame=None, transparent=False):
    s = bpy.context.scene
    s.cycles.samples = spp
    s.render.resolution_percentage = int(round(scale * 100))
    s.render.film_transparent = transparent
    i = s.render.image_settings
    i.file_format = 'OPEN_EXR'; i.color_mode = 'RGBA' if transparent else 'RGB'; i.color_depth = '16'; i.exr_codec = 'ZIP'
    s.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True)
    return time.time() - t

# ---------------------------------------------------------------- 动画
def anim(o, path, fn, N, step=1):
    """逐帧打关键帧：fn(f) 返回该帧的值，f 从 -1 到 N（两头各多一帧，留给动态模糊）。"""
    for f in range(-1, N + 1, step):
        setattr(o, path, fn(f)); o.keyframe_insert(path, frame=f)

def anim_in(sock, fn, N):
    """给节点输入（着色器里的数）打关键帧。"""
    for f in range(-1, N + 1):
        sock.default_value = fn(f); sock.keyframe_insert('default_value', frame=f)

def blur(shutter=.5):
    r = bpy.context.scene.render
    r.use_motion_blur = True; r.motion_blur_shutter = shutter

def value(n, fn, N, name='v'):
    """着色器里一个会随时间变的数。"""
    v = n.node('ShaderNodeValue'); v.name = name
    for f in range(-1, N + 1):
        v.outputs[0].default_value = fn(f); v.outputs[0].keyframe_insert('default_value', frame=f)
    return Sk(n, v.outputs[0])

SC = {}
def shot(spp=24, scale=.8, **k):
    """登记一个镜头。函数名就是镜头名，参数 N 是这个镜头的帧数。"""
    def w(fn): SC[fn.__name__] = (fn, dict(spp=spp, scale=scale, **k)); return fn
    return w

def ease(x, a=0., b=1.):
    x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

def pad(p):
    """四周多渲 p 像素（圆的大小位置不变），合成时好在平面里转动、推近。"""
    c = CAM['obj'].data; w = W + 2 * p; c.shift_y = (CY - H / 2) / w; c.sensor_width = 36 * w / W
    r = bpy.context.scene.render; r.resolution_x = w; r.resolution_y = H + 2 * p
