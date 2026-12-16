# 新地编预览用的部件库：在旧 kit 上加更好的材质、圆形墙、灯龛、仪轨牌、布料、家具
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import kit
from kit import TAU, I4, T, Rz, Rx, Ry, S, D

FONT = {}


# ------------------------------------------------------------------ 网格
class MB(kit.MB):
    """每个面带一个随机值 rnd（石板、木板、书各有深浅）"""
    def __init__(s, auto=False, seed=0):
        super().__init__(); s.r = []; s.cur = .5; s.auto = auto; s.rg = random.Random(seed)

    def add(s, verts, faces, uvs=None):
        super().add(verts, faces, uvs)
        s.r.extend([s.rg.random() if s.auto else s.cur] * len(faces))

    def merge(s, other, M=I4):
        super().merge(other, M); s.r.extend(getattr(other, 'r', [.5] * len(other.f)))

    def mesh(s, name, mat=None, angle=34, recalc=True, weld=0.0):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        if s.any_uv:
            lay = me.uv_layers.new(name="UV"); flat = []
            for fi, f in enumerate(s.f):
                u = s.uv[fi]
                for j in range(len(f)): flat.extend(u[j] if u else (0, 0))
            lay.data.foreach_set('uv', flat)
        a = me.attributes.new('rnd', 'FLOAT', 'FACE'); a.data.foreach_set('value', s.r)
        if recalc or weld:
            bm = bmesh.new(); bm.from_mesh(me)
            if weld: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
            if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))
        if mat: me.materials.append(mat)
        return me


def lathe(mb, prof, segs=24, M=I4, a0=0.0, a1=TAU, mod=None):
    """首尾相同的轮廓当作闭环，不封盖"""
    closed = len(prof) > 2 and abs(prof[0][0] - prof[-1][0]) < 1e-9 and abs(prof[0][1] - prof[-1][1]) < 1e-9
    full = abs((a1 - a0) - TAU) < 1e-6
    p = prof[:-1] if closed else prof
    n = segs if full else segs + 1; m = len(p); vs = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs; c, s_ = math.cos(a), math.sin(a)
        for (r, z) in p:
            rr = r * (mod(a, z) if mod else 1.0); vs.append(M @ Vector((rr * c, rr * s_, z)))
    fs = []
    for i in range(segs):
        j = (i + 1) % n if full else i + 1
        for k in range(m if closed else m - 1):
            q = (k + 1) % m; fs.append((i * m + k, j * m + k, j * m + q, i * m + q))
    if full and not closed:
        if p[0][0] > 1e-5: fs.append(tuple(i * m for i in range(n - 1, -1, -1)))
        if p[-1][0] > 1e-5: fs.append(tuple(i * m + m - 1 for i in range(n)))
    if closed and not full:
        fs.append(tuple(range(m))); fs.append(tuple((n - 1) * m + k for k in range(m - 1, -1, -1)))
    mb.add(vs, fs)


kit.lathe = lathe; kit.MB = MB
from kit import box, cbox, cyl, ball, sweep, arch2d, arch_z, arcpts, rib_profile, order_profile, bar_profile, string_profile, panel, opening, foil, ring, tracery, rose, leaf_mesh, capital, base, pier, shaft, rib_vault, candle, chain, chandelier, candelabrum, pew, banner, rock, fallen_drum, guard, lantern_prop, godchild, priest, kneeler, standing_pilgrim, area, point, sun, camera, world, setup_cycles, render, stats, reset


def beam(mb, p0, p1, w, h, ch=0.0, up=(0, 0, 1)):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length; x = d / L
    u = Vector(up); y = u.cross(x); y = y.normalized() if y.length > 1e-5 else Vector((0, 1, 0)); z = x.cross(y)
    M = Matrix(((x.x, y.x, z.x, p0.x), (x.y, y.y, z.y, p0.y), (x.z, y.z, z.z, p0.z), (0, 0, 0, 1)))
    if ch: cbox(mb, (L / 2, 0, 0), (L, w, h), ch, M)
    else: box(mb, (L / 2, 0, 0), (L, w, h), M)


def prism(mb, poly, y0, y1, M=I4):
    """XZ 平面的多边形沿 Y 拉伸"""
    n = len(poly); vs = [M @ Vector((x, y0, z)) for x, z in poly] + [M @ Vector((x, y1, z)) for x, z in poly]
    mb.add(vs, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])


