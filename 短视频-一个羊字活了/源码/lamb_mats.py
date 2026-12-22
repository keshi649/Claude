"""小羊的材质：每种手艺一套。返回 {部件: 材质}"""
import bl
from bl import material as M

# 每只羊都一样的：眼睛、高光、红绳、铜铃
def common():
    def eye(t):
        x, y, z = t.xyz(t.coord('Object')); r = t.m('SQRT', t.add(t.mul(x, x), t.mul(y, y)))
        iris = t.ss(r, .024, .050); c = t.mix(iris, (.010, .006, .004), (.115, .045, .014)); c = t.mix(t.ss(r, .050, .057), c, (.012, .008, .006))
        return t.bsdf(c, .04, Coat_Weight=1., Coat_Roughness=.01)
    def cord(t):
        x = t.noise(t.coord('Object'), 260, 2); return t.bsdf(t.mix(x, (.36, .008, .010), (.72, .030, .024)), .55, normal=t.bump(x, .002, .6), Sheen_Weight=.35, Sheen_Roughness=.4)
    def brass(t):
        x = t.noise(t.coord('Object'), 60, 4); return t.bsdf(t.mix(x, (.78, .47, .13), (.95, .70, .30)), t.lin(x, 0, 1, .16, .34), Metallic=1.)
    return dict(eye=M('羊眼', eye), glint=M('眼高光', lambda t: t.emit((1, .98, .95), 3.)), cord=M('红绳', cord), bell=M('铜铃', brass), slot=M('铃缝', lambda t: t.bsdf((.015, .008, .004), .6)))

def face(t, base, nose=(.30, .13, .12), mouth=(.16, .07, .06), blush=(.90, .42, .36), kb=.55):
    """脸上的东西：腮红、鼻头、嘴线（给有颜色的几种材质用）"""
    c = t.mix(t.mul(t.attr('blush'), kb), base, blush); c = t.mix(t.attr('nose'), c, nose); return t.mix(t.attr('mouth'), c, mouth)
def lid_rim(t, base, dark=(.02, .012, .01)):
    """眼皮边上一圈深色，像眼线"""
    x, y, z = t.xyz(t.coord('Object')); return t.mix(t.ss(z, .010, .003), base, dark)
def curl_h(t):
    """羊毛卷的高低：螺旋一圈圈鼓起，卷与卷之间有沟"""
    return t.mul(t.attr('wool'), t.mul(t.attr('edge'), t.add(t.mul(t.attr('ridge'), .55), t.mul(t.attr('dome'), .9))))

def porcelain():
    white = (.86, .89, .92); blue = (.012, .045, .30)
    def cobalt(t, mask):
        """青花料：浓淡不匀，边上深、中间淡"""
        n = t.noise(t.attr('rest', 'Vector'), 34, 4, .6); c = t.mix(n, (.010, .035, .22), (.045, .16, .56)); return t.mix(mask, white, c)
    def glaze(t, c, h=None):
        n = t.noise(t.coord('Object'), 9, 2)
        nm = t.bump(h, .010, .8) if h is not None else None
        return t.bsdf(c, .10, normal=nm, Coat_Weight=1., Coat_Roughness=.03, Coat_IOR=1.5, Specular_IOR_Level=.5)
    def body(t):
        r = t.attr('ridge'); w = t.attr('wool'); e = t.attr('edge'); n = t.noise(t.attr('rest', 'Vector'), 55, 3)
        line = t.ss(t.add(r, t.mul(t.sub(n, .5), .5)), .34, .16)             # 螺旋的沟里画蓝线
        cell = t.ss(e, .55, .25); m = t.mul(w, t.m('MAXIMUM', t.mul(line, t.ss(t.attr('cellr'), 1.05, .85)), t.mul(cell, .55)))
        wash = t.mul(w, t.mul(t.ss(t.attr('cellr'), .35, 1.), .22)); m = t.m('MAXIMUM', m, wash)
        m = t.m('MAXIMUM', m, t.attr('hoof')); m = t.m('MAXIMUM', m, t.mul(t.attr('mouth'), .95)); m = t.m('MAXIMUM', m, t.mul(t.attr('nose'), .85))
        c = cobalt(t, m); c = t.mix(t.mul(t.attr('blush'), .35), c, (.85, .45, .42)); return glaze(t, c, curl_h(t))
    def horn(t): return glaze(t, cobalt(t, t.lin(t.attr('ring'), 0, 1, .95, .45)))
    def ear(t): return glaze(t, cobalt(t, t.m('MAXIMUM', t.mul(t.ss(t.attr('inner'), .25, .9), .5), t.ss(t.attr('u'), .86, 1.))))
    return dict(body=M('瓷身', body), horn=M('瓷角', horn), ear=M('瓷耳', ear), lid=M('瓷眼皮', lambda t: glaze(t, lid_rim(t, white, (.01, .03, .16)))))

