"""把小羊装进 Blender：骨架、身体、耳朵、角、眼睛、项圈、铃铛；材质由外面传"""
import numpy as np, bpy
from mathutils import Matrix, Vector
import bl, lamb
from lamb import BONES, PARENT, JOINT, EARBASE, EARDIR

EYE_R = .066
class Lamb:
    """parts: body earL earR hornL hornR eyeL eyeR lidL lidR collar bell；armature: rig"""
    def __init__(s, npz, name='lamb', mats=None, curls=False):
        d = np.load(npz); s.d = d; s.name = name; s.p = {}; m = mats or {}
        arm = bpy.data.armatures.new(name+'_rig'); s.rig = bl.link(bpy.data.objects.new(name+'_rig', arm))
        bpy.context.view_layer.objects.active = s.rig; bpy.ops.object.mode_set(mode='EDIT')
        for b in BONES:      # 每根骨头都竖直朝上：这样骨头矩阵 = 平移 × 旋转，跟动画那边的约定一致
            e = arm.edit_bones.new(b); e.head = JOINT[b]; e.tail = JOINT[b]+np.array([0, .05, 0]); e.roll = 0
        bpy.ops.object.mode_set(mode='OBJECT')
        s.rest = {b: arm.bones[b].matrix_local.copy() for b in BONES}
        at = {k[2:]: d[k] for k in d.files if k.startswith('a_')}
        body = bl.mesh(name+'_body', d['v'], d['f'], m.get('body'), attrs={**at, 'rest': d['v'], 'rn': d['n']}); s.p['body'] = body
        s.weights(body, d['W']); s.arm(body)
        for sd in 'LR':
            v, f, u, inn = lamb.ear(sd); o = bl.mesh(name+'_ear'+sd, v, f, m.get('ear'), attrs={'u': u, 'inner': inn, 'rest': v, 'wool': 0*u, 'rn': 0*v}); s.p['ear'+sd] = o
            W = np.zeros((len(v), len(BONES))); k = np.clip((u-.25)/.35, 0, 1); k = k*k*(3-2*k); W[:, lamb.BI['ear%s1' % sd]] = 1-k; W[:, lamb.BI['ear%s2' % sd]] = k; s.weights(o, W); s.arm(o)
            v, f, r = lamb.horn(sd); o = bl.mesh(name+'_horn'+sd, v, f, m.get('horn'), attrs={'ring': r, 'rest': v, 'wool': 0*r, 'rn': 0*v}); s.p['horn'+sd] = o; s.rigid(o, 'head')
            e = d['eye'+sd]; c, dr = e[:3], e[3:]; q = Vector(dr).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            o = bl.sphere(name+'_eye'+sd, EYE_R, mat=m.get('eye')); s.p['eye'+sd] = o; s.rigid(o, 'head', Matrix.Translation(c) @ q)
            # 高光：眼球上一大一小两个亮点，任何材质下眼睛都是活的
            for k, (rr, a, b) in enumerate(((.0185, -.40, .48), (.0080, .36, -.34))):
                sd_ = 1 if sd == 'R' else -1; n = np.array([a*sd_, b, 1.]); n /= np.linalg.norm(n)
                h = bl.sphere(name+'_glint%s%d' % (sd, k), rr, mat=m.get('glint'), seg=16, rings=8)
                s.p['glint%s%d' % (sd, k)] = h; s.rigid(h, 'head', Matrix.Translation(c) @ q @ Matrix.Translation(n*EYE_R*.93) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, .35, 1)))
            # 眼皮：比眼球大一圈的半个壳，眨眼时转下来
            n = 14; prof = [(max(1e-5, (EYE_R*1.07)*np.sin(a)), (EYE_R*1.07)*np.cos(a)) for a in np.linspace(0, np.radians(92), n)]+[(EYE_R*1.13, -.002), (EYE_R*1.13, -.006), (EYE_R*1.03, -.006)]
            o = bl.lathe(name+'_lid'+sd, prof, m.get('lid'), seg=40); s.p['lid'+sd] = o; s.lidM = getattr(s, 'lidM', {}); s.lidM[sd] = Matrix.Translation(c) @ q; s.rigid(o, 'head', s.lidM[sd])
        # 项圈：绕脖子一圈的绳子（两股拧在一起），铃铛挂在前面
        c, ax = np.array([.335, 0, .765]), np.array([.62, 0, .78]); ax /= np.linalg.norm(ax); e1 = np.array([0, 1., 0]); e2 = np.cross(ax, e1)
        a = np.linspace(0, 2*np.pi, 160, endpoint=False); nt = 34; base = c+np.outer(np.cos(a)*.172, e1)+np.outer(np.sin(a)*.182, e2)
        for k in (0, 1):
            tw = a*nt+k*np.pi; rad = np.outer(np.cos(a), e1)+np.outer(np.sin(a), e2)
            o = bl.tube(name+'_cord%d' % k, base+(np.cos(tw)[:, None]*rad+np.outer(np.sin(tw), ax))*.0085, .0115, m.get('cord'), nr=8, closed=True); s.p['cord%d' % k] = o; s.rigid(o, 'neck')
        s.bellAt = c + e2*(.182+.012)*(-1 if (e2[0] < 0) else 1)
        R = .046; prof = [(1e-4, R*.98)]+[(R*np.sin(a), R*np.cos(a)) for a in np.linspace(.2, 1.45, 10)]+[(R*1.10, .004), (R*1.13, 0), (R*1.10, -.004)]+[(R*np.sin(a), R*np.cos(a)) for a in np.linspace(1.70, 3.05, 12)]+[(1e-4, -R)]
        o = bl.lathe(name+'_bell', prof, m.get('bell'), seg=40); s.p['bell'] = o; s.rigid(o, 'neck')
        sl = bl.mesh(name+'_slot', *slot(R), m.get('slot')); s.p['slot'] = sl; s.rigid(sl, 'neck')
        lp = bl.tube(name+'_loop', [(np.cos(a)*.012, 0, R+.006+np.sin(a)*.012) for a in np.linspace(0, 2*np.pi, 20, endpoint=False)], .0035, m.get('bell'), nr=6, closed=True); s.p['loop'] = lp; s.rigid(lp, 'neck')
        s.root = bl.link(bpy.data.objects.new(name+'_root', None)); s.rig.parent = s.root
        s.pose({})
    def weights(s, o, W):
        for i, b in enumerate(BONES):
            w = W[:, i]; idx = np.where(w > .004)[0]
            if len(idx) == 0: continue
            g = o.vertex_groups.new(name=b); q = np.round(w[idx]*200).astype(int)
            for lv in np.unique(q): g.add(idx[q == lv].tolist(), lv/200, 'REPLACE')
    def arm(s, o): md = o.modifiers.new('rig', 'ARMATURE'); md.object = s.rig; o.parent = s.rig
    def rigid(s, o, bone, M=None): o.parent = s.rig; s.follow = getattr(s, 'follow', {}); s.follow[o.name] = (o, bone, M or Matrix())
    def mats(s, **m):
        for k, o in s.p.items():
            for key in (k, k.rstrip('LR01')):
                if key in m: o.data.materials.clear(); o.data.materials.append(m[key]); break
    def pose(s, P, frame=None, blink=0., bell=(0., 0.)):
        """P: 骨头 → 4×4 矩阵（把静止姿势的点变到当前姿势，坐标系是小羊自己的）"""
        I = np.eye(4)
        for b in BONES:
            pb = s.rig.pose.bones[b]; basis = s.rest[b].inverted() @ Matrix(P.get(b, I).tolist()) @ s.rest[b]      # 骨头之间不设父子，直接给最终矩阵
            pb.rotation_mode = 'QUATERNION'; t, q, _ = basis.decompose(); pb.location = t; pb.rotation_quaternion = q
            if frame is not None: pb.keyframe_insert('location', frame=frame); pb.keyframe_insert('rotation_quaternion', frame=frame)
        for o, b, M0 in s.follow.values():
            M = Matrix(P.get(b, I).tolist()) @ M0; nm = o.name[len(s.name)+1:]
            if nm in ('bell', 'slot', 'loop'):
                M = Matrix(P.get('neck', I).tolist()) @ Matrix.Translation(s.bellAt); t = M.translation.copy()
                M = Matrix.Translation(t) @ Matrix.Rotation(bell[0], 4, 'Y') @ Matrix.Rotation(bell[1], 4, 'X') @ Matrix.Translation((0, 0, -.058))
            if nm[:3] == 'lid': M = M @ Matrix.Rotation(-np.radians(136-106*blink), 4, 'X')     # 136°：睁开；30°：闭上
            t, q, sc = M.decompose(); o.rotation_mode = 'QUATERNION'; o.location = t; o.rotation_quaternion = q; o.scale = sc
            if frame is not None: o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_quaternion', frame=frame)

