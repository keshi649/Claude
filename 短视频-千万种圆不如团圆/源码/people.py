# 远景里会走路的人：羽绒服、毛线帽、围巾、双肩包、拉杆箱。每帧按姿势重算网格。单位是米，脚下是原点，脸朝 +Y。
from lib import *
V3 = lambda *a: np.array(a, float)
def unit(v): return v / (np.linalg.norm(v) + 1e-9)

def tubeVF(P, rad, seg=16, flat=1.0, side=None, cap=True):
    """沿折线扫管子，rad 每点一个；flat<1 时沿 side 的垂直方向压扁。返回 (顶点, 面, uv)。"""
    P = np.asarray(P, float); n = len(P); rad = np.broadcast_to(np.asarray(rad, float), (n,)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    s = V3(1, 0, 0) if side is None else np.asarray(side, float); N = s[None] - (T @ s)[:, None] * T; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; B = np.cross(T, N); th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = (P[:, None] + rad[:, None, None] * (np.cos(th)[None, :, None] * N[:, None] + flat * np.sin(th)[None, :, None] * B[:, None])).reshape(-1, 3); i = np.arange(n * seg).reshape(n, seg); j = np.roll(i, -1, 1)
    f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); uv = np.stack([np.tile(th / (2 * np.pi), n), np.repeat(L, seg)], -1)
    if cap:
        c0, c1 = len(v), len(v) + 1; v = np.vstack([v, P[:1], P[-1:]]); uv = np.vstack([uv, [[.5, 0]], [[.5, L[-1]]]]); f = np.vstack([f, np.stack([i[0], np.full(seg, c0), np.full(seg, c0), j[0]], -1)[:, [0, 1, 1, 3]] * 0 + np.stack([j[0], i[0], np.full(seg, c0), np.full(seg, c0)], -1), np.stack([i[-1], j[-1], np.full(seg, c1), np.full(seg, c1)], -1)])
    return v, f, uv

def ringsVF(R_, seg=48, p=2.0):
    """一圈圈椭圆叠起来：R_ = [(中心, 半宽 x, 半深 y)…]。p>2 更方。"""
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False); c, s = np.cos(th), np.sin(th); e = 2 / p; X = np.sign(c) * np.abs(c) ** e; Y = np.sign(s) * np.abs(s) ** e; v = np.concatenate([np.stack([m[0] + a * X, m[1] + b * Y, np.full(seg, m[2])], -1) for m, a, b in R_]); n = len(R_); i = np.arange(n * seg).reshape(n, seg); j = np.roll(i, -1, 1)
    f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); uv = np.stack([np.tile(th / (2 * np.pi), n), np.repeat([m[2] for m, _, _ in R_], seg)], -1); return v, f, uv

def sph(c, r, seg=24):
    a = np.linspace(0, np.pi, seg // 2 + 1); th = np.linspace(0, 2 * np.pi, seg, endpoint=False); A, T = np.meshgrid(a, th, indexing='ij'); r = np.broadcast_to(np.asarray(r, float), (3,)); v = np.stack([r[0] * np.sin(A) * np.cos(T), r[1] * np.sin(A) * np.sin(T), r[2] * np.cos(A)], -1).reshape(-1, 3) + np.asarray(c, float); i = np.arange(A.size).reshape(A.shape); j = np.roll(i, -1, 1)
    return v, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), np.stack([T / (2 * np.pi), A / np.pi], -1).reshape(-1, 2)

def ik(h, a, l1, l2, fwd):
    """髋 h、踝 a，膝盖朝 fwd 弯。"""
    d = a - h; L = min(np.linalg.norm(d), (l1 + l2) * .999); u = unit(d); q = (l1 * l1 - l2 * l2 + L * L) / (2 * L); t = math.sqrt(max(0, l1 * l1 - q * q)); w = unit(fwd - (fwd @ u) * u); return h + u * q + w * t