def plate(mb, poly, z0, z1, M=I4):
    n = len(poly); vs = [M @ Vector((x, y, z0)) for x, y in poly] + [M @ Vector((x, y, z1)) for x, y in poly]
    mb.add(vs, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


def slabs(mb, x0, x1, y0, y1, z=0.0, sx=1.05, sy=.8, gap=.016, seed=0, jit=.006, th=.10, skip=None, tilt=None, ch=.014):
    """不规则石板地面，每块一个随机深浅；skip(x,y) 为真就不铺，tilt(x,y) 让它翘起来"""
    rnd = random.Random(seed); y = y0
    while y < y1 - .05:
        h = min(sy * rnd.uniform(.8, 1.25), y1 - y)
        if y1 - (y + h) < .25: h = y1 - y
        x = x0 - rnd.random() * sx * .6
        while x < x1 - .02:
            w = sx * rnd.uniform(.7, 1.35); a, b = max(x, x0), min(x + w, x1); x += w
            if b - a < .08: continue
            c = ((a + b) / 2, y + h / 2)
            if skip and skip(*c): continue
            k = tilt(*c) if tilt else 0; mb.cur = rnd.random()
            M = T(c[0], c[1], z - th / 2 + rnd.uniform(-jit, jit) + (rnd.uniform(-.03, .035) * k if k else 0))
            M = M @ Rz(rnd.gauss(0, .035 * k)) @ Rx(rnd.gauss(0, .0016 + .03 * k)) @ Ry(rnd.gauss(0, .0016 + .03 * k))
            cbox(mb, (0, 0, 0), (b - a - gap, h - gap, th), ch, M)
        y += h


def ringslabs(mb, cx, cy, radii, z=0.0, size=1.0, gap=.016, seed=0, th=.1, jit=.005, skip=None):
    """同心圆石板"""
    rnd = random.Random(seed)
    for r0, r1 in zip(radii, radii[1:]):
        n = max(6, round(TAU * (r0 + r1) / 2 / size)); off = rnd.random()
        for i in range(n):
            a0 = TAU * (i + off) / n; a1 = TAU * (i + 1 + off) / n; am = (a0 + a1) / 2
            if skip and skip(cx + (r0 + r1) / 2 * math.cos(am), cy + (r0 + r1) / 2 * math.sin(am)): continue
            mb.cur = rnd.random(); k = max(2, int((a1 - a0) * r1 / .25)); dz = rnd.uniform(-jit, jit); g = gap / 2; c = .012; rings = []
            for ins, zz in ((0, -th), (0, -c), (c, 0)):
                p = []
                for rr, rev in ((r0 + g + ins, False), (r1 - g - ins, True)):
                    e = (g + ins) / max(rr, .2); sp = [a0 + e + (a1 - a0 - 2 * e) * q / k for q in range(k + 1)]
                    p += [(cx + rr * math.cos(t), cy + rr * math.sin(t), z + dz + zz) for t in (reversed(sp) if rev else sp)]
                rings.append(p)
            m = len(rings[0]); vs = rings[0] + rings[1] + rings[2]
            mb.add(vs, [tuple(range(m - 1, -1, -1)), tuple(range(2 * m, 3 * m))] + [(q * m + i2, q * m + (i2 + 1) % m, (q + 1) * m + (i2 + 1) % m, (q + 1) * m + i2) for q in (0, 1) for i2 in range(m)])


def disc(mb, cx, cy, r, z0, z1, segs=64, r0=0.0):
    if r0 > 0: lathe(mb, [(r0, z0), (r, z0), (r, z1), (r0, z1), (r0, z0)], segs, T(cx, cy, 0))
    else: lathe(mb, [(0, z0), (r, z0), (r, z1), (0, z1)], segs, T(cx, cy, 0))


def round_wall(mb, cx, cy, ri, ro, z0, z1, ops=(), step=.30):
    """圆形墙，ops: (角度, 宽, 窗台, 直边顶, 拱高)。带 UV（弧长, 高）"""
    n = int(TAU * ri / step); ang = set(round(TAU * i / n, 6) for i in range(n))
    for a, w, sl, sp, rs in ops:
        h = w / 2 / ri; ang = {t for t in ang if abs((t - a + math.pi) % TAU - math.pi) > h + .004}
        ang |= {round((a - h + 2 * h * k / 20) % TAU, 6) for k in range(21)}
    ang = sorted(ang); N = len(ang)
    def up(o, t):
        a, w, sl, sp, rs = o; d = ((t - a + math.pi) % TAU - math.pi) * ri; d = max(-w / 2, min(w / 2, d)); return sp + (arch_z(w, rs, d) if abs(d) < w / 2 - 1e-5 else 0.0)
    P = lambda r, t, z: (cx + r * math.cos(t), cy + r * math.sin(t), z)
    def q(p, uv): mb.add(p, [(0, 1, 2, 3)], [uv])
    for i in range(N):
        t0, t1 = ang[i], ang[(i + 1) % N]; t1u = t1 if t1 > t0 else t1 + TAU; tm = (t0 + t1u) / 2
        act = sorted([o for o in ops if abs((tm - o[0] + math.pi) % TAU - math.pi) < o[1] / 2 / ri], key=lambda o: o[2])
        lo = [(z0, z0)]; hi = []
        for o in act:
            hi.append((o[2], o[2])); lo.append((up(o, t0), up(o, t1)))
        hi.append((z1, z1))
        for (a0, a1), (b0, b1) in zip(lo, hi):
            if b0 - a0 < 1e-5 and b1 - a1 < 1e-5: continue
            u0, u1 = t0 * ri, t1u * ri
            q([P(ri, t0, a0), P(ri, t1, a1), P(ri, t1, b1), P(ri, t0, b0)], [(u0, a0), (u1, a1), (u1, b1), (u0, b0)])
            q([P(ro, t1, a1), P(ro, t0, a0), P(ro, t0, b0), P(ro, t1, b1)], [(u1, a1), (u0, a0), (u0, b0), (u1, b1)])
            if not (a0 == z0 and a1 == z0 and lo[0] == (z0, z0) and False):
                q([P(ro, t0, a0), P(ro, t1, a1), P(ri, t1, a1), P(ri, t0, a0)], [(u0, 0), (u1, 0), (u1, ro - ri), (u0, ro - ri)])
                q([P(ri, t0, b0), P(ri, t1, b1), P(ro, t1, b1), P(ro, t0, b0)], [(u0, 0), (u1, 0), (u1, ro - ri), (u0, ro - ri)])
    for a, w, sl, sp, rs in ops:
        for e in (-1, 1):
            t = a + e * w / 2 / ri; q([P(ri, t, sl), P(ro, t, sl), P(ro, t, sp), P(ri, t, sp)], [(0, sl), (ro - ri, sl), (ro - ri, sp), (0, sp)])


def ogrid(mb, f, nu, nv, uv=None, closed_u=False):
    """f(i/nu, j/nv) -> 点；生成一张网"""
    vs = []; m = nu if closed_u else nu + 1
    for j in range(nv + 1):
        for i in range(m): vs.append(f(i / nu, j / nv))
    fs = []; us = []
    for j in range(nv):
        for i in range(nu):
            a = j * m + i; b = j * m + (i + 1) % m; fs.append((a, b, b + m, a + m))
            if uv: us.append([uv(i / nu, j / nv), uv((i + 1) / nu, j / nv), uv((i + 1) / nu, (j + 1) / nv), uv(i / nu, (j + 1) / nv)])
    mb.add(vs, fs, us if uv else None)


# ------------------------------------------------------------------ 材质
class N_:
    def __init__(s, name):
        m = bpy.data.materials.new(name); m.use_nodes = True; s.m = m; s.t = m.node_tree; s.t.nodes.clear(); s.o = s.t.nodes.new('ShaderNodeOutputMaterial')

    def n(s, t, p=None, **k):
        x = s.t.nodes.new('ShaderNode' + t)
        for q, v in (p or {}).items(): setattr(x, q, v)
        for q, v in k.items(): s.st(x, q.replace('_', ' '), v)
        return x

    def st(s, x, key, v):
        i = x.inputs[key]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and i.type == 'RGBA': i.default_value = (*v, 1)
        else: i.default_value = v

    def f(s, op, a, b=None, c=None, cl=False):
        x = s.t.nodes.new('ShaderNodeMath'); x.operation = op; x.use_clamp = cl
        for i, v in enumerate((a, b, c)):
            if v is not None: s.st(x, i, v)
        return x.outputs[0]

    def v(s, op, a, b=None, sc=None):
        x = s.t.nodes.new('ShaderNodeVectorMath'); x.operation = op; s.st(x, 0, a)
        if b is not None: s.st(x, 1, b)
        if sc is not None: s.st(x, 'Scale', sc)
        return x.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else x.outputs[0]

    def mix(s, fac, a, b, blend='MIX'):
        x = s.t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = blend; x.clamp_factor = True
        s.st(x, 0, fac); s.st(x, 6, a); s.st(x, 7, b); return x.outputs[2]

    def mr(s, v, a, b, c, d, smooth=False):
        x = s.t.nodes.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
        for i, q in enumerate((v, a, b, c, d)): s.st(x, i, q)
        return x.outputs[0]

    def noise(s, vec, scale, detail=4, rough=.55, dist=0.0):
        x = s.n('TexNoise'); s.st(x, 'Vector', vec); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x

    def bump(s, h, dist, strength=1.0, nrm=None):
        x = s.n('Bump', Height=h, Distance=dist, Strength=strength)
        if nrm is not None: s.st(x, 'Normal', nrm)
        return x.outputs[0]

    def bsdf(s, **k):
        x = s.n('BsdfPrincipled', **k); s.t.links.new(x.outputs[0], s.o.inputs[0]); return x


def wallvec(g, P):
    """按墙面朝向取 (水平, 高)"""
    geo = g.n('NewGeometry'); sn = g.n('SeparateXYZ', Vector=geo.outputs['True Normal']); sp = g.n('SeparateXYZ', Vector=P)
    ax = g.f('ABSOLUTE', sn.outputs[0]); ay = g.f('ABSOLUTE', sn.outputs[1]); az = g.f('ABSOLUTE', sn.outputs[2])
    c = g.f('GREATER_THAN', ax, ay); h = g.f('ADD', g.f('MULTIPLY', c, sp.outputs[1]), g.f('MULTIPLY', g.f('SUBTRACT', 1, c), sp.outputs[0]))
    flat = g.f('GREATER_THAN', az, .75); vv = g.f('ADD', g.f('MULTIPLY', flat, sp.outputs[1]), g.f('MULTIPLY', g.f('SUBTRACT', 1, flat), sp.outputs[2]))
    return g.n('CombineXYZ', X=h, Y=vv).outputs[0]


def m_stone(name, a, b, coord='wall', course=.46, block=.98, joint=.013, jd=.016, rough=.84, stain=.6, edge=.45, dirt=(.10, .085, .08), ao=1.1, bevel=.018, fine=.32, rnd=False, wet=0.0, moss=0.0, jdark=.42, line=None):
    g = N_(name); geo = g.n('NewGeometry'); P = geo.outputs['Position']
    big = g.noise(P, .55, 5, .6).outputs[0]; mid = g.noise(P, 3.1, 6, .62).outputs[0]; fin = g.noise(P, 26, 6, .66).outputs[0]
    col = g.mix(g.mr(big, .34, .66, 0, 1, True), a, b)
    hgt = None
    if coord != 'none':
        if coord == 'uv': vec = g.n('UVMap').outputs[0]
        elif coord == 'rows': vec = g.n('CombineXYZ', X=.3, Y=g.n('SeparateXYZ', Vector=P).outputs[2]).outputs[0]
        else: vec = wallvec(g, P)
        wob = g.v('SCALE', g.v('SUBTRACT', g.noise(P, 1.9, 3).outputs[1], (.5, .5, .5)), sc=.035); vec = g.v('ADD', vec, wob)
        br = g.n('TexBrick', {'offset': .5}, Vector=vec, Color1=(.70, .70, .72), Color2=(1.18, 1.16, 1.12), Mortar=(jdark,) * 3, Scale=1.0)
        br.inputs['Mortar Size'].default_value = joint; br.inputs['Mortar Smooth'].default_value = .5; br.inputs['Brick Width'].default_value = block if coord != 'rows' else 400; br.inputs['Row Height'].default_value = course
        col = g.mix(1.0, col, br.outputs[0], 'MULTIPLY'); hgt = g.f('SUBTRACT', 1, br.outputs[1])
    if rnd:
        at = g.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']; col = g.mix(1.0, col, g.n('CombineColor', Red=g.mr(at, 0, 1, .66, 1.22), Green=g.mr(at, 0, 1, .68, 1.2), Blue=g.mr(at, 0, 1, .72, 1.16)).outputs[0], 'MULTIPLY')
    # 竖向水渍
    st = g.noise(g.v('MULTIPLY', P, (1.7, 1.7, .20)), 1.0, 5, .62).outputs[0]
    col = g.mix(g.f('MULTIPLY', g.mr(st, .50, .74, 0, 1, True), stain), col, g.mix(1.0, col, (.42, .40, .44), 'MULTIPLY'))
    col = g.mix(g.f('MULTIPLY', g.mr(mid, .35, .70, 0, 1), .38), col, g.mix(1.0, col, (.66, .64, .66), 'MULTIPLY'))
    nrm = None; last = None
    if bevel:
        bv = g.n('Bevel', {'samples': 3}, Radius=bevel); nrm = bv.outputs[0]
        if edge:
            e = g.mr(g.v('DOT_PRODUCT', nrm, geo.outputs['Normal']), .995, .90, 0, 1); e = g.f('MULTIPLY', e, g.mr(mid, .38, .62, .25, 1)); col = g.mix(g.f('MULTIPLY', e, edge), col, g.mix(.5, (.80, .74, .66), a))
    if ao:
        oc = g.n('AmbientOcclusion', {'samples': 4}, Distance=ao).outputs['AO']; d = g.f('MULTIPLY', g.mr(oc, .22, .86, 1, 0), g.mr(mid, .3, .7, .55, 1)); col = g.mix(g.f('MULTIPLY', d, .80), col, dirt)
    if moss:
        nz = g.n('SeparateXYZ', Vector=geo.outputs['Normal']).outputs[2]; k = g.f('MULTIPLY', g.mr(g.noise(P, 1.4, 7, .68).outputs[0], .50, .62, 0, 1), g.mr(nz, -.3, .8, .35, 1)); col = g.mix(g.f('MULTIPLY', k, moss), col, (.055, .085, .035))
    last = g.bump(fin, .012, fine, nrm); last = g.bump(mid, .05, .35, last)
    if hgt is not None: last = g.bump(hgt, jd, .95, last)
    r = g.mr(mid, .3, .7, rough - .12, min(1, rough + .08))
    if wet: w = g.mr(g.noise(P, .9, 5, .6).outputs[0], .42, .60, 0, 1, True); r = g.f('ADD', g.f('MULTIPLY', r, g.f('SUBTRACT', 1, g.f('MULTIPLY', w, wet))), g.f('MULTIPLY', w, wet * .10)); col = g.mix(g.f('MULTIPLY', w, wet * .6), col, g.mix(1.0, col, (.45, .45, .5), 'MULTIPLY'))
    if line is not None: col = g.mix(line[1], col, line[0])
    g.bsdf(Base_Color=col, Roughness=r, Normal=last); return g.m


def m_floor(name, a, b, polish=.5, rough=.55, wet=0.0, dirt=(.06, .05, .05)):
    g = N_(name); geo = g.n('NewGeometry'); P = geo.outputs['Position']; at = g.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']
    off = g.v('ADD', P, g.n('CombineXYZ', X=g.f('MULTIPLY', at, 37.0), Y=g.f('MULTIPLY', at, 91.0)).outputs[0])
    vein = g.noise(off, 2.3, 7, .66, .6).outputs[0]; fin = g.noise(P, 34, 5, .65).outputs[0]; big = g.noise(P, .42, 5, .6).outputs[0]; mid = g.noise(P, 2.1, 6, .64).outputs[0]
    col = g.mix(at, a, b); col = g.mix(g.f('MULTIPLY', g.mr(vein, .35, .68, 0, 1), .55), col, g.mix(1.0, col, (.55, .53, .55), 'MULTIPLY'))
    col = g.mix(g.f('MULTIPLY', g.mr(big, .45, .70, 0, 1, True), .55), col, dirt)
    bv = g.n('Bevel', {'samples': 3}, Radius=.016).outputs[0]
    oc = g.n('AmbientOcclusion', {'samples': 3}, Distance=.45).outputs['AO']; col = g.mix(g.f('MULTIPLY', g.mr(oc, .25, .9, 1, 0), .85), col, dirt)
    r = g.mr(mid, .34, .64, rough * (1 - polish), min(.95, rough * 1.35)); r = g.f('ADD', r, g.mr(at, 0, 1, -.06, .08))
    if wet: w = g.mr(g.noise(P, .75, 5, .6).outputs[0], .44, .56, 0, 1, True); r = g.f('ADD', g.f('MULTIPLY', r, g.f('SUBTRACT', 1, g.f('MULTIPLY', w, wet))), g.f('MULTIPLY', w, wet * .04))
    n_ = g.bump(fin, .006, .30, bv); n_ = g.bump(vein, .02, .30, n_)
    g.bsdf(Base_Color=col, Roughness=r, Normal=n_, Specular_IOR_Level=.55); return g.m


def m_wood(name, a, b, axis='x', rough=.5, scale=1.0, rnd=True):
    g = N_(name); tc = g.n('TexCoord').outputs['Object']; k = {'x': (.55, 9, 9), 'y': (9, .55, 9), 'z': (9, 9, .55)}[axis]
    v = g.v('MULTIPLY', tc, tuple(q * scale for q in k))
    if rnd:
        at = g.n('Attribute', {'attribute_name': 'rnd'}).outputs['Fac']; v = g.v('ADD', v, g.n('CombineXYZ', X=g.f('MULTIPLY', at, 31.0), Y=g.f('MULTIPLY', at, 57.0), Z=g.f('MULTIPLY', at, 13.0)).outputs[0])
    gr = g.noise(v, 1.5, 8, .68, 1.1).outputs[0]; fn = g.noise(v, 7, 4, .6).outputs[0]; geo = g.n('NewGeometry'); big = g.noise(geo.outputs['Position'], 1.2, 4).outputs[0]
    col = g.mix(g.mr(gr, .30, .70, 0, 1), a, b)
    if rnd: col = g.mix(1.0, col, g.n('CombineColor', Red=g.mr(at, 0, 1, .70, 1.2), Green=g.mr(at, 0, 1, .70, 1.18), Blue=g.mr(at, 0, 1, .72, 1.12)).outputs[0], 'MULTIPLY')
    bv = g.n('Bevel', {'samples': 3}, Radius=.010).outputs[0]; e = g.mr(g.v('DOT_PRODUCT', bv, geo.outputs['Normal']), .995, .90, 0, 1); col = g.mix(g.f('MULTIPLY', e, .45), col, g.mix(.5, b, (.75, .52, .32)))
    oc = g.n('AmbientOcclusion', {'samples': 3}, Distance=.5).outputs['AO']; col = g.mix(g.f('MULTIPLY', g.mr(oc, .25, .9, 1, 0), .75), col, (.012, .008, .006))
    n_ = g.bump(gr, .012, .5, bv); n_ = g.bump(fn, .004, .5, n_)
    g.bsdf(Base_Color=col, Roughness=g.mr(big, .3, .7, rough - .14, rough + .18), Normal=n_); return g.m


def m_metal(name, col, rough=.34, dirt=(.05, .03, .015), amount=.7, metallic=1.0):
    g = N_(name); geo = g.n('NewGeometry'); P = geo.outputs['Position']; n1 = g.noise(P, 9, 6, .65).outputs[0]
    oc = g.n('AmbientOcclusion', {'samples': 3}, Distance=.16).outputs['AO']; k = g.f('MULTIPLY', g.f('ADD', g.mr(oc, .2, .85, 1, 0), g.mr(n1, .52, .72, 0, .55), cl=True), amount)
    bv = g.n('Bevel', {'samples': 3}, Radius=.005).outputs[0]
    g.bsdf(Base_Color=g.mix(k, col, dirt), Metallic=metallic, Roughness=g.mr(n1, .3, .7, rough - .10, rough + .20), Normal=g.bump(n1, .004, .4, bv)); return g.m


def m_cloth(name, a, b, weave=420, sheen=.5, rough=.85, sss=0.0, trans=0.0):
    g = N_(name); geo = g.n('NewGeometry'); P = geo.outputs['Position']; n1 = g.noise(P, 3.2, 5, .6).outputs[0]; fn = g.noise(P, weave, 2, .5).outputs[0]
    col = g.mix(g.mr(n1, .3, .7, 0, 1), a, b)
    x = g.bsdf(Base_Color=col, Roughness=rough, Normal=g.bump(fn, .002, .35)); x.inputs['Sheen Weight'].default_value = sheen; x.inputs['Sheen Roughness'].default_value = .35; x.inputs['Sheen Tint'].default_value = (*[min(1, q * 2.2 + .12) for q in b], 1)
    if trans:
        tr = g.n('BsdfTranslucent', Color=col); ms = g.n('MixShader'); g.st(ms, 0, trans); g.t.links.new(x.outputs[0], ms.inputs[1]); g.t.links.new(tr.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0])
    return g.m


