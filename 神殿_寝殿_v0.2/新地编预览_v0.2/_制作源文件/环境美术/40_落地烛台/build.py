"""40 • 三足礼仪立烛台。R01 两件分别修铸，沿用 FBX 蜡柱、火焰和运行时芯线。
原点在旧烛台的轴线地面交点。尺寸以米计，角度以弧度计。
其余同尺寸成对复用网格。与 kit.candelabrum 的杯位约定见 candle_axes()。
"""
import re
from math import cos, sin, pi, tau, radians
import bpy
import bmesh
import numpy as np
from mathutils import Vector

Z = Vector((0, 0, 1))
GAMMA = .4
ORBIT = .27

# (房间，原物件序号，位置，Z旋转，外圈蜡底高度，外圈烛数)
STANDS = (
    ('R01', 1, (-3.05,   -5.9,  13.),  -1., 1.70, 5),
    ('R01', 2, ( 3.05,   -5.9,  13.),   1., 1.70, 5),
    ('R06', 1, (-2.15, -106.2,   8.),   .3, 1.75, 5),
    ('R06', 2, (-3.30, -110.6, 9.05),   1., 1.90, 5),
    ('R06', 3, (-1.95,  -84.3,   8.),   0., 1.60, 4),
    ('R06', 4, ( 2.15, -106.2,   8.),   .3, 1.75, 5),
    ('R06', 5, ( 3.30, -110.6, 9.05),   1., 1.90, 5),
    ('R06', 6, ( 1.95,  -87.0,   8.),   0., 1.60, 4),
)
PALETTE = {
    'Iron':   ((.045, .035, .030), .52),
    'Bronze': ((.176, .077, .028), .43),
    'Gilt':   ((.490, .253, .072), .35),
}
BED_METAL = {**PALETTE, 'Copper': ((.365, .113, .058), .45)}
RESIDUE = {'Wax': ((.632, .465, .247), .37), 'Ink': ((.024, .014, .011), .86)}


def radial(a):
    return Vector((cos(a), sin(a), 0))


def candle_axes(h, count):
    return [ORBIT * radial(GAMMA + tau*i/count) + Z*h for i in range(count)] + [Z*(h+.05)]


def cubic(p0, p1, p2, p3, n):
    return [p0*(1-t)**3+p1*(3*t*(1-t)**2)+p2*(3*t*t*(1-t))+p3*t**3
            for t in (i/n for i in range(n+1))]


def material(name, palette):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        color, roughness = palette[name]
        m.diffuse_color = (*color, 1.)
        m.metallic, m.roughness = (0. if name in RESIDUE else .78), roughness
    return m


