# Throwaway parametric kit used ONLY to render preview images (lives in the scratchpad).
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

TAU = math.tau
I4 = Matrix.Identity(4)


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    return sc


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def Rz(a):
    return Matrix.Rotation(a, 4, 'Z')


def Rx(a):
    return Matrix.Rotation(a, 4, 'X')


def Ry(a):
    return Matrix.Rotation(a, 4, 'Y')


def S(x, y, z):
    return Matrix.Diagonal((x, y, z, 1))


# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(s):
        s.v = []; s.f = []; s.uv = []; s.any_uv = False

    def add(s, verts, faces, uvs=None):
        o = len(s.v)
        s.v.extend((p[0], p[1], p[2]) for p in verts)
        for i, f in enumerate(faces):
            s.f.append(tuple(k + o for k in f))
            s.uv.append(uvs[i] if uvs else None)
        if uvs:
            s.any_uv = True

    def merge(s, other, M=I4):
        o = len(s.v)
        s.v.extend(tuple(M @ Vector(p)) for p in other.v)
        s.f.extend(tuple(k + o for k in f) for f in other.f)
        s.uv.extend(other.uv)
        s.any_uv |= other.any_uv

    def mesh(s, name, mat=None, angle=34, recalc=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        if s.any_uv:
            lay = me.uv_layers.new(name="UV")
            k = 0
            for fi, f in enumerate(s.f):
                u = s.uv[fi]
                for j in range(len(f)):
                    lay.data[k].uv = u[j] if u else (0, 0)
                    k += 1
        if recalc:
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me); bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(angle))
        if mat:
            me.materials.append(mat)
        return me


OFF = [I4]


def put(name, me, M=I4, coll=None):
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = OFF[0] @ M
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


# ------------------------------------------------------------------ primitives
def box(mb, c, s, M=I4):
    x, y, z = c; a, b, h = s[0] / 2, s[1] / 2, s[2] / 2
    vs = [M @ Vector((x + i * a, y + j * b, z + k * h)) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    mb.add(vs, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])


def cbox(mb, c, s, ch=0.02, M=I4):
    """box with chamfered edges"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=S(*s))
    ch = min(ch, min(s) * 0.45)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=ch, segments=2, profile=0.6, affect='EDGES')
    bm.verts.ensure_lookup_table()
    MM = M @ T(*c)
    mb.add([MM @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def lathe(mb, prof, segs=24, M=I4, a0=0.0, a1=TAU, mod=None):
    full = abs((a1 - a0) - TAU) < 1e-6
    n = segs if full else segs + 1
    vs = []; m = len(prof)
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        c, s_ = math.cos(a), math.sin(a)
        for (r, z) in prof:
            rr = r * (mod(a, z) if mod else 1.0)
            vs.append(M @ Vector((rr * c, rr * s_, z)))
    fs = []
    for i in range(segs):
        j = (i + 1) % n if full else i + 1
        for k in range(m - 1):
            fs.append((i * m + k, j * m + k, j * m + k + 1, i * m + k + 1))
    if full:
        if prof[0][0] > 1e-5:
            fs.append(tuple(i * m for i in range(n - 1, -1, -1)))
        if prof[-1][0] > 1e-5:
            fs.append(tuple(i * m + m - 1 for i in range(n)))
    mb.add(vs, fs)


def cyl(mb, p0, p1, r, segs=10, r1=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    lathe(mb, [(r, 0), (r if r1 is None else r1, d.length)], segs, Matrix.Translation(p0) @ q)


def ball(mb, c, r, segs=16, rings=10, sc=(1, 1, 1), M=I4):
    prof = [(math.sin(math.pi * i / rings), -math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    prof = [(max(0, a) * r, b * r) for a, b in prof]
    lathe(mb, prof, segs, M @ T(*c) @ S(*sc))


def sweep(mb, pts, N, prof, closed=False, caps=True, out=None, offs=0.0):
    """sweep a closed 2D profile (u along plane normal N, v in-plane outward) along a planar path"""
    pts = [Vector(p) for p in pts]
    N = Vector(N).normalized()
    n = len(pts); m = len(prof); sgn = 1
    vs = []
    for i, p in enumerate(pts):
        a = pts[i - 1] if (closed or i > 0) else None
        b = pts[(i + 1) % n] if (closed or i < n - 1) else None
        t0 = (p - a).normalized() if a is not None else None
        t1 = (b - p).normalized() if b is not None else None
        k = 1.0
        if t0 is None: t = t1
        elif t1 is None: t = t0
        else:
            t = t0 + t1
            t = t.normalized() if t.length > 1e-6 else t1
            k = 1 / max(0.35, t.dot(t1))
        v = N.cross(t)
        if i == 0 and out is not None and (p - Vector(out)).dot(v) < 0:
            sgn = -1
        for (u, w) in prof:
            vs.append(p + N * u + v * (sgn * (w + offs) * k))
    fs = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for a in range(m):
            b = (a + 1) % m
            fs.append((i * m + a, i * m + b, j * m + b, j * m + a))
    if caps and not closed:
        fs.append(tuple(range(m - 1, -1, -1)))
        fs.append(tuple((n - 1) * m + a for a in range(m)))
    mb.add(vs, fs)


def arch2d(s, r, n=18, stilt=0.0):
    """points of an arch from (-s/2,0) over (0,r+stilt) to (s/2,0); pointed if r>s/2"""
    h = s / 2; out = []
    if r > h + 1e-6:
        c = (r * r - h * h) / s; R = h + c
        a1 = math.pi - math.atan2(r, c)
        left = [(c + R * math.cos(math.pi + (a1 - math.pi) * i / n),
                 R * math.sin(math.pi + (a1 - math.pi) * i / n)) for i in range(n + 1)]
        out = left + [(-x, z) for x, z in reversed(left[:-1])]
    else:
        R = (h * h + r * r) / (2 * r); p0 = math.asin(min(1, h / R))
        for i in range(2 * n + 1):
            p = -p0 + 2 * p0 * i / (2 * n)
            out.append((R * math.sin(p), r - R + R * math.cos(p)))
    out = [(x, z + stilt) for x, z in out]
    if stilt > 1e-6:
        out = [(-h, 0.0)] + out + [(h, 0.0)]
    return out


def arch_z(s, r, x, stilt=0.0):
    h = s / 2
    if r > h:
        c = (r * r - h * h) / s; R = h + c
        return stilt + math.sqrt(max(0, R * R - (abs(x) + c) ** 2))
    R = (h * h + r * r) / (2 * r)
    return stilt + r - R + math.sqrt(max(0, R * R - x * x))


def arcpts(cx, cy, r, a0, a1, n=6):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


D = math.radians


def mirror_prof(left):
    """left half from outer to center (u<=0) -> full closed profile"""
    right = [(-u, v) for u, v in reversed(left) if abs(u) > 1e-6]
    return left + right


def rib_profile(w=0.34, h=0.42):
    L = [(-w / 2, 0.03), (-w / 2, -h * .34)]
    L += arcpts(-w * .5, -h * .52, h * .16, D(80), D(-40), 4)
    L += arcpts(0, -h + w * .26, w * .27, D(170), D(270), 6)
    return mirror_prof(L)


def order_profile(w=.46):
    """stepped arcade orders with rolls; v=0 at opening edge, negative = into opening"""
    k = w / .46
    L = [(-.46, .06), (-.46, -.03)]
    L += arcpts(-.395, -.075, .065, D(170), D(310), 6)
    L += [(-.31, -.09), (-.285, -.16)]
    L += arcpts(-.215, -.215, .07, D(160), D(315), 6)
    L += [(-.125, -.215), (-.095, -.27)]
    L += arcpts(0, -.30, .078, D(185), D(270), 5)
    return mirror_prof([(u * k, v * k) for u, v in L])


def bar_profile(w=.12, d=.26):
    return [(-d / 2, -w * .22), (-d * .2, -w / 2), (d * .2, -w / 2), (d / 2, -w * .22),
            (d / 2, w * .22), (d * .2, w / 2), (-d * .2, w / 2), (-d / 2, w * .22)]


def string_profile(h=.28, p=.2):
    """string course: u = out of wall, v = up"""
    return [(0, 0), (p * .45, h * .12)] + arcpts(p * .62, h * .34, p * .34, D(-70), D(80), 5) + \
           [(p * .55, h * .62), (p, h * .72), (p * .98, h * .86), (0, h * 1.12)]


def panel(name, outline, holes, thick, M, mat, sharp=28):
    """flat wall piece with holes. 2D x,y -> local X,Z ; thickness along local Y"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = thick / 2
    for poly in [outline] + list(holes):
        sp = cu.splines.new('POLY'); sp.points.add(len(poly) - 1)
        for p, (x, y) in zip(sp.points, poly):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    me.transform(M @ Rx(math.pi / 2))
    me.shade_flat()
    me.materials.clear(); me.materials.append(mat)
    return me


