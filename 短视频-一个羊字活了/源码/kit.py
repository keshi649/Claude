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
def ride(names, frames, tof, a, b):
    """灯和反光板跟着小羊往前走（a~b 秒之间）：位置只看时刻，不看这一批渲了哪几帧，分批渲才不会跳光"""
    import tl; x0 = tl.x_of((a+b)/2)
    for n in names: o = bpy.data.objects[n]; l = np.array(o.location); fkeys(o, 'location', frames, [(l[0]+tl.x_of(min(max(tof(f), a), b))-x0, l[1], l[2]) for f in frames])
def linear(ob):
    """把关键帧插值改成直线（动作里已经是逐帧的了）"""
    ad = ob.animation_data
    if not ad or not ad.action: return
    for ly in ad.action.layers:
        for st in ly.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def petals(name, mats, n, frames, tof, box, seed=0, size=(.055, .10), fall=.42, wind=(.35, -.10), floor=.012, span=(0., 9.), move=None):
    """飘着的花瓣：慢慢落、打着转，落到地面就躺平。box = (x0, x1, y0, y1, z0, z1)；span：这段时间里算落了多久；move：{第几片: (挪 x, y, z)}，从主角眼睛前面飘过的那几片抬到画面外"""
    import bl; rng = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 7), indexing='ij'); w = np.sin(np.pi*np.clip(v*.92+.04, 0, 1))**.62*(1-.18*(v > .93)); P = np.stack([(v-.45)*1.15, u*w*.46, .16*(u*w)**2+.10*(v-.45)**2], -1).reshape(-1, 3); i = np.arange(35).reshape(5, 7); fc = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    base = [bl.mesh('%s片%d' % (name, k), P, fc, m) for k, m in enumerate(mats)]
    for b in base: b.hide_render = True
    for k in range(n):
        p0 = np.array([rng.uniform(*box[0:2]), rng.uniform(*box[2:4]), rng.uniform(*box[4:6])])+np.array((move or {}).get(k, (0, 0, 0)), float); s = rng.uniform(*size); ph = rng.uniform(0, 6.28, 6); w_ = rng.uniform(1.6, 3.4, 3)*rng.choice([-1, 1], 3); vz = fall*rng.uniform(.7, 1.35); yaw = rng.uniform(0, 6.28); o = inst('%s%d' % (name, k), base[k % len(base)].data, s=s); L, R = [], []
        for f in frames:
            q = float(np.clip(tof(f), *span))-span[0]; z = p0[2]-vz*q; qe = min(q, max((p0[2]-floor)/vz, 0)); a = min(1., max(z-floor, 0)/.25); L.append((p0[0]+wind[0]*qe+.16*np.sin(1.3*qe+ph[0]), p0[1]+wind[1]*qe+.12*np.sin(1.1*qe+ph[1]), max(z, floor)+.05*a*np.sin(2.6*qe+ph[2]))); R.append((a*(1.1*np.sin(w_[0]*qe+ph[3])), a*(1.1*np.sin(w_[1]*qe+ph[4])), yaw+.8*w_[2]*qe*.5))
        fkeys(o, 'location', frames, L); fkeys(o, 'rotation_euler', frames, R)
def petal_mats(name, cols):
    return [M('%s瓣%d' % (name, i), lambda t, c=c: (lambda n: t.mixs(.35, t.bsdf(t.mix(n, tuple(q*.72 for q in c), c), .5), t.n('ShaderNodeBsdfTranslucent', [(*c, 1)])))(t.noise(t.coord('Object'), 2.2, 3))) for i, c in enumerate(cols)]
def koi_mesh(name, mats):
    """俯看的鱼：身子、胸鳍、尾巴（头朝 +X，长约 1.4）"""
    V, Fc = [], []; n, m = 26, 12; x = np.linspace(-.5, .5, n); w = .105*np.sin(np.pi*np.clip((x+.5)*.93+.05, 0, 1))**.75*(1+.35*x)
    for i in range(n):
        for j in range(m): a = 2*np.pi*j/m; V.append((x[i], w[i]*np.cos(a), .8*w[i]*np.sin(a)))
    for i in range(n-1):
        for j in range(m): Fc.append((i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j))
    P = [(np.array(V), Fc, 0)]
    def fin(pts):
        p = np.array(pts, float)
        for k in range(3): q = np.roll(p, -1, 0); p = np.stack([.75*p+.25*q, .25*p+.75*q], 1).reshape(-1, 2)      # 削角三遍：硬折线变成软的鳍边
        return np.c_[p, np.zeros(len(p))], [tuple(range(len(p)))], 1
    P += [fin([(-.42, .03), (-.55, .07), (-.68, .17), (-.88, .27), (-1.02, .25), (-.98, .17), (-.84, .07), (-.74, 0), (-.84, -.07), (-.98, -.17), (-1.02, -.25), (-.88, -.27), (-.68, -.17), (-.55, -.07), (-.42, -.03)]), fin([(.24, .07), (.19, .20), (.08, .31), (-.05, .35), (-.10, .27), (-.02, .16), (.08, .06)]), fin([(.08, -.06), (-.02, -.16), (-.10, -.27), (-.05, -.35), (.08, -.31), (.19, -.20), (.24, -.07)])]
    me = joinmesh(name, P); [me.materials.append(q) for q in mats]; me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return me