def wood():
    """黄杨木雕：木纹、刀痕，沟里积着墨"""
    def tex(t, dark=0.):
        p = t.attr('rest', 'Vector'); q = t.n('ShaderNodeMapping', out=None); t.set(q.inputs[0], p); q.inputs['Scale'].default_value = (1.1, 7., 7.); g = q.outputs[0]
        n = t.noise(g, 3.2, 6, .62, .35); rings = t.m('FRACT', t.mul(t.add(n, t.noise(g, 1.1, 2)), 5.)); fine = t.noise(t.vm('MULTIPLY', p, (9, 160, 160)), 1., 3)
        c = t.ramp(n, [(.25, (.62, .375, .160)), (.5, (.86, .60, .30)), (.75, (.97, .77, .46))]); c = t.mixc('MULTIPLY', .50, c, t.ramp(rings, [(0, (.62, .50, .40)), (.35, (1, 1, 1)), (1, (.92, .88, .84))]))
        return t.mixc('MULTIPLY', .5, c, t.ramp(fine, [(.35, (.60, .52, .45)), (.6, (1, 1, 1))])), fine
    def body(t):
        c, fine = tex(t); h = curl_h(t); groove = t.mul(t.attr('wool'), t.ss(t.mul(t.attr('edge'), t.add(t.mul(t.attr('ridge'), .7), .3)), .46, .12))
        c = t.mix(t.mul(groove, .78), c, (.050, .020, .008)); c = t.mix(t.attr('hoof'), c, (.035, .016, .008)); c = t.mix(t.attr('nose'), c, (.16, .05, .02)); c = t.mix(t.attr('mouth'), c, (.03, .012, .006))
        facet = t.voro(t.attr('rest', 'Vector'), 34, 'F1'); hh = t.add(h, t.mul(t.sub(1., t.attr('wool')), t.mul(facet, .55)))
        return t.bsdf(c, t.lin(fine, .3, .7, .34, .52), normal=t.bump(t.add(hh, t.mul(fine, .05)), .016, 1.), Coat_Weight=.25, Coat_Roughness=.25)
    def horn(t): c, f = tex(t); return t.bsdf(t.mixc('MULTIPLY', 1., c, t.mix(t.attr('ring'), (.35, .25, .2), (.8, .72, .62))), .42)
    def ear(t): c, f = tex(t); return t.bsdf(t.mix(t.mul(t.attr('inner'), .45), c, (.20, .075, .028)), .45, normal=t.bump(f, .004, .5))
    def lid(t): return t.bsdf(lid_rim(t, (.76, .48, .22)), .45)
    return dict(body=M('木身', body), horn=M('木角', horn), ear=M('木耳', ear), lid=M('木眼皮', lid))

