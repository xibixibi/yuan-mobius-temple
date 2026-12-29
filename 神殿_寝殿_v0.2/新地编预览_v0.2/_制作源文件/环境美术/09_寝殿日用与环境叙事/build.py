"""R01 · daily instruction. Metres. Only build() changes the Blender scene.

Joinery is laid out in the original furniture frames. +Y is the seated reader's
sight line and the cupboard's back. All ornament, pages and wax are geometry.
"""
from math import cos, sin, pi, tau, sqrt, hypot, radians, isfinite
from pathlib import Path
import json
import bpy
import bmesh
from mathutils import Matrix, Vector

# Disable the entire revision together to restore the B04 meshes and slots.
DAILY_CARE = True
AISLE_BINDING = DAILY_CARE and True  # False restores the B05b cabinet
ROOT = Path(__file__).resolve().parent
I = Matrix.Identity(4)
V = Vector
X, Y, Z = (V(p) for p in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
T = lambda *p: Matrix.Translation(p)
R = lambda a: Matrix.Rotation(radians(a), 4, 'Z')
RX = lambda a: Matrix.Rotation(radians(a), 4, 'X')
RY = lambda a: Matrix.Rotation(radians(a), 4, 'Y')
DESK = T(5.25, -11.2, 13) @ R(-63)
CHAIR = DESK @ T(0, -.72, 0) @ R(-3)
PRESS = T(-5.75, -10.9, 13) @ R(62)
STAND = T(-5.02, -8.49, 13) @ R(48)
FRONT = RX(90)  # an XY motif becomes an XZ relief projecting towards the viewer
BOTH = (-1, 1)
# Swatches only for the unshaded modelling view. Never change shared materials.
SWATCH = dict(Oak='70412c', Walnut='47271e', Ebony='271b1c', Honey='a56a3d',
              Leather='834637', Gilt='be9350', Bronze='715141', Patina='45635d', Brass='ac7941', Copper='ac5938', Silver='d7c9bd',
              Iron='362f35', Wine='6f182c', Indigo='243755', Pearl='e9ddbf',
              Parchment='d7b780', Linen='b8a37e', Ink='251e27', Wax='f6d99e',
              Flame='fff1bb', Cord='a77b4e')


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        h = SWATCH[name]
        m.diffuse_color = [pow(int(h[i:i+2], 16)/255., 2.2) for i in (0, 2, 4)] + [1.]
    return m


class Part:
    """One renderer, closed shells batched by material, no scene operators."""
    def __init__(self, name, frame):
        self.name = 'R01_C_' + name
        self.frame = frame
        self.v, self.f, self.mi, self.slots = [], [], [], []

    def loft(self, material, M, rows, loop=False):
        if material not in self.slots:
            self.slots.append(material)
        index = self.slots.index(material)
        rings = []
        for row in rows:
            start = len(self.v)
            self.v.extend(M @ V(p) for p in row)
            rings.append(list(range(start, len(self.v))))
        n = len(rings[0])
        start = len(self.f)
        for a, b in zip(rings, rings[1:] + (rings[:1] if loop else [])):
            assert n == len(b)
            self.f.extend((a[i-1], a[i], b[i], b[i-1]) for i in range(n))
        if not loop:
            self.f.extend([rings[0][::-1], rings[-1]])
        self.mi.extend([index] * (len(self.f) - start))

    def finish(self):
        name = self.name
        assert len(name.encode('ascii')) <= 55 and not bpy.data.objects.get(name), name
        assert self.f and 1 <= len(self.slots) <= 8 and set(self.slots) <= SWATCH.keys(), (name, self.slots)
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n in self.slots:
            me.materials.append(mat(n))
        me.polygons.foreach_set('material_index', self.mi)
        assert not me.validate(verbose=True), name
        bm = bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), name
        # Each island is independently closed. A reflected motif has reverse
        # winding, so use signed volume, also for thin concave pierced profiles.
        for seed in bm.faces:
            if seed.tag:
                continue
            seed.tag = True
            island = [seed]
            for face in island:
                for e in face.edges:
                    for f in e.link_faces:
                        if not f.tag:
                            f.tag = True
                            island.append(f)
            o = seed.verts[0].co
            volume6 = 0.
            for f in island:
                v = [u.co - o for u in f.verts]
                volume6 += sum(v[0].dot(v[i-1].cross(v[i])) for i in range(2, len(v)))
            assert abs(volume6) > 1e-13, (name, tuple(o), volume6)
            if volume6 < 0:
                for f in island:
                    f.normal_flip()
        bm.normal_update()
        for e in bm.edges:
            a, b = e.link_faces
            # A broad flat stile stays flat beside a small bevel. The swept
            # curves keep their smooth radial normals.
            angle = e.calc_face_angle()
            e.smooth = angle < radians(48)
            if angle > radians(25) and (len(a.verts) > 4 or len(b.verts) > 4 or
                    max(a.calc_area(), b.calc_area()) > 9*min(a.calc_area(), b.calc_area())):
                e.smooth = False
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        me.update()
        obj = bpy.data.objects.new(name, me)
        obj.matrix_world = self.frame
        bpy.context.scene.collection.objects.link(obj)
        return obj


def circle(n, phase=0.):
    return [(cos(tau*i/n + phase), sin(tau*i/n + phase)) for i in range(n)]


def turn(g, m, M, profile, n=16, loop=False):
    # Nonzero outer and inner radii. Plain caps are single planar faces.
    cs = circle(n, pi/n)
    g.loft(m, M, [[(x*r, y*r, z) for x, y in cs] for r, z in profile], loop)


def stud(g, m, M, r, n=8):
    turn(g, m, M, [(r, -.18*r), (r, .18*r), (.79*r, .56*r), (.35*r, .72*r)], n)


def rect(w, d, r, k=1):
    # A pair of radii can round the back of a desk more than the drawer edge.
    if isinstance(r, tuple):
        return rect(w, d, r[0], k)[:2*(k+1)] + rect(w, d, r[1], k)[2*(k+1):]
    if r <= 0:
        return [(-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2)]
    assert 2*r <= min(w, d) + 1e-7, (w, d, r)
    return [(sx*(w/2-r) + r*cos((i+j/k)*pi/2),
             sy*(d/2-r) + r*sin((i+j/k)*pi/2))
            for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for j in range(k+1)]


def mould(g, m, M, w, d, r, profile, k=2, loop=False):
    def inset(r, b):
        if isinstance(r, tuple):
            return tuple(inset(a,b) for a in r)
        return max(r*.18, r-b)
    g.loft(m, M, [[(x, y, z) for x, y in rect(w - 2*b, d - 2*b, inset(r,b), k)]
                  for b, z in profile], loop)


def block(g, m, M, w, d, h, b=.002, r=None, k=1):
    # Base at z=0. Corner and edge radii can differ.
    if not b:
        g.loft(m, M, [[(x, y, z) for x, y in rect(w, d, 0)] for z in (0, h)])
        return
    assert h > 2*b and min(w, d) > 2.1*b, (w, d, h, b)
    mould(g, m, M, w, d, r or b*1.28, [(b, 0), (0, b), (0, h-b), (b, h)], k)


def panel(g, m, M, w, d, rim, height, corner=.014, k=2):
    # Mitred bolection moulding around a real opening.
    mould(g, m, M, w, d, corner,
          [(0, 0), (0, height*.41), (rim*.26, height), (rim*.55, height),
           (rim, height*.28), (rim, 0)], k, True)


def poly(g, m, M, points, dz):
    g.loft(m, M, [[(x, y, z) for x, y in points] for z in (0, dz)])


def line(g, m, M, points, r, n=7, normal=Z, closed=False, depth=1.):
    """Sweep a round bead, including tapered carving and wrought wire."""
    path = [V(p) for p in points]
    rs = [r]*len(path) if isinstance(r, (float, int)) else r
    assert len(rs) == len(path)
    rows = []
    cs = circle(n)
    for i, p in enumerate(path):
        a = path[i-1] if i or closed else p
        b = path[(i+1) % len(path)] if closed or i+1 < len(path) else p
        t = (b-p).normalized() + (p-a).normalized()
        u = t.cross(normal).normalized()
        v = u.cross(t).normalized()
        assert v.length > .95
        rows.append([p + rs[i]*(u*x+v*(depth*y)) for x, y in cs])
    g.loft(m, M, rows, closed)


def bead(g, m, M, radius, r, steps=24, n=6):
    line(g, m, M, [(radius*x, radius*y, 0) for x, y in circle(steps)], r, n, closed=True)


def bez(path, steps):
    a, b, c, d = (V(q) for q in path)
    return [a*(1-u)**3 + b*(3*u*(1-u)**2) + c*(3*u*u*(1-u)) + d*u**3
            for u in (i/steps for i in range(steps+1))]


def leaf(g, m, M, w, h, rise, bend=0.):
    # A veined, folded leaf. The keel catches light from either side.
    rows = []
    for t, s in ((0, .07), (.19, .59), (.47, 1), (.69, .82), (.88, .39), (1, .035)):
        x, y, z = bend*t*t, h*t, rise*(.04 + .26*sin(pi*t))
        a = .5*w*s
        rows.append([(x-a, y, z), (x-.56*a, y, z+rise*s*.35),
                     (x, y, z+rise*s), (x+.62*a, y, z+rise*s*.31),
                     (x+a, y, z), (x, y, -.001)])
    g.loft(m, M, rows)


def flower(g, m, M, size, count=6, core='Brass'):
    for i in range(count):
        leaf(g, m, M @ R(360*i/count), size*.49, size, .17*size, .09*size)
    stud(g, core, M @ T(0, 0, size*.11), .206*size, 10)


def lancet(g, m, M, x, z, half, shoulder, rise, radius, n=7):
    pts = [V((x-half, z, 0))]
    for side in BOTH:
        arc = bez([(x+side*half, shoulder, 0), (x+side*half, shoulder+.46*rise, 0),
                   (x+side*.34*half, shoulder+.73*rise, 0), (x, shoulder+rise, 0)], 9)
        pts.extend(arc if side == -1 else arc[-2::-1])
    pts.append(V((x+half, z, 0)))
    line(g, m, M, pts, radius, n)


def foil(g, m, M, r, gauge, lobes=4):
    path = []
    for x, y in circle(lobes*12):
        t = len(path)*tau/(lobes*12)
        a = r*(.605+.395*sqrt(.05+.95*(.5+.5*cos(lobes*t))))
        path.append((x*a, y*a, 0))
    line(g, m, M, path, gauge, 7, closed=True)


def pull(g, M, radius):
    # Drop ring with a real saddle and two feet fixed to the plate.
    r = radius
    bead(g, 'Brass', M @ T(0, -r, .47*r), r, .129*r, 24, 8)
    for s in BOTH:
        turn(g, 'Bronze', M @ T(s*.45*r, -.06*r, 0),
             [(.21*r, 0), (.17*r, .31*r), (.152*r, .47*r)], 10)
    turn(g, 'Brass', M @ T(-.59*r, -.056*r, .47*r) @ RY(90),
         [(.215*r, 0), (.205*r, .13*r), (.162*r, .22*r), (.166*r, .96*r),
          (.205*r, 1.05*r), (.21*r, 1.18*r)], 10)


def desk(parts):
    wood = Part('WritingTable', DESK)
    fine = wood
    parts.append(wood)
    if DAILY_CARE:
        wood.slots.extend(['Walnut','Honey','Oak','Brass','Bronze','Wine'])
        touched_top(wood,True)
    else:
        mould(wood, 'Walnut', I, 1.6, .8, (.238, .076),
              [(.042, .687), (.033, .69), (.033, .701), (.029, .706),
               (.018, .71), (.010, .716), (.010, .727), (.003, .731), (0, .738),
               (0, .751), (.003, .757), (.009, .76)], 10)
    mould(wood, 'Honey', I, 1.584, .784, (.23, .068), [(.003, .721), (0, .723),
          (0, .727), (.003, .729)], 10)
    panel(fine, 'Walnut', T(0, 0, .759), 1.54, .741, .007, .002, (.208, .046), 10)
    panel(fine, 'Honey', T(0, 0, .759), 1.51, .712, .003, .002, (.193, .031), 10)
    if not DAILY_CARE:
        rub_table_edge(wood)
    # Sled feet deliberately stop short of the low stone sill of the niche.
    for s in BOTH:
        F = T(s*.483, -.027, 0)
        mould(wood, 'Walnut', F, .139, .607, .037, [(.013, .005), (0, .017),
              (0, .042), (.005, .049), (.017, .056), (.022, .072)], 3)
        for t in BOTH:
            P = F @ T(0, t*.224, 0)
            block(wood, 'Walnut', P @ T(0, 0, -.005), .124, .123, .028, .005, .027, 2)
            block(wood, 'Oak', P @ T(0, 0, .066), .101, .11, .098, .007, .014, 2)
            turn(wood, 'Walnut', P, [(.056, .155), (.062, .164), (.062, .179),
                 (.053, .186), (.043, .19), (.044, .204), (.056, .214), (.061, .227),
                 (.061, .244), (.052, .268), (.041, .292), (.036, .321), (.033, .366),
                 (.035, .411), (.042, .465), (.049, .48), (.048, .49), (.036, .501),
                 (.042, .51), (.052, .518), (.057, .532), (.057, .556)], 18)
            for z, r in ((.19, .047), (.494, .043)):
                turn(fine, 'Brass', P, [(r-.004, z-.004), (r+.002, z), (r+.002, z+.005),
                                       (r-.004, z+.009)], 16)
            for i in range(8):
                M = P @ R(45*i)
                line(fine, 'Oak', M, [(0, -.051, .264), (0, -.042, .288), (0, -.036, .321),
                     (0, -.033, .366), (0, -.035, .411), (0, -.041, .46), (0, -.046, .477)],
                     [.002, .0055, .006, .006, .006, .005, .002], 6, Y)
            block(wood, 'Oak', P @ T(0, 0, .541), .113, .113, .052, .006)
        block(wood, 'Oak', F @ T(0, 0, .545), .118, .582, .049, .007)
        # Mortised side stretchers and paired pierced corbels.
        block(wood, 'Oak', F @ T(0, 0, .087), .054, .42, .061, .005)
        for t in BOTH:
            Q = F @ T(s*.05, 0, 0) @ R(90*s) @ FRONT
            a = t*s
            path = [(a*x, z) for x, z in ((.19, .535), (.19, .397), (.185, .43),
                     (.17, .47), (.148, .49), (.127, .495), (.113, .506), (.11, .517),
                     (.082, .535), (.034, .546), (0, .548), (0, .56), (.19, .56))]
            poly(wood, 'Walnut', Q @ T(0, 0, -.064), path[1:], .035)
            line(fine, 'Oak', Q @ T(0, 0, -.03), [(x, z, 0) for x, z in path[2:-2]], .005)
        # Shallow drawers flank an unobstructed knee well.
        x = .552*s
        block(wood, 'Walnut', T(x, -.038, .584), .345, .545, .112, .004)
        D = T(x, -.309, .637) @ FRONT
        block(wood, 'Oak', D, .337, .102, .023, .004, .01)
        panel(fine, 'Walnut', D @ T(0, 0, .021), .318, .085, .012, .009)
        block(fine, 'Bronze', D @ T(0, .009, .022), .067, .032, .005, .001, .015, 4)
        pull(fine, D @ T(0, .012, .026), .021)
        for t in BOTH:
            stud(fine, 'Brass', D @ T(t*.026, .009, .027), .003)
    for y in (-.302, .265):
        block(wood, 'Walnut', T(0, y, .649), .8, .036, .052, .005)
        block(wood, 'Oak', T(0, y, .644), .76, .04, .012, .003)
    # Removable carpeted footboard hooks over the two base rails.
    block(wood, 'Walnut', T(0, .155, .093), 1.116, .06, .064, .005)
    for s in BOTH:
        block(wood, 'Oak', T(.54*s, .155, .069), .015, .033, .113, .003)
        block(wood, 'Oak', T(.432*s, -.152, .038), .058, .245, .04, .004)
        block(wood, 'Walnut', T(.413*s, -.153, -.005), .052, .2, .054, .006)
    block(wood, 'Walnut', T(0, -.152, .066), .866, .244, .027, .005, .02, 2)
    block(wood, 'Wine', T(0, -.152, .092), .749, .222, .012, .004, .018, 2)
    panel(fine, 'Honey', T(0, -.152, .103), .709, .196, .005, .002, .013)
    for s in BOTH:
        for t in BOTH:
            stud(fine, 'Bronze', T(s*.401, -.152+t*.088, .092), .008)


