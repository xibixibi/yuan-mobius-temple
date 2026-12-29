"""North bay, R01. Developed arc u, height z and relief d in metres.
All stone and joinery are modelled in the round, without decals or lighting.
"""
import math
from math import sin, cos, pi, hypot, atan2
import bpy
import bmesh

WALL = 7.5
CY = -8.5
PALETTE = {
    'Verdant': (.046, .083, .073), 'Basalt': (.084, .071, .072),
    'Walnut': (.139, .061, .027), 'Bronze': (.245, .117, .039),
    'Ashlar': (.411, .345, .260), 'Ivory': (.609, .510, .384),
    'Gilt': (.56, .293, .067)
}


def point(u, z, d):
    r = WALL-d
    return (r*sin(u/WALL), CY+r*cos(u/WALL), z)


def material(key):
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.diffuse_color = (*PALETTE[key], 1.)
        if key in ('Gilt', 'Bronze'):
            m.metallic, m.roughness = .69, .41
    return m


def stations(a, b, n):
    return [a+(b-a)*i/n for i in range(n+1)]


def cubic(nodes, t):
    q = 1.-t
    weights = (q**3, 3*t*q*q, 3*t*t*q, t**3)
    return tuple(sum(w*v for w, v in zip(weights, col)) for col in zip(*nodes))


def axes(nodes, t):
    u, z = cubic(nodes, t)
    a, b = cubic(nodes, t-.0001)
    c, e = cubic(nodes, t+.0001)
    l = hypot(e-b, c-a)
    return u, z, (e-b)/l, (a-c)/l


class Assembly:
    """Each bearing, leaf and run of moulding is its own closed casting."""
    def __init__(self, name):
        self.name = 'R01_S_'+name
        self.v, self.f, self.tags, self.keys = [], [], [], []

    def face(self, indices, key):
        if key not in self.keys:
            self.keys.append(key)
        self.f.append(tuple(indices))
        self.tags.append(self.keys.index(key))

    def loft(self, rows, key, edge=None):
        n = len(rows[0])
        start = len(self.v)
        assert len(rows)>1 and n>=3
        for i, row in enumerate(rows):
            assert len(row)==n
            self.v.extend(point(*v) for v in row)
            if not i:
                continue
            for j in range(n):
                k = start+(i-1)*n
                a, b = k+j, k+(j+1)%n
                kind = edge(i-1, j) if edge else None
                self.face((a,b,b+n,a+n), kind or key)
        self.face(reversed(range(start, start+n)), key)
        self.face(range(len(self.v)-n, len(self.v)), key)

    def ledge(self, left, right, section, key, bands=None):
        count = max(2, math.ceil((right-left)/.125))
        self.loft([[(u,z,d) for z,d in section] for u in stations(left,right,count)],
                  key, lambda i,j:(bands or {}).get(j))

    def stud(self, u, z, d, size, n=10):
        # Square shank, collared setting, cut head. The shank is bedded in the rail.
        pr = [(-.38,.81),(.08,1.),(.26,.96),(.32,.76),(.34,.61),(.67,.53),(.83,.32)]
        self.loft([[(u+size*r*cos(a*2*pi/n),z+size*r*sin(a*2*pi/n),d+size*h)
                    for a in range(n)] for h,r in pr], 'Bronze',
                  lambda i,j:'Gilt' if i in (2,5) else None)

    def finish(self):
        mesh = bpy.data.meshes.new(self.name)
        for key in self.keys:
            mesh.materials.append(material(key))
        mesh.from_pydata(self.v, [], self.f)
        mesh.polygons.foreach_set('material_index', self.tags)
        assert not mesh.validate(), self.name
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        for f in bm.faces:
            f.smooth = True
        for edge in bm.edges:
            assert edge.is_manifold and edge.is_contiguous, self.name
            edge.smooth = edge.calc_face_angle() < math.radians(36)
        assert bm.calc_volume(signed=True) > 0
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.calc_loop_triangles()
        assert all(t.area>1e-10 and t.normal.length>.999 for t in mesh.loop_triangles), self.name
        assert all(n.vector.length>.999 for n in mesh.corner_normals), self.name
        ob = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# Each short diagonal is a cut through the cornice, not a separate finial.