class Casting:
    """截面按真实厚度闭合。压边与包金直接分面赋材质，不叠共面片。"""
    def __init__(self, palette=PALETTE):
        self.points, self.faces, self.ids = [], [], []
        self.palette = palette
        self.slots = {n: i for i, n in enumerate(palette)}
        self.centers = []

    def loft(self, rings, material, accents=None):
        n = len(rings[0])
        start = len(self.points)
        for row in rings:
            self.points.extend(row)
        self.faces.append(tuple(reversed(range(start, start+n))))
        self.ids.append(self.slots[material])
        for k in range(len(rings)-1):
            r = start+k*n
            use = accents.get(k, material) if accents else material
            for j in range(n):
                a, b = r+j, r+(j+1) % n
                self.faces.append((a, b, b+n, a+n))
                self.ids.append(self.slots[use])
        end = len(self.points)
        self.faces.append(tuple(range(end-n, end)))
        self.ids.append(self.slots[material])

    def turn(self, material, profile, n=20, origin=(0, 0, 0), accents=None,
             axis=None, scale=1., flute=None):
        o = Vector(origin)
        u = radial(0) if axis is None else axis
        v = Z.cross(u)*scale
        circles = []
        # 每环 (标高, 半径)，可选第三项为起棱量
        for i, row in enumerate(profile):
            z, r = row[:2]
            pts = []
            for j in range(n):
                a = tau*j/n
                rr = r + (row[2]*cos(flute*a) if len(row) > 2 else 0.)
                pts.append(o+z*Z+rr*(u*cos(a)+v*sin(a)))
            circles.append(pts)
        self.loft(circles, material, accents)

    def sweep(self, material, path, width, depth, side, shape=8):
        """沿弧线锻打扁条，side 控制横向，中心脊为两个斜刀面交线。"""
        if shape == 'leaf':
            profile = ((-1, 0), (-.46, .28), (0, 1), (.46, .28), (1, 0), (0, -.39))
        elif shape == 8:
            profile = ((-.57, -1), (.57, -1), (1, -.53), (1, .53),
                       (.57, 1), (-.57, 1), (-1, .53), (-1, -.53))
        else:
            profile = [(cos(j*tau/shape), sin(j*tau/shape)) for j in range(shape)]
        rows = []
        for k, p in enumerate(path):
            tangent = (path[min(k+1, len(path)-1)]-path[max(0, k-1)]).normalized()
            normal = side.cross(tangent).normalized()
            cross = tangent.cross(normal)
            w = width[k] if isinstance(width, list) else width
            d = depth[k] if isinstance(depth, list) else depth
            rows.append([p+cross*(w*x)+normal*(d*y) for x, y in profile])
        self.loft(rows, material)

    def leaf(self, path, side, w, d, material='Bronze'):
        scales = [.05+.95*sin(k*pi/(len(path)-1))**.83 for k in range(len(path))]
        self.sweep(material, path, [w*t for t in scales], [d*t for t in scales], side, 'leaf')

    def mesh(self, key):
        m = bpy.data.meshes.new(key)
        m.from_pydata(self.points, [], self.faces)
        for name in self.slots:
            m.materials.append(material(name, self.palette))
        m.polygons.foreach_set('material_index', np.asarray(self.ids, np.int32))
        assert not m.validate(verbose=True), key
        bm = bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        for e in bm.edges:
            assert e.is_manifold and e.is_contiguous, (key, e.index)
            e.smooth = e.calc_face_angle() < radians(73)
        for f in bm.faces:
            assert f.normal.length_squared > .99, (key, f.index)
            f.smooth = len(f.verts) == 4
            if not f.smooth:
                for e in f.edges:
                    e.smooth = False
        bm.to_mesh(m)
        bm.free()
        m.update()
        m.calc_loop_triangles()
        assert set(slot.name for slot in m.materials) == set(self.palette)
        assert set(self.ids) == set(self.slots.values())
        fine = self.palette is RESIDUE
        assert 0 < len(m.loop_triangles) < (3200 if fine else 13000), (key, len(m.loop_triangles))
        co = np.asarray([tuple(v.co) for v in m.vertices])
        assert np.isfinite(co).all() and np.linalg.norm(co[:, :2], axis=1).max() <= .34001
        if fine:
            assert 1.68 < co[:, 2].min() and co[:, 2].max() < 2.058
        else:
            assert abs(co[:, 2].min()) < 1e-6
        assert min(f.area for f in m.loop_triangles) > 1e-10, key
        assert all(n.vector.length_squared > .99 for n in m.corner_normals), key
        # 米制 UV0。主场景的三平面材质由集成器统一处理。
        layer = m.uv_layers.new(name='UVMap')
        vi = np.empty(len(m.loops), dtype=np.int32)
        m.loops.foreach_get('vertex_index', vi)
        direction = np.asarray([tuple(f.normal) for f in m.polygons])
        axis = np.repeat(np.abs(direction).argmax(1), [f.loop_total for f in m.polygons])
        x, y, z = co[vi].T
        uv = np.column_stack((np.where(axis == 0, y, x), np.where(axis == 2, y, z)))
        layer.data.foreach_set('uv', uv.astype(np.float32).ravel())
        return m