def chair(parts):
    seat = Part('ReadingChair', CHAIR)
    tracery = fine = seat
    parts.append(seat)
    for s in BOTH:
        # Rear legs continue into slightly reclined stiles.
        F = T(s*.219, -.195, 0)
        seat.loft('Walnut', F, [[(x, y+dy, z) for x, y in rect(w, d, .008, 2)]
                   for z, dy, w, d in [(-.005, -.013, .048, .052), (.019, -.013, .055, .057),
                   (.23, -.003, .042, .049), (.397, 0, .061, .066), (.493, 0, .058, .061),
                   (.81, -.028, .052, .056), (1.075, -.051, .057, .057),
                   (1.105, -.054, .062, .063)]])
        P = T(s*.219, .186, 0)
        turn(seat, 'Walnut', P, [(.026, -.005), (.031, .004), (.031, .018), (.021, .026),
             (.018, .057), (.023, .096), (.027, .107), (.027, .17), (.022, .18),
             (.021, .2), (.029, .217), (.031, .23), (.028, .248), (.022, .261),
             (.02, .284), (.023, .303), (.031, .312), (.034, .339), (.03, .36)], 14)
        block(seat, 'Oak', P @ T(0, 0, .336), .061, .061, .086, .006)
        block(seat, 'Walnut', T(.219*s, -.005, .344), .04, .378, .071, .005)
        block(seat, 'Oak', T(.219*s, -.006, .121), .031, .374, .041, .004)
        for t in BOTH:
            stud(fine, 'Brass', T((.249 if t>0 else .247)*s, .192*t-.006, .37) @ RY(s*90), .006)
        Q = F @ T(0, -.054, 1.098)
        block(seat, 'Oak', Q, .076, .076, .03, .005)
        turn(tracery, 'Walnut', Q, [(.029, .026), (.032, .04), (.019, .053),
             (.02, .062), (.03, .074), (.027, .09), (.019, .104), (.005, .129)], 16)
        bead(fine, 'Brass', Q @ T(0, 0, .057), .02, .004, 16)
    for t in BOTH:
        block(seat, 'Walnut', T(0, t*.186-.005, .34), .413, .043, .072, .006)
    block(seat, 'Oak', T(0, -.02, .129), .438, .03, .034, .004)
    mould(seat, 'Oak', T(0, .012, 0), .517, .45, .032, [(.016, .397), (0, .409),
          (0, .422), (.006, .429)], 4)
    # Cambered cushion with a depressed centre, rolled edge and sewn piping.
    F = T(0, .03, 0)
    pad = []
    for w, d, z, r, shift, dent in [
            (.45,.37,.423,.026,0,0),(.476,.391,.434,.032,0,0),(.479,.393,.447,.035,0,0),
            (.473,.389,.46,.04,0,.25),(.456,.372,.472,.052,0,.37),(.417,.331,.478,.068,0,.65),
            (.363,.279,.476,.083,.009,.9),(.312,.223,.469,.084,.023,1.),
            (.247,.182,.46,.077,.047,.83),(.177,.13,.455,.059,.058,.45),
            (.109,.087,.451,.039,.068,.15),(.073,.061,.449,.028,.071,0)]:
        ring=[]
        for j,(x,y) in enumerate(rect(w,d,r,6)):
            # The pressure hollow pulls the near seam rightward. Folds
            # die out where the fabric is in full contact with the filling.
            wave=.0018*sin(31*x+26*y)*cos(28*y)
            tension=.0033*sin(j*2.75+shift*51)+.002*cos(j*1.39+shift*19)
            ring.append((x+shift,y-.34*shift,z+wave+dent*(tension-.044*x)))
        pad.append(ring)
    seat.loft('Wine', F, pad)
    for j in range(8):
        a = .015+j*.015
        line(fine,'Honey',F,[(a,.196,.448),(a+.003,.199,.449),(a+.006,.195,.452)],
             .0012,5,Y)
    for x,h in ((.118,.010),(.16,.016),(.199,.006)):
        line(fine,'Honey',F,[(x,.206,.411),(x+.003,.207,.413),(x+h,.206,.417)],
             [.001,.002,.001],5,Y)
    line(fine, 'Leather', F, [(x, y, .448+.0019*sin(31*x+26*y)*cos(28*y))
         for x, y in rect(.479, .393, .035, 7)], .0035, 7, closed=True)
    for s in BOTH:
        for j in range(8):
            stud(fine, 'Brass', F @ T(s*.238, .039*(j-3.5), .438) @ RY(90*s), .004)
    for j in range(10):
        stud(fine, 'Brass', F @ T(.042*(j-4.5), .196, .438) @ RX(-90), .004)
    # Back panel follows the stiles. Carved open on BOTH sides.
    M = T(0, -.195, .484) @ RX(95)
    block(seat, 'Walnut', M @ T(0, .086, -.021), .414, .082, .042, .007)
    block(seat, 'Oak', M @ T(0, .12, -.026), .413, .022, .052, .004)
    block(seat, 'Walnut', M @ T(0, .518, -.023), .413, .048, .046, .005)
    for s in BOTH:
        lancet(tracery, 'Oak', M, s*.092, .115, .09, .309, .13, .014, 9)
        lancet(tracery, 'Walnut', M, s*.092, .12, .066, .303, .099, .009)
        line(tracery, 'Walnut', M, bez([(s*.182, .331, 0), (s*.184, .418, 0),
             (s*.125, .453, 0), (s*.072, .498, 0)], 9), .012)
        line(fine, 'Honey', M @ T(0, 0, .021*s), [(-.197, .084, 0), (.197, .084, 0)], .003)
    bead(tracery, 'Walnut', M @ T(0, .454, 0), .06, .014, 28, 8)
    foil(tracery, 'Oak', M @ T(0, .454, 0), .045, .0065)
    # Sawn crest, edges modelled as swept beads, relief repeated on the room side.
    crown = [(x*.202, .579+.092*(1-x*x)**2) for x in (j/12 for j in range(-12, 13))]
    poly(seat, 'Walnut', M @ T(0, 0, -.016), [(-.202, .531), (.202, .531)]+crown[::-1], .032)
    line(tracery, 'Oak', M, [(x, y, 0) for x, y in crown], .021, 10)
    for s in BOTH:
        Q = M @ (I if s == 1 else RY(180)) @ T(0, 0, .016)
        flower(fine, 'Oak', Q @ T(0, .593, 0), .048, 7)
        for t in BOTH:
            for i in range(3):
                leaf(fine, 'Oak', Q @ T(t*(.037+i*.034), .55, 0) @ R(-t*(38+i*9)),
                     .025-i*.003, .083-i*.016, .007, t*.005)
        line(fine, 'Honey', Q, [(x, y-.012, 0) for x, y in crown], .0035, 6)


def folds(g, M, count, width, height):
    """Linenfold carved into a solid rail. Turned-over tips in staggered relief."""
    # Separate the two crests. Start the remaining non-planar face at
    # the back corner to keep the cap triangulation clear of the valley.
    tip = ((2, 3, 4), (6, 7, 8), (12, 0, 1, 2, 4, 5, 6, 8, 9, 10, 11))
    pitch = width/count
    for i in range(count):
        F = M @ T(pitch*(i+.5-count*.5), 0, 0)
        rows = []
        for side, stations in ((-1, ((0, .55), (.019, .92), (.049, 1.))),
                               (1, ((.049, 1.), (.019, .92), (0, .55)))):
            row = []
            for u, relief in ((-.49, .004), (-.44, .012), (-.29, .022), (-.17, .023),
                              (-.06, .012), (0, .007), (.06, .012), (.17, .023),
                              (.29, .022), (.44, .012), (.49, .004)):
                row.append((u, relief))
            for margin, k in stations:
                top = height*.5-margin
                rows.append([(pitch*u, side*(top - (1-k)*abs(u)*.066), z*k) for u, z in row]
                            + [(.49*pitch, side*(top-.014), -.003),
                               (-.49*pitch, side*(top-.014), -.003)])
        g.loft('Oak', F, rows)
        low, high = g.f[-2:]
        low = low[::-1]  # Read both rings in profile order, wind the lower cap back.
        g.f[-2:] = ([tuple(low[j] for j in face[::-1]) for face in tip]
                    + [tuple(high[j] for j in face) for face in tip])
        g.mi.extend([g.mi[-1]] * (2*len(tip)-2))


def wardrobe_swing(side):
    """Static, around the original pin centre. Sight of the sash survives."""
    pivot = T(.785*side, -.285, 0)
    return pivot @ R(-33 if side < 0 else 111) @ pivot.inverted()


def cab_tack(g, metal, F, r):
    # Small clenched tack heads. The shank stays below the wood surface.
    turn(g, metal, F, [(r,-.19*r),(.87*r,.41*r),(.37*r,.65*r)], 6)


def hinge(g, M, swing):
    # Three interleaved knuckles on a common vertical pin. A forged split tail
    # follows each rail. Local X runs from the pin inwards across the door.
    shape = [(.006, .026), (.049, .026), (.061, .017), (.164, .012),
             (.185, .02), (.196, .033), (.216, .032), (.206, .019),
             (.193, .013), (.211, .01), (.236, .015), (.265, 0)]
    # Only the long leaf and its fasteners move. Short leaf and pin stay
    # mortised to the front stile. The three sleeves are concentric.
    leaf_frame = swing @ M
    if M.translation.z < .4:
        leaf_frame = leaf_frame @ Matrix.Diagonal((1, .56, 1, 1))
    poly(g, 'Bronze', leaf_frame, shape+[(x, -y) for x, y in shape[-2::-1]], .009)
    block(g, 'Bronze', M @ T(-.03, 0, -.001), .05, .079, .011, .002, .009)
    P = M @ T(0, 0, .012) @ RX(-90)
    # Turned knuckle assembly. Recess the patina in the two bearing
    # joints. The lip of the rotating centre sleeve has polished bright.
    start = len(g.mi)
    turn(g, 'Bronze', P, [(.005,-.054),(.011,-.05),(.012,-.046),(.013,-.043),
          (.013,-.018),(.009,-.016),(.013,-.014),(.013,.013),(.009,.016),
          (.013,.018),(.013,.044),(.011,.05),(.005,.054)], 12)
    if 'Patina' not in g.slots:
        g.slots.append('Patina')
    for band,mat in ((0,'Brass'),(5,'Brass'),(7,'Patina'),(11,'Brass')):
        off=start+band*12
        g.mi[off:off+12]=[g.slots.index(mat)]*12
    for t in BOTH:
        cab_tack(g, 'Brass', M @ T(-.036, t*.025, .01), .005)
    for x, radius in ((.034, .007), (.103, .005), (.193, .006)):
        cab_tack(g, 'Brass', leaf_frame @ T(x, 0, .009), radius)
    # Rubbed trailing edge and settled dust on the lower shoulder.
    poly(g,'Brass',leaf_frame,[(.014,.023),(.049,.023),(.058,.016),
            (.114,.012),(.057,.013),(.045,.02)],.0096)
    poly(g,'Patina',leaf_frame,[(.027,-.022),(.045,-.018),(.077,-.014),
            (.055,-.013),(.042,-.011)],.00955)
    # Deposits stop at the opening seam. The polished end of each stroke
    # catches light above the dull feather of dust left against the stile.
    z=M.translation.z
    poly(g,'Honey',M @ T(0,0,.0003),[(-.049,-.04),(-.031,-.044),
         (-.014,-.041),(-.011,-.038),(-.037,-.038)],.0026)
    poly(g,'Honey',leaf_frame @ T(0,0,.0002),[(.018,-.025),
         (.023,-.030-.002*cos(z*12)),(.047,-.029),(.067,-.016),(.046,-.024)],.0028)