SHOULDER = ((0.,18.530),(.844,18.530),(.873,18.475),(1.296,18.475),
            (1.337,18.363),(1.777,18.363),(1.818,18.232),(2.165,18.232),
            (2.205,18.068),(2.366,18.068),(2.405,17.948),(2.472,17.948))
STILE = 1.464
SPRING = 17.465


def back():
    p = Assembly('CrownDossal')
    # A single continuous T-shaped field. The curved sides are cut back
    # below the shoulder so the moon brackets still sit on bare masonry.
    cuts = sorted(set([u for u,z in SHOULDER]+[STILE]))
    def height(u):
        for (x,y),(xx,yy) in zip(SHOULDER,SHOULDER[1:]):
            if x<=u<=xx:
                return y+(u-x)/(xx-x)*(yy-y)
        raise ValueError(u)
    half = [0.]
    for a,b in zip(cuts,cuts[1:]):
        half += stations(a,b,math.ceil((b-a)/.123))[1:]
    us = [-x for x in half[:0:-1]]+half
    verts, rim = {}, {}
    def index(u,z):
        key = (u,z)
        if key not in verts:
            verts[key] = len(p.v)
            p.v.extend([point(u,z,d) for d in (.028,.108)])
        return verts[key]
    def cell(a,b,c,d):
        front = [index(*q) for q in (a,b,c,d)]
        p.face(front, 'Basalt')
        p.face([x+1 for x in front[::-1]], 'Verdant')
        for i,x in enumerate(front):
            y = front[i-1]
            if (x,y) in rim:
                del rim[x,y]
            else:
                rim[y,x] = True
    for a,b in zip(us,us[1:]):
        if max(abs(a),abs(b))<=STILE:
            cell((a,15.035),(b,15.035),(b,SPRING),(a,SPRING))
        cell((a,SPRING),(b,SPRING),(b,height(abs(b))-.034),(a,height(abs(a))-.034))
    for a,b in rim:
        p.face((a,b,b+1,a+1),'Walnut')
    # Raked cap over a recessed dark quirk. The coping returns into each end block.
    section = [(-.106,.061),(-.105,.156),(-.095,.167),(-.080,.167),(-.072,.153),
               (-.056,.153),(-.043,.186),(-.035,.188),(-.013,.188),(0,.174),(0,.042),(-.012,.019)]
    p.loft([[(u,height(abs(u))+z,d) for z,d in section] for u in us], 'Walnut',
           lambda i,j: {1:'Bronze',4:'Basalt',7:'Bronze'}.get(j))
    for s in (-1,1):
        # Drawbored hangers lock the rear of the slab into four masonry beds.
        for u,z,w in ((.984,15.234,.218),(1.296,17.310,.18),
                      (1.993,17.672,.20),(.58,18.140,.182)):
            p.ledge(s*u-w/2,s*u+w/2,[(z-.085,-.052),(z-.085,.053),
                     (z+.079,.053),(z+.092,-.052)],'Bronze')
        # The shoulder lintel overhangs the stiles. Leave a true undercut.
        p.ledge(*sorted((s*1.738,s*2.479)),[(17.447,.018),(17.447,.177),
            (17.465,.199),(17.490,.199),(17.497,.183),(17.508,.174),
            (17.520,.174),(17.538,.203),(17.562,.203),(17.571,.19),
            (17.571,.060)],'Walnut',{1:'Bronze',4:'Basalt',7:'Bronze'})
        # End cheeks and a deep fillet wrap both ends of the coping.
        def jamb(u,w,z0,z1,d):
            contour = [(-w,.055),(-w,d-.025),(-w+.016,d),(w-.016,d),
                       (w,d-.025),(w,.055)]
            p.loft([[(s*(u+v),z,k) for v,k in contour] for z in (z0,z1)],
                   'Walnut',lambda i,j:'Bronze' if j==3 else None)
        jamb(2.416,.058,17.521,17.869,.165)
        jamb(1.358,.116,15.112,17.52,.189)
        jamb(1.210,.035,15.166,17.465,.148)
        # Channels in the shadow-side of the uprights.
        for v in (-.054,0,.054):
            ctr = 1.358+v
            p.loft([[(s*(ctr+x*w),z,.182+y*w) for x,y in
                     ((-1,0),(-1,.68),(-.62,1),(0,1.13),(.62,1),(1,.68),(1,0))]
                    for z,w in ((15.25,.010),(15.33,.019),(17.19,.019),(17.32,.011))],
                   'Bronze' if v==0 else 'Walnut')
    # A wide, low arris occupies the axis. No metallic edge in the sight
    # line of the bed crown. Mortised into the dark field at both ends.
    shape = [(-1,0),(-1,.27),(-.94,.41),(-.56,.47),(-.23,.83),(-.08,.965),
             (0,1),(.08,.965),(.23,.83),(.56,.47),(.94,.41),(1,.27),(1,0)]
    p.loft([[(x*w,z,.089+h*d) for x,h in shape] for z,w,d in
            ((15.18,.31,.044),(15.43,.241,.065),(16.02,.137,.091),
             (16.59,.147,.132),(17.38,.186,.117),(17.91,.262,.082),
             (18.19,.326,.056),(18.44,.373,.046))],'Verdant')
    return p.finish()


