# 配色、材质、灯光换算、人物。mode: 'front' 正面（金） / 'back' 反面（银）
from kit2 import *

_area = area


def area(*a, gloss=False, **k):
    o = _area(*a, **k); o.visible_glossy = gloss; return o

GOLD = (1.0, .56, .20); AMBER = (1.0, .46, .13); MOON = (.50, .64, 1.0); VIOLET = (.34, .33, .78); SILVER = (.80, .88, 1.0); SUNG = (1.0, .66, .32)


def m_rose(name, cx, cz, R, power, back=False):
    """玫瑰窗玻璃：按十二瓣分色，中心亮"""
    g = N_(name); geo = g.n('NewGeometry'); P = geo.outputs['Position']; sp = g.n('SeparateXYZ', Vector=P); x = g.f('SUBTRACT', sp.outputs[0], cx); z = g.f('SUBTRACT', sp.outputs[2], cz)
    r = g.f('DIVIDE', g.f('SQRT', g.f('ADD', g.f('MULTIPLY', x, x), g.f('MULTIPLY', z, z))), R); a = g.f('DIVIDE', g.f('ARCTAN2', z, x), TAU)
    v = g.n('CombineXYZ', X=g.f('MULTIPLY', a, 24.0), Y=g.f('MULTIPLY', r, 5.0)).outputs[0]
    v1 = g.n('TexVoronoi', {'feature': 'F1', 'voronoi_dimensions': '2D'}, Vector=v); v1.inputs['Scale'].default_value = 1.35
    v2 = g.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE', 'voronoi_dimensions': '2D'}, Vector=v); v2.inputs['Scale'].default_value = 1.35
    rn = g.n('SeparateColor', Color=v1.outputs['Color']).outputs[0]; cr = g.n('ValToRGB', Fac=g.f('ADD', g.f('MULTIPLY', r, .74), g.f('MULTIPLY', rn, .26))); el = cr.color_ramp.elements
    pal = [(0, (1.0, .78, .42)), (.25, (1.0, .66, .26)), (.45, (1.0, .56, .22)), (.62, (1.0, .70, .34)), (.78, (.98, .44, .20)), (.90, (1.0, .62, .26)), (1.0, (.90, .40, .30))] if not back else [(0, (.92, .96, 1)), (.25, (.70, .82, 1)), (.45, (.50, .60, .95)), (.62, (.30, .36, .78)), (.80, (.42, .56, .90)), (1.0, (.80, .88, 1))]
    while len(el) > 1: el.remove(el[-1])
    el[0].position = pal[0][0]; el[0].color = (*pal[0][1], 1)
    for p, c in pal[1:]: q = el.new(p); q.color = (*c, 1)
    ld = g.mr(v2.outputs[0], .015, .05, .05, 1); pw = g.f('MULTIPLY', g.f('MULTIPLY', ld, power), g.mr(r, 0, 1, 1.7, .75)); lp = g.n('LightPath'); pw = g.f('MULTIPLY', pw, g.f('ADD', g.f('MULTIPLY', lp.outputs[0], .8), .2))
    em = g.n('Emission', Color=cr.outputs[0], Strength=pw); tr = g.n('BsdfTransparent', Color=g.mix(.45, cr.outputs[0], (1, .93, .84) if not back else (.9, .95, 1))); ms = g.n('MixShader')
    g.t.links.new(lp.outputs['Is Shadow Ray'], ms.inputs[0]); g.t.links.new(em.outputs[0], ms.inputs[1]); g.t.links.new(tr.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); g.m.cycles.emission_sampling = 'NONE'; return g.m