def handled_pull(g, F, side):
    """A forged drop with a shallow return towards the fingers at its foot."""
    r = .037
    n,k = (52,14) if side<0 else (44,12)
    def centre(a):
        fall=.5+.5*cos(a)
        u=min(1.,fall/.16)
        out=u*u*(3-2*u)*(.020*fall+side*.020*sin(a)*fall**.72*(.50+.50*sin(a)**2))
        return V((r*sin(a),-r-r*cos(a),.01739+out))
    rows=[]
    bias=round(.26*n/tau)*tau/n
    half=3 if k==14 else 2
    span=round(1.09*n/tau)*tau/n
    for i in range(n):
        a=tau*i/n
        d=(a+side*bias+pi)%tau-pi
        load=(.5+.5*cos(a))**3
        w=.00489+(.0038+.0002*cos(3*a+.46))*load
        press=max(0.,1-(d/1.08)**2)**2
        radial=V((sin(a),-cos(a),0))
        tangent=centre(a+.002)-centre(a-.002)
        out=radial.cross(tangent).normalized()
        row=[]
        # Taper the working face to two slivers without clipping the profile.
        tip=max(0.,1-((abs(d)-span)/.79)**2)**2
        for j in range(k):
            q=tau*((j-4+k//2)%k-k//2)/k
            pinch=min(abs(q),2*half*(pi-abs(q))/(k-2*half))
            q-=.91*tip*(pinch if q>=0 else -pinch)
            u=1.96+q+.17*sin(3*d)+.14*press*sin(q)
            wear=.49*press*max(0.,cos(u-2.03)-.61)
            row.append(centre(a)+radial*w*(cos(u)-wear*cos(2.03))
                       +out*w*(sin(u)-wear*sin(2.03))*(1-.09*load))
        rows.append(row)
    start=len(g.mi)
    g.loft('Bronze',F,rows,True)
    for i in range(n):
        a=tau*(i+.5)/n
        d=(a+side*bias+pi)%tau-pi
        for j in range(k):
            q=tau*(j-4.5)/k
            if abs(d)<span and abs(j-4.5)<half:
                g.mi[start+i*k+j]=g.slots.index('Brass')
            elif sin(1.96+q)<-.72 and -.70<cos(a)<-.22:
                g.mi[start+i*k+j]=g.slots.index('Patina')
    # Axle held in two tapered cheeks. A dark return sits behind the pin.
    for s in BOTH:
        turn(g,'Bronze',F @ T(s*.01665,-.00222,-.001),
             [(.008,0),(.0066,.012),(.0056,.0184)],10)
    turn(g,'Brass',F @ T(-.02183,-.00207,.01739) @ RY(90),
         [(.0067,0),(.008,.0018),(.007,.006),(.0062,.015),(.0062,.028),
          (.007,.0377),(.008,.0419),(.0067,.04366)],12)


def handled_stile(doors, fine, side):
    # The working edge projects into the reveal. Mouldings stop short of
    # the strike and of the three surviving cuts at the top of the stile.
    F=T(side*.024,-.213,0) @ RX(-90)
    for z,height in ((.642,.735),(1.979,.554)):
        mould(doors,'Walnut',F @ T(0,-z,0),.023,height,0,
              [(0,0),(0,.006),(.006,.012),(.008,.012)])
    # Exposed grain runs across the arris and fades out on the flat.
    # Both roots of each section sit below the uncut wood.
    def rub(stations):
        rows=[]
        for z,w,reach in stations:
            if AISLE_BINDING:
                # Reduce the revealed timber within the contact, keeping the
                # same hand heights and a narrow, irregular strip at the arris.
                w *= (.29 if z < 1.1 else .38) * (.92+.13*sin(162*z))
                reach *= .66
            rows.append([(side*x,y,z) for x,y in (
                (.0077,-.2735),(.0068,-.274-reach*.7),
                (.00355,-.2704),(.0035-reach,-.2697),
                (.0035-.74*reach,-.269+w*.55),
                (.0035-.22*reach,-.269+w),
                (.0042,-.269+w+.001),(.0045,-.269))])
        fine.loft('Honey', I, rows)
    if side<0:
        rub(((.947,.002,.0001),(.958,.009,.00032),(.969,.016,.00041),
             (.978,.011,.00036),(.989,.012,.00023),(1.003,.003,.0001)))
    rub(((1.218,.002,.00011),(1.238,.008,.00043),(1.25,.005,.0002)))
    rub(((1.272,.003,.00012),(1.285,.011,.00047),(1.299,.021,.00106),
         (1.313,.028,.00128),(1.324,.02,.00117),(1.34,.022,.00108),
         (1.355,.012,.00074),(1.362,.014,.00051),(1.384,.002,.00011)))
    if side < 0:
        # Strike mortise opposite the lock. The keeper turns around the edge.
        S=F @ T(-.001,-1.155,0)
        block(fine,'Bronze',S,.036,.132,.008,.0015)
        block(fine,'Iron',S @ T(0,0,.007),.019,.064,.002,0)
        for t in BOTH:
            cab_tack(fine,'Brass',S @ T(0,.049*t,.008),.0045)
    else:
        # Worn catch lip in the recessed case.
        block(fine,'Brass',T(.037,-.1888,1.144),.014,.004,.026,.0009)
    for k in range(2):
        A=F @ T(.038*side,-1.333+k*.021,0)
        poly(fine,'Honey',A,[(-.021,.007),(-.008,.005),(.008,.005),
             (.019,.012),(.006,.008),(-.007,.007)],.0038)


def worn_pull(g, F, side):
    """One drop, worn through the dark surface by a curled finger."""
    r = .037
    n,k = (52,14) if side<0 else (44,12)
    rows=[]
    # The finger hooks the inside of the drop, slightly towards the free
    # edge. Ease the contact into a narrow point on each shoulder by
    # moving the profile samples, not by adding a sleeve over the ring.
    span=round(1.04*n/tau)*tau/n
    for i in range(n):
        a=tau*i/n
        d=(a+side*tau/n+pi)%tau-pi
        load=max(0.,.5+.5*cos(a))**4
        w=.00489+(.00238+.00018*cos(3*a+.46))*load
        press=max(0.,1-(d/span)**2)**2
        end=max(0.,1-((abs(d)-span)/.59)**2)**2
        tilt=2.23+.12*sin(d*3+.31)
        row=[]
        for j in range(k):
            q=tau*((j-4+k//2)%k-k//2)/k
            # Close the ends without pinching the back of the forging.
            taper=min(abs(q),4*(pi-abs(q))/(k-4))
            u=2.15+.14*sin(d*4-.3)+q+.14*press*sin(q)
            u-=.82*end*(taper if q>=0 else -taper)
            # Rub down the crown of the section, leaving the outer belly
            # heavy. The original forged centreline and pin do not move.
            worn=.46*press*max(0.,cos(u-tilt)-.61)
            radius=r+w*(cos(u)-worn*cos(tilt))
            z=.01739+w*(sin(u)-worn*sin(tilt))*(1-.073*load)
            t=a+.062*end*sin(q+.64*d)
            row.append((radius*sin(t),-r-radius*cos(t),z))
        rows.append(row)
    start=len(g.mi)
    g.loft('Bronze',F,rows,True)
    for i in range(n):
        a=tau*(i+.5)/n
        d=(a+side*tau/n+pi)%tau-pi
        for j in range(k):
            u=2.15+.14*sin(d*4-.3)+tau*(j-4.5)/k
            if abs(d)<span and 3<=j<=6:
                g.mi[start+i*k+j]=g.slots.index('Brass')
            elif sin(u)<-.76 and -.65<cos(a)<-.23:
                g.mi[start+i*k+j]=g.slots.index('Patina')
    # Axle held in two tapered cheeks. A dark return sits behind the pin.
    for s in BOTH:
        turn(g,'Bronze',F @ T(s*.01665,-.00222,-.001),
             [(.008,0),(.0066,.012),(.0056,.0184)],10)
    turn(g,'Brass',F @ T(-.02183,-.00207,.01739) @ RY(90),
         [(.0067,0),(.008,.0018),(.007,.006),(.0062,.015),(.0062,.028),
          (.007,.0377),(.008,.0419),(.0067,.04366)],12)


def hardware(g, side):
    P = T(.061*side, -.272, 1.355) @ FRONT
    shield = [(0, .078), (.011, .056), (.027, .049), (.024, .032), (.036, .013),
              (.032, -.013), (.016, -.042), (.02, -.055), (0, -.083)]
    outline = shield + [(-x, y) for x, y in shield[-2:0:-1]]
    poly(g, 'Bronze', P, outline, .009)
    for y in (-.051, .048):
        stud(g, 'Brass', P @ T(0, y, .009), .005)
    grip = P @ T(0, .008, .009)
    (handled_pull if DAILY_CARE else worn_pull)(g, grip, side)
    # Forged collar and the brighter arc worn smooth by fingers at the bottom.
    lip = [(x,y,.0085) for x,y in outline]
    line(g,'Brass',P,lip,.0026,5,closed=True)
    for s in BOTH:
        # Broken traces of green around the fixed saddle, protected from fingers.
        line(g,'Patina',P,[(.01665*s+.0082*cos(q),.00578+.0082*sin(q),.009)
             for q in (s*(.27+i*.43) for i in range(7))],
             [.00036,.0012,.0015,.00092,.0013,.0007,.00022],4)
    # Fine brighter crescents where the ring strikes the face of the pull.
    for k in (0,1):
        line(g,'Honey',P,[(.048*sin(t),-.025-.055*cos(t),.00185)
             for t in (.31+.046*i+.14*k for i in range(12))],.00128+.00054*k,5)
    if side < 0:
        return
    # Ward plate surrounds a recessed keyway with a dark lock case behind it.
    K = T(.061, -.272, 1.155) @ FRONT
    poly(g, 'Iron', K, outline, .006)
    outer = [(0, .068), (.012, .049), (.024, .044), (.021, .031),
             (.031, .012), (.029, -.011), (.016, -.036), (.019, -.048), (0, -.071)]
    inner = [(0, .017), (.0058, .015), (.009, .011), (.0095, .005),
             (.0076, .001), (.0038, -.001), (.007, -.017), (.0075, -.023), (0, -.023)]
    rim = [outer, outer, inner, inner]
    g.loft('Brass', K, [[(x, y, z) for x, y in row+[(-a,b) for a,b in row[-2:0:-1]]]
                          for row, z in zip(rim, (.005, .011, .011, .005))], loop=True)
    line(g,'Bronze',K,[(x,y,.01) for x,y in outer+[(-u,v) for u,v in outer[-2:0:-1]]],.0024,5,closed=True)
    for y in (-.043, .043):
        stud(g, 'Bronze', K @ T(0, y, .011), .0045)


def passage_edge(case, iron):
    """Outside of the press, housed in the thickness of its dark backing."""
    # Keep the inside rabbet and its bearing on the planks. Only sink the
    # four outside corners of the plain backing laid down by wardrobe_back.
    outside = [p for p in case.v if abs(abs(p.x) - .797) < .00001
               and abs(p.y - .3555) < .00001
               and min(abs(p.z - .18), abs(p.z - 2.329)) < .00001]
    assert len(outside) == 4, 'Check wardrobe_back before fitting passage edge'
    for p in outside:
        p.y = .3475

    # Carry the unequal board widths through to the outside. A small rebate
    # shows the old dark wood between them. No join crosses the near post.
    seams = (-.777, -.589, -.455, -.207, .065, .227, .437, .556, .779)
    for j, (l, r) in enumerate(zip(seams, seams[1:])):
        y = .35015 + .00037*cos(j*2.48)
        sec = [(l+.001, .3468), (r-.001, .3468), (r-.001, y-.0016),
               (r-.004, y), (l+.004, y), (l+.001, y-.0013)]
        case.loft('Oak' if j in (1, 4, 6) else 'Walnut', I,
                  [[(x, v, h) for x, v in sec] for h in (.195, 2.31)])

    # Cleat shoulders die into the two posts. Each end is pinned at the
    # existing rail height. The end grain is a touch below the rounded lip.
    for z, h in ((.346, .107), (1.494, .085), (2.025, .117)):
        b = h*.5
        sec = [(.348, -b), (.352, -b), (.35375, -b+.007),
               (.35375, b-.011), (.3529, b-.005), (.349, b)]
        case.loft('Oak', T(0, 0, z),
                  [[(x, y, u) for y, u in sec] for x in ((-.791, .553, .595, .794) if AISLE_BINDING and z==1.494 else (-.791, .794))])
        for x in (-.696, .705):
            turn(case, 'Walnut', T(x, .352, z+.007*sin(12*x)) @ RX(-90),
                 [(.011, 0), (.009, .0022)], 7)

    far = [(-.854, .345), (-.788, .345), (-.788, .353),
           (-.795, .3541), (-.846, .3541), (-.854, .349)]
    case.loft('Walnut', I, [[(x, y, h) for x, y in far] for h in (.191, 2.315)])

    # The free corner faces the washstand. At hand height a once-square
    # arris is worn into a longer, flatter turn, with the sapwood showing.
    # Cut the worn plane into the post itself. The two wings meet in a
    # softened arris. The polish tapers to a single edge above the hand.
    levels = ((.192, 0), (1.09, 0), (1.229, .09), (1.256, .46),
              (1.313, 1), (1.348, .86), (1.369, .58), (1.415, .08),
              (1.58, 0), (2.315, 0))
    rows = []
    for i, (h, t) in enumerate(levels):
        x = .839 - .007*t + .0014*sin(4*i)
        a, b = x+.0014+.014*t, x-.0016-.019*t
        rises = (.003*t, .001*t, -.001*t)
        rows.append([(.789, .345, h), (.8552, .336, h), (.8552, .344, h),
                     (.851-.001*t, .3501, h), (a, .3526-.0014*t, h+rises[0]),
                     (x, .3535, h+rises[1]), (b, .3539, h+rises[2]),
                     (.800, .3541, h), (.794, .3538, h), (.789, .352, h)])
    if AISLE_BINDING:
        rows[7:7]=[[(x,y,t) for x,y,_ in rows[7]] for t in (1.373,1.382)]
        rows[-1:-1]=[[(x,y,1.604) for x,y,_ in rows[-2]]]
    first = len(case.mi)
    case.loft('Walnut', I, rows)
    oak = case.slots.index('Oak')
    for k in range(2, 7):
        case.mi[first+10*k+5] = oak
        case.mi[first+10*k+6] = oak


def wardrobe_back(case, fine):
    """Rebated boards, unequal plank widths, cleats and a keyed shrinkage split."""
    # Keep the dark shiplap backing and all of the interior wood behind the
    # old collision plane at y=.3105. The rails are housed into the boards.
    block(case,'Ebony',T(0,.350,.18),1.594,.011,2.149,0)
    edges=(-.78,-.589,-.455,-.207,.065,.227,.437,.556,.78)
    for i,(l,r) in enumerate(zip(edges,edges[1:])):
        y=.326+.0025*cos(i*2.48)
        sec=[(l+.001,.346),(r-.001,.346),(r-.001,y+.005),
             (r-.007,y),(l+.004,y+.0009*sin(i)),(l+.001,y+.004)]
        case.loft('Oak' if i in (1,4,6) else 'Walnut',I,
                  [[(x,t,h) for x,t in sec] for h in (.199,2.309)])
    for i,(z,h) in enumerate(((.346,.107),(1.494,.085),(2.025,.117))):
        sec=[(.331,-h/2),(.32,-h/2),(.311,-h/2+.015),
             (.311,h/2-.008),(.316,h/2),(.331,h/2)]
        case.loft('Oak',T(0,0,z),[[(x,y,u) for y,u in sec] for x in (-.776,.776)])
        for x in (-.696,-.182,.397,.705):
            turn(case,'Walnut',T(x,.315,z+.007*sin(i+12*x)) @ FRONT,
                 [(.009,0),(.008,.0044)],6)
    # The board that split is saved with two inset bow-tie keys. Their
    # different lengths follow the taper of the split towards the top.
    poly(case,'Ebony',T(.158,.329,1.025) @ FRONT,
         [(-.017,-.41),(-.003,-.211),(-.003,-.044),(.009,.027),(.008,.142),
          (.015,.329),(.004,.147),(.005,.03),(-.008,-.046),(-.009,-.21)],.007)
    for x,z,w in ((.152,.922,.065),(.164,1.14,.043)):
        poly(case,'Walnut',T(x,.326,z) @ FRONT @ R(4),
             [(-w,-.023),(0,-.009),(w,-.021),(w,.022),(0,.009),(-w,.022)],.005)
    # Fine sawdust caught behind the sill, with a well-swept middle.
    for side in BOTH:
        Q=T(side*.403,.301,.206)
        case.loft('Oak',Q,[[(side*x,.037,0),(side*x,.037,h),(side*x,-w,0)]
             for x,h,w in ((-.348,.003,.001),(-.21,.006,.009),(-.04,.007,.001),
                           (.17,.009,.015),(.31,.013,.037),(.372,.019,.047))])
        for j in range(3):
            x=(.512+.089*j)*side
            poly(fine,'Honey',T(x,.264-.017*sin(j*13+side),.2064) @ R(13*side+j*23),
                 [(-.021,0),(-.008,.004),(.016,.003),(.019,-.001)],.0016)


def inside_stile(doors, fine, side):
    # The working edge projects into the reveal. Mouldings stop short of
    # the strike and of the three surviving cuts at the top of the stile.
    F=T(side*.024,-.213,0) @ RX(-90)
    for z,height in ((.642,.735),(1.979,.554)):
        mould(doors,'Walnut',F @ T(0,-z,0),.023,height,0,
              [(0,0),(0,.006),(.006,.012),(.008,.012)])
    # Bevel of exposed sapwood worn by the palm, feathering at either end.
    J=T(side*.0038,-.244,1.301)
    fine.loft('Honey',J,[[(0,-w,z),(-side*.0016,0,z),(0,w,z),(side*.002,0,z)]
        for z,w in ((-.269,.0004),(-.168,.003),(-.07,.006),(-.042,.0038),
                    (.012,.0084),(.103,.0042),(.198,.0008))])
    if side < 0:
        # Strike mortise opposite the lock. The keeper turns around the edge.
        S=F @ T(-.001,-1.155,0)
        block(fine,'Bronze',S,.036,.132,.008,.0015)
        block(fine,'Iron',S @ T(0,0,.007),.019,.064,.002,0)
        for t in BOTH:
            cab_tack(fine,'Brass',S @ T(0,.049*t,.008),.0045)
    else:
        # Worn catch lip in the recessed case.
        block(fine,'Brass',T(.037,-.1888,1.144),.014,.004,.026,.0009)
    for k in range(2):
        A=F @ T(.038*side,-1.333+k*.021,0)
        poly(fine,'Honey',A,[(-.021,.007),(-.008,.005),(.008,.005),
             (.019,.012),(.006,.008),(-.007,.007)],.0038)


def worn_coat(iron, H):
    """Open linen coat over the bent hanger. One cuff is turned out."""
    # Sweep an open section from one front edge, round the back to the other.
    # The narrow facings and hem use the outer faces of the skin.
    levels = (0, .034, .11, .20, .32, .46, .61, .744, .799, .814, .832, .92, .982, 1)
    def section(t):
        half = .188 - .026*sin(pi*t) + .017*t*t + .032*max(0.,1-(t/.20)**2)
        fall = min(1.,t*4.8)
        twist = .015*t*sin(4*t)
        def panel(s):
            gap = .009 + .061*max(0.,1-t/.29)**1.38 + .023*t**5
            gap += .004*s*sin(7*t)
            row = []
            # From placket through side seam to centre back.
            for j,u in enumerate((0,.078,.17,.29,.43,.55,.68,.78,.9,.98,1,
                                  .93,.78,.58,.38,.18)):
                front = j<10
                x = gap+(half-gap)*u if front else half*u
                top = -.081-.29*x-.10*max(0.,x-.15)
                if j>10:
                    top -= .017*max(0.,1-x/.071)
                rip = .010*sin(18*u+s*1.7+t*2)+.005*sin(32*u+s*2-t)
                if front:
                    y = -.015-.043*fall + fall*rip
                    y += (.008 if j==0 else -.008 if j==2 else 0.)*min(1.,t*11)
                    y -= .012*min(1.,.8*t+.46)*max(0.,1-5*u)
                    if t==.814: y += .007*(1-.4*u)
                    y *= (1,.79,.54)[max(0,j-7)]
                elif j==10:
                    y = .0
                else:
                    y = (.017+.029*fall+.46*fall*rip)*(.77 if j==11 else 1)
                lift = .011*sin(9*u+1.2*s)+.005*sin(21*u-s)+.009*s
                z = top*(1-t) + (-.763+lift)*t
                row.append(V((twist+s*x,y,z)))
            return row
        return panel(-1)+[V((twist,.013+.03*fall,-.098-.663*t))]+panel(1)[::-1]

    paths = list(zip(*(section(t) for t in levels)))
    rows = [list(path)+[V((v.x*.982,v.y*.88,v.z)) for v in reversed(path)]
            for path in paths]
    start = len(iron.f)
    folded_skin(iron,'Linen',H,rows)
    if 'Wine' not in iron.slots:
        iron.slots.append('Wine')
    trim = iron.slots.index('Wine')
    n = len(levels)
    split = 2*n*(len(rows)-1)
    for i in range(len(rows)-1):
        for j in range(1,n):
            if i in (0,len(rows)-2) or j==n-1:
                k = start+2*n*i+j
                iron.mi[k] = iron.mi[k+split] = trim

    # Hollow sleeves hang past the elbows. The cuff toward the opening shows its lining,
    # the other has a compressed fold above a later, lower turned edge.
    for s in BOTH:
        turned = s>0
        rings = []
        stations = (
            (.137,.205,.017,.012),(.157,.221,.025,.029),
            (.199,.241,.044,.050),(.257,.239,.062,.053),
            (.338,.236,.057,.043),(.396,.239,.062,.050),
            (.452,.246,.057,.041),(.49,.249,.063,.044),
            (.530,.251,.058,.044),(.550,.252,.054,.039),
            (.558,.254,.049,.035),(.573,.255,.058,.043),
            (.661,.270,.064,.048),(.673,.271,.066,.049))
        for i,(d,x,w,r) in enumerate(stations):
            if turned and i>=9:
                d = (.536,.542,.553,.591,.603)[i-9]
                w,r = ((.059,.043),(.070,.049),(.071,.05),
                       (.074,.052),(.073,.051))[i-9]
            t = (d-.134)/.54
            y = -.003-.037*t + .022*s*sin(4*t)-.040*t*t*turned
            row = []
            for a,b in circle(12):
                ripple = 1+.13*sin(8*a+3*t+s)*b+.04*t*sin(7*b+6*t)
                z = -d-.012*b*t+.015*s*t*a
                row.append(V((s*(x+w*a*ripple),y+r*b*ripple,z)))
            rings.append(row)
        inside = []
        for row in rings:
            centre = sum(row,V((0,0,0)))/len(row)
            inside.append([V((v.x*.905+centre.x*.095,v.y*.905+centre.y*.095,v.z)) for v in row])
        first = len(iron.f)
        iron.loft('Linen',H,rings+inside[::-1],loop=True)
        for band in ((9,10,11,13) if turned else (12,13)):
            k = first+band*12
            iron.mi[k:k+12] = [trim]*12


def let_out_linen(g, F):
    """A let-down hem. The old turn crosses a side vent, short of the new edge."""
    seam = 1/3
    def tail(u, t, front):
        s = -1 if front else 1
        flare = max(0., (t-.42)/.58) if front else 0.
        width = .066+.023*t+.032*flare
        x = width*u+t*(.012*s+.008*sin(3*t))
        wave = .013*sin(7*u+1.7*t)+.005*sin(15*u-2*t)
        y = s*(.012+.028*t**.66)+t*wave
        z = -(.586 if front else .358)*t + t*(.022*u+.009*sin(5*u+3*t))
        if front:
            # Pull the shorter leaf slightly forward. The lower boundary turns
            # up one side of the opening and down the other in the same skin.
            side = 1 if u>seam else -1 if u<seam else 0
            spread = max(0., (t-.76)/.24)
            x += side*spread*.013
            y -= side*spread*.010 + .008*flare*sin(8*u+3*t)
            z += spread*(.110 if u==seam else .019 if u>seam else .007*cos(7*u))
            if u in (.22, .45):
                y -= .009*spread
            if t == .817 and u != seam:
                y += .007 if u < seam else .003
        return V((x,y,z))

    def edge(u, inside):
        back = [tail(u,t,False)-Y*inside for t in (1,.93,.69,.37,.17,.045)]
        bend = [V((u*.066,(.012-inside)*cos(t*pi/8),(.012-inside)*sin(t*pi/8)))
                for t in range(9)]
        hanging = [tail(u,t,True)+Y*inside for t in
                   (.036,.15,.34,.52,.68,.796,.817,.836,.88,.95,.978,1)]
        return back+bend+hanging

    us = sorted([i/6 for i in range(-6,7)]+[.22,.27,.40,.45])
    rows = [edge(u,0)+edge(u,.0035)[::-1] for u in us]
    start = len(g.f)
    folded_skin(g,'Linen',F,rows)
    # Turn the lighter facing around the vent. Keep the bottom binding narrow.
    if 'Pearl' not in g.slots:
        g.slots.append('Pearl')
    facing = g.slots.index('Pearl')
    pitch = len(rows[0])
    count = pitch*(len(rows)-1)
    for i, u in enumerate(us[:-1]):
        for j in range(pitch//2-5, pitch//2+1):
            if j>=pitch//2-1 or .22<=u<.45:
                a = start+i*pitch+j
                g.mi[a] = g.mi[a+count] = facing
    # The old seam is a pressed hollow. A few loose stitches survive on one leaf.
    for i in (1,2,3,5,6,7,14):
        p = tail(us[i],.817,True)
        line(g,'Honey',F,[p+Y*.001,p-Y*.006+Z*.003,p-Y*.002+Z*.009],.0012,4,X)


def worn_corner(case, g):
    """An old length of the door braid, folded round the hand-worn return.
    The wood is rebated under the binding. Neither face crosses the old box.
    No new renderer or swatch. Keep the previous dressing when unfastened.
    """
    # Recess the aisle end of the cleat and the outer lip under the folded hem.
    # Work only on the outside. Leave the inner boards and hide volume intact.
    for p in case.v:
        if .785 < p.x < .86 and .333 < p.y < .356 and .19 < p.z < 2.32:
            if p.x > .845 and .191 < p.z < 2.316:
                p.x -= .0042
            if p.y > .3495 and 1.38 < p.z < 1.60:
                p.y -= .0036
        if .57 < p.x < .769 and p.y > .3495 and 1.44 < p.z < 1.55:
            p.y -= .0036
    # Each station gives the padded centre, outward angle, drop and half-width.
    # The old mounting end is turned under. A little slack falls between the
    # fastenings. Over the corner the cloth has flattened under a palm.
    path = [
        (.564,.3530,  0,1.496,.027), (.576,.3531,  0,1.496,.039),
        (.596,.35225, 0,1.495,.045), (.615,.35245, 0,1.494,.047),
        (.644,.3530,  0,1.493,.053), (.693,.3533,  0,1.484,.056),
        (.739,.3526,  0,1.482,.061), (.773,.3529,  0,1.471,.067),
        (.789,.3532,  0,1.472,.066), (.804,.3518,  0,1.471,.070),
        (.815,.35325, 1,1.471,.069), (.830,.3530,  4,1.474,.073),
        (.841,.3514, 15,1.475,.074), (.849,.3479, 39,1.470,.078),
        (.853,.3420, 72,1.468,.079), (.8543,.329,90,1.471,.073),
        (.8541,.319, 90,1.484,.058), (.8536,.311,90,1.488,.047)]
    # Lower rolled selvage, narrow tarnished weft, red field, pale upper fold.
    # Colour breaks share vertices. There is no double skin on top of the cloth.
    section = [(-1,-.0011),(-.97,.0003),(-.81,.0008),(-.75,.0002),
               (-.68,.00045),(-.56,.00008),(.40,-.00023),(.49,.00021),
               (.76,.00062),(.82,.00026),(.96,.00041),(1,-.00071),
               (.945,-.00385),(-.945,-.00385)]
    rows=[]
    for i,(x,y,a,z,w) in enumerate(path):
        n=V((sin(radians(a)),cos(radians(a)),0))
        row=[]
        for j,(u,d) in enumerate(section):
            slack = (.0037*sin(.9*i+3*u)+.0017*cos(2*i-u)) if i<9 else .001*cos(i+u)
            if j in (1,2,3) and i in (6,7):
                slack += .0031
            if 8 <= i <= 13 and j in (4,5,6,7):
                slack += (.004,.007,.009,.012,.009,.005)[i-8] * (1 if j<6 else -.4)
            rise=.00025*sin(3*u+2*i) if j<12 else 0.
            tuck=(.003,.005,.006,.005,.003)[i-7] if 7 <= i <= 11 else 0.
            row.append(V((x-u*tuck,y,z+u*w+slack))+n*(d+rise))
        rows.append(row)
    first=len(g.f)
    g.loft('Wine',I,rows)
    stride=len(section)
    for k in range(len(rows)-1):
        for j in (1,2,3,8,9,11):
            g.mi[first+k*stride+j]=g.slots.index('Linen')
        for j in (4,10):
            slot='Linen' if k in ((7,8,10) if j==4 else (5,6)) else 'Brass'
            g.mi[first+k*stride+j]=g.slots.index(slot)

    # Small dark clinches secure the turned-back end. Three short, uneven
    # overcasts close a break at the lower edge without a second painted motif.
    for z in (1.469,1.518):
        turn(g,'Bronze',T(.603,.349,z) @ RX(-90),
             [(.0068,0),(.007,.0040),(.0048,.0053)],6)
    turn(g,'Bronze',T(.846,.321,1.497) @ RY(90),
         [(.0056,0),(.0058,.0085),(.0036,.0094)],6)
    for i,(x,z) in enumerate(((.728,1.444),(.736,1.443),(.747,1.441))):
        line(g,'Linen',I,[(x-.002,.352,z-.007),(x,.35364,z),
                          (x+.003,.352,z+.007+i*.001)],.00138,4,Y,depth=.52)


def press(parts):
    case = Part('WardrobeCase', PRESS)
    doors = ScoredDoors('WardrobeDoors', PRESS)
    relief = doors
    iron = Part('WardrobeFittings', PRESS)
    fine = iron
    parts.extend([case, doors, iron])
    # Open carcass around the original hide marker, no solid block inside.
    C = T(0, .046, 0)
    for side in BOTH:
        for b in BOTH:
            B = C @ T(.765*side, b*.239, 0)
            block(case, 'Ebony', B @ T(0, 0, -.005), .154, .144, .036, .008, .019)
            turn(case, 'Walnut', B, [(.072, .023), (.079, .036), (.077, .055),
                 (.064, .073), (.06, .085), (.076, .105), (.079, .128)], 10 if AISLE_BINDING else 14)
        start_post = len(case.v)
        block(case, 'Walnut', T(side*.813, .068, .157), .085, .561, 2.196, .005)
        if AISLE_BINDING and side > 0:
            # A slight taper under the return. No change to the inside face.
            for p in case.v[start_post:]:
                if p.y > .330 and p.x > .840:
                    p.x -= .0042
        block(case, 'Oak', T(side*.824, -.226, .188), .077, .094, 2.136, .005)
        # The side panels read in silhouette from the entry and from bed.
        S = T(side*.854, .069, 0) @ R(side*90) @ FRONT
        for h, z in ((.755, .67), (1.094, 1.647)):
            panel(case, 'Oak', S @ T(0, z, 0), .475, h, .032, .018, .043)
            block(case, 'Oak', S @ T(0, z, 0), .393, h-.086, .011, .005, .023)
            folds(relief, S @ T(0, z, .01), 3, .37, h-.124)
    wardrobe_back(case, iron)
    if DAILY_CARE:
        passage_edge(case, iron)
    turn(case, 'Oak', T(-.8, .041, 2.163) @ RY(90), [(.021, 0), (.021, 1.6)], 12)
    for side in BOTH:
        turn(case, 'Oak', T(.773*side,.041,2.163) @ RY(-90*side),
             [(.056,-.003),(.056,.015),(.042,.024)], 10)
    # Original bent-wood hanger. The two ends clear the standing exit as well as the crouched entry.
    H = T(-.528, .041, 2.1605) @ R(52) if DAILY_CARE else T(-.407, .041, 2.1605) @ R(73)
    hook = [(-.033,0,.001),(-.032,0,.014),(-.022,0,.024),(-.008,0,.027),
            (.009,0,.027),(.022,0,.021),(.031,0,.007),(.029,0,-.01),
            (0,0,-.053),(0,0,-.105)]
    line(iron, 'Bronze', H, hook, .0065, 6, Y)
    case.loft('Oak', H, [[(u,y,z+v) for y,v in rect(.025,h,.004)] for u,z,h in
        ((-.204,-.178,.025),(-.166,-.153,.035),(-.052,-.115,.029),(0,-.096,.037),
         (.052,-.115,.029),(.166,-.153,.035),(.204,-.178,.025))])
    turn(case, 'Walnut', H @ T(-.193,0,-.174) @ RY(90), [(.009,0),(.009,.386)], 8)
    if DAILY_CARE:
        worn_coat(iron, H)
        folded_length(iron)
    else:
        let_out_linen(iron, H @ T(.008,0,-.174))
    mould(case, 'Walnut', C, 1.801, .711, .036, [(.021, .094), (0, .102), (0, .123),
          (.027, .151), (.026, .175), (.013, .187), (.013, .199), (.023, .207)], 2 if AISLE_BINDING else 3)
    mould(case, 'Walnut', C, 1.893, .739, .053, [(.077, 2.305), (.056, 2.32),
          (.056, 2.342), (.066, 2.352), (.066, 2.417), (.044, 2.423),
          (.044, 2.438), (.027, 2.45), (.017, 2.472), (.014, 2.493),
          (0, 2.497), (0, 2.512), (.009, 2.52)], 2 if AISLE_BINDING else 4)
    for h, w, d in ((.168, 1.755, .665), (2.425, 1.814, .66)):
        block(case, 'Oak', C @ T(0, 0, h), w, d, .011, .003, .026, 1 if AISLE_BINDING else 3)
    # Diamond chip carving in the frieze, split at centre by the foliate boss.
    for i in range(-10, 11):
        if not i:
            continue
        F = T(i*.08, -.257, 2.384) @ FRONT
        relief.loft('Oak', F, [[(0, -.027, 0), (.033, 0, 0), (0, .027, 0), (-.033, 0, 0)],
            [(0, -.008, .012), (.012, 0, .012), (0, .008, .012), (-.012, 0, .012)]])
        if i%2 == 0:
            cab_tack(fine, 'Brass', F @ T(0, 0, .012), .0054)
    flower(fine, 'Honey', T(0, -.259, 2.384) @ FRONT, .039)
    for side in BOTH:
        swing = wardrobe_swing(side)
        for z in (.268, 1.02, 2.249):
            hinge(iron, T(side*.785, -.273, z) @ FRONT @ Matrix.Diagonal((-side, 1, 1, 1)), swing)
        # Carve the complete leaf in its original joiner's coordinates,
        # then move the oak, sash, witness marks, pulls and keyway together.
        starts = [(g, len(g.v)) for g in (doors, iron)]
        D = T(.394*side, -.21, 0) @ FRONT
        for s in BOTH:
            block(doors, 'Oak', D @ T(s*.3355, 1.256, 0), .11, 2.092, .064, .004)
            if s == -side:
                stile_face = len(doors.f)-1
        for z, h in ((.257, .094), (1.02, .112), (2.249, .106)):
            block(doors, 'Oak', D @ T(0, z, 0), .562, h, .064, .004)
        hardware(iron, side)
        door_wear(iron, side, doors, stile_face)
        (handled_stile if DAILY_CARE else inside_stile)(doors, iron, side)
        for z, h in ((.634, .664), (1.636, 1.124)):
            F = D @ T(0, z, .002)
            block(doors, 'Walnut', F, .573, h, .028, .004)
            # Inner retaining bead on the newly exposed fielded panel.
            panel(doors, 'Oak', D @ T(0, z, .005) @ RY(180),
                  .588, h+.017, .022, .013, 0)
            # Broad hand-planed bevels and a deeper shadow at the bottom.
            mould(doors, 'Oak' if z < 1 else 'Walnut', D @ T(0,z,.003) @ RY(180),
                  .539,h-.032,0,[(0,0),(0,.005),(.028,.014),(.034,.015)])
            # A thin uneven ledge deposit stops short of the touch side.
            ledge = D @ T(0,z-h*.5+.014,.001) @ RY(180)
            poly(fine,'Honey',ledge,[(-.263,.001),(-.171,.003),(-.042,.0008),
                 (.153,.002),(.243,.005),(.257,-.002),(-.261,-.003)],.010)
            panel(doors, 'Oak', F @ T(0, 0, .024), .592, h+.028, .037, .046, .051, 2)
            panel(fine, 'Honey', F @ T(0, 0, .066), .57, h+.006, .005, .005, .04, 2)
        folds(relief, D @ T(0, .634, .029), 4, .487, .571)
        block(doors, 'Oak', D @ T(0, 1.100, .029), .527, .02, .034, .004)
        for x in (-.22, 0., .22):
            block(doors, 'Oak', D @ T(x, 1.121, .029), .062, .031, .034, .004)
        # Two lancets, paired inner cusps and a carved quatrefoil rosette.
        A = D @ T(0, 0, .041)
        lancet(relief, 'Oak', A, 0, 1.103, .233, 1.798, .332, .019, 9)
        lancet(fine, 'Honey', A @ T(0, 0, .014), 0, 1.108, .232, 1.798, .332, .006, 6)
        for s in BOTH:
            x = s*.106
            lancet(relief, 'Oak', A, x, 1.108, .104, 1.642, .178, .014, 8)
            lancet(relief, 'Oak', A @ T(0, 0, -.01), x, 1.098, .073, 1.637, .137, .009, 6)
            for t in BOTH:
                arc = bez([(x+t*.076, 1.602, 0), (x+t*.066, 1.65, 0),
                           (x+t*.023, 1.635, 0), (x+t*.026, 1.683, 0)], 6)
                line(relief, 'Oak', A @ T(0, 0, -.009), arc, [.011,.011,.01,.009,.008,.006,.002],6)
            # A raised almond leaf on a spear shaft with curling side leaves.
            L = D @ T(x, 1.118, .029)
            leaf(relief, 'Oak', L, .052, .521, .021, -.005*s)
            for t in BOTH:
                leaf(relief, 'Oak', L @ T(t*.012, .012, 0), .029, .325, .012, t*.035)
            stud(fine, 'Brass', L @ T(0, .39, .019), .007)
            for t in BOTH:
                leaf(relief, 'Oak', D @ T(s*.224, 2.133, .029) @ R(135*s+t*17),
                     .047, .163, .017)
        O = A @ T(0, 1.936, 0)
        bead(relief, 'Oak', O, .121, .016, 36, 8)
        foil(relief, 'Oak', O, .095, .012)
        flower(fine, 'Honey', O @ T(0, 0, -.012), .071, 4)
        for s in BOTH:
            for t in BOTH:
                leaf(relief, 'Oak', O @ T(.04*s, .04*t, -.012) @ R(45*-s*t),
                     .022, .052, .011, s*.006)
        if side > 0:
            # Surface-mounted lock body and retracted tongue, visible from
            # the approach. Its centreline matches the exterior keyhole.
            K = T(.061, -.211, 1.155) @ RX(-90)
            block(iron, 'Bronze', K, .103, .173, .023, .003, .011)
            block(iron, 'Iron', K @ T(-.047, 0, .001), .017, .057, .029, .002)
            for t in BOTH:
                stud(iron, 'Brass', K @ T(.03*t, .062*t, .022), .005, 6)
            # Three pale knife nicks copied from the highest measurements
            # on the facing leaf, just inside the free edge.
            for j, z in enumerate((1.488, 1.549, 1.621)):
                line(iron, 'Honey', I, [(.009, -.2098, z), (.02, -.21, z+.001),
                     (.054-.008*j, -.2097, z+.002*cos(j))], [.0012, .0028, .0008], 5, Y)
        for batch, start in starts:
            batch.v[start:] = [swing @ co for co in batch.v[start:]]
    if AISLE_BINDING:
        worn_corner(case, iron)


def volume(g, leaves, M, w, d, h, cover, tooling, index, exposed):
    fine = g
    board = .005
    for z in (0, h-board):
        block(g, cover, M @ T(0, 0, z), w, d, board, .0012, .007, 2)
    # Layered sewing sections, slightly recessed under the boards.
    pages = M @ T(0, .001, board-.0005)
    count = 5 if h >= .05 else 4
    section = (h-2*board+.001)/count
    # One bevelled fore-edge per sewing section. The hidden back runs
    # straight into the leather, with no stacked caps between sections.
    rows=[]
    for k in range(count):
        a=sin(k*2.31+index)
        W,D=w-.012+.001*a,d-.014
        for inset,z in ((.001,0),(0,.0008),(0,section-.0008)):
            u,v=W*.5-inset,D*.5-inset
            rows.append([(.0011*a+x,.001*cos(k*2)+y,k*section+z)
                         for x,y in ((u,-v),(u,v-.002),(u-.002,v),
                                     (-u+.002,v),(-u,v-.002),(-u,-v))])
    rows.append([(x*.992,y*.99,count*section) for x,y,z in rows[-1]])
    start=len(leaves.mi)
    leaves.loft('Parchment',pages,rows)
    if index%2:
        leaves.mi[start+18:start+36]=[leaves.slots.index('Linen')]*18
    # Spine is a bowed strip of hide wrapping over the headbands.
    back = M @ T(0, -d/2+.004, h/2) @ RY(90)
    def wrap(depth):
        return [((h/2-.001)*cos(q*pi/10), -depth*sin(q*pi/10)) for q in range(11)]
    def arc(y):
        return [(x, v, y) for x, v in wrap(.015)]
    g.loft(cover, back, [arc(-w/2+.002), arc(w/2-.002)])
    # Keep the raised leather bands. The line of stitching sits in the
    # crown of each rib, so a four-point return suffices beneath the spine.
    for t in (-.413, -.245, .245, .413):
        b=t*w
        rings=[[((h/2-.001)*cos(j*pi/8),-depth*sin(j*pi/8),b+dx)
                 for dx,depth in ((-.0045,.014),(-.001,.0185),(.002,.018),(.0045,.014))]
                 for j in range(1,8)]
        fine.loft(cover, back, rings)
    for s in BOTH:
        line(fine, 'Gilt' if tooling else 'Leather', back,
             [(x, y, s*w*.201) for x, y in wrap(.0151)[1:-1]], .00094, 4)
    if exposed:
        panel(fine, 'Gilt' if tooling else 'Walnut', M @ T(0, 0, h-.0006),
              w-.023, d-.024, .0024, .00105, .008, 1)
    if tooling:
        for s in BOTH:
            poly(fine, 'Gilt', M @ T(s*w*.135, -.0095-d/2, h/2) @ FRONT,
                 [(0, .0075), (.004, 0), (0, -.0075), (-.004, 0)], .0022)


def private_devotion(parts, M):
    """A removable, partly opened prayer sleeve on the existing closed book."""
    g=Part('PrivateDevotion', DESK @ M)
    parts.append(g)
    F=T(-.012,.006,0) @ R(6)
    # Squashed red lining peeps out along one side. The top lies flat
    # under the weight of the strand. Neither ends in a gift bow.
    mould(g,'Wine',F @ T(-.004,-.001,-.0003),.169,.103,.015,
          [(.008,0),(.002,.001),(.001,.004),(.005,.0054)],2)
    mould(g,'Linen',F @ T(.003,.002,.0039),.163,.1,.015,
          [(.004,0),(0,.001),(0,.0042),(.009,.0061)],3)
    # Open, mitred flap rolled back onto the leather at the short end.
    rows=[]
    for j in range(9):
        u=(j-4)/4
        y=u*.043
        drift=.004*sin(4*u)
        lip=.119-.02*u*u+.003*sin(6*u)
        rows.append([(x+drift,y,z+rise) for x,z,rise in (
            (.071,.009,0),(.077,.013,.001*cos(u*5)),(.085,.014,.002*cos(u*5)),
            (.098-.008*u*u,.0045,.001*sin(u*7)),(lip,.0023,.001*cos(u*9)),
            (lip,.00035,.0004*cos(u*9)),(.097-.008*u*u,.0025,.001*sin(u*7)),
            (.084,.011,.002*cos(u*5)),(.077,.01,.001*cos(u*5)),(.071,.006,0))])
    folded_skin(g,'Wine',F,rows)
    line(g,'Linen',F,[row[4] for row in rows],.00125,5,Z)
    # Irregular spacing is set by the slack between wood and thread.
    # A warm, finger-burnished keeper and two smooth replacements stand
    # out against the linen. No pendant, emblem, scripture or fixed rite.
    centers=[]
    for j in range(15):
        t=tau*j/15 + .062*sin(2*tau*j/15+.37)
        x=-.004+.051*cos(t)+.003*cos(3*t-.5)
        y=.001+.033*sin(t)-.004*sin(2*t+.44)
        r=.0074+.00064*sin(j*5.12)
        if j==6:r=.00835
        centers.append(V((x,y,.00972+.97*r)))
    line(g,'Wine',F,centers,.0018,6,Z,True)
    for i,p in enumerate(centers):
        t=(centers[(i+1)%len(centers)]-centers[i-1])
        axis=V((t.x,t.y,0)).normalized()
        aside=Z.cross(axis)
        r=(p.z-.00972)/.97
        length=min(.0079, .43*(centers[(i+1)%len(centers)]-p).length,
                   .43*(centers[i-1]-p).length)
        if i==6:length*=1.08
        g.loft('Honey' if i in (4,6,7) else 'Walnut', F,
            [[p+axis*(length*t)+r*k*(aside*x+Z*y) for x,y in circle(8)]
             for t,k in ((-1,.32),(-.68,.81),(0,1),(.69,.78),(1,.32))])
    # Loose ends fall clear of the strand on the side closest to the chair.
    p=centers[11]
    for s in BOTH:
        path=[p, p+V((s*.003,-.01,-.002)), p+V((s*.006,-.015,-.006)),
              V((s*.008,-.051,.008)),V((.013*s,-.059,.003)),
              V((.022*s+.005,-.067+.006*s,.00135))]
        line(g,'Wine',F,path,[.0019,.0021,.002,.002,.002,.00132],5,X)
    turn(g,'Honey',F @ T(*(p+V((0,-.009,-.002)))) @ RX(90),
         [(.0038,0),(.0047,.001),(.0047,.004),(.0038,.005)],8)


def folded_skin(g, material, F, rows):
    """Closed folded strip. Opposite surfaces get matching diagonals."""
    start=len(g.f)
    g.loft(material,F,rows)
    ends=g.f[-2:]
    del g.f[-2:]
    del g.mi[-2:]
    pitch=len(ends[0])
    slot=g.slots.index(material)
    for j in range(start,len(g.f)):
        p,q,r,t=g.f[j]
        if (j-start)%pitch < pitch//2:
            g.f[j]=(p,q,r)
            g.f.append((p,r,t))
        else:
            g.f[j]=(p,q,t)
            g.f.append((q,r,t))
        g.mi.append(slot)
    for cap in ends:
        for i in range(len(cap)//2-1):
            g.f.append((cap[i],cap[i+1],cap[-2-i],cap[-1-i]))
            g.mi.append(slot)


def library(parts, leaves, metal):
    # All three batches share the same DESK frame. Book paper and clasp
    # tacks share the existing paper and writing-tool material slots.
    g = Part('BoundVolumes', DESK)
    fine = g
    parts.append(g)
    sets = [[(-.525, .119, -6, .332, .234, .061, 'Leather'),
             (-.527, .101, -1, .303, .224, .054, 'Indigo'),
             (-.542, .116, 8, .314, .209, .052, 'Walnut'),
             (-.527, .113, 4, .27, .19, .041, 'Wine'),
             (-.526, .097, -9, .251, .169, .051, 'Leather')],
            [(.578, .153, 4, .286, .21, .057, 'Wine'),
             (.58, .139, -5, .269, .191, .04, 'Leather'),
             (.579, .148, 7, .232, .169, .046, 'Indigo')]]
    for index, books in enumerate(sets):
        z = .76
        for i, (x,y,a,w,d,h,m) in enumerate(books):
            M = T(x, y, z) @ R(a)
            volume(g, leaves, M, w, d, h, m, i%2 == 0, i, i+1==len(books))
            z += h
        if not index:
            private_devotion(parts, M @ T(0,0,h))
        else:
            O = M @ T(0, 0, h)
            bead(fine, 'Gilt', O, .035, .001, 25, 5)
            foil(fine, 'Gilt', O, .029, .0011)
            stud(metal, 'Bronze', O, .006)
            # Brass clasps grip the fore-edge opposite the raised bands.
            for s in BOTH:
                C = M @ T(s*.071, d/2, .001)
                block(metal, 'Bronze', C @ T(0, -.012, h-.002), .015, .032, .003, .0008)
                block(fine, 'Gilt', C @ T(0, .002, .001), .013, .004, h, .0008)
                stud(fine, 'Gilt', C @ T(0, -.018, h+.001), .004)


def candles(parts):
    cups = wax = Part('CandlesAndPans', DESK)
    fire = Part('TwinFlames', DESK)
    parts.extend([wax, fire])
    for i, (x, y, r, h) in enumerate(((.28, .22, .028, .22), (.36, .14, .026, .13))):
        # 20 mm of spun brass beneath the original candle. No light object.
        M = T(x, y, .76)
        turn(cups, 'Bronze', M, [(.035, 0), (.04, .003), (.04, .006), (.036, .009),
             (.043, .011), (.049, .016), (.052, .024), (.052, .027), (.049, .027),
             (.047, .021), (.044, .018), (.037, .016), (.034, .021), (.034, .034),
             (.032, .036), (.03, .033), (.03, .02)], 30)
        bead(cups, 'Brass', M @ T(0, 0, .026), .051, .0024, 28)
        M = M @ T(0, 0, .02)
        cs = circle(26)
        rows = []
        for k, z, uneven in [(1.04, 0, 0), (1.03, .02, 0), (.98, h*.54, 0), (1., h-.023, .35),
                              (1.03, h-.008, 1.), (.98, h-.002, 1.), (.85, h, 1.),
                              (.7, h-.006, .73), (.5, h-.014, .08), (.3, h-.015, 0)]:
            row = []
            for j, (cx,cy) in enumerate(cs):
                a = tau*j/len(cs)
                rad = r*k*(1+.023*sin(4*a+z*13+i)+.011*cos(7*a-z*9))
                row.append((cx*rad, cy*rad, z+uneven*(.004*sin(3*a+i)+.002*cos(7*a))))
            rows.append(row)
        wax.loft('Wax', M, rows)
        # Flowed wax, an asymmetric meniscus and an intact charred wick.
        for j, length in enumerate((.032, .068, .025, .128, .045, .089, .051)):
            L = min(length, h*.81)
            angle = j*51.4+i*14
            B = M @ R(angle)
            wax.loft('Wax', B, [[(u*sx+r+dx, v*sy+.0023*sin(t*6+j), h-.008-L*t)
                     for u,v in circle(9)]
                     for t,sx,sy,dx in ((0, .002, .005, -.001), (.14,.003,.0045,0),
                       (.46,.003,.0031,-.001), (.74,.003,.0027,-.001),
                       (.91,.004,.0038,0), (.975,.003,.003,.0003), (1,.001,.001,0))])
        line(wax, 'Ink', M, [(0, 0, h-.017), (0, 0, h-.002), (.002, -.001, h+.009),
                            (.001, -.003, h+.013)], .002, 8, normal=Y)
        # Original wick positions and heights, tapered slightly leeward.
        H = .1225 if not i else .098
        fire.loft('Flame', M, [[(u*r0+dx, v*r0*.81, h+.004+H*t) for u,v in circle(15)]
                  for t, r0, dx in ((0,.002,.001), (.046,.009,.001), (.14,.014,.001),
                     (.24,.015,0), (.39,.012,-.001), (.57,.008,-.001), (.76,.0045,.003),
                     (.91,.002,.007), (1,.0006,.009))])


# Measured from the leather cover. X sections describe the gutter, swell of
# the folded signatures and upturned fore-edge. Ink follows this same surface.
PAGE = [(0., .022), (.006, .027), (.014, .033), (.025, .038),
        (.043, .042), (.06, .043), (.087, .0415), (.113, .039),
        (.148, .035), (.18, .032), (.195, .0318), (.204, .0326), (.21, .0345)]


def page_z(x):
    for (a,z), (b,w) in zip(PAGE, PAGE[1:]):
        if abs(x) <= b:
            return z+(w-z)*(abs(x)-a)/(b-a)
    raise ValueError(x)


def stroke(g, M, coords, width=.0013, colour='Ink', closed=False, surface=page_z):
    # Thin strokes with closed edges, embedded at the paper side.
    points = []
    for i, (x, y) in enumerate(coords):
        # Clip to the actual folds, including the closing segment of each arc.
        points.append((x, y, surface(x)+.00019))
        if i+1 == len(coords) and not closed:
            break
        x1,y1 = coords[(i+1)%len(coords)]
        if abs(x1-x) < .001:
            continue
        splits = [(s*u-x)/(x1-x) for s in BOTH for u,_ in PAGE[1:-1]]
        for t in sorted(splits):
            if 0 < t < 1 and min(t,1-t)*abs(x1-x) > .00042:
                u = x+(x1-x)*t
                points.append((u, y+(y1-y)*t, surface(u)+.00019))
    widths = [width*(.918+.08*sin(x*286+y*127)+.033*cos(y*209)) for x,y,_ in points]
    # Two exposed edges and one buried vertex per ink cross section.
    # Retain every sampled arc and fold without a second hidden bevel.
    path=[V(p) for p in points]
    # The pencil guides sit below the ink. Red corrections cross both
    # without leaving coplanar patches of different colour on the page.
    lift={'Leather':.00006, 'Ink':.00021, 'Wine':.00036}[colour]
    rows=[]
    for i,p in enumerate(path):
        a=path[i-1] if i or closed else p
        b=path[(i+1)%len(path)] if i+1<len(path) or closed else p
        u=((b-p).normalized()+(p-a).normalized()).cross(Z).normalized()
        w=widths[i]
        top=p+Z*lift
        rows.append([top+u*w,top-u*w,p-Z*.00052])
    g.loft(colour,M,rows,closed)


def exercise(g, M, surface=page_z):
    def arc(x, y, radius, start=0, end=360, n=40, **params):
        closed = end-start == 360
        t = [radians(start+(end-start)*i/n) for i in range(n if closed else n+1)]
        stroke(g, M, [(x+radius*cos(a), y+radius*sin(a)) for a in t],
               closed=closed, surface=surface, **params)
    # A finished six-petal compass construction and its successive trials.
    cx, cy, r = -.111, .023, .066
    arc(cx, cy, r, n=48, width=.002)
    arc(cx, cy, .071, n=48, colour='Wine')
    arc(cx, cy, .013, n=16, colour='Wine')
    for i in range(6):
        a = 60*i
        x, y = cx+r*cos(radians(a)), cy+r*sin(radians(a))
        arc(x, y, r, a+120, a+240, 16)
        arc(x, y, .003, n=8, width=.0016, colour='Wine')
    for s in BOTH:
        x = s*.108
        for yy in (-.119, .119):
            stroke(g, M, [(x-.074, yy), (x+.074, yy)], .0017, 'Wine')
            for t in BOTH:
                arc(x+t*.074, yy, .0033, n=8, colour='Wine')
    for j in range(3):
        x = -.164+j*.053
        arc(x, -.082, .021, n=20)
        arc(x, -.082, .014, n=16, colour='Wine')
        arc(x, -.082, .007, n=12)
    for i, y in enumerate((.063, -.041)):
        for j in range(2):
            x = .067+.081*j
            arc(x, y, .032, n=28, width=.0016)
            for k in range(1+2*i+j*2):
                a = k*60-30
                arc(x+.032*cos(radians(a)), y+.032*sin(radians(a)), .032,
                    a+120, a+240, n=12, colour='Wine' if i == 0 else 'Ink')
            stroke(g, M, [(x-.036,y),(x+.036,y)], .00095, 'Leather')
            stroke(g, M, [(x,y-.036),(x,y+.036)], .00095, 'Leather')
    # The ruled exercise is interrupted halfway through the last repeat.
    for i in range(5):
        arc(.048+i*.029, -.098, .012, 0, 180 if i < 4 else 83, n=10, width=.0016)


def folio(g, marks):
    cloth = T(-.037, -.083, .76)
    block(g, 'Leather', cloth, .58, .489, .006, .0013, .032, 5)
    panel(marks, 'Ebony', cloth @ T(0, 0, .0056), .558, .467, .005, .001, .029, 4)
    panel(marks, 'Gilt', cloth @ T(0, 0, .0056), .544, .453, .0019, .001, .025, 3)
    for sx in BOTH:
        for sy in BOTH:
            M = cloth @ T(.252*sx, .206*sy, .006)
            bead(marks, 'Gilt', M, .009, .00095, 14, 5)
            stud(marks, 'Bronze', M, .0035)
    M = T(-.044, -.091, .766) @ R(-4)
    block(g, 'Wine', M, .443, .314, .007,.0015,.009,3)
    for side in BOTH:
        # An uncut book block, a linen headband, then three loose curved leaves.
        block(g, 'Leather', M @ T(side*.112, 0, .006), .217, .309, .003, .0008)
        for i in range(4):
            rows = []
            for u, z in PAGE:
                x = side*(u*(1-.009*(3-i))+.00023)
                lift = max(0, (u-.17)/.04)**2
                edge = .1475-.0009*(3-i)+.0008*sin(82*u+i)
                top = z-(3-i)*.00185
                low = .008 if i == 0 else top-.00192
                # Dog-ear bent along an oblique crease. Both sides of the
                # paper share the bend, leaving the underlying leaf flat.
                ys = [-edge,-.139,-.133,-.128,-.123,-.112,.117,edge] if i==3 else [-edge,-.115,.117,edge]
                def folded(y, v):
                    excess = max(0., -y-.122 - .515*(.21-u)) if i==3 else 0.
                    a = excess*(1 if side<0 else .61)
                    b = min(a/.026,1.)
                    return (x-side*.009*b*b,y+.011*b*b,
                            v+.021*b**1.34+(.0032*lift if y>.14 and v>.009 else 0))
                rows.append([folded(y, top) for y in ys] +
                            [folded(y, low) for y in reversed(ys)])
            g.loft('Parchment' if i != 2 else 'Linen', M, rows)
        for t in BOTH:
            for k in range(3):
                points = [(side*(u+.001), t*.1458, .009+(z-.009)*(.22*k+.2))
                          for u,z in PAGE[1:-1]]
                line(g, 'Linen', M, points, .0007, 4, Y)
        for k in range(4):
            x = .204*side
            line(g, 'Linen', M, [(x, y, .012+.004*k+.00085*sin(23*y))
                                     for y in (-.143,-.087,-.021,.053,.143)], .00084, 5, X)
    turn(g, 'Wine', M @ T(0, -.152, .013) @ RX(-90), [(.011,0), (.011,.304)], 14)
    # Flattened marker returns over the lip of the book and onto the mat.
    g.loft('Wine', M, [[(x+w, y+b, z+c) for w,b,c in
           ((-.006,dy,dz),(.006,dy,dz),(.006,-dy,-dz),(-.006,-dy,-dz))]
           for x,y,z,dy,dz in ((.022,-.125,.03,0,.0007),(.024,-.15,.03,0,.0007),
              (.024,-.157,.026,.0005,.0005),(.024,-.161,.009,.0007,0),
              (.025,-.168,.002,.0005,-.0005),(.031,-.182,.00075,0,-.0007),
              (.027,-.211,.00075,0,-.0007))])
    exercise(marks, M)
    corrections(marks, M)


def feather(g, M):
    # Bent hollow-looking quill. Two unequal vanes are split along the grain.
    def shaft(t):
        return V((.033*t+.103*t*t, .046*t-.028*t*t, .305*t-.03*t*t))
    line(g, 'Honey', M, [shaft(i/20) for i in range(21)],
         [.00325-.00258*i/20 for i in range(21)], 9, Y)
    for s in BOTH:
        cuts = ((.31,.37,.72), (.55,.59,.85), (.72,.76,.58), (.83,.86,.73)) if s>0 else (
                (.39,.43,.67), (.5,.53,.74), (.69,.72,.86), (.86,.9,.48))
        stations = [(t, 1.) for t in (.25,.275,.32,.37,.415,.48,.57,.66,.739,.81,.894,.93,.97,.991)]
        for t, _, depth in cuts:
            stations.extend([(t-.005,1.),(t,1-depth),(t+.008,1.)])
        rows = []
        for t, amount in sorted(stations):
            a = shaft(t)
            w = (.023 if s<0 else .016)*max(.004,sin(pi*(t-.249)/.744))**.66
            tangent = (shaft(t+.001)-shaft(t)).normalized()
            cross = V((tangent.z, .15, -tangent.x)).normalized()
            mid = a + (cross*s + .93*tangent)*w*.5*amount - Y*.002*amount
            edge = a + (cross*s + .93*tangent)*w*amount - Y*.0009*amount
            rows.append([a-Y*.0005, mid-Y*.00045, edge-Y*.00024, edge+Y*.00024, mid+Y*.00032, a+Y*.0005])
        g.loft('Pearl' if s<0 else 'Linen', M, rows)
        for i in range(12):
            t = .319+i*.051
            if any(abs(t-cut)<.015 for cut,_,_ in cuts):
                continue
            a = shaft(t)
            tangent = (shaft(t+.001)-shaft(t)).normalized()
            cross = V((tangent.z, .15, -tangent.x)).normalized()
            w = (.023 if s<0 else .016)*sin(pi*(t-.249)/.744)**.66
            line(g, 'Linen' if s<0 else 'Pearl', M,
                 [a, a+(cross*s+.93*tangent)*w*.49-Y*.00245,
                  a+(cross*s+.93*tangent)*w*.93-Y*.00161], [.00068,.00039,.00018], 5, Y)


def inkstand(g, small):
    M = T(.358, -.081, .76) @ R(-8)
    turn(g, 'Bronze', M, [(.056, 0),(.063,.003),(.063,.008),(.058,.011),
         (.048,.012),(.042,.016),(.04,.021)], 12)
    turn(g, 'Ink', M, [(.038,.016),(.041,.023),(.05,.03),(.052,.038),(.052,.055),
         (.047,.066),(.034,.073),(.031,.079),(.031,.09),(.028,.094),(.022,.094),
         (.02,.088),(.02,.061)], 12)
    turn(g, 'Brass', M, [(.03,.079),(.035,.081),(.035,.085),(.033,.088),(.035,.091),
         (.035,.095),(.033,.097),(.023,.097),(.022,.094),(.023,.092),(.029,.091)], 20, True)
    for h, r in ((.028,.048),(.059,.051)):
        bead(small, 'Brass', M @ T(0, 0, h), r, .0024, 24)
    for i in range(12):
        B = M @ R(30*i)
        poly(small, 'Bronze', B @ T(0, -.0498, .044) @ FRONT,
             [(0, -.012), (.007, 0), (0, .012), (-.007, 0)], .002)
    # Quill rests against the lip; the point disappears into the ink.
    turn(g, 'Ink', M, [(.0206,.066),(.0206,.072)], 24)
    feather(g, M @ T(.015, 0, .067) @ R(-6))


def lesson(parts, fine_work):
    book = Part('OpenPrimer', DESK)
    ink = fine_work
    pen = Part('QuillAndInk', DESK)
    tools = pen
    parts.extend([book, pen])
    folio(book, ink)
    inkstand(pen, tools)


    # A pegged straightedge, graduations cut into the wood with no lettering.
    Q = T(-.047, .241, .76) @ R(4)
    block(tools, 'Honey', Q, .443, .034, .008, .0017, .005)
    for i in range(-20,21):
        n = .014 if i%5 == 0 else .009 if i%2 == 0 else .005
        block(tools, 'Ebony', Q @ T(.01*i, -.015+n/2, .00745), .0012, n, .00085, 0)
    for s in BOTH:
        block(tools, 'Bronze', Q @ T(s*.216, 0, 0), .012, .036, .009, .001)
        stud(tools, 'Brass', Q @ T(s*.216, 0, .009), .0031)
    line(tools, 'Ebony', Q, [(-.21,.005,.008),(.21,.005,.008)], .00082, 5)
    # Partly curled practice sheet carrying a few light construction arcs.
    S = T(-.533, -.211, .76) @ R(-9)
    rows = []
    for x, rise in [(-.144,.036),(-.151,.031),(-.156,.023),(-.1565,.015),(-.151,.008),(-.14,.002),(-.126,0),(-.108,0),
                    (.066,0),(.132,0),(.144,.002),(.148,.0035)]:
        dx,dz = (.00125,0) if rise>.009 else ((.00062,.00095) if rise>.004 else (0,.00125))
        rows.append([(x,-.097,rise),(x+dx,-.097,rise+dz),
                     (x+dx,.094,rise+dz),(x,.094,rise)])
    book.loft('Parchment', S, rows)
    for i in range(3):
        x = .064
        y = .004
        r = .024+i*.015
        line(ink, 'Leather', S, [(x+u*r,y+v*r,.00129) for u,v in circle(36)],
             .00053, 4, closed=True, depth=.58)
    for i in range(3):
        dx = .061*cos(pi*i/3)
        dy = .061*sin(pi*i/3)
        line(ink, 'Leather', S, [(x-dx, y-dy,.00129),(x+dx,y+dy,.00129)], .00053, 4, depth=.58)
    # A pair of dividers with a laminated brass hinge and fine steel tips.
    P = S @ T(-.095, -.021, .00124) @ R(17)
    for s in BOTH:
        arm = P @ R(s*12)
        poly(tools, 'Bronze', arm @ T(0, 0, .0007), [(.012, .004), (.126,.0025),
             (.142,.005),(.148,0),(.14,-.006),(.048,-.009),(.022,-.007),(.012,-.003)], .0065)
        block(tools, 'Brass', arm @ T(.076,-.001,.0065), .113,.0033,.0018,.00055)
        turn(tools, 'Iron', arm @ T(.137,0,.0043) @ RY(90),
             [(.0038,0),(.0041,.01),(.003,.018),(.00045,.054)], 9)
        turn(tools, 'Brass', arm @ T(.132,0,.004) @ RY(90),
             [(.004,0),(.005,.003),(.005,.012),(.004,.013)], 12)
    turn(tools, 'Brass', P, [(.013, 0),(.017,.002),(.017,.007),(.012,.011),(.01,.012)], 20)
    stud(tools, 'Iron', P @ T(0,0,.012), .0065)
    block(tools, 'Ebony', P @ T(-.022, 0, .001), .032,.012,.008,.002)
    # A pen rest on the writing hand's side. The spare reed lies across two
    # cupped rests and its split nib goes nowhere near the neighbouring pile.
    H = T(.523,-.245,.76) @ R(9)
    block(tools, 'Ebony', H, .299,.072,.011,.003,.025,4)
    panel(tools, 'Brass', H @ T(0,0,.0105), .28,.061,.0024,.0012,.019,3)
    for s in BOTH:
        F = H @ T(s*.083,0,.01)
        turn(tools, 'Bronze', F, [(.015,0),(.016,.003),(.011,.006),(.008,.01),(.01,.013)], 14)
        line(tools, 'Brass', F, [(0,.011*cos(i*pi/12),.023-.01*sin(i*pi/12)) for i in range(13)],
             .003, 7, X)
    J = H @ T(.121,0,.022) @ RY(-90)
    turn(tools, 'Honey', J, [(.003,0),(.00575,.005),(.006,.027),(.006,.188),
         (.0065,.204),(.0055,.211)], 12)
    for z in (.008,.194,.204):
        bead(tools, 'Brass', J @ T(0, 0, z), .006,.00123,12)
    turn(tools, 'Bronze', J, [(.0058,.21),(.0059,.216),(.003,.221)], 10)
    for s in BOTH:
        poly(tools, 'Brass', H @ T(-.099, 0, .021), [(0,0),(-.003,.005*s),
             (-.015,.004*s),(-.029,.00035*s),(-.012,.0004*s)], .0016)
    return book, pen



def passing_cup(g):
    """A light drinking cup left within reach, the ear turned to the room."""
    foot=T(.184,-.171,.83) @ R(-38)
    # The spun wall turns back inside the lip. The lower bead and thumb
    # rest have warmed in colour where the silver plating has worn thin.
    form=[(.029,-.00025),(.036,.0005),(.037,.004),(.034,.007),(.028,.009),
          (.028,.014),(.038,.027),(.044,.051),(.045,.086),(.047,.098),
          (.05,.102),(.05,.105),(.048,.107),(.045,.105),(.044,.1),
          (.042,.087),(.041,.051),(.035,.026),(.025,.016)]
    first=len(g.mi)
    turn(g,'Silver',foot,form,22)
    g.mi[first+44:first+66]=[g.slots.index('Brass')]*22
    # The finger loop leaves space inside for a real grip.
    ear=bez([(.043,0,.088),(.067,0,.106),(.092,0,.1),(.087,0,.073)],8)
    ear+=bez([(.087,0,.073),(.08,0,.041),(.056,0,.027),(.036,0,.032)],8)[1:]
    line(g,'Silver',foot,ear,[.0045+.0011*cos(j*.4) for j in range(len(ear))],8,Y,depth=1.47)
    for x,z in ((.044,.088),(.039,.032)):
        cab_tack(g,'Brass',foot @ T(x,0,z) @ RY(90),.0095)
    line(g,'Brass',foot,[(.049*cos(q),.049*sin(q),.1055)
         for q in [-1.66+i*.103 for i in range(9)]],
         [.00045,.00093,.00136,.00141,.00156,.0013,.00104,.0008,.00033],5)
    # Offset incomplete contact stain from its previous position. Only
    # the visible arc reaches the writing hand's side of the counter.
    for start,end,n in ((1.29,3.86,15),(4.09,4.78,6)):
        line(g,'Honey',T(.145,-.15,.83),
             [(.035*cos(a),.035*sin(a),-.00002) for a in
              (start+(end-start)*j/n for j in range(n+1))],
             [.00046+.0016*sin(pi*j/n)**.57*(.84+.16*cos(4*j)) for j in range(n+1)],
             4,depth=.21)


def ready_towel(g):
    """Separate clean cloth set down from the service side. Its loose tip
    passes over the counter edge, clear of the existing long rail towel."""
    # Y, height above the stand, normal Y/Z, freedom of the hanging end.
    steps=[(-.098,.006,0,1,0),(-.117,.006,0,1,0),(-.16,.006,0,1,0),
           (-.207,.006,0,1,0),(-.258,.006,0,1,0),(-.281,.006,0,1,0),
           (-.29,.005,-.38,.925,0),(-.296,.001,-.8,.6,0),
           (-.299,-.008,-1,0,0),(-.3,-.025,-1,0,.09),
           (-.31,-.088,-1,0,.46),(-.313,-.141,-1,0,.86),
           (-.312,-.163,-1,0,.98),(-.312,-.169,-1,0,1),(-.312,-.184,-1,0,1)]
    def p(u,j,depth=0):
        y,z,dy,dz,slack=steps[j]
        x=.365+.076*u+slack*(.009*sin(3*u)-.019)
        y+=slack*(.01*sin(9*u+slack)+.005*cos(15*u+slack))
        z+=slack*(.025*u+.008*cos(7*u+.5))
        if j<5:
            v=(5-j)/5
            y+=u*v*.009
            z+=.002*v*(1+sin(9*u+v))+.022*v*v*max(0,-u-.37)**2
        return V((x,y-dy*depth,z-dz*depth))
    A=T(0,0,.83)
    us=[j/6 for j in range(-6,7)]
    ids=range(len(steps))
    folded_skin(g,'Pearl',A,[[p(u,j) for j in ids]+[p(u,j,.006) for j in reversed(ids)]
                            for u in us])
    for j,r,m in ((12,.0018,'Linen'),(13,.0031,'Wine'),(14,.0026,'Linen')):
        line(g,m,A,[p(u,j) for u in us],r,5,Y,depth=.51)
    # One hand-turned selvage, the other side folded under.
    line(g,'Linen',A,[p(-1,j,.002) for j in ids],.00265,5,X)


def touched_top(g, table):
    """Thumb wear at the cup, one supporting hand beside the practice sheet,
    and a softer, wider erosion where the forearm rests by the open primer.
    The contact areas are part of the joinery, not separate surface strips.
    """
    if table:
        width, depth, radius, sub, top = 1.6, .8, (.238,.076), 10, .760
        skirt = [(.042,.687),(.033,.69),(.033,.701),(.029,.706),
                 (.018,.71),(.010,.716),(.010,.727),(.003,.731),(0.,.738)]
        # The first group is reached directly from the runner. The last
        # is centred on the place used for writing, just right of the spine.
        spans = [
            [(-.720,0),(-.694,.12),(-.673,.83),(-.657,.94),(-.643,.63),
             (-.629,.76),(-.601,.40),(-.586,.24),(-.561,0)],
            [(-.192,0),(-.158,.31),(-.141,.45),(-.111,.18),(-.072,0)],
            [(.026,0),(.062,.28),(.085,.55),(.132,.78),(.163,.67),
             (.209,.82),(.255,.48),(.292,.21),(.346,0)]]
    else:
        width, depth, radius, sub, top = 1.046, .588, (.083,.083), 4, .830
        skirt = [(.020,.764),(.013,.776),(.013,.787),(.006,.790),(0.,.797)]
        spans = [[(-.013,0),(.029,.18),(.051,.33),(.073,.28),(.088,.54),
                  (.109,.86),(.127,.94),(.160,.79),(.18,.88),(.211,.42),
                  (.228,.33),(.241,.12),(.27,0)]]
    control = [p for group in spans for p in group]
    j0 = 3*(sub+1)
    def profile(t):
        depth = .009+.005*t
        width = (.009 if table else .007)+.012*t
        # A rounded original lip is flattened by use. Taper to thin points,
        # so even a worn edge has no squared-off ends or uniform metal line.
        k = .065+.49*t
        return [(0.,top-depth),(.002+.002*t,top-depth*.39),
                (width*(.58-.42*k),top-depth*(.23+.24*k)),
                (width*(.62+.51*k),top-depth*(.21-.30*k)),(width,top)]
    rows = []
    arc = profile(0.)
    for j,(b,z) in enumerate(skirt+arc):
        r = tuple(max(q*.18,q-b) for q in radius)
        ring = [(x,y,z) for x,y in rect(width-2*b,depth-2*b,r,sub)]
        edge = []
        for x,t in control:
            u,v = (b,z) if j<len(skirt) else profile(t)[j-len(skirt)]
            edge.append((x,-depth*.5+u,v))
        rows.append(ring[:j0]+edge+ring[j0:])
    # Insert the extra stations only in the hand-worked lip. The straight,
    # untouched skirt stays at its original resolution.
    g.loft('Walnut',I,[row[:j0]+row[j0+len(control):] for row in rows[:len(skirt)]])
    lower = list(g.f.pop())
    g.mi.pop()
    first = len(g.f)
    g.loft('Walnut',I,rows[len(skirt):])
    upper = list(reversed(g.f.pop(-2)))
    g.mi.pop(-2)
    pitch = len(upper)
    for k, ((x,t),(x2,t2)) in enumerate(zip(control,control[1:])):
        if t+t2==0: continue
        index = first+2*pitch+j0+k+1
        g.mi[index] = g.slots.index('Honey')
        if table:
            medium = g.slots.index('Oak')
            g.mi[index-pitch] = medium
            if t+t2>.5: g.mi[index+pitch] = medium
            if t+t2>1.4: g.mi[index-2*pitch] = medium
    for i in range(len(lower)):
        j = i if i<j0 else i+len(control)
        if i==j0:
            g.f.append((lower[i-1],lower[i],*reversed(upper[j0-1:j+1])))
        else:
            g.f.append((lower[i-1],lower[i],upper[j],upper[j-1]))
        g.mi.append(g.slots.index('Walnut'))


def daily_towel(g):
    """One folded spare below. A single used cloth has slipped towards the cup."""
    spare = T(-.206,-.040,.164) @ R(-7)
    mould(g,'Linen',spare,.347,.233,.035,[(.021,0),(.005,.004),(0,.026),
          (.004,.046),(.012,.054),(.027,.058)],2)
    # Folded return on the lower shelf, below the drying rail.
    line(g,'Pearl',spare,[(-.158,-.111,.035),(-.127,-.116,.032),
         (.049,-.116,.028),(.152,-.114,.030)],[.001,.004,.004,.002],5,Y)
    M = T(0,-.339,.733)
    ts = (0.,.12,.31,.54,.72,.855,.895,.94,.979,1.)
    def hang(u,t,front,inside):
        k = t**.8
        x = (-.050+.166*u+.011*sin(4*u+.3))*(1-k)
        x += k*((-.089 if front else -.097)+(.19 if front else .168)*u)
        # Material pinched on the near side of the rail fans open below it.
        f = sin(7*u+.68*t)+.48*sin(14*u+.54*t)+.68*cos(4*u-.42*t)
        y = .019-inside+k*((.028 if front else .011)+(.017 if front else .007)*f)
        if front:
            end = -.339-.085*u-.022*sin(4*u-.44)+.067*max(0.,u-.66)/.34
            y += max(0.,u-.7)*.13*t*t
            z = t*end
        else:
            z = t*(-.219+.035*u+.013*sin(5*u))
        return V((x,-y if front else y,z))
    def half(u,inside):
        pts = [hang(u,t,False,inside) for t in (.99,.78,.46,.15)]
        x = hang(u,0.,True,inside).x
        rad = .019-inside
        pts += [V((x,rad*cos(i*pi/7),rad*sin(i*pi/7))) for i in range(8)]
        pts += [hang(u,t,True,inside) for t in ts[1:]]
        return pts
    us = [i/8 for i in range(-8,9)]
    rows = [half(u,0.)+half(u,.005)[::-1] for u in us]
    first = len(g.f)
    folded_skin(g,'Pearl',M,rows)
    pitch = len(rows[0])
    count = pitch*(len(rows)-1)
    p = pitch//2
    for i in range(len(us)-1):
        for j in range(pitch):
            # A single woven wine band and darker underside, all on the closed skin.
            h = min(j,pitch-j)
            if h==p-3:
                colour = 'Wine'
            elif h in (0,p-1,p) or h<4 or i==len(us)-2 or j>p:
                colour = 'Linen'
            else:
                continue
            a = first+i*pitch+j
            g.mi[a] = g.mi[a+count] = g.slots.index(colour)
    # The raised binding follows the cloth back into the seam.
    line(g,'Linen',M,[hang(u,1.,True,.002) for u in us],.0031,5,Y)


def folded_length(iron):
    """The darker return of the same change of clothes, doubled over the pole.
    A long edge is tucked back on itself. Nothing occupies the lower refuge.
    """
    M = T(.50,.041,2.163)
    # The short leaf turns back near one lifted fold. The long leaf and
    # both bottom edges stay on the original samples, including the lining.
    turns = {-.69:.988, -.46:.929, -.30:.904, -.04:.958, .22:.992} if AISLE_BINDING else {}
    def selvedge(u,depth):
        r = .028-depth
        x = .158*u+.018*sin(4*u)
        def fall(t,front):
            side = -1 if front else 1
            k = .57*max(0.,u+.55)
            dx = .047*u*t+.021*t*t
            pleat = .029*cos(8*u-.6*t)+.014*sin(14*u+t)
            dy = t**.63*(.058+pleat if front else .035-.6*pleat)
            dz = (.308+.365*k+.024*sin(8*u+1)+.106*max(0.,-u-.39)) if front else (.70-.04*u+.01*cos(12*u))
            if front and u in turns and t==turns[u]:
                dy -= .085*(1-t)
            return (x+dx,side*(r+dy),-t*dz)
        back=[fall(t,False) for t in (1.,.87,.54,.13)]
        bend=[(x,r*cos(j*pi/5),r*sin(j*pi/5)) for j in range(6)]
        front=[fall(t,True) for t in (.16,.46,.80,turns.get(u,.957),1.)]
        return back+bend+front
    samples=(-1.,-.86,-.69,-.46,-.30,-.04,.22,.41,.56,.81,1.)
    rows = [selvedge(u,0)+selvedge(u,.0085)[::-1] for u in samples]
    start = len(iron.mi)
    folded_skin(iron,'Wine',M,rows)
    if AISLE_BINDING:
        lining = iron.slots.index('Linen')
        pitch = len(rows[0])
        split = pitch*(len(rows)-1)
        # folded_skin splits each quad into two runs of triangles. Carry
        # flax over the lip and back under it, ending inside the fold.
        for i,(a,b) in enumerate(zip(samples,samples[1:])):
            if a in turns and b in turns:
                hem = start+i*pitch+pitch//2
                for j in (hem-1,hem,hem+1):
                    iron.mi[j] = iron.mi[j+split] = lining


def washstand(parts):
    """One personal setting. The ewer and catch basin are carried on separate feet."""
    g = Part('Washstand', STAND)
    parts.append(g)
    # Twin end frames with a tenoned shelf and a projecting drying rail.
    if DAILY_CARE:
        g.slots.extend(['Walnut','Honey','Brass','Linen','Pearl','Wine','Silver','Copper'])
        touched_top(g,False)
    else:
        mould(g, 'Walnut', I, 1.046, .588, .083, [(.02,.764),(.013,.776),(.013,.787),
              (.006,.79),(0,.797),(0,.821),(.007,.83)], 4)
    mould(g, 'Honey', I, 1.024, .566, .072, [(.005,.777),(0,.78),(0,.788),(.005,.79)], 4)
    for s in BOTH:
        for t in BOTH:
            leg = T(s*.431,t*.203,0)
            turn(g, 'Walnut', leg, [(.037,-.005),(.043,.002),(.043,.022),(.027,.05),
                 (.026,.087),(.039,.114),(.044,.123),(.044,.175),(.031,.188),
                 (.025,.222),(.032,.546),(.044,.588),(.044,.608),(.033,.628),
                 (.031,.652),(.049,.681),(.048,.72)], 12)
            turn(g, 'Brass', leg, [(.03,.621),(.039,.625),(.039,.639),(.03,.642)], 12)
            block(g, 'Walnut', leg @ T(0,0,.684), .094,.094,.084,.008)
        block(g,'Walnut',T(0,.21*s,.701),.85,.044,.067,.005)
        block(g,'Walnut',T(.432*s,0,.701),.051,.406,.067,.005)
        block(g,'Honey',T(0,.212*s,.696),.79,.047,.012,.002)
    for i in range(4):
        block(g,'Walnut',T(0,(i-1.5)*.107,.13),.875,.101,.034,.004)
    for s in BOTH:
        block(g,'Walnut',T(.431*s,0,.114),.053,.456,.038,.005)
        P = T(-.125+.294*s,-.229,.733) @ FRONT
        turn(g,'Brass',P,[(.025,0),(.023,.009),(.013,.016),(.01,.09),(.016,.11),(.014,.122)],12)
        stud(g,'Brass',P @ T(0,0,.12),.013)
    turn(g,'Honey',T(-.444,-.339,.733) @ RY(90),[(.012,0),(.016,.009),(.0146,.03),
         (.0146,.608),(.016,.629),(.012,.638)],14)
    if DAILY_CARE:
        daily_towel(g)
    else:
        # The fresh stack below gives a scale reference for the used cloth above.
        for j in range(3):
            M=T(-.143+.013*sin(5*j),-.02+j*.006,.164+j*.046) @ R((1,-6,-2)[j])
            mould(g,'Linen' if j==0 else 'Pearl',M,.363,.25,.04,[(.017,-.002),(.006,.003),
                  (0,.014),(0,.03),(.006,.041),(.022,.047)],3)
            line(g,'Linen',M,[(-.158,-.124,.024),(0,-.124,.022),(.158,-.124,.024)],.0028,5,Y)
        # The longer front tail is gathered on the rail, then released under gravity.
        towel = T(-.119, -.339,.733)
        def sling(u, y, z, wave, end):
            x = u*(.174+.018*wave)+.018*wave*wave-.006*sin(5*u)
            return V((x,y+wave*(.012*cos(10*u+.6*wave)+.007*sin(16*u+wave)),
                      z+end*(.014*sin(5*u)+.006*sin(14*u)+.022*u)))
        rail = [(.029,-.296,.62,.79),(.026,-.258,.42,.61),(.02,-.1,.29,.28),(.016,0,0,0)]
        rail.extend((.016*cos(j*pi/8),.016*sin(j*pi/8),0,0) for j in range(1,9))
        rail += [(-.018,-.049,.19,.06),(-.025,-.17,.46,.23),(-.03,-.261,.83,.61),
                 (-.033,-.39,1.,.93),(-.033,-.431,1.,1.)]
        def cloth_row(u):
            side = [sling(u,*q) for q in rail]
            rev = [sling(u,y*.854 if abs(z)<.05 and z>=0 else y-(.0027 if y>0 else -.0027),
                         z*.844 if z>0 else z,w,f) for y,z,w,f in rail]
            return side+rev[::-1]
        g.loft('Pearl',towel,[cloth_row(j/10) for j in range(-10,11)])
        for z,th,m in [(-.431,.003,'Linen'),(-.398,.004,'Wine'),(-.384,.0018,'Wine')]:
            k=max(0.,min(1.,(-z-.39)/.041))
            row=[sling(j/10,-.033,z,1.,.93+.07*k) for j in range(-10,11)]
            line(g,m,towel,row,th,6,Y,depth=.68)
        for s in BOTH:
            line(g,'Linen',towel,[sling(s,*q) for q in rail],.003,5,X)
    passing_cup(g)
    if not DAILY_CARE:
        ready_towel(g)
    # Hammered drip tray and a deep rolled wash bowl. The inside of the bowl
    # returns to the foot and is modelled all the way down to its well.
    B = T(-.157,.014,.83)
    turn(g,'Copper',B,[(.198,0),(.22,.003),(.244,.017),(.245,.021),(.241,.023),
         (.219,.008),(.193,.006)],36)
    turn(g,'Copper',B,[(.092,.005),(.108,.011),(.109,.019),(.102,.026),
         (.122,.034),(.149,.047),(.177,.072),(.195,.097),(.207,.127),
         (.215,.137),(.226,.14),(.229,.147),(.226,.153),(.217,.154),
         (.21,.15),(.2,.132),(.188,.101),(.169,.078),(.143,.056),(.109,.04),(.078,.036)],40)
    bead(g,'Brass',B @ T(0,0,.152),.223,.004,40)
    for s in BOTH:
        H=B @ T(s*.205,0,.121) @ R(s*90) @ FRONT
        line(g,'Brass',H,[(.061*cos(t),-.008+.016*sin(t),.001+.04*sin(t))
             for t in (pi*j/14 for j in range(15))],.0065,8,Y)
        for t in BOTH:
            stud(g,'Brass',H @ T(.06*t,-.008,-.008),.014)
    # Fluted belly, long throat, pinched pouring lip and a chased loop handle.
    J=T(.266,.021,.83) @ R(9)
    turn(g,'Brass',J,[(.079,0),(.085,.006),(.084,.013),(.063,.023),(.059,.036),(.064,.043)],24)
    cs=circle(36)
    shape=[(.059,.035),(.081,.049),(.104,.074),(.117,.113),(.12,.148),(.117,.174),
           (.107,.203),(.086,.235),(.061,.266),(.048,.299),(.044,.333),(.047,.377),
           (.059,.412),(.071,.432),(.075,.444),(.073,.45),
           (.066,.45),(.063,.436),(.052,.417),(.041,.38),(.038,.331),
           (.042,.299),(.057,.259),(.082,.23),(.101,.198),(.11,.171),
           (.112,.148),(.109,.114),(.097,.079),(.078,.058),(.055,.047)]
    def lip(u,v,r,z):
        peak=max(0.,-u)**18*max(0.,(z-.374)/.076)**1.85
        return V((u*r-.065*peak,v*r*(1-.35*peak),z+.039*peak))
    g.loft('Copper',J,[[lip(u,v,r+(0.0023*cos(pi*2*i/3) if .07<z<.24 else 0),z)
                       for i,(u,v) in enumerate(cs)] for r,z in shape])
    line(g,'Brass',J,[lip(u,v,.071,.449) for u,v in cs],.0045,7,closed=True)
    for z,r in ((.041,.067),(.253,.072),(.368,.047)):
        bead(g,'Brass',J @ T(0,0,z),r,.005,24)
    for j in range(12):
        line(g,'Copper',J @ R(30*j),[(r+.001,0,z) for r,z in shape[2:9]],
             [.002,.004,.006,.006,.005,.0035,.0018],5,X)
    for z,r in ((.193,.107),(.381,.046)):
        stud(g,'Brass',J @ T(r,0,z) @ RY(90),.022)
    handle=bez([(.048,0,.381),(.113,0,.39),(.18,0,.461),(.184,0,.369)],12)
    handle+=bez([(.184,0,.369),(.189,0,.287),(.126,0,.251),(.112,0,.189)],13)[1:]
    line(g,'Brass',J,handle,[.011+.003*cos(i*.52) for i in range(len(handle))],9,Y,depth=1.28)
    for i in (4,7,20):
        p=handle[i]
        stud(g,'Copper',J @ T(*p) @ FRONT @ T(0,0,.009),.006)



def rub_table_edge(g):
    # Profiles follow the convex edge of the solid top. On the writing side a
    # forearm has rubbed through the old colour in isolated strips.
    for a,b,seed in ((.035,.229,0),(.244,.321,2),(-.142,-.094,1)):
        rows=[]
        for i in range(21):
            x=a+(b-a)*i/20
            k=.06+sin(i*pi/20)**.7*(.74+.14*cos(i*1.42+seed)+.062*sin(i*4))
            rows.append([(x,-.397-.0041*k,.757-.008*k),
                         (x,-.397-.0025*k,.757-.003*k),
                         (x,-.397-.0004*k,.757+.0007*k),
                         (x,-.397+.005*k,.757+.0032*k),
                         (x,-.397+.008*k,.757+.0033*k),
                         (x,-.397+.004*k,.757-.0003*k),
                         (x,-.397+.001*k,.757-.004*k)])
        g.loft('Oak',I,rows)
    for x,y,w in ((.103,-.383,.024),(.145,-.382,.054),(.171,-.375,.028),(.246,-.387,.02)):
        line(g,'Oak',I,[(x-w*.7,y+.002,.75994),(x,y,.76),(x+w*.5,y+.001,.75996)],
             [.00047,.00125,.00055],5,depth=.43)


def corrections(g, M):
    # A compass slips, the student strikes the misplaced arc, a finer line
    # restores it. Three transferred drops sit beside the writing hand.
    for k in (0,1):
        pts=[]
        for i in range(16):
            t=pi*(.11+.85*i/15)
            pts.append((.147+(.038-.003*k)*cos(t)+.0008*sin(i*1.47),
                        -.044+(.042-.004*k)*sin(t)+.001*cos(i*.8)))
        stroke(g,M,pts,.00198 if k==0 else .00132,'Ink' if k==0 else 'Leather')
    stroke(g,M,[(.103,-.081),(.117,-.069),(.154,-.026),(.171,-.008),(.19,.006)],.00284,'Wine')
    stroke(g,M,[(.119,-.010),(.156,-.055),(.184,-.075)],.00205,'Wine')
    for x,y,r in ((.17,-.089,.005),(.177,-.095,.0021),(.181,-.086,.0016),(.166,-.094,.0014)):
        g.loft('Ink',M, [[(x+u*r*k,y+v*r*k*1.18,page_z(x+u*r*k)+z)
                         for u,v in circle(9)] for k,z in [(1.,-.00046),(.91,.00052)]])
    for x,y,dx in ((-.075,-.086,.032),(-.077,-.089,.028),(.113,.107,.044)):
        stroke(g,M,[(x,y),(x+.36*dx,y-.003),(x+dx,y-.006)],.0012,'Leather')



class ScoredDoors(Part):
    """Keep the original flat normal outside the four cut lips."""
    def finish(self):
        obj=super().finish()
        for i in self.stile_faces:
            obj.data.polygons[i].use_smooth=False
        obj.data.update()
        return obj


def continue_cuts(doors, stile_face):
    """Follow the two existing turned nicks round onto the exposed palm face.
    Z is unchanged at the entry. Leave a low, blunted pocket and a crisper high lip.
    """
    from mathutils.geometry import tessellate_polygon
    # Find the outside stile face by geometry, independent of loft indexing.
    ids=[i for i in range(stile_face-25,stile_face+1)
         if all(abs(doors.v[j].x+.0035)<.00001 for j in doors.f[i])]
    assert len(ids)==1
    face=ids[0]
    loops=[doors.f[face]]
    def vertex(y,z,depth=0.):
        doors.v.append(V((-.0035-depth,y,z)))
        return len(doors.v)-1
    def add(tri,material):
        doors.f.append(tri)
        if material not in doors.slots:doors.slots.append(material)
        doors.mi.append(doors.slots.index(material))
    for low,h in ((True,.978),(False,1.621)):
        tip=vertex(-.263,h+(-.003 if low else .001))
        end=vertex(-.218 if low else -.222,h+(-.012 if low else .008))
        stations = ((-.257,-.0038,.0064,.0033),(-.245,-.0041,.0087,.0044),
                    (-.231,-.009,.0057,.0028)) if low else (
                    (-.258,.0019,.0084,.0049),(-.248,.0046,.0093,.0052),
                    (-.233,.0051,.0064,.0041))
        # The lower sloping face catches the old top light. The opposite wall
        # stays dark. Both collapse into the original board at the ends.
        rows=[(vertex(y,h+z-w),vertex(y,h+z+.18*w,d),vertex(y,h+z+.84*w))
              for y,z,w,d in stations]
        loops.append([tip]+[r[2] for r in rows]+[end]+[r[0] for r in reversed(rows)])
        for k,name in enumerate(('Oak','Walnut')):
            add((tip,rows[0][k],rows[0][k+1]),name)
            for a,b in zip(rows,rows[1:]):
                add((a[k],b[k],b[k+1],a[k+1]),name)
            add((rows[-1][k],end,rows[-1][k+1]),name)
    ids=[i for loop in loops for i in loop]
    plane=[[V((doors.v[i].y,doors.v[i].z,0)) for i in loop] for loop in loops]
    tris=[tuple(ids[i] for i in tri) for tri in tessellate_polygon(plane)]
    assert len(tris)==len(ids)+2
    doors.stile_faces += [face]+list(range(len(doors.f),len(doors.f)+len(tris)-1))
    doors.f[face]=tris[0]
    for tri in tris[1:]:add(tri,'Oak')


def door_wear(g, side, doors, stile_face):
    cuts=[]
    # Thin sapwood bordering the meeting rails catches existing raking light.
    F = T(side*.013,-.273,1.255) @ FRONT
    block(g,'Honey',F,.009,2.064,.004,.0013)
    for j,h in enumerate((.924,.978,1.066,1.079,1.141,1.208,1.242,1.463,1.488,1.549,1.621)):
        if side>0: continue
        a,b=-.09+.008*cos(4*j),-.05+.014*sin(7*j)
        # Blade pulls apart the fibres at the centre of the notch.
        if j in (0,4,8,9,10): b+=.011
        F=T(0,-.274,h) @ FRONT
        if j in (2,4,6,9):
            # Seat the surviving fibres in a shallow cut in the stile.
            # Keep the old start, kink and end. The lower lip has rolled
            # under a fingertip, the steep wall above it retains a shadow.
            def point(x,y,z=0):
                doors.v.append(F @ V((x,y,z)))
                return len(doors.v)-1
            first=point(a,.003*sin(j))
            last=point(b,.004*cos(j))
            mid=a+.012
            gap=.47+.13*sin(5*j)
            rows=[]
            fibre=[]
            for t,width,depth in ((0,1.,.93),(gap-.13,.84,.78),
                                  (gap,.58,.43),(gap+.19,.75,1.)):
                x=mid+(b-mid)*t
                y=.001+(.004*cos(j)-.001)*t
                w=.00325*width
                p=.00245*depth
                rows.append([point(x,y-w),point(x,y-.67*w,-.12*p),
                             point(x,y+.34*w,-p),point(x,y+w)])
                sink=.38 if t==gap else 0
                fibre.append([V((x,y+s*w,(z-sink)*p)) for s,z in
                              ((-.93,.04),(.23,-.69),(-.31,-1.21))])
            cuts.append([first]+[r[-1] for r in rows]+[last]+[r[0] for r in reversed(rows)])
            start=len(doors.f)
            for k in range(3):
                doors.f.append((first,rows[0][k],rows[0][k+1]))
                for l,r in zip(rows,rows[1:]):
                    doors.f.append((l[k],r[k],r[k+1],l[k+1]))
                doors.f.append((rows[-1][k],last,rows[-1][k+1]))
            doors.mi.extend([doors.slots.index('Oak')]*(len(doors.f)-start))
            # Let each splinter die just short of the tip of the cut.
            head=V((a,.003*sin(j),0))
            tail=V((b,.004*cos(j),0))
            g.loft('Honey',F,[[head.lerp(v,.09) for v in fibre[0]]]+fibre+
                   [[tail.lerp(v,.13) for v in fibre[-1]]])
            continue
        if j in (1,10):
            # The old nicks fade around the 4 mm bevel onto the palm side.
            # Each triangular section straddles the wood, even at both mitres.
            low = j==1
            end = .004*cos(j)
            turn = -.002 if low else .001
            rows = []
            def nick(x, y, rise, w, d, nx, ny):
                rows.append([(x+nx*r, y+ny*r, h+rise+w*t) for r,t in
                             ((-.0006,-1.), (d,-.22), (-.0006,.79))])
            nick(a, -.274, .003*sin(j), .001, .00018, 0,-1)
            nick(a+.012, -.274, .001, .0042, .0022, 0,-1)
            nick(b, -.274, end, .0029, .0014, 0,-1)
            nick(-.0075, -.274, turn, .0039, .0016, .414,-1)
            nick(-.0035, -.270, turn-.0006, .0053, .0021, 1,-.414)
            if low:
                side_nicks = ((-.262,-.004,.0052,.0021),(-.256,-.0043,.0031,.0012),
                              (-.249,-.005,.0036,.0016),(-.231,-.010,.0005,.0001))
            else:
                side_nicks = ((-.265,.001,.0038,.0017),(-.259,.0039,.0049,.0021),
                              (-.254,.004,.0028,.0014),(-.246,.005,.0005,.0001))
            if AISLE_BINDING:
                # Rolled fibres continue along the lower lip of each recess.
                # Seat the base into the oak, leaving the walnut wall visible.
                side_nicks = ((-.264,-.004,.0033,.0012),(-.257,-.0094,.0038,.00125),
                              (-.245,-.0122,.0047,.0015),(-.231,-.0144,.0019,.0007)) if low else (
                              (-.265,.001,.0036,.0016),(-.258,-.0055,.0048,.0018),
                              (-.248,-.0039,.0053,.0021),(-.233,-.0006,.0028,.0011))
            for y,z,w,d in side_nicks:
                nick(-.0035,y,z,w,d,1,0)
            g.loft('Honey',I,rows)
            continue
        line(g,'Honey',F,[(a,.003*sin(j),-.00045),
             (a+.012,.001,.0011),(b,.004*cos(j),-.0002)],[.001,.0032,.00139],5)
    if side < 0:
        # Tessellate just the flat face around the four original cuts.
        from mathutils.geometry import tessellate_polygon
        loops=[doors.f[stile_face]]+cuts
        indices=[v for loop in loops for v in loop]
        xy=[[V((doors.v[i].x,doors.v[i].z,0)) for i in loop] for loop in loops]
        faces=[tuple(indices[i] for i in tri) for tri in tessellate_polygon(xy)]
        assert len(faces)==len(indices)+2*len(cuts)-2
        doors.stile_faces=[stile_face]+list(range(len(doors.f),len(doors.f)+len(faces)-1))
        doors.f[stile_face]=faces[0]
        doors.f.extend(faces[1:])
        doors.mi.extend([doors.mi[stile_face]]*(len(faces)-1))
        if AISLE_BINDING:
            continue_cuts(doors, stile_face)
        hanging_band(g)
        return
    # Scratched varnish around the working keyway and a worn lower thumb lip.
    for i in range(5):
        L=T(.061,-.274,1.155) @ FRONT @ R(-64+i*25)
        line(g,'Honey',L,[(0,-.015,0),(.001,-.033,0),(.005,-.059+.006*sin(i*3),0)],
             [.0018,.0013,.00063],5)
    K = T(.061,-.283,1.155) @ FRONT
    line(g,'Brass',K,[(-.019,-.023,0),(-.012,-.027,.004),(0,-.03,.005),
         (.016,-.026,.003),(.019,-.023,0)],.0038,7)
    for sy in BOTH:
        line(g,'Brass',K,[(sy*.011,-.017,0),(sy*.009,.001,0),(sy*.013,.011,0),
             (sy*.008,.018,0),(0,.02,0)],.00195,6)


def hanging_band(g):
    """Old fastening studs under a raised cleat. A ceremonial sash let out by hand."""
    M = T(-.394,-.283,1.683)
    for s in BOTH:
        A=M @ T(.068*s,.038,0) @ FRONT
        turn(g,'Bronze',A,[(.018,0),(.021,.022),(.021,.029),(.014,.036),
             (.009,.046),(.01,.102),(.016,.11),(.013,.127)],12)
        stud(g,'Brass',A @ T(0,0,.127),.012)
        for z in (-.23,-.426):
            # Remnants of the shorter mounting, now offset by the let-out folds.
            stud(g,'Bronze',M @ T(.132*s,.038,z) @ FRONT,.007)
    turn(g,'Brass',M @ T(-.081,-.074,0) @ RY(90),
         [(.012,0),(.014,.005),(.012,.018),(.012,.145),(.014,.158),(.012,.162)],12)
    # Continuous fabric over the rod. Each tail leaves it at a different angle.
    def point(u,t,front):
        s=1 if front else -1
        w=.053+.031*sin(t*pi*.53)
        x=(.039 if front else -.089)*sin(t*pi*.5)+w*u
        # The tighter first fold keeps air between the two returning tails.
        # A loose fold used to pass through its mate just below the rail.
        wave=.012*cos(8*u+t*2.5)+.008*sin(13*u-3*t)
        y=-.074-s*(.014+.018*t+.004*sin(pi*t))+min(1,2.33*t)*wave
        z=-(.786 if front else .624)*t + t*(.022*sin(3*u+t)-.021*s*u)
        return V((x,y,z))
    def path(u,inside):
        ts = [0,.042,.11,.21,.37,.54,.68,.77,.87,.92,.97,1.]
        old = [point(u,t,False)-Y*inside for t in ts]
        new = [point(u,t,True)+Y*inside for t in ts]
        arc = [V((u*.053,-.074+(.014-inside)*cos(i*pi/8),(.014-inside)*sin(i*pi/8)))
               for i in range(1,8)]
        return old[::-1]+arc+new
    folded_skin(g,'Wine' if DAILY_CARE else 'Pearl',M,[path(i/8,0.)+path(i/8,.003)[::-1] for i in range(-8,9)])
    for s in BOTH:
        line(g,'Linen',M,path(s,.0012),.0031,4,X)
    # Former hems and mending stitches sit above the gilt border and fringe.
    for front in (False,True):
        for t,w,m in ((.77,.0027,'Linen'),(.87,.0023,'Linen'),(.92,.008,'Linen'),
                      (.967,.006,'Brass'),(1.,.0031,'Linen')):
            row=[point(i/8,t,front) for i in range(-8,9)]
            line(g,m,M,row,w,4,Y,depth=.55)
        for j in range(11):
            p=point(j/5-.98,1.,front)
            L=.027+.009*sin(3.6*j)
            line(g,'Linen',M,[p+Z*.005,p+V((.001,.001,-L*.34)),p+V((.003*sin(j),.002,-L))],
                 [.00345,.0041,.0019],5,Y)
    for j in range(7):
        p=point(.125*j-.75,.77,True)
        line(g,'Honey',M,[p+V((-.001,.0012,-.006)),p-Y*.004,p+V((.002,.0012,.006))],.00135,5,Y)


def _box_distance(p, box):
    x, y, _ = R(-box['yaw']) @ (V(p) - V(box['center']))
    return hypot(max(0, abs(x)-.5*box['size'][0]), max(0, abs(y)-.5*box['size'][1]))


def _audit(objects):
    """Run on every generation, in both isolated and assembly builds."""
    triangles = slots = 0
    assert len(objects) == len({o.name for o in objects})
    for obj in objects:
        me = obj.data
        assert obj.type == 'MESH' and not obj.parent and not obj.modifiers
        assert obj.name.startswith('R01_C_') and obj.matrix_world.to_3x3().determinant() > .999
        assert 1 <= len(me.materials) <= 8 and all(m.name in SWATCH for m in me.materials)
        assert set(p.material_index for p in me.polygons) == set(range(len(me.materials)))
        assert all(p.area > 1e-10 and .999 < p.normal.length < 1.001 for p in me.polygons), obj.name
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            assert t.area > 1.e-10 and t.normal.dot(me.polygons[t.polygon_index].normal) > 0, (
                obj.name, t.polygon_index, t.area)
        assert all(v.normal.length > .99 for v in me.vertices), obj.name
        triangles += len(me.loop_triangles)
        slots += len(me.materials)
        world = [obj.matrix_world @ v.co for v in me.vertices]
        for p in world:
            assert all(map(isfinite, p)) and 4 < abs(p.x) < 6.7 and -12.4 < p.y < (-7.78 if 'Washstand' in obj.name else -9.6)
            assert 12.994 < p.z < 15.521 and hypot(p.x,p.y+8.5) < 7.27, (obj.name, tuple(p))
        if obj.name.endswith(('WritingTable', 'ReadingChair', 'WardrobeCase', 'Washstand')):
            assert min(p.z for p in world) <= 13
        if obj.name.endswith('TwinFlames'):
            assert me.materials[0].name == 'Flame' and len(me.materials) == 1
            for x, y, z in ((.28,.22,1.004),(.36,.14,.914)):
                wick = DESK @ V((x,y,z))
                assert min((p-wick).length for p in world) < .004
    assert 10 <= len(objects) <= 60 and 0 < triangles <= 120000 and slots <= 64, (len(objects), triangles, slots)
    boxes = json.loads((ROOT/'colliders.json').read_text(encoding='utf-8-sig'))
    for b in boxes:
        assert b['room'] == 'R01' and b['group'] == 'C' and min(b['size']) > 0
        assert abs(b['center'][0]) - .5*hypot(*b['size'][:2]) > 3.8
    # SiteAudit #52. The plinth is a walkable step, not a full-height
    # obstacle. The first 1.56 m probe heads due west (east after a flip).
    landings = [b for b in boxes if _box_distance(PRESS.translation, b) < .001]
    assert len(landings) == 1
    top = landings[0]['center'][2] + .5*landings[0]['size'][2]
    assert abs(top - 13.207) < .0001 and 0 < top - 13 < .34
    sides = [b for b in boxes if b is not landings[0]]
    for i in range(53):
        p = PRESS.translation + X*(.03*i)
        assert min(_box_distance(p, b) for b in sides) > .30
    # Leave the approved hide anchor, sign, spawn and two-metre lamp approach
    # usable by the 0.27 m controller. Mirroring both sets preserves distances.
    for point in [(-5.75,-10.9,13), (1.95,-14.1,13), (1.6,-7,13), (6.75,-11.35,13)]:
        assert min(_box_distance(point, b) for b in (sides if point[0] == -5.75 else boxes)) > .27
    approach = DESK @ V((1.18, -.614, 0))
    assert (approach-V((6.75,-11.35,13))).length < 2.4
    assert min(_box_distance(approach, b) for b in boxes) > .30
    assert (CHAIR.to_3x3() @ Y).dot(DESK.to_3x3() @ Y) > .998
    print('R01 workshop:', len(objects), 'meshes,', triangles, 'triangles,',
          slots, 'material slots,', len(boxes), 'contact boxes')


def build():
    """Generate only original meshes; scene clearing and export belong to the caller."""
    parts = []
    for make in (desk, chair, press, candles, washstand):
        make(parts)
    fine = Part('FineCompassStudiesAndLinen', DESK)
    parts.append(fine)
    leaves, metal = lesson(parts, fine)
    library(parts, leaves, metal)
    objects = [batch.finish() for batch in parts]
    bpy.context.view_layer.update()
    _audit(objects)