def slot(R):
    """铃铛下面那道缝"""
    v, f = [], []; a = np.linspace(-1.15, 1.15, 24)
    for i, x in enumerate(a):
        w = .0045 if abs(x) < 1.0 else .009
        for y in (-w, w):
            n = np.array([np.sin(x), y/R, -np.cos(x)]); n /= np.linalg.norm(n); v.append(n*R*1.012)
        if i: k = 2*i; f.append((k-2, k-1, k+1, k))
    return np.array(v), f

# ---------- 羊毛：一撮撮卷毛实例，种在跟着骨架动的小三角形上 ----------
def lock(name, mat, seed, ns=44, np_=24, size=1., turns=1.6, r0=.0090, thick=.00135):
    """一撮卷毛：几十根细毛并成一股，从外圈往中间盘上去，尖收在顶上（像螺髻），中间不露洞"""
    rng = np.random.default_rng(seed); cu = bpy.data.hair_curves.new(name); cu.add_curves([np_]*ns); u = np.linspace(0, 1, np_); P = []; lean = rng.uniform(-.010, .010, 2)
    for k in range(ns):
        a, q = rng.uniform(0, 2*np.pi), r0*np.sqrt(rng.random()); off = np.array([np.cos(a), np.sin(a)])*q; tt = turns*rng.uniform(.9, 1.1); jit = rng.normal(0, .0022, 3)
        ang = 2*np.pi*tt*u+.3; R = .0245*(1-u**1.5)**.85*rng.uniform(.86, 1.14)+.0015; z = -.004+.040*u**.72+off[1]*(1-.5*u)*1.1
        P.append(np.stack([R*np.cos(ang)+off[0]*(1-.55*u)+lean[0]*u*u, R*np.sin(ang)+off[1]*(1-.55*u)+lean[1]*u*u, z], 1)+jit*u[:, None])
    P = np.concatenate(P)*size; cu.attributes['position'].data.foreach_set('vector', P.astype('f4').ravel())
    rad = np.tile(thick*(1-.5*u**2), ns).astype('f4'); at = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', rad)
    cu.materials.append(mat); return bpy.data.objects.new(name, cu)