def make_mats(mode='front', glass=7.0):
    b = mode == 'back'; m = {}; st = .95 if b else .62; mo = .30 if b else 0.0
    m['wall'] = m_stone('墙石', (.46, .405, .39), (.315, .295, .35), course=.46, block=1.02, stain=st, moss=mo * .6)
    m['wallN'] = m_stone('整石', (.47, .415, .395), (.34, .315, .355), coord='none', stain=st)
    m['trim'] = m_stone('线脚石', (.55, .485, .44), (.40, .365, .39), coord='rows', course=.62, joint=.008, jd=.008, jdark=.55, stain=st, edge=.6, ao=.7)
    m['web'] = m_stone('拱顶石', (.50, .445, .43), (.36, .335, .385), coord='uv', course=.34, block=.80, joint=.010, jd=.008, jdark=.62, stain=st * .8, edge=0, bevel=0)
    m['brick'] = m_stone('暗渠砖', (.20, .165, .155), (.125, .115, .135), course=.17, block=.44, joint=.012, jd=.012, stain=.9, moss=.55, wet=.55, jdark=.5)
    m['brickuv'] = m_stone('砖拱', (.20, .165, .155), (.125, .115, .135), coord='uv', course=.17, block=.44, joint=.012, jd=.012, stain=.9, moss=.45, wet=.5, jdark=.5, edge=0, bevel=0)
    m['dark'] = m_stone('基层石', (.10, .09, .09), (.065, .06, .07), coord='none', edge=0, bevel=0)
    m['mossy'] = m_stone('潮石', (.27, .245, .23), (.19, .18, .205), course=.5, block=1.1, stain=.95, moss=.75, wet=.6)
    m['tomb'] = m_stone('棺石', (.50, .46, .44), (.36, .345, .38), coord='none', stain=.85, edge=.8, ao=.5)
    m['rock'] = m_stone('碎石', (.42, .375, .36), (.30, .28, .32), coord='none', stain=.5, edge=.7, rnd=True, ao=.35)
    m['floor'] = m_floor('地石', (.225, .19, .18), (.36, .315, .295), polish=.42 if not b else .25, rough=.52)
    m['floorW'] = m_floor('湿地石', (.12, .11, .115), (.205, .19, .19), polish=.5, rough=.5, wet=.85)
    m['floorK'] = m_floor('厨房地', (.17, .135, .115), (.27, .215, .18), polish=.35, rough=.55, wet=.25)
    m['cobble'] = m_floor('院子石', (.13, .125, .135), (.235, .22, .225), polish=.3, rough=.55, wet=.75)
    m['oak'] = m_wood('橡木', (.050, .026, .014), (.175, .088, .042)); m['oakY'] = m_wood('橡木Y', (.050, .026, .014), (.175, .088, .042), 'y'); m['oakZ'] = m_wood('橡木Z', (.045, .024, .013), (.155, .080, .040), 'z')
    m['pale'] = m_wood('浅木', (.14, .085, .045), (.34, .22, .125), rough=.62)
    m['beam'] = m_wood('梁木', (.030, .018, .012), (.105, .060, .034), rough=.7)
    m['velvet'] = m_cloth('红绒', (.085, .004, .010), (.30, .012, .024) if not b else (.16, .030, .045), sheen=.6)
    m['linen'] = m_cloth('麻布', (.52, .46, .37), (.74, .68, .57), trans=.22); m['sheet'] = m_cloth('床单', (.62, .60, .56), (.82, .80, .76), trans=.45, sheen=.2); m['robe'] = m_cloth('白袍', (.50, .465, .41), (.74, .70, .63), sheen=.25)
    m['navy'] = m_cloth('藏青袍', (.012, .018, .040), (.030, .045, .090)); m['brown'] = m_cloth('粗布', (.10, .066, .042), (.20, .140, .095)); m['bluec'] = m_cloth('灰蓝布', (.10, .13, .19), (.20, .25, .34)); m['skin'] = m_plainish('肤', (.62, .42, .33)); m['hair'] = m_plainish('浅发', (.62, .53, .40))
    m['carpet'] = m_carpet('圣毯', red=(.33, .013, .024) if not b else (.17, .028, .042), gold=(.66, .42, .14) if not b else (.30, .28, .25), worn=.30 if not b else .8)
    m['gold'] = m_metal('旧金', (.86, .55, .19) if not b else (.44, .40, .34), .30, amount=.55 if not b else .9); m['brass'] = m_metal('黄铜', (.58, .36, .13) if not b else (.34, .31, .27), .34); m['copper'] = m_metal('红铜', (.66, .27, .13), .30, (.045, .060, .045), .6)
    m['iron'] = m_metal('铁', (.12, .115, .115), .5, (.05, .025, .014), .7); m['silver'] = m_metal('银', (.80, .80, .82), .24, amount=.5); m['bronze'] = m_metal('古铜', (.36, .22, .09), .38, (.030, .050, .042), .75)
    m['wax'] = m_wax('蜡', p=.35 if not b else .04); fc, fp = ((1, .46, .12), 42) if not b else ((.62, .78, 1.0), 26)
    m['flame'] = m_emit('火苗', fc, fp, fp); m['flameBig'] = m_emit('灯火', (1, .50, .15) if not b else (.66, .80, 1.0), 30); m['whitelamp'] = m_emit('白灯', (.86, .93, 1.0), 60); m['ember'] = m_emit('炭火', (1, .20, .03), 9)
    m['ivory'] = m_plainish('牌面', (.70, .63, .50)); m['ink'] = m_plainish('墨', (.020, .016, .016)); m['inkred'] = m_plainish('朱字', (.42, .020, .016)); m['chalk'] = m_plainish('粉笔', (.80, .78, .74)); m['slate'] = m_plainish('黑板', (.016, .024, .022), .55); m['paper'] = m_plainish('纸', (.68, .60, .46)); m['leather'] = m_bookskin('书皮')
    m['clay'] = m_stone('陶', (.36, .19, .115), (.24, .125, .08), coord='none', rough=.6, ao=.25, edge=.5); m['clayD'] = m_stone('黑陶', (.085, .07, .065), (.05, .045, .045), coord='none', rough=.45, ao=.25, edge=.4)
    V = [(.20, .22, .85), (.38, .28, .80), (.62, .34, .62), (.24, .34, .90), (.50, .26, .60), (.70, .46, .55), (.28, .24, .72)] if not b else [(.30, .42, .85), (.55, .68, 1), (.75, .86, 1), (.34, .40, .70), (.62, .72, .95)]
    m['glassV'] = m_glass('彩窗', V, glass * .17, 3.0, gi=.25); m['glassG'] = m_glass('暖窗', [(1, .62, .26), (1, .50, .16), (1, .74, .40), (.95, .42, .16)] if not b else V, glass * .8, 3.4, gi=.25); m['glassS'] = m_glass('南窗', [(1, .66, .28), (1, .52, .18), (1, .78, .42), (.98, .42, .20), (1, .60, .24), (.75, .34, .42)] if not b else [(.75, .86, 1), (.55, .68, 1), (.90, .95, 1), (.40, .50, .9)], glass * .55, 3.6, lead=.028, gi=.25); m['glassM'] = m_glass('冷窗', [(.22, .38, 1), (.36, .52, 1), (.16, .26, .85), (.50, .66, 1)], glass * .16, 3.4, gi=.25)
    m['water'] = m_waterclear('水'); m['waterD'] = m_water('暗渠水', (.003, .010, .010), .45, .16, 1.1); m['glow'] = m_emit('磷光', (.12, .85, .55), 2.2); m['sky'] = m_emit('天光', (.42, .56, 1.0), 2.2)
    return m