def footing():
    p = Assembly('DossalBearings')
    # Dropped timber shelf under the entire field. Two mitred mouldings
    # with a narrow recessed bed between them.
    p.ledge(-1.487,1.487,[(14.964,.016),(14.964,.228),(14.984,.253),
        (15.03,.253),(15.04,.235),(15.066,.235),(15.075,.246),
        (15.087,.283),(15.112,.305),(15.158,.305),(15.175,.288),
        (15.175,.039),(15.161,.016)],'Walnut',{1:'Bronze',6:'Bronze',9:'Bronze'})
    # Recessed rail and a scarf beneath the central boss.
    p.ledge(-1.214,1.214,[(15.15,.085),(15.15,.174),(15.184,.209),
            (15.21,.204),(15.23,.153),(15.244,.139),(15.244,.086)],'Walnut',{3:'Bronze'})
    for s in (-1,1):
        for z,w,d,h in ((15.174,.148,.235,.065),(17.274,.136,.154,.082),
                        (17.378,.14,.161,.079)):
            p.ledge(s*1.345-w,s*1.345+w,[(z-.008,.05),(z-.008,d-.032),
                    (z+.004,d),(z+h*.65,d),(z+h,d-.016),(z+h,.05)],
                    'Walnut',{1:'Bronze',3:'Bronze'})
        p.stud(s*1.359,15.324,.21,.044)
        p.stud(s*2.410,17.55,.2,.042)
        # Stone kneelers: the lower tail is keyed into the wall. A rolled
        # bearing projects under the nosing. The sides splay at the top.
        u = 1.114
        p.loft([[(s*(u+x*w),z,dd+d) for x,d in
                 ((-1,-dd-.046),(-1,-.029),(-.72,0),(.72,0),(1,-.029),(1,-dd-.046))]
                for z,w,dd in ((14.786,.095,.113),(14.802,.127,.145),(14.83,.13,.159),
                     (14.857,.145,.192),(14.917,.183,.251),(14.942,.205,.274),
                     (14.984,.205,.274))], 'Ashlar',
               lambda i,j: 'Bronze' if i==4 and j!=5 else None)
        p.stud(s*u,14.902,.243,.039)
        # Wide tapered shoulders carry the cantilever in shear. The stop
        # below each moon is on the inside of the protected tangent.
        p.loft([[(s*(x0+(x1-x0)*u),z,d) for u,d in
                 ((0,.07),(0,.121),(.08,.149),(.82,.17),(1,.147),(1,.07))]
                 for z,x0,x1 in ((16.786,1.27,1.429),(17.226,1.229,1.45),
                       (17.36,1.19,1.484),(17.446,1.165,1.502),
                       (17.506,1.165,1.682),(17.528,1.165,1.836))],'Walnut')
    return p.finish()