def tripod(c):
    # 三块椭圆承脚均落在地坪上。主腿同轴向外起拱，副卷边把荷载带回下毂。
    for i in range(3):
        d = radial(tau*i/3)
        side = Z.cross(d)

        def p(r, z):
            return r*d+z*Z

        c.turn('Iron', [(0, .050), (.005, .055), (.019, .055), (.024, .051),
                        (.029, .052), (.038, .044), (.046, .028)],
               12, p(.264, 0), {2:'Bronze', 3:'Bronze'}, d, .80)
        leg = cubic(p(.056, .263), p(.246, .270), p(.183, .053), p(.269, .049), 9)
        leg += cubic(leg[-1], p(.307, .044), p(.304, .106), p(.266, .090), 6)[1:]
        c.sweep('Iron', leg, [.044-.030*t/15 for t in range(16)],
                [.032-.020*t/15 for t in range(16)], side)
        low = cubic(p(.053, .165), p(.164, .180), p(.112, .065), p(.231, .077), 8)
        c.sweep('Bronze', low, .020, .014, side, 6)
        # 护叶沿主腿的实际外弧压合，避免复合曲面把铜叶切成碎斑。
        shield = []
        for k in range(9):
            tangent = (leg[k+1]-leg[max(0, k-1)]).normalized()
            rise = .0305-.020*k/15
            shield.append(leg[k]+rise*tangent.cross(side))
        c.leaf(shield, -side, .039, .016)
        c.turn('Bronze', [(-.025, .009), (-.015, .018), (0, .021),
                          (.014, .017), (.019, .008)], 8, p(.277, .082), {2:'Gilt'})
    c.turn('Iron', [(.120, .038), (.127, .063), (.145, .081), (.165, .089),
                    (.187, .089), (.201, .098), (.206, .098), (.219, .09),
                    (.256, .095), (.277, .091), (.306, .074), (.35, .051), (.395, .046)],
           20, accents={2:'Bronze', 4:'Bronze', 5:'Gilt', 6:'Bronze', 9:'Bronze'})
    # 三腿之间的镂空隙上方保留朝上的长叶
    for k in range(3):
        d = radial(tau*(k+.5)/3)
        path = cubic(.091*d+.213*Z, .129*d+.263*Z, .054*d+.309*Z, .047*d+.378*Z, 8)
        c.leaf(path, Z.cross(d), .043, .017)


def spindle(c, h, edition=0):
    # 通长铁芯、瓜棱铜套、收颈和中节的六叶透空笼
    knot = .46*h
    shoulder = h-.409
    c.turn('Iron', [(.350, .036), (.382, .041), (.412, .039), (.435, .036, .0035),
                    (.474, .034, .004), (knot-.152, .031, .003), (knot-.1, .031),
                    (knot-.078, .023), (knot+.078, .023), (knot+.108, .03),
                    (knot+.155, .031, .003), (knot+.206, .030, .0038),
                    (shoulder-.139, .034, .004), (shoulder-.064, .040), (shoulder, .047)],
           20, flute=5)
    for z in (.387, knot-.116, knot+.117, shoulder-.085):
        c.turn('Bronze', [(-.034, .036), (-.015, .047), (-.009, .049),
                          (.001, .049), (.011, .055), (.020, .053), (.028, .038)],
               14, z*Z, {2:'Gilt'})
    twist = -.55 if edition == 1 else .49
    for i in range(6):
        theta = i*tau/6
        path = []
        for j in range(9):
            t = j/8
            r = .033+.040*sin(pi*t)**1.28
            path.append(r*radial(theta+twist*(t-.5))+Z*(knot-.108+.219*t))
        c.sweep('Bronze', path, .013, .010, Z.cross(radial(theta)), 6)
    c.turn('Bronze', [(-.029, .024), (-.014, .032), (.012, .032), (.028, .023)],
           14, knot*Z, {1:'Gilt'})
    # 花萼座下部起瓜棱。沿凸棱压出窄金箍，中央烛托仍由实心立杆承托。
    c.turn('Bronze', [(-.091, .038), (-.053, .048), (-.033, .072, .003),
                      (-.006, .088, .0045), (.019, .090, .003),
                      (.034, .082), (.04, .086), (.049, .085), (.063, .067),
                      (.082, .046), (.092, .031)], 20, shoulder*Z, {6:'Gilt'}, flute=5)
    c.turn('Iron', [(h-.351, .036), (h-.29, .027), (h-.177, .022),
                    (h-.145, .028), (h-.121, .040), (h-.105, .043),
                    (h-.096, .042), (h-.079, .026), (h-.02, .020)], 14,
           accents={3:'Bronze', 4:'Bronze', 5:'Gilt', 6:'Bronze'})