def m_fire(name, power=15):
    """炉火：几层带噪声的火舌片"""
    g = N_(name); uv = g.n('SeparateXYZ', Vector=g.n('UVMap').outputs[0]); u, v = uv.outputs[0], uv.outputs[1]; P = g.n('NewGeometry').outputs['Position']; n1 = g.noise(g.v('MULTIPLY', P, (5.5, 5.5, 1.6)), 1.0, 3, .5, .8).outputs[0]; n2 = g.noise(g.v('MULTIPLY', P, (13, 13, 4.0)), 1.0, 4, .6, 1.2).outputs[0]
    e = g.f('SUBTRACT', 1, g.f('POWER', g.f('ABSOLUTE', g.f('SUBTRACT', g.f('MULTIPLY', u, 2), 1)), 2.6)); hg = g.f('MULTIPLY', e, g.mr(n1, .30, .70, .25, 1.05)); d = g.f('SUBTRACT', hg, v); a = g.f('MULTIPLY', g.mr(d, 0, .16, 0, 1, True), g.mr(n2, .30, .50, .35, 1)); t = g.f('DIVIDE', v, g.f('MAXIMUM', hg, .05))
    cr = g.n('ValToRGB', Fac=t); el = cr.color_ramp.elements; el[0].color = (1, .62, .20, 1); el[1].color = (.75, .05, .005, 1); q = el.new(.42); q.color = (1, .30, .045, 1); em = g.n('Emission', Color=cr.outputs[0], Strength=g.f('MULTIPLY', g.mr(t, 0, 1, 1.25, .35), power)); tr = g.n('BsdfTransparent'); ms = g.n('MixShader'); g.st(ms, 0, a); g.t.links.new(tr.outputs[0], ms.inputs[1]); g.t.links.new(em.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); g.m.cycles.emission_sampling = 'NONE'; return g.m