class Fig:
    """一个人：parts[名字] 是网格物体，换姿势就换网格。"""
    def __init__(s, scale): s.e = link(bpy.data.objects.new('fig', None)); s.e.scale = (scale,) * 3; s.o = {}
    def put(s, name, vf, m, smooth=True):
        v, f, uv = vf; me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f); me.from_pydata(v.tolist(), [], [list(dict.fromkeys(map(int, x))) for x in f]) if (f[:, 2] == f[:, 3]).any() else s._fast(me, v, f)
        l = me.uv_layers.new(name='UVMap'); idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel()); me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); me.materials.append(m); me.update()
        if name in s.o: old = s.o[name].data; s.o[name].data = me; bpy.data.meshes.remove(old)
        else: s.o[name] = link(bpy.data.objects.new(name, me)); s.o[name].parent = s.e
    @staticmethod
    def _fast(me, v, f):
        me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(f), 4, np.int32)); me.update(calc_edges=True)

def puff_mat(name, col, dark=.45, seam=.095):
    def f(n):
        u, v, _ = n.sep(n.co('UV')); s = ((v / seam).frac() - .5).abs() * 2; wr = n.noise(n.xyz(u * 30, v * 34, 0), 1, 5, .65); w2 = n.noise(n.xyz(u * 9, v * 60, 3), 1, 3, .5); g = s.step(.80, 1.0)
        return n.bsdf(base=n.mix(col, tuple(x * dark for x in col), g * .8 + wr * .25), rough=.42, sheen=.12, spec=.45, coat=.12, coatr=.3, normal=n.bump((1 - g) * .8 + wr * .5 + w2 * .25, .9, .012))
    return mat(name, f)
def knit_mat(name, col, ku=60, kv=90):
    def f(n): u, v, _ = n.sep(n.co('UV')); a = (u * ku).frac(); st = ((v * kv + ((a - .5).abs() * 1.4)).frac() * math.pi).sin() * (a * math.pi).sin(); return n.bsdf(base=n.mix(tuple(x * .35 for x in col), col, st), rough=.95, sheen=.5, sheent=tuple(min(1, x * 1.3 + .1) for x in col), normal=n.bump(st, 1, .012))
    return mat(name, f)

def hand(M, side=1, s=1.11, skin=None, curl=0.0, u0=.02):
    """真人比例的手（Blender 官方 CC0 底模）。M：手腕处的坐标系，+Y 是手指方向，-Z 是掌心；side=1 右手，-1 左手；curl：每米往掌心弯多少弧度。"""
    k = 'hand%.2f' % curl; me = bpy.data.meshes.get(k)
    if me is None:
        with bpy.data.libraries.load(f'{MB}/hbm/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend', link=False) as (a, b): b.objects = ['Hand  - Realistic']
        o = b.objects[0]; me = o.data.copy(); me.name = k; bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(skin); n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        if curl: u, p = -v[:, 2].copy(), v[:, 1].copy(); t = curl * np.maximum(0, u - u0); v[:, 2] = -np.where(t > 0, u0 + np.sin(t) / curl - p * np.sin(t), u); v[:, 1] = np.where(t > 0, (1 - np.cos(t)) / curl + p * np.cos(t), p)
        me.vertices.foreach_set('co', v.ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    o = link(bpy.data.objects.new('hand', me)); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1
    o.matrix_world = M @ Matrix.Diagonal((side * s, s, s, 1)) @ Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1))); return o

def gait(tau, L, j, stance=.62, lift=.13):
    """第 j 只脚（0/1）在第 tau 步时沿路的位置、离地高度、脚尖下压角。"""
    c = (tau + j) / 2; k = math.floor(c); u = c - k; p0 = (2 * k - j) * L
    if u < stance: q = u / stance; hl = max(0, (q - .62) / .38); return p0 + .30 * L, 0.0, hl * .75, hl
    q = (u - stance) / (1 - stance); e = q * q * (3 - 2 * q); return p0 + .30 * L + 2 * L * e, lift * math.sin(math.pi * q) ** .9, .75 * (1 - q) ** 1.5 - .35 * math.sin(math.pi * q) * q, max(0, 1 - q * 2.2)

def quilt(z, seam=.095, amt=.05): return 1 + amt * np.abs(np.sin(np.pi * np.asarray(z) / seam)) ** .55

