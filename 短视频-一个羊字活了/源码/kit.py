"""布景共用：打关键帧、镜头、红珠子、水花、窗格反光"""
import numpy as np, bpy, math
from mathutils import Matrix, Vector
import bl
from bl import material as M

def keys(ob, path, frames, vals, idx=None, interp='LINEAR'):
    """给一条属性打一串关键帧"""
    for f, v in zip(frames, vals):
        if idx is None: setattr(ob, path, v); ob.keyframe_insert(path, frame=f)
        else: getattr(ob, path)[idx] = v; ob.keyframe_insert(path, index=idx, frame=f)
def keyval(mat_or_tree, name, frames, vals):
    """给材质里叫 name 的“值”节点打关键帧"""
    nt = getattr(mat_or_tree, 'node_tree', mat_or_tree)
    for n in nt.nodes:
        if n.name.split('.')[0] == name:
            for f, v in zip(frames, vals): n.outputs[0].default_value = v; n.outputs[0].keyframe_insert('default_value', frame=f)
def linear(ob):
    """把关键帧插值改成直线（动作里已经是逐帧的了）"""
    ad = ob.animation_data
    if not ad or not ad.action: return
    for ly in ad.action.layers:
        for st in ly.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def show(ob, frames, on):
    """显隐（渲染用）"""
    for f, v in zip(frames, on): ob.hide_render = not v; ob.keyframe_insert('hide_render', frame=f)

class Cam:
    """镜头：对着小羊旁边一点，按 (目标偏移 xyz, 距离, 方位角, 俯仰角, 焦距, 光圈, 翻滚) 的关键点走"""
    def __init__(s, run, ks, lens=50): s.run = run; import tl; s.f = tl.pch([(t, *v) for t, v in ks]); s.ob = bl.camera(lens, .4)
    def at(s, t, X=None):
        import tl; tx, ty, tz, D, az, el, lens, fs, roll = s.f(t); x = tl.x_of(t) if X is None else X; gz = float(np.mean([tl.ground(x+k) for k in (-1.4, -.7, 0, .7, 1.4)])); tg = np.array([x+tx, ty, gz+tz]); a, e = np.radians(az), np.radians(el)
        return tg+D*np.array([np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)]), tg, lens, fs, np.radians(roll)
    def key(s, f, t, focus):
        p, tg, lens, fs, roll = s.at(t); bl.look(s.ob, p, tg, roll); s.ob.keyframe_insert('location', frame=f); 
        q = s.ob.rotation_quaternion
        if hasattr(s, 'q0') and q.dot(s.q0) < 0: s.ob.rotation_quaternion = -q
        s.q0 = s.ob.rotation_quaternion.copy(); s.ob.keyframe_insert('rotation_quaternion', frame=f); c = s.ob.data
        c.lens = lens; c.keyframe_insert('lens', frame=f); c.dof.aperture_fstop = fs; c.dof.keyframe_insert('aperture_fstop', frame=f)
        fw = np.array(tg)-p; fw /= np.linalg.norm(fw); c.dof.focus_distance = float((np.array(focus)-p)@fw); c.dof.keyframe_insert('focus_distance', frame=f)

def lattice(t, u, v, nx=6, ny=8, bar=.10):
    """中式窗格：横竖棂条加内框，1 = 透光"""
    a = t.m('ABSOLUTE', t.sub(t.m('FRACT', t.mul(u, float(nx))), .5)); b = t.m('ABSOLUTE', t.sub(t.m('FRACT', t.mul(v, float(ny))), .5)); g = t.m('MULTIPLY', t.ss(a, .5-bar*.5, .5-bar*.7), t.ss(b, .5-bar*.5, .5-bar*.7))
    c = t.m('MAXIMUM', a, b); ring = t.m('MULTIPLY', t.ss(c, .24, .25), t.ss(c, .31, .30)); return t.mul(g, t.sub(1., t.mul(ring, .85)))
def window(name, loc, target, w, h, e, col=(1, .97, .92), nx=5, ny=6):
    """只给反光看的发光窗格：瓷器、漆面上能映出中式窗棂；照明另外用面光源"""
    m = M(name, lambda t: (lambda x, y: t.emit(col, t.mul(lattice(t, x, y, nx, ny), e)))(*t.xyz(t.coord('UV'))[:2]))
    m.cycles.emission_sampling = 'NONE'
    ob = bl.mesh(name, [(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [(0, 1, 2, 3)], m, smooth=False, uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); bl.look(ob, loc, target)
    ob.visible_camera = ob.visible_diffuse = ob.visible_shadow = ob.visible_transmission = False; return ob

def bead_mat(kind='glass'):
    if kind == 'glass':       # 玛瑙一样的红珠：深红、透亮
        def f(t):
            lw = t.n('ShaderNodeLayerWeight', [.35], out=None).outputs[1]; c = t.mix(lw, (.80, .012, .010), (.30, .002, .003)); return t.bsdf(c, .06, Coat_Weight=1., Coat_Roughness=.01, Emission_Color=(1, .03, .02, 1), Emission_Strength=.10)
    if kind == 'thread':
        def f(t):
            x, y, z = t.xyz(t.coord('Object')); w = t.m('SINE', t.mul(t.add(z, t.mul(t.noise(t.coord('Object'), 6, 1), .05)), 420.)); return t.bsdf(t.mix(t.lin(w, -1, 1), (.42, .008, .010), (.90, .04, .03)), .5, normal=t.bump(w, .004, .8), Sheen_Weight=.6)
    return M('红珠_'+kind, f)

def droplets(name, mat, t0, frames, tof, n=46, seed=0, at=(0, 0, 0), v=(1.6, 3.6), r=(.012, .036), g=9.5, spread=.9, floor=0., life=.75):
    """一次溅起的水珠：抛物线，落回水面就消失"""
    rng = np.random.default_rng(seed); sp = bpy.data.meshes.get('水珠') or bl.sphere('水珠母', 1., mat=None, seg=16, rings=10).data
    if sp.name != '水珠': sp.name = '水珠'; bpy.data.objects['水珠母'].hide_render = True; bpy.data.objects['水珠母'].location = (0, 0, -90)
    me = sp.copy(); me.materials.clear(); me.materials.append(mat); out = []
    for i in range(n):
        a = rng.uniform(0, 2*np.pi); up = rng.uniform(*v); hv = rng.uniform(.25, spread); r0 = rng.uniform(.10, .30); R = rng.uniform(*r)*(1.25-.5*(up-v[0])/(v[1]-v[0])); o = bpy.data.objects.new('%s_%d' % (name, i), me); bl.link(o); T = 2*up/g; dl = rng.uniform(0, .05)
        for f in frames:
            q = tof(f)-t0-dl; on = 0 <= q <= min(T, life); q = np.clip(q, 0, T); p = (at[0]+(r0+hv*q)*np.cos(a), at[1]+(r0+hv*q)*np.sin(a), at[2]+floor+up*q-.5*g*q*q); st = 1+.05*abs(up-g*q)
            o.location = p; s_ = R*(1 if on else 0.); o.scale = (s_, s_, s_*st); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        out.append(o)
    return out