def tuft(name, mat, seed, ns=7, L=.017, spread=.011, thick=.0008):
    """脸和腿上的短绒"""
    rng = np.random.default_rng(seed); n = 4; cu = bpy.data.hair_curves.new(name); cu.add_curves([n]*ns); u = np.linspace(0, 1, n)[:, None]; P = []
    for k in range(ns):
        b = np.r_[rng.uniform(-spread, spread, 2), -.001]; d = np.r_[rng.normal(.55, .28), rng.normal(0, .30), rng.uniform(.45, .8)]; d /= np.linalg.norm(d); P.append(b+d*u*L*rng.uniform(.6, 1.15)+np.array([.3, 0, -.25])*u*u*L)
    cu.attributes['position'].data.foreach_set('vector', np.concatenate(P).astype('f4').ravel()); rad = np.tile(thick*(1-.6*u[:, 0]), ns).astype('f4')
    at = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', rad); cu.materials.append(mat); return bpy.data.objects.new(name, cu)

def anchors(L, name, idx, seed=3, tan=None):
    """在 body 的若干顶点上种小三角形（跟着骨架变形），每个三角形长一撮毛"""
    d = L.d; v, n, W = d['v'][idx], d['n'][idx], d['W'][idx]; rng = np.random.default_rng(seed)
    down = np.array([-.75, 0, -.55]) if tan is None else np.array(tan, float); t = down-(n@down)[:, None]*n+rng.normal(0, .25 if tan is not None else .9, n.shape); t -= (t*n).sum(1)[:, None]*n; t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9; b = np.cross(n, t); e = .01
    P = np.stack([v, v+t*e, v+b*e], 1).reshape(-1, 3); F = np.arange(len(P)).reshape(-1, 3)
    o = bl.mesh(name, P, F, smooth=False, attrs={'sz': np.repeat(rng.uniform(.78, 1.2, len(v)), 3), 'rx': np.repeat(v[:, 0], 3), 'rnd': np.repeat(rng.random(len(v)), 3)})
    L.weights(o, np.repeat(W, 3, 0)); L.arm(o); return o
