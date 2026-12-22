"""Blender 小工具：节点树写法、材质、灯、相机、渲染设置"""
import math, os
import bpy
import numpy as np

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; return sc

# ---------- 节点树：用函数式写法拼 ----------
class T:
    def __init__(s, nt): s.nt = nt; s.k = 0
    def n(s, typ, ins=(), out=0, **props):
        nd = s.nt.nodes.new(typ); s.k += 1; nd.location = ((s.k % 12)*180, -(s.k//12)*220)
        for a, b in props.items(): setattr(nd, a, b)
        it = ins.items() if isinstance(ins, dict) else enumerate(ins)
        for k, v in it: s.set(nd.inputs[k], v)
        return nd if out is None else nd.outputs[out]
    def set(s, sock, v):
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock); return
        if sock.type == 'RGBA' and hasattr(v, '__len__') and len(v) == 3: v = (*v, 1)
        if sock.type == 'VECTOR' and not hasattr(v, '__len__'): v = (v, v, v)
        sock.default_value = v
    def m(s, op, a, b=None, c=None, clamp=False): return s.n('ShaderNodeMath', [x for x in (a, b, c) if x is not None], operation=op, use_clamp=clamp)
    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def vm(s, op, a, b=None, out=0): return s.n('ShaderNodeVectorMath', [x for x in (a, b) if x is not None], out=out, operation=op)
    def scale(s, a, k): nd = s.n('ShaderNodeVectorMath', [a], out=None, operation='SCALE'); s.set(nd.inputs['Scale'], k); return nd.outputs[0]
    def mix(s, f, a, b):
        nd = s.n('ShaderNodeMix', out=None, data_type='RGBA'); s.set(nd.inputs[0], f); s.set(nd.inputs[6], a); s.set(nd.inputs[7], b); return nd.outputs[2]
    def mixc(s, mode, f, a, b):
        nd = s.n('ShaderNodeMix', out=None, data_type='RGBA', blend_type=mode); s.set(nd.inputs[0], f); s.set(nd.inputs[6], a); s.set(nd.inputs[7], b); return nd.outputs[2]
    def ss(s, x, lo, hi, a=0., b=1.):       # smoothstep
        nd = s.n('ShaderNodeMapRange', out=None, interpolation_type='SMOOTHSTEP'); 
        for k, v in enumerate((x, lo, hi, a, b)): s.set(nd.inputs[k], v)
        return nd.outputs[0]
    def lin(s, x, lo, hi, a=0., b=1.):
        nd = s.n('ShaderNodeMapRange', out=None, clamp=True)
        for k, v in enumerate((x, lo, hi, a, b)): s.set(nd.inputs[k], v)
        return nd.outputs[0]
    def attr(s, name, kind='Fac'): return s.n('ShaderNodeAttribute', out=None, attribute_name=name).outputs[kind]
    def ramp(s, f, stops, interp='LINEAR'):
        nd = s.n('ShaderNodeValToRGB', [f], out=None); cr = nd.color_ramp; cr.interpolation = interp
        while len(cr.elements) < len(stops): cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, stops): e.position = p; e.color = (*c, 1) if len(c) == 3 else c
        return nd.outputs[0]
    def noise(s, vec=None, scale=5., detail=2., rough=.5, dist=0., out=0, dims='3D', w=None):
        nd = s.n('ShaderNodeTexNoise', out=None, noise_dimensions=dims)
        for k, v in (('Vector', vec), ('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', dist), ('W', w)):
            if v is not None and k in nd.inputs: s.set(nd.inputs[k], v)
        return nd.outputs[out]
    def voro(s, vec=None, scale=5., feature='F1', out='Distance', rnd=1.):
        nd = s.n('ShaderNodeTexVoronoi', out=None, feature=feature)
        for k, v in (('Vector', vec), ('Scale', scale), ('Randomness', rnd)):
            if v is not None: s.set(nd.inputs[k], v)
        return nd.outputs[out]
    def img(s, image, vec=None, ext='REPEAT', interp='Linear', out=0, cs=None):
        im = image if isinstance(image, bpy.types.Image) else bpy.data.images.load(os.path.abspath(image), check_existing=True)
        if cs: im.colorspace_settings.name = cs
        nd = s.n('ShaderNodeTexImage', out=None, image=im, extension=ext, interpolation=interp)
        if vec is not None: s.set(nd.inputs[0], vec)
        return nd.outputs[out]
    def coord(s, which='Object', obj=None):
        nd = s.n('ShaderNodeTexCoord', out=None)
        if obj: nd.object = obj
        return nd.outputs[which]
    def xyz(s, v): nd = s.n('ShaderNodeSeparateXYZ', [v], out=None); return nd.outputs[0], nd.outputs[1], nd.outputs[2]
    def vec(s, x=0., y=0., z=0.): return s.n('ShaderNodeCombineXYZ', [x, y, z])
    def bump(s, h, dist=.01, strength=1., normal=None):
        nd = s.n('ShaderNodeBump', out=None); s.set(nd.inputs['Height'], h); s.set(nd.inputs['Distance'], dist); s.set(nd.inputs['Strength'], strength)
        if normal is not None: s.set(nd.inputs['Normal'], normal)
        return nd.outputs[0]
    def bsdf(s, col, rough=.5, normal=None, **k):
        nd = s.n('ShaderNodeBsdfPrincipled', out=None); s.set(nd.inputs['Base Color'], col); s.set(nd.inputs['Roughness'], rough)
        if normal is not None: s.set(nd.inputs['Normal'], normal)
        for a, b in k.items(): s.set(nd.inputs[a.replace('_', ' ')], b)
        return nd.outputs[0]
    def mixs(s, f, a, b): return s.n('ShaderNodeMixShader', [f, a, b])
    def adds(s, a, b): return s.n('ShaderNodeAddShader', [a, b])
    def emit(s, col, e=1.): return s.n('ShaderNodeEmission', [col, e])
    def value(s, v=0., name=None):
        nd = s.n('ShaderNodeValue', out=None); nd.outputs[0].default_value = v
        if name: nd.name = nd.label = name
        return nd.outputs[0]