def show(ob, frames, on):
    """显隐（渲染用）"""
    for f, v in zip(frames, on): ob.hide_render = not v; ob.keyframe_insert('hide_render', frame=f)

class Cam:
    X = None
    """镜头：对着小羊旁边一点，按 (目标偏移 xyz, 距离, 方位角, 俯仰角, 焦距, 光圈, 翻滚) 的关键点走"""
    def __init__(s, run, ks, lens=50): s.run = run; import tl; s.f = tl.pch([(t, *v) for t, v in ks]); s.ob = bl.camera(lens, .4)
    def jz(s, t):
        return float(np.mean([max(s.run.body(t+q)['z'], 0) for q in np.linspace(-.12, .12, 7)]))
    def at(s, t, X=None):
        import tl; tx, ty, tz, D, az, el, lens, fs, roll = s.f(t); x = tl.x_of(t) if X is None else X; gz = float(np.mean([tl.ground(x+k) for k in (-1.4, -.7, 0, .7, 1.4)])); tg = np.array([x+tx, ty, gz+tz+.62*(s.jz(t) if t > 3.6 and X is None else 0)]); a, e = np.radians(az), np.radians(el)
        return tg+D*np.array([np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)]), tg, lens, fs, np.radians(roll)
    def key(s, f, t, focus):
        p, tg, lens, fs, roll = s.at(t, s.X); hit = max((a for a in s.run.lands if a <= t), default=-9.); q = t-hit; dz = -.020*np.exp(-11*q)*np.sin(34*q)*(t > 2.)*(s.X is None); w = np.array([np.sin(t*1.9+.4)+.5*np.sin(t*4.3), 0, np.sin(t*2.3)+.5*np.sin(t*5.1+1.)])*.010
        bl.look(s.ob, p+w+[0, 0, dz], np.array(tg)+[0, 0, dz*.7]+w*.4, roll); s.ob.keyframe_insert('location', frame=f); 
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
            lw = t.n('ShaderNodeLayerWeight', [.35], out=None).outputs[1]; c = t.mix(lw, (.80, .012, .010), (.30, .002, .003)); return t.bsdf(c, .06, Coat_Weight=1., Coat_Roughness=.01, Emission_Color=t.mix(lw, (1., .045, .018), (1., .008, .004)), Emission_Strength=t.value(.10, '珠亮'))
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

# ---------- 快速打关键帧（成百上千个物体用）、挤出、克隆 ----------
def fkeys(ob, path, frames, vals, idx=None):
    """整条曲线一次写进去；vals: (帧数,) 或 (帧数, 分量)；idx: 只写某一个分量"""
    v = np.asarray(vals, float).reshape(len(frames), -1); ad = ob.animation_data_create()
    if ad.action is None:
        act = bpy.data.actions.new(ob.name); sl = act.slots.new(id_type=ob.id_type, name=ob.name); act.layers.new('L').strips.new(type='KEYFRAME'); ad.action = act; ad.action_slot = sl
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True); n = len(frames); co = np.empty(2*n); co[0::2] = frames
    for k in range(v.shape[1]):
        i = k if idx is None else idx; fc = bag.fcurves.find(path, index=i) or bag.fcurves.new(path, index=i); fc.keyframe_points.clear(); fc.keyframe_points.add(n); co[1::2] = v[:, k]
        fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.full(n, 1, 'i4')); fc.update()
def hidekeys(ob, frames, on): fkeys(ob, 'hide_render', frames, [0 if o else 1 for o in on])
def extrude(name, g, depth, bevel=0., res=1, mat=None, z=0.):
    """shapely 多边形 → 有厚度、带倒角的网格数据（顶面在 z，往下 depth）"""
    from patterns import polys
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(depth/2-bevel, 1e-4); cu.bevel_depth = bevel; cu.bevel_resolution = res; cu.offset = -bevel
    for q in polys(g):
        for r in [q.exterior]+list(q.interiors):
            p = np.array(r.coords)[:-1]; sp = cu.splines.new('POLY'); sp.points.add(len(p)-1); sp.points.foreach_set('co', np.c_[p, np.zeros(len(p)), np.ones(len(p))].ravel()); sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name+'_tmp', cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    n = len(me.vertices); co = np.empty(3*n); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); co[:, 2] += z-depth/2; me.vertices.foreach_set('co', co.ravel()); me.name = name; me.materials.clear()
    if mat: me.materials.append(mat)
    me.update(); return me