def wool():
    """羊毛羊的皮肤：毛由 wool_coat() 另外铺；这里是脸、腿的绒面"""
    skin, body_c = (.93, .82, .73), (.88, .78, .68)
    def body(t):
        n = t.noise(t.attr('rest', 'Vector'), 90, 3); c = t.mix(t.attr('wool'), skin, body_c); c = t.mixc('MULTIPLY', .25, c, t.ramp(n, [(.3, (.72, .66, .6)), (.7, (1, 1, 1))]))
        c = face(t, c, (.62, .30, .28), (.30, .13, .11), (.95, .46, .40), .7); c = t.mix(t.attr('hoof'), c, (.045, .030, .026))
        return t.bsdf(c, .75, normal=t.bump(n, .004, .5), Sheen_Weight=.6, Sheen_Roughness=.35)
    def horn(t):
        n = t.noise(t.attr('rest', 'Vector'), 40, 3); return t.bsdf(t.mix(t.add(t.mul(t.attr('ring'), .7), t.mul(n, .3)), (.30, .17, .075), (.78, .56, .30)), .38, Coat_Weight=.3, Coat_Roughness=.2)
    def ear(t): return t.bsdf(t.mix(t.ss(t.attr('inner'), .15, .85), (.88, .78, .68), (.93, .50, .46)), .7, Sheen_Weight=.7, Sheen_Roughness=.35)
    return dict(body=M('毛身', body), horn=M('毛角', horn), ear=M('毛耳', ear), lid=M('毛眼皮', lambda t: t.bsdf(lid_rim(t, (.88, .72, .62)), .6, Sheen_Weight=.4)))
def fleece():
    def f(t):
        i = t.n('ShaderNodeObjectInfo', out=None); r = i.outputs['Random']; h = t.n('ShaderNodeHairInfo', out=None).outputs['Intercept']
        c = t.mix(r, (.93, .87, .78), (.99, .97, .93)); c = t.mix(t.ss(h, .0, .5), t.mixc('MULTIPLY', 1., c, (.80, .70, .60)), c)
        return t.adds(t.mixs(.30, t.n('ShaderNodeBsdfDiffuse', [c, .6]), t.n('ShaderNodeBsdfTranslucent', [c])), t.emit(c, .20))
    return M('羊毛', f)

def pearl():
    """螺钿：黑漆底上拼贝壳片，片与片之间露出黑漆和金线；每片的虹彩方向不同"""
    lac = dict(Coat_Weight=1., Coat_Roughness=.02)
    def shell(t, cells, gap, scale=1.):
        p = t.attr('rest', 'Vector'); rnd = t.voro(p, cells, 'F1', 'Color'); r1, r2, r3 = t.xyz(rnd); d = t.voro(p, cells, 'DISTANCE_TO_EDGE')
        w = t.noise(t.vm('ADD', t.scale(p, 26.), t.scale(rnd, 30.)), 1., 3, .6, 1.2)
        hue = t.m('FRACT', t.add(t.mul(r1, .55), t.add(t.mul(w, .55), .30)))
        c = t.ramp(hue, [(0, (.20, .80, .62)), (.2, (.28, .62, .95)), (.4, (.62, .40, .95)), (.6, (.98, .45, .66)), (.8, (.95, .80, .52)), (1, (.20, .80, .62))])
        c = t.mix(.42, c, (.93, .95, .97)); lw = t.n('ShaderNodeLayerWeight', [.35], out=None).outputs[1]; c = t.mix(t.mul(lw, .55), c, t.ramp(t.m('FRACT', t.add(hue, .35)), [(0, (.2, .9, .7)), (.33, (.5, .4, 1.)), (.66, (1., .5, .6)), (1, (.2, .9, .7))]))
        nm = t.n('ShaderNodeNormalMap', out=None); tilt = t.vm('ADD', t.coord('Normal'), t.scale(t.vm('SUBTRACT', rnd, (.5, .5, .5)), .28))
        tilt = t.vm('NORMALIZE', t.n('ShaderNodeVectorTransform', [tilt], vector_type='NORMAL', convert_from='OBJECT', convert_to='WORLD'))
        s = t.bsdf(c, .22, normal=tilt, Metallic=.72, Emission_Color=c, Emission_Strength=.07, **lac)
        gold = t.bsdf((.95, .66, .26), .22, Metallic=1.); black = t.bsdf((.006, .004, .005), .12, **lac)
        g = t.ss(d, gap, gap*1.5); line = t.ss(d, gap*.30, gap*.45)
        return t.mixs(g, t.mixs(line, black, gold), s)
    def body(t):
        a = shell(t, 11.5, .050); f = shell(t, 13., .026); s = t.mixs(t.ss(t.attr('wool'), .35, .6), f, a)
        dark = t.bsdf((.010, .006, .007), .12, **lac); m = t.m('MAXIMUM', t.attr('hoof'), t.m('MAXIMUM', t.attr('mouth'), t.mul(t.attr('nose'), .9))); return t.mixs(m, s, dark)
    gold = lambda t: t.bsdf(t.mix(t.attr('ring'), (.55, .30, .08), (1., .74, .34)), .20, Metallic=1.)
    return dict(body=M('钿身', body), horn=M('钿角', gold), ear=M('钿耳', lambda t: shell(t, 15., .05)), lid=M('钿眼皮', lambda t: t.bsdf(lid_rim(t, (.80, .86, .90), (.01, .008, .01)), .2, Metallic=.6, **lac)))