def fire(mb, M, w=1.4, h=.95, seed=0):
    rg = random.Random(seed)
    for y, a, k in ((-.16, 0, .80), (.0, .12, 1.0), (.14, -.10, .92), (-.05, .9, .62), (.05, -.9, .62)):
        Q_ = M @ T(rg.uniform(-.05, .05), y, 0) @ Rz(a); ogrid(mb, lambda u, v, Q_=Q_, k=k: Q_ @ Vector(((u - .5) * w * (1 - .25 * v) * (k if a else 1), .06 * math.sin(v * 5 + u * 4), v * h * k)), 8, 8, lambda u, v: (u, v))


def m_waterclear(name, tint=(.30, .66, .70)):
    g = N_(name); P = g.n('NewGeometry').outputs['Position']; h = g.noise(P, 1.7, 3, .5, .5).outputs[0]; h2 = g.noise(P, 8, 2, .5).outputs[0]; nn = g.bump(h2, .004, .12, g.bump(h, .03, .14)); t = g.n('BsdfTransparent', Color=tint); gl = g.n('BsdfGlossy', Color=(.95, .97, 1), Roughness=.015, Normal=nn); fr = g.n('Fresnel', IOR=1.33, Normal=nn).outputs[0]; ms = g.n('MixShader'); g.st(ms, 0, g.f('ADD', g.f('MULTIPLY', fr, .86), .10, cl=True)); g.t.links.new(t.outputs[0], ms.inputs[1]); g.t.links.new(gl.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); return g.m


def m_plainish(name, col, rough=.75):
    g = N_(name); P = g.n('NewGeometry').outputs['Position']; n1 = g.noise(P, 7, 5, .62).outputs[0]; g.bsdf(Base_Color=g.mix(g.mr(n1, .3, .7, 0, .45), col, tuple(c * .55 for c in col)), Roughness=rough, Normal=g.bump(n1, .004, .3)); return g.m


def m_bookskin(name):
    g = N_(name); at = g.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']; cr = g.n('ValToRGB', Fac=at); el = cr.color_ramp.elements; cr.color_ramp.interpolation = 'CONSTANT'; pal = [(.10, .030, .016), (.030, .040, .070), (.13, .075, .035), (.045, .055, .035), (.16, .020, .020), (.06, .035, .025), (.20, .13, .07)]
    while len(el) > 1: el.remove(el[-1])
    el[0].color = (*pal[0], 1)
    for i, c in enumerate(pal[1:], 1): q = el.new(i / len(pal)); q.color = (*c, 1)
    P = g.n('NewGeometry').outputs['Position']; n1 = g.noise(P, 40, 5, .6).outputs[0]; g.bsdf(Base_Color=cr.outputs[0], Roughness=.55, Normal=g.bump(n1, .003, .4)); return g.m


def relight(r, gold=1.0, kinds=None, col=None, back=False, cam=None, near=0.0):
    """把房间登记的灯位换成点光"""
    P = {'candle': (16, AMBER, .06), 'chand': (95, AMBER, .45), 'lamp': (150, GOLD, .14), 'wick': (5, AMBER, .05), 'hearth': (420, (1, .36, .09), .5), 'cluster': (20, AMBER, .12), 'book': (6, AMBER, .05)}
    for k, p, s_ in r.lights:
        if kinds and k not in kinds: continue
        pw, c, rad = P[k]; point(p, col or (SILVER if back else c), pw * s_ * gold, rad)


# ------------------------------------------------------------------ 人物
def fig(r_or_none, mats, name, build, M, **mat):
    """build(**meshbuilders) -> 各材质一个物体，直接放进场景"""
    out = []
    mbs = {k: MB() for k in mat}; build(mbs)
    for k, mb in mbs.items():
        if not mb.f: continue
        me = mb.mesh(f"{name}_{k}", mats[mat[k]], 50, recalc=True); ob = bpy.data.objects.new(f"{name}_{k}", me); ob.matrix_world = M
        (r_or_none.c if r_or_none else bpy.context.scene.collection).objects.link(ob); out.append(ob)
    return out