def cup(c, p, central, edition=0, arm=0):
    # 直径 48/56 mm 蜡柱的底沿为 1.05 倍。保留水平座面，内沿略放余量。
    # 盘唇上卷、集蜡凹槽、蜡座及金边是一体剖面。
    r = .028 if central else .024
    lip = .064 if central else .054
    bore = r*1.05 + .0006
    if edition:
        # 单独旋压的接蜡盘。保留套筒净径，槽底向内倾；仅在卷口见一线磨金。
        # 盘背的铜瓣和暗凹共用一层皮，杯口的轻微起伏不传到座面。
        phase = edition*1.71 + arm*2.13
        axis = radial(0 if central else GAMMA + tau*arm/5)
        ribs = 4 if central or (arm+edition) % 3 else 5
        swell = .0036 + .0008*sin(phase)
        c.turn('Bronze', [
            (-.077, .014), (-.062, .025),
            (-.052, .021), (-.045, .023, .001), (-.031, lip*.65, swell),
            (-.022, lip*.87, swell*.72),
            (-.008, lip+.002, .0006), (-.005, lip+.001, .0006),
            (-.004, lip-.003), (-.012, lip-.009), (-.015, bore+.011),
            (-.010, bore+.006), (.015, bore+.005), (.018, bore+.003),
            (.018, bore), (0., bore)], 16, p,
            {0:'Iron', 2:'Copper', 4:'Copper', 6:'Gilt',
             9:'Iron', 10:'Iron', 12:'Copper', 14:'Iron'}, axis, flute=ribs)
        c.centers.append(p.copy())
        return
    c.turn('Bronze', [
        (-.077, .014), (-.064, .025), (-.056, .025),
        (-.040, .022), (-.031, .034, .0028), (-.024, lip*.86, .0023),
        (-.014, lip), (-.007, lip+.002),
        (-.002, lip-.003), (-.012, lip-.009), (-.015, bore+.011),
        (-.010, bore+.006), (.014, bore+.005), (.018, bore+.003),
        (.018, bore), (0., bore)], 16, p,
        {1:'Iron', 2:'Iron', 6:'Gilt', 7:'Gilt', 11:'Iron', 12:'Iron',
         13:'Bronze', 14:'Iron'}, flute=4)
    c.centers.append(p.copy())


def branches(c, h, count, edition=0):
    seats = candle_axes(h, count)
    for i in range(count):
        ang = GAMMA + tau*i/count
        d = radial(ang)
        side = Z.cross(d)

        def p(r, z):
            return d*r+(h+z)*Z

        # 外侧锻铁主弧真正穿入杯脚，向上的叶缘与内卷须形成两层镂空。
        arm = cubic(p(.047, -.403), p(.181, -.377), p(.285, -.283), p(.270, -.063), 13)
        c.sweep('Iron', arm, [.025-.010*i/13 for i in range(14)],
                [.021-.009*i/13 for i in range(14)], side)
        leaf = []
        for k in range(1, 11):
            tangent = (arm[k+1]-arm[k-1]).normalized()
            rise = .0195-.009*k/13
            leaf.append(arm[k]+rise*side.cross(tangent))
        chase = sin(1.83*i + 2.37*edition) if edition else 0.
        c.leaf(leaf, side, .029+.003*chase, .014)
        scroll = cubic(arm[5], p(.151, -.296), p(.139, -.229), p(.142, -.194), 5)
        for j in range(1, 12):
            t = j/11
            a = pi-(1.69+.09*chase)*pi*t
            r = .05-(.034+.003*chase)*t
            scroll.append(p(.192+cos(a)*r, -.194+sin(a)*r))
        c.sweep('Bronze', scroll, [.014-.007*i/16 for i in range(17)], .008, side, 6)
        c.leaf(cubic(arm[1], p(.134, -.355), p(.112, -.225), p(.097, -.197+.015*chase), 6),
               side, .023-.002*chase, .016)
        # 两杯之间只留窄弧托，谷底收一粒倒置的鎏金叶尖。
        mid = ang+pi/count
        arc = []
        for j in range(11):
            t = j/10
            a = ang+tau*t/count
            sag = sin(pi*t)
            arc.append(radial(a)*(.270-.020*sag)+Z*(h-.060-(.073+.004*chase)*sag))
        c.sweep('Iron', arc, .008, .006, radial(mid), 6)
        c.turn('Bronze', [(-.079+.006*chase, .0025), (-.049, .016), (-.037, .018), (-.027, .012),
                          (-.022, .007), (-.010, .007), (-.004, .012), (.007, .010)],
               6, arc[5], {1:'Gilt', 5:'Gilt'})
        cup(c, seats[i], False, edition, i)
    cup(c, seats[-1], True, edition, count)