def m_carpet(name, red=(.30, .012, .022), deep=(.12, .004, .012), gold=(.62, .40, .13), worn=.35, w=3.0):
    """UV: u 0..1 横向，v 沿长度（米）。两侧金边是两条相错的波，连成一串 ∞"""
    g = N_(name); uv = g.n('SeparateXYZ', Vector=g.n('UVMap').outputs[0]); u, v = uv.outputs[0], uv.outputs[1]; geo = g.n('NewGeometry'); P = geo.outputs['Position']
    e = g.f('MULTIPLY', g.f('SUBTRACT', .5, g.f('ABSOLUTE', g.f('SUBTRACT', u, .5))), w)      # 到边的距离（米）
    big = g.noise(P, 1.6, 6, .65).outputs[0]; fn = g.noise(P, 260, 2, .6).outputs[0]; fl = g.noise(P, 24, 4, .6).outputs[0]
    col = g.mix(g.mr(big, .3, .7, 0, 1), deep, red)
    c = g.f('SUBTRACT', e, .23); s1 = g.f('MULTIPLY', g.f('SINE', g.f('MULTIPLY', v, TAU / .46)), .062)
    l1 = g.mr(g.f('ABSOLUTE', g.f('SUBTRACT', c, s1)), .014, .024, 1, 0); l2 = g.mr(g.f('ABSOLUTE', g.f('ADD', c, s1)), .014, .024, 1, 0)
    dots = g.mr(g.f('SQRT', g.f('ADD', g.f('POWER', c, 2.0), g.f('POWER', g.f('SUBTRACT', g.f('PINGPONG', g.f('ADD', v, .115), .115), 0.0), 2.0))), .018, .028, 1, 0)
    bars = g.f('ADD', g.mr(g.f('ABSOLUTE', g.f('SUBTRACT', e, .095)), .012, .020, 1, 0), g.mr(g.f('ABSOLUTE', g.f('SUBTRACT', e, .365)), .012, .020, 1, 0), cl=True)
    k = g.f('MAXIMUM', g.f('MAXIMUM', l1, l2), g.f('MAXIMUM', bars, dots)); wear = g.mr(g.noise(P, 5, 6, .7).outputs[0], .42, .66, 1, 1 - worn)
    col = g.mix(g.f('MULTIPLY', k, wear), col, gold); col = g.mix(g.f('MULTIPLY', g.mr(g.noise(P, .8, 6, .65).outputs[0], .50, .72, 0, 1), worn), col, (.10, .06, .05))
    x = g.bsdf(Base_Color=col, Roughness=g.mr(k, 0, 1, .92, .48), Normal=g.bump(fl, .012, .35, g.bump(fn, .003, .5))); x.inputs['Sheen Weight'].default_value = .55; x.inputs['Sheen Roughness'].default_value = .4; x.inputs['Sheen Tint'].default_value = (1, .30, .22, 1)
    return g.m


