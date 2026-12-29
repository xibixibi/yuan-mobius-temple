"""R01 • 礼仪寝床，四柱自承。供环境合并器导入后调用 build()。

坐标相对原床阶顶心，成品顶点烘在 Blender 世界坐标。没有场景级操作。
所有尺寸以米计。木架、五金、冠架在壳组，布件和软装在翻面组。
"""
from bisect import bisect_right
from math import cos, exp, pi, sin, tau
import re
import bpy
import bmesh
import numpy as np
from mathutils import Vector

V = Vector
ORIGIN = V((0, -4.15, 13.31))
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
SIGNS = (-1, 1)
PX, PY = 1.066, 1.387
# 四柱总高收在帐钩以上，冠座另收坡高。床身、帐钩与触地边不随之升降。
POST_DROP, ROOF_DROP = .135, .397
# Blender 检视色（线性），最终以统一材质映射为准
COLORS = {
    'Oak': (.150, .057, .022), 'Walnut': (.074, .024, .012),
    'Ebony': (.026, .011, .010), 'Bronze': (.218, .099, .030),
    'Gilt': (.53, .288, .086), 'BrightGold': (.78, .50, .19),
    'Silver': (.67, .642, .58), 'Wine': (.164, .007, .021),
    'Scarlet': (.313, .016, .034), 'Pearl': (.88, .788, .63),
    'Linen': (.625, .496, .333), 'Cord': (.425, .233, .069)
}


def samples(n):
    return [k / n for k in range(n + 1)]


def sat(x):
    return min(max(x, 0.), 1.)


def ease(x):
    x = sat(x)
    return x*x*(3-2*x)


def g(x):
    return exp(-x*x)


def cubic(a, b, c, d, n):
    a, b, c, d = [V(p) for p in (a, b, c, d)]
    return [a*(1-t)**3 + b*(3*t*(1-t)**2) + c*(3*t*t*(1-t)) + d*t**3
            for t in samples(n)]


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*COLORS[name], 1)
        if name in ('Bronze', 'Gilt', 'BrightGold', 'Silver'):
            m.metallic = .76
            m.roughness = .34 if name != 'BrightGold' else .26
        else:
            m.roughness = .74 if name in ('Wine', 'Linen', 'Cord') else .46
    return m