def melt_rim(c, top, r, run, phase):
    """旧八棱蜡柱上沿收成熔池，朝第一道运行时蜡泪留低口。"""
    rings = [[] for _ in range(7)]
    for j in range(16):
        a = tau*j/16
        d = radial(a)
        lip = .0038 + .0011*sin(3*a+phase) + .0006*sin(5*a-phase)
        lip *= 1 - .88*max(0., cos(a-run))**10
        bulge = .025*sin(2*a+phase) + .018*sin(5*a)
        for row, (radius, z) in zip(rings, (
                (.74, -.010), (.95+bulge, -.007), (.96+bulge, -.003),
                (.86+bulge, .62*lip), (.71+bulge, lip),
                (.56+bulge, .3*lip), (.42, -.0006))):
            row.append(top + r*radius*d + z*Z)
    c.loft(rings, 'Wax')
    # 芯根的炭化小结包住原有芯线，收进芯线内部；不延长、偏移或补画火舌。
    c.turn('Ink', [(-.0014, .0035), (.0004, .0039, .0004),
                   (.0034, .0029, .0003), (.0062, .0018)], 8, top,
           axis=radial(phase), flute=3)


def catch_wax(c, seat, r, h, axis, angle, phase, streak):
    """盘内偏在一侧的凝蜡。负值只留旧蜡，正值从蜡柱沿套筒翻下。"""
    bore = r*1.05 + .0006
    rows = []
    for j in range(12):
        t = j/11
        d = radial(angle+(t-.41)*(1.94+.73*cos(phase)))
        fullness = sin(pi*t)**.54 * (.91+.09*sin(phase+13*t))
        mid = bore+.012+.0008*cos(phase+9*t)
        w = .001+.006*fullness
        level = -.014+.0065*fullness
        section = ((-.54*w, -.0165), (.58*w, -.0165), (w, -.0154),
                   (.92*w, level-.0007), (.48*w, level), (-.35*w, level),
                   (-.88*w, level-.001), (-w, -.0154))
        rows.append([seat + (mid+x)*d + z*Z for x, z in section])
    c.loft(rows, 'Wax')
    if streak <= 0:
        return
    # 蜡痕上端埋回柱身，越过 18 mm 高的套口后收细，下端并入槽内凝蜡。
    d = radial(angle)
    side = Z.cross(d)
    # kit.candle 是逐渐收细的八棱柱，按所在棱面求接触点，避免流蜡悬空。
    spine = []
    for k, z in enumerate((streak, streak*.88, streak*.68, streak*.45+.007, .030)):
        a = angle+.048*sin(phase+k)
        taper = 1.05-.1*z/h if z < h/2 else 1-.02*(z-h/2)/(h/2-.012)
        radius = r*taper*cos(pi/8)/cos((a-axis) % (pi/4)-pi/8)
        spine.append(seat + radial(a)*(radius-(.001 if k == 0 else 0)) + z*Z)
    path = [(bore-.0005, .024), (bore+.001, .020), (bore+.0035, .0185),
            (bore+.005, .016), (bore+.0055, .010), (bore+.006, .001),
            (bore+.007, -.006), (bore+.012, -.012)]
    spine.extend(seat + x*d + z*Z for x, z in path)
    widths = [.001, .0047, .003, .0038, .005, .0055, .006, .005, .004, .0036, .003, .004, .005]
    c.sweep('Wax', spine, widths, [w*.43 for w in widths], side)