def opening(cx, sill, spring, w, rise, n=16):
    """closed polygon of a pointed opening"""
    return [(cx - w / 2, sill)] + [(cx + x, spring + z) for x, z in arch2d(w, rise, n)] + [(cx + w / 2, sill)]


# ------------------------------------------------------------------ gothic parts
def foil(mb, cx, cz, r, n, to3, N, w=.07, d=.16, rot=0.0, seg=10):
    """n-foil inscribed in circle r"""
    dd = r / (1 + math.sin(math.pi / n)); rf = dd * math.sin(math.pi / n)
    half = math.pi / 2 + math.pi / n
    for i in range(n):
        ph = rot + TAU * i / n
        c = (cx + dd * math.cos(ph), cz + dd * math.sin(ph))
        pts = [to3(c[0] + rf * math.cos(ph - half + 2 * half * k / seg),
                   c[1] + rf * math.sin(ph - half + 2 * half * k / seg)) for k in range(seg + 1)]
        sweep(mb, pts, N, bar_profile(w, d), out=to3(*c))


def ring(mb, cx, cz, r, to3, N, w=.12, d=.26, seg=40, prof=None):
    pts = [to3(cx + r * math.cos(TAU * i / seg), cz + r * math.sin(TAU * i / seg)) for i in range(seg)]
    sweep(mb, pts, N, prof or bar_profile(w, d), closed=True, out=to3(cx, cz))


def tracery(mb, w, sill, spring, rise, to3, N, lights=2, bar=.13, depth=.3, foils=4):
    """two-light gothic window: frame, mullions, sub arches, oculus with n-foil, cusped heads"""
    h = w / 2
    fr = [(-h, sill)] + [(x, spring + z) for x, z in arch2d(w, rise, 18)] + [(h, sill)]
    sweep(mb, [to3(*p) for p in fr], N, bar_profile(bar * 1.5, depth * 1.35), out=to3(0, spring))
    sweep(mb, [to3(-h, sill), to3(h, sill)], N, bar_profile(bar * 1.5, depth * 1.35))
    sw = w / lights
    srise = sw * .92; sspr = spring - sw * .18
    for i in range(lights):
        cx = -h + sw * (i + .5)
        ar = [(cx + x, sspr + z) for x, z in arch2d(sw, srise, 12)]
        sweep(mb, [to3(*p) for p in ar], N, bar_profile(bar, depth), out=to3(cx, sspr))
        rr = sw * .36
        half = math.pi / 2 + math.pi / 3
        dd = rr / (1 + math.sin(math.pi / 3)); rf = dd * math.sin(math.pi / 3)
        for ph in (math.pi / 2, math.pi / 2 + TAU / 3, math.pi / 2 - TAU / 3):
            c = (cx + dd * math.cos(ph), sspr + sw * .22 + dd * math.sin(ph))
            lo = half * (1.0 if ph == math.pi / 2 else .62)
            pts = [to3(c[0] + rf * math.cos(ph - lo + 2 * lo * k / 10), c[1] + rf * math.sin(ph - lo + 2 * lo * k / 10)) for k in range(11)]
            sweep(mb, pts, N, bar_profile(bar * .55, depth * .6), out=to3(*c))
    for i in range(1, lights):
        x = -h + sw * i
        sweep(mb, [to3(x, sill), to3(x, sspr)], N, bar_profile(bar, depth))
    if lights == 2:
        c = (rise * rise - h * h) / w; R = h + c
        sc_ = (srise ** 2 - (sw / 2) ** 2) / sw; sR = sw / 2 + sc_
        lo, hi = sspr + srise * .6, spring + rise
        for _ in range(40):
            z = (lo + hi) / 2
            d_out = R - math.hypot(c, z - spring)
            d_in = math.hypot(sw / 2 + sc_, z - sspr) - sR
            if d_in < d_out: lo = z
            else: hi = z
        rc = max(.12, R - math.hypot(c, z - spring)) - bar * .2
        ring(mb, 0, z, rc, to3, N, bar, depth)
        foil(mb, 0, z, rc - bar * .45, foils, to3, N, bar * .6, depth * .62, rot=math.pi / 4)
    return


def rose(mb, R, to3, N, petals=12, bar=.17, depth=.42):
    """rose window modelled on the approved mood image: quatrefoil core, rounded petals, outer ring of foils"""
    big = mirror_prof([(-.46, .34), (-.46, .10)] + arcpts(-.36, .06, .10, D(170), D(300), 6) + [(-.24, .02), (-.22, -.06)] + arcpts(-.12, -.08, .09, D(170), D(270), 5))
    ring(mb, 0, 0, R, to3, N, prof=big, seg=96)
    r0 = R * .17
    ring(mb, 0, 0, r0, to3, N, bar, depth, seg=36)
    foil(mb, 0, 0, r0 - bar * .4, 4, to3, N, bar * .6, depth * .6, rot=math.pi / 4)
    r2 = R * .70
    da = TAU / petals
    for i in range(petals):
        a = da * i
        rp = r2 * math.sin(da / 2) / (1 + math.sin(da / 2)) * 1.0
        rc = r2 - rp
        rr = rc * math.sin(da / 2) * .985
        ca = (rc * math.cos(a), rc * math.sin(a))
        e = a - da / 2 + .0
        p0 = (r0 * 1.02 * math.cos(a - da * .40), r0 * 1.02 * math.sin(a - da * .40))
        p1 = (r0 * 1.02 * math.cos(a + da * .40), r0 * 1.02 * math.sin(a + da * .40))
        half = math.pi / 2 + .12
        tip = [(ca[0] + rr * math.cos(a - half + 2 * half * k / 16), ca[1] + rr * math.sin(a - half + 2 * half * k / 16)) for k in range(17)]
        sweep(mb, [to3(*p) for p in [p0] + tip + [p1]], N, bar_profile(bar, depth), out=to3(*ca))
        foil(mb, ca[0], ca[1], rr - bar * .42, 3, to3, N, bar * .5, depth * .5, rot=a)
    r3 = R * .855
    rr = min(R - r3 - .02, r3 * math.sin(da / 2) * .92)
    for i in range(petals):
        a = da * (i + .5)
        c = (r3 * math.cos(a), r3 * math.sin(a))
        ring(mb, c[0], c[1], rr, to3, N, bar * .85, depth, seg=26)
        foil(mb, c[0], c[1], rr - bar * .38, 4, to3, N, bar * .5, depth * .5, rot=a)
        a2 = da * i
        sweep(mb, [to3(r2 * .985 * math.cos(a2), r2 * .985 * math.sin(a2)), to3(R * math.cos(a2), R * math.sin(a2))], N, bar_profile(bar * .8, depth))