class Traveller(Fig):
    """拖着箱子回家的人。"""
    def __init__(s, scale):
        super().__init__(scale); s.coat = puff_mat('coat', (.040, .060, .110)); s.pants = mat('pants', lambda n: n.bsdf(base=n.mix((.020, .022, .030), (.045, .048, .060), n.noise(None, 14, 4)), rough=.85)); s.boot = mat('boot', lambda n: n.bsdf(base=n.mix((.10, .050, .022), (.055, .026, .012), n.noise(None, 16, 4)), rough=.5)); s.sole = mat('sole', base=(.03, .028, .026), rough=.8)
        s.sc = knit_mat('scarf', (.62, .020, .020), 14, 55); s.hat = knit_mat('hat', (.60, .56, .48), 44, 14); s.skin = mat('sk2', base=(.50, .29, .20), rough=.5); s.hair = mat('hr2', lambda n: n.bsdf(base=(.012, .010, .010), rough=.4, normal=n.bump(n.noise(n.map(n.co(), scale=(40, 40, 4)), 2, 4), .6, .01))); s.glove = knit_mat('glove', (.09, .09, .10), 20, 60)
        s.bag = mat('bag', lambda n: n.bsdf(base=n.mix((.16, .115, .070), (.105, .073, .044), n.noise(None, 60, 3)), rough=.8, normal=n.bump(n.noise(None, 90, 2), .5, .004))); s.strap = mat('strap', base=(.05, .036, .024), rough=.7); s.gift = mat('gift', lambda n: n.bsdf(base=n.mix((.64, .018, .014), (.92, .62, .22), (((n.sep(n.co('UV'))[1] - .17).abs()).lt(.010))), rough=.35, coat=.3)); s.gold = mat('gold2', base=(.92, .62, .22), metal=1, rough=.3); s.red2 = mat('red2', base=(.66, .015, .012), rough=.5)
    def pose(s, tau, L, crouch=0.0, hug=0.0, pull=1.0, amp=1.0, f=0):
        """tau：走到第几步；crouch：蹲下多少；hug：两臂向前抱多少；pull：右手还拉不拉箱子。"""
        y0 = tau * L; k = crouch; bob = .022 * math.cos(2 * math.pi * tau) * amp; sway = .022 * math.sin(math.pi * tau) * amp; hz = .90 - bob - .50 * k; lean = .07 + .34 * k; X = V3(1, 0, 0)
        for j, sd in ((0, -1), (1, 1)):
            p, up, pit, hl = gait(tau, L, j); p = p * amp + (y0 + (0.10 if j == 0 else -.12)) * (1 - amp) if amp < 1 else p
            if k > 0: p = p * (1 - k) + (y0 + (.26 if j == 0 else -.30)) * k; pit = pit * (1 - k) + (0 if j == 0 else .95) * k; up *= 1 - k; hl = hl * (1 - k) + (0 if j == 0 else .8) * k
            an = V3(sd * .095, p + .02 * hl, .115 + up + .11 * hl); hp = V3(sd * .085 + sway, y0 - .02 - .05 * k, hz); kn = ik(hp, an, .435, .435, V3(sd * .08, 1, .1)); t = np.linspace(0, 1, 9)[:, None]
            P = np.vstack([hp * (1 - t) + kn * t, (kn * (1 - t) + an * t)[1:]]); w = np.interp(np.arange(len(P)), [0, 8, 10, 16], [.095, .068, .064, .058]) * (1 + .03 * np.sin(np.arange(len(P)) * 2.4)); s.put('leg%d' % j, tubeVF(P, w, 18), s.pants)
            # 靴子：鞋筒加鞋身
            c, q = math.cos(pit), math.sin(pit); rot = lambda y, z: V3(0, y * c + z * q, z * c - y * q); toe = lambda y, z: an + rot(y, z)
            Pb = [toe(-.075, -.100), toe(-.085, -.055), toe(-.02, -.045), toe(.06, -.060), toe(.13, -.080), toe(.185, -.095)]; s.put('boot%d' % j, tubeVF(Pb, [.030, .050, .056, .050, .042, .022], 18, side=X), s.boot); s.put('shaft%d' % j, tubeVF([an + rot(-.015, -.07), an + (kn - an) * .10, an + (kn - an) * .34, an + (kn - an) * .40], [.052, .060, .068, .072], 20), s.boot); s.put('sole%d' % j, tubeVF([toe(-.105, -.108), toe(-.06, -.110), toe(.06, -.110), toe(.15, -.110), toe(.20, -.104)], [.034, .046, .048, .044, .020], 14, .38, X), s.sole)
        # 大衣：肩到大腿，绗缝一格一格鼓起来
        z = np.array([1.505, 1.48, 1.445, 1.40, 1.33, 1.24, 1.12, 1.0, .88, .76, .64, .54, .50, .505, .56]); a = np.array([.088, .125, .175, .212, .232, .236, .228, .222, .232, .246, .258, .264, .258, .235, .22]); b = np.array([.080, .095, .115, .132, .150, .158, .156, .152, .160, .168, .176, .180, .176, .16, .15]); zz = np.concatenate([np.interp(np.linspace(0, 12, 92), np.arange(13), z[:13]), z[13:]]); aa = np.concatenate([np.interp(np.linspace(0, 12, 92), np.arange(13), a[:13]), a[13:]]); bb = np.concatenate([np.interp(np.linspace(0, 12, 92), np.arange(13), b[:13]), b[13:]]); qz = quilt(zz); qz[-2:] = 1; qz[:6] = 1
        top = hz + .605 - .10 * k; bot = max(.03, hz - .40 + .20 * k); zn = bot + (zz - .50) / 1.005 * (top - bot); u = (zz - .50) / 1.005; R_ = []; wd = 1 + .10 * k
        for i in range(len(zz)): yy = y0 + (zn[i] - hz) * math.tan(lean) if zn[i] > hz else y0 - .03 * (1 - u[i]) + .06 * k; R_.append((V3(sway * (1 - .3 * u[i]) + .010 * math.sin(math.pi * tau) * (1 - u[i]) * amp, yy, zn[i]), aa[i] * qz[i] * wd, bb[i] * qz[i] * (wd + .25 * k * (1 - u[i])) + .02 * abs(math.sin(math.pi * tau)) * (1 - u[i]) * amp))
        s.put('coat', ringsVF(R_, 72, 2.3), s.coat); ch = V3(sway * .7, y0 + (top - hz) * math.tan(lean), top); shz = top - .085
        # 帽兜堆在颈后，围巾绕一圈，一头垂在背上
        s.put('hood', tubeVF([ch + V3(.13 * math.cos(t), -.045 + .085 * math.sin(t) * -1, .005 + .018 * math.sin(t)) for t in np.linspace(-.35, math.pi + .35, 24)], .048 + .012 * np.sin(np.linspace(0, math.pi, 24)), 16), s.coat)
        s.put('scarf', tubeVF([ch + V3(.088 * math.cos(t), .012 + .080 * math.sin(t), .055 + .018 * math.sin(t * 2 + .5)) for t in np.linspace(0, 2 * math.pi * 1.02, 34)], .046, 16), s.sc); sw = .05 * math.sin(math.pi * tau + .6) * amp + .015 * math.sin(f * .11); g = np.linspace(0, 1, 16); s.put('tail', tubeVF(np.stack([ch[0] - .072 + sw * g ** 1.5, ch[1] - .105 - .115 * np.sin(np.clip(g * 1.7, 0, 1.57)) - .05 * k * g, ch[2] + .05 - .50 * g], -1), .050, 16, .26, X), s.sc)
        # 头：毛线帽、后脑勺的头发、耳朵
        hd = ch + V3(0, .025 + .03 * k, .185 - .015 * k); s.put('neck', tubeVF([ch + V3(0, .0, -.02), hd + V3(0, 0, -.06)], .055, 16), s.skin); s.put('head', sph(hd, (.074, .092, .108)), s.skin); s.put('hairb', sph(hd + V3(0, -.012, -.012), (.081, .094, .103)), s.hair)
        for sd in (-1, 1): s.put('ear%d' % sd, sph(hd + V3(sd * .080, .008, -.014), (.012, .020, .030), 12), s.skin)
        zc = np.linspace(-.005, .148, 22); s.put('hat', ringsVF([(hd + V3(0, -.006 - .10 * max(0, h - .09), h), .092 * math.sqrt(max(.004, 1 - max(0, (h - .03) / .121) ** 2.4)), .108 * math.sqrt(max(.004, 1 - max(0, (h - .03) / .121) ** 2.4))) for h in zc], 40), s.hat); s.put('brim', ringsVF([(hd + V3(0, -.006, h), .092 + .009 * math.sin(math.pi * (h + .022) / .062) ** .5, .108 + .009 * math.sin(math.pi * (h + .022) / .062) ** .5) for h in np.linspace(-.0219, .0399, 9)], 40), s.hat)
        # 手臂：左手提年货跟着步子摆，右手在身后拉着箱子；抱孩子时两臂向前
        sg = math.sin(math.pi * tau) * amp; BR = {}
        for sd in (-1, 1):
            sh = V3(ch[0] + sd * .198, ch[1] - .015, shz - .015); free = V3(ch[0] + sd * .268, y0 + (.05 + .20 * sg), hz - .07) if sd < 0 else V3(ch[0] + .300, y0 - .30 + .02 * sg, hz - .06); rest = V3(ch[0] + sd * .27, y0 + .02, hz - .10); hold = V3(ch[0] + sd * .17, y0 + .50, hz + .22); w = free if sd < 0 else free * pull + rest * (1 - pull); w = w * (1 - hug) + hold * hug; el = ik(sh, w, .285, .275, V3(sd * .55, -1, -.2) * (1 - hug) + V3(sd * 1.2, -.1, -.5) * hug); t = np.linspace(0, 1, 16)[:, None]; P = np.vstack([sh * (1 - t) + el * t, (el * (1 - t) + w * t)[1:]]); L_ = np.linspace(0, .56, len(P)); r = np.interp(L_, [0, .06, .28, .50, .56], [.080, .084, .074, .062, .050]) * quilt(L_, .095, .07); s.put('arm%d' % sd, tubeVF(P, r, 22), s.coat); d = unit(w - el); s.put('hand%d' % sd, tubeVF([w - d * .01, w + d * .05, w + d * .095, w + d * .115], [.036, .045, .040, .018], 14), s.glove); BR[sd] = w + d * .07
        # 双肩包
        bz = np.linspace(-.24, .24, 26); tl = math.tan(lean); bn = .200 + .075 * k; m = ch + V3(0, -.33 * math.sin(lean) - bn * math.cos(lean), -.33 * math.cos(lean) + bn * math.sin(lean)); s.put('pack', ringsVF([(m + V3(0, h * tl + .012 * math.sin(h * 9), h), .162 * (1 - abs(h / .245) ** 5) ** .5 + .004, .092 * (1 - abs(h / .245) ** 5) ** .5 + .004) for h in bz], 48, 3.4), s.bag); s.put('pocket', ringsVF([(m + V3(0, -.078 + h * tl, h - .075), .118 * (1 - abs(h / .118) ** 5) ** .5 + .003, .042 * (1 - abs(h / .118) ** 5) ** .5 + .003) for h in np.linspace(-.117, .117, 16)], 40, 3.4), s.bag); s.put('lid', tubeVF([m + V3(x, -.060 + .20 * tl, .150) for x in np.linspace(-.135, .135, 10)], .014, 10), s.strap)
        for sd in (-1, 1): s.put('st%d' % sd, tubeVF([m + V3(sd * .085, .06 + .2 * tl, .225), ch + V3(sd * .118, -.055, -.028), ch + V3(sd * .128, .045, -.045), ch + V3(sd * .13, .115, -.16)], .020, 10, .4, X), s.strap)
        s.put('charm', sph(m + V3(.085, -.105 + .012 * math.sin(math.pi * tau), -.005), (.020, .010, .026), 12), s.red2)
        s.hand_r = BR[1]; return y0