def guard_fig(m, M, h=1.86, spear=False, r=None):
    return fig(r, m, '守卫', lambda b: guard(b['a'], b['b'], b['c'], I4, h, spear, True), M, a='robe', b='brass', c='flameBig')


def seeker_fig(m, M, h=2.12, r=None):
    """寻神者（占位造型，沿用守卫的白尖帽）：长杆挑一盏白灯"""
    def f(b):
        guard(b['a'], b['b'], None, I4, h, False, False); k = h / 1.86; kit._robe(b['a'], S(k, k, k), [(.02, .47, .45, 1.2, 0, .10), (.22, .43, .40, 1.1, 0, .08), (.60, .36, .32, .9, 0, .05), (1.00, .30, .245, .6, 0, .025), (1.32, .285, .20, .25, 0, .01), (1.47, .20, .15, 0, 0, 0)], 72, 13, .15, .7)
        cyl(b['b'], (.30 * k, -.34 * k, .0), (.30 * k, -.34 * k, 2.55), .017, 10); sweep(b['b'], [(.30 * k, -.34 * k, 2.55), (.30 * k, -.40 * k, 2.72), (.30 * k, -.54 * k, 2.78), (.30 * k, -.68 * k, 2.70)], (1, 0, 0), [(-.012, -.012), (.012, -.012), (.012, .012), (-.012, .012)])
        L = T(.30 * k, -.68 * k, 2.10); lantern_prop(b['b'], None, L, .62); ball(b['c'], (0, 0, .275), .055, 14, 10, M=L)
    return fig(r, m, '寻神者', f, M, a='robe', b='iron', c='whitelamp')


def acolyte_fig(m, M, h=1.62, r=None):
    """侍祭（占位造型）：矮一头，手里一只铃"""
    def f(b):
        standing_pilgrim(b['a'], I4, h, 2); lathe(b['a'], [(.21, 1.10), (.23, 1.12), (.17, 1.34), (.10, 1.44)], 28, S(1, .8, 1)); kit._arm(b['a'], I4, [(.18, -.02, 1.30), (.24, -.16, 1.12), (.12, -.34, 1.16)], .055, .04); B = T(.12, -.38, 1.04)
        lathe(b['b'], [(0, .16), (.012, .16), (.014, .10), (.03, .09), (.05, .06), (.062, .02), (.075, 0), (.068, 0), (.05, .03), (0, .07)], 18, B)
    return fig(r, m, '侍祭', f, M, a='robe', b='brass')


def lamp_cone(L, target, half=15, R=12, density=.05, col=(1, 1, 1)):
    """白灯光锥：锥形的一团薄雾，只在灯光里看得见"""
    L, d = Vector(L), (Vector(target) - Vector(L)).normalized(); q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); mb = kit.MB(); a = math.tan(math.radians(half)); lathe(mb, [(.03, .10), (a * R * .5, R * .5), (a * R, R), (0, R)], 40, T(*L) @ q)
    g = N_('光锥'); v = g.n('VolumeScatter', Color=col, Density=density, Anisotropy=0.0); g.t.links.new(v.outputs[0], g.o.inputs['Volume']); ob = bpy.data.objects.new('光锥', mb.mesh('光锥', g.m)); bpy.context.scene.collection.objects.link(ob); return ob