def leaf_mesh(mb, M, w=.2, h=.34, curl=.16, nu=4, nv=8):
    """a crocket leaf: grows up from a bell and curls outwards (+X)"""
    vs = []
    for j in range(nv + 1):
        t = j / nv
        a = t * 1.25 * math.pi
        if t < .62:
            z = h * t / .62 * .92; x = .05 * t
        else:
            q = (t - .62) / .38
            z = h * (.92 + .10 * math.sin(q * math.pi)) - h * .12 * q * q
            x = .03 + curl * math.sin(q * math.pi * .5)
        ww = w * (.30 + .95 * math.sin(math.pi * min(1, t * .88 + .10)) ** .8) * .5
        for i in range(nu + 1):
            u = -1 + 2 * i / nu
            rib = .022 * (1 - abs(u)) - .03 * u * u
            vs.append(M @ Vector((x + rib, ww * u, z)))
    fs = []
    for j in range(nv):
        for i in range(nu):
            k = j * (nu + 1) + i
            fs.append((k, k + 1, k + nu + 2, k + nu + 1))
    mb.add(vs, fs)


def capital(mb, M, r0=.62, r1=.92, h=.75, leaves=12, aba=.2, segs=8):
    lathe(mb, [(r0 + .02, 0), (r0 + .085, .03), (r0 + .085, .085), (r0 + .02, .115), (r0, .14)], 32, M)
    bell = [(r0, .12)] + [(r0 + (r1 - r0) * .82 * (t ** 2.2), .12 + (h - aba - .12) * t) for t in [i / 8 for i in range(1, 9)]]
    lathe(mb, bell, 32, M)
    for tier, (cnt, sc_, z0, off) in enumerate(((leaves, .82, .13, 0), (leaves, 1.0, .20, .5))):
        for i in range(cnt):
            a = TAU * (i + off) / cnt
            leaf_mesh(mb, M @ Rz(a) @ T(r0 * .99 + tier * .015, 0, z0) @ S(1, 1, 1),
                      w=TAU * r0 / cnt * 1.05, h=(h - aba - .14) * (.72 if tier == 0 else .92), curl=(r1 - r0) * (.45 if tier == 0 else .72))
    ra = r1 / math.cos(math.pi / segs)
    lathe(mb, [(ra * .88, h - aba), (ra * .95, h - aba * .72), (ra * .95, h - aba * .55), (ra, h - aba * .48), (ra, h - .02), (ra * .985, h)], segs, M @ Rz(math.pi / segs))


def base(mb, M, r=.62, h=.95):
    q = 1 / math.cos(math.pi / 8)
    lathe(mb, [(r * 1.62 * q, 0), (r * 1.62 * q, h * .36), (r * 1.52 * q, h * .42), (r * 1.46 * q, h * .44), (r * 1.46 * q, h * .62), (r * 1.36 * q, h * .67)], 8, M @ Rz(math.pi / 8))
    lathe(mb, [(r * 1.36, h * .66)] + [(x, z) for x, z in arcpts(r * 1.28, h * .74, r * .115, D(-80), D(90), 6)] +
          [(r * 1.17, h * .83)] + [(x, z) for x, z in arcpts(r * 1.12, h * .90, r * .07, D(-60), D(90), 5)] + [(r * 1.0, h * 1.0)], 40, M)


def pier(mb, H, r=.62, shafts=8, rs=.17, base_h=.95, cap_h=.8, rings=1, M=I4, leaves=14):
    """clustered pier: core + attached shafts + octagonal plinth + leaf capital"""
    base(mb, M, r * 1.18, base_h)
    z0, z1 = base_h * .9, H - cap_h + .05
    lathe(mb, [(r, z0), (r, z1)], 32, M)
    for i in range(shafts):
        a = TAU * (i + .5) / shafts if shafts % 4 else TAU * i / shafts
        rr = rs * (1.15 if i % 2 == 0 else .82)
        m2 = M @ Rz(a) @ T(r + rr * .42, 0, 0)
        lathe(mb, [(rr, z0), (rr, z1)], 14, m2)
        lathe(mb, [(rr * 1.0, z0), (rr * 1.45, z0 + .02), (rr * 1.5, z0 + .07), (rr * 1.15, z0 + .12), (rr * 1.28, z0 + .15), (rr, z0 + .2)], 14, m2)
    for k in range(rings):
        z = z0 + (z1 - z0) * (k + 1) / (rings + 1)
        lathe(mb, [(r + rs * .9, z - .10), (r + rs * 1.5, z - .07), (r + rs * 1.6, z), (r + rs * 1.5, z + .07), (r + rs * .9, z + .10)], 40, M)
    capital(mb, M @ T(0, 0, H - cap_h), r * 1.12, r * 1.62, cap_h, leaves)


def shaft(mb, M, z0, z1, r, cap=.4, segs=14, basez=True):
    lathe(mb, [(r, z0), (r, z1 - cap)], segs, M)
    if basez:
        lathe(mb, [(r * 1.7, z0), (r * 1.7, z0 + .08), (r * 1.5, z0 + .13), (r * 1.15, z0 + .17), (r * 1.3, z0 + .21), (r, z0 + .26)], segs, M)
    if cap:
        lathe(mb, [(r, z1 - cap), (r * 1.25, z1 - cap + .03), (r * 1.25, z1 - cap + .07), (r, z1 - cap + .1), (r * 1.15, z1 - cap * .5), (r * 1.75, z1 - cap * .24), (r * 2.0, z1 - cap * .22), (r * 2.0, z1 - .02), (r * 1.95, z1)], segs, M)