def m_emit(name, col, power, camera=None):
    g = N_(name); e = g.n('Emission', Color=col, Strength=power)
    if camera is not None: lp = g.n('LightPath'); g.st(e, 'Strength', g.f('ADD', g.f('MULTIPLY', lp.outputs[0], camera - power), power))
    g.t.links.new(e.outputs[0], g.o.inputs[0]); g.m.cycles.emission_sampling = 'NONE'; return g.m


def m_wax(name, col=(.86, .76, .58), glow=(1, .50, .16), p=.35):
    g = N_(name); x = g.bsdf(Base_Color=col, Roughness=.42); x.inputs['Subsurface Weight'].default_value = .5; x.inputs['Subsurface Radius'].default_value = (.06, .03, .012); x.inputs['Emission Color'].default_value = (*glow, 1); x.inputs['Emission Strength'].default_value = p; g.m.cycles.emission_sampling = 'NONE'; return g.m


def m_glass(name, pal, power, scale=2.6, lead=.035, through=.85, gi=None):
    """彩窗：看得见的发光花片；影子光线按颜色透过去，阳光能照进来"""
    g = N_(name); geo = g.n('NewGeometry'); P = geo.outputs['Position']; vec = wallvec(g, P)
    v1 = g.n('TexVoronoi', {'feature': 'F1', 'voronoi_dimensions': '2D'}, Vector=vec); v1.inputs['Scale'].default_value = scale
    v2 = g.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE', 'voronoi_dimensions': '2D'}, Vector=vec); v2.inputs['Scale'].default_value = scale
    r = g.n('SeparateColor', Color=v1.outputs['Color']).outputs[0]; cr = g.n('ValToRGB', Fac=r).outputs[0]; nd = cr.node; nd.color_ramp.interpolation = 'CONSTANT'
    el = nd.color_ramp.elements
    while len(el) > 1: el.remove(el[-1])
    el[0].position = 0; el[0].color = (*pal[0], 1)
    for i, c in enumerate(pal[1:], 1): q = el.new(i / len(pal)); q.color = (*c, 1)
    ld = g.mr(g.f('DIVIDE', v2.outputs[0], scale), lead * .35, lead * .55, 0, 1); n1 = g.noise(P, 1.1, 4).outputs[0]; pw = g.f('MULTIPLY', g.f('MULTIPLY', ld, power), g.mr(n1, .3, .7, .62, 1.3))
    lp = g.n('LightPath')
    if gi is not None: pw = g.f('MULTIPLY', pw, g.f('ADD', g.f('MULTIPLY', lp.outputs[0], 1 - gi), gi))
    em = g.n('Emission', Color=cr, Strength=pw); tr = g.n('BsdfTransparent', Color=g.mix(1.0, cr, (through,) * 3, 'MULTIPLY')); ms = g.n('MixShader')
    g.t.links.new(lp.outputs['Is Shadow Ray'], ms.inputs[0]); g.t.links.new(em.outputs[0], ms.inputs[1]); g.t.links.new(tr.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); g.m.cycles.emission_sampling = 'NONE'; return g.m


def m_water(name, col=(.004, .010, .014), mirror=.35, ripple=.12, scale=1.6, rough=.02):
    g = N_(name); P = g.n('NewGeometry').outputs['Position']; h = g.noise(P, scale, 3, .5, .4).outputs[0]; h2 = g.noise(P, scale * 5, 2, .5).outputs[0]; nn = g.bump(h2, .004, ripple, g.bump(h, .03, ripple))
    df = g.n('BsdfDiffuse', Color=col); gl = g.n('BsdfGlossy', Color=(.94, .96, 1.0), Roughness=rough, Normal=nn); fr = g.n('Fresnel', IOR=1.33, Normal=nn).outputs[0]; ms = g.n('MixShader')
    g.st(ms, 0, g.f('ADD', g.f('MULTIPLY', fr, 1 - mirror), mirror, cl=True)); g.t.links.new(df.outputs[0], ms.inputs[1]); g.t.links.new(gl.outputs[0], ms.inputs[2]); g.t.links.new(ms.outputs[0], g.o.inputs[0]); return g.m


def m_vaultpaint(name, cx, cy):
    """寝殿穹顶：深蓝底、金星"""
    g = N_(name); P = g.n('NewGeometry').outputs['Position']; v = g.n('TexVoronoi', {'feature': 'F1'}, Vector=P); v.inputs['Scale'].default_value = 2.1; d = v.outputs['Distance']; big = g.noise(P, 1.1, 5, .62).outputs[0]
    st = g.mr(d, .075, .115, 1, 0); col = g.mix(g.mr(big, .3, .7, 0, 1), (.018, .034, .16), (.055, .085, .30)); col = g.mix(g.mr(g.noise(P, 4, 6, .7).outputs[0], .58, .72, 0, .6), col, (.10, .09, .10))
    g.bsdf(Base_Color=g.mix(st, col, (.95, .62, .20)), Metallic=g.f('MULTIPLY', st, .9), Roughness=g.mr(st, 0, 1, .85, .32)); return g.m


def fog(c, s, density=.012, aniso=.55, col=(1, 1, 1), name="雾", noise=0.0):
    s = tuple(q + .23 for q in s)      # 盒面不能贴着墙面，否则墙收不到光
    mb = kit.MB(); box(mb, c, s); g = N_(name); d = density
    if noise: P = g.n('NewGeometry').outputs['Position']; d = g.f('MULTIPLY', g.mr(g.noise(P, .35, 3).outputs[0], .35, .65, 1 - noise, 1 + noise), density)
    v = g.n('VolumeScatter', Color=col, Density=d, Anisotropy=aniso); g.t.links.new(v.outputs[0], g.o.inputs['Volume'])
    ob = bpy.data.objects.new(name, mb.mesh(name, g.m)); bpy.context.scene.collection.objects.link(ob); ob.display_type = 'WIRE'; return ob


