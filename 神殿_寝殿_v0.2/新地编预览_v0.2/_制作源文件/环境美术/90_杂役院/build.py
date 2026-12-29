"""R11 · the servants’ court. World metres, generated in memory.
The roof of R05 and R11 water, paving, signs and lights belong to other layers.
"""
from math import cos, sin, pi, tau, sqrt, hypot, radians, isfinite
from math import atan2, degrees, exp
import bpy
import bmesh
from mathutils import Matrix, Vector

I = Matrix.Identity(4)
V = Vector
X, Y, Z = (V(p) for p in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
T = lambda *p: Matrix.Translation(p)
R = lambda a: Matrix.Rotation(radians(a), 4, 'Z')
RX = lambda a: Matrix.Rotation(radians(a), 4, 'X')
RY = lambda a: Matrix.Rotation(radians(a), 4, 'Y')
FRONT = RX(90)
BOTH = (-1, 1)
# Swatches only for the unshaded modelling view. Never change shared materials.
SWATCH = dict(Oak='70412c', Walnut='47271e', Ebony='271b1c', Honey='a56a3d',
              Leather='834637', Gilt='be9350', Bronze='715141', Brass='ac7941', Copper='ac5938',
              Iron='362f35', Wine='6f182c', Indigo='243755', Pearl='e9ddbf',
              Parchment='d7b780', Linen='b8a37e', Ink='251e27', Wax='f6d99e',
              Flame='fff1bb', Cord='a77b4e', Ashlar='978778', Ivory='c2ad93', Basalt='484557', Verdant='374946', Patina='42615d', Bark='694a39', Earth='8b5241', Plaster='ac9d8b')


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        h = SWATCH[name]
        m.diffuse_color = [pow(int(h[i:i+2], 16)/255., 2.2) for i in (0, 2, 4)] + [1.]
    return m


class Part:
    """One renderer, closed shells batched by material, no scene operators."""
    def __init__(self, name, frame=I, group='C'):
        self.name = 'R11_'+group+'_' + name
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



WELL = T(-10.6,-73.2,0)
CART = T(-12.6,-76.2,0) @ R(degrees(.5))
DRY = (70.2,72.4,74.6)
PIERS = (70.4,76.4)


def plank(g, m, M, w, d, h, b=.004):
    """Centred batten with eight long edge bevels, no internal cuts."""
    assert min(w,d,h)>b*2
    g.loft(m,M,[[(a*(w/2-j),c*(d/2-j),z) for a,c in ((1,-1),(1,1),(-1,1),(-1,-1))]
        for z,j in ((-h/2,b),(-h/2+b,0),(h/2-b,0),(h/2,b))])


def along(A,B):
    d=V(B)-V(A)
    up=Z if abs(d.normalized().dot(Z))<.96 else Y
    x=d.normalized().cross(up).normalized()
    return T(*A) @ Matrix((x,d.normalized().cross(x),d.normalized())).transposed().to_4x4(),d.length


def strut(g,m,M,p,q,w,d=None,b=.004):
    F,h=along(p,q)
    g.loft(m,M@F,[[(x,y,z) for x,y in rect(w,d or w,b)] for z in (0,h)])


def rod(g,m,M,p,q,r,n=10):
    F,h=along(p,q)
    turn(g,m,M@F,[(r,0),(r,h)],n)


def ring_band(g,m,M,r,z,w,depth=.014,n=18):
    turn(g,m,M,[(r-depth,z-w/2),(r-.003,z-w/2),(r,z-w/2+.004),
         (r,z+w/2-.004),(r-.003,z+w/2),(r-depth,z+w/2)],n,True)


def pier(parts):
    # Each springer receives the long span and a perpendicular side arch.
    g=Part('PierNorthWest',T(-5.6,-70.4,0),'S')
    parts.append(g)
    g.instances=[('R11_S_Pier'+n,T(x,-s,0)) for n,x,s in (
        ('NorthEast',5.6,70.4),('SouthWest',-5.6,76.4),('SouthEast',5.6,76.4))]
    # Keep all four spring centres. The service path grazes the rear plinth,
    # so the shaft stays narrow across Y and steps out above head height.
    mould(g,'Basalt',I,1.8,1.04,.095,[(0,-.045),(0,.216),(.019,.242),
          (.031,.254),(.031,.394),(.046,.42),(.081,.458)],2)
    block(g,'Ashlar',T(0,0,.454),1.644,.96,.161,.023,.07)
    block(g,'Basalt',T(0,0,.57),1.431,.783,3.45,.014)
    for i in range(8):
        z=.612+i*.421
        block(g,'Ashlar',T(0,0,z),1.50+(i%3)*.005,.842+(i%2)*.008,.419,.012,.05)
    # Cluster shafts, with a water table below the dressed impost.
    for s in BOTH:
        for t in BOTH:
            M=T(.674*s,.368*t,0)
            turn(g,'Ivory',M,[(.122,.58),(.132,.625),(.129,.68),(.112,.701),
                 (.103,.804),(.095,.864),(.087,3.542),(.097,3.622),(.126,3.718),
                 (.126,3.754),(.11,3.784),(.149,3.91),(.149,4.01)],12)
            ring_band(g,'Basalt',M,.129,3.74,.028,.02,12)
    mould(g,'Ashlar',I,1.659,1.414,.067,[(.159,3.571),(.14,3.623),(.117,3.651),
          (.109,3.742),(.038,3.816),(0,3.903),(0,3.989)],2)
    mould(g,'Ivory',I,1.839,1.64,.114,[(.151,3.819),(.115,3.848),(.111,3.901),
          (.089,3.966),(.042,4.018),(.036,4.062),(.012,4.073),(0,4.103),(0,4.193),
          (.011,4.217)],2)
    block(g,'Basalt',T(0,0,4.197),1.734,1.539,.069,.016)
    block(g,'Ashlar',T(0,0,4.25),1.46,1.29,3.059,.012,.045)
    for j in range(6):
        h=4.25+j*.51
        block(g,'Ashlar',T(0,0,h),1.51,1.314,.507,.012,.064)


def arch_run(g,a,b,count,depth):
    # Elliptical intrados with separately jointed voussoirs. The packing
    # above every voussoir follows the extrados, up to the actual floor sill.
    spring=4.23
    thick=.49 if a>3 else .437
    def coord(theta,dr):
        return ((a+dr)*cos(theta),spring+(b+dr)*sin(theta))
    def section(theta,profile):
        return [(coord(theta,r)[0],y,coord(theta,r)[1]) for r,y in profile]
    for j in range(count):
        key=j==count//2
        y=depth/2+(.074 if key else .009*(j%2))
        d=-.083 if key else 0
        profile=[(d,-y+.054),(d,y-.054),(d+.044,y),(thick-.042,y),
                 (thick,y-.045),(thick,-y+.045),(thick-.042,-y),(d+.044,-y)]
        l=pi*j/count+.0009
        r=pi*(j+1)/count-.0009
        ang=[l,.5*(l+r),r]
        g.loft('Ivory' if key or j%7==0 else 'Ashlar',I,[section(t,profile) for t in ang])
        packing=[(thick-.02,-.392),(thick-.02,.392)]
        strip=[]
        for t in ang:
            x,z=coord(t,thick-.02)
            strip.append(section(t,packing)+[(x,.392,7.318),(x,-.392,7.318)])
        g.loft('Ashlar',I,strip)
    # An unbroken backing keeps the joints dark even when the upper room is culled.
    g.loft('Basalt',I,[section(pi*j/(2*count),[(.025,-.395),(.025,.395),
             (thick-.011,.395),(thick-.011,-.395)]) for j in range(2*count+1)])
    for s in BOTH:
        for r,border,mat in ((thick-.029,.048,'Ivory'),(.068,.036,'Ashlar')):
            path=[]
            for i in range(2*count+1):
                x,z=coord(pi*i/(2*count),r)
                path.append((x,s*(depth/2+.004),z))
            line(g,mat,I,path,border,8,Y)
        F=T(0,s*(depth/2+.071),spring+b+.184) @ R(-90-90*s) @ FRONT
        poly(g,'Basalt',F,[(-.158,.187),(.158,.187),(.113,-.073),(0,-.209),(-.113,-.073)],.033)
        stud(g,'Bronze',F @ T(0,.028,.033),.087,12)
        for side in BOTH:
            # Cantilevered corbel under the sill on each outer shoulder.
            Q=T(side*a*.79,s*.391,0) @ R(-90-90*s)
            for i in range(3):
                block(g,'Ivory' if i==1 else 'Ashlar',Q @ T(0,-.07-i*.054,6.746+i*.182),
                      .437+i*.053,.234+i*.116,.193,.018)


def bridge(parts):
    pier(parts)
    long=Part('BridgeNorthSpan',T(0,-70.4,0),'S')
    long.instances=[('R11_S_BridgeSouthSpan',T(0,-76.4,0))]
    arch_run(long,4.85,2.49,27,1.061)
    short=Part('WestHollowSpandrel',T(-5.6,-73.4,0) @ R(90),'S')
    short.instances=[('R11_S_EastHollowSpandrel',T(5.6,-73.4,0) @ R(90))]
    arch_run(short,2.35,1.94,17,1.306)
    g=Part('SchoolhouseSoffit',T(0,-73.4,0),'S')
    parts.extend([long,short,g])
    # The ceiling belongs under the R05 slab at 7.43. The yards on either
    # side of x=±6.5 remain open to the sky.
    plank(g,'Ashlar',T(0,.12,7.382),13.,10.39,.134,.012)
    for s in BOTH:
        for t in BOTH:
            P=T(s*5.6,t*3,0)
            mould(g,'Ivory',P,1.925,1.702,.101,[(.178,6.995),(.135,7.092),
                  (.098,7.136),(.098,7.194),(.034,7.227),(0,7.267),(0,7.394)])
        for k in range(3):
            plank(g,('Basalt','Ivory','Ashlar')[k],T(s*6.419,.12,7.214+k*.099),
                  (.2,.351,.421)[k],10.39,.109,.012)
        plank(g,'Oak',T(s*5.607,.127,7.265),.64,10.38,.147,.014)
        for t in BOTH:
            plank(g,'Oak',T(0,t*(3.98+.427*s),7.21),12.72,.182,.239,.013)
        for j in range(10):
            P=T(s*6.27,-4.48+j*1.017,7.194)
            plank(g,'Basalt',P,.625,.32,.243,.024)
            strut(g,'Ashlar',I,(s*6.13,-4.48+j*1.017,6.899),
                  (s*6.45,-4.48+j*1.017,7.23),.235,.215,.018)
    for j in range(-3,4):
        plank(g,'Oak',T(j*1.29,.13,7.255),.19,10.354,.162,.008)
    for j in range(-4,5):
        plank(g,'Walnut',T(0,j*.55,7.279),11.3,.125,.136,.007)
    # The schoolroom projects past the lower north wall. Close the exposed
    # bearing under that floor only, well above the existing wax sconces.
    back=Part('NorthBeamSeat',T(0,-68.,0),'S')
    parts.append(back)
    plank(back,'Basalt',T(0,.167,6.981),13.004,.486,.931,.012)
    for j in range(-6,7):
        plank(back,'Ashlar',T(j,0,6.847),.997,.273,.545,.014)
    plank(back,'Oak',T(0,-.082,7.184),13.02,.332,.297,.015)
    plank(back,'Ivory',T(0,-.044,6.593),13.055,.372,.16,.013)
    plank(back,'Ashlar',T(0,-.027,6.463),13.016,.288,.133,.009)
    for j in range(-4,5):
        Q=T(j*1.37,-.044,0)
        for index in range(4):
            block(back,'Ashlar' if index!=2 else 'Ivory',
                Q @ T(0,-.038-index*.065,6.044+index*.134),.329+index*.062,
                .214+index*.097,.157,.014)
        plank(back,'Oak',Q @ T(0,-.197,6.876),.277,.483,.377,.017)
        plank(back,'Iron',Q @ T(0,-.369,6.89),.298,.061,.366,.009)
        stud(back,'Bronze',Q @ T(0,-.435,6.878) @ FRONT,.038)
    for s in BOTH:
        Q=T(5.6*s,0,0)
        mould(back,'Basalt',Q,.987,.44,.036,[(0,-.044),(0,.23),(.044,.291),
              (.044,.497),(.113,.57)])
        for j in range(11):
            block(back,'Ashlar',Q @ T(0,0,.559+j*.502),.759,.236,.501,.009,.036)
        mould(back,'Ivory',Q,.998,.516,.058,[(.123,5.784),(.103,5.883),
            (.069,5.911),(.023,6.033),(0,6.064),(0,6.204)])
        # Dark damp courses terminate against the existing wall reveals.
        for i in range(9):
            x=s*(2.459+i*1.462)
            plank(back,'Basalt',T(x,-.017,.221),1.457,.101,.494,.012)
            plank(back,'Ashlar',T(x,-.02,.485),1.457,.147,.104,.012)
    # Dressed wall heads, stopped before the gap occupied by the bridge.
    coping=Part('CourtCoping',T(0,-73.4,0),'S')
    parts.append(coping)
    for s in BOTH:
        for j in range(11):
            plank(coping,'Ashlar',T(s*16.237,-4.999+j*1.018,6.66),.699,1.015,.203,.026)
        for j in range(9):
            plank(coping,'Ashlar',T(s*(7.07+j*1.052),5.634,6.66),1.049,.675,.204,.021)
        for q in (-1,1):
            x=s*11.2+q*.63
            block(coping,'Ivory',T(x,5.367,1.04),.164,.133,1.081,.016)
        plank(coping,'Ivory',T(s*11.2,5.328,1.049),1.71,.31,.137,.022)
        for side in BOTH:
            path=bez([(s*11.2+side*.63,5.311,2.1),(s*11.2+side*.63,5.311,2.55),
                      (s*11.2+side*.25,5.311,2.846),(s*11.2,5.311,2.996)],11)
            line(coping,'Ivory',I,path,.089,8,Y)


def tiles(g,M,width,slope,fall,nx,ny):
    """Clay shingles with a rounded, thickened toe and overlapping laps."""
    step=width/nx
    unit=slope/ny
    for j in range(ny):
        # Stagger the vertical joints, including half tiles at the gable.
        cuts=[-.5*width]+[step*(i+.5*(j%2))-width/2 for i in range(1-j%2,nx)]+[width/2]
        for i,(p,q) in enumerate(zip(cuts,cuts[1:])):
            a,b=p+.002,q-.002
            y,z=j*unit,fall*(1-j/ny)
            front=y+unit+.034+.008*cos(i*13+j*17)
            rear=y-.023
            outline=[(a,rear),(b,rear),(b,front-.034),(b-.031,front),(a+.029,front),(a,front-.034)]
            g.loft('Earth' if (i*5+j*3)%17!=2 else 'Bark',M,[
                  [(x,u,z-(u-y)*fall/slope+v+.033*(u-y)/unit) for x,u in outline]
                  for v in (0,.031)])


def shelters(parts):
    # +Y runs out into the yard. The opposing wood galleries share mesh data.
    F=T(16,-73.35,0) @ R(90)
    F2=T(-16,-73.35,0) @ R(-90)
    g=Part('EastGallery',F,'S')
    h=Part('EastPantiles',F,'S')
    g.instances=[('R11_S_WestGallery',F2)]
    h.instances=[('R11_S_WestPantiles',F2)]
    parts.extend([g,h])
    for x in (-4.8,-1.6,1.6,4.8):
        P=T(x,2.2,0)
        block(g,'Basalt',P @ T(0,0,-.044),.294,.29,.286,.023)
        block(g,'Ashlar',P @ T(0,0,.221),.239,.239,.094,.012)
        block(g,'Oak',P @ T(0,0,.303),.185,.18,2.809,.006)
        for z in (.303,.577,2.93):
            block(g,'Iron',P @ T(0,0,z),.194,.192,.058,.004)
            stud(g,'Bronze',P @ T(0,.094,z+.027) @ RX(-90),.014)
        for t in BOTH:
            if abs(x+t*.83)<5.1:
                strut(g,'Oak',P,(.042*t,0,2.293),(.85*t,0,3.141),.122,.138,.01)
                stud(g,'Iron',P @ T(.754*t,.083,3.064) @ RX(-90),.023)
        strut(g,'Bark',P,(0,-.023,2.431),(0,-.898,3.68),.135,.157,.009)
        block(g,'Oak',P @ T(0,0,3.003),.411,.214,.137,.009)
    plank(g,'Oak',T(0,2.2,3.173),10.285,.218,.218,.012)
    plank(g,'Oak',T(0,.06,4.165),10.326,.187,.263,.014)
    for j in range(22):
        x=-5.09+j*(10.18/21)
        strut(g,'Bark',I,(x,-.036,4.289),(x,2.546,3.126),.137,.135,.009)
    q=RX(-degrees(atan2(1.11,2.467)))
    plank(g,'Walnut',T(0,1.225,3.841) @ q,10.35,2.716,.064,.006)
    tiles(h,T(0,0,3.312),10.31,2.467,1.11,30,7)
    # Eaves board, folded trough with a dark well, bent hanger straps.
    plank(g,'Oak',T(0,2.483,3.235),10.343,.108,.258,.011)
    cross=[(2.514,3.287),(2.514,3.174),(2.552,3.109),(2.659,3.109),(2.71,3.181),
           (2.71,3.26),(2.693,3.26),(2.693,3.192),(2.651,3.125),(2.566,3.125),
           (2.531,3.18),(2.531,3.287)]
    g.loft('Patina',I,[[(x,y,z) for y,z in cross] for x in (-5.146,5.146)])
    for j in range(11):
        x=j*.974-4.87
        line(g,'Iron',I,[(x,y,z) for y,z in [(2.46,3.189),(2.554,3.1),
             (2.666,3.1),(2.712,3.169),(2.712,3.264)]],.013,5,X)
    for t in BOTH:
        x=4.8*t
        line(g,'Patina',I,[(x,2.606,3.118),(x,2.606,3.01),(x,2.551,2.934),
             (x,2.414,2.85),(x,2.366,2.75),(x,2.366,.36),(x,2.394,.261),
             (x,2.538,.179)],.061,12,X)
        for z in (.52,1.61,2.638):
            ring_band(g,'Iron',T(x,2.366,0),.071,z,.046,.014,12)
            block(g,'Iron',T(x,2.301,z-.024),.087,.071,.048,.003)


# Full-size gaps straddle the approved x=11.3 shortcut. Sheets are not
# colliders. The guard and the two lamps pass between the rows, not in them.
SHEETS = [
    [(7.67,9.09),(9.26,10.85),(11.73,13.53),(13.987,14.99)],
    [(7.79,9.72),(9.91,10.86),(11.76,13.45),(13.986,14.92)],
    [(7.68,9.826),(11.79,13.512),(13.983,14.998)]
]


def cord_height(x,k):
    t=(x-7.4)/7.8
    return 2.594-(.282+.018*k)*4*t*(1-t)+.012*sin(t*tau+k)*sin(pi*t)


def peg(g,x,h,angle):
    # Two split jaws, an iron fulcrum and the short grain along each handle.
    M=T(x,0,h) @ RY(angle)
    for s in BOTH:
        F=M @ T(0,.017*s,-.009) @ RX(-s*5)
        plank(g,'Honey',F,.025,.017,.137,.003)
    rod(g,'Iron',M,(-.018,0,.009),(.018,0,.009),.0085,7)
    ring_band(g,'Iron',M,.028,.012,.017,.009,8)


def clothesline(g,k):
    for x in (7.4,15.2):
        F=T(x,0,0)
        block(g,'Basalt',F @ T(0,0,-.045),.246,.246,.204,.016)
        block(g,'Bark',F @ T(0,0,.14),.138,.138,2.643,.014)
        block(g,'Oak',F @ T(0,0,2.773),.163,.159,.062,.011)
        plank(g,'Oak',F @ T(0,0,2.544),.11,.54,.089,.006)
        for z in (.173,.316,2.39):
            block(g,'Iron',F @ T(0,0,z),.152,.15,.053,.004)
            for s in BOTH:stud(g,'Bronze',F @ T(0,.074*s,z+.026) @ RX(-90*s),.012)
        pts=[(.094*cos(t),.095*sin(t),2.564+i*.00175) for i,t in
             ((i,pi*i/6) for i in range(42))]
        line(g,'Cord',F,pts,.013,6)
        line(g,'Cord',F,[pts[-1],(.01,.083,2.632),(-.054,.103,2.57),
             (-.025,.131,2.498),(-.012,.127,2.38),(.032,.114,2.267)],.012,6,X)
    line(g,'Cord',I,[(7.4+7.8*j/54,0,cord_height(7.4+7.8*j/54,k)) for j in range(55)],.013,8)


def cloth_skin(g,m,rows):
    g.loft(m,I,rows)
    # Close wavy hems with matching quads instead of triangulating an
    # elongated non-planar polygon from one end of the line to the other.
    ends=g.f[-2:]
    del g.f[-2:]
    del g.mi[-2:]
    for cap in ends:
        for j in range(len(cap)//2-1):
            g.f.append((cap[j],cap[j+1],cap[-2-j],cap[-1-j]))
            g.mi.append(g.slots.index(m))


def fabric(g,m,surface,us,vs,thickness=.006):
    rows=[]
    for v in vs:
        front=[surface(u,v) for u in us]
        rows.append(front+[p+Y*thickness for p in reversed(front)])
    cloth_skin(g,m,rows)


def wash(g,f,k,j,left,right):
    width=right-left
    phase=k*1.861+j*.693
    pins=[.045,.493+.035*sin(phase),.955]
    def fall(u,v):
        x=left+width*u
        d=min(abs(u-p) for p in pins)
        span=sin(pi*min(1.,d/.224))**2
        pinch=exp(-min(80.,(d/(.024+.116*v))**2))
        wave=sin(phase+u*(19+3*j)+v*1.57)+.41*sin(phase*3+u*43-1.75*v)
        y=.014-(.015+.046*v**.68)*wave*(1-pinch*(1-v))
        y-=v**1.73*(.113+.043*sin(phase+u*6))+.028*sin(phase+u*11)*sin(v*pi)
        y+=.018*pinch*sin(pi*v*1.9)*cos(35*u)
        top=cord_height(x,k)-.018-.067*span
        bottom=.182+.03*sin(6*u+phase)+.017*cos(18*u-2*phase)+.019*j
        z=top*(1-v)+bottom*v-.024*span*sin(pi*v)+.008*pinch*sin(v*10)
        if hero:
            # The shadow is carried by the less crumpled central field, with
            # gathering concentrated at the clips and billow along the foot.
            release=exp(-v*22)
            z=(cord_height(x,k)-.018)*(1-v)+bottom*v-.067*span*release
            y=(y-.014)*(.38+.62*max(release,v**2))+.014
        return V((x+.019*sin(v*pi)*cos(u*6+phase)+v*v*.046*sin(phase),y,z))
    hero=(k,j)==(2,1)
    material='Pearl' if hero or (j+2*k)%3 else 'Linen'
    if hero:
        # A head and shoulders in the backlit weave. Cut the tonal boundary
        # into the topology so the impression actually bends with the folds.
        # No cutout planes, added lights or animated actors.
        silhouette=[(0,.501,.006),(.12,.501,.006),(.179,.51,.014),(.198,.514,.045),
               (.213,.519,.064),(.231,.524,.082),(.26,.521,.089),(.296,.517,.083),
               (.31,.513,.079),(.332,.5,.06),(.346,.489,.061),(.363,.474,.105),
               (.382,.48,.159),(.405,.477,.182),(.457,.465,.201),(.513,.448,.224),
               (.574,.435,.201),(.61,.417,.206),(.653,.426,.192),(.694,.443,.197),
               (.78,.452,.217),(.874,.462,.236),(.945,.458,.263),(1,.455,.281)]
        rows=[]
        for v,c,r in silhouette:
            q=[0,c-r,c+r,1]
            us=[q[i]+(q[i+1]-q[i])*b/11 for i in range(3) for b in range(11)]+[1.]
            row=[fall(u,v) for u in us]
            rows.append(row+[p+.006*Y for p in reversed(row)])
        first=len(g.mi)
        cloth_skin(g,material,rows)
        if 'Linen' not in g.slots:g.slots.append('Linen')
        for b in range(2,len(rows)-1):
            start=first+b*len(rows[0])
            g.mi[start+12:start+23]=[g.slots.index('Linen')]*11
    else:
        n=22 if width<1.33 else 28
        fabric(g,material,fall,[q/n for q in range(n+1)],
               [0,.011,.045,.081,.148,.232,.352,.456,.55,.673,.776,.865,.956,.99,1])
    # Bound corners with a turned hem, wear patches, and discrete pin folds
    # pulled all the way up over the cord.
    for u in (0,1):
        line(f,material,I,[fall(u,t/13) for t in range(14)],.008,5,X)
    for v in (0,.997):
        line(f,material,I,[fall(i/26,v) for i in range(27)],.008,5,Z)
    for i,p in enumerate(pins):
        x=left+width*p
        z=cord_height(x,k)
        peg(f,x,z,(-5,1,6)[i]+sin(phase)*3)
        D=T(x,0,z)
        f.loft(material,D,[[(a,y,t) for y,t in [(-.003,-.05),(-.017,-.008),(-.016,.012),
             (-.008,.017),(.009,.017),(.018,.006),(.021,-.035),(.014,-.036),
             (.012,.002),(.006,.012),(-.009,.009),(-.011,-.01),(.003,-.05)]]
             for a in (-.031,.031)])
    if (k+j)%3==0:
        u=.19+.18*j
        patch=lambda a,b: fall(u+.135*a,.748+.119*b)-Y*.006
        fabric(f,'Linen' if material=='Pearl' else 'Pearl',patch,[q/8 for q in range(9)],[0,.5,1],.012)
        for i in range(6):
            p=patch(.076+i*.161,.074)
            line(f,'Cord',I,[p+.005*Y,p-.002*Y+.006*X,p+.013*X+.004*Y],.002,4,Y)


def smock(g):
    # Pale cuffs flank the original pickup. A bent hanger is carried by the
    # line, with the hook forward of it. The inside neck seam stays available.
    M=T(10.5,.10,1.6)
    peak=cord_height(10.5,2)-1.6
    line(g,'Iron',M,[(0,0,.517),(0,0,peak-.097),(.048,-.048,peak-.06),
          (.044,-.104,peak+.009),(.008,-.113,peak+.033),(-.024,-.097,peak+.02),
          (-.036,-.074,peak-.023)],.009,7,Y)
    line(g,'Oak',M,[(-.373,0,.409),(-.251,0,.482),(-.086,0,.533),(0,0,.549),
         (.076,0,.535),(.264,0,.47),(.374,0,.413)],.021,8,Y)
    def body(u,v):
        t=u*2-1
        return V((10.5+t*(.275+.058*v)+.02*v*v,
             .079-(.032+.013*v)*sin(t*9+v*1.55)-v*v*.069,
             1.165+.026*cos(6*t)+(1-v)*(.94-.072*abs(t)-.114*exp(-t*t*24))))
    fabric(g,'Linen',body,[p/22 for p in range(23)],[0,.036,.09,.17,.301,.445,.61,.78,.951,1],.042)
    for s in BOTH:
        def arm(u,v):
            return V((10.5+s*(.211+.185*u+.058*v),.069+.011*cos(7*u+v)+.037*v,
                      2.085-.127*u-.203*v+.018*sin(6*u+v)))
        fabric(g,'Pearl',arm,[p/10 for p in range(11)],[0,.08,.38,.67,.96,1],.042)
        line(g,'Linen',I,[arm(.961,t/8) for t in range(9)],.013,6,X)
    for v in (0,.979):
        line(g,'Pearl',I,[body(j/22,v) for j in range(23)],.014,6,Z)
    # Inside-out patch, no printed mark or lettering on the common layer.
    fabric(g,'Pearl',lambda u,v:body(.417+.176*u,.027+.099*v)+.036*Y,
           [0,.25,.5,.75,1],[0,.5,1],.011)


def washlines(parts):
    for i,dist in enumerate(DRY):
        g=Part('DryingLine'+str(i+1),T(0,-dist,0))
        clips=Part('FinePinsAndHems'+str(i+1),g.frame)
        parts.extend([g,clips])
        clothesline(g,i)
        for j,(x,y) in enumerate(SHEETS[i]):
            wash(g,clips,i,j,x,y)
        if i==2:smock(g)


def curb(g):
    # The buried core, clear bore and post seats are fixed. Adjacent stones
    # share a wandering bed, but each arris is dressed and worn separately.
    turn(g,'Basalt',I,[(.723,-.042),(.978,-.042),(.978,.963),(.723,.963)],48,True)
    dry=((),(0,3,4,8,11),(1,2,4,6,7,10,11),(0,2,3,6,8,9),())
    def bed(k,a):
        return .209*k+.006*sin(4*a+1.73*k)+.003*cos(7*a-.93*k)
    for row in range(5):
        top=row==4
        radius=1.05 if top else (1.002 if row else 1.037)
        bore=.677 if top else .716
        count=14 if top else 12
        def joint(j):
            a=tau*(j+.5*(row%2))/count
            return a+.032*sin(5*a+row*2.71)+.023*cos(3*a-row*1.34)
        for j in range(count):
            key=j*3.79+row*2.17
            a0=joint(j)+.0034
            a1=joint(j+1)-.0038-.0014*cos(key)
            # A few chipped corners, with a broader rubbed edge where the
            # wet bucket is brought over the south lip.
            chip=max(0.,sin(1.87*key))**5
            pivot=.085 if cos(key)<0 else .915
            body,wet=[],[]
            for t in (0.,.033,.109,.31,.54,.748,.91,.973,1.):
                a=a0+(a1-a0)*t
                def section(profile):
                    return [(u*cos(a),u*sin(a),z) for u,z in profile]
                foot=bed(row,a)+.003 if row else -.043
                head=bed(row+1,a)-.004+.0012*cos(key+4*t)
                polished=max(0.,-sin(a))**24 if top else 0.
                if top:
                    head=1.006+.003*sin(key+.81*t)-.007*polished
                bruise=chip*exp(-((t-pivot)/.095)**2)
                corner=max(0.,1-min(t,1-t)*28)
                r=radius+(.002 if top else .005)*cos(key+.21*t)-.006*corner
                facet=.0026*sin(key+3*t)-.0012 if not top else -.0006
                lower=.007+.002*cos(key+4*t)+.005*corner
                upper=(.018 if top else .009)+.003*sin(6*t+key)+.019*bruise+.007*polished
                lip=.030+.018*polished if top else .021
                body.append(section([
                    (bore+.012,foot),(r-lower,foot),(r,foot+lower),
                    (r+facet,(foot+head)*.5+.011*sin(key+3*t)),
                    (r+facet-.008*bruise,head-upper),
                    (r-.55*upper-.008*bruise,head-.24*upper),(r-1.44*upper,head),
                    (bore+lip,head),(bore+.008,head-.013),
                    (bore,head-.035),(bore,foot+.014)]))
                if top:
                    reach=.079+.019*cos(key+2*t)+.032*polished
                    wet.append(section([(bore+.008,head-.026),(bore+.007,head-.011),
                        (bore+lip,head+.0017),(bore+reach,head+.0018),(bore+reach+.014,head-.006)]))
            g.loft('Ashlar' if j in dry[row] else 'Basalt',I,body)
            if top:
                g.loft('Verdant',I,wet)
    # Socket stones and timber cheeks.
    for s in BOTH:
        P=T(.927*s,0,0)
        block(g,'Basalt',P @ T(0,0,.951),.321,.35,.184,.022)
        block(g,'Oak',P @ T(0,0,1.055),.215,.237,1.962,.014)
        for h in (1.091,1.341,2.047,2.293,2.722):
            block(g,'Iron',P @ T(0,0,h),.233,.254,.062,.006)
            for t in BOTH:stud(g,'Bronze',P @ T(0,t*.127,h+.03) @ RX(-t*90),.017)
        for t in BOTH:
            strut(g,'Bark',P,(0,.069*t,2.376),(0,.666*t,2.902),.103,.127,.006)
        plank(g,'Oak',P @ T(0,0,2.898),.196,1.926,.173,.012)


def bucket(g,M):
    # Individual oak staves held by two shrinking hoops and an iron bail.
    for i in range(13):
        a=i*tau/13
        b=a+tau/13-.008
        h=.361+.005*sin(2.2*i)
        p=[(.135,0),(.152,0),(.181,h-.005),(.177,h),(.163,h),(.159,h-.006)]
        g.loft('Oak' if i%4 else 'Honey',M,[[(r*cos(q),r*sin(q),z) for r,z in p]
                                      for q in (a,.5*(a+b),b)])
    turn(g,'Walnut',M,[(.142,.012),(.142,.046)],24)
    for z,r in ((.067,.163),(.292,.181)):
        ring_band(g,'Iron',M,r,z,.043,.016,26)
        for i in range(6):
            stud(g,'Bronze',M @ R(i*60) @ T(0,-r,z) @ FRONT,.009,7)
    for t in BOTH:
        B=M @ T(t*.179,0,.293) @ RY(90*t)
        turn(g,'Iron',B,[(.023,-.018),(.022,.016),(.031,.019),(.029,.023)],12)
        stud(g,'Bronze',B @ T(0,0,.023),.016)
    arc=[(.192*cos(i*pi/24),0,.296+.244*sin(i*pi/24)) for i in range(25)]
    line(g,'Iron',M,arc,.011,8,Y)
    bead(g,'Bronze',M @ T(0,0,.566) @ RY(90),.026,.008,16)
    bead(g,'Iron',M @ T(0,0,.606) @ FRONT,.026,.009,16)


def windlass(g):
    H=2.196
    D=T(-1.116,0,H) @ RY(90)
    turn(g,'Oak',D,[(.059,0),(.076,.058),(.085,.26),(.121,.383),(.121,1.84),
         (.085,1.98),(.075,2.271),(.063,2.513)],22)
    for s in BOTH:
        ring_band(g,'Iron',D,.144,1.116+s*.635,.079,.034,20)
        turn(g,'Bronze',D,[(.122,1.116+s*1.048),(.126,1.116+s*1.069),
             (.104,1.116+s*1.093),(.076,1.116+s*1.102)],18)
    coil=[]
    for j in range(16*18+1):
        a=pi/2+tau*j/16
        coil.append((-.631+j*.00233,.136*cos(a),H+.136*sin(a)))
    # Finish tangent to the south face of the spindle before hanging free.
    for j in range(1,5):
        a=pi/2+tau*j/16
        coil.append((.04+j*.00233,.136*cos(a),H+.136*sin(a)))
    line(g,'Cord',I,coil+[(.05,-.136,1.542),(.05,-.136,1.44)],.018,7,X)
    for j in range(4):
        bead(g,'Cord',T(.05,-.136,1.457+j*.016),.019,.01,12)
    bucket(g,T(.05,-.136,.827))
    # Axle, clenched spoke tenons, turned grip and tyre, on the court side.
    C=T(1.249,0,H) @ RY(90)
    turn(g,'Walnut',C,[(.343,-.037),(.397,-.037),(.413,-.025),(.413,.024),
         (.399,.037),(.343,.037),(.335,.03),(.335,-.03)],32,True)
    ring_band(g,'Iron',C,.418,0,.054,.011,32)
    for k in range(8):
        S=C @ R(k*45)
        strut(g,'Oak',S,(.071,0,0),(.368,0,0),.049,.04,.006)
        stud(g,'Bronze',S @ T(.376,0,.035),.012)
    turn(g,'Iron',C,[(.115,-.069),(.118,-.049),(.118,.041),(.092,.069),
         (.082,.089),(.067,.091)],16)
    turn(g,'Honey',C @ T(.264,0,0),[(.024,.015),(.025,.075),(.022,.09),
         (.031,.144),(.034,.187),(.027,.21),(.019,.214)],12)


def well(parts):
    g=Part('WetCurbAndPosts',WELL)
    h=Part('WindlassAndPail',WELL)
    roof=Part('WellCanopy',WELL)
    parts.extend([g,h,roof])
    curb(g)
    windlass(h)
    # A closed ridge and two braced trusses pick up each overlapping tile row.
    for s in BOTH:
        P=R(90-90*s)
        plank(roof,'Oak',P @ T(0,.849,2.958),2.68,.12,.148,.008)
        strut(roof,'Bark',P,(.927,0,2.81),(.927,0,3.501),.141,.142,.008)
        for x in (-1.273,-.927,-.461,0,.461,.927,1.273):
            strut(roof,'Oak',P,(x,0,3.576),(x,1.077,2.839),.087,.123,.008)
        plank(roof,'Walnut',P @ T(0,.537,3.281) @ RX(-34.39),2.706,1.302,.075,.007)
        tiles(roof,P @ T(0,0,2.949),2.717,1.074,.736,11,5)
        plank(roof,'Bark',P @ T(0,1.076,2.891),2.74,.066,.135,.008)
        strut(roof,'Oak',I,(.925*s,0,2.959),(.46*s,0,3.566),.117,.11,.008)
        for t in BOTH:
            stud(roof,'Bronze',T(t*1.318,.854*s,2.989) @ RY(90*t),.027)
    plank(roof,'Oak',T(0,0,3.559),2.811,.173,.19,.014)
    for i in range(9):
        turn(roof,'Earth',T(-1.422+i*.313,0,3.696) @ RY(90),
             [(.081,0),(.096,.018),(.091,.039),(.079,.332)],12)



# The original hide marker falls inside the old wheel. Offset the body along
# its axle; the wheel, handles and parked trestle then clear the marker.
PARKED=CART @ T(.624,0,0)


def wagonwheel(g):
    # Two dished wheels share a mesh. Bent felloes, shrink tyre, pinned nave.
    turn(g,'Iron',I,[(.548,-.05),(.564,-.05),(.574,-.042),(.574,.042),
         (.564,.05),(.548,.05)],40,True)
    for k in range(5):
        section=[(.472,-.033),(.481,-.044),(.554,-.044),(.554,.044),(.481,.044),(.472,.033)]
        g.loft('Oak' if k!=2 else 'Bark',R(72*k),
               [[(r*cos(a),r*sin(a),z) for r,z in section]
              for a in (.004+j*(tau/5-.008)/8 for j in range(9))])
        stud(g,'Bronze',R(72*k+6) @ T(.512,0,.043),.014)
    for k in range(10):
        g.loft('Oak',R(18+36*k),[[(u,y,z+p) for y,z in rect(w,h,.007)]
            for u,w,h,p in ((.082,.068,.069,.02),(.198,.056,.056,.014),
                            (.417,.043,.038,0),(.5,.056,.046,0))])
    turn(g,'Bark',I,[(.09,-.093),(.109,-.065),(.115,.062),(.093,.112)],16)
    for h in (-.051,.056):
        ring_band(g,'Iron',I,.12,h,.041,.019,16)
    turn(g,'Iron',I,[(.079,.105),(.08,.119),(.071,.131),(.041,.131),(.041,.16)],12)
    rod(g,'Bronze',I,(0,-.082,.145),(0,.082,.145),.012,8)
    bead(g,'Iron',T(0,-.084,.144) @ RY(90),.025,.007,10,5)


def sheaf(g,x,z,r,length,seed):
    # Tied threshing straw, compressed under two cords. Stalk ends turn
    # outwards from the binding and overhang the end boards.
    b=T(x,0,z)
    def section(a,v):
        cr=1-.148*exp(-((abs(v)-.56)/.096)**2)
        u=r*cr*(.94+.038*cos(7*a+v+seed)+.02*sin(11*a-v))
        return V((u*cos(a)+.021*sin(2*v+seed),v*length/2,
                  u*.824*sin(a)+.013*cos(v*3+seed)-.031*abs(v)**6))
    def row(v):
        return [tuple(section(tau*j/24,v)) for j in range(24)]
    g.loft('Cord' if seed==1 else 'Honey',b,[row(v) for v in
           (-1,-.81,-.663,-.56,-.45,0,.45,.56,.663,.81,1)])
    for s in BOTH:
        line(g,'Leather',b,[section(a,.56*s) for a in (j*tau/24 for j in range(24))],
             .018,6,Y,True)
        for i in range(16):
            ang=i*2.4+seed*.83
            start=section(ang,s*.6)*V((.93,1,.93))
            p=section(ang+.034,.9*s)
            q=section(ang+.08,1.004*s)+V((.02*sin(i),s*(.045+.089*(.5+.5*cos(i*8.9))),.041*cos(i)-.035))
            line(g,'Cord' if i%4 else 'Linen',b,[start,p,q],[.014,.012,.003],4,Z)
        # Torn cut ends. The stalks start inside the planar binding core,
        # each emerging at a different depth with splayed and crumpled tips.
        for j in range(48):
            a=j*2.39996+seed
            u=r*.87*sqrt((j+.6)/48)
            t=cos(j*8.7+seed)
            X1=u*cos(a)+.022*sin(2*s+seed)
            Z1=u*.81*sin(a)-.04
            bundle=[(X1,(length*.5-.039)*s,Z1),
                    (X1+.007*t,(length*.5+.011+.009*t)*s,Z1-.005),
                    (X1+.019*t,(length*.5+.057+.03*sin(j*11.7))*s,Z1+.02*sin(13*j))]
            g.loft(('Linen','Cord','Honey','Cord','Honey')[j%5],b,
                   [[(x+w*c,y,z+w*d) for c,d in circle(5,a)] for (x,y,z),w in
                    zip(bundle,[.037,.029+.006*t,.011+.007*t])])
    for i in range(12):
        a=i*.401-.53
        line(g,'Cord' if i%4 else 'Honey',b,[section(a+.024*sin(i+v),v)
             for v in (-.577,-.429,-.14,.19,.45,.568)],.009,4,Z)


def cart(parts):
    g=Part('Handcart',PARKED)
    w=Part('NearWheel',PARKED @ T(-.735,.1,.562) @ RY(-90))
    w.instances=[('R11_C_FarWheel',PARKED @ T(.735,.1,.562) @ RY(90))]
    h=Part('BoundStraw',PARKED)
    parts.extend([g,w,h])
    wagonwheel(w)
    rod(g,'Iron',I,(-.83,.1,.562),(.83,.1,.562),.063,14)
    for j in range(7):
        plank(g,'Oak' if j%3 else 'Bark',T((j-3)*.17,0,.774),.167,2.105,.089,.006)
    for s in BOTH:
        x=s*.421
        plank(g,'Oak',T(x,0,.686),.121,2.056,.111,.008)
        block(g,'Iron',T(x,.1,.483),.154,.201,.193,.016)
        for j in range(3):
            plank(g,'Oak' if j!=1 else 'Bark',T(s*.588,0,.88+j*.119),.063,2.103,.115,.007)
        for y in (-.961,.887):
            block(g,'Oak',T(s*.632,y,.696),.056,.106,.57,.007)
            for z in (.78,1.14):
                stud(g,'Iron',T(s*.657,y,z) @ RY(s*90),.023)
        strut(g,'Oak',I,(x,-.786,.687),(s*.405,-1.814,.63),.098,.105,.009)
        F,l=along((s*.405,-1.761,.633),(s*.399,-2.069,.617))
        turn(g,'Honey',F,[(.049,0),(.051,.036),(.032,.063),(.031,.247),
                          (.04,.259),(.04,.28),(.035,.297)],12)
        ring_band(g,'Iron',F,.055,.046,.026,.016,12)
        strut(g,'Oak',I,(x,-.84,.645),(s*.46,-1.041,-.035),.091,.093,.008)
        strut(g,'Bark',I,(x,-.378,.65),(s*.45,-.978,.166),.058,.055,.004)
        block(g,'Iron',T(s*.458,-1.03,-.038),.108,.128,.075,.008)
        plank(g,'Oak',T(0,s*1.019,.913),1.148,.061,.195,.006)
        # Wheel chocks hold the downhill side of both tyres.
        poly(g,'Bark',T(.735*s+.076,-.02,-.039) @ RY(-90),
             [(0,0),(.027,0),(.143,-.244),(0,-.251)],.152)
    plank(g,'Oak',T(0,-.97,.194),.919,.067,.078)
    for i,x in enumerate((-.261,.261)):
        sheaf(h,x,1.031,.273,1.857,.4+1.76*i)
    sheaf(h,0,1.322,.301,1.969,1)
    for s in BOTH:
        y=.771*s
        line(h,'Cord',I,[(-.62,y,.859),(-.631,y,1.166),(-.475,y,1.222),(-.248,y,1.367),(-.131,y,1.49),
            (0,y,1.535),(.14,y,1.493),(.247,y,1.369),(.48,y,1.224),(.626,y,1.162),(.62,y,.859)],.019,7,Y)
        for t in BOTH:
            stud(g,'Iron',T(.615*t,y,.864) @ RY(90*t),.029)



def cask(g,r,h):
    # Sixteen stave joints taper in two directions; the head is sunk within
    # the chime and fitted from boards of unequal chord length.
    n=16
    def width(t): return r*(1-.61*(t-.51)**2)
    for j in range(n):
        def stave(t):
            rr=width(t)
            return [(u*cos(a),u*sin(a),t*h) for a,u in
                ((.004,rr-.032),(.004,rr-.005),(.019,rr),(tau/n-.019,rr),
                 (tau/n-.004,rr-.005),(tau/n-.004,rr-.032))]
        g.loft('Bark' if j%5 in (0,2) else 'Oak',R(j*360/n),
               [stave(t) for t in (0,.229,.5,.756,1-.003*(j%3))])
    for u in (.083,.289,.729,.925):
        r1=width(u-.024)+.013
        r2=width(u+.024)+.013
        z=h*u
        turn(g,'Iron',R(180/n),[(r1-.02,z-.022),(r1,z-.022),
            (r2,z+.022),(r2-.02,z+.022)],n,True)
        stud(g,'Bronze',R(u*330) @ T(0,-(r1+r2)/2+.008,z) @ FRONT,.012)
    turn(g,'Walnut',I,[(width(0)-.011,.031),(width(1)-.013,h-.051)],16)
    rr=width(1)-.023
    for j in range(-3,4):
        x=rr*j/3.5
        xx=[x+rr*q/7.25 for q in (-1,0,1)]
        poly(g,'Bark' if j%3 else 'Oak',T(0,0,h-.054),
             [(a,sqrt(rr*rr-a*a)) for a in xx]+[(a,-sqrt(rr*rr-a*a)) for a in reversed(xx)],.025)
    turn(g,'Honey',T(-.075,.121,h-.035),[(.031,0),(.033,.017),(.029,.024)],10)


def case(g,w,d,h):
    for s in BOTH:
        for j in range(4):
            z=(j+.5)*h/4
            plank(g,'Oak' if j!=2 else 'Bark',T(0,(d/2-.047)*s,z),w-.069,.039,h/4-.004)
            plank(g,'Bark' if j%2 else 'Oak',T((w/2-.049)*s,0,z),.039,d-.099,h/4-.004)
        for t in BOTH:
            block(g,'Walnut',T((w/2-.059)*s,(d/2-.049)*t,0),.109,.09,h,.005)
        for z in (.046,h-.046):
            plank(g,'Bark',T(0,(d/2-.016)*s,z),w,.037,.091)
            plank(g,'Oak',T((w/2-.017)*s,0,z),.04,d-.065,.091)
            for t in BOTH:
                stud(g,'Iron',T((w/2-.061)*t,(d/2+.001)*s,z) @ RX(-90*s),.011,6)
        strut(g,'Bark',I,(-w*.43,(d/2-.017)*s,.091),(w*.43,(d/2-.017)*s,h-.091),.036,.085)
        # Long end handholds in a pair of screwed on cleats.
        plank(g,'Oak',T(s*(w/2-.008),0,h*.61),.057,d*.53,.067)
        for t in BOTH:
            stud(g,'Iron',T(s*(w/2+.02),t*.19*d,h*.61) @ RY(s*90),.011,6)
    for i in range(5):
        plank(g,'Bark' if i%3 else 'Oak',T(0,(i-2)*(d-.1)/5,h-.027),w-.115,(d-.1)/5-.004,.046)


def supply(parts):
    for i,(r,h,pa,pb) in enumerate((
           (.36,1.016,(-14.9,-69.3,31),(14.8,-77.2,-28)),
           (.34,.95,(-14.1,-69.12,-53),(13.9,-77.58,18)),
           (.334,.962,(-14.7,-70.2,7),(-7.68,-77.673,84)))):
        g=Part('CoopersBarrel'+str(i),T(*pa[:2],-.034) @ R(pa[2]))
        g.instances=[('R11_C_RainBarrel'+str(i),T(*pb[:2],-.034) @ R(pb[2]))]
        parts.append(g)
        cask(g,r,h)
    g=Part('LowerCrate',T(-13,-69.2,-.037) @ R(degrees(.2)))
    g.instances=[('R11_C_ArcadeCrate',T(-8.6,-77.831,-.037) @ R(degrees(.1))),
                 ('R11_C_SpareCrate',T(12.6,-77.69,-.037) @ R(degrees(-.2)))]
    h=Part('UpperCrate',T(-13.081,-69.221,.602) @ R(degrees(-.15)))
    parts.extend((g,h))
    case(g,.9,.7,.64)
    case(h,.694,.569,.503)




def recess(parts):
    # Non-interactive service niches. These rear linings sit inside the
    # thickness of the existing lateral walls, behind the arched reveals.
    g=Part('EastRecessBacking',T(16.233,-73.5,0) @ R(-90),'S')
    g.instances=[('R11_S_WestRecessBacking',T(-16.233,-73.5,0) @ R(90))]
    parts.append(g)
    plank(g,'Basalt',T(0,.117,1.613),1.789,.158,3.302,.007)
    for i in range(12):
        plank(g,'Bark' if i%4!=1 else 'Oak',T((i-5.5)*.143,0,1.56),.14,.087,3.2,.006)
    for z in (.212,1.68,2.304):
        plank(g,'Walnut',T(0,-.081,z),1.73,.091,.129,.01)
    strut(g,'Bark',I,(-.81,-.066,.27),(.81,-.066,1.63),.083,.121,.008)


def yardtools(g):
    # Five tools sit on the stones. Their shafts pass through a wall-mounted
    # comb, with a little play between each of the paired wooden fingers.
    plank(g,'Oak',T(0,-.047,1.259),2.435,.115,.147,.007)
    for i,x in enumerate((-.931,-.47,0,.464,.931)):
        H=(1.92,1.745,1.798,1.504,1.891)[i]
        for s in BOTH:
            strut(g,'Bark',I,(x+s*.061,-.055,1.225),(x+s*.061,-.286,1.257),.048,.059,.005)
            stud(g,'Iron',T(x+s*.134,-.101,1.26) @ FRONT,.015)
        F=T(x,-.311,-.033) @ RX(-6.28) @ R((-13,5,11,-9,6)[i])
        turn(g,'Oak' if i%2 else 'Honey',F,
             [(.029,.196),(.032,.49),(.024,H-.255),(.031,H-.099),(.032,H-.014),(.02,H)],12)
        if i in (1,3):
            # D-grip shovel with forged socket, dished blade and rolled tread.
            ring_band(g,'Iron',F,.036,H-.077,.094,.014,12)
            line(g,'Iron',F,[(-.112,0,H+.128),(-.097,0,H+.07),(-.025,0,H-.025),
                 (.025,0,H-.025),(.097,0,H+.07),(.112,0,H+.128)],.016,8,Y)
            rod(g,'Honey',F,(-.117,0,H+.122),(.117,0,H+.122),.023,10)
            turn(g,'Iron',F,[(.046,.181),(.036,.352),(.041,.371),(.041,.395)],12)
            def blade(u,v):
                a=2*u-1
                width=(.143 if i==1 else .132)*(.755+.245*v)
                bottom=.016+(.134 if i==1 else .04)*a*a
                return F @ V((a*width,-.022-.035*a*a-.046*(1-v)**2,bottom+v*(.303-bottom)))
            fabric(g,'Iron',blade,[u/10 for u in range(11)],[0,.075,.335,.663,1],.017)
            line(g,'Bronze',I,[blade(u/10,.04) for u in range(11)],.008,6,Y)
            for s in BOTH:
                rod(g,'Iron',F,(s*.028,-.019,.285),(s*.135,-.064,.285),.018)
        elif i==2:
            # The tooth tips and ferrule are continuous with the fork head.
            turn(g,'Iron',F,[(.033,.255),(.034,.428),(.036,.448)],10)
            rod(g,'Iron',F,(-.137,0,.273),(.137,0,.273),.024)
            for j in range(4):
                u=(j-1.5)*.086
                line(g,'Iron',F,[(u,0,.281),(u,-.008,.199),(u,-.026,.077),(u,-.066,.01)],
                     [.017,.016,.013,.005],8,X)
        elif i==4:
            # A stiff yard broom bound in two places. The worn bottom edge
            # flares towards the floor instead of tapering to a cylinder.
            for j in range(18):
                a=(j-8.5)/8.5
                q=.022*cos(4*j)
                line(g,'Cord' if j%3 else 'Bark',F,[(a*.032,q,.392),(a*.059,q,.247),
                        (a*.09,q,.127),(a*.15,q-.044-.024*a*a,.014+.011*sin(j*3.3))],
                        [.013,.022,.021,.014],6,X)
            for z,width in ((.34,.062),(.261,.081)):
                line(g,'Leather',F,[(width*c,.043*s,z) for c,s in circle(14)],.015,7,Z,True)
        else:
            turn(g,'Iron',F,[(.046,.161),(.034,.365),(.039,.398)],10)
            rod(g,'Iron',F,(-.174,0,.19),(.174,0,.19),.028)
            for t in range(8):
                a=(t-3.5)*.046
                line(g,'Iron',F,[(a,.01,.198),(a,-.023,.1),(a,-.081,.016)],[.012,.012,.007],6,X)


def tools(parts):
    g=Part('ToolChest',T(15,-70.8,0))
    h=Part('PryBarAndChisels',g.frame)
    rack=Part('WallRakeAndBroom',T(16,-70.86,0) @ R(-90))
    parts.extend([g,h,rack])
    yardtools(rack)
    for s in BOTH:
        for t in BOTH:
            block(g,'Oak',T(.508*s,.193*t,-.04),.092,.092,.73,.009)
            block(g,'Iron',T(.508*s,.193*t,-.04),.103,.101,.106,.006)
        plank(g,'Bark',T(0,.198*s,.584),1.056,.057,.108)
        plank(g,'Bark',T(.509*s,0,.164),.065,.426,.083)
        plank(g,'Oak',T(.574*s,0,.769),.045,.512,.19)
        plank(g,'Oak',T(0,.238*s,.769),1.12,.042,.188)
    plank(g,'Oak',T(0,0,.159),1.073,.088,.062)
    plank(g,'Walnut',T(0,0,.661),1.226,.545,.09,.007)
    plank(g,'Bark',T(0,0,.712),1.137,.48,.044)
    plank(g,'Oak',T(0,.074,.765),1.13,.025,.082)
    for s in BOTH:
        for x in (-.539,.539):
            plank(g,'Iron',T(x,.261*s,.766),.061,.012,.187,.003)
            for z in (.71,.824):
                stud(g,'Bronze',T(x,.268*s,z) @ RX(-90*s),.01)
    # Open tray, braced hinges set on the actual rear edge.
    L=T(0,.237,.853) @ RX(78)
    for i in range(4):
        plank(g,'Bark' if i%3 else 'Oak',L @ T(0,.068+.124*i,0),1.178,.122,.044,.004)
    for s in BOTH:
        plank(g,'Oak',L @ T(.51*s,.247,.026),.091,.491,.044)
        rod(g,'Iron',I,(s*.445,.245,.863),(s*.579,.245,.863),.022)
        plank(g,'Iron',L @ T(.507*s,.099,.054),.052,.219,.014,.003)
        stud(g,'Bronze',L @ T(.507*s,.18,.06),.013)
        line(g,'Leather',I,[(s*.569,-.097,.831), (s*.568,-.02,.921), (s*.567,.28,1.229)],
             .019,6,X,depth=.39)
    panel(g,'Iron',T(0,-.256,.802) @ FRONT,.119,.099,.027,.014,.01,1)
    stud(g,'Bronze',T(0,-.258,.81) @ FRONT,.019)
    # Long crowbar rests across two notched blocks and exactly crosses the
    # original (15, -70.8, .8) prop marker. No emission or writing.
    for x in (-.299,.27):
        for t in BOTH:
            plank(h,'Honey',T(x,.037*t,.768) @ RX(-t*26),.061,.044,.076,.003)
    line(h,'Iron',I,[(-.524,-.09,.75),(-.476,-.022,.783),(-.426,0,.8),
        (.356,0,.8),(.407,-.002,.824),(.423,-.018,.874),(.413,-.054,.93),
        (.372,-.081,.96),(.314,-.09,.969)], [.024,.028,.027,.027,.028,.029,.028,.026,.023],10,Y)
    for t in BOTH:
        line(h,'Iron',I,[(.32,-.09,.969),(.288,-.09+.012*t,.968),(.255,-.09+.018*t,.958)],
             [.016,.011,.007],7,Y)
    for i in range(8):
        ring_band(h,'Leather',T(-.236+.02*i,0,.8) @ RY(90),.031,0,.019,.01,10)
    for i in range(3):
        Q=T(-.51+i*.333,-.146,.76) @ R(i*7-6) @ RY(90)
        turn(h,'Honey',Q,[(.021,0),(.028,.011),(.026,.084),(.019,.103),(.021,.123)],10)
        turn(h,'Iron',Q,[(.023,.116),(.023,.13),(.011,.132),(.011,.241)],10)
        plank(h,'Iron',Q @ T(.013,0,.264),.014,.037,.067,.003)




def counter(g):
    # No room behind this counter. The arched wall reveal remains intact.
    for s in BOTH:
        x=s*.709
        for y in (-.088,.722):
            block(g,'Basalt',T(x,y,-.042),.142,.144,.189,.011)
            block(g,'Oak',T(x,y,.122),.102,.104,.817,.008)
        plank(g,'Oak',T(x,.322,.461),.064,.835,.759)
        for z in (.152,.821):
            plank(g,'Walnut',T(x,.322,z),.09,.87,.092)
        strut(g,'Bark',I,(x,.14,.63),(x,-.235,.909),.073,.081)
        # Stiles continue through the counter into the pigeonholes above.
        block(g,'Oak',T(x,.687,.829),.112,.136,1.314,.009)
        block(g,'Bark',T(x,.412,.958),.082,.538,1.179,.009)
        strut(g,'Oak',I,(x,.29,1.795),(x,.066,2.09),.067,.071)
    for i in range(11):
        plank(g,'Walnut' if i%3 else 'Bark',T((i-5)*.13,.752,1.128),.127,.042,2.034)
    for z in (.154,.66,.89):
        plank(g,'Oak',T(0,.326,z),1.48,.857,.071,.005)
    for i in range(6):
        M=T((i-2.5)*.208,-.094,.409)
        plank(g,'Bark' if i%2 else 'Oak',M,.205,.049,.451)
    for s in BOTH:
        F=T(.317*s,-.114,.411) @ FRONT
        panel(g,'Walnut',F,.624,.453,.049,.037,.022,1)
        for z in (-.158,.158):
            plank(g,'Iron',F @ T(s*.226,z,.049),.177,.049,.028,.004)
            for t in BOTH:
                stud(g,'Bronze',F @ T(s*.221+t*.051,z,.063),.011)
        stud(g,'Bronze',F @ T(-.214*s,.073,.003),.024)
        bead(g,'Iron',F @ T(-.214*s,.039,.018),.039,.007,14,6)
        Q=T(.322*s,-.091,.781) @ FRONT
        block(g,'Oak',Q,.634,.174,.063,.007)
        panel(g,'Walnut',Q @ T(0,0,.06),.592,.142,.018,.014,.01,1)
        stud(g,'Bronze',Q @ T(0,0,.062),.035)
        bead(g,'Iron',Q @ T(0,-.026,.088) @ RX(-14),.037,.006,14,6)
    # Countertop ends a little beyond the knee braces.
    block(g,'Walnut',T(0,.248,.893),1.589,1.115,.049,.008,.029)
    block(g,'Oak',T(0,.248,.933),1.627,1.129,.042,.007,.03)
    for z in (1.542,1.757,2.081):
        plank(g,'Walnut',T(0,.396,z),1.48,.686,.058,.007)
        plank(g,'Oak',T(0,.066,z),1.529,.046,.082,.006)
    for i in range(5):
        x=(i-2)*.26
        plank(g,'Oak',T(x,.399,1.291),.035,.619,.464,.004)
    for x in (-.429,0,.429):
        plank(g,'Bark',T(x,.408,1.918),.035,.609,.301,.004)
    mould(g,'Oak',T(0,.398,2.089),1.68,.813,.044,[(.064,0),(.056,.041),(.009,.079),(0,.111),(.009,.119)])
    plank(g,'Bark',T(0,.137,1.647),1.404,.088,.143,.006)


def tallies(g):
    for i in range(8):
        x=(i-3.5)*.166
        F=T(x,.082,1.674) @ FRONT
        turn(g,'Bronze',F,[(.029,-.012),(.029,.008),(.012,.015),(.011,.075),
             (.018,.08),(.018,.093),(.013,.099)],10)
        if i==5:
            continue
        A=F @ T(0,0,.06) @ R(7*sin(i*4.71))
        line(g,'Cord',A,[(-.017,-.096,0),(-.025,-.024,0),(-.012,.011,0),
            (.003,.016,0),(.014,.009,0),(.022,-.033,0),(.006,-.101,0)],.004,6,Z)
        block(g,'Honey' if i%3!=0 else 'Bark',A @ T(0,-.139,-.007),.068,.121,.014,.003,.011)
        stud(g,'Bronze',A @ T(0,-.095,.007),.007)
        for j in range(1+i%3):
            plank(g,'Indigo' if i%2 else 'Wine',A @ T(0,-.17+j*.016,.007),.067,.009,.004,.001)
    # Rolled bundles filed under the corresponding peg. One slot stays empty.
    for i,x in enumerate((-.583,-.395,-.13,.13,.395,.584)):
        if i==4:continue
        for j in range((1,2,3,1,2,2)[i]):
            A=T(x,.107+.034*sin(i*7.91+j),1.026+.094*j) @ RX(-90)
            turn(g,'Parchment' if i%2 else 'Linen',A,
                 [(.012,0),(.042,0),(.049,.012),(.049,.413),(.012,.413)],12,True)
            ring_band(g,'Wine' if i%2 else 'Indigo',A,.053,.085,.046,.009,12)
            line(g,'Parchment',A,[((.014+.0015*j)*cos(j*.57),(.014+.0015*j)*sin(j*.57),0)
                for j in range(20)],.004,5)
    for x in (-.572,-.216,.222,.559):
        a=T(x,.275,1.785)
        for i in range(2):
            f=a @ T(0,0,.077*i) @ R(4*sin(x*10+i*3))
            block(g,'Parchment',f,.212,.374,.069,.004)
            for z in (.002,.069):
                plank(g,'Wine' if x>0 else 'Indigo',f @ T(0,0,z),.229,.393,.012,.003)
            plank(g,'Bark',f @ T(.018,-.188,.036),.053,.017,.078,.003)


def register(g):
    # Open stitched register at the pickup marker, with uneven ruled leaves,
    # one crossed-out entry, and the absent tally laid face down beside it.
    F=T(0,0,.975) @ R(-6)
    block(g,'Wine',F,.628,.426,.017,.005,.018,2)
    for s in BOTH:
        A=F @ T(.153*s,0,.014)
        for i in range(4):
            block(g,'Parchment' if i<3 else 'Pearl',A @ T(0,0,.011*i) @ R(.35*sin(i*3+s)),
                .289+.002*i,.394+.002*sin(i*2.3),.012,.0017,.006)
        def leaf(u,v):
            return F @ V((s*(.004+.295*u),.198*(2*v-1),
                .057+.021*sin(pi*u)**.55+.006*sin(v*8)*u+.044*max(0,(v+u-1.71)/.29)**2))
        rows=[]
        for k in range(13):
            edge=[leaf(i/16,k/12) for i in range(17)]
            rows.append(edge+[p-Z*.003 for p in reversed(edge)])
        cloth_skin(g,'Pearl',rows)
        for i in range(9):
            v=.106+i*.091
            def pen(a,b,m='Ink',v=v):
                line(g,m,I,[leaf(a+(b-a)*j/5,v)+.00055*Z for j in range(6)],.0015,4,Z)
            pen(.131,.383+.11*sin(5*i+s))
            pen(.554,.756+.052*sin(2*i+s))
            if i%3:pen(.823,.881,'Wine')
            if i==5 and s==1:
                line(g,'Wine',I,[leaf(.112+.787*j/9,v-.04+.067*j/9)+.0012*Z
                      for j in range(10)],.0023,5,Z)
    for i in range(7):
        bead(g,'Cord',F @ T(0,(i-3)*.053,.049) @ FRONT,.013,.0034,12,5)
    # Narrow ribbon laid flat on the spine, turning over the counter edge.
    path=[(0,.182,.059),(0,.08,.061),(-.003,-.137,.061),(-.013,-.206,.054),
          (-.017,-.23,.011),(-.041,-.309,.004),(-.047,-.325,-.014),(-.043,-.33,-.154)]
    line(g,'Wine',F,path,.0022,6,X,depth=5.)
    A=T(.439,-.055,.975) @ R(-17)
    block(g,'Honey',A,.07,.128,.016,.003,.009)
    for j in range(3):
        plank(g,'Indigo',A @ T(0,-.046+j*.013,.016),.069,.009,.004,.001)
    line(g,'Cord',A,[(.014,.032,.016),(.07,.059,.009),(.115,.051,.005),
          (.151,.013,.004),(.122,-.031,.005),(.08,-.043,.01),(-.009,.029,.016)],.005,6)
    stud(g,'Bronze',A @ T(.003,.031,.015),.01)
    turn(g,'Ink',T(-.469,-.039,.975),[(.062,0),(.071,.014),(.058,.083),(.034,.097),
           (.034,.126),(.038,.135),(.026,.135),(.024,.077)],16)
    ring_band(g,'Bronze',T(-.469,-.039,.975),.039,.12,.021,.012,16)


def office(parts):
    F=T(-15,-73.4,0) @ R(90)
    g=Part('StewardsHutch',F)
    h=Part('FineRollsAndPegs',F)
    book=Part('WardRegister',F)
    parts.extend([g,h,book])
    counter(g)
    tallies(h)
    register(book)



def _audit(objects):
    bpy.context.view_layer.update()
    assets=set()
    triangles=0
    for obj in objects:
        me=obj.data
        name=obj.name
        assert obj.type=='MESH' and obj.parent is None and obj.matrix_world.determinant()>0.,name
        assert name.startswith(('R11_C_','R11_S_')) and len(name.encode('ascii'))<=55,name
        assert len(me.materials)<=8 and all(m.name in SWATCH for m in me.materials),name
        for p in obj.bound_box:
            x,y,z=obj.matrix_world @ V(p)
            assert -16.65<x<16.65 and -79.15<y<-67.17 and -.08<z<7.49,(name,x,y,z)
        if me not in assets:
            assets.add(me)
            me.calc_loop_triangles()
            assert len(me.loop_triangles)>0 and not me.validate_material_indices(),name
            assert all(f.area>1e-10 and .999<f.normal.length<1.001 for f in me.polygons),name
            assert all(t.area>1e-10 and t.normal.dot(me.polygons[t.polygon_index].normal)>.001
                       for t in me.loop_triangles),name
            assert all(isfinite(c) for v in me.vertices for c in v.co),name
        triangles+=len(me.loop_triangles)
    assert 10<=len(objects)<=50 and 120000<=triangles<=220000,(len(objects),triangles)
    print('[90 R11]',len(objects),'objects,',len(assets),'unique meshes,',triangles,'triangles')


def build():
    parts=[]
    for make in (bridge,shelters,washlines,well,cart,supply,recess,tools,office):
        make(parts)
    objects=[]
    for part in parts:
        obj=part.finish()
        objects.append(obj)
        for name,M in getattr(part,'instances',()):
            assert not bpy.data.objects.get(name),name
            copy=bpy.data.objects.new(name,obj.data)
            copy.matrix_world=M
            bpy.context.scene.collection.objects.link(copy)
            objects.append(copy)
    _audit(objects)
    return objects