class Case(Fig):
    """拉杆箱。"""
    def __init__(s, scale):
        super().__init__(scale); s.m = mat('case', lambda n: n.bsdf(base=n.mix((.42, .44, .45), (.30, .32, .33), n.noise(None, 9, 5)), rough=.30, metal=.25, coat=.4, coatr=.12, normal=n.bump(((n.sep(n.co('UV'))[0] * 60).sin() * .5 + .5).step(.35, .65), .7, .008))); s.k = mat('ck', base=(.02, .02, .022), rough=.5); s.al = mat('cal', base=(.75, .76, .78), metal=1, rough=.25); s.tag = mat('ctag', base=(.68, .02, .02), rough=.5)
        W_, D_, H_ = .195, .125, .56; h = np.linspace(0, H_, 30); k = lambda q: (1 - np.abs((q - H_ / 2) / (H_ / 2 + .001)) ** 9) ** .4
        s.put('body', ringsVF([(V3(0, 0, .055 + q), W_ * k(q) + .003, D_ * k(q) + .003) for q in h], 64, 5), s.m)
        for x in (-1, 1):
            for y in (-1, 1): s.put('w%d%d' % (x, y), sph((x * .15, y * .085, .028), (.016, .028, .028), 14), s.k)
            s.put('rod%d' % x, tubeVF([(x * .075, -.02, .58), (x * .075, -.02, 1.02)], .0085, 10), s.al); s.put('foot%d' % x, tubeVF([(x * .15, -.10, .05), (x * .15, .10, .05)], .014, 8), s.k)
        s.put('grip', tubeVF([(-.095, -.02, 1.02), (-.07, -.02, 1.035), (.07, -.02, 1.035), (.095, -.02, 1.02)], .015, 12), s.k); s.put('tag', ringsVF([(V3(.10, -.135, q), .030, .003) for q in (.40, .405, .47, .475)], 12, 6), s.tag); s.gift = mat('gift', lambda n: n.bsdf(base=n.mix((.64, .018, .014), (.92, .62, .22), ((n.sep(n.co('UV'))[1] - .80).abs()).lt(.012)), rough=.35, coat=.3)); s.put('bagg', ringsVF([(V3(-.02, -.015, q), .115, .058) for q in (.622, .625, .72, .80, .895, .90)], 40, 9), s.gift, False); s.put('hdl', tubeVF([(-.05, 0, .615), (-.04, 0, .638), (.04, 0, .638), (.05, 0, .615)], .010, 10), s.k)
    def place(s, x, y, tilt, z=0): s.e.location = Vector((x, y, z)); s.e.rotation_euler = (tilt, 0, 0)