# The cross section is intentionally asymmetric. One edge has the rolled
# lip of a leaf, the other a hollow cut following the central ridge.
BEAM = [(-.84,0),(-1,.22),(-1,.38),(-.90,.46),(-.73,.432),
        (-.52,.48),(-.22,.77),(-.056,.981),(.042,1),(.216,.782),
        (.515,.506),(.735,.475),(.94,.58),(1,.49),(.985,.22),(.84,0)]
QUILL = [(-.78,0),(-1,.34),(-.872,.50),(-.39,.6),(-.128,.95),(.015,1),
         (.123,.936),(.56,.64),(.918,.58),(1,.39),(.82,0)]


def beams():
    p = Assembly('SolarSheaves')
    for s in (-1,1):
        # Leave a dark field behind the eight points of the coronet.
        # Three close-set rays give way to one broad rib carved in the
        # field stone. The pale crests begin outboard of the tester.
        for i,(u,z,w) in enumerate(((1.000,18.297,.142),(1.463,18.137,.070),
                (1.846,18.032,.124),(2.051,17.877,.073),(2.334,17.784,.118)),2):
            thin = i%2==1
            section = QUILL if thin else BEAM
            root = .143+.094*i
            nodes = ((root,16.084+.014*i+.16*max(0,i-4)),(.197+.124*i,16.85+.062*i),
                     (.476+.125*i,17.646+.011*i),(u,z))
            if i==2:
                nodes = ((.174,16.112),(.249,16.892),(.552,17.520),(u,z))
            rows = []
            for t in stations(0,1,26):
                a,b,dx,dz = axes(nodes,t)
                # A short dressed point, swell and concave run-out at the base.
                v = min(1.,(1.-t)*5.66)
                span = w*(.219+.765*sin(t*pi*.544)**1.57)*(.068+.932*v**.96)
                rise = (.069 if thin else .126)*(.4+.6*sin(pi*t*.81))*(.6+.4*v)
                row = []
                for k,h in section:
                    r = span*k
                    f = .097 if h==0 else .121+rise*h
                    row.append((s*(a+r*dx),b+r*dz,f))
                rows.append(row)
            def edge(row,k):
                if i>=4 and not thin and k in (6,7,8):
                    return 'Ivory'
            p.loft(rows, 'Verdant' if i==2 else ('Bronze' if thin else 'Ashlar'), edge)
    return p.finish()


