"""V0.2 | Fixed architectural witnesses, paired A/B geometry in Blender metres.
Local +Y enters the wall. The building side of every mounting is unchanged.
"""
from math import sin, cos, pi, tau, radians, sqrt
import bpy
import bmesh
from mathutils import Matrix, Vector

X, Y, Z = (Vector(v) for v in ((1,0,0), (0,1,0), (0,0,1)))
B, G, C, S = 'Bronze', 'Gilt', 'Copper', 'Silver'
W, I, L, T = 'Walnut', 'Iron', 'Leather', 'Cord'


def alloy(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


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



def block(m, p, dims, mat=W, bevel=.006, clip=None):
    """Hand-cut corners and two small arrises, no bevel modifier on export."""
    a, b, c = [s*.5 for s in dims]
    k = min(bevel, min(a,b,c)*.45)
    q = min(clip or k*1.5, .72*min(a,b))
    rows = []
    for h, e in ((-c,k),(-c+k,0),(c-k,0),(c,k)):
        rows.append([Vector(p)+Vector((x,y,h)) for x,y in strap(a-e,b-e,q-e*.58)])
    m.loft(rows, mat)


def rod(m, p, q, r, mat=B, n=9):
    d = Vector(q)-Vector(p)
    lathe(m, p, d, [(0,r),(d.length,r)], mat, n)


def hoop(m, p, r, wire, mat, n=24, side=X, up=Z, flat=None):
    path = [Vector(p) + side*(r*x) + up*(r*z) for x,z in circle(n)]
    tube(m, path, wire, mat, normal=side.cross(up), n=7, loop=True, shape=flat)


def peg(m, x, z, length=.13, r=.022, mat=B, collar=G):
    p = Vector((x,0,z))
    lathe(m,p,-Y,[(-.034,1.8*r), (.028,2.3*r), (.038,2.1*r),
                   (.053,r), (length-.022,.78*r), (length-.015,1.52*r),
                   (length,1.41*r),(length+.008,.78*r)],mat,12)
    rivet(m,p-Y*(length+.007),r*.72,collar)
    return p-Y*(length-.035)


def arc(p, r, a, b, n=12):
    return [Vector(p)+r*(sin(t)*X+cos(t)*Z)
            for t in [a+(b-a)*i/n for i in range(n+1)]]


def forged(m, p, z, r, mat=B):
    """Forged lip. Dark bed, raised bevel and bright beaten arris."""
    lathe(m, p, z, [(r*t,r*w) for t,w in
                    ((-.58,.59),(-.28,.75),(-.18,1),(0,1),(.11,.84),(.12,.59))],
          mat,16,(2,))


def stoup(m, back):
    # A shell cup, mounted by the spine. The outlet turns its mouth to the vault.
    base = Vector((0,-.018,.082))
    lathe(m, base,-Y,[(-.047,.205),(.02,.251),(.036,.249),(.048,.228),
                       (.042,.191),(.059,.162),(.066,.097)],B,40,(2,),.07)
    hoop(m,base-Y*.047,.186,.007,C,32)
    for j in range(11):
        a=tau*j/11
        d=sin(a)*X+cos(a)*Z
        leaf(m,base+d*.074-Y*.068,base+d*.188-Y*.044,.023,C,lift=.018,bow=.014)
    root=base-Y*.063
    lathe(m,root,-Y,[(-.012,.091),(.012,.093),(.025,.082),(.033,.064),
                      (.061,.056),(.076,.042)],C,20,(1,3),.04)
    s = 1 if back else -1
    path=[root-Y*.062,root-Y*.099]+[root-Y*(.099+.113*sin(a))+s*Z*(.113*(1-cos(a)))
                                     for a in [pi*i/24 for i in range(1,13)]]
    tube(m,path,.039,C,X,16)
    mouth=path[-1]+Z*s*.03
    forged(m,mouth,s*Z,.061,C)
    lathe(m,mouth,s*Z,[(.006,.033),(.008,.032)],I,16)
    # An actual concave bowl, radial lobes stop short of its polished rim.
    center=Vector((0,-.298,-.208))
    block(m,(0,-.091,-.272),(.117,.233,.077),B,.011)
    tube(m,bezier((0,.015,-.426),(0,-.107,-.423),(0,-.16,-.331),
                  (0,-.299,-.331),10),.035,B,X,shape=strap(1,.74))
    lathe(m,center,Z,[(-.146,.042),(-.134,.078),(-.104,.085),(-.092,.142),
                     (-.057,.204),(-.005,.249),(.017,.25),(.022,.239),
                     (.012,.227),(-.036,.192),(-.067,.132),(-.079,.044)],C,40,(5,6),.033)
    rivet(m,center-Z*.08,.028,B,Z)
    hoop(m,center+Z*.003,.251,.0065,G,40,X,Y)
    for x,y in circle(10):
        e=x*X+y*Y
        tube(m,[center+e*r+Z*h for r,h in ((.075,-.111),(.145,-.094),(.204,-.06),
                                           (.237,-.025),(.249,-.003))],.0065,B,Z,6)
        # Rolled water-leaf riveted to the underside of each flute.
        v=Vector((.95106*x-.30902*y,.95106*y+.30902*x,0))
        leaf(m,center+v*.112-Z*.095,center+v*.239-Z*.013,.024,B,
             (v-Z).normalized(),.016,.005)
        rivet(m,center+v*.213-Z*.044,.009,G,(v-Z).normalized(),7)


def yoke(m, back):
    # At rest each turn is vertical. The two bridging strops cross in depth.
    path=[Vector((x,-.052,.23+.086*cos(pi*x/.515))) for x in
          [.51*(i-9)/9 for i in range(19)]]
    tube(m,path,.053,'Oak',shape=strap(1,.94,.19))
    for s in (-1,1):
        x=s*.305
        z=.207
        peg(m,x,z,.202,.039)
        block(m,(x,-.05,z),(.088,.118,.138),B,.009)
        for dz in (-.045,.045):
            rivet(m,(x,-.11,z+dz),.009,G)
        p=path[0 if s<0 else -1]
        lathe(m,p,s*X,[(-.029,.071),(-.016,.076),(.008,.074),(.033,.056),
                      (.042,.032)],B,10,(1,))
        rivet(m,p+X*(s*.04),.024,C,X*s)
        leaf(m,(s*.011,-.104,.312),(s*.194,-.104,.258),.017,B,bow=s*.011)
        # The straps rest on the turned shoulders of the pegs, with square keepers.
        top=Vector((x,-.147,z))
        rx=.046
        bottom=Vector((x*(-1 if back else 1),-.147,-.275))
        def course(t, side):
            v=top.lerp(bottom,t)+X*(side*rx*(1+.55*sin(pi*t)))
            v.y+=.067*s*sin(pi*t)**2 if back else .012*sin(pi*t)
            return v
        loop=arc(top,rx,-pi/2,pi/2,8)
        loop += [course(i/12,1) for i in range(1,12)]
        loop += arc(bottom,rx,pi/2,1.5*pi,8)
        loop += [course(i/12,-1) for i in range(11,0,-1)]
        tube(m,loop,.0165,lambda k,j: 'Honey' if j in (0,4) else L,
             loop=True,shape=strap(1,1.21,.21))
        for side in (-1,1):
            for i in range(9):
                t=.14+.084*i
                v=course(t,side)-Y*.019
                a=(course(t+.01,side)-course(t-.01,side)).normalized()
                rod(m,v-a*.008,v+a*.008,.0026,T,6)
        block(m,(bottom.x,-.147,-.253),(.134,.055,.048),B,.005)
        block(m,(bottom.x,-.174,-.253),(.027,.007,.037),L,.002)
        for dx in (-.044,.044):
            rivet(m,(bottom.x+dx,-.176,-.253),.011,C)
        link(m,bottom-Z*.102,Y,.049,.054,.013,G,14,7)
    rivet(m,(0,-.104,.315),.029,B)
    for dz in (-.016,.016):
        tube(m,[v-Y*.05+Z*dz for v in path[5:14]],.0032,B,n=6)


def spoons(m, back):
    block(m,(0,-.015,.276),(.94,.077,.173),'Oak',.014,.032)
    block(m,(0,-.037,.37),(.989,.118,.043),W,.009)
    block(m,(0,-.057,.216),(.912,.017,.015),B,.003)
    for x in (-.415,.415):
        rivet(m,(x,-.055,.28),.018,B)
    for x in (-.279,0,.279):
        peg(m,x,.281,.148,.019)
        link(m,Vector((x,-.112,.257)),X,.029,.052,.009,B,16)
        root=Vector((x,-.112,.215))
        foot=Vector((0 if back else x,-.128,-.191 if not back else -.172))
        path=bezier(root,root-Z*.22,foot+Z*.133+Y*.018,foot,12)
        tube(m,path,lambda t:.017+.014*cos(pi*t)**6,S,shape=strap(1,.44,.19))
        tube(m,[v-Y*(.007+.005*cos(pi*i/12)**6) for i,v in enumerate(path)][2:11],
             .0039,B,n=7)
        for dz in (.0,-.035):
            lathe(m,root+Z*dz,-Z,[(-.009,.029),(0,.032),(.009,.029)],B,10,(1,))
        if not back or x==0:
            p=Vector((0 if back else x,-.129,-.303))
            v=foot-Z*.002
            lathe(m,v,-Y,[(-.02,.024),(-.008,.039),(.01,.039),
                           (.016,.032),(.02,.022)],B,14,(2,))
            rivet(m,v-Y*.021,.015,S)
            # Pressed two-sided bowl, concave towards the viewer.
            m.loft([[p+Vector((a*r*(.136 if back else .094),d,
                                  b*r*.139*(1-b*.13))) for a,b in circle(28)]
                    for r,d in ((.19,.043),(.52,.035),(.85,.017),(1,-.007),
                                (.99,-.014),(.93,-.014),(.77,.007),(.48,.025),(.19,.032))],
                   lambda k,j:G if k in (3,4) else S)
    for x in (-.14,.14):
        for s in (-1,1):
            leaf(m,(x,-.054,.252),(x+s*.064,-.054,.314),.012,B,bow=.008*s)


def divider(m, back):
    # An oversized school pair of compasses, pegged between two window reveals.
    p=Vector((0,-.108,.303))
    peg(m,0,.303,.174,.041)
    lathe(m,p,-Y,[(-.037,.063),(-.022,.081),(.026,.081),(.044,.07),
                   (.05,.058)],'Brass',24,(3,))
    hoop(m,p-Y*.053,.048,.005,B)
    lathe(m,p+Z*.069,Z,[(0,.017),(.027,.022),(.04,.039),(.109,.035),
                         (.121,.022)],W,14,(1,),.083)
    c=p+Y*.034
    band=arc(c,.322,pi-.96,pi+.96,32)
    tube(m,band,.026,B,shape=strap(1,.42,.18))
    for i in range(-9,10):
        t=pi+i*.095
        u=sin(t)*X+cos(t)*Z
        rod(m,c+u*.303-Y*.011,c+u*(.34 if not i%3 else .32)-Y*.011,
            .0031 if not i%3 else .0022,G,6)
    # Both legs use the same pivot but bent legs close tip to tip on B.
    for s in (-1,1):
        if back:
            path=bezier(p,p+X*s*.441-Z*.156,p+X*s*.323-Z*.497,
                        p+X*s*.105-Z*.616,18)
        else:
            path=[p+(s*.296*X-.622*Z)*(i/18) for i in range(19)]
        tube(m,path,lambda t:.03+.015*(1-t)**2,'Brass',shape=strap(1,.59))
        tube(m,[v-Y*(.0176+.009*(1-i/18)**2) for i,v in enumerate(path)][3:-1],
             .006,W,shape=strap(1,.62))
        foot=path[-1]
        d=(-s*X if back else (path[-1]-path[-2]).normalized())
        lathe(m,foot,d,[(-.034,.034),(-.024,.039),(.013,.038),(.02,.023),
                        (.105,.003)],I if s<0 else 'Ivory',12,(1,))
        a=min(path,key=lambda v:abs((v-p).length-.322))
        lathe(m,a,-Y,[(-.043,.016),(.019,.022),(.023,.032),(.038,.03)],B,12,(2,))
        rivet(m,a-Y*.037,.016,'Brass')
    rivet(m,p-Y*.075,.025,W)
    for x,z in circle(10):
        rivet(m,p-Y*.045+(x*X+z*Z)*.059,.0054,B,n=6)


def bell(m, back):
    # Cast bell with a free lip. The tongue and its little pull follow it when
    # the whole bell turns against gravity.
    pivot=Vector((0,-.301,0))
    for s in (-1,1):
        x=s*.277
        lathe(m,(x,.03,0),-Y,[(0,.077),(.055,.093),(.078,.086),(.095,.048),
                                (.122,.031),(.305,.027),(.328,.039),(.345,.04)],I,14,(2,6))
        tube(m,bezier((x,.012,-.297),(x,-.119,-.29),(x,-.112,-.066),
                      (x,-.292,-.008),12),.021,B,X,shape=strap(1,.62))
        rivet(m,(x,-.027,-.294),.039,B)
        for z in (-.064,.064):
            rivet(m,(x,-.046,z),.015,C)
        lathe(m,pivot+s*.113*X,s*X,[(0,.024),(.125,.028),(.137,.046),(.178,.044),
                                   (.19,.057),(.206,.051),(.213,.033)],B,12,(2,4))
        rivet(m,pivot+s*.324*X,.022,G,s*X)
    up=-Z if back else Z
    lathe(m,pivot,up,[(.209,.035),(.197,.068),(.165,.075),(.155,.112),(.119,.136),
                       (.054,.147),(-.044,.151),(-.114,.184),(-.159,.22),(-.174,.223),
                       (-.191,.21),(-.188,.186),(-.124,.162),(-.052,.135),(.092,.12),
                       (.128,.09),(.138,.031)],B,32,(1,3,8,10))
    for h,r in ((.086,.144),(-.077,.166),(-.121,.189)):
        hoop(m,pivot+up*h,r,.0065,C,32,X,Y)
    for j in range(12):
        u=cos(j*pi/6)*X+sin(j*pi/6)*Y
        leaf(m,pivot+u*.15-up*.046,pivot+u*.14+up*.094,.018,G,u,.01,.01)
        rivet(m,pivot+u*.19-up*.121,.0095,C,u,7)
    link(m,pivot+up*.226,X,.047,.064,.013,G)
    rod(m,pivot+up*.153,pivot-up*.255,.014,I)
    lathe(m,pivot,-up,[(.188,.012),(.216,.037),(.24,.052),(.267,.043),
                       (.285,.018),(.32,.012)],C,14,(4,))
    link(m,pivot-up*.347,X,.033,.043,.008,I)
    link(m,pivot-up*.409,Y,.029,.035,.009,C)
    drop(m,pivot-up*.442,.137,.031,'Wine',-up)


def timer(m, back):
    # Ribbed clepsydra-like sand measure. The run of pale grains never comes
    # loose from its mouth. A small drain at one end identifies the fixed base.
    p=Vector((0,-.239,0))
    for s in (-1,1):
        block(m,(0,-.103,s*.347),(.144,.28,.048),B,.009)
        lathe(m,p,s*Z,[(.307,.158),(.312,.197),(.325,.21),(.343,.21),
                       (.36,.196),(.368,.182),(.378,.179)],W,28,(1,4))
        hoop(m,p+s*Z*.311,.129,.009,C,24,X,Y)
    for x in (-1,1):
        for y in (-1,1):
            q=p+(x*X+y*Y)*.126
            lathe(m,q,Z,[(-.33,.028),(-.296,.029),(-.276,.021),(-.254,.022),
                          (-.23,.014),(-.023,.013),(0,.021),(.024,.013),(.23,.014),
                          (.254,.022),(.276,.021),(.296,.029),(.328,.028)],B,10,(2,5,9))
    # Eight lobed openwork stays trace the two opposed funnels.
    for j in range(8):
        d=sin(pi*j/4)*X+cos(pi*j/4)*Y
        tube(m,[p+Z*(s*h)+d*r for s,seq in ((-1,[(.31,.129),(.26,.138),(.21,.131),
                  (.143,.094),(.06,.03),(.026,.022)]),(1,[(.026,.022),(.06,.03),
                  (.143,.094),(.21,.131),(.26,.138),(.31,.129)])) for h,r in seq],
             .0065,'Brass',Z.cross(d),6)
    lathe(m,p,Z,[(-.041,.036),(-.032,.039),(-.015,.028),(.015,.028),
                 (.032,.039),(.041,.036)],B,16,(0,4))
    up=-Z if back else Z
    lathe(m,p,-up,[(.025,.008),(.123,.007),(.153,.012),(.185,.038),(.268,.119),
                    (.309,.122)],'Ivory',26,rib=.015)
    lathe(m,p,up,[(.035,.014),(.094,.043),(.124,.066),(.126,.055),
                   (.117,.008)],'Ivory',18)
    drop(m,p-Z*.371,.094,.038,C)
    for x,y in circle(8):
        for s in (-1,1):
            a=x*X+y*Y
            rivet(m,p+s*Z*.334+.208*a,.011,B,a,7)


def scales(m, back):
    # The kitchen's weighing arm has equal lever lengths. On the reverse the
    # iron bob rises above the empty beaten pan, with both sets of chains taut.
    q=peg(m,0,.214,.286,.034)
    a=.325 if back else -.325
    d=cos(a)*X+sin(a)*Z
    lathe(m,q,-Y,[(-.036,.052),(-.023,.078),(.019,.078),(.038,.065)],B,24,(1,))
    rivet(m,q-Y*.038,.038,C)
    tube(m,[q+(.418*i/12)*d for i in range(-12,13)],
         lambda t:.019+.02*sin(pi*t)**2,'Honey',shape=strap(1,.86))
    for s in (-1,1):
        e=q+s*d*.363
        lathe(m,e,d*s,[(-.034,.035),(-.02,.041),(.016,.041),(.026,.032),
                       (.067,.041),(.082,.028)],B,10,(1,4))
        link(m,e-Z*.052,X,.029,.054,.009,C,14,7)
        link(m,e-Z*.136,Y,.027,.047,.009,B,14,7)
        rivet(m,e-Y*.039,.015,G)
        for i in range(1,6):
            r=.09+i*.037
            x=q+s*d*r-Y*(.019+.02*cos(pi*r/.836)**2)*.86
            rod(m,x-.012*Z,x+.012*Z,.0038,B,6)
        if s<0:
            pan=e-Z*.439
            for x,y in circle(3):
                v=pan+(x*X+y*Y)*.188
                rod(m,e-Z*.166,v,.0055,B,7)
                rivet(m,v,.016,B,Z)
            lathe(m,pan,Z,[(-.08,.044),(-.074,.094),(-.059,.146),
                           (-.023,.188),(-.006,.203),(.004,.201),
                           (.006,.185),(-.034,.158),(-.054,.115),(-.063,.04)],C,30,(4,))
            hoop(m,pan-Z*.06,.145,.005,B,30,X,Y)
            hoop(m,pan-Z*.074,.093,.004,G,24,X,Y)
            rivet(m,pan-Z*.08,.019,B,-Z)
        else:
            link(m,e-Z*.211,X,.038,.044,.009,G,16)
            lathe(m,e,-Z,[(.241,.028),(.253,.045),(.265,.051),(.295,.049),
                            (.344,.102),(.369,.113),(.475,.114),(.487,.104),
                            (.518,.074)],I,16,(1,5,7),.035)
            hoop(m,e-Z*.454,.114,.007,C,20,X,Y)


def keys(m, back):
    block(m,(0,-.009,.048),(.508,.064,.622),W,.013,.027)
    for z in (-.206,.303):
        block(m,(0,-.043,z),(.514,.022,.064),I,.008)
        for x in (-.21,.21):
            rivet(m,(x,-.056,z),.018,B)
    for s in (-1,1):
        x=s*.112
        peg(m,x,.215,.151,.017)
        center=Vector((x,-.114,.17))
        # Pierced wards. Two shafts welded to one long bow on the return.
        if not back:
            link(m,center,X,.074,.062,.013,'Brass',20)
        elif s==1:
            link(m,center-x*X,X,.192,.072,.014,'Brass',32)
            tube(m,[center-X*x+Z*h for h in (-.073,.073)],.009,C)
        for v in (-1,1):
            leaf(m,center-.05*Z,center+v*.044*X+.009*Z,.011,B,bow=.013*v)
        p=center-Z*.048
        lathe(m,p,-Z,[(-.015,.018),(.01,.031),(.022,.033),(.029,.017),
                      (.057,.016),(.064,.025),(.078,.025),(.089,.014),
                      (.228,.015),(.243,.024),(.254,.023),(.263,.016),
                      (.335,.016),(.35,.012)],'Brass',12,(1,5,9))
        d=-s if back else s
        for dx,dz,w,h in ((.035,.293,.056,.057),(.073,.273,.024,.017),
                          (.064,.31,.019,.022),(.086,.319,.03,.021)):
            block(m,p+X*dx*d-Z*dz,(w,.021,h),'Brass' if dx>.04 else B,.003)
        hoop(m,p+X*d*.047-Z*.29-Y*.011,.009,.003,C,12)
        for i in range(4):
            hoop(m,p-Z*(.109+.012*i),.015,.0031,C,10,X,Y)
    if back:
        block(m,(0,-.114,-.197),(.061,.026,.02),'Brass',.003)
        rivet(m,(0,-.127,-.197),.011,G)


def wind(m, back):
    # Yard vane. The swallow keeps its heading, the cloth winds back into
    # the beak on B. All sheet feathers have a ridge, a thick root and a tip.
    center=Vector((0,-.224,.073))
    lathe(m,(0,.03,-.237),-Y,[(0,.085),(.055,.111),(.076,.105),(.096,.071),
                               (.135,.038),(.264,.036),(.284,.046)],I,16,(2,))
    tube(m,bezier((0,0,-.477),(0,-.201,-.478),(0,-.162,-.249),
                  (0,-.222,-.241),10),.024,I,X,shape=strap())
    lathe(m,center,Z,[(-.405,.021),(-.37,.039),(-.352,.034),(-.312,.028),
                      (-.256,.039),(-.239,.031),(-.221,.021),(-.043,.02),
                      (-.033,.046),(.004,.042)],B,14,(1,4,8))
    lathe(m,center,X,[(-.242,.011),(-.15,.043),(-.069,.079),(-.009,.092),(.051,.093),
                      (.094,.085),(.127,.069),(.164,.051),(.189,.032)],B,22)
    head=center+X*.155+Z*.062
    lathe(m,head,X,[(-.075,.021),(-.057,.046),(-.03,.064),(.002,.071),
                    (.024,.067),(.054,.048),(.062,.026),(.149,.003)],B,20,(6,))
    for s in (-1,1):
        rivet(m,head+X*.024+s*.06*Y+Z*.017,.013,G,s*Y)
        leaf(m,center-X*.142,center-X*.391+s*.108*Z,.032,B,lift=.031,bow=s*.037)
        for k in range(6):
            v=center+Y*s*(.047+k*.002)
            tip=v-X*(.299-.045*k)+Z*(.116+.049*k)+Y*s*(.172-.017*k)
            leaf(m,v+X*(.056-.023*k),tip,.044,C if k%3==1 else B,s*Y,.022,-.026*s)
            if s<0:
                root=v+X*(.056-.023*k)
                flank=(tip-root).cross(-Y).normalized()
                tube(m,[root.lerp(tip,t)+flank*(.026*sin(pi*t))-Y*(.005+.016*sin(pi*t))
                        for t in (j/10 for j in range(2,10))],.0038,G,n=6)
        for k in range(3):
            leaf(m,center+s*.081*Y+X*.081-Z*.018,center+s*.077*Y-X*.105+Z*(k*.035),
                 .017,G,s*Y,.009,.009*s)
    tie=center-Z*.155
    for dz in (-.03,.03):
        hoop(m,tie+Z*dz,.031,.013,'Wine',14,X,Y)
    lathe(m,tie,Z,[(-.029,.038),(.03,.038)],'Wine')
    d=1 if back else -1
    for i in range(2):
        path=[tie+X*d*(.51*t)+Y*(.034*sin(7*t+i)+.018*i)
              +Z*(.048*sin(8*t)+(.103 if not i else -.107)*t)
              for t in (j/18 for j in range(19))]
        tube(m,path,lambda t:.034*(1-.47*t),lambda k,j:'Honey' if j in (3,7) else 'Wine',
             shape=strap(1,.145,.092),roll=lambda t:.68*sin(2*pi*t))


def darn(m, back):
    # Oval linen patch, double wooden hoop and brass thumbscrew. The pierced
    # needle is drawn out of the mend into a closed eye of its own on B.
    peg(m,0,.317,.135,.02)
    p=Vector((0,-.107,-.055))
    link(m,p+Z*.336,X,.049,.044,.01,B)
    hoop(m,p,.278,.019,'Honey',44,flat=strap(1,1.32,.24))
    hoop(m,p,.3,.009,W,44,flat=strap(1,1.94,.24))
    lathe(m,p,Y,[(-.009,.273),(.004,.273)],'Linen',44)
    for x in (-.04,.04):
        block(m,p+X*x+Z*.301,(.025,.051,.058),B,.006)
    lathe(m,p+Z*.317,X,[(-.078,.022),(-.055,.022),(-.046,.009),(.062,.009),
                         (.069,.024),(.091,.024),(.097,.018)],G,12)
    # Curved darn with alternating bites, leaving the seam legible against flax.
    for i in range(12):
        t=i/11
        x=-.209+t*.363
        z=-.067+.026*sin(8*t)
        a=p+X*x+Z*z-Y*.009
        tube(m,[a-X*.009-Z*.018,a-X*.004-Z*.009-Y*.007,
                a+X*.005+Z*.009-Y*.007,a+X*.01+Z*.018],.0045,'Wine',Y,6)
    tip=p+X*.11-Z*.062-Y*.011
    eye=p-X*.097+Z*.109-Y*.035
    d=(eye-tip).normalized()
    side=Y.cross(d)
    hoop(m,eye,.016,.005,S,16,side,d*2.08)
    lathe(m,eye,-d,[(.027,.007),(.044,.009),(.187,.007),((tip-eye).length,.0015)],S,10)
    if back:
        loop=[eye+X*(.15*sin(a))+Z*(.083*sin(2*a))+Y*(.036*(cos(a)-1))
              for a in [i*tau/48 for i in range(48)]]
        loop=[v+X*.035*(sin(tau*j/48)**2) for j,v in enumerate(loop)]
        tube(m,loop,.007,'Wine',loop=True,n=7)
    else:
        tube(m,bezier(eye,eye+X*.346+Z*.153,p+X*.224-Y*.053,
                      p+X*.154-Z*.041-Y*.01,18),.006,'Wine')
    tube(m,bezier(eye+Y*.009,eye-Y*.054-X*.11,p-X*.206+Z*.13,
                  p-X*.196-Z*.058-Y*.01,15),.005,'Wine')
    for i in range(24):
        a=.78+4.78*i/23
        # Blind stitches around the selvedge lay flush with the cloth.
        tube(m,[v-Y*h for v,h in zip(arc(p,.243,a-.047,a+.047,2),
             (.008,.014,.008))],.0031,T,n=6)


def plumb(m, back):
    # A gatewright's A-frame level. Two feet never move. The lead indicates a
    # severe list on a level sill, with its plait still pulled dead straight.
    block(m,(0,-.044,-.282),(.883,.112,.079),'Oak',.012)
    top=Vector((0,-.075,.346))
    for s in (-1,1):
        foot=Vector((s*.353,-.046,-.283))
        tube(m,[top,foot],.039,'Oak',shape=strap(1,.95))
        block(m,foot,(.117,.122,.119),I,.008)
        for z in (-.02,.02):
            rivet(m,foot-Y*.062+Z*z,.013,C)
        tube(m,[top-Y*.039,foot-Y*.039],.0065,B,shape=strap())
    lathe(m,top,-Y,[(-.113,.056),(.045,.068),(.056,.063),(.067,.046),
                     (.108,.025),(.123,.036),(.132,.03)],B,14,(1,5))
    rivet(m,top-Y*.133,.021,C)
    arcbase=top-Y*.036
    tube(m,arc(arcbase,.624,pi-.518,pi+.518,28),.035,B,shape=strap(1,.38,.13))
    for i in range(-10,11):
        d=sin(i*.047)*X-cos(i*.047)*Z
        p=arcbase-Y*.014
        rod(m,p+d*.595,p+d*(.652 if not i%5 else .625),.005 if i==0 else .003,S,6)
    a=.387 if back else 0
    d=sin(a)*X-cos(a)*Z
    u=cos(a)*X+sin(a)*Z
    q=top-Y*.095
    for phase in (0,pi):
        path=[q+.377*t*d+.0048*(cos(t*17*pi+phase)*u+sin(t*17*pi+phase)*Y)
              for t in (i/66 for i in range(67))]
        tube(m,path,.0052,T,Y,6)
    lathe(m,q,d,[(.349,.017),(.357,.027),(.368,.027),(.376,.021),(.39,.023),
                  (.405,.049),(.424,.058),(.446,.058),(.46,.049),(.587,.004)],'Brass',
          16,(1,6),.06)
    for i in range(3):
        hoop(m,q+d*(.333+i*.009),.014,.005,T,12,u,Y)


def grate(m, back):
    # Shallow capped overflow. The same forging paths return to the opposite
    # sockets. Alternating depths keep the bent bars separate at the crossing.
    p=Vector((0,-.037,0))
    lathe(m,p,-Y,[(-.058,.335),(.008,.374),(.024,.375),(.043,.349),
                   (.043,.318),(.08,.302),(.087,.28),(.08,.253),
                   (.009,.248),(.006,.219)],I,44,(2,))
    hoop(m,p-Y*.086,.28,.009,'Patina',40)
    hoop(m,p-Y*.044,.337,.007,B,40)
    for j in range(10):
        a=(j+.5)*tau/10
        d=X*cos(a)+Z*sin(a)
        lathe(m,p+d*.321,-Y,[(.025,.019),(.052,.023),(.067,.021),(.071,.014)],B,6)
    for i in range(-2,3):
        x=.082*i
        h=sqrt(.265**2-x*x)
        path=[]
        for j in range(21):
            t=j/20
            v=x*cos(pi*t) if back else x
            w=.066+(.045+i*.035 if back else .035)*sin(pi*t)**2
            path.append(p+v*X-Y*w+Z*h*(1-2*t))
        tube(m,path,.014,I,shape=strap(1,1.19,.32),
             roll=(lambda t:pi*sin(pi*t)) if back else 0)
        for end in (0,-1):
            u=(path[1 if not end else -2]-path[end]).normalized()
            lathe(m,path[end],u,[(.002,.021),(.027,.023),(.036,.022),(.04,.018)],B,10,(1,))
    for s in (-1,1):
        rivet(m,p+s*.288*X-Y*.092,.025,C)
    # Mineral-stained drain lips finish the flange at six o'clock.
    for i in range(-1,2):
        d=X*sin(.19*i)-Z*cos(.19*i)
        leaf(m,p+d*.282-Y*.093,p+d*.351-Y*.051,.014,'Patina',lift=.009)


def wreath(m, back):
    # Open cypress branches leave a break at the exit. On the return, both
    # growing tips turn into the empty centre and are bound into the same knot.
    p=Vector((0,-.121,.03))
    for s in (-1,1):
        peg(m,s*.252,.051,.153,.016)
        path=arc(p,.254,s*pi,s*.27,22)
        if back:
            path+=bezier(path[-1],path[-1]-s*.196*X+Z*.044,
                         p-X*s*.154-Z*.061+Y*.048*s,p-Z*.258,22)[1:]
        tube(m,path,lambda t:.017-.01*t,B,Y,8)
        for i in range(12):
            a=pi-.184-.204*i
            d=X*(s*sin(a))+Z*cos(a)
            f=X*(-s*cos(a))+Z*sin(a)
            u=p+d*.254
            for j in (-1,1):
                tip=u+f*(.104+.018*sin(i*1.76))+(j*.059-.013)*d-Y*(.012+.008*j)
                leaf(m,u,tip,.025,'Patina' if (j+i)%4==0 else B,lift=.018,
                     bow=s*j*.012,n=5)
            if i%2==0:
                rivet(m,u-Y*.014,.013,C,n=7)
        if back:
            for i in range(22,42,3):
                leaf(m,path[i],path[i+3]-X*.045*s-Y*.023,.017,'Patina',lift=.009)
        tail=bezier(p-Z*.246,p-X*s*.118-Z*.324,p+X*s*.102-Z*.371,
                    p+X*s*.117-Z*.457,13)
        tube(m,tail,.041,'Wine',shape=strap(1,.216,.113),roll=s*.88)
    clasp=p-Z*.257
    lathe(m,clasp,-Y,[(-.038,.04),(-.02,.054),(.026,.057),(.036,.052),(.041,.04)],B,18,(2,))
    for j in range(6):
        v=sin(j*pi/3)*X+cos(j*pi/3)*Z
        leaf(m,clasp-Y*.042,clasp+v*.041-Y*.041,.009,S,bow=.006,n=4)
    rivet(m,clasp-Y*.047,.012,'Patina')


def drum(y, r, bearing, z):
    a=radians(bearing)
    return (r*sin(a),y+r*cos(a),z),-bearing


# Origin on the original stationary masonry. Local outward normal is -Y.
# Room, asset, English stem, world origin, yaw (degrees).
SITES = [
    (2, stoup, 'ScallopedStoup', (3.58,-27,14.90),180),
    (3, yoke, 'PortersStrops', (4.84,-45,9.94),180),
    (4, spoons, 'CommonLadle', (-4.50,-62,10.68),180),
    (5, divider, 'TeachingCompasses', (6,-69.10,9.9),-90),
    (7, bell, 'WatchBell', *drum(-124.5,5.50,-16.7,10.15)),
    (8, timer, 'SandMeasure', *drum(-105.5,12.50,-13,2.10)),
    (9, scales, 'PantryScales', (4.12,-46,6.25),0),
    (10, keys, 'NightWardKeys', (1.55,-67,1.46),180),
    (11, wind, 'SwallowVane', (-3.68,-68,2.08),0),
    (12, darn, 'MendingHoop', (-3.90,-28,2.06),0),
    (13, plumb, 'GatewrightLevel', (-3.95,-43,-3.68),180),
    (14, grate, 'BlindOverflow', (4.80,-14.50,-7.12),0),
    (15, wreath, 'CypressBreak', *drum(-60.5,11.0,10.5,-3.83)),
]


def placement(origin,yaw):
    return Matrix.Translation(Vector(origin)) @ Matrix.Rotation(radians(yaw),4,'Z')


def build():
    total=0
    for room, make, stem, origin, yaw in SITES:
        for state in ('A','B'):
            m=Metal()
            make(m,state=='B')
            name=f'R{room:02d}_{state}_{stem}'
            assert name.isascii() and len(name)<=55 and name not in bpy.data.objects, name
            assert 1<=len(m.mats)<=8 and set(m.mats)<={
                B,G,C,S,W,I,L,T,'Honey','Brass','Oak','Patina','Wine','Ivory','Linen'}, name
            assert all(abs(x)<.80 and -.68<y<.08 and abs(z)<.72 for x,y,z in m.v), name
            me=m.mesh(name)
            me.calc_loop_triangles()
            assert all(f.area>1e-10 and f.normal.length_squared>.99 for f in me.polygons),name
            assert all(t.area>1e-11 for t in me.loop_triangles),name
            obj=bpy.data.objects.new(name,me)
            bpy.context.scene.collection.objects.link(obj)
            obj.matrix_world=placement(origin,yaw)
            assert all(abs(x)<17 and -131<y<-13 and -11<z<18
                       for x,y,z in (obj.matrix_world@v.co for v in me.vertices)), name
            total+=len(me.loop_triangles)
    assert total < 160000,total
    print('Env70 | 13 fixed pairs | triangles',total)