class Child(Fig):
    """跑过来的孩子，脸朝 -Y（对着镜头）。"""
    def __init__(s, scale):
        super().__init__(scale); s.coat = puff_mat('ccoat', (.66, .055, .035), .4, .07); s.pants = mat('cp', base=(.06, .08, .16), rough=.85); s.boot = mat('cb', base=(.62, .42, .12), rough=.5); s.skin = mat('csk', lambda n: n.bsdf(base=(.72, .44, .33), rough=.5, sss=.2, ssss=.01)); s.hat = knit_mat('chat', (.72, .60, .40), 40, 12); s.pom = mat('pom', lambda n: n.bsdf(base=(.85, .80, .70), rough=1, normal=n.bump(n.noise(None, 90, 3), 1, .02))); s.eye = mat('ceye', base=(.01, .008, .008), rough=.1); s.hr = mat('chr', base=(.012, .010, .010), rough=.5); s.ch = mat('cheek', base=(.80, .30, .24), rough=.6); s.mit = knit_mat('mit', (.80, .72, .55), 18, 50); s.sc = knit_mat('csc', (.10, .30, .26), 12, 50)
    def pose(s, tau, L, run=1.0, hug=0.0, f=0):
        y0 = 0; bob = .035 * abs(math.sin(math.pi * tau)) * run; hz = .43 + bob; lean = .16 * run + .10 * hug; F = -1
        for j, sd in ((0, -1), (1, 1)):
            c = (tau + j) / 2; u = c - math.floor(c); p = .20 * math.cos(2 * math.pi * u) * run; up = .15 * max(0, -math.sin(2 * math.pi * u)) * run; an = V3(sd * .065, F * p + .05 * run * (up > .02), .075 + up); hp = V3(sd * .055, 0, hz); kn = ik(hp, an, .205, .20, V3(0, F, .1)); t = np.linspace(0, 1, 7)[:, None]; P = np.vstack([hp * (1 - t) + kn * t, (kn * (1 - t) + an * t)[1:]]); s.put('leg%d' % j, tubeVF(P, .056, 14), s.pants); s.put('boot%d' % j, tubeVF([an + V3(0, .04, -.045), an + V3(0, .02, -.03), an + V3(0, -.05, -.045), an + V3(0, -.095, -.055)], [.035, .050, .044, .020], 14), s.boot)
        z = np.linspace(.27, .80, 46) + bob; q = (z - z[0]) / (z[-1] - z[0]); a = np.interp(q, [0, .1, .55, .82, .94, 1], [.150, .158, .150, .135, .085, .062]); b = np.interp(q, [0, .1, .55, .82, .94, 1], [.128, .134, .125, .105, .075, .058]); s.put('coat', ringsVF([(V3(0, F * (h - hz) * math.tan(lean), h), x * w, y * w) for h, x, y, w in zip(z, a, b, quilt(z, .07, .07))], 56, 2.2), s.coat); ch = V3(0, F * (z[-1] - hz) * math.tan(lean), z[-1]); s.put('sc', tubeVF([ch + V3(.070 * math.cos(t), .062 * math.sin(t), .012) for t in np.linspace(0, 2 * math.pi * 1.02, 26)], .034, 12), s.sc)
        hd = ch + V3(0, F * .02, .125); s.put('head', sph(hd, (.094, .098, .104)), s.skin); s.put('hairb', sph(hd + V3(0, .016, .012), (.101, .098, .104)), s.hr); s.put('fr', sph(hd + V3(0, -.030, .060), (.082, .066, .040)), s.hr); zc = np.linspace(.020, .128, 16); s.put('hat', ringsVF([(hd + V3(0, .008, h), .110 * math.sqrt(max(.004, 1 - ((h - .02) / .110) ** 2.3)), .112 * math.sqrt(max(.004, 1 - ((h - .02) / .110) ** 2.3))) for h in zc], 36), s.hat); s.put('brim', tubeVF([hd + V3(.108 * math.cos(t), .008 + .110 * math.sin(t), .030) for t in np.linspace(0, 2 * math.pi * 1.01, 30)], .017, 10), s.hat)
        for sd in (-1, 1): s.put('pom%d' % sd, sph(hd + V3(sd * .075, .01, .128), .036, 18), s.pom); s.put('eye%d' % sd, sph(hd + V3(sd * .036, -.091, .000), (.0105, .006, .014), 12), s.eye); s.put('chk%d' % sd, sph(hd + V3(sd * .054, -.078, -.034), (.017, .009, .012), 12), s.ch)
        s.put('mouth', tubeVF([hd + V3(x, -.094 + abs(x) * .3, -.044 + 14 * x * x) for x in np.linspace(-.022, .022, 7)], .0042, 6), s.eye)
        for sd in (-1, 1):
            sh = ch + V3(sd * .100, 0, -.075); sg = math.sin(math.pi * tau + (0 if sd > 0 else math.pi)) * run; op = V3(sd * .31, F * (.16 + .03 * sg), .70 + .05 * sg + bob); hg = V3(sd * .13, F * .40, .86); w = op * (1 - hug) + hg * hug; el = ik(sh, w, .15, .15, V3(sd, .4, -.6)); t = np.linspace(0, 1, 9)[:, None]; P = np.vstack([sh * (1 - t) + el * t, (el * (1 - t) + w * t)[1:]]); s.put('arm%d' % sd, tubeVF(P, np.interp(np.arange(len(P)), [0, 3, 16], [.052, .056, .044]) * quilt(np.linspace(0, .3, len(P)), .07, .08), 16), s.coat); s.put('hand%d' % sd, sph(w + unit(w - el) * .025, (.034, .034, .036), 14), s.mit)