def turned_leaves():
    p = Assembly('FoldedAcanthus')
    # The scotia between the two lobes is modelled, including its return
    # at the tip. Each blade grows out of a socket along the previous run.
    lobes = [(-.8,0),(-1,.28),(-.96,.4),(-.87,.456),(-.72,.4),(-.54,.405),
             (-.36,.582),(-.255,.52),(-.102,.809),(-.047,.944),(.016,1),
             (.079,.920),(.17,.653),(.358,.458),(.555,.51),(.69,.694),
             (.78,.761),(.923,.758),(1,.614),(.964,.299),(.78,0)]
    def leaf(s, nodes, width, seat, height, lift, count):
        rows = []
        for t in stations(0,1,count):
            u,z,dx,dz = axes(nodes,t)
            spread = width*(.36+.64*sin(pi*t*.76))*(.084+.916*min(1,(1-t)*4)**.75)
            cup = lift*math.exp(-((t-.862)/.141)**2)
            swelling = height*(.45+.55*sin(t*pi*.953))
            row = []
            for k,h in lobes:
                # A turn exposes the backing of the free tip. Buttered roots
                # remain inside the previous course, never hanging in air.
                cross = spread*k
                d = seat+.019*t+cup+h*swelling+.16*cross*sin(pi*t)
                row.append((s*(u+dx*cross),z+dz*cross,d))
            rows.append(row)
        p.loft(rows, 'Ashlar',lambda i,j:'Ivory' if j in (8,9,10,15,16) else None)
    for s in (-1,1):
        leaf(s, ((.141,15.957),(.865,16.065),(1.206,16.906),(1.402,17.449)),
             .154,.088,.17,.059,28)
        leaf(s, ((.289,15.995),(.576,16.271),(.975,16.467),(.935,16.954)),
             .117,.122,.15,.043,19)
        leaf(s, ((.597,16.217),(1.11,16.329),(1.219,16.626),(1.309,16.905)),
             .083,.122,.152,.05,17)
        # Furled outer leaf above each instrument, supported by the lintel.
        leaf(s, ((1.209,17.146),(1.463,17.672),(1.859,17.472),(2.319,17.682)),
             .088,.152,.134,.047,23)
        leaf(s, ((1.368,17.399),(1.603,17.502),(1.72,17.692),(1.833,17.775)),
             .068,.158,.122,.048,13)
        # Cupped inner pair closes the bases of the separate rays. Bronze
        # tongue set into a hollow on the inside curve of the stone.
        leaf(s, ((.020,15.988),(.172,15.976),(.5,15.986),(.667,16.365)),
             .144,.112,.163,.059,19)
        nodes = ((.134,15.931),(.4,16.038),(.505,16.112),(.598,16.251))
        rows = []
        for t in stations(0,1,13):
            u,z,x,y = axes(nodes,t)
            w = .032*(.24+.76*sin(t*pi))
            rows.append([(s*(u+x*k*w),z+y*k*w,.193+.062*t+.054*h)
                         for k,h in QUILL])
        p.loft(rows,'Bronze')
    # A single shallow, sunrise-shaped bedding for the cut ends of the
    # ribs. The raised lip dies into the two turned leaves. Its keel is
    # dark against the tester, with no circular gilt surround.
    rows=[]
    for t in stations(-1,1,72):
        u=.572*t
        z0=15.977+.106*t*t
        z1=16.396-.221*(1-(1-t*t)**.62)
        d=.306-.052*t*t
        flute=.018*(.5+.5*cos(9*pi*t))
        sec=((0,.112),(.022,d-.064),(.067,d-.031),(.107,d-.023),
             (.164,d-.023),(.22,d-.037),(.257,d-.034),(.31,d-.032),
             (.356,d-.006),(.411,d),(.515,d),(.56,d-.009),(.61,d-.024),
             (.65,d-.022+flute),(.83,d-.030+flute),(.865,d-.037),
             (.922,d-.028),(.97,d-.032),(1.,d-.051),(.992,.102))
        rows.append([(u,z0+(z1-z0)*k,f) for k,f in sec])
    p.loft(rows,'Bronze',lambda i,j:'Ashlar' if 12<=j<=14 else None)
    return p.finish()


def build():
    items = [back(), footing(), beams(), turned_leaves()]
    bpy.context.view_layer.update()
    faces = sum(len(o.data.loop_triangles) for o in items)
    slots = sum(len(o.data.materials) for o in items)
    assert 3<=len(items)<=6 and faces<=38000 and slots<=15, (faces,slots)
    for ob in items:
        assert ob.name==ob.data.name and ob.name.startswith('R01_S_')
        assert not ob.parent and not ob.modifiers and min(ob.scale)>0
        assert 1<=len(ob.data.materials)<=8
        for vert in ob.data.vertices:
            x,y,z = vert.co
            r = hypot(x,y-CY)
            assert 7.08<r<7.57 and abs(atan2(x,y-CY))<math.radians(19.5)
            assert 14.78<=z<=18.55
            assert not (15.15<=z<=17.40 and abs(x)>=1.52),vert.co
    print('R01 north dossal:',len(items),'meshes,',faces,'triangles,',slots,'slots')