def material(name, fn, disp=None):
    """fn(t) 返回着色器；要置换时返回 (着色器, 高度)"""
    m = bpy.data.materials.new(name)
    if not m.use_nodes: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); t = T(nt); o = nt.nodes.new('ShaderNodeOutputMaterial'); r = fn(t)
    nt.links.new(r, o.inputs[0]); return m

# ---------- 物体 ----------
def link(ob, coll=None): (coll or bpy.context.scene.collection).objects.link(ob); return ob
def mesh(name, v, f, mat=None, smooth=True, coll=None, uv=None, attrs=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, 'f4')
    if isinstance(f, np.ndarray) and f.ndim == 2:
        k = f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
        me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype('i4').ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype='i4'))
        me.update(calc_edges=True)
    else: me.from_pydata(v.tolist(), [], [tuple(int(i) for i in q) for q in f])
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if attrs:
        for k_, a in attrs.items():
            a = np.asarray(a, 'f4'); kind = 'FLOAT' if a.ndim == 1 else 'FLOAT_VECTOR'
            at = me.attributes.new(k_, kind, 'POINT'); at.data.foreach_set('value' if a.ndim == 1 else 'vector', a.ravel())
    if uv is not None:
        ul = me.uv_layers.new(name='UV'); vi = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi)
        ul.data.foreach_set('uv', np.asarray(uv, 'f4')[vi].ravel())
    me.update(); ob = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(ob, coll)
def grid(name, nx, ny, fn, mat=None, **k):
    """参数曲面：fn(U, V) → (N,3)，U、V 在 0~1"""
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing='ij'); p = fn(u.ravel(), v.ravel())
    i = np.arange(nx*ny).reshape(nx, ny); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return mesh(name, p, f, mat, uv=np.stack([u.ravel(), v.ravel()], 1), **k)
def lathe(name, prof, mat=None, seg=96, **k):
    """旋转体：prof 是 (半径, 高度) 的列表；uv 的 v 按弧长"""
    prof = np.array(prof, float); n = len(prof); a = np.linspace(0, 2*np.pi, seg+1)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; L /= L[-1]
    v = np.stack([np.outer(np.cos(a), prof[:, 0]), np.outer(np.sin(a), prof[:, 0]), np.tile(prof[:, 1], (seg+1, 1))], -1).reshape(-1, 3)
    uv = np.stack([np.repeat(a/(2*np.pi), n), np.tile(L, seg+1)], 1)
    i = np.arange((seg+1)*n).reshape(seg+1, n); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return mesh(name, v, f, mat, uv=uv, **k)