def inst(name, me, loc=(0, 0, 0), rot=(0, 0, 0), s=1.):
    o = bl.link(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot; o.scale = s if hasattr(s, '__len__') else (s, s, s); return o
def joinmesh(name, parts):
    """[(顶点, 面, 材质号)…] 拼成一个网格；面可以是三角、四边混着"""
    V, F, M_, o = [], [], [], 0
    for v, f, m in parts: V.append(np.asarray(v, float)); F += [tuple(int(i)+o for i in q) for q in f]; M_ += [m]*len(f); o += len(v)
    me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(V).tolist(), [], F); me.polygons.foreach_set('material_index', np.array(M_, 'i4')); me.update(); return me
def meshdata(me):
    v = np.empty(3*len(me.vertices)); me.vertices.foreach_get('co', v); return v.reshape(-1, 3), [tuple(p.vertices) for p in me.polygons]
def rbox(sx, sy, sz, b=.012):
    """倒角方块，顶面 z=0"""
    x, y = sx/2, sy/2; P = []
    for zz, i in ((0, b), (-b, 0), (-sz, 0)):
        for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)): P.append((a*(x-i), c*(y-i), zz))
    F = [(0, 1, 2, 3)]
    for k in (0, 1):
        for i in range(4): j = (i+1) % 4; F.append((4*k+i, 4*k+4+i, 4*k+4+j, 4*k+j))
    return np.array(P), F
def gobo(name, loc, target, w, h, nx, ny, bar=.10, ring=True, clear=None, mat=None):
    """真的窗棂：挡在太阳前面，把格子影子投进布景；镜头看不见。clear=(i0, i1, j0, j1)：中间这几格打通，留一大块亮处"""
    P, F = [], []
    def bx(x0, x1, y0, y1): k = len(P); P.extend([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]); F.append((k, k+1, k+2, k+3))
    cx, cy = w/nx, h/ny
    i0, i1, j0, j1 = clear or (0, 0, 0, 0)
    for i in range(nx+1):
        x = -w/2+i*cx
        if i0 < i < i1: bx(x-bar/2, x+bar/2, -h/2, -h/2+j0*cy); bx(x-bar/2, x+bar/2, -h/2+j1*cy, h/2)
        else: bx(x-bar/2, x+bar/2, -h/2, h/2)
    for j in range(ny+1):
        y = -h/2+j*cy
        if j0 < j < j1: bx(-w/2, -w/2+i0*cx, y-bar/2, y+bar/2); bx(-w/2+i1*cx, w/2, y-bar/2, y+bar/2)
        else: bx(-w/2, w/2, y-bar/2, y+bar/2)
    if ring:
        for i in range(nx):
            for j in range(ny):
                if i0 <= i < i1 and j0 <= j < j1: continue
                x, y = -w/2+(i+.5)*cx, -h/2+(j+.5)*cy; a, b = cx*.27, cy*.27; t = bar*.62
                bx(x-a, x+a, y-b-t/2, y-b+t/2); bx(x-a, x+a, y+b-t/2, y+b+t/2); bx(x-a-t/2, x-a+t/2, y-b, y+b); bx(x+a-t/2, x+a+t/2, y-b, y+b)
                bx(x-t/2, x+t/2, y-cy/2, y-b); bx(x-t/2, x+t/2, y+b, y+cy/2); bx(x-cx/2, x-a, y-t/2, y+t/2); bx(x+a, x+cx/2, y-t/2, y+t/2)
    m = mat or bpy.data.materials.get('窗棂') or M('窗棂', lambda t: t.bsdf((.05, .03, .02), .8)); o = bl.mesh(name, P, F, m, smooth=False); bl.look(o, loc, target); o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False; return o
def gobo_mat(name, frames, show):
    """能从透明慢慢变实的窗棂料：窗棂也挡着隔壁那一段的日光，装上的那一帧影子不许突然冒出来。show：每一帧有多实（0~1）"""
    m = M(name, lambda t: t.mixs(t.value(1., '棂现'), t.n('ShaderNodeBsdfTransparent', []), t.bsdf((.05, .03, .02), .8))); keyval(m, '棂现', frames, show); return m
def clip_mat(m, new, glow=(1., .55, .18), e=5.):
    """给小羊的材质加一道“分界线”：rest.x > 界 的一边归新材质，另一边归旧材质，边上一条亮线"""
    nt = m.node_tree; t = bl.T(nt); o = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]; src = o.inputs[0].links[0].from_socket
    p = t.attr('rest', 'Vector'); x = t.xyz(p)[0]; d = t.sub(t.add(x, t.mul(t.sub(t.noise(p, 9., 3, .6), .5), .16)), t.value(9. if not new else -9., '界起' if new else '界止'))
    on = t.m('GREATER_THAN', d, 0.) if new else t.m('LESS_THAN', d, 0.); g = t.mul(t.ss(t.m('ABSOLUTE', d), .045, .0), e); t.set(o.inputs[0], t.mixs(on, t.n('ShaderNodeBsdfTransparent', []), t.adds(src, t.emit(glow, g))))