def cook_fig(m, M, h=1.56, r=None):
    """老厨娘：米色长裙、围裙、头巾"""
    def f(b):
        k = h / 1.65; Z = S(k, k, k); kit._robe(b['a'], Z, [(.02, .29, .26, 1.2, 0, 0), (.4, .265, .235, 1.0, 0, 0), (.9, .215, .18, .5, 0, 0), (1.02, .20, .165, .2, 0, 0), (1.22, .225, .16, .1, 0, -.01), (1.36, .17, .125, 0, 0, -.02), (1.42, .07, .07, 0, 0, -.03)], 44, 10, .07); kit._robe(b['c'], Z, [(.14, .275, .262, 1.0, 0, -.022), (.6, .25, .225, .8, 0, -.02), (1.0, .205, .175, .2, 0, -.012), (1.04, .205, .175, 0, 0, -.012)], 44, 9, .05)
        ball(b['d'], (0, -.055, 1.50), .098, 18, 12, (.9, .98, 1.1), Z); ball(b['c'], (0, -.028, 1.535), .122, 20, 14, (.98, 1.0, 1.02), Z); lathe(b['c'], [(.10, 1.36), (.135, 1.33), (.15, 1.28), (.12, 1.30)], 20, Z @ T(0, .0, 0)); kit._arm(b['a'], Z, [(-.20, -.02, 1.26), (-.25, -.16, 1.06), (-.12, -.36, 1.00)], .065, .045); kit._arm(b['a'], Z, [(.20, -.02, 1.26), (.25, -.14, 1.05), (.14, -.36, 1.00)], .065, .045); [ball(b['d'], (sx * .12, -.40, 1.0), .042, 10, 8, M=Z) for sx in (-1, 1)]
    return fig(r, m, '老厨娘', f, M, a='brown', c='linen', d='skin')


def cone_floor(M, half, R, z=.015, col=(1, .30, .12), name='视野', power=.8, alpha=.35, n=48):
    """地上的视野扇形（只用在玩法图里）"""
    mb = kit.MB(); vs = [M @ Vector((0, 0, z))] + [M @ Vector((R * math.sin(-half + 2 * half * i / n), -R * math.cos(-half + 2 * half * i / n), z)) for i in range(n + 1)]; mb.add(vs, [(0, i + 1, i + 2) for i in range(n)])
    g = N_(name); e = g.n('Emission', Color=col, Strength=power); t = g.n('BsdfTransparent'); ms = g.n('MixShader'); g.st(ms, 0, alpha); g.t.links.new(t.outputs[0], ms.inputs[1]); g.t.links.new(e.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); g.m.cycles.emission_sampling = 'NONE'
    ob = bpy.data.objects.new(name, mb.mesh(name, g.m, recalc=False)); bpy.context.scene.collection.objects.link(ob); return ob


def flip_scene():
    """把整个场景左右镜像（x -> -x），灯和机位一起翻；仪轨牌的字另外翻回来"""
    F = S(-1, 1, 1); bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.parent: continue
        if o.type in ('LIGHT', 'CAMERA'):
            M = o.matrix_world; loc = M.translation; d = M.to_3x3() @ Vector((0, 0, -1)); d.x = -d.x; o.location = (-loc.x, loc.y, loc.z); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        else: o.matrix_world = F @ o.matrix_world
    for o in bpy.context.scene.objects:
        if 'mx' in o: o.matrix_world = o.matrix_world @ T(-2 * o['mx'], 0, 0) @ S(-1, 1, 1)


def more_mats(m, mode='front', glass=7.0):
    b = mode == 'back'; st = .95 if b else .62
    m['wallU'] = m_stone('弧墙石', (.46, .405, .39), (.315, .295, .35), coord='uv', course=.46, block=1.02, stain=st, edge=0, bevel=0); m['stars'] = m_vaultpaint('星穹', 0, 0); m['soot'] = m_plainish('烟黑', (.012, .010, .010), .9); m['char'] = m_wood('焦木', (.010, .008, .007), (.05, .022, .012)); m['fire'] = m_fire('炉火')
    m['glassC'] = m_glass('课窗', [(1, .80, .52), (1, .72, .42), (1, .86, .62), (.95, .66, .40), (.80, .72, .70)] if not b else [(.6, .72, 1), (.45, .56, .9), (.75, .85, 1)], glass * .42, 4.6, lead=.02, through=.95, gi=.25); m['herb'] = m_cloth('干草', (.10, .12, .05), (.24, .25, .10), sheen=.1); m['bread'] = m_plainish('面包', (.46, .24, .09)); m['sack'] = m_cloth('麻袋', (.26, .19, .12), (.42, .33, .22), weave=160); m['rope'] = m_cloth('绳', (.24, .17, .09), (.42, .32, .19), weave=200); m['tile'] = m_stone('瓦', (.16, .12, .13), (.10, .085, .105), coord='none', rough=.7, rnd=True, ao=.3)
    return m


_mk = make_mats


def make_mats(mode='front', glass=7.0): return more_mats(_mk(mode, glass), mode, glass)