def tube(name, pts, r, mat=None, nr=10, closed=False, **k):
    pts = np.array(pts, float); n = len(pts); r = np.broadcast_to(r, n)
    tan = (np.roll(pts, -1, 0)-np.roll(pts, 1, 0)) if closed else np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)+1e-9
    up = np.array([0, 0, 1.]) if abs(tan[0][2]) < .9 else np.array([0, 1., 0]); s = np.cross(tan[0], up); s /= np.linalg.norm(s); vs = []
    for i in range(n):
        s = s-tan[i]*(s@tan[i]); s /= np.linalg.norm(s); b = np.cross(tan[i], s); a = np.arange(nr)*2*np.pi/nr
        vs.append(pts[i]+r[i]*(np.cos(a)[:, None]*s+np.sin(a)[:, None]*b))
    i = np.arange(n*nr).reshape(n, nr); i2 = np.roll(i, -1, 1); m = n if closed else n-1; j = np.roll(i, -1, 0); j2 = np.roll(i2, -1, 0)
    f = np.stack([i[:m], j[:m], j2[:m], i2[:m]], -1).reshape(-1, 4)
    return mesh(name, np.concatenate(vs), f, mat, **k)
def sphere(name, r=1., loc=(0, 0, 0), mat=None, seg=48, rings=24, **k):
    p = [(max(1e-5, r*np.sin(a)), -r*np.cos(a)) for a in np.linspace(0, np.pi, rings+1)]
    o = lathe(name, p, mat, seg, **k); o.location = loc; return o

# ---------- 灯、相机、渲染 ----------
def look(ob, loc, target, roll=0.):
    from mathutils import Vector
    ob.location = loc; q = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y'); ob.rotation_mode = 'QUATERNION'
    if roll:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), roll)
    ob.rotation_quaternion = q; return ob
def area(name, loc, target, size, power, col=(1, 1, 1), size_y=None, spread=180, vis_cam=False):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = col; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    l.spread = math.radians(spread); ob = link(bpy.data.objects.new(name, l)); look(ob, loc, target); ob.visible_camera = vis_cam; return ob
def sun(name, d, power, angle=2., col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = power; l.angle = math.radians(angle); l.color = col
    ob = link(bpy.data.objects.new(name, l)); look(ob, (0, 0, 0), d); return ob
def point(name, loc, power, col=(1, 1, 1), r=.1):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = col; l.shadow_soft_size = r; ob = link(bpy.data.objects.new(name, l)); ob.location = loc; return ob
def world(fn):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    if not w.use_nodes: w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear(); t = T(nt); o = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(fn(t), o.inputs[0]); return w
def camera(lens=50, fstop=2.8, focus=None):
    c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); bpy.context.scene.camera = o; c.lens = lens
    c.dof.use_dof = fstop is not None
    if fstop: c.dof.aperture_fstop = fstop
    if focus: c.dof.focus_distance = focus
    c.clip_start = .05; return o
def quality(w=1440, spp=16, bounces=4, fast=False, exposure=0., look_='AgX - Medium High Contrast', fps=24, blur=.5, gi=1, prefilter='FAST'):
    sc = bpy.context.scene; r, c = sc.render, sc.cycles
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, w*9//16, 100; r.fps = fps
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.adaptive_min_samples = 0
    c.max_bounces = bounces; c.diffuse_bounces = min(2, bounces); c.glossy_bounces = min(2, bounces); c.transmission_bounces = bounces; c.transparent_max_bounces = 8; c.use_light_tree = False
    if gi: c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces_render = gi; sc.world.light_settings.distance = 6.
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.; c.blur_glossy = .6
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = prefilter; c.denoising_quality = 'FAST' if fast else 'HIGH'
    r.use_persistent_data = True; r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur or .5
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = look_; sc.view_settings.exposure = exposure
    r.image_settings.file_format = 'PNG'; r.film_transparent = False
def shot(path): bpy.context.scene.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)