class Assembly:
    """按构件组合，截面与厚布用相同的闭合环工具。"""
    def __init__(self, key):
        self.key = 'R01_' + key
        self.p, self.f, self.slots, self.ids = [], [], {}, []

    def add(self, pts):
        i = len(self.p)
        self.p.extend([V(q) + ORIGIN for q in pts])
        return list(range(i, len(self.p)))

    def face(self, m, indices):
        self.f.append(indices)
        self.ids.append(self.slots.setdefault(m, len(self.slots)))

    def join(self, m, a, b, loop=True):
        for i in range(0 if loop else 1, len(a)):
            self.face(m, (a[i-1], a[i], b[i], b[i-1]))

    def loft(self, m, rings, closed=False):
        lines = [self.add(r) for r in rings]
        if closed:
            lines.append(lines[0])
        else:
            self.face(m, lines[0][::-1])
            self.face(m, lines[-1])
        for p, q in zip(lines, lines[1:]):
            self.join(m, p, q)

    def tube(self, m, pts, r, n=7, loop=False, up=None):
        """转角处传递法平面。闭合花饰给定参考轴，避免接头扭转。"""
        p = list(map(V, pts))
        rings = []
        u = None
        for i, center in enumerate(p):
            a = p[i-1] if i or loop else center
            b = p[(i+1) % len(p)] if loop or i+1 < len(p) else center
            t = ((center-a).normalized() + (b-center).normalized()).normalized()
            if up is not None:
                u = V(up)
            elif u is None:
                u = Z if abs(t.z) < .88 else X
            v = t.cross(u).normalized()
            u = v.cross(t)
            radius = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([center + radius*(u*cos(tau*j/n)+v*sin(tau*j/n))
                          for j in range(n)])
        self.loft(m, rings, loop)

    def turn(self, m, x, y, prof, n=20, flute=None):
        rings = []
        for z, rad in prof:
            ring = []
            for j in range(n):
                a = tau*j/n
                rr = rad if flute is None else rad + flute(a, z)
                ring.append((x + rr*cos(a), y + rr*sin(a), z))
            rings.append(ring)
        self.loft(m, rings)

    def bead(self, m, pos, w, depth=None, h=None, n=10, l=6):
        x, y, z = pos
        depth = depth or w
        h = h or w
        self.loft(m, [[(x+w*cos(t)*cos(j*tau/n), y+depth*cos(t)*sin(j*tau/n),
                        z+h*sin(t)) for j in range(n)]
                      for t in [(k/l-.5)*2.78 for k in range(l+1)]])

    def box(self, m, pos, size, b=.006, rad=None):
        x, y, z = pos
        w, d, h = [q*.5 for q in size]
        r = min(rad or b*1.53, .94*w, .94*d)
        b = min(b, r*.84, .94*h)
        rows = []
        for z1, inset in ((-h, b), (b-h, 0), (h-b, 0), (h, b)):
            row = []
            for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
                for a in (j*pi/2, (j+1)*pi/2):
                    row.append((x+sx*(w-r)+(r-inset)*cos(a),
                                y+sy*(d-r)+(r-inset)*sin(a), z+z1))
            rows.append(row)
        self.loft(m, rows)

    def cloth(self, m, fn, us, vs, offset, pattern=None, bound=None, flat_base=None):
        """fn 为外皮，内衬向结构内退。四周包合，织带直接编入面网。"""
        rows = [[V(fn(u, v)) for u in us] for v in vs]
        outer = [self.add(row) for row in rows]
        # 陷入垫胎的床单底面是平的，只需周圈和扇心。
        if flat_base is None:
            inner = [self.add([p - offset for p in row]) for row in rows]
        for j in range(1, len(vs)):
            for i in range(1, len(us)):
                a, b = outer[j-1], outer[j]
                color = pattern(i-1, j-1) if pattern else m
                # 两层强制走同一对角线，深折处避免内衬反穿。
                self.face(color, (a[i-1], a[i], b[i]))
                self.face(color, (a[i-1], b[i], b[i-1]))
                if flat_base is None:
                    c, d = inner[j-1], inner[j]
                    self.face(m, (c[i-1], d[i], c[i]))
                    self.face(m, (c[i-1], d[i-1], d[i]))
        if flat_base is not None:
            rim = (outer[0][:-1]+[r[-1] for r in outer[:-1]]+
                   outer[-1][:0:-1]+[r[0] for r in outer[:0:-1]])
            base = [self.p[i]-ORIGIN for i in rim]
            for p in base:
                p.z = flat_base
            loop = self.add(base)
            self.join(m, rim, loop)
            center = self.add([sum(base, V())/len(base)])[0]
            for i in range(len(loop)):
                self.face(m, (loop[i], loop[i-1], center))
            return rows
        for e in (0, -1):
            self.join(bound or m, outer[e], inner[e], False)
            self.join(bound or m, [r[e] for r in outer], [r[e] for r in inner], False)
        return rows

    def finish(self):
        key = self.key
        assert len(key.encode('ascii')) <= 55 and re.fullmatch(r'R01_[SC]_[A-Za-z0-9_]+', key)
        assert 1 <= len(self.slots) <= 8 and self.slots.keys() <= COLORS.keys()
        mesh = bpy.data.meshes.new(key)
        mesh.from_pydata(self.p, [], self.f)
        for slot in self.slots:
            mesh.materials.append(mat(slot))
        mesh.polygons.foreach_set('material_index', np.asarray(self.ids, dtype=np.int32))
        assert not mesh.validate(verbose=True), key
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        for e in bm.edges:
            assert e.is_manifold and e.is_contiguous, (key, e.index)
            e.smooth = e.calc_face_angle() < 1.16
        for f in bm.faces:
            f.smooth = True
            assert f.normal.length_squared > .99, (key, f.index)
            # 宽平面和端面保持平整
            if len(f.verts) > 4:
                f.smooth = False
                for e in f.edges:
                    e.smooth = False
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.calc_loop_triangles()
        verts = np.empty(3*len(mesh.vertices), dtype=np.float32)
        mesh.vertices.foreach_get('co', verts)
        verts = verts.reshape(-1, 3)
        assert np.isfinite(verts).all()
        assert np.all(verts.min(0) >= (-1.56, -6.16, 13.3099)), key
        assert np.all(verts.max(0) <= (1.56, -2.35, 18.26)), key
        tris = np.empty(3*len(mesh.loop_triangles), dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices', tris)
        a, b, c = verts[tris.reshape(-1, 3)].transpose(1, 0, 2)
        areas = np.linalg.norm(np.cross(b-a, c-a), axis=1)*.5
        assert areas.min() > 1e-10, (key, areas.min(), a[areas.argmin()])
        # UV0 为米制正交投影，供统一纹理或单件源文件查看。
        poly = np.empty(len(mesh.polygons)*3, np.float32)
        mesh.polygons.foreach_get('normal', poly)
        normal = poly.reshape(-1, 3)
        axes = abs(normal).argmax(1)
        counts = np.empty(len(axes), np.int32)
        mesh.polygons.foreach_get('loop_total', counts)
        axes = np.repeat(axes, counts)
        vi = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get('vertex_index', vi)
        local = verts[vi] - np.asarray(ORIGIN)
        u = np.where(axes == 0, local[:, 1], local[:, 0])
        v = np.where(axes == 2, local[:, 1], local[:, 2])
        uv = mesh.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', np.column_stack((u, v)).astype(np.float32).ravel())
        obj = bpy.data.objects.new(key, mesh)
        bpy.context.scene.collection.objects.link(obj)
        assert obj.name == key and obj.matrix_world.determinant() > 0, obj.name
        return obj


def ring(mb, m, c, r, wire, plane=(X, Z), n=40, cross=7):
    a, b = plane
    mb.tube(m, [V(c)+r*(a*cos(tau*i/n)+b*sin(tau*i/n)) for i in range(n)],
            wire, cross, True, a.cross(b))


def petal(mb, m, base, tip, side, normal, width, height, curl=0, seg=6):
    """中脊和两道斜刀切面，尖梢向外卷。"""
    rings = []
    base, tip = V(base), V(tip)
    for t in samples(seg):
        s = .045+.955*sin(pi*t)**.78*(.75+.52*t)
        w, h = width*s, height*s
        c = base.lerp(tip, t) + normal*(curl*t**3)
        rings.append([c-side*w, c-side*.38*w+normal*.38*h, c+normal*h,
                      c+side*.38*w+normal*.38*h, c+side*w, c-normal*.27*h])
    mb.loft(m, rings)


def postwork():
    a = Assembly('S_TurnedBedposts')
    b = Assembly('S_FineAcanthusAndCollars')
    # 同一根料从方榫座抽成八棱柱。小面切入窄线脚，抓握处向柱心收浅。
    def timber(material, profile, assembly=a):
        sections = []
        for z, radius, chamfer, channel in profile:
            r = radius
            flat = r*(1-chamfer)
            section = []
            for normal in (X,Y,-X,-Y):
                tangent = Z.cross(normal)
                for fraction,depth in ((-1.,0.),(-.71,0.),(-.56,.62),(-.47,1.),
                                       (.47,1.),(.56,.62),(.71,0.),(1.,0.)):
                    section.append(V((x,y,z))+normal*(r-channel*depth)+tangent*(flat*fraction))
            sections.append(section)
        assembly.loft(material,sections)

    for sx in SIGNS:
        for sy in SIGNS:
            x,y = sx*PX,sy*PY
            # 青铜包足的承压面落在旧床台。方榫向上穿入柱身，横档在两侧咬合。
            timber('Bronze', [(0,.098,.26,0),(.008,.105,.23,0),(.036,.105,.23,0),
                              (.044,.101,.23,0)])
            timber('Walnut', [(.034,.096,.23,0),(.061,.096,.23,0),(.141,.083,.28,0),
                              (.18,.096,.17,0),(.205,.113,.14,0),(.233,.113,.14,0),
                              (.244,.106,.12,0),(.456,.106,.12,0),(.479,.11,.15,0),
                              (.518,.107,.22,.002),(.575,.092,.32,.004),
                              (.673,.082,.43,.006),(.854,.071,.50,.005),
                              (.950,.066,.52,.002),(1.014,.064,.52,0)])
            a.box('Ebony',(x,y,.209),(.228,.228,.025),.004,.016)
            # 横带穿过床档榫眼。承重座从柱肩斜削回方档，深色阴线收在底沿。
            timber('Ebony',[(.463,.109,.116,0),(.476,.118,.136,0),
                            (.491,.118,.145,0),(.502,.109,.16,0)])
            timber('Oak',[(.490,.114,.16,0),(.502,.123,.174,0),
                          (.525,.122,.18,.002),(.543,.114,.21,.003),
                          (.582,.109,.267,.004),(.618,.107,.305,.006),
                          (.679,.092,.424,.007),(.741,.083,.478,.004),
                          (.782,.08,.486,0)])
            # 沉入榫座的两枚铜销与横档受力线同高。

            for normal in (sx*X,sy*Y):
                for h in (.284,.391):
                    c=V((x,y,h))+normal*.105
                    a.tube('Bronze',[c-.010*normal,c+.002*normal,c+.006*normal],
                           [.017,.017,.013],8)
            # 靠近铜钩留出平肩，保持原钩座吃入木料的深度。
            timber('Walnut', [(.988,.065,.53,0),(1.024,.063,.53,0),
                              (1.113,.060,.55,0),(1.254,.060,.55,0),
                              (1.346,.063,.49,.002),(1.524,.071,.43,.006),
                              (1.783,.074,.42,.007),(2.205,.076,.41,.007),
                              (2.353,.082,.38,.007),(2.477,.088,.34,.005),
                              (2.592,.089,.32,.002),(2.641,.091,.31,0)])
            # 承楣木斗以阴角线收口，小底向上放成八棱。握持段两端留平肩。
            timber('Oak',[(2.177,.075,.43,0),(2.249,.081,.429,.002),
                          (2.316,.094,.385,.005),(2.362,.103,.347,.004),
                          (2.406,.105,.334,0),(2.437,.103,.326,0)])
            timber('Ebony',[(2.404,.102,.341,0),(2.418,.108,.335,0),
                            (2.439,.108,.339,0),(2.454,.097,.318,0)])
            # 柱头斜撑向檐下收起，内弧与楣底抹平。侧面保留帐杆行程。
            timber('Walnut', [(2.603,.088,.32,0),(2.661,.095,.3,0),
                              (2.777,.100,.28,.006),(2.875,.110,.19,.002),
                              (2.938,.111,.15,0),(3.109,.111,.15,0)])
            for normal in (-sx*X,-sy*Y):
                across=Z.cross(normal)
                rings=[]
                for run,z in ((.062,2.421),(.117,2.450),(.146,2.503),
                              (.165,2.591),(.209,2.688),(.277,2.778),
                              (.368,2.837),(.465,2.874),(.550,2.903)):
                    origin=V((x,y,0))+normal*run
                    h=2.944
                    rings.append([origin+across*d+Z*at for d,at in
                                  ((-.043,h),(-.043,z+.012),(-.032,z),(.032,z),
                                   (.043,z+.012),(.043,h))])
                a.loft('Walnut',rings)
                # 退在受力角内的暖色削边留出窄阴线。
                for sign in SIGNS:
                    edge=[r[1 if sign<0 else 4]+across*sign*.0006+Z*.006 for r in rings[1:]]
                    a.tube('Oak',edge,[.003,.005,.005,.005,.005,.005,.004,.002],5)
            a.box('Ebony',(x,y,3.114),(.240,.240,.039),.007,.016)
            a.box('Walnut',(x,y,3.150),(.226,.226,.047),.009,.016)
            # 檐头一体凿成瓣尖，替代叠层车木。铜套只包住最下缘。
            a.turn('Walnut',x,y,[(3.159,.085),(3.181,.086),(3.222,.058),
                               (3.254,.058),(3.306,.077),(3.343,.074),
                               (3.396,.052),(3.473,.009)],24,
                   lambda t,z:-.013*g((z-3.332)/.064)*(.5+.5*cos(6*t))**2)
            # 柱钩下方包箍顺着削棱转角，圆箍在八棱面上会被棱尖隔断。
            timber('Bronze',[(.993,.065,.52,0),(.997,.070,.52,0),
                             (1.015,.070,.52,0),(1.020,.064,.52,0)],b)
            b.turn('Gilt',x,y,[(3.181,.080),(3.186,.086),
                              (3.198,.086),(3.203,.081)],16)
            # 上托和下榫各留一道旧铜压条，方角沿斜削面转折。
            timber('Bronze',[(.774,.079,.48,0),(.783,.083,.48,0),
                             (.803,.083,.48,0),(.816,.077,.48,0)])
            timber('Bronze',[(2.321,.094,.366,0),(2.331,.102,.372,0),
                             (2.346,.102,.365,0),(2.354,.099,.36,0)])
            # 内凹的长槽用一条嵌木显出止口，上下两束色差随榫肩收短。
            for normal in (sy*Y,sx*X):
                for sections in ([(.536,.102,.006),(.574,.105,.019),(.624,.099,.018),
                                  (.681,.085,.011),(.742,.074,.003)],
                                 [(1.300,.054,.003),(1.350,.061,.007),(1.438,.063,.012),(1.575,.066,.010),
                                  (1.792,.068,.008),(2.085,.069,.009),(2.215,.076,.014),
                                  (2.265,.080,.011),(2.335,.087,.003)]):
                    carrier = Z.cross(normal)
                    relief=[]
                    for z,depth,w in sections:
                        c = V((x,y,z))+normal*depth
                        relief.append([c+carrier*dx+normal*dy for dx,dy in
                                       ((-w,-.009),(-w,.001),(0,.005),(w,.001),(w,-.009))])
                    a.loft('Oak',relief)
    return [a, b]


def rails():
    mb = Assembly('S_CarvedRailsAndSlats')
    trim = Assembly('S_FineRecessedApronPanels')
    # 每个外立面的局部横、外法向
    for normal, half, reach in ((-Y, PX, PY), (Y, PX, PY), (X, PY, PX), (-X, PY, PX)):
        u = Z.cross(normal)

        def plank(a, material, center, width, thick, depth, level, height, bevel=.005):
            p = center*u+(reach+depth)*normal+level*Z
            dims = (width, thick, height) if abs(u.x) > .5 else (thick, width, height)
            a.box(material, p, dims, bevel)

        w = half*2-.19
        plank(mb, 'Walnut', 0, w, .112, -.041, .330, .212, .009)
        plank(mb, 'Ebony', 0, w+.016, .13, -.033, .223, .038)
        plank(mb, 'Oak', 0, w+.014, .126, -.033, .416, .048)
        plank(mb, 'Gilt', 0, w, .013, .029, .403, .009, .002)
        plank(mb, 'Bronze', 0, w, .016, .027, .249, .012, .003)
        for j in (-1, 0, 1):
            span = w/3
            c = j*span
            plank(trim, 'Ebony', c, span-.039, .013, .016, .325, .132)
            plank(trim, 'Oak', c, span-.063, .016, .025, .325, .108)
            plank(trim, 'Walnut', c, span-.088, .012, .036, .325, .084)
            center = u*c+normal*(reach+.043)+Z*.325
            for sign in SIGNS:
                petal(trim, 'Bronze', center+u*sign*.011, center+u*sign*(span*.38-.02),
                      Z, normal, .020, .009, seg=4)
                if normal != Y:
                    for s2 in SIGNS:
                        petal(trim, 'Oak', center+u*sign*.043,
                              center+u*sign*(span*.28)+Z*(s2*.038), Z, normal,
                              .010, .008, seg=3)
            trim.bead('Gilt', center, .024, h=.03, n=8, l=4)
        # 上楣榫接柱头，止口、压条、铜嵌线
        plank(mb, 'Walnut', 0, w, .136, 0, 3.021, .191, .008)
        plank(mb, 'Oak', 0, w, .162, 0, 3.116, .051)
        plank(mb, 'Ebony', 0, w, .15, 0, 2.946, .05)
        plank(mb, 'Gilt', 0, w, .013, .079, 3.104, .012, .003)
        plank(mb, 'Bronze', 0, w, .014, -.071, 2.983, .015, .003)
    for sx in SIGNS:
        mb.box('Walnut', (sx*.974, 0, .316), (.076, 2.60, .074))
    # 承床条上口倒棱，入槽的下口只留直榫。
    for i in range(15):
        mb.loft('Oak', [[(end*.9915,(i-7)*.17+dy,z)
                         for dy,z in ((-.0685,.3435),(.0685,.3435),(.0685,.3805),
                                      (.0645,.3845),(-.0645,.3845),(-.0685,.3805))]
                        for end in SIGNS])
    mb.box('Walnut', (0, 0, .311), (.087, 2.63, .078))
    # 低床尾的拉出式登床踏板，榫入床架下缘
    for sx in SIGNS:
        mb.box('Walnut', (sx*.49, -1.657, .157), (.072, .526, .293), .009)
        for y in (-1.841, -1.484):
            mb.box('Bronze', (sx*.49, y, .019), (.084, .148, .038))
        mb.box('Walnut', (sx*.49, -1.246, .159), (.067, .371, .078))
    mb.box('Ebony', (0, -1.873, .203), (.986, .062, .152))
    mb.box('Oak', (0, -1.908, .203), (.89, .021, .104))
    mb.box('Walnut', (0, -1.921, .203), (.85, .014, .080))
    mb.box('Walnut', (0, -1.68, .285), (1.116, .522, .042), .006, .018)
    mb.box('Bronze', (0, -1.942, .288), (1.085, .008, .009), .002)
    # 整张绒面倒包到板下。压过的落脚面与原顶盒同高，外缘两道辊压线。
    def pad_ring(w, d, r, h):
        return [V((sx*(w-r)+r*cos(q), -1.68+sy*(d-r)+r*sin(q), h))
                for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
                for q in [(j+t)*pi/2 for t in samples(4)]]
    rings = [pad_ring(*row) for row in (
        (.550,.253,.015,.301), (.563,.266,.0055,.305), (.563,.266,.0055,.315),
        (.561,.264,.008,.318), (.556,.259,.012,.320), (.540,.243,.019,.321),
        (.536,.239,.018,.3185), (.530,.233,.017,.321), (.497,.202,.033,.320))]
    mb.loft('Wine', rings)
    mb.tube('Wine', pad_ring(.556,.259,.012,.320), .00155, 5, True, Z)
    for sx in SIGNS:
        trim.bead('Bronze', (sx*.064, -1.931, .22), .025, .016, .025)
    trim.tube('Gilt', cubic((-.066, -1.94, .22), (-.086, -1.986, .134),
                           (.086, -1.986, .134), (.066, -1.94, .22), 13), .009)
    return [mb, trim]



def headboard():
    a = Assembly('S_OgeeHeadboard')
    b = Assembly('S_FineOrderOfTheFlame')
    # 尖拱、反曲肩和落在后柱上的两侧榫肩
    profile = (cubic((0, 0, 2.358), (.315, 0, 1.824), (.57, 0, 2.041),
                     (.735, 0, 1.769), 15) +
               cubic((.735, 0, 1.769), (.79, 0, 1.668), (.875, 0, 1.621),
                     (1.013, 0, 1.67), 7)[1:])
    outline = [(-p.x, p.z) for p in profile[:0:-1]]+[(p.x, p.z) for p in profile]
    def layer(m, scale, y1, y2, bvl):
        def loop(s, y):
            return [(x*s, y, .5+(z-.5)*s) for x, z in
                    outline+[(1.013, .27), (-1.013, .27)]]
        a.loft(m, [loop(scale-bvl, y1), loop(scale, y1+bvl),
                   loop(scale, y2-bvl), loop(scale-bvl, y2)])
    layer('Walnut', 1, 1.307, 1.463, .013)
    layer('Oak', .954, 1.278, 1.323, .009)
    layer('Ebony', .907, 1.263, 1.286, .005)
    layer('Walnut', .888, 1.249, 1.276, .008)
    layer('Oak', .928, 1.453, 1.492, .009)
    layer('Walnut', .897, 1.488, 1.513, .006)
    for scale, y, material, radius in ((.981, 1.310, 'Oak', .024),
                                       (.930, 1.276, 'Gilt', .010),
                                       (.863, 1.248, 'Oak', .018),
                                       (.930, 1.492, 'Bronze', .010)):
        a.tube(material, [(x*scale, y, .50+(z-.50)*scale) for x, z in outline],
               radius, 8, up=Y)
    # 靠背分瓣，绒面随竖衬起伏，铜钉藏在绒槽底
    for k in range(-5, 6):
        cx = k*.145
        def cushion(u, v):
            x = cx+.144*(u-.5)
            ztop = 1.412+.6*(1-abs(x)/.84)**2.03
            w = max(0., sin(pi*u)*sin(pi*v))**.43
            return V((x, 1.244-.048*w, .566+v*(ztop-.566)))
        a.cloth('Wine', cushion, samples(6), samples(6), -Y*.013)
        if k != 5:
            for v in (.46, .73, .95):
                b.bead('Bronze', cushion(1, v)-Y*.006, .011, n=6, l=3)
        for j in range(2):
            x = cx + (j-.5)*.067
            petal(a, 'Oak', (x, 1.513, .69), (x, 1.513, 1.37+.5*(1-abs(x)/.80)**2),
                  X, Y, .030, .022, seg=3)
    for sx in SIGNS:
        for i in range(4):
            p = V((sx*(.40+.116*i), 1.246, 1.285-.039*i))
            petal(b, 'Bronze', p, p+V((sx*.095, -.032, .175)), X, -Y, .035, .027)
            petal(b, 'Gilt', p, p+V((sx*.045, -.031, .11)), X, -Y, .007, .021)
        p0 = V((sx*.292, 1.181, 1.457))
        path = cubic(p0, (sx*.435, 1.174, 1.745), (sx*.707, 1.181, 1.284),
                     (sx*.825, 1.243, 1.498), 19)
        b.tube('Gilt', path, [.015-.008*t for t in samples(19)], 7)
        for idx in (3, 7, 11, 15):
            p = path[idx]
            petal(b, 'Bronze', p, p+V((sx*.085, .003, .094)), X, -Y, .036, .021)
    # 原教徽的圆、编带和焰心，采用木胎叠金属浮雕
    center = V((0, 1.156, 1.463))
    a.bead('Ebony', center+Y*.05, .321, .073, .321, 32, 8)
    ring(b, 'Gilt', center, .296, .013, n=56, cross=8)
    ring(b, 'Bronze', center-.017*Y, .238, .015, n=48, cross=8)
    for s in SIGNS:
        path = []
        for j in range(80):
            t = j*tau/80
            path.append(center+(.267+.019*s*sin(10*t))*(X*cos(t)+Z*sin(t))
                        -Y*(.016+.007*s*cos(10*t)))
        b.tube('Gilt', path, .006, 5, True, Y)
    for i in range(16):
        t = tau*i/16
        down, side = X*cos(t)+Z*sin(t), Z*cos(t)-X*sin(t)
        petal(b, 'Bronze', center+.295*down, center+(.348 if i % 2 else .389)*down+.05*Y,
              side, -Y, .025, .018, seg=4)
    # 三瓣曲线火焰，逐截面改变厚度
    for dx, h, lean, width, y, m in ((-.089, .247, -.031, .050, 1.133, 'Gilt'),
                                     (.077, .293, .054, .057, 1.131, 'Gilt'),
                                     (0, .369, -.02, .078, 1.103, 'BrightGold')):
        rows = []
        for t in samples(15):
            x = dx*(.54+.65*sin(pi*t))+.034*sin(t*tau)*t + lean*t
            r = width*(.032+sin(pi*t)**.76*(1.42-1.16*t))
            rows.append([(x+r*cos(tau*i/9), y+.49*r*sin(tau*i/9), 1.30+t*h)
                         for i in range(9)])
        b.loft(m, rows)
    return [a, b]


def tester():
    ribs = Assembly('S_VaultedTesterAndHoop')
    roof = Assembly('C_WineSilkRoof')
    crown = Assembly('S_Coronet')
    fin = Assembly('S_FineCoronetFleurs')
    # 四角、四边中心八根实肋承托顶圈。每缝沿肋钉合，天幕不向天窗吊挂。
    for normal, span, run in ((-Y, PX, PY), (X, PY, PX), (Y, PX, PY), (-X, PY, PX)):
        side = Z.cross(normal)

        def panel(u, v):
            foot = (2*u-1)*span*side+run*normal
            inner = .364*foot.normalized()
            r = (1-v)*foot+v*inner
            pitch = 3.114+v*(1.043-ROOF_DROP)-.128*sin(pi*v)
            # 上窄下宽的绒面各向最近的木肋受力，内圈密褶在外缘展开。
            bay = 2*u if u<=.5 else 2*(1-u)
            tension = (4*bay*(1-bay))**.77
            fold = (.032*g((bay-.24-.08*v)/.126)+.022*g((bay-.66+.04*v)/.099)
                    -.009*g((bay-.455)/.16))
            return r+Z*(pitch-tension*(.074-fold)*sin(pi*v)**.76)

        roof.cloth('Wine', panel, samples(24), samples(8), Z*.013)
        for u in (0, .5):
            path = [panel(u, t) for t in samples(12)]
            ribs.tube('Walnut', [p-Z*.024 for p in path], .039, 9)
            # 铜线贴肋面旋转，坡度增加时仍保持露出量
            towards = (path[0]-Z*path[0].z).normalized()
            edging = []
            for i, p in enumerate(path):
                tangent = (path[min(i+1, len(path)-1)]-path[max(0, i-1)]).normalized()
                face = towards*tangent.z-Z*tangent.dot(towards)
                edging.append(p-Z*.024+face*.039)
            ribs.tube('Bronze', edging, .009, 6)
            # 圈下的抱箍与立筋脚
            ribs.bead('Bronze', path[-1]-.05*Z, .054, h=.071)
    ring_start = len(ribs.p)
    ribs.turn('Walnut', 0, 0, [(4.051, .319), (4.069, .376), (4.146, .402),
                               (4.18, .363)], 48)
    ribs.turn('Gilt', 0, 0, [(4.041, .264), (4.055, .312), (4.070, .317)], 40)
    ribs.turn('Bronze', 0, 0, [(3.933, .026), (3.991, .073), (4.027, .130),
                               (4.047, .178)], 24)
    # 双压边冠带、内衬红帽与镂空百合冠尖
    crown.turn('Bronze', 0, 0, [(4.10, .398), (4.121, .445), (4.155, .446),
                               (4.190, .432), (4.281, .451), (4.317, .464)], 56)
    crown.turn('Wine', 0, 0, [(4.302, .412), (4.366, .408), (4.426, .369),
                             (4.471, .293), (4.516, .154), (4.522, .060)], 40,
               lambda a, z: .012*cos(8*a)*g((z-4.43)/.095))
    for z, r, h in ((4.134, .443, .018), (4.182, .438, .009), (4.298, .46, .015)):
        ring(crown, 'Gilt', (0, 0, z), r, h, (X, Y), 52, 8)
    crown.turn('Gilt', 0, 0, [(4.49, .102), (4.54, .08), (4.566, .043),
                              (4.583, .060), (4.623, .049), (4.697, .006)], 18)
    for i in range(8):
        a = tau*i/8
        ray = V((sin(a), -cos(a), 0))
        side = Z.cross(ray)
        p = .449*ray + 4.296*Z
        fin.bead('Bronze', p-.058*Z, .046, h=.053, n=8, l=4)
        fin.bead('Wine', p+.027*ray-.057*Z, .027, h=.035, n=8, l=4)
        petal(fin, 'Gilt', p, p+.266*Z, side, ray, .056, .038, .047, 8)
        for sx in SIGNS:
            path = cubic(p+.013*Z, p+sx*.162*side+.095*Z,
                         p+sx*.156*side+.18*Z+.025*ray,
                         p+sx*.077*side+.118*Z+.021*ray, 9)
            fin.tube('Bronze', path, [.020-.009*t for t in samples(9)], 6)
        minor = V((sin(a+pi/8), -cos(a+pi/8), 0))
        fin.bead('Bronze', minor*.456+4.347*Z, .034, h=.058, n=8, l=4)
    for part, start in ((ribs,ring_start),(crown,0),(fin,0)):
        for p in part.p[start:]:
            p.z -= ROOF_DROP
    return [ribs, roof, crown, fin]


def tassel(a, pos, scale=1, small=False):
    x, y, z = pos
    if small:
        # 远处的小穗以束腰和撇开的断面显形，末端有微小高差。
        phase = x*7.7+y*17.9
        a.loft('Gilt', [[(x+scale*(r*cos(q)+.038*h*sin(phase)),
                          y+scale*(r*sin(q)-.026*h*cos(phase)),
                          z+scale*(h+.0049*sin(3*q+phase)*ease((-h-.038)/.04)))
                         for q in (tau*j/6 for j in range(6))]
                          for h,r in ((-.078,.014),(-.062,.013),(-.033,.006),
                                      (-.020,.011),(-.008,.009),(.006,.005))])
        return
    def profile(m, prof, n=10):
        a.turn(m, x, y, [(z+h*scale, r*scale) for h, r in prof], n)
    # 穗帽收住绳根。外绺自然披在芯绺外，末梢分成疏密不同的纤维。
    seed = x*4.6+7.1*y
    profile('Bronze', [(-.105, .032), (-.097, .036), (-.077, .03), (-.063, .019),
                       (-.052, .019), (-.039, .028), (-.031, .030), (-.023, .029),
                       (-.010, .020), (.007, .013)], 12)
    profile('Gilt', [(-.107, .033), (-.103, .037), (-.096, .037), (-.093, .034)], 12)
    # 扎丝压在穗帽的窄腰，两匝末端藏进帽口，保留不等距的缠绕。
    binding = []
    for t in samples(23):
        q = 4.42*pi*t+seed
        r = .022+.002*cos(2*q+.52)+.002*sin(pi*t)
        binding.append(V(pos)+scale*V((r*cos(q), r*sin(q),-.072+.020*t+.0012*sin(q))))
    a.tube('Cord', binding, scale*.0037, 5)
    for i in range(16):
        inside = i < 4
        angle = seed+i*(pi/2 if inside else pi/6)+.090*cos(3.45*i)
        axis = X*cos(angle)+Y*sin(angle)
        bend = Z.cross(axis)
        radius = (.011 if inside else .023)+.0016*sin(seed+3.67*i)
        strand = .013 if inside else .0117+.0019*cos(i*3.66+seed)
        length = .158+.016*sin(angle*2.71)+.009*cos(7.13*i+seed)+(.008 if inside else 0)
        points = []
        for t in (0, .24, .53, .81, 1):
            # 帽口以下顺重力散开，末梢靠拢或弯出，芯束比外丝紧。
            fan = (.006 if inside else .012+.007*cos(2.56*i+seed))*ease(t/.85)
            fan += .007*t*t*cos(seed+2.46*i)
            drift = .008*sin(seed)*t*t*Y+.007*cos(5*i+.6)*t**2*X
            curl = bend*(.008*sin(t*3.3+seed+i)*t)
            offset = axis*(radius+fan)+drift+curl
            points.append(V(pos)+scale*(offset-(.091+t*length)*Z))
        # 线束在帽口压紧，穗脚粗细不一，末端向内收。
        tip = .49+.19*cos(3*angle+1.47*i)
        a.tube('Cord', points, [scale*strand*k for k in (.63, 1., .98, .88, tip)], 4 if inside else 5)
        if i in (5, 8, 10, 14):
            wisp = []
            for j, q in enumerate(points):
                w = j/4
                free = .014+.010*sin(i*3.6+seed)
                wisp.append(q+scale*(axis*(.003+.009*w+free*w**3)+
                            bend*(.014*sin(seed+1.72*i)*w*w)-Z*(.028+.014*cos(angle))*w*w))
            a.tube('Gilt' if i == 10 else 'Cord', wisp,
                   [scale*k for k in (.0039, .0034, .0029, .0019, .00086)], 4)


def blackout_return(drape, lining, us, vs, outer):
    """西侧内衬的上九排沿原翻口继续放料，共用接缝与封边，随 C 组翻面。"""
    rows = [[lining(u,v) for u in us] for v in vs]
    # 由吊耳边放出折返余量，沿窄褶下坠。下摆斜收回原折口，留出床内视线。
    # 每对坐标是自由边的局部 Y 和 Z（柱身收高前）。
    edge = ((-.387,2.818),(-.374,2.695),(-.356,2.481),
            (-.335,2.227),(-.323,1.958),(-.318,1.683),
            (-.306,1.445),(-.294,1.240),(-.302,1.111))
    steps = (.082,.174,.258,.35,.443,.534,.624,.694,.752,.81,.872,.932,.972,1.)
    seam = len(us)-1
    end = len(edge)-1
    for j,(y,z) in enumerate(edge):
        base = rows[j][seam]
        drop = j/end
        for t in steps:
            # 窄口的纵脊在下方松开，末端略向床内回卷。
            center = .685+.124*drop-.021*g((drop-.54)/.19)
            fold = (.026*g((t-.374+.056*drop)/.155)
                    -.031*g((t-center)/.123)+.018*g((t-.934)/.047))
            x = base.x+(-1.181-base.x)*t+fold*(.18+.82*ease(drop/.69))*ease(t/.22)
            # 受重力向里翻的布腹包住原道具中心，自由角仍低于手持处。
            x += .0188*ease(t/.45)*ease(drop/.58)
            hem = 4*t*(1-t)
            yy = base.y+(y-base.y)*t+.010*hem*drop*drop
            # 下角随布腹沉下，回针处的两层比折口中段更挺。
            zz = base.z+(z-base.z)*t-hem*(.012+.118*drop**5)
            zz += (.41*fold-.015*g((t-.554)/.194))*drop**3
            rows[j].append(V((x,yy,zz)))

    # 两层沿整条折口直接缝合。外轮廓包含斜下摆，不能在连接处另加端盖。
    skins = []
    for offset in (0.,.005):
        ids = [drape.add([p+offset*outer for p in r]) for r in rows]
        skins.append(ids)
        for j,(a,b) in enumerate(zip(ids,ids[1:])):
            for i in range(min(len(a),len(b))-1):
                edging = (offset==0 and i==seam-1) or (j<end and i==len(a)-2)
                mat = 'Scarlet' if edging else 'Wine'
                drape.face(mat,(a[i],a[i+1],b[i+1]))
                drape.face(mat,(a[i],b[i+1],b[i]))
    def boundary(r):
        return (r[0][:-1]+[line[-1] for line in r[:end]]+r[end][:seam:-1]
                +[line[seam] for line in r[end:-1]]
                +r[-1][:0:-1]+[line[0] for line in r[:0:-1]])
    drape.join('Wine',boundary(skins[0]),boundary(skins[1]))
    # 回针沿同一折脊，内面较长，外面只露收线的短段。线脚略埋入布面。
    stitches = [line[-3] for line in rows[6:end+1]]
    hand_seam(drape, [p+.0008*outer for p in stitches], -outer, .0013, 7, .81, 'Scarlet')
    tips = [p+.005*outer for p in stitches]
    hand_seam(drape, [tips[0].lerp(tips[1],.38), *tips[1:]], outer, .0013, 5, .14, 'Scarlet')


def hangings():
    track = Assembly('S_BracketedSideRods')
    drape = Assembly('C_GatheredVelvet')
    border = Assembly('C_FineSilverCouching')
    tie = Assembly('C_KnottedTassels')
    # 安装于侧楣下沿的托架和杆件，开口环沿每幅上端的布耳均布
    for sx in SIGNS:
        outer = sx*X
        rod_x = 1.222*sx
        track.tube('Bronze', [(rod_x, -1.391, 2.876), (rod_x, 1.391, 2.876)], .017, 12)
        for y in (-1.362, 0, 1.362):
            track.box('Bronze', (1.129*sx, y, 2.987), (.048, .079, .095))
            track.tube('Gilt', cubic((1.13*sx, y, 2.981), (1.206*sx, y, 2.971),
                        (rod_x, y, 2.954), (rod_x, y, 2.865), 6), .015, 8)
            track.bead('Bronze', (rod_x, y, 2.876), .029, .021, .032)
        for sy in SIGNS:
            for k in range(6):
                y = sy*(1.309-.177*k)
                ring(track, 'Gilt', (rod_x, y, 2.876), .034, .0065, (X, Z), 10, 5)
                drape.box('Wine', (rod_x, y, 2.834), (.017, .039, .048), .004)
            seed = 1.45*sx+.85*sy
            height = 1.192+.045*sy+.023*sx
            # 四组夹褶对应上端的布耳。褶峰、回叠和外缘分开定义，
            # 上半段从吊点向铜钩收拢，下半段沿重力展开，不重复同一截面。
            pleats = ((.096,.062,.98,.027),(.306,.041,.71,-.034),
                      (.493,.077,1.13,-.011),(.694,.050,.91,.031))
            seat_y = 1.196-.01632*sin(3.60+seed)
            # v 自上而下，v=.6 对应束带。
            def curtain(u, v):
                t = min(1.,v/.60)
                below = max(0., (v-.60)/.40)
                fan = ease((v-.6)/.40)
                s = u*5
                ear = s-int(s)
                # 两道束绳的高差在钩背收窄，近身的边缘多放出一指宽。
                bind = .60+.016*(2*u-1)+.004*sin(seed+u*4)
                d = v-bind
                grip = g(d/.052)
                z = 2.82+(height-2.82)*t-(height-.073)*below
                z -= .014*(4*ear*(1-ear))*g(v/.079)
                z += (.030-.083*u+.005*sin(9*u+seed))*g((v-.6)/.099)
                z += below**3*(.029*g((u-.124)/.079)-.026*g((u-.37)/.122)
                               +.038*g((u-.558)/.057)-.017*g((u-.827)/.111)
                               +.011*sin(seed+.4)*u)
                spread = .223+(.662*(1-t**1.93) if v<.60 else (.509+.038*sx*sy)*below**.83)
                spread -= .025*grip
                edge = 1.309-.039*4*t*(1-t)-.014*t+.061*below+.011*fan*sin(seed)
                edge -= .017*sin(v*6+seed)*4*v*(1-v)
                y = sy*(edge-spread*(u+.048*4*u*(1-u)*sin(seed+2*v)*ease(v/.39)))
                fold = 0.
                for j,(root,w,amplitude,drag) in enumerate(pleats):
                    drift = drag*4*v*(1-v)+.023*sin(seed+j*1.76)*fan
                    peak = root+drift+.013*(j-1.4)*g((d+.09)/.141)
                    spread_w = w*(.94+.17*fan+.09*cos(seed+j))
                    q = (u-peak)/spread_w
                    fold += amplitude*(g(q)-.54*g((q-1.39)/.81))
                # 料在束口处被拧出次褶。外侧盘绣单独压平。
                flat = ease((u-.763)/.088)
                fold = fold*(1-flat)+flat*(.32+.09*sin(7*v+seed)-1.62*(u-.86))
                reach = 1.222+.051*below**1.7+.037*4*t*(1-t)
                amp = (.077-.027*g(d/.205)-.024*grip)*ease(v/.11)
                pinch = (.013*g((d+.047-.014*u)/.021)-.010*g((d-.062)/.034))
                pinch *= .16+.84*g((u-.657)/.294)
                # 下部翻边沿床侧轻轻外挑，避开下垂横披。对束口直接压型，
                # 使最厚的一道褶贴住上股绳，两端在钩唇内收好。
                reach += .049*ease((u-.68)/.255)*ease((below-.36)/.40)
                band = ease((.059-abs(v-.6))/.042)
                across = 1-2*u
                compressed = max(-.823,min(1.02,fold*(1. if fold>=0 else 1.66)))
                gathered = .038*(1-.40*across**2)*compressed
                y += band*(sy*(seat_y+.092*across)-y)
                depth = reach+fold*amp+pinch
                depth += band*(1.222+gathered-depth)
                return V((sx*depth,y,z))
            us = samples(35)[:-2]+[.954, .963, .985, .994, 1.]
            vs = [0, .035, .09, .15, .21, .27, .33, .39, .45, .50, .54, .563, .582,
                  .60, .618, .638, .66, .71, .77, .83, .89, .94, .963, .971, .992, 1.]
            def woven(i, j):
                if j in (22, 24) or i in (34, 36):
                    return 'Silver'
                if j == 23 or i in (33, 35):
                    return 'Scarlet'
                return 'Wine'
            rows = drape.cloth('Wine', curtain, us, vs, outer*.006, woven)
            # 盘绣经过束绳时并线，随暗褶转到绳下再放出，避免四个平截的端头。
            # 按布面三角的实际对角线落针，弯曲处不能在空中跨过去。
            def couch(u,v):
                i,j = min(32,int(u)),min(len(rows)-2,int(v))
                s,t = u-i,v-j
                p,q = rows[j][i],rows[j+1][i+1]
                if s>=t:
                    return (1-s)*p+(s-t)*rows[j][i+1]+t*q
                return (1-t)*p+(t-s)*rows[j+1][i]+s*q
            for phase in SIGNS:
                pts,radii = [],[]
                for k in range(2*len(rows)-1):
                    j = k*.5
                    pull = g((j-13.15)/1.44)
                    spread = (1-pull)*1.12*cos(pi*(j-1))
                    index = 31.43+phase*spread + (.56+.23*phase)*pull
                    buried = g((j-13.38-.22*phase)/.73)
                    offset = .0026+.0014*phase*(k%2)-.0056*buried
                    pts.append(couch(index,j)+outer*offset)
                    radii.append(.0027-.0010*pull)
                border.tube('Silver',pts,radii,5)
            for idx in (0, -1):
                border.tube('Gilt', [row[idx] for row in rows], .005, 6)
            # 内帐翻回的布边在钩处被挤紧，下部松开，露出可掀的一角。
            if sy == -1:
                def lining(u, v):
                    point = curtain(1., v)
                    slack = 1.-g((v-.6)/.093)
                    turn = .009+(.032+.014*sin(v*9+seed))*slack
                    over = .005+.083*slack*ease((v-.16)/.33)
                    return point-outer*(.003+turn*u)+Y*over*(u-.18*sin(pi*u))
                lining_us = (0., .36, .70, .92, 1.)
                if sx < 0:
                    blackout_return(drape, lining, lining_us, vs, outer)
                else:
                    lining_rows = drape.cloth('Wine', lining, lining_us, vs, -outer*.005,
                                              lambda i, j: 'Scarlet' if i == 3 else 'Wine')
                    seam = [row[-1] for row in lining_rows[8:12]]
                    hand_seam(drape, seam, Y-.37*outer, .0036, 10, .81*sx, 'Scarlet')
            # 绳扣在柱上有独立铜钩，环绳包住布束，穗头沿外侧自然下坠
            y = (curtain(0, .6).y+curtain(1, .6).y)/2
            center = V((rod_x, y, height))
            anchor = V((sx*(PX+.054), sy*(PY-.016), height+.021))
            # 一体车出的承座嵌入柱身，圆边最凸的一圈磨亮。
            prev = None
            for depth, rad, surface in ((-.024, .024, None), (.002, .033, 'Bronze'),
                                        (.007, .034, 'Gilt'), (.011, .031, 'Gilt'),
                                        (.013, .024, 'Bronze'), (.021, .019, 'Bronze'),
                                        (.023, .013, 'Bronze')):
                section = tie.add([anchor+outer*depth+rad*(cos(t)*Y+sin(t)*Z)
                                   for t in [tau*k/16 for k in range(16)]])
                if prev is None:
                    tie.face('Bronze', section[::-1])
                else:
                    tie.join(surface, prev, section)
                prev = section
            tie.face('Bronze', prev)
            seat = center+sy*.125*Y
            tie.tube('Bronze', cubic(anchor+.016*outer, anchor+.088*outer-.008*Z,
                                    seat+sy*.038*Y, seat, 7), .014, 11)
            # 开口钩的谷底接住下股绳，钩唇卷回上股内侧。
            lip = [seat-.017*sy*sin(pi*t)*Y+.037*(1-cos(pi*t))*Z for t in samples(10)]
            tie.tube('Gilt', lip, [.012-.004*sin(pi*t) for t in samples(10)], 9)

            def loop_at(t, h):
                pull = sy*sin(t)
                out = cos(t)
                sag = .018*(1-pull)*(.65+.35*out)+.004*sin(2*t+seed)*(1-pull)
                sag += (.013-.002*h/.014)*ease(out)*g((pull-.52)/.38)
                # 过钩处两股靠拢，上股向钩内收，下股落在托臂上。
                grip = max(0., pull)**4
                high = h*(1-.25*grip)+(.035-.004*grip)*pull-sag
                high += .003*sin(t+seed)*h/.014*(1-grip)
                reach = .111+.006*grip-.0035*(1+h/.014)*grip
                return center+outer*.050*out+reach*sin(t)*Y+Z*high

            for h in (-.014, .014):
                pts = [loop_at(tau*k/24, h) for k in range(24)]
                tie.tube('Gilt' if h<0 else 'Cord', pts, .0115, 8, True, Z)
            knot = loop_at(-.21*sy, 0)+.015*outer
            tie.bead('Bronze', knot, .034, h=.043, n=16, l=7)
            for j in SIGNS:
                across = j*sy*Y
                tip = knot+(.081+.010*j)*outer+across*(.062+.006*sin(seed))
                tip -= (.144+.048*j+.016*sin(seed))*Z
                # 拉力方向从结扣散开，在穗帽上沿过渡为铅垂。
                tie.tube('Cord', cubic(knot, knot+.055*outer+.055*across-.015*Z,
                                      tip+.066*Z, tip, 7),
                         [.011-.002*t for t in samples(7)], 8)
                tassel(tie, tip, .81 if j == 1 else .68)
    return [track, drape, border, tie]


def swags():
    a = Assembly('C_ScallopedPelmet')
    b = Assembly('C_FinePassementerie')
    # 檐口分幅搭接。前脸留出柱头和教徽之间的视线
    for normal, half, run in ((-Y, PX, PY), (X, PY, PX), (-X, PY, PX), (Y, PX, PY)):
        side = Z.cross(normal)
        front = normal == -Y
        across = abs(normal.y) > .5
        line = run+(.084 if across else .275)
        a.box('Wine', normal*(run+.078)+Z*3.024,
              (2*half, .023, .112) if across else (.023, 2*half, .112))
        if across:
            spans = [(-.742, .742, .431, .099), (-1.098, -.54, .496, .013),
                     (.54, 1.098, .496, .013)] if front else [(-half, half, .355, .01)]
        else:
            spans = [(-1.391, .048, .401, .02), (-.048, 1.391, .401, .02)]
        for j, (start, end, fall, extra) in enumerate(spans):
            width = end-start
            nu = (38 if not j else 19) if front else 18
            def swag(u,v):
                arch = (4*u*(1-u))**.74
                if front:
                    # 花钉离中轴 .717 米。用布面到花钉的距离控制斜褶：
                    # 离钉越远，折谷越浅、越宽。只在下口收回一层余绒。
                    if j == 0:
                        r = 2*u-1
                        fan = (1-r*r)**.82
                        slope = .052*r+.019*sin(4*u+.5)
                        drop = .073+.459*fan*(1+slope)
                        top = 3.071-.017*arch
                        # 上下两道受力线从同一对吊点开始，松侧略低。
                        peak = .269+.042*r-.063*fan
                        ridge = .047*g((v-peak)/(.070+.08*fan))
                        valley = .031*g((v-peak-.119)/(.049+.045*fan))
                        hem = .656+.125*fan+.052*r
                        return_fold = .060*g((v-hem)/.073)-.034*g((v-hem+.097)/.054)
                        draw = .029*g((v-.465-.107*r)/.069)*g((abs(r)-.77)/.25)
                        relief = (.034+.037*fan+ridge-valley+draw+return_fold)
                        relief *= (.15+.85*ease(arch/.47))*max(0,4*v*(1-v))**.53
                        edge = .023+.023*g((r-.40)/.55)-.016*g((r+.58)/.23)
                        depth = .086+(.018+.064*ease(arch/.57))*ease(v*4)+relief+v**3*edge
                    else:
                        # 外角往下折回成窄扇，不再把两翼撑成两个等高的半圆。
                        r = 1-u if j==1 else u
                        side_bias = -.014 if j==1 else .016
                        travel = ease((r-.291)/.707)
                        drop = .087+.216*ease(r/.73)+(.289+side_bias)*travel
                        drop += .086*g((r-.844)/.142)-.026*g((r-.592)/.096)
                        top = 3.060-.025*arch
                        shoulder = r-.416-.496*(1-v)**1.72
                        tail = r-.793-.114*(1-v)
                        flank = .032*g(shoulder/.126)-.027*g((shoulder-.151)/.077)
                        roll = .047*g(tail/.10)-.019*g((tail+.13)/.073)
                        layer = .025*g((v-.32-.191*arch)/.14)
                        relief = (.023+layer+flank+roll)*ease(r/.38)*max(0,4*v*(1-v))**.58
                        # 两翼从横档绕到方柱的前面，在柱角前收紧。
                        depth = .079+.048*ease((r-.454)/.258)
                        depth += relief+v*(.020+.030*travel+.025*g(tail/.13))
                    z = top-drop*v
                    return (start+width*u)*side+Z*z+normal*(run+depth)
                bias = .025 if not j else -.044
                sag = arch*(1+bias*(2*u-1))
                z = 3.072-.025*arch - (.092+fall*sag)*v
                w = v-.059*(1-arch)+.042*u
                pleats = (.054*g((w-.236)/.105)+.061*g((w-.495)/.136)
                          +.047*g((w-.746)/.081)-.026*g((w-.657)/.084))
                relief = (.023+sag*(.027+pleats))*max(0.,4*v*(1-v))**.66
                tuck = ease(arch/.74)
                flare = (line+extra-run-.078)*(.18+.82*tuck)*ease(v*5)
                rolled_edge = v*(.016 if across else .039)*(.22+.78*tuck)
                pos = (start+width*u)*side+Z*z
                return pos+normal*(run+.078+flare+relief+rolled_edge)
            levels = [0, .08, .18, .28, .38, .47, .55, .65, .76, .835, .865, .96, 1.]
            if front:
                levels = [i*.052 for i in range(18)]+[.926,.937,.965,.989,1.]
            trim = len(levels)-(5 if front else 4)
            # 中幅连衬较厚，紧折处在远景减面后仍须留出里外层间隔。
            facing = .014 if front and not j else .007
            rows = a.cloth('Wine', swag, samples(nu), levels, normal*facing,
                           lambda i, k: 'Silver' if k == trim else 'Scarlet' if k == trim+1 else 'Wine')
            # 正面去掉整圈网格及居中一排坠子。暗红翻口只留一道细滚线，
            # 两枚小坠压在两端的长褶上，中央给床背和加冕留出净空。
            b.tube('Gilt', rows[-1], .0035 if front else .006, 6)
            if front and j:
                tassel(b,rows[-1][3 if j==1 else nu-3],.87,True)
            elif not across:
                for i in (2,8,15):
                    tassel(b,rows[-1][i],.63+.32*sin(i*pi/nu),True)
        for x in ((-.717, .717) if front else (0,) if not across else ()):
            p = x*side+normal*(run+.122)+Z*3.041
            b.bead('Gilt', p, .057, .057, .059, 11, 6)
            for i in range(7):
                d = side*cos(tau*i/7)+Z*sin(tau*i/7)
                petal(b, 'Gilt', p+d*.031, p+d*.094, d.cross(normal), normal,
                      .023, .020, .018, 4)
    return [a, b]


def sheet_height(x, y):
    """枕下床单。肩部长期受压，边上收起两道随拉力散开的折痕。"""
    fall = ease((.938-abs(x))/.09)*ease((1.162-y)/.10)*ease((y+.22)/.22)
    shoulder = g((x-.505)/.24)*g((y-.52)/.3)
    pleats = (.017*g((x-.64+.38*(y-.45))/.059) -
              .007*g((x-.56+.38*(y-.45))/.08) +
              .013*g((y-.312-.54*(x-.69))/.045))*g((y-.42)/.32)
    # 枕角将底单推向两边。绕过绳头，折痕在靠近肩窝时逐渐放平。
    near = x-.781-.34*(.625-y)-.009*sin(19*y)
    far = x-.569+.71*(.681-y)+.012*sin(14*y)
    pleats += (.012*g(near/.042)-.005*g((near-.057)/.048))*g((y-.557)/.105)
    pleats += (.009*g(far/.047)-.004*g((far+.061)/.044))*g((y-.551)/.129)
    # 两只枕芯分别压低床单，中缝留松量。受压区在露绳处渐出。
    left = g(((x+.444)/.376)**2)*g(((y-.944)/.213)**2)
    right = g(((x-.469)/.371)**2)*g(((y-.917+.14*(x-.456))/.203)**2)
    return .616+fall*(.025-.018*shoulder-.010*left-.013*right+pleats+.003*sin(27*x+8*y))


def cord(t):
    """绳根仍在原处，余绳收回到前缝下，枕芯按同一条线让出结扣。"""
    x = .345+.542*t+.037*sin(pi*t)+.049*sin(2*pi*t+.51)*t-.155*ease((t-.73)/.32)
    y = 1.016-.151*t-.435*t*t+.034*sin(3*pi*t+.16)+.121*ease((t-.55)/.45)
    return V((x, y, sheet_height(x, y)+.0075))


def years():
    """枕下九节记岁绳。绳身随褥面伏下，末端从枕口滑出。"""
    c = Assembly('C_NineKnotCord')
    c.tube('Wine', [cord(t) for t in samples(36)], .0076, 7)
    # 每节为绕过绳股的双道结。末节保留褪色的系线，余穗不齐。
    for i, t in enumerate((.065, .165, .257, .349, .451, .572, .728, .838, .944)):
        p = cord(t)
        along = (cord(t+.01)-cord(t-.01)).normalized()
        across = Z.cross(along).normalized()
        path = []
        for u in samples(14):
            phase = 3.35*pi*u-.54*pi+.33*i
            radius = .0065+.0058*sin(pi*u)
            path.append(p+along*(.031*(u-.5))+
                        radius*(across*cos(phase)+Z*sin(phase))+.003*Z)
        c.tube('Scarlet' if i < 8 else 'Cord', path, .0055, 6)
    p = cord(1.)
    for i in range(8):
        x = p.x-.038+.040*sin(2.4*i+.2)
        y = p.y-.044-.034*(.5+.5*cos(1.78*i))
        q = V((x, y, sheet_height(x, y)+.002))
        points = cubic(p, p-.022*Y+.004*Z, q+.018*Y+.002*Z, q, 5)
        c.tube('Scarlet' if i%3 else 'Cord', points, [.0029-.0018*t for t in samples(5)], 5)
    return c


def hand_seam(mb, path, face, radius, count, phase, material='Pearl'):
    """滚边上的手工回针。按弧长落针，两头埋入滚边，针距和线张力略有差异。"""
    span = [(b-a).length for a, b in zip(path, path[1:])]
    i, dist = 0, .016
    for j in range(count):
        t = phase+2.39*j
        while i < len(span)-1 and dist > span[i]:
            dist -= span[i]
            i += 1
        assert dist < span[i]
        a, b = path[i:i+2]
        p = a.lerp(b, dist/span[i])
        along = (b-a).normalized()
        out = (face-along*face.dot(along)).normalized()
        skew = out.cross(along)*(.0012+.0006*sin(t))
        step = along*(.0057+.0012*cos(t*1.41))
        foot = p+out*(radius*.71)
        crown = p+out*(radius+.0012+.00048*sin(t))
        mb.tube(material, [foot-step-skew, crown, foot+step+skew], .00135, 4)
        dist += .019+.002*sin(t*1.6)+.0012*cos(t)


def bedding():
    mattress = Assembly('C_TuftedMattressAndWelt')
    pillows = Assembly('C_PipedSleepPillows')
    roll = Assembly('C_VelvetBolster')
    # 圆包角垫胎的两道滚边与腰线
    def outline(w, d, z, r):
        row = []
        for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for t in samples(6):
                a = (j+t)*pi/2
                row.append(V((sx*(w-r)+r*cos(a), -.030+sy*(d-r)+r*sin(a), z)))
        return row
    sections = [(.926, 1.221, .383, .130), (.946, 1.231, .405, .121),
                (.954, 1.237, .439, .121), (.973, 1.25, .454, .10),
                (.985, 1.257, .497, .115), (.983, 1.257, .538, .126),
                (.978, 1.251, .578, .126), (.951, 1.222, .608, .122),
                (.913, 1.189, .622, .157)]
    mattress.loft('Linen', [outline(*q) for q in sections])
    for i in (3, 6):
        mattress.tube('Pearl', outline(*sections[i]), .0075, 7, True, Z)
    # 将压皱的床单接入圆包边内缘，肩窝处直接露出床单。
    # 保留原节点，只有受力的两段加半格，缝下的枕底及记年绳共用同一高度场。
    sheet_x = [-.938+1.876*t for t in samples(27)]
    sheet_y = [-.22+1.382*t for t in samples(18)]
    for axis,spans in ((sheet_x,(19,20,24,25)),(sheet_y,(8,9,10))):
        axis.extend([.5*(axis[i]+axis[i+1]) for i in spans])
        axis.sort()
    mattress.cloth('Linen', lambda u, v: (u, v, sheet_height(u, v)),
                   sheet_x, sheet_y, None, flat_base=.578)
    # 采用实际三角面作承托，枕底贴合被压低的床单和垫胎的较高者。
    from mathutils.bvhtree import BVHTree
    support = BVHTree.FromPolygons(mattress.p, mattress.f)
    thread = [cord(t) for t in samples(40)]

    for sx in SIGNS:
        used = sx == 1
        angle = -.146 if used else .046
        ox, oy = (.456, .918) if used else (-.445, .944)

        def pillow(u, v, top):
            a, b = 2*u-1, 2*v-1
            p = max(0., (1-a*a)*(1-b*b))
            x = .421*a*(1-.039*b**4+.014*sin(5*b+sx))
            y = .242*b*(1-.098*a**4)+.011*cos(a*4+sx)
            if used:
                # 头部偏向外侧，填料向右前角挤开，颈下布口被拉向前方。
                x += .039*ease((a-.15)/.85)*g((b+.42)/.56)
                y += .012*g((a-.18)/.28)*g((b+1)/.34)-.026*g((a-.77)/.26)
                # 外前角被肩膀带向床脚。内侧包边留在原位，缝线在折口处回缩。
                tuck = g((a-.781)/.192)*g((b+.869)/.216)
                x += .011*g((a-.96)/.136)*g((b+.94)/.166)-.012*tuck
                y += .012*tuck-.008*g((a-.95)/.128)*g((b+.91)/.173)
            xx, yy = ox+x*cos(angle)-y*sin(angle), oy+x*sin(angle)+y*cos(angle)
            # 收低滚边，边角薄而略翘，芯部仍保留原有的蓬松度。
            fill = .049+.026*b+.006*a*sx+.008*(a*b)**4
            seam = (.700+.026*b+.006*a*sx+.015*(a*b)**4+
                    .006*sin(8*a+4*b+sx)+.004*sin(13*b+a*4))
            if used:
                seam -= .019+.009*g((a-.17)/.38)*g((b+.91)/.31)
                seam -= .013*g((a-.89)/.24)*g((b+.41)/.52)
                seam += .009*tuck-.006*g((a-.635)/.11)*g((b+.932)/.18)
                fill -= .018+.007*g((a-.09)/.30)*g((b+.91)/.29)
                seam += .008*g((a-.77)/.27)*sin(b*6-.83)*g((b+.42)/.75)
            outer = g((1-sx*a)/.24)
            # 受压的滚边向下收，布口起伏。
            pinch = (.006*g((b+.52)/.14)-.004*g((b+.30)/.13)+.005*g((b-.19)/.19))*outer
            seam = max(sheet_height(xx, yy)+.013, seam-.010*outer-pinch)
            fill += .009*outer+pinch
            if top:
                crease = (.018*g((a+.47-.26*(b+1))/.068)+
                          .012*g((a-.62+.16*(b+1))/.08))*g((b+1)/.58)
                crease += .012*g((b+.28+sx*(a+.6)*.28)/.13)*g((a+1)/.43)
                # 外沿挤出几条短褶，谷旁布料顶起，越靠中间越平。
                rim = sx*a
                for start, skew, width, depth in ((-.63, .55, .116, .012),
                                                  (-.31, .24, .09, .009), (.43, -.46, .14, .013)):
                    w = b-start+skew*(1-rim)
                    crease += depth*(g(w/width)-.58*g((w-width*1.23)/width))*g((1-rim)/.28)
                for root,lean,amt in ((-.69,.25,.014),(-.33,-.12,.011),(.37,.30,.015),(.73,-.35,.018)):
                    q = a-root*sx-lean*(b+1.)
                    crease += amt*(g(q/.066)-.68*g((q+.087)/.070))*g((b+.79)/.22)
                # 枕套的内折缝略陷入包边，角上的针脚把两层布向内攒。
                edge = min(.421*(1-abs(a)), .242*(1-abs(b)))
                crease += .0075*g((edge-.016)/.010)*(.73+.27*cos(6*b-4*a))
                z = seam+fill*ease(p/.58)+.152*p**.5-crease*ease(p*10)+.005
                if used:
                    # 偏向习惯起身的一侧。颊边扁、后脑深，另一端没有第二个压窝。
                    dx = a-.203-.125*b+.071*b*b
                    dy = b+.111-.119*a-.041*a*a
                    rr = (dx/(.334+.056*ease(dx/.29)))**2+(dy/.414)**2
                    dent = .106*exp(-rr*.96)*ease((3.42-rr)/1.86)
                    dent += .019*g((a-.486)/.329)*g((b+.228)/.47)
                    neck = .013*g((dx+.036)/.162)*g((b+.488)/.207)
                    # 枕芯朝左后及近身右侧挤出，前唇保持柔软而不封成环。
                    rise = (.013*g((a+.272+.14*b)/.235)*g((b-.17)/.396)
                            +.012*g((a-.476-.166*b)/.193)*g((b+.265)/.31)
                            +.014*g((a-.045)/.34)*g((b+.618)/.198))
                    z += (rise-dent-neck)*ease(p*4.2)
                    # 以米控制褶距。避开窝心，在受力环外由窄至宽分叉、渐消。
                    px, py = .421*dx, .242*dy
                    for az,peak,reach,width,depth,bow in (
                            (-.56,.182,.092,.015,.012,.14),
                            (-.91,.171,.058,.012,.009,-.21),
                            (.24,.215,.117,.014,.016,.16),
                            (.87,.156,.073,.014,.010,-.31),
                            (2.34,.227,.116,.018,.014,.22),
                            (2.62,.247,.089,.012,.009,-.16),
                            (-2.72,.229,.127,.017,.010,-.12)):
                        along = px*cos(az)+py*sin(az)
                        dist = py*cos(az)-px*sin(az)+bow*(along-peak)
                        dist += .009*g((along-peak-.041)/.072)
                        w = width*(.83+.49*ease((along-.115)/.162))
                        profile = g(dist/w)-.62*g((dist+1.47*w)/(1.18*w))
                        z -= depth*profile*g((along-peak)/reach)*ease((along-.053)/.079)*ease(p*5)
                    # 同一条挤褶的迎压面成谷，背面顶起；长短和收束位置不同。
                    for root, skew, mid, extent, width, depth in (
                            (.724,-.47,-.758,.233,.073,.016),
                            (.885,-.61,-.814,.165,.065,.011),
                            (-.306,.36,-.632,.246,.081,.012),
                            (-.412,-.39,.399,.265,.089,.009)):
                        t = b-mid
                        w = a-root-skew*t-.19*t*t
                        z -= depth*(g(w/width)-.61*g((w+.097)/width))*g(t/extent)*ease(p*6)
                    z -= .012*g((b-.445-.51*(a-.62))/.112)*g((a-.60)/.244)*ease(p*5)
            else:
                hit = support.ray_cast(ORIGIN+V((xx,yy,.87)), -Z, .5)[0]
                bottom = (hit.z-ORIGIN.z if hit else sheet_height(xx,yy))-.002
                if used and xx>.26:
                    gap2 = min((xx-q.x)**2+(yy-q.y)**2 for q in thread)
                    bottom += .019*exp(-gap2/.033**2)*ease(p*7)
                # 底布随床面起伏，靠近滚边时以四分之一椭圆收口。
                dx, dy = sat((1-abs(a))/.054), sat((1-abs(b))/.087)
                contact = (dx*(2-dx)*dy*(2-dy))**.5
                z = seam-.004+(bottom-seam+.004)*contact
            return V((xx, yy, z))

        us, vs = (samples(52), samples(34)) if used else (samples(22), samples(15))
        # 边部起弧快，挪近第一圈采样，避免轮廓削成直角。
        for axis in (us, vs):
            axis[1] *= .63
            axis[-2] = 1-axis[1]
        surfaces = []
        for top in (True, False):
            rows = [[pillow(u, v, top) for u in us] for v in vs]
            # The mattress side follows the same perimeter as the top and keeps
            # the knot clearance. Only the hidden transverse fill is coarsened.
            wide = list(range(len(us)))
            sparse = sorted({0,1,len(us)-2,len(us)-1,*range(3,len(us)-2,3)})
            ids = [wide if top or j in (0,len(vs)-1) else sparse for j in range(len(vs))]
            indices = [pillows.add([r[i] for i in mask]) for r,mask in zip(rows,ids)]
            for j,(a, b) in enumerate(zip(indices, indices[1:])):
                if len(a)==len(b):
                    pillows.join('Pearl', a, b, False)
                    continue
                for i,(lo,hi) in enumerate(zip(sparse,sparse[1:])):
                    if len(a)>len(b):
                        for t in range(lo,hi):
                            pillows.face('Pearl',(a[t],a[t+1],b[i]))
                        pillows.face('Pearl',(a[hi],b[i+1],b[i]))
                    else:
                        pillows.face('Pearl',(a[i],a[i+1],b[hi]))
                        for t in range(lo,hi):
                            pillows.face('Pearl',(a[i],b[t+1],b[t]))
            surfaces.append(indices)
            if top:
                seampts = (rows[0][:-1]+[r[-1] for r in rows[:-1]]+
                           rows[-1][:0:-1]+[r[0] for r in rows[:0:-1]])
                pillows.tube('Linen', [p-.004*Z for p in seampts], .007, 6, True, Z)
                front = rows[0][::-sx]
                side = [r[-1 if used else 0] for r in rows]
                hand_seam(pillows, [p-.004*Z for p in front], -Y+.52*Z, .007, 10, sx*.7)
                hand_seam(pillows, [p-.004*Z for p in side], sx*X+.45*Z, .007, 10, sx*2.4)
        a, b = surfaces
        for i in (0, -1):
            pillows.join('Linen', a[i], b[i], False)
            pillows.join('Linen', [r[i] for r in a], [r[i] for r in b], False)

    # 有绳结封口的筒枕，金线收束两端，中间略受压
    def roundel(x, r, ripple):
        row = []
        # Both gold threads use the same 52 angular stations as the velvet.
        # Keep the gathered seam and the off-axis end knot continuous.
        for i in range(52):
            t = i*tau/52
            fold = 8*t+.61*x+.46*sin(3*t+.2)+.33*cos(2*t-x)
            rad = r*(1+ripple*(.58*cos(fold)+.15*sin(5*t+.46)))
            # 筒枕斜滚向未睡的一半。靠外的结头下垂，压扁的底面搭住翻边。
            # Gathered ruching biased by the drawstring. Opposite petals fold
            # back along the cylinder instead of closing on a flat disk.
            # 束口只收大褶，最里一圈压平，避免厚绳内缘反折穿过端面。
            gathering=ease((abs(x)-.52)/.232)*ease((r-.011)/.058)
            valley=.6*cos(5*t+3.8*x)+.34*sin(3*t+.29)+.21*cos(7*t-1.17)
            bias=(.0104*valley+.0093*sin(t+7*x))*gathering
            rad*=1+gathering*(.122*valley+.049*sin(t-1.2))
            xx = -.358+.71*x-.201*cos(t)*rad + bias
            yy = .353+.155*x+.97*cos(t)*rad+.014*sin(5*x)
            cy = .812-.031*x*x+.014*x-.021*ease((abs(x)-.674)/.09)
            # 束口以上的布料沿两根金线收紧，越到中段越能看出倚压后的扁面。
            # 把余量放到左右肚腹，底面向两侧摊开，保持枕芯下包络连续。
            s, c = sin(t), cos(t)
            free = ease((.554-abs(x))/.233)
            dent = g((x-.112+.082*c)/.209)*free
            level = cy + rad*s*(.87 if s<0 else .96)
            if s<0:
                level += rad*.44*free*s*(1+s)
            else:
                level -= .040*dent*s*(1+.62*(1-s))
                level += .008*g((x+.264-.083*c)/.148)*s
            level -= .009*free*g((x-.074)/.31)
            yy += free*(.010*g((x+.11)/.215)-.008*g((x-.227)/.146))
            yy += c*(.016*dent+.004*free)
            # 只在束线朝枕芯的一面放短褶，绳口、结头与两匝金线共用取样。
            seam = abs(x)-.52+.018*cos(3*t+.71)+.023*sin(t-2*x)
            fold_r = (.007*g(seam/.051)-.005*g((seam+.082)/.046))
            fold_r *= ease((.58-abs(x))/.087)*ease((s+.51)/.68)
            yy += c*fold_r
            # 睡窝侧束头斜压翻口，绒套沿扎线向枕芯回卷。下缘压平，
            # 左右侧放量，结头随滚动前移，避免垂到被外。
            seat = ease((x-.048)/.472)
            band = g((x-.39-.036*c)/.18)*(1-ease((x-.50)/.136))
            level -= .026*seat+.009*band
            level -= .016*seat*ease((x-.68)/.087)
            yy += .008*c*band-.038*seat
            level += rad*.48*seat*min(0.,s)*(1+s)*(1-ease((x-.55)/.102))
            level -= .009*band*g((c+.46)/.24)*max(s,0)
            row.append((xx, yy, level+s*fold_r))
        return row
    half = [(.08, .116, .014), (.16, .117, .014), (.24, .117, .016),
            (.32, .119, .020), (.41, .123, .022), (.48, .126, .024),
            (.518, .127, .036), (.557, .127, .04),
            (.587, .12, .052), (.622, .117, .075), (.646, .089, .10),
            (.66, .062, .09), (.681, .042, .05), (.716, .057, .15), (.762, .073, .20),
            (.771, .064, .18), (.765, .052, .17), (.742, .031, .125), (.719, .012, .06)]
    roll.loft('Wine', [roundel(-x, r, f) for x, r, f in reversed(half)]+
              [roundel(0, .115, .015)]+[roundel(*p) for p in half])
    for sx in SIGNS:
        for x, r, f, thick in ((.568, .126, .042, .006), (.607, .12, .064, .0045),
                               (.684, .047, .06, .012)):
            roll.tube('Gilt' if x<.68 else 'Wine', roundel(sx*x, r, f), thick*(.87+.09*sx), 5 if x < .68 else 6, True, X)
    return [mattress, pillows, roll]


def coverlet(bolster=None):
    from mathutils.bvhtree import BVHTree
    if bolster is None:
        bolster = bedding()[2]
    contact = BVHTree.FromPolygons(bolster.p, bolster.f)
    a = Assembly('C_LinenQuilt')
    b = Assembly('C_FoldedSheetAndFootThrow')
    # 以布面弧长为自变量，横向过床沿后落成侧幅。拐角收进床柱内。
    widths = [0.955*k/21 for k in range(22)]+[1.001, 1.045, 1.086, 1.119,
                                             1.17, 1.245, 1.338, 1.405, 1.431, 1.45]
    us = [-w for w in widths[:0:-1]]+widths
    # 只在睡窝一侧添经线，横披上的绣样和两头回针仍落在旧经线上。
    us = sorted(us+[.523,.568,.614,.659,.705,.796,.932,.978,1.149,1.294])
    # 被头和侧折处单独加密。保持床尾横披的刺绣锚点不变。
    vs = samples(38)[:23]+[(23+15*t)/38 for t in samples(24)]
    vs = sorted(vs+[k/38 for k in (15.5,17.5,19.5,21.5,22.5)])
    # 褶脊和旁边的褶谷共用一条弯曲中线。每道只影响与受力点相接的一段布。
    def tuck_line(u, y, center, start, lean, bend, length, width, lift):
        dx = u-center
        d = y-start+lean*dx+bend*dx*dx
        w = width+.049*abs(dx)
        return lift*g(dx/length)*(g(d/w)-.52*g((d-1.43*w)/(.83*w)))
    def point(u, v):
        sign = -1 if u < 0 else 1
        d = abs(u)
        hang = sat((d-1.064)/.386)
        side = ease((d-.89)/.25)
        y = -1.205+1.714*v + (.046*side+.014*sin(4*u)+.009*cos(11*u))*(1-v)**7
        y += (.072*sin(3*u+.61)+.019*sin(8*u-1.6))*v**6
        y += (.028*sin(7*u+4*v)+.032*cos(4*u+v))*sin(v*pi)
        pull = ease((v-.455)/.545)
        drawn = .294*g((u-.50)/.349)+.140*ease((u-.446)/.642)
        y -= drawn*pull
        y += .019*sin(17*u+3.1*v)*ease((u+.065)/.33)*pull
        # 肩侧同一个抓点带动折口和下层一起向脚侧滑开。
        grip = g((u-.604)/.149)*g((v-.800)/.188)
        y -= .085*grip
        y += .024*g((u-.812)/.091)*g((v-.779)/.131)
        t = sat((d-.955)/.164)*pi/2
        drop = .103*(1-cos(t)) + .87*max(0., d-1.119)
        x = sign*(min(d, .955)+.143*sin(t))
        # 一侧被沿坠向翻身后的低处，另一侧在床尾横披下收住。
        # 由绷紧点向下放量，褶尖偏斜，谷底随下摆逐渐变宽。
        ripples = ((-1.036,.084,.046,.070),(-.716,-.092,.030,.115),
                   (-.425,.115,.062,.091),(-.109,-.064,.053,.078),
                   (.183,.047,.031,.109)) if sign>0 else (
                   (-1.09,-.049,.035,.109),(-.805,.087,.045,.083),
                   (-.466,-.095,.035,.122),(-.202,.097,.058,.082),
                   (.094,-.043,.030,.074),(.335,.069,.039,.107))
        ripple=0.
        for start,lean,depth,width in ripples:
            axis = y-start-lean*(hang-.32)
            w = width*(.83+.57*hang)
            ripple += depth*(g(axis/w)-.48*g((axis+1.19*w)/(.82*w)))
        clearance = .033*g(y/.38)*ease((hang-.12)/.34)
        x += sign*side*(.012+.043*hang+(.23+.89*hang)*ripple+clearance)
        # 主褶从侧缝斜向枕端，次褶压在翻边下
        z = .676-drop+.011*cos(4*x-1.6*y)+.009*sin(5*y+6*x)
        z += (.044*g((y-.17+.22*x+.109*sin(4*x))/.094)-
              .015*g((y-.072+.22*x+.109*sin(4*x))/.071))*(1-side*.8)
        z += .030*g((y+.53-.355*x-.141*cos(3*x))/.114)*g((x+.4)/.85)
        z += .019*sin(x*13.+y*4.)*g((v-.87)/.18)
        z += (.54*ripple-.011)*g((d-1.019)/.233)
        z += hang*(.032*g((y+.91)/.173)-.026*g((y+.293)/.237)+.31*ripple)
        # 从折口、腰窝和脚跟拉出交错的小褶，压在横披下的部分渐平。
        crumple = tuck_line(u,y,-.587,-.22, .276, .47,.372,.052,.021)
        crumple += tuck_line(u,y,-.79,-.341, .47,-.51,.226,.036,.015)
        crumple += tuck_line(u,y,-.361,-.096,-.42,-.81,.281,.048,.014)
        crumple += tuck_line(u,y,-.07,-.479,-.38, .31,.359,.061,.023)
        crumple += tuck_line(u,y, .272,-.636, .19,-.66,.246,.055,.018)
        crumple += tuck_line(u,y, .746,-.39, .69, .53,.222,.043,.021)
        crumple += tuck_line(u,y, .804,-.113,-.65,-.37,.184,.041,.017)
        z += crumple*(1-.84*side)*ease((.09-y)/.16)
        z -= .016*g((x-.263)/.219)*g((y+.468)/.311)
        # 一侧绷平，另一侧翻身时被拉低。肩端压起三道有高低差的斜褶。
        active = ease((u+.17)/.41)*ease((v-.272)/.33)
        roll = .35+.41*(v-.68)
        z -= .034*g((u-roll)/.218)*g((v-.645)/.212)
        z += .039*g((u-.165-.134*(v-.7))/.109)*g((v-.696)/.23)
        # 折谷的宽度随离开受力点的距离变大
        fan = (y-.059+.695*(u-.475)+.054*sin(5*u+.2))
        second = (y+.176+.447*(u-.62)+.061*sin(7*u-.174))
        third = y+.357+.266*(u-.788)+.052*sin(6.1*u+.41)
        z += active*((.054*g(fan/.085)-.015*g((fan+.097)/.060))*g((u-.562)/.35)
                   + (.051*g(second/.098)-.014*g((second+.112)/.084))*g((u-.684)/.417)
                   + .036*g(third/.089)*g((u-.84)/.365))
        z += active*(.018*g((v-.924)/.078)+.016*sin(18*u-v*9+1.)*g((v-.916)/.12))
        if u > 0:
            # 侧边余量落在床外，褶尖顺重力逐渐转向竖直。
            z -= (.061+.047*g((y+.21)/.179)-.025*g((y+.46)/.124))*hang*ease((v-.32)/.43)
            x += .020*g((y+.182-.08*hang)/.087)*side*ease((v-.56)/.32)
            # 在布面上追一条从抓点转过床沿的折脊。翻过圆角后向外鼓出，
            # 折谷渐展，垂下的布角只保留一层重心偏移。
            reach = u-.604
            turn = ease((u-.943)/.180)
            along = .79-.218*(1-exp(-3.8*max(0.,reach)))-.026*hang
            width = .044+.021*abs(reach)
            across = (v-along)/width
            raised = .073*(g(across)-.38*g((across+.98)/.74))
            raised *= ease((reach+.093)/.192)*(1-.69*hang)
            # 折口下的反褶短于主褶，向床心侧张开，脚端留出大面。
            arc = u-.573-.53*(v-.796)-.57*(v-.796)**2
            pinch = (.051*g(arc/.091)-.032*g((arc-.105)/.060))*g((v-.765)/.146)
            # 与主褶同源的第二道较软，沿床侧回转，在下摆以前放平。
            soft = .044*g((v-.764+.033*hang)/.053)*g((u-.998)/.328)
            z += (raised+soft)*(1-turn)+pinch
            z += .025*grip-.025*hang*g((v-.739)/.149)
            x += turn*(raised+soft)*(.74+.26*hang)
        # 从东侧常坐的床沿一直牵到踏凳上方。内侧受压，两道斜向挤褶
        # 夹住长洼，外侧过床沿后加深成向下展开的折谷。
        if u>0 and v<.674:
            along = ease((.674-v)/.194)
            lane = .388+.422*v+.044*sin(6*v+.25)
            edge = u-lane
            weight = g((v-.274)/.334)*along
            z -= .048*g(edge/.166)*weight
            ridge = edge-.228-.084*sin(7*v+.33)
            z += (.077*g(ridge/.099)-.015*g((ridge+.115)/.058))*weight
            z += .038*g((edge+.225-.081*sin(v*10))/.084)*weight
            # 下坠点对准常坐处的前缘，另一侧仍收住。
            bias = v-.342-.18*(u-.89)+.104*hang
            twist = .061*g(bias/.068)-.032*g((bias-.098)/.056)
            z += twist*(1-side)*ease((u-.556)/.305)*along
            z -= hang*.096*g((v-.381)/.147)*along
            x += side*twist*(.62+.27*hang)*along
            y -= .086*g((u-.621)/.237)*g((v-.191)/.182)*along
        z = max(z, .645-.12*side-.4*hang)
        # 尾端压向垫胎，转角再沿圆包边下落
        tuck = g(v/.091)*(1-ease((d-.91)/.25))
        z += tuck*(.644+.005*sin(9*u)-.037*ease((d-.83)/.21)-z)
        z += (.026*g((u-.256)/.092)+.041*g((u-.665)/.090))*g(v/.090)
        # 床脚两侧的暗档、铜线和榫头在不同高度凸出，侧幅裹过凸边后
        # 再垂下。平滑地收住内凹褶谷，避免垂布被档板或木销顶穿。
        if hang and y<-.598:
            limit = 1.147+.026*ease((.432-z)/.066)
            delta = limit-abs(x)
            x += sign*.5*(delta+(delta*delta+.009**2)**.5)*ease((.545-z)/.092)*ease((-y-.598)/.183)
        return V((x, y, z))

    # 被头仍由原网格约束。脚侧加八排经向余量，卷过垫胎，与内层
    # 一同沿圆弧转成竖直。遇方柱提前收掉余量，踏凳上方留空。
    tail_rows = 8
    def skirt(u, p, t):
        mask = 1-ease((abs(u)-.715)/.205)
        tuck = .025*g((u-.673+.049*t)/.069)+.015*g((u-.274-.041*t)/.078)
        slack = .012*g((u+.57-.053*t)/.136)
        run = -1.347-p.y-tuck-slack-.009*g((u-.491)/.27)
        depth = .061+.128*g((u-.568)/.265)+.041*g((u+.415)/.229)
        depth += .023*g((u-.288)/.094)-.025*g((u-.693)/.071)-.012*g((u+.564)/.087)
        y = p.y+mask*run*(.87*sin(t*pi/2)+.13*t)-.021*t*(1-mask)
        z = p.z+mask*(.008*sin(t*pi)-depth*(1-cos(t*pi/2)))
        return V((p.x,y,z))

    def quilt(mb, main, coords, pattern, thickness):
        # 夹层沿布面法向内退，包边同时封住下摆、床脚、折角
        outside, inside = [], []
        full = list(range(len(us)))
        # 靠垫胎一面在平坦中央省掉行内采样，保留四条外缝及下垂两侧。
        sparse = [i for i, u in enumerate(us) if abs(u)>.84 or i%5==0]
        maps = []
        for j, row in enumerate(coords):
            outside.append(mb.add(row))
            line = []
            for u, p in zip(us, row):
                t = sat((abs(u)-.955)/.164)*pi/2
                s = 1 if u > 0 else -1
                bottom = p-thickness*(cos(t)*Z+s*sin(t)*X)
                if thickness > .03 and abs(u) < .954:
                    if j<tail_rows:
                        angle = (1-ease((abs(u)-.715)/.205))*(1-j/tail_rows)*pi/2
                        bottom = p+thickness*(sin(angle)*Y-cos(angle)*Z)
                    else:
                        bottom.z = min(bottom.z, .619)
                line.append(bottom)
            indices = sparse if thickness > .03 and tail_rows < j < len(coords)-10 else full
            maps.append(indices)
            inside.append(mb.add([line[i] for i in indices]))
        for j in range(len(coords)-1):
            if maps[j] == maps[j+1]:
                mb.join(main, inside[j], inside[j+1], False)
            else:
                # 稀密两排的接缝先接公共端点，扇内再落三角。
                same = maps[j] == full
                dense, simple = (inside[j], inside[j+1]) if same else (inside[j+1], inside[j])
                for n, (first, last) in enumerate(zip(sparse, sparse[1:])):
                    for i in range(first, last):
                        mb.face(main, (dense[i], dense[i+1], simple[n]))
                    mb.face(main, (simple[n], dense[last], simple[n+1]))
            for i in range(len(us)-1):
                p, q = outside[j], outside[j+1]
                mb.face(pattern(i, j), (p[i], p[i+1], q[i+1], q[i]))
        for k in (0, -1):
            mb.join(main, outside[k], inside[k], False)
            mb.join(main, [r[k] for r in outside], [r[k] for r in inside], False)
    rows = [[point(u, v) for u in us] for v in vs]
    # 筒枕实体下包络限定翻边高度。两层布一起受压，短褶从两端束口向肩侧散开。
    for j,row in enumerate(rows):
        k = j-len(rows)+12
        for u,p in zip(us,row):
            if p.y<.019 or not -.98<u<.30:
                continue
            d = p.y-(.353+.218*(u+.358)+.014*sin(7.04*(u+.358)))
            # 三条短褶沿枕侧向肩部散开，离开束口后褶谷渐宽、渐低。
            for pos,lean,amp,width,reach in ((-.751,-.46,.015,.065,.115),
                                              (-.466,.32,.012,.071,.083),
                                              (-.106,.61,.018,.064,.131)):
                w = u-pos+lean*(d+.08)+.29*d*d
                radius = width+.084*abs(d)
                p.z += amp*(g(w/radius)-.47*g((w-.095)/radius))*g((d+.101)/reach)
            hit = contact.ray_cast(ORIGIN+V((p.x,p.y,.46)),Z,.52)[0]
            if hit is not None:
                lift = 0. if k<0 else .015 if k==0 else .005 if k==11 else .016
                contact_z = hit.z-ORIGIN.z-lift
                p.z = min(p.z+.008*g((contact_z-p.z-.008)/.017),contact_z+.003)
    # 约 45 mm 的横向网格容易把枕底取样的高差折成尖角。
    # 只在翻口附近横向松弛同一层节点，包边和表布从相同的曲面取点。
    for j,row in enumerate(rows):
        k = j-len(rows)+12
        if abs(k)>6:
            continue
        for _ in range(3):
            saved = [p.copy() for p in row]
            for i,u in enumerate(us):
                if -.955<u<.30:
                    weight = ease((u+.955)/.135)*ease((.30-u)/.14)*g(k/3.35)
                    mid = saved[i-1].lerp(saved[i+1],.5)
                    row[i] = saved[i].lerp(mid,.50*weight)
    # 束口小于一格，取一针宽度内的枕底包络，避免束结陷入两针之间。
    ceiling = {}
    for k,row in enumerate(rows[-12:]):
        if not k:
            continue
        for u,p in zip(us,row):
            if not -.955<u<.25:
                continue
            span = .016 if u<-.705 or u>.018 else .006
            for dx,dy in ((0,0),(-span,0),(span,0),(0,-.008),(0,.008)):
                hit = contact.ray_cast(ORIGIN+V((p.x+dx,p.y+dy,.46)),Z,.52)[0]
                if hit is not None:
                    limit = hit.z-ORIGIN.z+.0015+.23*abs(dy)
                    ceiling[k,u] = min(limit,ceiling.get((k,u),limit))
                    p.z = min(p.z,limit-(.005 if k==11 else .015))
    foot_rows = [[skirt(u,p,t) for u,p in zip(us,rows[0])] for t in samples(tail_rows)[:0:-1]]
    full_body = foot_rows+rows
    quilt(a, 'Linen', full_body, lambda i, j: 'Pearl' if i in (1, len(us)-3) else 'Linen', .034)
    a.tube('Pearl', full_body[0], .006, 6)
    for k in (0, -1):
        a.tube('Pearl', [r[k] for r in full_body], .006, 6)
    # 顶端翻折与床尾横披使用同一底布节点，侧面也保持接触
    for foot in (False, True):
        which = range(3, 13) if foot else range(len(vs)-12, len(vs))
        top = []
        for k, j in enumerate(which):
            line = []
            for col, (u, p) in enumerate(zip(us, rows[j])):
                s = -1 if u < 0 else 1
                t = sat((abs(u)-.955)/.164)*pi/2
                n = Z*cos(t)+X*s*sin(t)
                if foot:
                    amt = .0113+.0012*cos(13*u+j*.71)+.002*g((k-4.2)/1.8)
                else:
                    caught = g((u-.511)/.39)
                    amt = (.017+.004*cos(8*u+j*.63)+.018*g((k-9.4)/1.48)
                           +.017*caught*g((k-4+1.5*sin(u*12))/1.93))
                    # 肩侧回折的布口有余量，枕下的三道短褶压扁。
                    pinched=0.
                    for pos,tilt,reach,ht in ((-.73,-.019,7.,.009),(-.46,.014,8.,.012),(-.135,.026,6.,.010)):
                        line_u=u-pos-tilt*(k-5)
                        envelope=g((k-5.3)/(reach*.50))
                        ridge=g(line_u/.078)-.39*g((line_u+.089)/.072)
                        pinched+=envelope*ridge*ht
                    amt=max(.006,amt+pinched)
                    amt+=.010*g((u-.693+.017*k)/.081)*g((k-4.5)/2.7)
                    amt+=(.016-amt)*ease((abs(u)-1.065)/.31)
                    # 枕芯把翻边推成一条缓坡，包口前沿聚出两道渐消的小褶。
                    if -.57<u<.29:
                        s = u+.111
                        y0 = .353+.218*(u+.358)+.014*sin(7.04*(u+.358))
                        d = p.y-y0+.038*ease(((u+.358)/.71-.048)/.472)
                        amt += .031*g(s/.297)*g((d+.145)/.056)
                        amt += .024*g((s-.218-.39*(d+.16))/.061)*g((d+.150)/.104)
                        amt += .015*g((s+.143+.75*(d+.171))/.055)*g((d+.183)/.088)
                    if (k,u) in ceiling:
                        available = max(.007,ceiling[k,u]-p.z)
                        # 西段被芯承住筒枕。只在枕腹下回填被压开的余量，
                        # 到包边和两侧收口时放开，不把筒枕的整个轮廓印到被面上。
                        y0 = .353+.218*(u+.358)+.014*sin(7.04*(u+.358))
                        y0 -= .038*ease(((u+.358)/.71-.048)/.472)
                        load = ease((.099-abs(p.y-y0))/.048)*ease((.455-abs(u+.358))/.100)
                        amt = min(available,amt+load*max(0.,available-amt))
                    # 口边向前翻出，第一行保留包绳的实厚。两行内收住回折。
                    lip = ease((u-.202)/.221)*(1-ease((u-.849)/.286))
                    draw = lip*(.012+.025*g((u-.578)/.132))
                    p = p-Y*(draw*g(k/2.35))
                    amt += lip*(.021*g((k-1.45)/1.58)-.009*g((k-3.8)/1.24))
                    if k == 0:
                        amt = .015+.012*lip*g((u-.582)/.202)
                    if lip and k<5:
                        # 沿经线按前卷后的实际落点承托滚边，避免错开一行的
                        # 下层折脊从翻口中露出。最外的侧落段保留原轧边。
                        prev = j
                        while prev and rows[prev][col].y > p.y:
                            prev -= 1
                        a0,a1 = rows[prev][col],rows[prev+1][col]
                        at = a0.lerp(a1,sat((p.y-a0.y)/(a1.y-a0.y)))
                        support = (at-p).dot(n)
                        amt = max(amt,support+.014+.007*g((k-1.)/1.5))
                    if k == 11:
                        p = p+.010*Y
                        amt = .005
                line.append(p+n*amt)
            top.append(line)
        if foot:
            def fabric(i, j):
                if i in (1, len(us)-3) or j in (1, 7):
                    return 'Scarlet'
                return 'Wine'
            quilt(b, 'Wine', top, fabric, .011)
            for j in (1, -2):
                b.tube('Gilt', top[j], .005, 6)
            # 复现床头编带的一枚交环，压在横披的起伏上
            def thread(x, y):
                # 绣线按原经距定位，东侧局部加密的针脚不缩短交环。
                u = x*.955/21
                i = bisect_right(us,u)-1
                fraction = (u-us[i])/(us[i+1]-us[i])
                y += 4.5
                j = int(y)
                p = top[j][i].lerp(top[j][i+1], fraction)
                q = top[j+1][i].lerp(top[j+1][i+1], fraction)
                return p.lerp(q, y-j)+.002*Z
            motif = []
            for k in range(64):
                t = tau*k/64
                motif.append(thread(6.4*cos(t), 1.94*sin(2*t))+.009*Z*g(cos(t)/.20)*max(0.,sin(t)))
            b.tube('Gilt', motif, .004, 6, True, Z)
            for sx in SIGNS:
                for sy in SIGNS:
                    b.tube('Gilt', [thread(sx*(6.4+9*t), sy*1.33*sin(pi*t)*(1-.72*t))
                                    for t in samples(14)], .0038, 6)
        else:
            quilt(a, 'Pearl', top, lambda i, j: 'Pearl', .017)
            # 滚绳沿翻边作一次局部切角，圆顺折弯，端头仍落回原缝。
            hem = [top[0][0]]
            for p,q in zip(top[0],top[0][1:]):
                if -.92<p.x<.226:
                    hem.extend((p.lerp(q,.25),p.lerp(q,.75)))
                else:
                    hem.append(q)
            a.tube('Linen', hem, .006, 6)
            for sx in SIGNS:
                edge = top[0][us.index(sx*1.045)::-sx]
                hand_seam(a, edge, -Y+.58*Z+sx*.27*X, .006, 11, sx*1.75)
                # 在侧坠边留一段间距较密的补针；支点仍是同一条滚边。
                hem_side = [r[-1 if sx>0 else 0] for r in rows[17:32]]
                hand_seam(a, hem_side, sx*X-.44*Z, .006, 9 if sx>0 else 6, .28*sx)
    return [a, b]


def combined(key, *parts):
    """同一翻面规则之内合批，保留各木作与织物的独立闭合壳。"""
    out = Assembly(key)
    for part in parts:
        assert part.key.startswith('R01_'+key[0]+'_')
        base = len(out.p)
        out.p.extend(part.p)
        slots = list(part.slots)
        for face, idx in zip(part.f, part.ids):
            out.face(slots[idx], tuple(i+base for i in face))
    return out


def sort_frame(parts):
    # 仅木架各独立闭壳按饰面分批。多色织物不拆面，避免产生开边。
    wood = Assembly('S_TurnedPostsCarvedRailsAndHeadboard')
    metal = Assembly('S_BronzeRodsAndGildedFittings')
    velvet = Assembly('S_ChannelTuftedBackAndFootpad')
    for part in parts:
        names = list(part.slots)
        lookup = {}
        for face, idx in zip(part.f, part.ids):
            surface = names[idx]
            dest = (wood if surface in ('Walnut', 'Ebony', 'Oak') else
                    velvet if surface == 'Wine' else metal)
            for p in face:
                if p not in lookup:
                    lookup[p] = (dest, len(dest.p))
                    dest.p.append(part.p[p])
                assert lookup[p][0] is dest, part.key
            dest.face(surface, tuple(lookup[p][1] for p in face))
    return [wood, metal, velvet]


def build():
    posts, collars = postwork()
    lower, panels = rails()
    back, emblem = headboard()
    ribs, roof, coronet, fleurs = tester()
    rods, curtains, embroidery, ties = hangings()
    pelmet, fringe = swags()
    mattress, pillows, bolster = bedding()
    linen, throw = coverlet(bolster)
    # 束口之上缩短直杆段，帐耳、横楣、承托件与屋顶一起下降。
    for part in (posts, collars, lower, ribs, roof, coronet, fleurs, rods,
                 curtains, embroidery, pelmet, fringe):
        for p in part.p:
            p.z -= POST_DROP*ease((p.z-ORIGIN.z-1.42)/1.01)
    parts = sort_frame([posts, lower, back, rods]) + [
        combined('S_FineCarvingAndFlameInlay', collars, panels, emblem),
        combined('S_ArchedTesterAndCoronet', ribs, coronet, fleurs),
        combined('C_SilkRoofPelmetAndGatheredVelvet', roof, pelmet, curtains),
        combined('C_FineSilverworkAndFringe', embroidery, fringe),
        ties, years(),
        combined('C_MattressPillowsAndQuilt', mattress, pillows, linen),
        combined('C_BolsterAndCeremonialThrow', bolster, throw)
    ]
    made = [p.finish() for p in parts]
    bpy.context.view_layer.update()
    tris = sum(len(o.data.loop_triangles) for o in made)
    slots = sum(len(o.material_slots) for o in made)
    assert 145000 <= tris <= 192000 and slots <= 32, (tris, slots)
    assert len(made) == len({o.name for o in made})
    assert all(o.type == 'MESH' and not o.modifiers and o.parent is None for o in made)
    print('R01 ceremonial bed | objects', len(made), '| triangles', tris, '| slots', slots)