def spot(loc, target, col, power, size=45, blend=.4, r=.1):
    l = bpy.data.lights.new("Spot", 'SPOT'); l.color = col; l.energy = power; l.spot_size = math.radians(size); l.spot_blend = blend; l.shadow_soft_size = r
    o = bpy.data.objects.new("Spot", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


# ------------------------------------------------------------------ 布、绳、烛火
def carpet_run(mb, pts, w, z=0.0, seed=0, folds=.5, seg=.16, nx=10, th=.02):
    """沿折线铺的地毯，有几道皱褶；pts 为 (x, y) 或 (x, y, z)"""
    P = [Vector((p[0], p[1], p[2] if len(p) > 2 else z)) for p in pts]; cum = [0.0]
    for a, b in zip(P, P[1:]): cum.append(cum[-1] + (b - a).length)
    L = cum[-1]; n = max(2, int(L / seg)); rnd = random.Random(seed); wr = [(rnd.uniform(0, L), rnd.uniform(.10, .22), rnd.uniform(.012, .045) * folds, rnd.uniform(-.35, .35)) for _ in range(int(L / 1.6))]
    def at(d):
        k = 0
        while k < len(cum) - 2 and cum[k + 1] < d: k += 1
        q = (d - cum[k]) / max(1e-6, cum[k + 1] - cum[k]); p = P[k].lerp(P[k + 1], q); t = (P[k + 1] - P[k]); t.z = 0; return p, (t.normalized() if t.length > 1e-6 else Vector((0, 1, 0)))
    C = []
    for i in range(n + 1):
        d = L * i / n; p, t = at(d); e = .25; _, ta = at(max(0, d - e)); _, tb = at(min(L, d + e)); t = (ta + tb).normalized() if (ta + tb).length > 1e-4 else t; C.append((d, p, t))
    vs = []; m = nx + 1
    for d, p, t in C:
        sd = Vector((t.y, -t.x, 0))
        for j in range(m):
            u = j / nx - .5; zz = th
            for wd, ww, wh, sk in wr:
                q = (d + u * w * sk * 2 - wd) / ww
                if abs(q) < 3: zz += wh * math.exp(-q * q)
            vs.append(p + sd * (u * w + .012 * math.sin(d * 3.1 + seed) * (1 if abs(u) > .45 else 0)) + Vector((0, 0, zz)))
    fs = []; us = []
    for i in range(n):
        for j in range(nx): k = i * m + j; fs.append((k, k + 1, k + m + 1, k + m)); us.append([(j / nx, C[i][0]), ((j + 1) / nx, C[i][0]), ((j + 1) / nx, C[i + 1][0]), (j / nx, C[i + 1][0])])
    mb.add(vs, fs, us)


def carpet_ring(mb, cx, cy, r0, r1, z, a0=0.0, a1=TAU, n=120, th=.02):
    rm = (r0 + r1) / 2; ogrid(mb, lambda u, v: Vector((cx + (r0 + (r1 - r0) * u) * math.cos(a0 + (a1 - a0) * v), cy + (r0 + (r1 - r0) * u) * math.sin(a0 + (a1 - a0) * v), z + th)), 8, n, lambda u, v: (u, v * (a1 - a0) * rm))


def drape(mb, p0, p1, h, folds=9, amp=.07, seed=0, hem=.0, flare=1.0, sag=0.0, nv=22, wind=(0, 0, 0), gather=None):
    """从 p0-p1 垂下来的布；gather=(比例, 高度比例) 在中间束起来"""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length; x = d / L; nrm = Vector((0, 0, 1)).cross(x).normalized(); rnd = random.Random(seed); ph = rnd.random() * 6; nu = max(24, int(folds * 9))
    def f(u, v):
        w = 1.0
        if gather: gw, gh = gather; w = 1 - (1 - gw) * math.exp(-((v - gh) / .16) ** 2) * (1 if v < gh else 1) if v < gh else gw + (1 - gw) * .55 * min(1, (v - gh) / max(.05, 1 - gh))
        uu = .5 + (u - .5) * w; a = amp * (.35 + .65 * v ** .6) * flare
        o = a * math.sin(uu * folds * TAU / 1.0 + ph + .5 * math.sin(v * 2.2 + ph)) + a * .4 * math.sin(uu * folds * TAU * .53 + ph * 2 + v)
        z = -h * v - sag * math.sin(math.pi * u) * (1 - v * .3) + hem * .03 * math.sin(u * 23 + ph) * v
        return p0 + x * (uu * L) + nrm * o + Vector((0, 0, z)) + Vector(wind) * (v * v * (.7 + .3 * math.sin(u * 5 + ph)))
    ogrid(mb, f, nu, nv, lambda u, v: (u, v * h))


def flame(mb, M, k=1.0, lean=(0, 0)):
    prof = [(0, 0), (.009, .008), (.0135, .022), (.0125, .040), (.0075, .064), (.003, .084), (0, .098)]; vs = []; seg = 8
    for i in range(seg):
        a = TAU * i / seg
        for r, z in prof: vs.append(M @ Vector((r * k * math.cos(a) + lean[0] * (z * 10) ** 2 * .01 * k, r * k * math.sin(a) + lean[1] * (z * 10) ** 2 * .01 * k, z * k)))
    m = len(prof); mb.add(vs, [(i * m + q, ((i + 1) % seg) * m + q, ((i + 1) % seg) * m + q + 1, i * m + q + 1) for i in range(seg) for q in range(m - 1)])


def wax_candle(mb, fl, M, h=.3, r=.03, lit=True, k=1.0):
    lathe(mb, [(r * 1.25, 0), (r * 1.12, .012), (r, .04), (r * .98, h * .6), (r * 1.02, h - .02), (r * .86, h), (r * .5, h - .012), (0, h - .014)], 12, M)
    if lit: flame(fl, M @ T(0, 0, h + .004), 1.25 * k)


def candle_cluster(wax, fl, M, n=9, R=.42, seed=0, hmax=.42, rmin=.0):
    """地上一丛蜡烛"""
    rnd = random.Random(seed); pl = []
    for _ in range(n * 12):
        if len(pl) >= n: break
        a = rnd.random() * TAU; q = rmin + (R - rmin) * math.sqrt(rnd.random()); x, y = q * math.cos(a), q * math.sin(a) * .7
        if all(math.hypot(x - b, y - c) > .085 for b, c in pl): pl.append((x, y))
    for x, y in pl:
        r = rnd.uniform(.022, .042); h = hmax * rnd.uniform(.22, 1.0) * (1.1 - .5 * math.hypot(x, y) / R); wax_candle(wax, fl, M @ T(x, y, 0), max(.06, h), r, rnd.random() < .93); lathe(wax, [(r * 2.1, 0), (r * 1.6, .008), (r * .9, .014), (0, .014)], 10, M @ T(x, y, 0) @ S(1 + rnd.random() * .5, 1, 1))


# ------------------------------------------------------------------ 字
def text_mesh(txt, size, depth=.004, font='serif', align='CENTER'):
    if font not in FONT: FONT[font] = bpy.data.fonts.load({'serif': 'C:/Windows/Fonts/STZHONGS.TTF', 'kai': 'C:/Windows/Fonts/STKAITI.TTF', 'li': 'C:/Windows/Fonts/STLITI.TTF'}[font])
    cu = bpy.data.curves.new('字', 'FONT'); cu.body = txt; cu.font = FONT[font]; cu.size = size; cu.extrude = depth; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = 3; cu.space_line = 1.12
    ob = bpy.data.objects.new('字', cu); bpy.context.scene.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); me.name = '字_' + txt.replace('\n', '')[:8]; me.materials.clear(); return me


def flame_shape(k=1.0, n=18):
    """焰教会标记里的火苗外形，(x, z)，底在 0"""
    L = []
    for i in range(n + 1):
        t = i / n; z = t; w = .30 * math.sin(math.pi * min(1, t * .92 + .08)) ** .9 * (1 - t) ** .42 * 1.25; L.append((w + .10 * math.sin(t * math.pi * 1.4) * t, z))
    Rr = [(-.30 * math.sin(math.pi * min(1, t * .92 + .08)) ** .9 * (1 - t) ** .42 * 1.25 + .10 * math.sin(t * math.pi * 1.4) * t, t) for t in [i / n for i in range(n + 1)]]
    return [(x * k, z * k) for x, z in L] + [(x * k, z * k) for x, z in reversed(Rr[:-1])]


def emblem(mb, M, R=.5, th=.03):
    """圆环套火焰；圆环外一圈 ∞ 编带"""
    lathe(mb, [(R, -th / 2), (R * .92, -th / 2), (R * .92, th / 2), (R, th / 2), (R, -th / 2)], 64, M @ Rx(math.pi / 2)); prism(mb, [(x, z - R * .62) for x, z in flame_shape(R * 1.28)], -th / 2, th / 2, M); n = 12
    for sgn in (1, -1):
        pts = [M @ Vector(((R * 1.14 + sgn * R * .075 * math.sin(n * t / 2 * 2)) * math.cos(t), sgn * th * .3 * math.cos(n * t), (R * 1.14 + sgn * R * .075 * math.sin(n * t)) * math.sin(t))) for t in [TAU * i / 144 for i in range(144)]]
        sweep(mb, pts, M.to_3x3() @ Vector((0, 1, 0)), [(-th * .3, -R * .018), (th * .3, -R * .018), (th * .3, R * .018), (-th * .3, R * .018)], closed=True, out=M @ Vector((0, 0, 0)))


# ------------------------------------------------------------------ 房间容器
class Room:
    def __init__(s, code, name, MAT):
        s.code, s.name, s.m = code, name, MAT; s.c = bpy.data.collections.new(f"{code}_{name}"); bpy.context.scene.collection.children.link(s.c); s.n = {}; s.lights = []

    def put(s, part, me, M=I4):
        k = s.n[part] = s.n.get(part, 0) + 1; ob = bpy.data.objects.new(f"{s.name}_{part}_{k:02d}", me); ob.matrix_world = M; s.c.objects.link(ob); return ob

    def mk(s, part, mb, mat, angle=34, M=I4, **k):
        if not mb.f: return None
        return s.put(part, mb.mesh(f"{s.name}_{part}", s.m[mat] if isinstance(mat, str) else mat, angle, **k), M)

    def text(s, part, txt, size, mat, M, depth=.004, font='serif'):
        me = text_mesh(txt, size, depth, font); me.materials.append(s.m[mat]); return s.put(part, me, M)


DW, DS, DR_ = 2.2, 2.3, 1.6       # 统一门洞：宽、直边高、拱高