def paper():
    """剪纸：一层红纸，羊毛卷处镂空。摆的时候把羊压扁（Y 方向缩到 0.02）"""
    red = (.62, .018, .016)
    def pap(t, hole=None):
        n = t.noise(t.coord('Object'), 70, 5, .65); c = t.mix(n, (.50, .010, .010), (.72, .030, .024)); s = t.mixs(.18, t.bsdf(c, .78, normal=t.bump(n, .003, .5)), t.n('ShaderNodeBsdfTranslucent', [(.9, .05, .03, 1)]))
        return s if hole is None else t.mixs(hole, s, t.n('ShaderNodeBsdfTransparent', []))
    def body(t):
        r, e, w, q = t.attr('ridge'), t.attr('edge'), t.attr('wool'), t.attr('cellr')
        sp = t.mul(t.ss(r, .40, .30), t.mul(t.ss(q, .95, .80), t.ss(q, .10, .20))); h = t.mul(t.ss(w, .55, .7), t.mul(sp, t.ss(e, .45, .6)))
        h = t.m('MAXIMUM', h, t.ss(t.attr('mouth'), .45, .6)); return pap(t, h)
    return dict(body=M('纸身', body), horn=M('纸角', lambda t: pap(t, t.ss(t.attr('ring'), .25, .12))), ear=M('纸耳', lambda t: pap(t, t.mul(t.ss(t.attr('inner'), .80, .92), 1.))), lid=M('纸眼皮', lambda t: pap(t)))