def _resample(pts, n):
    pts = [Vector(p) for p in pts]; L = [0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    out = []; k = 0
    for i in range(n + 1):
        d = L[-1] * i / n
        while k < len(L) - 2 and L[k + 1] < d: k += 1
        seg = L[k + 1] - L[k]
        out.append(pts[k].lerp(pts[k + 1], 0 if seg < 1e-9 else (d - L[k]) / seg))
    return out, L[-1]


def rib_vault(web, ribs, x0, x1, y0, y1, zs, rise_x, rise_y, rise_d, stilt_x=0, stilt_y=0, rp=None, dp=None, ridge=False, boss=.34, nt=22, nu=8, ribx=(True, True), riby=(True, True)):
    """quadripartite rib vault. x-arches span x at y0/y1, y-arches span y at x0/x1"""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; sx, sy = x1 - x0, y1 - y0
    rp = rp or rib_profile(); dp = dp or rib_profile(.28, .36)
    ax = arch2d(sx, rise_x, 18, stilt_x); ay = arch2d(sy, rise_y, 18, stilt_y)
    dl = math.hypot(sx, sy); ad = arch2d(dl, rise_d, 22)
    ux = Vector((sx / dl, sy / dl, 0)); uy = Vector((sx / dl, -sy / dl, 0))
    X0 = [Vector((cx + t, y0, zs + z)) for t, z in ax]; X1 = [Vector((cx + t, y1, zs + z)) for t, z in ax]
    Y0 = [Vector((x0, cy + t, zs + z)) for t, z in ay]; Y1 = [Vector((x1, cy + t, zs + z)) for t, z in ay]
    D0 = [Vector((cx, cy, zs)) + ux * t + Vector((0, 0, z)) for t, z in ad]
    D1 = [Vector((cx, cy, zs)) + uy * t + Vector((0, 0, z)) for t, z in ad]
    halves = lambda P: (P[:len(P) // 2 + 1], list(reversed(P[len(P) // 2:])))
    (x0a, x0b), (x1a, x1b) = halves(X0), halves(X1)
    (y0a, y0b), (y1a, y1b) = halves(Y0), halves(Y1)
    (d0a, d0b), (d1a, d1b) = halves(D0), halves(D1)  # d0a from (x0,y0) ; d0b from (x1,y1); d1a from (x0,y1); d1b from (x1,y0)
    cells = [(x0a, d0a), (x0b, d1b), (x1a, d1a), (x1b, d0b), (y0a, d0a), (y0b, d1a), (y1a, d1b), (y1b, d0b)]
    for A, B in cells:
        pa, la = _resample(A, nt); pb, lb = _resample(B, nt)
        vs = []; uv = []
        for i in range(nt + 1):
            for j in range(nu + 1):
                q = j / nu
                p = pa[i].lerp(pb[i], q)
                p.z += .10 * math.sin(math.pi * q) * math.sin(math.pi * min(1, i / nt * 1.0)) * min(1, (pa[i] - pb[i]).length / 2)
                vs.append(p); uv.append(((pa[i] - pb[i]).length * q, (la + lb) / 2 * i / nt))
        fs = []; fu = []
        for i in range(nt):
            for j in range(nu):
                k = i * (nu + 1) + j
                f = (k, k + 1, k + nu + 2, k + nu + 1)
                fs.append(f); fu.append([uv[q] for q in f])
        web.add(vs, fs, fu)
    c0 = Vector((cx, cy, zs))
    if ribx[0]: sweep(ribs, X0, (0, 1, 0), rp, out=(cx, y0, zs))
    if ribx[1]: sweep(ribs, X1, (0, 1, 0), rp, out=(cx, y1, zs))
    wp = rib_profile(.2, .2)
    if riby[0]: sweep(ribs, Y0, (1, 0, 0), wp, out=(x0, cy, zs))
    if riby[1]: sweep(ribs, Y1, (1, 0, 0), wp, out=(x1, cy, zs))
    sweep(ribs, D0, (-ux.y, ux.x, 0), dp, out=c0); sweep(ribs, D1, (-uy.y, uy.x, 0), dp, out=c0)
    if boss:
        zt = zs + rise_d
        lathe(ribs, [(0, -.62), (boss * .35, -.60), (boss * .8, -.52), (boss, -.40), (boss * .9, -.28), (boss * 1.05, -.2), (boss * .7, -.02), (0, 0)], 20, T(cx, cy, zt))


# ------------------------------------------------------------------ props
def candle(mb, fl, M, h=.3, r=.028, lit=True, tray=False):
    n = 8
    lathe(mb, [(r * 1.05, 0), (r, h * .5), (r * .98, h - .012), (r * .7, h), (0, h - .004)], n, M)
    if lit and fl is not None:
        lathe(fl, [(0, 0), (.011, .012), (.0135, .028), (.008, .055), (0, .085)], 7, M @ T(0, 0, h + .008))


def chain(mb, p0, p1, link=.11, r=.010):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    n = max(2, int(L / (link * .74)))
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    ring_ = []
    segs = 8
    for i in range(segs):
        a = TAU * i / segs
        ring_.append((link * .30 * math.cos(a), link * .5 * math.sin(a)))
    for k in range(n):
        M = T(*(p0 + d * ((k + .5) / n))) @ q @ Rz(math.pi / 2 * (k % 2))
        pts = [M @ Vector((x, 0, z)) for x, z in ring_]
        sweep(mb, pts, (M.to_3x3() @ Vector((0, 1, 0))), [(-r, -r), (r, -r), (r, r), (-r, r)], closed=True)


def chandelier(metal, wax, fl, M, R=1.05, n=10, drop=1.5, hang=6.0):
    """ring chandelier of the mood image"""
    prof = [(-.03, -.055), (.03, -.055), (.03, .055), (-.03, .055)]
    for z in (0, .17):
        pts = [M @ Vector((R * math.cos(TAU * i / 56), R * math.sin(TAU * i / 56), z)) for i in range(56)]
        lathe(metal, [(R - .03, z - .03), (R + .035, z - .03), (R + .045, z), (R + .035, z + .03), (R - .03, z + .03), (R - .03, z - .03)], 64, M)
    lathe(metal, [(R - .012, .02), (R + .012, .02), (R + .012, .15), (R - .012, .15), (R - .012, .02)], 64, M)
    for i in range(n * 3):
        a = TAU * i / (n * 3)
        ball(metal, (R + .028, 0, .085), .022, 6, 4, M=M @ Rz(a))
    for i in range(n):
        m2 = M @ Rz(TAU * i / n) @ T(R + .01, 0, 0)
        lathe(metal, [(0, -.16), (.018, -.15), (.03, -.11), (.015, -.07), (.03, -.03)], 8, m2)
        lathe(metal, [(.02, .17), (.025, .21), (.065, .235), (.07, .25), (.03, .25)], 12, m2)
        candle(wax, fl, m2 @ T(0, 0, .25), .26 + .05 * ((i * 7) % 3), .03)
    top = M @ Vector((0, 0, drop))
    for i in range(5):
        a = TAU * (i + .5) / 5
        chain(metal, M @ Vector((R * math.cos(a), R * math.sin(a), .19)), top, .10, .009)
    lathe(metal, [(0, -.12), (.07, -.08), (.09, 0), (.06, .06), (.02, .10), (.02, .14)], 14, M @ T(0, 0, drop))
    chain(metal, top + Vector((0, 0, .12)), top + Vector((0, 0, hang)), .15, .014)


def candelabrum(metal, wax, fl, M, h=1.55, arms=4, R=.27):
    """standing candelabrum: tripod foot, knops, candle ring"""
    lathe(metal, [(.11, .16), (.13, .19), (.07, .26), (.035, .34), (.024, .40), (.024, h * .42), (.05, h * .44), (.055, h * .46), (.024, h * .49), (.02, h * .78), (.05, h * .80), (.055, h * .83), (.022, h * .86), (.022, h)], 16, M)
    for i in range(3):
        a = TAU * i / 3
        pts = [M @ Rz(a) @ Vector((x, 0, z)) for x, z in [(.05, .22), (.13, .20), (.20, .12), (.25, .04), (.30, .012), (.34, .03)]]
        sweep(metal, pts, M.to_3x3() @ Rz(a).to_3x3() @ Vector((0, 1, 0)), [(-.018, -.016), (.018, -.016), (.018, .016), (-.018, .016)])
    if arms:
        lathe(metal, [(R - .012, h - .10), (R + .012, h - .10), (R + .018, h - .07), (R + .012, h - .04), (R - .012, h - .04), (R - .012, h - .10)], 36, M)
        for i in range(arms):
            a = TAU * i / arms + .4
            pts = [M @ Rz(a) @ Vector((x, 0, z)) for x, z in [(.02, h - .36), (.10, h - .33), (.19, h - .22), (R, h - .09)]]
            sweep(metal, pts, M.to_3x3() @ Rz(a).to_3x3() @ Vector((0, 1, 0)), [(-.01, -.012), (.01, -.012), (.01, .012), (-.01, .012)])
            m2 = M @ Rz(a) @ T(R, 0, h - .05)
            lathe(metal, [(.015, 0), (.05, .035), (.055, .05), (.02, .05)], 10, m2)
            candle(wax, fl, m2 @ T(0, 0, .05), .20 + .03 * (i % 2), .024)
    lathe(metal, [(.015, h), (.06, h + .035), (.065, h + .05), (.02, h + .05)], 12, M)
    candle(wax, fl, M @ T(0, 0, h + .05), .30, .028)


def pew(mb, M, L=4.0):
    """bench seen in the mood image: shaped ends, panelled back, kneeler"""
    th = .075
    prof = [(0, 0), (.0, .10), (.035, .14), (.035, .44), (.0, .50), (.02, .62), (.10, .74), (.27, .80), (.345, .86), (.36, 1.02), (.33, 1.10), (.36, 1.16), (.42, 1.185), (.48, 1.16), (.50, 1.10), (.485, 1.02), (.50, .80), (.53, .40), (.53, .12), (.56, .08), (.56, 0)]
    for sx in (-1, 1):
        vs = [M @ Vector((sx * L / 2 + k * th / 2, y, z)) for k in (-1, 1) for y, z in prof]
        n = len(prof)
        fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mb.add(vs, fs)
    cbox(mb, (0, .235, .445), (L, .43, .045), .012, M)
    cbox(mb, (0, .435, .78), (L, .035, .60), .008, M)
    cbox(mb, (0, .435, 1.09), (L, .075, .06), .018, M)
    cbox(mb, (0, .455, .50), (L, .06, .07), .01, M)
    np_ = max(3, round(L / .62))
    for i in range(np_ + 1):
        x = -L / 2 + L * i / np_
        cbox(mb, (x * .985, .46, .79), (.07, .045, .56), .008, M)
    cbox(mb, (0, .10, .14), (L, .10, .05), .01, M)
    cbox(mb, (0, .49, .14), (L, .04, .09), .01, M)
    for x in (-L / 6, L / 6):
        cbox(mb, (x, .27, .22), (.06, .40, .42), .01, M)


def banner(cloth, metal, M, w=1.0, h=4.6, seed=0, emblem=True):
    """long hanging banner with pointed foot and folds; local X = width, -Y = front"""
    rnd = random.Random(seed); ph = rnd.random() * 6; nx, nz = 28, 60
    vs = []
    for j in range(nz + 1):
        t = j / nz
        for i in range(nx + 1):
            u = -1 + 2 * i / nx
            z = -t * h
            foot = h - w * .75 * (1 - abs(u)) ** .9 if t > .85 else None
            zz = -(h - w * .75 + w * .75 * (1 - abs(u))) * t
            y = -.05 * math.sin(u * 3.4 + ph) * (.4 + t) - .022 * math.sin(u * 11 + ph * 2 + t * 2.0) * (.3 + t) - .05 * t * math.sin(t * 3 + ph)
            vs.append(M @ Vector((u * w / 2 * (1 - .05 * t * math.sin(t * 2.4)), y, zz)))
    fs = []; nn = nx + 1
    for j in range(nz):
        for i in range(nx):
            k = j * nn + i
            fs.append((k, k + 1, k + nn + 1, k + nn))
    cloth.add(vs, fs)
    # raised trim along both edges and the pointed foot
    edge = [j * nn for j in range(nz + 1)] + [nz * nn + i for i in range(1, nx + 1)] + [j * nn + nx for j in range(nz - 1, -1, -1)]
    P = [Vector(vs[k]) for k in edge]
    off = M.to_3x3() @ Vector((0, -.012, 0))
    c = M @ Vector((0, 0, -h * .5))
    inner = []
    for p in P:
        d = (c - p); d = (M.to_3x3().inverted() @ d); d.y = 0
        s_ = Vector((math.copysign(min(abs(d.x), .07), d.x) if abs(d.x) > .02 else 0, 0, .0))
        inner.append(p + M.to_3x3() @ (s_ + Vector((0, 0, .06 if (M.inverted() @ p).z < -(h - w * .8) else 0))))
    n = len(P)
    tv = [p + off for p in P] + [p + off for p in inner]
    cloth.add(tv, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
    if metal is not None:
        cyl(metal, M @ Vector((-w * .60, .02, .03)), M @ Vector((w * .60, .02, .03)), .028, 10)
        for sx in (-1, 1):
            ball(metal, (sx * w * .62, .02, .03), .05, 10, 8, M=M)


def rock(mb, M, r=.4, seed=0, sub=2, flat=.75, rough=.28, cuts=7):
    """broken stone block: icosphere cut by random planes -> crisp faceted rubble"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0, matrix=S(rnd.uniform(.7, 1.25), rnd.uniform(.6, 1.1), rnd.uniform(.45, .8) * flat / .75))
    for k in range(cuts):
        n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, .8))).normalized()
        d = rnd.uniform(.58, .86)
        res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * d, plane_no=n, clear_outer=True)
        ed = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if ed:
            bmesh.ops.contextual_create(bm, geom=ed)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=sub, use_grid_fill=True)
    for v in bm.verts:
        p = v.co
        k = math.sin(p.x * 5.1 + seed) * math.sin(p.y * 6.3 + seed * 1.7) * math.sin(p.z * 5.7 + seed * .6)
        k2 = math.sin(p.x * 13 + seed * 2.1) * math.sin(p.y * 15.7 + 1.1 * seed) * math.sin(p.z * 14.1 + seed)
        v.co = p * (1 + rough * .16 * k + rough * .07 * k2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    MM = M @ S(r, r, r)
    mb.add([MM @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def fallen_drum(mb, M, L=2.6, r=.62, rs=.17, shafts=8, seed=1):
    """toppled piece of a clustered pier lying along local X, broken end faces"""
    rnd = random.Random(seed); segs = 72; nl = 14
    def rad(a):
        best = r
        for i in range(shafts):
            c = TAU * i / shafts; rr = rs * (1.15 if i % 2 == 0 else .82); d = r + rr * .42
            x = math.cos(a - c); h_ = d * math.sin(a - c)
            if x > 0 and abs(h_) < rr:
                best = max(best, d * x + math.sqrt(rr * rr - h_ * h_))
        return best
    vs = []
    R = [rad(TAU * i / segs) for i in range(segs)]
    jag = [[.16 * math.sin(i * .41 + seed) + .11 * math.sin(i * 1.13 + seed * 2) + rnd.uniform(-.05, .05) for i in range(segs)] for _ in range(2)]
    for k in range(nl + 1):
        t = k / nl
        for i in range(segs):
            a = TAU * i / segs
            x = -L / 2 + L * t
            if k == 0: x += jag[0][i]
            if k == nl: x += jag[1][i]
            vs.append(M @ Vector((x, R[i] * math.cos(a), R[i] * math.sin(a))))
    fs = []
    for k in range(nl):
        for i in range(segs):
            j = (i + 1) % segs
            fs.append((k * segs + i, k * segs + j, (k + 1) * segs + j, (k + 1) * segs + i))
    for e, k in ((0, 0), (1, nl)):
        prev = [k * segs + i for i in range(segs)]
        sg = -1 if e == 0 else 1
        for q, fr in enumerate((.72, .42, .14)):
            cur = []
            for i in range(segs):
                a = TAU * i / segs
                x = sg * L / 2 + jag[e][i] * fr + rnd.uniform(-.06, .06) + sg * .08 * math.sin(a * 2 + seed)
                vs.append(M @ Vector((x, R[i] * fr * math.cos(a), R[i] * fr * math.sin(a))))
                cur.append(len(vs) - 1)
            for i in range(segs):
                j = (i + 1) % segs
                fs.append((prev[i], prev[j], cur[j], cur[i]))
            prev = cur
        fs.append(tuple(prev))
    mb.add(vs, fs)


def flagstones(mb, x0, x1, y0, y1, z=0.0, sx=1.05, sy=.8, gap=.014, seed=0, jit=.006, th=.10, skip=None, tilt=None):
    """irregular coursed paving; tilt(x,y)->(amount) lifts/tilts broken slabs"""
    rnd = random.Random(seed); y = y0
    while y < y1 - .05:
        h = min(sy * rnd.uniform(.8, 1.25), y1 - y)
        if y1 - (y + h) < .25: h = y1 - y
        x = x0 - rnd.random() * sx * .6
        while x < x1 - .02:
            w = sx * rnd.uniform(.7, 1.35)
            a, b = max(x, x0), min(x + w, x1)
            x += w
            if b - a < .08: continue
            c = ((a + b) / 2, y + h / 2)
            if skip and skip(*c): continue
            k = tilt(*c) if tilt else 0
            dz = rnd.uniform(-jit, jit) + (rnd.uniform(-.03, .035) * k if k else 0)
            M = T(c[0], c[1], z - th / 2 + dz)
            if k:
                M = M @ Rz(rnd.gauss(0, .035 * k)) @ Rx(rnd.gauss(0, .03 * k)) @ Ry(rnd.gauss(0, .03 * k))
            else:
                M = M @ Rx(rnd.gauss(0, .0016)) @ Ry(rnd.gauss(0, .0016))
            cbox(mb, (0, 0, 0), (b - a - gap, h - gap, th), .012, M)
        y += h


# ------------------------------------------------------------------ people (silhouettes of the APPROVED character sheets)
def _robe(mb, M, rings, segs=40, folds=11, amp=.05, ph=0.0, sway=0.0):
    """rings: (z, rx, ry, foldscale, xoff, yoff)"""
    vs = []; n = len(rings)
    for (z, rx, ry, fs_, xo, yo) in rings:
        for i in range(segs):
            a = TAU * i / segs
            k = 1 + amp * fs_ * (math.sin(folds * a + ph) * .7 + .3 * math.sin((folds * 2 - 3) * a + ph * 1.7))
            vs.append(M @ Vector((xo + rx * k * math.cos(a), yo + ry * k * math.sin(a), z)))
    f = []
    for j in range(n - 1):
        for i in range(segs):
            q = (i + 1) % segs
            f.append((j * segs + i, j * segs + q, (j + 1) * segs + q, (j + 1) * segs + i))
    f.append(tuple(range(segs - 1, -1, -1))); f.append(tuple((n - 1) * segs + i for i in range(segs)))
    mb.add(vs, f)


def _arm(mb, M, pts, r0=.055, r1=.045, flare=.0):
    P = [Vector(p) for p in pts]
    for i in range(len(P) - 1):
        a = r0 + (r1 - r0) * i / (len(P) - 1); b = r0 + (r1 - r0) * (i + 1) / (len(P) - 1)
        if i == len(P) - 2: b += flare
        cyl(mb, M @ P[i], M @ P[i + 1], a, 14, b)
        ball(mb, P[i + 1], b, 12, 8, M=M)
    ball(mb, P[0], r0, 12, 8, M=M)


def guard(mb, metal, glow, M, h=1.86, spear=False, lantern=True):
    """approved guard: wide pyramid hood with one round eye hole, crossed robe, lantern. faces -Y"""
    k = h / 1.86
    M = M @ S(k, k, k)
    _robe(mb, M, [(.05, .27, .22, 1.2, 0, 0), (.35, .25, .20, 1.1, 0, 0), (.75, .215, .175, .8, 0, 0), (1.02, .185, .145, .3, 0, 0), (1.10, .185, .145, .1, 0, 0), (1.30, .225, .155, .1, 0, 0), (1.46, .235, .145, .05, 0, 0), (1.53, .15, .12, 0, 0, 0), (1.60, .10, .10, 0, 0, 0)], folds=9, amp=.10)
    lathe(mb, [(.20, 1.03), (.207, 1.05), (.207, 1.12), (.20, 1.14)], 32, M @ S(1, .80, 1))
    for sx in (-1, 1):  # boots
        cbox(mb, (sx * .10, -.06, .05), (.11, .28, .10), .03, M)
    _arm(mb, M, [(-.23, 0, 1.42), (-.30, -.02, 1.16), (-.27, -.10, .93)], .075, .05)
    _arm(mb, M, [(.23, 0, 1.42), (.33, -.05, 1.18), (.27, -.26, 1.12)], .075, .05)
    # pyramid hood: 4-sided, soft edges, tilted forward
    H = M @ T(0, -.02, 1.50) @ Rx(D(7))
    n = 4; prof = [(.335, .0), (.345, .03), (.30, .115), (.205, .28), (.11, .44), (.035, .555), (.0, .575)]
    segs = 48; vs = []
    for i in range(segs):
        a = TAU * i / segs
        p = 5.0
        c, s_ = math.cos(a), math.sin(a)
        rr = (abs(c) ** p + abs(s_) ** p) ** (-1 / p)
        for r, z in prof:
            vs.append(H @ Rz(math.pi / 4 * 0) @ Vector((r * rr * c * .86, r * rr * s_ * .80, z - .035 * (1 - z / .575) * abs(c * s_) * 2)))
    m = len(prof); fs = []
    for i in range(segs):
        j = (i + 1) % segs
        for q in range(m - 1):
            fs.append((i * m + q, j * m + q, j * m + q + 1, i * m + q + 1))
    fs.append(tuple(i * m for i in range(segs)))
    mb.add(vs, fs)
    # round eye hole: ring + dark disc on the front face
    slope = math.atan2(.30 * .8 - .205 * .8, .165)
    E = H @ T(0, -(.253 * .8) - .004, .20) @ Rx(math.pi / 2 - slope)
    lathe(mb, [(.052, -.004), (.066, -.004), (.070, .010), (.062, .018), (.052, .014), (.052, -.004)], 28, E)
    lathe(metal, [(0, .002), (.053, .002)], 24, E)
    if lantern:
        lantern_prop(metal, glow, M @ T(.27, -.30, .52), .55)
    if spear:
        cyl(metal, M @ Vector((-.30, -.14, .0)), M @ Vector((-.30, -.14, 2.25)), .016, 8)
        lathe(metal, [(.018, 2.22), (.03, 2.26), (.045, 2.34), (.0, 2.56)], 8, M @ T(-.30, -.14, 0) @ S(1, .35, 1))


def lantern_prop(metal, glow, M, h=.55):
    """approved brass lantern: urn foot, hexagonal glass body, domed lid, handle ring"""
    k = h / .55
    M = M @ S(k, k, k)
    lathe(metal, [(0, 0), (.012, .005), (.03, .03), (.018, .05), (.05, .085), (.085, .115), (.095, .14), (.095, .155)], 18, M)
    for i in range(6):
        a = TAU * i / 6
        cyl(metal, M @ Vector((.083 * math.cos(a), .083 * math.sin(a), .15)), M @ Vector((.083 * math.cos(a), .083 * math.sin(a), .33)), .006, 6)
    lathe(metal, [(.10, .33), (.105, .345), (.09, .365), (.055, .395), (.035, .405), (.035, .42), (.02, .43), (.012, .455), (0, .46)], 18, M)
    pts = [M @ Vector((.075 * math.cos(a), 0, .46 + .075 * math.sin(a))) for a in [math.pi * i / 10 for i in range(11)]]
    sweep(metal, pts, M.to_3x3() @ Vector((0, 1, 0)), [(-.006, -.006), (.006, -.006), (.006, .006), (-.006, .006)])
    if glow is not None:
        lathe(glow, [(0, .17), (.018, .18), (.022, .22), (.012, .27), (0, .31)], 8, M)


def godchild(mb, metal, M, h=1.66, staff=True):
    """approved protagonist silhouette: long robe, open cape, shoulder-length hair, staff. faces -Y"""
    k = h / 1.66; M = M @ S(k, k, k)
    _robe(mb, M, [(.03, .225, .195, 1.2, 0, 0), (.30, .205, .175, 1.1, 0, 0), (.70, .165, .14, .8, 0, 0), (.96, .135, .11, .3, 0, 0), (1.04, .14, .112, .2, 0, 0), (1.22, .165, .115, .1, 0, 0), (1.34, .16, .10, 0, 0, 0), (1.39, .07, .065, 0, 0, 0), (1.44, .05, .05, 0, 0, 0)], folds=10, amp=.09)
    # cape: open at the front
    vs = []; nz, na = 18, 40; a0, a1 = D(-52), D(232)
    for j in range(nz + 1):
        t = j / nz; z = 1.375 - 1.02 * t
        rx = .10 + .20 * min(1, t * 3.2) + .12 * t; ry = .085 + .12 * min(1, t * 3.2) + .14 * t
        for i in range(na + 1):
            a = a0 + (a1 - a0) * i / na
            f = 1 + .07 * t * math.sin(a * 8) + .03 * t * math.sin(a * 17 + 1)
            vs.append(M @ Vector((rx * f * math.cos(a), .02 + ry * f * math.sin(a), z - .05 * t * math.sin(a * 2))))
    mb.add(vs, [(j * (na + 1) + i, j * (na + 1) + i + 1, (j + 1) * (na + 1) + i + 1, (j + 1) * (na + 1) + i) for j in range(nz) for i in range(na)])
    ball(mb, (0, -.005, 1.545), .098, 20, 14, (.86, .95, 1.14), M)  # head
    # hair mass to the shoulders
    _robe(mb, M, [(1.36, .105, .075, 1.5, 0, .045), (1.45, .112, .085, 1.2, 0, .035), (1.54, .108, .10, .8, 0, .018), (1.61, .098, .098, .5, 0, .008), (1.655, .066, .07, .2, 0, .004), (1.672, .02, .02, 0, 0, .004)], segs=32, folds=8, amp=.07, ph=.6)
    _arm(mb, M, [(-.155, -.01, 1.30), (-.21, -.05, 1.08), (-.22, -.20, 1.12)], .055, .035)
    _arm(mb, M, [(.155, -.01, 1.30), (.20, -.01, 1.06), (.19, -.05, .84)], .055, .035)
    if staff:
        cyl(metal, M @ Vector((-.24, -.235, .0)), M @ Vector((-.215, -.215, 1.62)), .014, 8)
        pts = [M @ T(-.215, -.215, 1.62) @ Vector((x, 0, z)) for x, z in [(0, 0), (-.045, .06), (-.03, .125), (0, .155), (.03, .125), (.045, .06)]]
        sweep(metal, pts, M.to_3x3() @ Vector((0, 1, 0)), [(-.01, -.01), (.01, -.01), (.01, .01), (-.01, .01)], closed=True)
    for sx in (-1, 1):
        cbox(mb, (sx * .07, -.15, .03), (.075, .17, .05), .02, M)


def priest(mb, metal, M, h=1.78):
    """approved priest: cassock, shoulder cape, book. faces -Y"""
    k = h / 1.78; M = M @ S(k, k, k)
    _robe(mb, M, [(.04, .27, .24, 1.2, 0, 0), (.4, .25, .215, 1.0, 0, 0), (.85, .205, .17, .6, 0, 0), (1.05, .18, .145, .2, 0, 0), (1.30, .215, .15, .1, 0, 0), (1.43, .20, .125, 0, 0, 0), (1.49, .07, .07, 0, 0, 0), (1.54, .058, .058, 0, 0, 0)], folds=9, amp=.08)
    _robe(mb, M, [(.10, .36, .25, 1.3, 0, .06), (.6, .33, .22, 1.0, 0, .055), (1.05, .30, .19, .5, 0, .045), (1.30, .27, .17, .2, 0, .03), (1.44, .16, .12, 0, 0, .01)], folds=12, amp=.07, ph=1.2)
    lathe(mb, [(.315, 1.10), (.325, 1.12), (.24, 1.36), (.085, 1.475), (.07, 1.52)], 40, M @ S(1, .68, 1), mod=lambda a, z: 1 + .03 * math.sin(9 * a) * (1.5 - z))
    ball(mb, (0, -.01, 1.655), .105, 20, 14, (.88, .98, 1.15), M)
    ball(mb, (0, -.055, 1.585), .07, 14, 10, (.95, .8, 1.0), M)
    _arm(mb, M, [(-.21, -.03, 1.34), (-.26, -.10, 1.10), (-.06, -.25, 1.12)], .075, .05)
    _arm(mb, M, [(.21, -.03, 1.34), (.27, -.03, 1.08), (.24, -.08, .86)], .075, .05)
    cbox(metal, (-.03, -.27, 1.18), (.20, .06, .27), .012, M @ T(0, 0, 0))


def kneeler(mb, M, h=1.6):
    """kneeling hooded pilgrim (cloak only, no face). faces -Y"""
    k = h / 1.6; M = M @ S(k, k, k)
    _robe(mb, M, [(.0, .30, .42, 1.2, 0, .06), (.10, .30, .42, 1.1, 0, .06), (.30, .27, .34, .8, 0, .03), (.52, .235, .25, .5, 0, -.07), (.70, .215, .20, .3, 0, -.20), (.80, .15, .14, .1, 0, -.30), (.86, .06, .07, 0, 0, -.35)], folds=10, amp=.07, ph=.4)
    ball(mb, (0, -.40, .80), .125, 18, 12, (.92, 1.05, 1.05), M)


def standing_pilgrim(mb, M, h=1.65, seed=0):
    k = h / 1.65; M = M @ S(k, k, k)
    _robe(mb, M, [(.02, .25, .22, 1.2, 0, 0), (.4, .235, .205, 1.0, 0, 0), (.9, .205, .165, .6, 0, 0), (1.15, .205, .15, .3, 0, 0), (1.31, .195, .13, .1, 0, 0), (1.40, .12, .11, 0, 0, -.01), (1.44, .112, .118, 0, 0, -.015), (1.54, .118, .125, 0, 0, -.01), (1.61, .085, .095, 0, 0, .0), (1.65, .02, .02, 0, 0, .02)], folds=9, amp=.07, ph=seed)


# ------------------------------------------------------------------ materials
def _nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0], out.inputs[0])
    return m, nt, bs


def mat_stone(name, col=(.60, .585, .56), rough=.88, mode='wall', course=.42, block=.95, joint=.010, jdepth=.02, fine=.22, bevel=.014, jdark=.72):
    """clay-white stone. joints are a world-space parametric pattern (course height / block length), no image textures"""
    m, nt, bs = _nodes(name); L = nt.links.new; N = nt.nodes.new
    geo = N("ShaderNodeNewGeometry")
    nrm = None
    if bevel:
        bv = N("ShaderNodeBevel"); bv.samples = 4; bv.inputs["Radius"].default_value = bevel; nrm = bv.outputs[0]
    n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1.3; n1.inputs["Detail"].default_value = 5
    L(geo.outputs["Position"], n1.inputs["Vector"])
    n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 17; n2.inputs["Detail"].default_value = 6; n2.inputs["Roughness"].default_value = .62
    L(geo.outputs["Position"], n2.inputs["Vector"])
    ramp = N("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = .3; ramp.inputs["From Max"].default_value = .7
    ramp.inputs["To Min"].default_value = .86; ramp.inputs["To Max"].default_value = 1.08
    L(n1.outputs[0], ramp.inputs["Value"])
    fac = ramp.outputs[0]; height = None
    if mode != 'none':
        vec = None
        if mode == 'uv':
            uv = N("ShaderNodeUVMap"); vec = uv.outputs[0]
        else:
            sp = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sp.inputs[0])
            cb = N("ShaderNodeCombineXYZ")
            if mode == 'wall':
                sn = N("ShaderNodeSeparateXYZ"); L(geo.outputs["True Normal"], sn.inputs[0])
                ax = N("ShaderNodeMath"); ax.operation = 'ABSOLUTE'; L(sn.outputs[0], ax.inputs[0])
                ay = N("ShaderNodeMath"); ay.operation = 'ABSOLUTE'; L(sn.outputs[1], ay.inputs[0])
                gt = N("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; L(ax.outputs[0], gt.inputs[0]); L(ay.outputs[0], gt.inputs[1])
                mx = N("ShaderNodeMix"); mx.data_type = 'FLOAT'; L(gt.outputs[0], mx.inputs[0]); L(sp.outputs[0], mx.inputs[2]); L(sp.outputs[1], mx.inputs[3])
                L(mx.outputs[0], cb.inputs[0])
            else:
                cb.inputs[0].default_value = .3
            L(sp.outputs[2], cb.inputs[1]); vec = cb.outputs[0]
        br = N("ShaderNodeTexBrick"); br.offset = .5
        br.inputs["Color1"].default_value = (.93, .93, .93, 1); br.inputs["Color2"].default_value = (1.04, 1.04, 1.04, 1); br.inputs["Mortar"].default_value = (jdark, jdark, jdark, 1)
        br.inputs["Scale"].default_value = 1; br.inputs["Mortar Size"].default_value = joint; br.inputs["Mortar Smooth"].default_value = .35
        br.inputs["Brick Width"].default_value = block if mode != 'rows' else 400; br.inputs["Row Height"].default_value = course
        L(vec, br.inputs["Vector"])
        mu = N("ShaderNodeMath"); mu.operation = 'MULTIPLY'; L(br.outputs["Color"], mu.inputs[0]); L(fac, mu.inputs[1]); fac = mu.outputs[0]
        inv = N("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L(br.outputs["Fac"], inv.inputs[1]); height = inv.outputs[0]
    cm = N("ShaderNodeVectorMath"); cm.operation = 'SCALE'; cm.inputs[0].default_value = col; L(fac, cm.inputs["Scale"])
    L(cm.outputs[0], bs.inputs["Base Color"])
    b1 = N("ShaderNodeBump"); b1.inputs["Strength"].default_value = fine; b1.inputs["Distance"].default_value = .02
    L(n2.outputs[0], b1.inputs["Height"])
    if nrm: L(nrm, b1.inputs["Normal"])
    last = b1.outputs[0]
    if height is not None:
        b2 = N("ShaderNodeBump"); b2.inputs["Strength"].default_value = .9; b2.inputs["Distance"].default_value = jdepth
        L(height, b2.inputs["Height"]); L(last, b2.inputs["Normal"]); last = b2.outputs[0]
    L(last, bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = rough
    return m


def mat_plain(name, col, rough=.7, metallic=0.0, bevel=.006, fine=.0, scale=30, sheen=0.0):
    m, nt, bs = _nodes(name); L = nt.links.new; N = nt.nodes.new
    bs.inputs["Base Color"].default_value = (*col, 1); bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metallic
    if sheen and "Sheen Weight" in bs.inputs:
        bs.inputs["Sheen Weight"].default_value = sheen
    last = None
    if bevel:
        bv = N("ShaderNodeBevel"); bv.samples = 4; bv.inputs["Radius"].default_value = bevel; last = bv.outputs[0]
    if fine:
        geo = N("ShaderNodeNewGeometry"); n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = scale; n2.inputs["Detail"].default_value = 5
        L(geo.outputs["Position"], n2.inputs["Vector"])
        b1 = N("ShaderNodeBump"); b1.inputs["Strength"].default_value = fine; b1.inputs["Distance"].default_value = .01
        L(n2.outputs[0], b1.inputs["Height"])
        if last: L(last, b1.inputs["Normal"])
        last = b1.outputs[0]
    if last: L(last, bs.inputs["Normal"])
    return m


def mat_emit(name, col, power):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = power
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def fog_box(c, s, density=.012, aniso=.4, col=(1, 1, 1)):
    mb = MB(); box(mb, c, s)
    m = bpy.data.materials.new("Fog"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (*col, 1); vs.inputs["Density"].default_value = density; vs.inputs["Anisotropy"].default_value = aniso
    nt.links.new(vs.outputs[0], out.inputs["Volume"])
    return put("Fog", mb.mesh("Fog", m))


# ------------------------------------------------------------------ lights / camera / render
def world(sc, col, power):
    w = sc.world; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes.get("Background")
    if bg is None:
        bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = power


def sun(direction, col, power, angle=.6):
    l = bpy.data.lights.new("Sun", 'SUN'); l.color = col; l.energy = power; l.angle = math.radians(angle)
    o = bpy.data.objects.new("Sun", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o


def area(loc, target, size, col, power, shape='RECTANGLE', cam=False, spread=180):
    l = bpy.data.lights.new("Area", 'AREA'); l.color = col; l.energy = power; l.shape = shape
    l.size = size[0]; l.size_y = size[1]; l.spread = math.radians(spread)
    o = bpy.data.objects.new("Area", l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam
    return o


def point(loc, col, power, r=.05):
    l = bpy.data.lights.new("Pt", 'POINT'); l.color = col; l.energy = power; l.shadow_soft_size = r
    o = bpy.data.objects.new("Pt", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o


def camera(loc, target, lens=24, shift=(0, 0), dof=None, fstop=4, roll=0):
    cd = bpy.data.cameras.new("Cam"); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 2000
    cd.shift_x, cd.shift_y = shift
    o = bpy.data.objects.new("Cam", cd); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if dof:
        cd.dof.use_dof = True; cd.dof.focus_distance = dof; cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o


def setup_cycles(sc, w=1920, h=1080, samples=256, exposure=0.0, look='AgX - Medium High Contrast', bounces=6, clamp=6.0, noise=.02, vol=2):
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    dev = 'CPU'
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices()
            hit = [d for d in pr.devices if d.type == t]
            if hit:
                for d in pr.devices: d.use = (d.type == t)
                dev = 'GPU'; break
        except Exception as e:
            print("device", t, e)
    sc.cycles.device = dev; print("CYCLES DEVICE", dev, pr.compute_device_type)
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = noise
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_use_gpu = True
    except Exception as e: print(e)
    sc.cycles.max_bounces = bounces; sc.cycles.diffuse_bounces = min(5, bounces); sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4; sc.cycles.volume_bounces = vol; sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_indirect = clamp; sc.cycles.use_light_tree = True
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = look
    except Exception as e: print("look", e, [i for i in ()])
    sc.view_settings.exposure = exposure
    try: sc.render.use_persistent_data = False
    except Exception: pass


def render(path):
    import time
    t = time.time()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path, "%.1fs" % (time.time() - t))


def stats():
    tri = 0; uniq = {}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            me = o.data
            if me.name not in uniq: uniq[me.name] = sum(len(p.vertices) - 2 for p in me.polygons)
            tri += uniq[me.name]
    print("TRIS on screen %.2fM, unique %.2fM, objects %d" % (tri / 1e6, sum(uniq.values()) / 1e6, len(bpy.data.objects)))
    return tri