def door_trim(r, s0, z, w=DW, sp=DS, rs=DR_, face=1, mat='trim', depth=.5, x=0.0):
    """门套。s0 是墙的室内面，face=1 朝北（人从北边看），-1 朝南"""
    y = -s0; mb = MB(); pts = [(x - w / 2, y, z)] + [(x + a, y, z + sp + b) for a, b in arch2d(w, rs, 18)] + [(x + w / 2, y, z)]
    sweep(mb, pts, (0, 1, 0), order_profile(.40), out=(x, y, z + sp)); r.mk('门套', mb, mat, 40)


def shell(r, x0, x1, s0, s1, z0, h, ops=None, mat='wall', t=.5, tops=None):
    """四面墙，各自独立。ops: {'N'|'S'|'W'|'E': [(沿墙坐标, 窗台, 直边顶, 宽, 拱高)]}，坐标 x 或 s，高度相对地面"""
    ops = ops or {}; tops = tops or {}; mt = r.m[mat]; z1 = z0 + h
    def hol(k, conv): return [[(conv(a), z0 + b) for a, b in opening(c, sl, sp, w, rs)] for c, sl, sp, w, rs in ops.get(k, [])]
    def wal(nm, a, b, M, k, conv):
        hs = []; out = [(a, z0 - .3)]
        for c, sl, sp, w, rs in sorted(ops.get(k, []), key=lambda o: conv(o[0])):
            cc = conv(c)
            if sl <= 0: out += [(cc - w / 2, z0 - .3)] + [(cc + p, z0 + sp + q) for p, q in arch2d(w, rs, 16)] + [(cc + w / 2, z0 - .3)]
            else: hs.append([(cc - w / 2, z0 + sl)] + [(cc + p, z0 + sp + q) for p, q in arch2d(w, rs, 16)] + [(cc + w / 2, z0 + sl)])
        out += [(b, z0 - .3)] + (tops[k] if k in tops else [(b, z1), (a, z1)]); r.put('墙', panel(r.name + nm, out, hs, t, M, mt))
    wal('北墙', x0 - t, x1 + t, T(0, -s0 + t / 2, 0), 'N', lambda x: x); wal('南墙', x0 - t, x1 + t, T(0, -s1 - t / 2, 0), 'S', lambda x: x)
    M = lambda x: T(x, 0, 0) @ Rz(math.pi / 2)          # 局部 x -> 世界 y
    wal('西墙', -s1, -s0, M(x0 - t / 2), 'W', lambda s_: -s_); wal('东墙', -s1, -s0, M(x1 + t / 2), 'E', lambda s_: -s_)


def floor(r, x0, x1, s0, s1, z, mat='floor', seed=0, sx=1.05, sy=.8, skip=None, tilt=None, base=True, th=.6, jit=.006):
    mb = MB(); slabs(mb, x0, x1, -s1, -s0, z, sx, sy, seed=seed, skip=skip, tilt=tilt, jit=jit); r.mk('地面石板', mb, mat, 30)
    if base: mb = MB(); box(mb, ((x0 + x1) / 2, -(s0 + s1) / 2, z - .06 - th / 2), (x1 - x0 + 1.0, s1 - s0 + 1.0, th)); r.mk('地面基层', mb, 'dark', 30)


def pane(w, sill, sp, rs, name, mat, M):
    """窗玻璃薄片，局部 XZ"""
    mb = kit.MB(); poly = [(-w / 2, sill)] + [(a, sp + b) for a, b in arch2d(w, rs, 12)] + [(w / 2, sill)]; n = len(poly); mb.add([M @ Vector((a, 0, b)) for a, b in poly], [tuple(range(n))]); me = mb.mesh(name, mat, recalc=False); return me


def window(r, M, w, sill, sp, rs, glass='glassV', lights=2, bar=.11, depth=.26, part='窗'):
    """花窗加玻璃。局部 XZ 平面，Y 朝墙厚"""
    mb = MB(); to3 = lambda a, b: M @ Vector((a, 0, b)); tracery(mb, w, sill, sp, rs, to3, M.to_3x3() @ Vector((0, 1, 0)), lights, bar, depth); r.mk(part + '花格', mb, 'trim', 40)
    if glass: r.put(part + '玻璃', pane(w, sill, sp, rs, r.name + part + '玻璃', r.m[glass], M @ T(0, .03, 0)))


# ------------------------------------------------------------------ 玩法物件
def lamp_shrine(r, M, big=1.0, lit=True):
    """灯龛：墙上的尖拱凹龛，里面一盏大铜灯。局部 -Y 朝房间，原点在地面"""
    k = big; w, sp, rs, dp = 1.7 * k, 1.75 * k, 1.25 * k, 1.05 * k; mb = MB(); st = MB()
    prism(st, [(-w / 2 - .42, 0), (-w / 2 - .42, sp + rs + .55), (w / 2 + .42, sp + rs + .55), (w / 2 + .42, 0), (w / 2, 0)] + [(a, sp + b) for a, b in reversed(arch2d(w, rs, 16))] + [(-w / 2, 0)], -.16, dp, M); box(st, (0, dp + .06, (sp + rs + .55) / 2), (w + .84, .14, sp + rs + .55), M); r.mk('灯龛石壳', st, 'wallN', 30)
    sweep(mb, [M @ Vector((-w / 2, -.17, 0))] + [M @ Vector((a, -.17, sp + b)) for a, b in arch2d(w, rs, 18)] + [M @ Vector((w / 2, -.17, 0))], M.to_3x3() @ Vector((0, 1, 0)), order_profile(.34), out=M @ Vector((0, -.17, sp)))
    prism(mb, [(-w / 2 - .5, sp + .5), (0, sp + rs + 1.35), (w / 2 + .5, sp + .5), (w / 2 + .34, sp + .5), (0, sp + rs + 1.08), (-w / 2 - .34, sp + .5)], -.30, -.06, M)
    for sx in (-1, 1): shaft(mb, M @ T(sx * (w / 2 + .46), -.22, 0), 0, sp + .55, .085, .34, 14); lathe(mb, [(.15, sp + .55), (.16, sp + .65), (.02, sp + 1.5), (.05, sp + 1.55), (0, sp + 1.66)], 8, M @ T(sx * (w / 2 + .46), -.22, 0))
    for i in range(2): cbox(mb, (0, dp * .5 - .25 - .16 * (1 - i), .09 + .18 * i), (w + .5 - .25 * i, dp + .55 - .3 * i, .18), .02, M)
    cbox(mb, (0, dp * .60, .62), (w * .78, dp * .55, .52), .03, M); cbox(mb, (0, dp * .60, .91), (w * .88, dp * .66, .09), .025, M); r.mk('灯龛线脚', mb, 'trim', 40)
    g = MB(); emblem(g, M @ T(0, -.31, sp + rs + .42), .17 * k, .03); r.mk('灯龛徽记', g, 'gold', 40)
    me, gl = MB(), MB(); lantern_prop(me, None, M @ T(0, dp * .58, .955), .95 * k)
    for i in range(6): a = TAU * i / 6; kk = .95 * k / .55; pts = [(.083 * math.cos(a), .083 * math.sin(a)), (.083 * math.cos(a + TAU / 6), .083 * math.sin(a + TAU / 6))]; beam(me, M @ T(0, dp * .58, .955) @ Vector((pts[0][0] * kk, pts[0][1] * kk, .24 * kk)), M @ T(0, dp * .58, .955) @ Vector((pts[1][0] * kk, pts[1][1] * kk, .24 * kk)), .008, .008)
    r.mk('灯龛铜灯', me, 'brass', 40)
    if lit: flame(gl, M @ T(0, dp * .58, 1.30 * k if k > 1 else 1.30), 3.4 * k); r.mk('灯龛火焰', gl, 'flameBig', 60, recalc=False); p = M @ Vector((0, dp * .42, 1.45)); r.lights.append(('lamp', p, 1.0))
    wx, fl = MB(), MB(); candle_cluster(wx, fl, M @ T(-w * .33, -.02, .36), 5, .16, 3, .26); candle_cluster(wx, fl, M @ T(w * .33, -.02, .36), 5, .16, 5, .30); r.mk('灯龛蜡烛', wx, 'wax', 40); r.mk('灯龛烛火', fl, 'flame', 60, recalc=False)


def sack(mb, M, R=.31, H=.80, seed=0):
    """扎口麻袋：底部塌开，袋口扎紧外翻"""
    rg = random.Random(seed); ph = [rg.uniform(0, TAU) for _ in range(5)]; lean = rg.uniform(-.10, .10); K = [(0, 0), (.70, .0), (.97, .10), (1.04, .24), (.96, .42), (.74, .58), (.42, .69), (.17, .745), (.15, .775), (.26, .84), (.40, .93), (.36, .95), (.10, .80)]
    def f(u, v):
        a = TAU * u; q = v * (len(K) - 1); i = min(int(q), len(K) - 2); t = q - i; p = K[i][0] + (K[i + 1][0] - K[i][0]) * t; h = K[i][1] + (K[i + 1][1] - K[i][1]) * t; neck = max(0, min(1, (h - .45) / .28)); rr = R * p * (1 + .045 * math.sin(3 * a + ph[0]) + .03 * math.sin(5 * a + ph[1] + h * 4) + (.05 + .13 * neck) * math.sin(11 * a + ph[2]) * neck)
        return M @ Vector((rr * math.cos(a) * 1.06 + lean * h * h, rr * math.sin(a) * .94, H * h))
    ogrid(mb, f, 44, 30, closed_u=True); lathe(mb, [(R * .15, H * .745), (R * .22, H * .75), (R * .22, H * .775), (R * .15, H * .78)], 14, M @ T(lean * .57, 0, 0))