def candle_finish(number, location, rotation, seats):
    # 顺序沿用 kit.candelabrum，五外一中。两盘有刚刮净的托，一盘只留凝蜡。
    wear = ((.158, 0, .076, -1, 0, .176), (.110, 0, .164, 0, .085, -1))[number-1]
    c = Casting(RESIDUE)
    for i, (seat, streak) in enumerate(zip(seats, wear)):
        h, r = (.30, .028) if i == 5 else (.20+.03*(i % 2), .024)
        top = seat + h*Z
        phase = number*1.75 + i*2.38
        # 与 SacredFixtures.Candle 一样，使用翻面前的 (x, -s) 算流向。
        x = location[0] + cos(rotation)*top.x - sin(rotation)*top.y
        y = location[1] + sin(rotation)*top.x + cos(rotation)*top.y
        run = 31.17*x + 7.21*y - rotation
        first = len(c.points)
        melt_rim(c, top, r, run, phase)
        assert max(v.z for v in c.points[first:]) < top.z+.008
        if streak:
            axis = 0. if i == 5 else GAMMA + tau*i/5
            catch_wax(c, seat, r, h, axis, run-2., phase, streak)
    return c.mesh(f'R01_CandleFinish{number:02d}')


def build():
    meshes = {}
    total = seats = 0
    made, details = [], []
    for room, number, location, angle, h, arms in STANDS:
        edition = number if room == 'R01' else 0
        key = (h, arms, edition)
        if key not in meshes:
            c = Casting(BED_METAL if edition else PALETTE)
            tripod(c)
            spindle(c, h, edition)
            branches(c, h, arms, edition)
            assert len(c.centers) == arms+1
            assert max((p-q).length for p, q in zip(c.centers, candle_axes(h, arms))) < 1.e-7
            suffix = f'_R01_{edition:02d}' if edition else ''
            meshes[key] = c.mesh(f'Candlestand_{round(h*100)}cm_{arms+1}Lights{suffix}')
        mesh = meshes[key]
        name = f'{room}_C_FoliateCandelabrum{number:02d}'
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = location
        ob.rotation_euler[2] = angle
        assert ob.name == name and len(name.encode('ascii')) <= 55
        assert re.fullmatch(r'R0[16]_C_FoliateCandelabrum[0-9]{2}', name)
        total += len(mesh.loop_triangles)
        seats += arms+1
        made.append(ob)
        if edition:
            fine = candle_finish(number, location, angle, candle_axes(h, arms))
            name = f'R01_C_FineCandleFinish{number:02d}'
            detail = bpy.data.objects.new(name, fine)
            bpy.context.scene.collection.objects.link(detail)
            detail.location = location
            detail.rotation_euler[2] = angle
            assert detail.name == name
            details.append((ob, detail))
            total += len(fine.loop_triangles)
    bpy.context.view_layer.update()
    for ob, (room, _, pos, _, h, _) in zip(made, STANDS):
        assert ob.type == 'MESH' and not ob.parent and not ob.modifiers
        assert ob.matrix_world.determinant() > .999
        lo, hi = ((-3.40, -6.24, 12.999), (3.4, -5.56, 14.78)) if room == 'R01' else (
            (-3.65, -110.95, 7.999), (3.65, -83.95, 11.03))
        assert (ob.matrix_world.translation-Vector(pos)).length < 1e-5
        world = np.asarray([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices])
        assert (world.min(0) >= lo).all() and (world.max(0) <= hi).all()
        assert abs(world[:, 2].min()-pos[2]) < 1e-5
        assert abs(world[:, 2].max()-(pos[2]+h+.068)) < 1e-5
        foot = world[world[:, 2] < pos[2]+.012]
        assert len(foot) >= 36 and np.linalg.norm(foot[:, :2]-pos[:2], axis=1).max() < .33
    assert len(made) == 8 and seats == 46 and len(meshes) == 5 and len(details) == 2
    for stand, detail in details:
        assert detail.matrix_world == stand.matrix_world
        assert len(detail.data.loop_triangles) >= 2800  # 触发总装的 Fine 远距 LOD
        print('40 |', stand.name, len(stand.data.loop_triangles), '+',
              len(detail.data.loop_triangles), 'fine triangles')
    print('40 | stands', len(made), '| seats', seats, '| triangles', total,
          '| unique meshes', {m.name:len(m.loop_triangles) for m in meshes.values()})
