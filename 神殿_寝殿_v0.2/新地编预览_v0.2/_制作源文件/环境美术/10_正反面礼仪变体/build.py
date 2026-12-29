"""Bedside moon instruments and nave votives, V0.2. Blender coordinates in metres.
Local -Y is the chased face. S carries the load, A/B occupy the same sockets.
"""
from math import sin, cos, pi, tau, radians, asinh, cosh, sinh
from collections import Counter

import bpy
import bmesh
from mathutils import Matrix, Vector

X, Y, Z = (Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
B, G, C, S = 'Bronze', 'Gilt', 'Copper', 'Silver'
PALETTE = {B: (.147, .074, .038), G: (.57, .326, .105),
           C: (.36, .118, .052), S: (.55, .558, .537)}
ANGLE = radians(16.9)


def alloy(name):
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*PALETTE[name], 1)
        material.metallic = .82
        material.roughness = {B: .46, G: .31, S: .29, C: .40}[name]
    return material


class Metal:
    """Loft closed sections. Keep bevels, piercings and metal inlays in the mesh."""
    def __init__(self):
        self.v, self.f, self.ids, self.mats = [], [], [], []
        self.facets = set()

    def row(self, pts):
        start = len(self.v)
        self.v.extend(tuple(p) for p in pts)
        return list(range(start, len(self.v)))

    def face(self, indices, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        self.f.append(indices)
        self.ids.append(self.mats.index(mat))

    def loft(self, sections, mat, loop=False, turn=0):
        # For a half-twist the last row joins the opposite corners of the first.
        rows = [self.row(vv) for vv in sections]
        n = len(rows[0])
        if loop:
            rows.append(rows[0][turn:] + rows[0][:turn])
        else:
            self.face(rows[0][::-1], mat if isinstance(mat, str) else mat(0, 0))
            self.face(rows[-1], mat if isinstance(mat, str) else mat(len(rows)-2, 0))
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            for j in range(n):
                q = (j+1) % n
                self.face((a[j], a[q], b[q], b[j]), mat if isinstance(mat, str) else mat(k, j))

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(alloy(m))
        me.polygons.foreach_set('material_index', self.ids)
        assert not me.validate(verbose=True), name
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        # A smooth cylinder must not soften the arris of a flat-cut jewel.
        bm.faces.index_update()
        for f in bm.faces:
            f.smooth = f.index not in self.facets
        for e in bm.edges:
            assert e.is_manifold and e.is_contiguous and e.calc_length() > 1e-5, name
            a, b = e.link_faces
            e.smooth = e.calc_face_angle() < radians(47 if a.material_index == b.material_index else 34)
        assert bm.calc_volume(signed=True) > 0, name
        # Metre-scale tiling UVs. Keep a consistent projection over each chased face.
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            k = max(range(3), key=lambda i: abs(f.normal[i]))
            sign = 1 if f.normal[k] >= 0 else -1
            i, j = (k+1) % 3, (k+2) % 3
            for corner in f.loops:
                p = corner.vert.co
                corner[uv].uv = (sign*p[i], p[j])
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def circle(n):
    return [(cos(tau*i/n), sin(tau*i/n)) for i in range(n)]


def lathe(m, base, axis, profile, mat=B, n=12, bands=(), rib=0):
    """Stepped sockets with optional fluting. Profile entries are (axial distance, radius)."""
    p, a = Vector(base), Vector(axis).normalized()
    b = a.orthogonal().normalized()
    c = a.cross(b)
    dirs = [x*b + y*c for x, y in circle(n)]
    rows = [[p + a*t + d*r*(1 + (rib*(-1)**j if k not in (0, len(profile)-1) else 0))
             for j, d in enumerate(dirs)] for k, (t, r) in enumerate(profile)]
    m.loft(rows, (lambda k, j: G if k in bands else mat) if bands else mat)


def rivet(m, p, r, mat=G, axis=-Y, n=8):
    lathe(m, p, axis, [(-.52*r, .71*r), (0, r), (.52*r, .79*r), (.83*r, .32*r)], mat, n)


def bezier(p, q, r, s, n):
    p, q, r, s = map(Vector, (p, q, r, s))
    return [p*(1-t)**3 + q*(3*t*(1-t)**2) + r*(3*t*t*(1-t)) + s*t**3
            for t in (i/n for i in range(n+1))]


def tube(m, path, radius, mat=B, normal=Y, n=7, loop=False, shape=None, roll=0):
    """Sweep wire or a chamfered strap, with a frame referenced to its face."""
    path = list(map(Vector, path))
    count = len(path)
    sec = shape or circle(n)
    rows = []
    for k, p in enumerate(path):
        d = (path[(k+1) % count if loop else min(k+1, count-1)] -
             path[k-1 if k or loop else 0]).normalized()
        a = Vector(normal).cross(d).normalized()
        b = d.cross(a)
        t = k/(count if loop else count-1)
        angle = roll(t) if callable(roll) else roll*t
        if angle:
            a, b = a*cos(angle) + b*sin(angle), b*cos(angle) - a*sin(angle)
        size = radius(t) if callable(radius) else radius
        rows.append([p + (a*x + b*y)*size for x, y in sec])
    m.loft(rows, mat, loop, turn=len(sec)//2 if roll == pi else 0)


def strap(w=1, d=.5, cut=.22):
    return [(w, d-cut), (w-cut, d), (-w+cut, d), (-w, d-cut),
            (-w, -d+cut), (-w+cut, -d), (w-cut, -d), (w, -d+cut)]


def leaf(m, p, q, width, mat=G, normal=-Y, lift=.007, bow=0, n=6):
    """Chased relief with tapered root, arris, two sloped flanks and buried back."""
    p, q, normal = Vector(p), Vector(q), Vector(normal).normalized()
    side = (q-p).cross(normal).normalized()
    rows = []
    for i in range(n+1):
        t = i/n
        b = sin(pi*t)
        v = p.lerp(q, t) + side*(bow*b)
        w = width*(.045 + b**.72*(1.16-.4*t))
        h = lift*(.25+.75*b)
        rows.append([v-side*w, v+normal*h, v+side*w, v-normal*lift*.62])
    m.loft(rows, mat)


def link(m, center, side, width, height, wire, mat=B, count=14, n=8):
    # Consecutive links lie in perpendicular planes, with their long axes vertical.
    path = [Vector(center) + side*(width*x) + Z*(height*z) for x, z in circle(count)]
    tube(m, path, wire, mat, normal=Z.cross(side), n=n, loop=True)


def drop(m, origin, length, r, mat=B, axis=-Z, n=10):
    profile = [(0, .44), (.065, .70), (.12, .69), (.16, .47), (.25, .48),
               (.31, .78), (.41, 1), (.54, .85), (.91, .23), (1, .065)]
    lathe(m, origin, axis, [(length*t, w*r) for t, w in profile], mat, n, (1, 5), .10)


def bracket(large, hand):
    m = Metal()
    # u points from the suspended object towards its masonry anchor.
    u = -hand*X if large else Y
    v = Z.cross(u)
    length, high, rise, width, arm = ((1.552, 1.30, .60, .107, .043)
                                     if large else (.45, 1.19, .255, .087, .032))
    def at(x, z=0, y=0):
        return u*x + v*y + Z*(high+z)

    # Narrow forged escutcheon. The foot of the saddle keys into the stone.
    zmid = -.5*rise
    rows = []
    for offset, r in ((.070 if large else .035, .85), (-.016, 1), (-.034, .94),
                      (-.04, .81), (-.049, .76)):
        rows.append([at(length+offset, zmid+r*(rise*.5+.168)*z,
                        x*r*width*(1-.25*z*z+.22*cos(4*pi*z))) for x, z in circle(20)])
    m.loft(rows, lambda k, j: G if k == 2 else B)
    for zz in (.086, -rise-.084):
        lathe(m, at(length, zz), -u, [(-.113, .019), (.049, .019),
              (.054, .039), (.068, .038), (.079, .023)], B, 8, (2,))
    for dz in (0, -rise):
        lathe(m, at(length, dz), -u, [(.031, arm*1.83), (.064, arm*1.88),
              (.087, arm*1.58), (.093, arm*1.7), (.119, arm*1.6),
              (.128, arm*1.18)], B, 8, (3,))

    tube(m, [at(length-.10), at(.052), at(-.012)], arm, B,
         normal=v, shape=strap(1, .72))
    # Load-bearing arched brace, continuing into the arm under its collar.
    toe = .265 if large else .092
    path = bezier(at(length-.09, -rise), at(length*.66, -rise),
                  at(length*.40, -.019), at(toe, -.016), 14 if large else 9)
    tube(m, path, lambda t: arm*(.94-.24*sin(pi*t)), B, v, shape=strap(1, .65))
    for t in (toe, length-.157):
        lathe(m, at(t), u, [(a*arm, r*arm) for a, r in
              ((-.85, 1.15), (-.67, 1.36), (-.46, 1.27), (.46, 1.27),
               (.67, 1.36), (.85, 1.15))], B, 8, (1, 3))

    # Volute returning from the top rail. Scrolls are rolled from square stock.
    if large:
        scroll = bezier(at(.49, -.02), at(.93, -.018), at(1.35, -.038), at(1.35, -.272), 10)
        scroll += bezier(scroll[-1], at(1.35, -.475), at(1.046, -.484), at(1.046, -.29), 9)[1:]
        scroll += bezier(scroll[-1], at(1.046, -.153), at(1.208, -.168), at(1.208, -.27), 8)[1:]
        tube(m, scroll, lambda t: .028 - .012*t, B, v, shape=strap(1, .76))
        lathe(m, scroll[-1], v, [(-.036, .024), (-.020, .037), (.020, .037), (.036, .024)], B, 10, (0, 2))
        for side in (-1, 1):
            face = v*side
            leaf(m, at(.45, 0, side*.030), at(.76, 0, side*.030), .024,
                 normal=face, lift=.008)
            leaf(m, at(1.32, 0, side*.030), at(.81, 0, side*.030), .026,
                 normal=face, lift=.009)
            rivet(m, at(.788, 0, side*.030), .027, G, face)
    else:
        scroll = bezier(at(.098, .012), at(.276, .18), at(.255, .243), at(.174, .243), 8)
        scroll += bezier(scroll[-1], at(.095, .243), at(.087, .155), at(.161, .155), 7)[1:]
        tube(m, scroll, lambda t: .020-.009*t, B, v, n=7)
        rivet(m, scroll[-1], .019, G, v)
        rivet(m, scroll[-1], .019, G, -v)

    # Terminal knop above a tapered swivel, through the end of the rail.
    lathe(m, at(0), Z, [(-.113, .024), (-.088, .031), (-.078, .052), (-.059, .049),
          (-.052, .062), (.052, .062), (.066, .05), (.073, .043), (.091, .047),
          (.125, .021), (.157, .006)], B, 12, (2, 6))
    rivet(m, at(-.058), .031 if large else .025, G, -u, 10)
    for side in (-1, 1):
        rivet(m, at(0, 0, side*.058), .020, B, v*side, 8)
    return m


def hanger(large):
    m = Metal()
    high, crown, count, wire = (1.30, .762, 3, .013) if large else (1.19, .415, 5, .010)
    pitch = (high-.095-crown-.055-2*wire)/count
    bottom = crown+.055 + pitch*.5+wire
    # Inner edges of the oval stock meet under load. The end links enter the ferrules.
    for i in range(count):
        link(m, (0, 0, bottom+pitch*i), X if i % 2 == 0 else Y,
             .041 if large else .031, pitch*.5+wire, wire, B, 12)
    lathe(m, Z*crown, Z, [(-.042, .049), (-.015, .068), (.003, .070),
          (.018, .063), (.030, .049), (.044, .049), (.059, .032), (.083, .029)],
          B, 12, (1, 4))
    return m


def seal(m, pos, scale=1, metal=C):
    """Rounded box setting, hammered silver centre and stepped gilt bezel."""
    p = Vector(pos)
    # Eight individually crested lobes on the chased seat. A narrow reveal separates the bezel.
    rows = []
    for t, radius, relief in ((-.021, .050, 0), (-.012, .062, .011),
                              (.003, .060, .011), (.009, .050, .007), (.005, .044, 0)):
        row = []
        for j in range(32):
            angle = tau*j/32
            d = X*cos(angle)+Z*sin(angle)
            row.append(p + scale*(d*(radius + relief*cos(8*angle)) - Y*t))
        rows.append(row)
    m.loft(rows, lambda k, j: G if k == 2 else metal)
    lathe(m, p, -Y, [(t*scale, r*scale) for t, r in
          ((-.031, .041), (.008, .056), (.016, .056), (.022, .044),
           (.029, .045), (.032, .037))], metal, 20, (1, 3))
    lathe(m, p, -Y, [(t*scale, r*scale) for t, r in
          ((.029, .036), (.040, .033), (.048, .025), (.054, .009))], S, 20)


def star(m, center, rx, rz, angle=0, metal=S):
    """Double-sided repoussé compass with narrow secondary rays."""
    v = Vector(center)
    rim, low, high = [], [], []
    for i in range(16):
        t = i*pi/8 + angle
        q = .29 if i % 2 else (.59 if i % 4 else 1)
        d = Vector((rx*sin(t), 0, rz*cos(t)))
        rim.append(v + d*q)
        low.append(v + d*(.90*q) - Y*rz*(.08 if i % 2 else .054))
        high.append(v + d*(.28 if not i % 2 else .187) - Y*rz*(.13 if i % 2 else .25))
    a, b, c = map(m.row, (rim, low, high))
    front, back = m.row((v-Y*rz*.29, v+Y*rz*.125))
    start = len(m.f)
    for i in range(16):
        j = (i+1) % 16
        m.face((back, a[j], a[i]), metal)
        m.face((a[i], a[j], b[j], b[i]), G)
        m.face((b[i], b[j], c[j]), metal)
        m.face((b[i], c[j], c[i]), metal)
        m.face((c[i], c[j], front), metal)
    m.facets.update(range(start, len(m.f)))
    rivet(m, v-Y*(rz*.26), rz*.153, G, -Y, 10)



def edge(t, large):
    # Outer edge, inner edge, relief depth. The lower rim of R01 thickens into a cradle.
    s, c = sin(t), cos(t)
    if large:
        # Relieve the lower cheeks around the bearing points. The loaded bands
        # enter their sockets without clipping the adjacent raised leafwork.
        lower = min(1, max(0, -2*c))
        lower = lower**2*(3-2*lower)
        x, z = .590*s*(1-(.24-.105*lower)*c*c), .766*c/(1+.195*abs(s))
        width = .067 + (.083-.041*lower)*s*s + .016*cos(8*t)*s**4
        d = .035+.011*s*s
    else:
        x, z = .415*s, .415*c
        width = .029 + .117*max(0, (.37-c)/1.37)**1.65
        d = .021+.012*max(0, -c)
    outer = Vector((x, 0, z))
    return outer, outer-outer.normalized()*width, d


def frame(large):
    m = Metal()
    count = 72 if large else 64
    rows = []
    for k in range(count):
        t = tau*k/count
        a, b, d = edge(t, large)
        # Fine gilt wire on the outer lip, a recessed red copper throat and a raised inner lip.
        rows.append([a.lerp(b, f) + Y*(z*d) for f, z in
                    ((0, .55), (.0, -.58), (.08, -.92), (.16, -1), (.23, -.72),
                     (.75, -.72), (.87, -.94), (1, -.54), (1, .49), (.85, .75), (.13, .75))])
    m.loft(rows, lambda i, j: G if j == 2 else C if j == 4 else B, loop=True)

    def on(t, u=.5):
        a, b, d = edge(t, large)
        return a.lerp(b, u) - Y*(.711*d)

    # Hand chased, paired leaves on a tapered ground, with recessed intervals.
    for h in (-1, 1):
        if large:
            for j in range(7):
                t = .47+j*.318
                p, q = on(h*(t-.129), .67), on(h*(t+.126), .35)
                leaf(m, p, q, .014+.016*sin(t), G if j in (0, 3, 6) else B,
                     lift=.014, bow=h*.005)
                rivet(m, on(h*(t+.148)), .0115 if j % 2 else .014)
            # Two outer scallops turn back into the raised shoulder like a pair of folded wings.
            for j in (0, 1):
                a = edge(.30+j*.42, True)[0]
                d = edge(1.42+j*.39, True)[0]
                path = bezier(a*.979, a+Vector((.20, 0, -.10)),
                              d+Vector((.217-.082*j, 0, .255)), d*.985, 17)
                tube(m, [(h*p.x, p.y, p.z) for p in path], lambda t: .019+.009*sin(pi*t),
                     B, shape=strap(1, .77))
        else:
            for j in range(4):
                t = pi-.186-j*.318
                p, q = on(h*(t+.125), .46), on(h*(t-.115), .52)
                leaf(m, p, q, .010+.011*(-cos(t)), G, lift=.008, bow=h*.004)
                rivet(m, on(h*(t-.15)), .0095, B)
        # Cardinal stops and fold pins standing proud of the dark rim.
        p = on(h*(1.57 if large else 1.425))
        lathe(m, p, -Y, [(-.048, .031), (-.016, .045), (.005, .044), (.017, .035)], B, 10, (1,))
        rivet(m, p-Y*.016, .023, C)
    rivet(m, on(pi), .032 if large else .026, G)
    z = .746 if large else .401
    drop(m, -Z*z, .308 if large else .215, .070 if large else .055, B, n=10)
    # Coalesce fittings that do not move with the insert into the shared rim.
    if large:
        axle(m)
    else:
        for zz, direction in ((.384, -Z), (-.270, Z)):
            lathe(m, Z*zz, direction, [(-.011, .028), (.007, .034), (.019, .024),
                  (.032, .021), (.039, .024)], C, 10, (1,))
    return m


def silver_bud(m, point, direction, scale):
    """Cold-peened silver seed with a fluted belly in a double gilt collet."""
    shape = [(-.015, .021), (.008, .036), (.035, .035), (.044, .023),
             (.063, .027), (.079, .058), (.108, .072), (.145, .062),
             (.220, .020), (.251, .006)]
    lathe(m, point, direction, [(a*scale, b*scale) for a, b in shape],
          S, n=8, bands=(0, 1, 3, 4, 7), rib=.123)


def counterchain(m, hand, back):
    """Outboard of the bedside bearing. Both states use the same swivel and seed."""
    out = X*hand
    root = .515*out - .044*Y + .057*Z
    lathe(m, root, out, [(-.125, .022), (-.074, .018), (-.037, .015),
          (-.027, .031), (.014, .032), (.029, .015)], C, 8, (1, 3))
    # An ordinary drop and its reverse remain clear of the original vertical load chain.
    axis = (Z-.18*out).normalized() if back else -Z
    across = Y.cross(axis)
    pitch, wire = .110, .0085
    for i in range(3):
        tilt = radians(25) + i*pi/2
        width = across*cos(tilt)+Y*sin(tilt)
        center = root + (i+.5)*pitch*axis
        path = [center + width*(.030*x) + axis*((pitch*.5+wire)*z) for x,z in circle(12)]
        tube(m, path, wire, G if i == 1 else C, normal=axis.cross(width), n=6, loop=True)
    silver_bud(m, root + axis*(pitch*3), axis, 1)


def lunar_shell(m, back):
    """Repoussé silver crescent on the original east-west trunnions.

    The leading rim is rolled over a copper shoe. Two broad facets on the
    silver field keep a readable silhouette against the blind limestone wall.
    """
    sign = 1 if back else -1
    rows = []
    for k in range(33):
        a = 1.524*(k/16 - 1)
        s, c = sin(a), cos(a)
        outer = Vector((.311*s, 0, .057 + sign*.314*c))
        inner = Vector((.293*s, 0, .057 + sign*.182*c**1.8))
        # The shoe narrows at either horn and seats on the shoulder of the pin.
        h = .59 + .41*c
        rows.append([outer.lerp(inner, f) + Y*(depth*h) for f, depth in (
            (.00,.005), (.00,-.023), (.069,-.035), (.17,-.040),
            (.47,-.049), (.84,-.043), (.96,-.037), (1,-.025),
            (.89,.009), (.12,.009))])
    m.loft(rows, lambda i, j: S if j in (3,4,5,6) else G if j in (1,2) else C)

    # Both sleeves retain the same stops and shoulder spacing after the turn.
    for side in (-1, 1):
        lathe(m, .057*Z, X*side, [(.286,.017), (.300,.026), (.315,.028),
              (.321,.020), (.341,.015), (.361,.020), (.367,.026), (.395,.025)],
              C, 8, (1, 5))


def leaf_catch(m, hand, back):
    """A single spring catch, on the bedward pin, in its raised or locked seat."""
    to_center = hand*X
    hub = -to_center*.395 - Y*.054 + Z*.057
    # Raised follows the curve of the rim. Lowered it spans the inner sleeve.
    d = to_center if back else (Z+.115*to_center).normalized()
    lathe(m, hub, -Y, [(-.020,.017), (-.008,.025), (.006,.025), (.011,.017)],
          C, 10, (1,))
    rivet(m, hub-Y*.011, .012, S, n=7)
    leaf(m, hub+d*.009, hub+d*.105, .020, G, lift=.012, n=9)
    # A peened toe bends back to the rim or shaft. The boss does not move.
    lathe(m, hub+d*.087, Y, [(-.006,.007), (.004,.011), (.022,.009), (.045,.008)],
          C, 8)


def moon(back, hand):
    m = Metal()
    # Preserve the imported material slot order when remaking the lunar cores.
    m.mats.extend((G, C, S))
    mid, rz = .057, .305
    lunar_shell(m, back)
    if not back:
        # The high star is supported at both poles. Its lower ray dips into the lip.
        path = [(.216*sin(t), .003, mid + rz*cos(t)) for t in (tau*k/48 for k in range(48))]
        tube(m, path, .015, lambda k, j: G if j in (0, 4) else C,
             loop=True, shape=strap(1, .72))
        star(m, (0, -.004, .109), .221, .245)
    else:
        # The raised shoe now covers the upper bight. The star drops inside the
        # lower one; the two runs at the waist pass on opposite sides of the plane.
        path = []
        for k in range(64):
            t = tau*k/64
            path.append((hand*.144*sin(2*t)*(1-.206*cos(t)),
                         .038*sin(t)+.018*(1+cos(t)), mid + rz*cos(t)))
        tube(m, path, .021, lambda k, j: G if j in (0, 4) else C,
             loop=True, shape=strap(1, .52, .16), roll=pi)
        # Leave a sliver of negative space beside the horizontal rays.
        star(m, (0, -.004, -.097), .129, .154)
    leaf_catch(m, hand, back)
    # The central insert stays within the cradle's depth allowance. The historic
    # fluted counterweight projects further forward on its own outboard pivot.
    assert all(abs(p[1]) < .10 for p in m.v)
    counterchain(m, hand, back)
    return m


def oath(back, hand):
    m = Metal()
    # The same stem, head and three bearing points accept either the three petals
    # of the nave seal or a single ribbon which returns through its own crossings.
    trim = lambda k, j: G if j in (0, 2, 4, 6) else C
    if not back:
        for k in range(3):
            t = k*tau/3
            u = Vector((.684*sin(t), 0, cos(t)))
            v = Vector((.684*cos(t), 0, -sin(t)))
            path = [(u*(.358+.248*cos(q)) + v*(.196*sin(q)*(1-.212*cos(q))))
                    for q in (i*tau/40 for i in range(40))]
            if k:
                for point in path:
                    point.z *= .91
            tube(m, path, .031, trim, shape=strap(1, .58), loop=True)
        # Separate petal feet disappear inside the hub. No coincident copper faces.
        lathe(m, (0, 0, 0), -Y, [(-.037, .079), (-.021, .105), (.018, .105),
              (.031, .098), (.043, .087), (.063, .068)], C, 20, (2,))
    else:
        path = []
        for i in range(108):
            t = i*tau/108
            height = .202*(2*cos(2*t)+cos(t))
            path.append((hand*.133*(2*sin(2*t)-sin(t)), .078*sin(3*t),
                         height*(1-.09*min(1, max(0, -height/.16)))))
        tube(m, path, .036, trim, shape=strap(1, .55), loop=True,
             roll=lambda t: hand*.52*sin(3*tau*t))
    # The openwork plumb inside the frame and the separate cord use the same visual cue.
    base = -.578 if back else -.367
    drop(m, Vector((0, .110, base)), .211, .044, C, axis=Z if back else -Z, n=10)
    z = -.095 if back else 0
    lathe(m, Z*z, -Y, [(-.128, .023), (-.103, .031), (.075, .028), (.09, .031)], C, 10)
    seal(m, (0, -.089, z), 1.56)
    votive_cord(m, hand, back)
    return m


def axle(m):
    """Fixed rear axle and sockets for the three petals and their returning knot."""
    lathe(m, (0, .110, 0), Z, [(-.715, .017), (-.617, .014), (.60, .014), (.715, .017)], C, 8)
    for h in (-1, 1):
        lathe(m, Z*(h*.699), Y, [(-.027, .036), (.052, .032), (.112, .026), (.13, .019)], C, 8, (0,))
        lathe(m, Z*(h*.717), -Z*h, [(-.006, .042), (.042, .054), (.059, .051),
              (.081, .036), (.119, .025)], C, 10, (1,))
        d = Vector((h*.76, 0, -.65)).normalized()
        lathe(m, d*.425, d, [(0, .018), (.034, .031), (.055, .029), (.098, .022)], C, 8, (1,))


def drape_span(p, q, n, a=.82):
    """Catenary from p to q for a uniform cord under horizontal tension a*w."""
    span = q.x-p.x
    center = span/2 - a*asinh((q.z-p.z)/(2*a*sinh(span/(2*a))))
    offset = cosh(center/a)
    return [Vector((p.x+x, p.y, p.z + a*(cosh((x-center)/a)-offset)))
            for x in (span*i/n for i in range(n+1))]


def oath_paths():
    """In local coordinates +x is outboard. Keep the cable length, not just the endpoints."""
    start, stop = Vector((.510, -.087, 0)), Vector((1.450, -.087, .700))
    # The captive drop hangs from the front strand. The return passes 108 mm behind it.
    seat = Vector((1.022, -.145, -.020))
    loop = bezier(start, (.67, -.109, -.148), (.84, -.14, -.020), seat, 8)
    for a,b,q in (
        ((1.132,-.145,-.020), (1.212,-.130,-.095), (1.212,-.100,-.194)),
        ((1.212,-.075,-.294), (1.131,-.075,-.365), (1.030,-.074,-.365)),
        ((.930,-.074,-.365), (.867,-.065,-.301), (.867,-.052,-.236)),
        ((.867,-.046,-.130), (.996,-.039,-.050), (1.022,-.037,-.020)),
        ((1.174,-.040,.157), (1.372,-.082,.455), stop)):
        loop += bezier(loop[-1], a,b,q,6)[1:]
    def length(path):
        return sum((q-p).length for p,q in zip(path, path[1:]))
    target = length(loop)
    # A hanging weight breaks the catenary into two spans of equal horizontal tension.
    lo, hi = .5, .9
    for _ in range(18):
        depth = (lo+hi)*.5
        weight = Vector((.85, start.y, -depth))
        left, right = drape_span(start, weight, 6), drape_span(weight, stop, 10)
        if length(left)+length(right) < target:
            lo = depth
        else:
            hi = depth
    assert abs(length(left)+length(right)-target) < .00001
    return (left, right), weight, loop, seat


def votive_cord(m, hand, back):
    spans, weight, loop, seat = oath_paths()
    def local(p):
        return Vector((-hand*p.x, p.y, p.z))
    for point in (loop[0], loop[-1]):
        lathe(m, local(point), -Y, [(-.074,.026), (-.025,.023), (-.014,.038),
              (.011,.038), (.025,.024)], C, 8, (2,))
    for path in ((loop,) if back else spans):
        # Squared gilt strand in a wound copper cable catches the grazing nave light.
        tube(m, [local(p) for p in path], .0175, lambda k,j: G if j in (1,4) else C,
             n=6, roll=pi*2 if back else pi)
    silver_bud(m, local(seat if back else weight), -Z, 1.07)



def _check(objects):
    # Validate the delivered topology after Blender's own tessellation as well as on the cage.
    stats = Counter()
    for obj in objects:
        name, me = obj.name, obj.data
        room, state, part = name.split('_', 2)
        assert room in ('R01', 'R06') and state in ('A', 'B', 'S') and part
        assert len(name.encode('ascii')) <= 55 and obj.type == 'MESH' and obj.parent is None
        assert not obj.modifiers and min(obj.scale) > 0 and obj.matrix_world.determinant() > .99
        assert 0 < len(me.materials) <= 4 and all(m.name in PALETTE for m in me.materials)
        if room == 'R01' and state in ('A', 'B'):
            assert tuple(mat.name for mat in me.materials) == (G, C, S), name
        assert me.polygons and all(p.normal.length > .999 and p.area > 1e-10 and
                                   p.material_index < len(me.materials) for p in me.polygons), name
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        for f in me.loop_triangles:
            assert f.area > 1e-10 and f.normal.length > .999, name
            assert f.normal.dot(me.polygons[f.polygon_index].normal) > 0, name
            i, j, k = f.loops
            assert abs((uv[j].uv - uv[i].uv).cross(uv[k].uv - uv[i].uv)) > 1e-10, name
        for vert in me.vertices:
            x, y, z = obj.matrix_world @ vert.co
            if room == 'R01':
                assert 1.58 < abs(x) < 2.66 and -2.09 < y < -.99 and 15.20 < z < 17.70, (name, x, y, z)
            else:
                assert 2.46 < abs(x) < 5.02 and -105.20 < y < -104.76 and 10.38 < z < 13.04, (name, x, y, z)
        stats[room, state] += len(me.loop_triangles)
    assert len(objects) == 20 and len(stats) == 6
    total = sum(stats.values())
    print('VOTIVES', sorted(stats.items()), 'triangles', total, 'objects', len(objects))
    assert 0 < total <= 55000, total
    for room in ('R01', 'R06'):
        for state in ('A', 'B'):
            shown = [o for o in objects if o.name[:3] == room and o.name[4] in ('S', state)]
            assert len(shown) == 8 and sum(len(o.material_slots) for o in shown) <= 20, room


def build():
    """Entry point for the V0.2 environment assembler. Does not open, clear or save a scene."""
    objects, cache = [], {}
    for large, room in ((False, 'R01'), (True, 'R06')):
        for hand, side in ((-1, 'West'), (1, 'East')):
            if large:
                origin = (3.25*hand, -105, 11.48)
                yaw = pi
            else:
                origin = (hand*7.05*sin(ANGLE), -8.5+7.05*cos(ANGLE), 15.84)
                yaw = -hand*ANGLE
            def mount(group, part, make, unique=False):
                name = room+'_'+group+'_'+part+side
                key = room+'_'+part+(side if unique else '')
                if key not in cache:
                    cache[key] = make().mesh('Votive_'+key)
                obj = bpy.data.objects.new(name, cache[key])
                assert obj.name == name, name
                bpy.context.scene.collection.objects.link(obj)
                obj.matrix_world = Matrix.Translation(origin) @ Matrix.Rotation(yaw, 4, 'Z')
                objects.append(obj)

            mount('S', 'Cantilever', lambda: bracket(large, hand), large)
            mount('S', 'SwivelChain', lambda: hanger(large))
            mount('S', 'VesperWings' if large else 'MoonCradle', lambda: frame(large))
            if large:
                mount('A', 'OathTrefoil', lambda: oath(False, hand), True)
                mount('B', 'OathKnot', lambda: oath(True, hand), True)
            else:
                mount('A', 'PolarStar', lambda: moon(False, hand), True)
                mount('B', 'BoundStar', lambda: moon(True, hand), True)
    bpy.context.view_layer.update()
    _check(objects)