def rule_sign(r, M, lines, wicks=3, title='仪 轨', dark=0):
    """仪轨牌：立牌，竖排字，顶上三枚灯芯。局部 -Y 朝玩家"""
    # lines 最后一条是暗规：第一圈（D0）不显示；dark=1 时用红字写出来（已揭示）
    lines = lines if dark else lines[:-1]; br, pl = MB(), MB(); w, h = .78, 1.32
    lathe(br, [(.30, 0), (.30, .03), (.22, .06), (.07, .10), (.045, .16), (.045, .34), (.07, .37), (.07, .41), (.03, .45), (.03, .62)], 20, M)
    out = [(-w / 2, .62)] + [(a, 1.62 + b) for a, b in arch2d(w, .46, 12)] + [(w / 2, .62)]; prism(pl, out, -.02, .02, M)
    pts = [M @ Vector((a, 0, b)) for a, b in out]; sweep(br, pts, M.to_3x3() @ Vector((0, 1, 0)), [(-.04, -.012), (.04, -.012), (.045, .018), (.02, .045), (-.02, .045), (-.045, .018)], closed=True, out=M @ Vector((0, 0, 1.3)))
    emblem(br, M @ T(0, -.03, 1.78), .105, .016); emblem(br, M @ T(0, .035, 1.28), .24, .02); r.mk('仪轨牌框', br, 'brass', 40); r.mk('仪轨牌面', pl, 'ivory', 30)
    n = len(lines); r.text('仪轨牌题', title, .085, 'ink', M @ T(0, -.026, 1.585) @ Rx(math.pi / 2))['mx'] = 0.0
    for i, t in enumerate(lines): x = (.5 * (n - 1) - i) * (.20 if n > 2 else .25) * (.88 if n > 3 else 1); r.text('仪轨牌字', '\n'.join(t), .098, 'inkred' if dark and i == n - 1 else 'ink', M @ T(x, -.026, 1.06) @ Rx(math.pi / 2))['mx'] = x
    wx, fl = MB(), MB()
    for i in range(3):
        x = (i - 1) * .17; zt = 1.62 + arch_z(w, .46, x) + .03; lathe(br2 := MB(), [(.012, 0), (.04, .02), (.045, .035), (.015, .035)], 12, M @ T(x, 0, zt)); r.mk('灯芯托', br2, 'brass', 40); wax_candle(wx, fl, M @ T(x, 0, zt + .035), .07, .018, i < wicks, 1.1)
    r.mk('灯芯', wx, 'wax', 40); r.mk('灯芯火', fl, 'flame', 60, recalc=False); r.lights.append(('wick', M @ Vector((0, -.10, 2.25)), .5))


def sedan(r, M, open_=True):
    """轿子：鎏金框、红帘、焰顶"""
    w, g, c = MB(), MB(), MB()
    for sx in (-1, 1):
        for sy in (-1, 1): cbox(w, (sx * .62, sy * .74, .98), (.09, .09, 1.66), .014, M); lathe(g, [(.05, 1.80), (.07, 1.83), (.03, 1.90), (.045, 1.95), (0, 2.05)], 10, M @ T(sx * .62, sy * .74, 0))
        beam(w, M @ Vector((sx * .74, -2.35, .62)), M @ Vector((sx * .74, 2.35, .62)), .075, .085, .018)
        for sy in (-1, 1): lathe(g, [(.052, 0), (.06, .02), (.06, .08), (.045, .10), (.05, .14), (0, .17)], 12, M @ T(sx * .74, sy * 2.35, .62) @ Rx(-sy * math.pi / 2))
    cbox(w, (0, 0, .30), (1.34, 1.58, .12), .02, M); cbox(w, (0, .30, .62), (1.16, .62, .52), .03, M)
    for z in (.42, 1.10, 1.74):
        for sx in (-1, 1): cbox(w, (sx * .62, 0, z), (.07, 1.42, .07), .01, M)
        cbox(w, (0, .74, z), (1.2, .07, .07), .01, M)
    cbox(w, (0, -.74, 1.74), (1.2, .07, .07), .01, M); prism(w, [(-.60, .44), (-.60, 1.08), (.60, 1.08), (.60, .44)], .70, .76, M)
    for sx in (-1, 1): cbox(w, (sx * .62, 0, .76), (.035, 1.36, .62), .01, M); [beam(g, M @ Vector((sx * .645, y, .47)), M @ Vector((sx * .645, y + .32, 1.05)), .02, .02) for y in (-.62, -.30, .02, .34)]; [beam(g, M @ Vector((sx * .645, y + .32, .47)), M @ Vector((sx * .645, y, 1.05)), .02, .02) for y in (-.62, -.30, .02, .34)]
    prof = [(.98, 1.78), (1.02, 1.82), (.98, 1.88), (.80, 1.98), (.52, 2.22), (.28, 2.36), (.14, 2.42), (.12, 2.50), (0, 2.52)]; lathe(w, prof, 4, M @ S(.78, .95, 1) @ Rz(math.pi / 4)); lathe(g, [(1.0, 1.80), (1.05, 1.83), (1.0, 1.87), (1.0, 1.80)], 4, M @ S(.78, .95, 1) @ Rz(math.pi / 4)); prism(g, [(x, z + 2.50) for x, z in flame_shape(.34)], -.02, .02, M)
    for sy in (-1,):
        for sx in (-1, 1): drape(c, M @ Vector((sx * .58, sy * .72, 1.72)), M @ Vector((sx * (.28 if open_ else .03), sy * .72, 1.72)), 1.36, 4, .035, 3 + sx)
    for sx in (-1, 1): drape(c, M @ Vector((sx * .60, -.68, 1.72)), M @ Vector((sx * .60, .68, 1.72)), .62, 8, .03, 8 + sx)
    r.mk('轿身', w, 'oak', 34); r.mk('轿饰', g, 'gold', 40); r.mk('轿帘', c, 'velvet', 60, recalc=False)


def table(mb, M, L, W, h=.78, legs=2, cloth=None):
    cbox(mb, (0, 0, h - .035), (L, W, .07), .014, M)
    for i in range(legs):
        x = -L / 2 + .45 + (L - .9) * i / max(1, legs - 1)
        for sy in (-1, 1): lathe(mb, [(.065, .07), (.075, .10), (.05, .16), (.075, .30), (.085, .40), (.05, .52), (.07, .60), (.07, h - .07)], 12, M @ T(x, sy * (W / 2 - .16), 0)); cbox(mb, (x, sy * (W / 2 - .16), .035), (.15, .15, .07), .01, M)
        cbox(mb, (x, 0, h - .11), (.10, W - .2, .09), .01, M)
    cbox(mb, (0, 0, .15), (L - .9, .08, .07), .01, M)


def chair(mb, M, h=1.15, w=.46):
    for sx in (-1, 1): cbox(mb, (sx * (w / 2 - .03), -.19, .23), (.05, .05, .46), .008, M); cbox(mb, (sx * (w / 2 - .03), .19, h / 2), (.05, .05, h), .008, M); ball(mb, (sx * (w / 2 - .03), .19, h + .02), .034, 8, 6, M=M)
    cbox(mb, (0, 0, .46), (w, .44, .04), .01, M)
    for z in (h - .12, h - .34, h - .52): cbox(mb, (0, .19, z), (w - .08, .025, .10), .008, M)


def barrel(w, i, M, R=.34, h=.92):
    n = 16
    for k in range(n): a0, a1 = TAU * k / n + .012, TAU * (k + 1) / n - .012; w.cur = (k * 7 % n) / n; lathe(w, [(R * .80, 0), (R * .93, h * .22), (R, h * .5), (R * .93, h * .78), (R * .80, h), (R * .74, h), (R * .74, 0), (R * .80, 0)], 2, M, a0, a1)
    lathe(w, [(0, h * .94), (R * .76, h * .94)], n, M)
    for z in (.10, .27, .73, .90): q = R * (.80 + .20 * math.sin(math.pi * z)) + .004; lathe(i, [(q, h * z - .022), (q + .008, h * z - .022), (q + .008, h * z + .022), (q, h * z + .022), (q, h * z - .022)], 24, M)