def gn_instances(o, objs, wid=.18):
    """几何节点：每个三角形放一撮（随机选一种），朝法线、对齐切线；'长出' 从 0 到 1 时毛从头往尾长出来；'收到' 是分界线的位置，线前面（靠头）的毛缩小、沉进身体里"""
    coll = bpy.data.collections.new(o.name+'_src')
    for q in objs: coll.objects.link(q)
    ng = bpy.data.node_groups.new(o.name+'_gn', 'GeometryNodeTree'); I = ng.interface
    I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g = I.new_socket('长出', in_out='INPUT', socket_type='NodeSocketFloat'); g.default_value = 1.; g2 = I.new_socket('收到', in_out='INPUT', socket_type='NodeSocketFloat'); g2.default_value = 9.; I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    t = bl.T(ng); gi = t.n('NodeGroupInput', out=None); go = t.n('NodeGroupOutput', out=None); geo, grow, line = gi.outputs[0], gi.outputs[1], gi.outputs[2]
    pts = t.n('GeometryNodeMeshToPoints', out=None, mode='FACES'); t.set(pts.inputs['Mesh'], geo)
    ix = t.n('GeometryNodeInputIndex'); pos = t.n('GeometryNodeInputPosition'); nrm = t.n('GeometryNodeInputNormal')
    def at_vert(off):       # 三角形第 off 个顶点的位置
        s = t.n('GeometryNodeSampleIndex', out=None, data_type='FLOAT_VECTOR', domain='POINT'); t.set(s.inputs['Geometry'], geo)
        t.set([q for q in s.inputs if q.name == 'Value' and q.enabled][0], pos); t.set(s.inputs['Index'], t.add(t.mul(ix, 3.), float(off))); return s.outputs[0]
    p0 = at_vert(0); tv, bv = t.vm('SUBTRACT', at_vert(1), p0), t.vm('SUBTRACT', at_vert(2), p0); nv = t.vm('NORMALIZE', t.vm('CROSS_PRODUCT', tv, bv))
    rot = t.n('FunctionNodeAxesToRotation', out=None, primary_axis='Z', secondary_axis='X'); t.set(rot.inputs[0], nv); t.set(rot.inputs[1], tv)
    def named(nm):
        a = t.n('GeometryNodeInputNamedAttribute', out=None, data_type='FLOAT'); a.inputs['Name'].default_value = nm; return a.outputs[0]
    def onpts(f):            # 顶点上的属性，按三角形编号取
        s = t.n('GeometryNodeSampleIndex', out=None, data_type='FLOAT', domain='POINT'); t.set(s.inputs['Geometry'], geo); t.set([q for q in s.inputs if q.name == 'Value' and q.enabled][0], f); t.set(s.inputs['Index'], t.mul(ix, 3.)); return s.outputs[0]
    rx, sz, rn = onpts(named('rx')), onpts(named('sz')), onpts(named('rnd'))
    front = t.sub(1.15, t.mul(grow, 2.05)); rr = t.add(rx, t.mul(t.sub(rn, .5), .12)); k = t.ss(rr, front, t.add(front, wid)); gone = t.ss(rr, t.sub(line, .11), t.sub(line, .01)); scl = t.mul(sz, t.m('MAXIMUM', t.mul(t.add(k, t.mul(t.m('SINE', t.mul(k, 3.14159)), .35)), t.sub(1., gone)), .04))     # 不能缩到 0：矩阵退化，开运动模糊会崩
    ci = t.n('GeometryNodeCollectionInfo', out=None); ci.inputs['Collection'].default_value = coll; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    sink = t.n('GeometryNodeSetPosition', out=None); t.set(sink.inputs['Geometry'], pts.outputs[0]); t.set(sink.inputs['Offset'], t.scale(nv, t.mul(gone, -.03)))          # 收掉的毛沉到皮底下，不留小点
    inst = t.n('GeometryNodeInstanceOnPoints', out=None)
    for nm, v in (('Points', sink.outputs[0]), ('Instance', ci.outputs[0]), ('Rotation', rot.outputs[0]), ('Scale', t.vec(scl, scl, scl))): t.set(inst.inputs[nm], v)
    inst.inputs['Pick Instance'].default_value = True; ri = t.n('FunctionNodeRandomValue', out=None, data_type='INT')
    t.set([q for q in ri.inputs if q.name == 'Max' and q.enabled][0], len(objs)-1); t.set(inst.inputs['Instance Index'], [q for q in ri.outputs if q.enabled][0]); t.set(go.inputs[0], inst.outputs[0])
    m = o.modifiers.new('毛', 'NODES'); m.node_group = ng; return m, g.identifier, g2.identifier