def lantern():
    """花灯：竹篾骨架糊纱，里面点着灯。亮度 '灯芯' 可以打关键帧"""
    def skin(t, rib=None, tint=(1., .24, .035), hot=(1., .60, .17), k=1.):
        lw = t.n('ShaderNodeLayerWeight', [.5], out=None).outputs[1]; core = t.m('POWER', t.sub(1., lw), 1.5); n = t.noise(t.attr('rest', 'Vector'), 60, 3)
        c = t.mix(core, tint, hot); c = t.mixc('MULTIPLY', .30, c, t.ramp(n, [(.3, (.65, .55, .45)), (.7, (1, 1, 1))])); lit = t.value(1., '灯芯')
        e = t.mul(t.mul(t.add(.10, t.mul(core, .60)), k), lit)
        d = t.vm('SUBTRACT', t.attr('rest', 'Vector'), t.vec(t.value(0., '火x'), 0., t.value(0., '火z'))); d2 = t.n('ShaderNodeVectorMath', [d, d], operation='DOT_PRODUCT', out=None).outputs[1]; fire = t.mul(t.m('EXPONENT', t.mul(d2, -26.)), t.mul(t.value(0., '火强'), 2.6))
        if rib is not None: c = t.mix(rib, c, (.10, .025, .006)); q = t.sub(1., t.mul(rib, .78)); e = t.mul(e, q); fire = t.mul(fire, q)
        return t.adds(t.adds(t.bsdf(c, .55, Coat_Weight=.2, Coat_Roughness=.3), t.emit(c, e)), t.emit((1., .30, .05), fire))
    def body(t):
        x, y, z = t.xyz(t.attr('rest', 'Vector')); w = t.attr('wool')
        hoop = t.ss(t.m('ABSOLUTE', t.sub(t.m('FRACT', t.mul(t.add(x, .04), 9.)), .5)), .435, .475); seam = t.ss(t.m('ABSOLUTE', y), .007, .003)
        petal = t.ss(t.add(t.attr('ridge'), 0.), .30, .16); rib = t.m('MAXIMUM', t.m('MAXIMUM', hoop, seam), t.m('MAXIMUM', t.mul(t.attr('mouth'), 1.), t.attr('hoof')))
        s = skin(t, rib); pat = t.mul(w, t.mul(petal, t.ss(t.attr('edge'), .3, .6)))
        return t.mixs(t.mul(pat, .8), s, skin(t, rib, (.95, .08, .03), (1., .22, .08), .75))
    return dict(body=M('灯身', body), horn=M('灯角', lambda t: skin(t, t.mul(t.ss(t.attr('ring'), .3, .1), .7), (1., .30, .08), (1., .55, .2))), ear=M('灯耳', lambda t: skin(t, t.ss(t.attr('inner'), .10, .03), (1., .25, .16), (1., .45, .28), .8)), lid=M('灯眼皮', lambda t: skin(t, None, (1., .5, .2), (1., .7, .4), .5)))

def ink():
    """水墨：压扁了贴在纸上。墨色 = 轮廓 + 羊毛卷的笔触 + 淡淡一层渲染，其余透出纸"""
    def den(t, base):
        p = t.attr('rest', 'Vector'); n = t.noise(p, 16, 4, .6); f = t.noise(p, 140, 3, .7); d = t.add(base, t.mul(t.sub(n, .5), .55)); d = t.mul(d, t.lin(f, .28, .55, .55, 1.))
        d = t.mul(t.m('MINIMUM', t.m('MAXIMUM', d, 0.), 1.), t.value(1., '现')); ink_ = t.n('ShaderNodeBsdfDiffuse', [(.018, .017, .019, 1), .5]); return t.mixs(d, t.mixs(t.value(0., '底'), t.n('ShaderNodeBsdfTransparent', []), t.n('ShaderNodeBsdfDiffuse', [(.90, .855, .755, 1), .5])), ink_)
    def rim(t, pw=2.2): nx, ny, nz = t.xyz(t.attr('rn', 'Vector')); return t.m('POWER', t.sub(1., t.m('ABSOLUTE', ny)), pw)
    def body(t):
        nx, ny, nz = t.xyz(t.attr('rn', 'Vector')); r = rim(t, 1.9); w = t.attr('wool')
        curl = t.mul(w, t.mul(t.ss(t.add(t.attr('ridge'), t.mul(t.sub(t.attr('cellrnd'), .5), .5)), .42, .10), t.ss(t.attr('cellr'), 1.02, .5))); belly = t.mul(t.ss(nz, .15, -.9), .42)
        d = t.add(t.mul(r, 1.25), t.add(t.mul(curl, .95), belly)); d = t.m('MAXIMUM', d, t.m('MAXIMUM', t.mul(t.attr('hoof'), 1.25), t.m('MAXIMUM', t.mul(t.attr('mouth'), 1.3), t.mul(t.attr('nose'), .95)))); return den(t, d)
    return dict(body=M('墨身', body), horn=M('墨角', lambda t: den(t, t.lin(t.attr('ring'), 0, 1, 1.15, .55))), ear=M('墨耳', lambda t: den(t, t.lin(t.attr('inner'), .05, .75, 1.05, .16))), lid=M('墨眼皮', lambda t: den(t, t.lin(t.xyz(t.coord('Object'))[2], .020, .005, .10, 1.5))))