def crate(mb, M, a=.7, b=.6, h=.55, seed=0):
    rg = random.Random(seed); n = 4
    for sx in (-1, 1):
        for k in range(n): mb.cur = rg.random(); cbox(mb, (sx * (a / 2 - .012), 0, h * (k + .5) / n), (.024, b, h / n - .012), .004, M); mb.cur = rg.random(); cbox(mb, (0, sx * (b / 2 - .012), h * (k + .5) / n), (a - .05, .024, h / n - .012), .004, M)
        for sy in (-1, 1): mb.cur = rg.random(); cbox(mb, (sx * (a / 2 - .03), sy * (b / 2 - .03), h / 2), (.07, .07, h + .01), .006, M)
    for k in range(5): mb.cur = rg.random(); cbox(mb, (-a / 2 + a * (k + .5) / 5, 0, h - .01), (a / 5 - .012, b, .026), .004, M)


def book(mb, pg, M, w=.17, d=.24, t=.05):
    cbox(mb, (0, 0, .004), (w, d, .008), .002, M); cbox(mb, (0, 0, t - .004), (w, d, .008), .002, M); cbox(mb, (-w / 2 + .004, 0, t / 2), (.010, d, t), .002, M); box(pg, (.006, 0, t / 2), (w - .018, d - .016, t - .014), M)


def books(mb, pg, M, n=5, seed=0):
    rg = random.Random(seed); z = 0
    for _ in range(n): t = rg.uniform(.03, .075); mb.cur = rg.random(); book(mb, pg, M @ T(rg.uniform(-.02, .02), rg.uniform(-.02, .02), z) @ Rz(rg.uniform(-.5, .5)), rg.uniform(.15, .21), rg.uniform(.21, .29), t); z += t


def shelf_books(mb, pg, M, L, seed=0):
    rg = random.Random(seed); x = -L / 2
    while x < L / 2 - .05:
        t = rg.uniform(.025, .065); h = rg.uniform(.20, .31); mb.cur = rg.random()
        if rg.random() < .06: x += .10; continue
        cbox(mb, (x + t / 2, 0, h / 2), (t - .003, .19, h), .004, M @ T(0, rg.uniform(-.015, .015), 0)); x += t


def jar(mb, M, r=.10, h=.24, seed=0):
    q = random.Random(seed).uniform(.7, 1.0); lathe(mb, [(0, 0), (r * .62, 0), (r * .7, .01), (r, h * .42), (r * .96, h * .60), (r * .52 * q, h * .84), (r * .50 * q, h * .90), (r * .62 * q, h), (r * .5 * q, h), (r * .4 * q, h * .9), (0, h * .85)], 18, M)


def torch(r, M, lit=True):
    """墙上的烛托。局部 -Y 朝房间"""
    i, wx, fl = MB(), MB(), MB(); cbox(i, (0, -.015, 0), (.10, .03, .34), .008, M); pts = [M @ Vector((0, y, z)) for y, z in [(-.02, -.06), (-.12, -.10), (-.22, -.06), (-.26, .03)]]; sweep(i, pts, M.to_3x3() @ Vector((1, 0, 0)), [(-.012, -.012), (.012, -.012), (.012, .012), (-.012, .012)])
    lathe(i, [(.015, .02), (.075, .05), (.085, .07), (.03, .07)], 14, M @ T(0, -.26, 0)); wax_candle(wx, fl, M @ T(0, -.26, .07), .17, .032, lit, 1.3); r.mk('壁烛托', i, 'iron', 40); r.mk('壁烛', wx, 'wax', 40); r.mk('壁烛火', fl, 'flame', 60, recalc=False)
    if lit: r.lights.append(('candle', M @ Vector((0, -.34, .36)), 1.0))


def standing_candles(r, M, h=1.55, arms=4, light=1.0):
    b, w, f = MB(), MB(), MB(); candelabrum(b, w, f, M, h, arms); r.mk('立烛台', b, 'brass', 40); r.mk('立烛台蜡', w, 'wax', 40); r.mk('立烛台火', f, 'flame', 60, recalc=False)
    if light: r.lights.append(('candle', M @ Vector((0, 0, h + .55)), light * 1.5))


def hung_ring(r, M, R=1.05, n=10, hang=6.0, light=1.0):
    b, w, f = MB(), MB(), MB(); chandelier(b, w, f, M, R, n, 1.5, hang); r.mk('吊灯', b, 'brass', 40); r.mk('吊灯蜡', w, 'wax', 40); r.mk('吊灯火', f, 'flame', 60, recalc=False)
    if light: r.lights.append(('chand', M @ Vector((0, 0, .75)), light))


def sarcophagus(st, M, L=2.25, W=.98, h=.72, seed=0, lid=True, shift=0.0):
    cbox(st, (0, 0, .06), (W + .22, L + .22, .12), .02, M); cbox(st, (0, 0, .15), (W + .10, L + .10, .07), .02, M); cbox(st, (0, 0, h / 2 + .10), (W - .06, L - .06, h - .12), .015, M)
    for sx in (-1, 1):
        for k in range(5):
            y = -L / 2 + L * (k + .5) / 5; pts = [M @ Vector((sx * (W / 2 - .03), y - .17, .26)), *[M @ Vector((sx * (W / 2 - .03), y + a, .42 + b)) for a, b in arch2d(.34, .20, 6)], M @ Vector((sx * (W / 2 - .03), y + .17, .26))]; sweep(st, pts, M.to_3x3() @ Vector((1, 0, 0)), [(-.03, -.018), (.03, -.018), (.03, .018), (-.03, .018)])
    for sy in (-1, 1): pts = [M @ Vector((-.26, sy * (L / 2 - .03), .26)), *[M @ Vector((a, sy * (L / 2 - .03), .40 + b)) for a, b in arch2d(.52, .24, 8)], M @ Vector((.26, sy * (L / 2 - .03), .26))]; sweep(st, pts, M.to_3x3() @ Vector((0, 1, 0)), [(-.03, -.018), (.03, -.018), (.03, .018), (-.03, .018)])
    if lid:
        Q = M @ T(shift, 0, h + .02) @ Rz(shift * .25); cbox(st, (0, 0, .06), (W + .12, L + .12, .12), .025, Q); prism(st, [(-W / 2 + .02, .12), (-.14, .25), (.14, .25), (W / 2 - .02, .12)], -L / 2 + .02, L / 2 - .02, Q)


def band(mb, r, rs, shafts, z, h=.07, off=.014, M=I4, n=96):
    """贴着束柱外形走的一道箍"""
    def rad(a):
        q = r
        for k in range(shafts):
            rr = rs * (1.15 if k % 2 == 0 else .82); c = r + rr * .42; d = (a - TAU * k / shafts + math.pi) % TAU - math.pi; s_ = c * math.sin(d)
            if abs(s_) < rr and math.cos(d) > 0: q = max(q, c * math.cos(d) + math.sqrt(rr * rr - s_ * s_))
        return q
    R = [rad(TAU * i / n) for i in range(n)]; vs = []
    for o, zz in ((-.01, z - h / 2), (off, z - h / 2), (off + .012, z), (off, z + h / 2), (-.01, z + h / 2)): vs += [M @ Vector(((R[i] + o) * math.cos(TAU * i / n), (R[i] + o) * math.sin(TAU * i / n), zz)) for i in range(n)]
    mb.add(vs, [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for q in range(4) for i in range(n)])


def rail(mb, p0, p1, h=1.0, n=None, post=True):
    """石栏杆：小拱连排"""
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; n = n or max(1, round(L / .42)); up = Vector((0, 0, 1)); beam(mb, p0 + up * (h - .06), p1 + up * (h - .06), .22, .13, .025); beam(mb, p0 + up * .07, p1 + up * .07, .24, .14, .02)
    for i in range(n + 1): p = p0.lerp(p1, i / n); lathe(mb, [(.065, .14), (.07, .17), (.038, .22), (.036, h - .30), (.055, h - .24), (.07, h - .16), (.07, h - .12)], 10, T(*p))
    if post:
        for p in (p0, p1): cbox(mb, (0, 0, (h + .12) / 2), (.30, .30, h + .12), .02, T(*p)); lathe(mb, [(.17, h + .12), (.19, h + .16), (.12, h + .22), (.14, h + .30), (.08, h + .40), (0, h + .44)], 14, T(*p))


def column(r, x, s_, z0, zc, rad=.42, part='柱', shafts=0, mat='trim', cache={}):
    """圆柱或束柱，同尺寸共用网格"""
    k = (r.code, rad, round(zc - z0, 3), shafts, mat)
    if k not in cache or cache[k].name not in bpy.data.meshes:
        mb = MB(); H = zc - z0
        if shafts: pier(mb, H, rad, shafts, rad * .28, min(.95, H * .13), min(.85, H * .13), 1 if H > 5 else 0)
        else: base(mb, I4, rad * 1.1, min(.7, H * .16)); lathe(mb, [(rad, min(.7, H * .16) * .9), (rad * .97, H - .5)], 32); capital(mb, T(0, 0, H - min(.62, H * .17)), rad * 1.0, rad * 1.55, min(.62, H * .17), 12, .14)
        cache[k] = mb.mesh(f"{r.name}_{part}", r.m[mat], 40)
    return r.put(part, cache[k], T(x, -s_, z0))