def poisson(v, cand, sp, seed=5):
    rng = np.random.default_rng(seed); cand = cand.copy(); rng.shuffle(cand); g = {}; out = []; key = np.floor(v/sp).astype(int)
    for i in cand:
        c = key[i]; ok = True
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for e in (-1, 0, 1):
                    for q in g.get((c[0]+a, c[1]+b, c[2]+e), ()):
                        if ((v[q]-v[i])**2).sum() < sp*sp: ok = False
        if ok: out.append(i); g.setdefault(tuple(c), []).append(i)
    return np.array(out)
def wool_coat(L, mat, sp=.043, fuzz=.0135, k=1.22):
    d = L.d; w = d['a_wool'].copy(); v = d['v']; hf = d['a_hoof']; c = np.array([.335, 0, .765]); ax = np.array([.62, 0, .78]); ax /= np.linalg.norm(ax); q = v-c; al = q@ax; w[(np.abs(al) < .034) & (np.linalg.norm(q-al[:, None]*ax, axis=1) < .24)] = 0.      # 项圈那一圈不长毛，免得把红绳埋住
    a = anchors(L, L.name+'_毛卷', poisson(v, np.where(w > .55)[0], sp)); m1 = gn_instances(a, [lock('lock%d' % i, mat, i, turns=(1.35, 1.7, -1.5, -1.9, 1.2, -1.3)[i], size=k*(1., 1.1, .92, 1.05, 1.15, .85)[i]) for i in range(6)])
    bare = np.where((w < .62) & (d['a_wool'] < .62) & (hf < .3) & (d['a_mouth'] < .3) & (d['a_nose'] < .4) & (np.linalg.norm(v-d['eyeL'][:3], axis=1) > EYE_R*1.05) & (np.linalg.norm(v-d['eyeR'][:3], axis=1) > EYE_R*1.05))[0]
    b = anchors(L, L.name+'_短绒', poisson(v, bare, fuzz), tan=(-.5, 0, -.85)); m2 = gn_instances(b, [tuft('tuft%d' % i, mat, 10+i) for i in range(3)])
    L.coat = [(a, *m1), (b, *m2)]; return a, b