class Elder(Fig):
    """站在屋门口的老人，脸朝 -Y。"""
    def __init__(s, scale, H=1.55, coat=(.22, .035, .10), hair=(.55, .54, .53), apron=None, bun=True, shawl=(.55, .42, .24)):
        super().__init__(scale); i = '%.2f' % H; s.H = H; s.coat = mat('ecoat' + i, lambda n: n.bsdf(base=n.mix(coat, tuple(c * .6 for c in coat), n.noise(None, 12, 4)), rough=.85, normal=n.bump(n.noise(n.map(n.co(), scale=(1, 1, .3)), 9, 4), .8, .02))); s.pants = mat('ep' + i, base=(.03, .03, .035), rough=.9); s.skin = mat('esk' + i, base=(.58, .36, .26), rough=.5); s.hair = mat('ehr' + i, base=hair, rough=.6); s.apr = mat('eapr' + i, base=apron, rough=.9) if apron else None; s.bun = bun; s.shw = knit_mat('eshw' + i, shawl, 14, 40)
    def pose(s, wave=0.0, lean=.05, t=0):
        k = s.H / 1.55; F = -1
        for sd in (-1, 1): s.put('leg%d' % sd, tubeVF([V3(sd * .085, 0, .70) * k, V3(sd * .085, -.01, .35) * k, V3(sd * .085, 0, .06) * k], [.085, .072, .060], 14), s.pants); s.put('sh%d' % sd, tubeVF([V3(sd * .085, .05, .035) * k, V3(sd * .085, -.05, .040) * k, V3(sd * .085, -.14, .030) * k], [.040, .048, .025], 12), s.pants)
        z = np.linspace(.50, 1.31, 40); q = (z - .5) / .81; a = np.interp(q, [0, .3, .6, .84, .94, 1], [.205, .195, .198, .165, .10, .06]); b = np.interp(q, [0, .3, .6, .86, .96, 1], [.165, .160, .150, .120, .085, .065]); s.put('coat', ringsVF([(V3(0, F * (h - .5) * lean, h) * k, x * k, y * k) for h, x, y in zip(z, a, b)], 48, 2.2), s.coat); ch = V3(0, F * .81 * lean, 1.31) * k; hd = ch + V3(0, F * .03, .128) * k; s.put('shawl', tubeVF([ch + V3(.082 * math.cos(t), .076 * math.sin(t), .012) * k for t in np.linspace(0, 2 * math.pi * 1.02, 26)], .036 * k, 12), s.shw); k *= 1.0; hk = 1.17; s.put('neck', tubeVF([ch, hd], .048 * k, 12), s.skin); s.put('head', sph(hd, (.076 * k * hk, .088 * k * hk, .102 * k * hk)), s.skin); s.put('hr', sph(hd + V3(0, .012, .034) * k * hk, (.088 * k * hk, .098 * k * hk, .086 * k * hk)), s.hair); s.put('hr2', sph(hd + V3(0, .040, -.010) * k * hk, (.086 * k * hk, .070 * k * hk, .090 * k * hk)), s.hair); s.eye = bpy.data.materials.get('eeye') or mat('eeye', base=(.012, .008, .008), rough=.2)
        for sd in (-1, 1): s.put('ey%d' % sd, sph(hd + V3(sd * .029, -.080, -.004) * k * hk, np.array([.010, .006, .008]) * k * hk, 10), s.eye); s.put('er%d' % sd, sph(hd + V3(sd * .078, .004, -.012) * k * hk, np.array([.012, .020, .028]) * k * hk, 10), s.skin)
        s.put('smile', tubeVF([hd + V3(x, -.079 + abs(x) * .4, -.050 + 11 * x * x) * k * hk for x in np.linspace(-.026, .026, 7)], .0045 * k * hk, 6), s.eye)
        if s.bun: s.put('bun', sph(hd + V3(0, .115, .075) * k, .046 * k, 16), s.hair)
        if s.apr: s.put('apr', ringsVF([(V3(0, F * ((h - .5) * lean + .02), h) * k, x * k, y * k) for h, x, y in zip(np.linspace(.42, 1.10, 12), np.interp(np.linspace(0, 1, 12), [0, 1], [.175, .125]), np.interp(np.linspace(0, 1, 12), [0, 1], [.168, .148]))], 40, 2.2), s.apr)
        for sd in (-1, 1):
            sh = ch + V3(sd * .140, 0, -.095) * k; w = V3(sd * .10, F * .20, .92) * k if not (sd > 0 and wave) else V3(.36 + .07 * math.sin(t), F * .10, 1.52 + .02 * math.cos(t)) * k * wave + V3(.10, F * .20, .92) * k * (1 - wave); el = ik(sh, w, .25 * k, .24 * k, V3(sd * .7, .5, -1)); u = np.linspace(0, 1, 9)[:, None]; P = np.vstack([sh * (1 - u) + el * u, (el * (1 - u) + w * u)[1:]]); s.put('arm%d' % sd, tubeVF(P, np.interp(np.arange(len(P)), [0, 1, 2, 5, 16], [.030, .058, .066, .062, .048]) * k, 16), s.coat); s.put('hand%d' % sd, sph(w + unit(w - el) * .035, np.array([.036, .026, .046]) * k, 12), s.skin)
