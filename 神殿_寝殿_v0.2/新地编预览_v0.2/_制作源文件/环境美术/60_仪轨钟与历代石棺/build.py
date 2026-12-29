"""R08 仪轨钟和案房 · R15 十六棺。空场景中调用 build()。单位米。
复用本项目 06 的原创实体扫掠工具，独立加载，不依赖其他组脚本。
"""
import random
import math
from math import sin, cos, pi, tau
import re

import bpy
import bmesh
from mathutils import Vector as V, Matrix

# 所有色值仅供独立查看使用。总装沿用已存在的同名材质。
PALETTE = {
    'Statuary': (.686,.629,.538), 'Marble': (.77, .735, .657), 'Ivory': (.60, .548, .431),
    'Verdant': (.027, .079, .067), 'Basalt': (.061, .065, .073),
    'Ebony': (.032, .015, .011), 'Walnut': (.126, .045, .022),
    'Gilt': (.56, .304, .076), 'BrightGold': (.86, .556, .159),
    'Bronze': (.247, .125, .042), 'Wine': (.226, .009, .021),
    'Scarlet': (.405,.018,.032), 'Indigo': (.014, .024, .055), 'Wax': (.58,.47,.274),
}
PALETTE.update(Ashlar=(.43,.386,.336), Oak=(.163,.078,.033), Copper=(.41,.158,.068),
               Iron=(.057,.054,.058), Patina=(.072,.192,.164), Silver=(.44,.456,.454),
               Brass=(.528,.317,.093), Earth=(.209,.064,.029), Linen=(.47,.376,.256),
               Ink=(.019,.016,.012), Cord=(.224,.149,.079), Parchment=(.66,.50,.303),
               Leather=(.154,.049,.022), Honey=(.325,.155,.054))
CLOCK = (0,-105.50,0)
CRYPT = (0,-60.5,-5.5)
HC = 3.22
SIDES = (-1, 1)


def mat(k):
    m = bpy.data.materials.get(k)
    if m is None:
        m = bpy.data.materials.new(k)
        m.diffuse_color = (*PALETTE[k], 1)
        if k in ('Gilt','BrightGold','Bronze','Copper','Brass','Silver','Iron'):
            m.metallic, m.roughness = .72, .31 if k == 'BrightGold' else .425
        else:
            m.roughness = .72 if k in ('Wine', 'Scarlet') else .42
    return m


def circle(n):
    return [tau*i/n for i in range(n)]


def ease(a, b, t):
    return a + (b-a)*t


def spline(nodes, n=5):
    """Uniform Catmull-Rom sampling, including both end points."""
    p = [V(v) for v in nodes]
    out = []
    for j in range(len(p)-1):
        a, b, c, d = p[max(0,j-1)], p[j], p[j+1], p[min(len(p)-1,j+2)]
        for i in range(n):
            t = i/n
            out.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-3*c+d-a))))
    return out + [p[-1]]


def xzline(x, y, z, pairs, scale=1):
    return [(x+u*scale, y, z+v*scale) for u,v in pairs]


def octrect(w, d, cut):
    x, y = w/2, d/2
    c = min(cut, x*.91, y*.91)
    return [(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c),
            (-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c)]


def rounded(w, d, r, n):
    return [(sx*(w/2-r)+r*cos(a), sy*(d/2-r)+r*sin(a))
            for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for j in range(n+1) for a in [(i+j/n)*pi/2]]


class Part:
    """One material-indexed mesh per assembly. Lofted solids are independently closed."""
    def __init__(self, name, origin=CLOCK, yaw=0):
        self.name = name
        self.origin, self.yaw = origin, yaw
        self.v, self.f, self.ids, self.labels = [], [], [], []

    def loft(self, k, rings, loop=False):
        if k not in self.labels:
            self.labels.append(k)
        start, before = len(self.v), len(self.f)
        cnt, n = len(rings), len(rings[0])
        assert cnt > 1 and n > 2
        for ring in rings:
            assert len(ring) == n
            self.v.extend(ring)
        for j in range(cnt if loop else cnt-1):
            u, v = start+j*n, start+((j+1)%cnt)*n
            self.f.extend((u+i,u+(i+1)%n,v+(i+1)%n,v+i) for i in range(n))
        if not loop:
            self.f.append(tuple(range(start+n-1, start-1, -1)))
            self.f.append(tuple(range(start+(cnt-1)*n, start+cnt*n)))
        self.ids.extend([self.labels.index(k)]*(len(self.f)-before))

    def finish_bands(self, start, sides, finishes):
        """Assign actual contact and sheltered faces on the last loft, leaving caps intact."""
        assert len(self.ids)-start-len(finishes)*sides in (0,2)
        for j,key in enumerate(finishes):
            if key is None:
                continue
            if key not in self.labels:
                self.labels.append(key)
            offset=start+j*sides
            self.ids[offset:offset+sides]=[self.labels.index(key)]*sides

    def box(self, k, x, y, z, w, d, h, b=.006, cut=None):
        """z is the underside. Corner cuts and upper/lower bevels are real geometry."""
        b = min(b, w*.22, d*.22, h*.35)
        if b == 0:
            self.loft(k, [[(x+i*w/2,y+j*d/2,Z) for i,j in
                         ((1,1),(-1,1),(-1,-1),(1,-1))] for Z in (z,z+h)])
            return
        c = cut or b*1.38
        self.loft(k, [[(x+u,y+v,z+dz) for u,v in octrect(w-2*t,d-2*t,c-.58*t)]
                      for dz,t in ((0,b),(b,0),(h-b,0),(h,b))])

    def lathe(self, k, x, y, z, profile, n=12, phase=0):
        self.loft(k, [[(x+r*cos(a+phase), y+r*sin(a+phase), z+h)
                       for a in circle(n)] for h,r in profile])

    def ball(self, k, center, radii, n=12, rows=7, axis=None):
        if isinstance(radii, (float,int)):
            radii = (radii,)*3
        rx, ry, rz = radii
        rot = V(axis).to_track_quat('Z', 'Y').to_matrix() if axis else Matrix.Identity(3)
        self.loft(k, [[V(center)+rot@V((rx*cos(a)*cos(t),ry*sin(a)*cos(t),rz*sin(t)))
                      for a in circle(n)] for t in [1.48*(2*j/rows-1) for j in range(rows+1)]])

    def path(self, k, pts, r, n=8, ref=(0,1,0), loop=False, depth=1, profile=None):
        """Parallel transport an oval, moulding or faceted section around a centre line."""
        p = [V(v) for v in pts]
        sec = profile or [(cos(a),sin(a)*depth) for a in circle(n)]
        t = V(ref)
        rings = []
        for i,c in enumerate(p):
            lo = p[i-1] if (i or loop) else c
            hi = p[(i+1)%len(p)] if (i<len(p)-1 or loop) else c
            dr = ((hi-c).normalized()+(c-lo).normalized()).normalized()
            s = t.cross(dr).normalized()
            if s.length < .9:
                s = dr.orthogonal().normalized()
            t = dr.cross(s).normalized()
            rr = r(i/(len(p)-1)) if callable(r) else r
            rings.append([c+rr*(s*u+t*v) for u,v in sec])
        self.loft(k,rings,loop)

    def hoop(self, k, x,y,z, radius,gauge, steps=40,n=7, ratio=1):
        self.path(k,[(x+radius*cos(a),y,z+ratio*radius*sin(a))
                     for a in circle(steps)],gauge,n,loop=True)

    def panel(self, k, y, thick, outline):
        self.loft(k,[[(x,b,z) for x,z in outline] for b in (y-thick/2,y+thick/2)])

    def finish(self, output, threshold=39):
        assert re.fullmatch(r'R(08|15)_[SC]_[A-Za-z0-9_]+', self.name) and len(self.name)<=55
        assert len(self.labels)<=8 and all(k in PALETTE for k in self.labels)
        me = bpy.data.meshes.new(self.name)
        for k in self.labels:
            me.materials.append(mat(k))
        me.from_pydata(self.v, [], self.f)
        me.polygons.foreach_set('material_index', self.ids)
        assert not me.validate(verbose=True), self.name
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        for f in bm.faces:
            f.smooth = True
        for edge in bm.edges:
            assert edge.is_manifold and edge.is_contiguous, self.name
            edge.smooth = edge.calc_face_angle() < math.radians(threshold)
        assert bm.calc_volume(signed=True)>0, self.name
        bm.to_mesh(me)
        bm.free()
        me.update()
        ob = bpy.data.objects.new(self.name,me)
        assert ob.name == self.name, self.name
        ob.location = self.origin
        ob.rotation_euler.z = self.yaw
        bpy.context.scene.collection.objects.link(ob)
        output.append(ob)


# A filleted rib section, flat on its bed, with a raised central roll.
RIB = [(-1,-.78),(1,-.78),(1,.24),(.72,.53),(.46,.53),
       (.36,.93),(0,1.09),(-.36,.93),(-.46,.53),(-.72,.53),(-1,.24)]
SQUARE = [(-1,-1),(1,-1),(1,1),(-1,1)]


def arch(x,y,z,r,h,n=10):
    # Pointed arch built from two tangent circular centres, springing vertically.
    a = (h*h-r*r)/(2*r)
    rad = r+a
    lim = math.atan2(h,a)
    half = [(rad*cos(lim*j/n)-a,rad*sin(lim*j/n)) for j in range(n+1)]
    return [(x-u,y,z+v) for u,v in half]+[(x+u,y,z+v) for u,v in half[-2::-1]]


def foil(p,k,x,y,z,r,b,lobes=4,n=32,ratio=1):
    p.path(k,[(x+rr*cos(a),y,z+rr*ratio*sin(a)) for a in circle(n)
              for rr in [r*(1+.205*cos(lobes*(a-pi/2)))]],b,6,loop=True)


def petal(p,k,base,tip,width,relief,up=(0,1,0),n=6):
    """Carved lancet leaf with a ridge and two folded edges."""
    a,b = V(base),V(tip)
    u = V(up).cross(b-a).normalized()
    v = (b-a).normalized().cross(u)
    rings = []
    for j in range(n+1):
        t = j/n
        scale = .055+.945*(sin(pi*t)**.86)*(1.20-.41*t)
        m = a.lerp(b,t)+v*relief*sin(t*pi)*.49
        rings.append([m+scale*(u*s*width+v*f*relief) for s,f in
                      ((-1,0),(-.48,.27),(0,1),(.48,.27),(1,0),(0,-.55))])
    p.loft(k,rings)



def spin(p, start, a, offset=(0,0,0), axis='Z'):
    m = Matrix.Rotation(a,3,axis)
    d = V(offset)
    p.v[start:] = [m@V(v)+d for v in p.v[start:]]


def axle(p,k,x,y,z,pr,n=20):
    p.loft(k,[[(x+r*cos(a),y+d,z+r*sin(a)) for a in circle(n)] for d,r in pr])


def rim(p,k,x,y,z,pr,n=80,flat=False):
    # Cross-section in (radius, axial distance)
    p.loft(k,[[(x+r*cos(t),y+r*sin(t),z+d) if flat else (x+r*cos(t),y+d,z+r*sin(t))
               for t in circle(n)] for r,d in pr],True)


def bead(p,k,x,y,z,r,w,n=32,flat=True):
    rim(p,k,x,y,z,[(r+w*cos(a),w*sin(a)) for a in circle(6)],n,flat)


def bolt(p,k,x,y,z,r,s=1,n=8):
    axle(p,k,x,y,z,[(-s*.08*r,r),(s*.36*r,r),(s*.55*r,.78*r)],n)


def rib(p,k,points,w,d=None,ref=(0,1,0)):
    p.path(k,points,w,ref=ref,profile=octrect(2,2*(d or w)/w,.26))


def tine(p,k,x,z,a,y,r0,r1,width,depth,taper=1):
    # Bevelled radial arms in the vertical plane.
    start=len(p.v)
    p.loft(k,[[(r,y+v,u) for u,v in octrect(w,depth,min(width,depth)*.21)]
              for r,w in [(r0,width),(r1,width*taper)]])
    spin(p,start,-a,(x,0,z),'Y')


def wheel(p,x,y,z,count,mod,phase=0,spokes=6):
    r=count*mod*.5
    root=r-1.24*mod
    w=.84*mod
    band_first=len(p.ids)
    rim(p,'Bronze',x,y,z,[(r-2.4*mod,-w),(root,-w),(root,w),(r-2.4*mod,w)],count*2)
    # Oxide survives on the inside of the cast rim, away from tooth contact.
    p.finish_bands(band_first,count*2,(None,None,None,'Patina'))
    # Conjugate pitch, slight clearance at the tooth root.
    for i in range(count):
        ar=phase+tau*i/count
        # The smaller pinion is iron. Its two polished flanks oppose those
        # on the large bronze wheel. The root, top land and cheeks stay dull.
        band_first=len(p.ids)
        p.loft('Iron' if count==14 else 'Bronze',[[ (x+rr*cos(ar+q*tau/count),y+h,z+rr*sin(ar+q*tau/count))
                  for rr,q in [(root-.12*mod,-.335),(r,-.235),(r+.88*mod,-.123),
                               (r+.88*mod,.123),(r,.235),(root-.12*mod,.335)]] for h in (-w*.95,w*.95)])
        contact='Silver' if count==14 else 'Brass'
        p.finish_bands(band_first,1,(None,contact,None,contact,None,None))
    for a in circle(spokes):
        tine(p,'Iron' if count==14 else 'Bronze',x,z,a+phase,y,.12*r,r-2.2*mod,.17*r,w*1.28,.56)
    axle(p,'Brass',x,y,z,[(-1.6*w,.19*r),(-1.3*w,.25*r),(1.3*w,.25*r),(1.6*w,.19*r)],20)


def socle(out):
    p=Part('R08_S_ClockStairs')
    for j,(r,z,h) in enumerate(((2.28,0,.19),(2,.19,.17),(1.6,.36,.16))):
        # Segmented nosing around a continuous core. Seats of candles are at 0.36.
        p.lathe('Basalt',0,0,z,[(0,r-.055),(.018,r-.014),(h-.045,r-.018),
                               (h-.012,r-.023),(h-.003,r-.062)],96)
        for k in range(24):
            a=(k-.5)*tau/24+.001
            pr=[(r-.024,h-.049),(r-.006,h-.049),(r,h-.033),(r,h-.013),(r-.014,h),
                ((.80 if j==2 else r-.46),h),((.80 if j==2 else r-.46),h-.014)]
            p.loft('Ashlar' if (k+j)%6 else 'Ivory',
                   [[(b*cos(t),b*sin(t),z+d) for b,d in pr]
                    for t in (a+u*(tau/24-.002)/5 for u in range(6))])
        bead(p,'Bronze',0,0,z+.041,r-.016,.009,120)
        rim(p,'Gilt',0,0,z+h,[(r-.098,-.01),(r-.083,-.01),(r-.083,.0018),(r-.098,.0018)],120,True)
    for t in circle(12):
        x,y=1.82*cos(t),1.82*sin(t)
        rim(p,'Bronze',x,y,.36,[(.068,-.006),(.112,-.006),(.11,.009),(.096,.015),(.073,.003)],28,True)
    p.lathe('Ashlar',0,0,.51,[(0,.804),(.01,.795)],48)
    p.finish(out)

    p=Part('R08_S_TrunnionBed')
    for k,w,d,z,h,b,c in (
        ('Basalt',1.98,1.04,.52,.09,.018,.145),('Ashlar',1.88,.955,.609,.055,.012,.133),
        ('Bronze',1.78,.894,.66,.025,.006,.115),('Verdant',1.63,.805,.68,.476,.015,.084),
        ('Bronze',1.68,.82,1.14,.04,.01,.089),('Ashlar',1.78,.90,1.179,.058,.013,.114),
        ('Basalt',1.85,.98,1.235,.075,.016,.112)):
        p.box(k,0,0,z,w,d,h,b,c)
    for s in SIDES:
        for x in (-.695,.695):
            p.lathe('Bronze',x,.36*s,.663,[(0,.096),(.05,.096),(.07,.074),(.084,.081),
                   (.105,.064),(.404,.059),(.439,.073),(.45,.094),(.52,.094)],12)
            for a in (-.7,0,.7):
                p.path('Gilt',[(x+.061*sin(a),s*(.36+.061*cos(a)),z) for z in (.78,1.081)],.005,6)
        p.box('Bronze',0,s*.405,.737,1.15,.032,.359,.011,.03)
        p.box('Basalt',0,s*.425,.761,1.099,.022,.311,.005)
        for j in SIDES:
            p.path('Bronze',[(j*.065,s*.44,.813),(j*.42,s*.44,.813),
                             (j*.502,s*.44,.884),(j*.502,s*.44,1.026)],.012,7)
            for f in range(3):
                petal(p,'Gilt',(j*(.18+f*.092),s*.44,.825),
                      (j*(.293+f*.073),s*.443,1.017-f*.019),.029,.013,(0,s,0))
        foil(p,'Gilt',0,s*.447,.917,.098,.012,4)
        bolt(p,'Bronze',0,s*.435,.917,.069,s,20)
        bolt(p,'Gilt',0,s*.47,.917,.039,s)
    p.lathe('Bronze',0,0,1.31,[(0,.366),(.022,.39),(.064,.379),(.091,.325),
                  (.11,.316),(.173,.235),(.236,.225),(.277,.234)],32)
    p.box('Iron',0,0,1.483,.58,.295,.10,.018)
    for j in SIDES:
        # Main shoes bear on the upper platform, clear of the two end candles.
        x=j*1.301
        p.box('Basalt',x,0,.52,.457,.656,.103,.016,.062)
        p.box('Bronze',x,0,.615,.408,.61,.076,.012,.055)
        for s in SIDES:
            for dx in (-.12,.12):
                p.lathe('Iron',x+dx,.232*s,.689,[(0,.029),(.025,.029),(.031,.023)],6)
        rib(p,'Iron',[(x,0,.664),(1.307*j,0,1.01),(1.48*j,0,1.38),
             (1.704*j,0,1.854),(1.796*j,0,2.265),(1.796*j,0,3.312)],.087,.138)
        for s in SIDES:
            pts=[(j*u,.147*s,z) for u,z in [(1.30,.669),(1.31,1.003),
                 (1.47,1.38),(1.705,1.86),(1.798,2.26),(1.798,3.28)]]
            # Recesses of the long cheek oxidise while its exposed arrises
            # keep their bronze. The existing raised fillet catches the light.
            band_first=len(p.ids)
            rib(p,'Bronze',pts,.081,.023)
            p.finish_bands(band_first,1,('Patina',None,None,None)*2*(len(pts)-1))
            p.path('Gilt',[(u,y+.024*s,z) for u,y,z in pts],.011,7)
            rib(p,'Bronze',spline([(j*.684,s*.273,1.26),(j*.786,s*.229,1.52),
                (j*1.082,s*.116,1.713),(j*1.283,0,1.91)],5),.058,.048)
            for u,z in ((1.306,.78),(1.455,1.35),(1.717,1.92),(1.798,2.32),(1.798,2.715)):
                bolt(p,'Iron',u*j,s*.165,z,.038,s)
                bolt(p,'Bronze',u*j,s*.183,z,.021,s,6)
        rib(p,'Iron',[(j*.883,0,.784),(j*1.245,0,.866),(j*1.387,0,1.18)],.069,.10)
        rib(p,'Bronze',[(j*1.764,0,2.217),(j*1.298,0,1.92),(j*.991,0,1.891)],.058,.083)
        for u,z in ((1.29,1.946),(1.792,3.22)):
            axle(p,'Iron',u*j,0,z,[(-.197,.12),(-.173,.153),(.173,.153),(.197,.12)],24)
            for s in SIDES:
                axle(p,'Bronze',u*j,.19*s,z,[(0,.121),(.034*s,.122),(.043*s,.106),(.048*s,.084)],24)
                bolt(p,'Gilt',u*j,.237*s,z,.063,s,8)
                bolt(p,'Iron',u*j,.265*s,z,.028,s,6)
        p.box('Bronze',j*1.672,0,3.159,.265,.242,.122,.014)
        for s in SIDES:
            rib(p,'Iron',[(1.29*j,s*.127,1.946),(1.194*j,s*.125,2.046)],.072,.032)
            bolt(p,'Bronze',j*1.173,s*.148,2.067,.039,s,8)
    p.finish(out)


def gearing(out):
    p=Part('R08_C_WindingTrain')
    q=Part('R08_C_SuspendedWeights')
    for j in SIDES:
        x=1.792*j
        # Independent winding drums at the two trunnions, 28:14 spur pair.
        for z in (HC,HC-.378):
            axle(p,'Iron',x,0,z,[(-.431,.029),(.431,.029)],16)
            for s in SIDES:
                bolt(p,'Brass',x,s*.421,z,.047,s,6)
                bolt(p,'Iron',x,s*.443,z,.019,s,8)
        wheel(p,x,-.304,HC,28,.018,0,7)
        wheel(p,x,-.304,HC-.378,14,.018,0,5)
        for s in SIDES:
            rib(p,'Iron',[(x,.39*s,HC+.294),(x,.39*s,HC-.549)],.043,.017)
            for z in (HC,HC-.378):
                axle(p,'Bronze',x,.39*s,z,[(-.03,.061),(-.023,.074),(.025,.074),(.03,.061)],16)
            for dz,h in ((.287,.095),(-.542,-.482)):
                p.path('Iron',[(x,.165*s,HC+h),(x,.206*s,HC+dz),
                              (x,.39*s,HC+dz)],.022,8)
        band_first=len(p.ids)
        axle(p,'Bronze',x,0,HC,[(.25,.135),(.26,.172),(.276,.18),(.285,.157),
             (.291,.152),(.329,.152),(.335,.157),(.344,.18),(.36,.172),(.366,.135)],40)
        p.finish_bands(band_first,40,('Patina',None,None,None,'Brass',None,None,None,'Patina'))
        axle(p,'Brass',x,0,HC-.378,[(.216,.087),(.231,.099),(.248,.096),
              (.259,.076),(.344,.076),(.352,.097),(.368,.097)],28)
        for i in range(4):
            bead(p,'Cord',x,.264+.021*i,HC-.378,.083,.0103,28,False)
        # Rope to the smaller barrel. Both legs are tangent to the pulley tread.
        w=x+.162*j
        h=1.382 if j==1 else 1.828
        q.path('Cord',[(w,.31,h+.56)]+[(x+j*.162*cos(a),.31,HC+.162*sin(a))
               for a in (i*pi/22 for i in range(23))]+[(x-j*.084,.31,HC-.355)],.0106,9)
        q.lathe('Bronze',w,.31,h,[(0,.037),(.026,.075),(.044,.072),(.064,.104),(.084,.118),
                   (.391,.118),(.409,.126),(.431,.123),(.447,.096),(.474,.056),(.492,.039)],24)
        q.lathe('Patina',w,.31,h+.085,[(0,.116),(.026,.124),(.286,.124),(.306,.116)],24)
        for z in (.078,.109,.364,.399):
            bead(q,'Brass',w,.31,h+z,.122,.0085,24)
        for a in circle(10):
            petal(q,'Bronze',(w+.122*cos(a),.31+.122*sin(a),h+.1),
                (w+.122*cos(a),.31+.122*sin(a),h+.377),.021,.008,(cos(a),sin(a),0),5)
        q.hoop('Brass',w,.31,h+.515,.041,.0125,20,7,1.2)
        q.lathe('Iron',w,.31,h+.554,[(0,.02),(.033,.02),(.044,.014)],10)
        for b in range(3):
            bead(q,'Brass',w,.31,h+.572+.011*b,.019,.004,16)
    p.finish(out)
    q.finish(out)


def dial(out):
    p=Part('R08_C_ChapterRing')
    band_first=len(p.ids)
    rim(p,'Bronze',0,0,HC,[(1.518,-.105),(1.536,-.132),(1.657,-.132),(1.68,-.111),
          (1.68,.111),(1.657,.132),(1.536,.132),(1.518,.105)],120)
    p.finish_bands(band_first,120,('Patina',None,'Brass',None,'Brass',None,'Patina','Patina'))
    for s in SIDES:
        rim(p,'Verdant',0,0,HC,[(1.529,.127*s),(1.655,.127*s),(1.649,.141*s),(1.536,.141*s)],120)
        for r in (1.539,1.649):
            bead(p,'Gilt',0,.14*s,HC,r,.012,120,False)
    for r,y in ((1.304,.085),(.492,.078)):
        band_first=len(p.ids)
        rim(p,'Bronze',0,0,HC,[(r-.036,-y),(r+.036,-y),(r+.036,y),(r-.036,y)],96)
        p.finish_bands(band_first,96,('Patina',None,'Patina',None))
        for s in SIDES:
            bead(p,'Brass',0,s*y,HC,r,.015,96,False)
    for i,t in enumerate(circle(60)):
        big=i%5==0
        tine(p,'Brass' if big else 'Bronze',0,HC,t,0,1.314 if big else 1.434,1.552,
             .074 if big else .026,.184 if big else .088,1.18)
        for s in SIDES:
            if big:
                tine(p,'Gilt',0,HC,t,s*.096,1.361,1.543,.017,.014,1.55)
                bolt(p,'Brass',1.595*cos(t),s*.14,HC+1.595*sin(t),.042,s,12)
                bolt(p,'Iron',1.595*cos(t),s*.16,HC+1.595*sin(t),.019,s,6)
            else:
                tine(p,'Gilt',0,HC,t,s*.143,1.567,1.623,.011,.008,1.07)
    p.finish(out)

    p=Part('R08_C_TwistedEscapement')
    # A solid half-twisted strap. The last station is sewn to the first rotated by 180 degrees.
    def strip(t,u,v):
        r=.9+u*cos(.5*t)-v*sin(.5*t)
        return (r*cos(t),u*sin(.5*t)+v*cos(.5*t),HC+r*sin(t))
    sec=octrect(.203,.043,.008)
    p.loft('Copper',[[strip(t,u,v) for u,v in sec] for t in circle(144)],True)
    for i in range(-8,0):
        a,b,c,d=p.f[i]
        p.f[i]=(a,b,(c+4)%8,(d+4)%8)
    p.path('Gilt',[strip(t*2,.1,0) for t in circle(288)],.009,7,loop=True)
    p.path('Bronze',[strip(t*2,.044,.021) for t in circle(288)],.0055,6,loop=True)
    for i,t in enumerate(circle(12)):
        tine(p,'Bronze',0,HC,t,0,.497,.90,.077,.066,.58)
        tine(p,'Bronze',0,HC,t,0,.90,1.286,.045,.066,1.56)
        for s in SIDES:
            petal(p,'Brass',(.52*cos(t),s*.033,HC+.52*sin(t)),(.788*cos(t),s*.033,HC+.788*sin(t)),
                  .03,.014,(0,s,0))
            if i%2==0:
                seq=[(r*cos(t+u*s),0,HC+r*sin(t+u*s)) for r,u in
                       ((.995,0),(1.082,.024),(1.164,.098),(1.227,.183),(1.279,.238))]
                p.path('Bronze',spline(seq,4),.016,7)
        axle(p,'Bronze',.9*cos(t),0,HC+.9*sin(t),[(-.037,.039),(.037,.039)],10)
    for t in circle(6):
        tine(p,'Iron',0,HC,t,0,.079,.482,.069,.052,.54)
    axle(p,'Bronze',0,0,HC,[(-.164,.104),(-.135,.128),(.135,.128),(.164,.104)],32)
    for s in SIDES:
        bead(p,'Brass',0,s*.113,HC,.178,.012,48,False)
        for t in circle(6):
            tine(p,'Bronze',0,HC,t,.102*s,.101,.19,.028,.028)
    p.finish(out)

    p=Part('R08_C_TwinHands')
    a=math.radians(28)
    for s in SIDES:
        start=len(p.v)
        # Pierced spear and counterpoise, on the original positive-X bearing.
        tine(p,'Gilt',0,0,0,s*.195,-.295,1.085,.112,.043,.49)
        for j in SIDES:
            rib(p,'BrightGold',[(u,s*.195,j*v) for u,v in
                ((1.012,0),(1.136,.099),(1.246,.08),(1.455,0))],.016,.018)
        petal(p,'Gilt',(1.053,s*.195,0),(1.455,s*.195,0),.036,.02,(0,s,0))
        tine(p,'Bronze',0,0,0,s*.216,.16,1.015,.016,.009,.53)
        p.hoop('Gilt',-.269,.195*s,0,.094,.02,28,8)
        band_first=len(p.ids)
        axle(p,'Bronze',0,0,0,[(.14*s,.071),(.167*s,.139),(.218*s,.139),(.238*s,.12)],32)
        p.finish_bands(band_first,32,('Iron',None,'Gilt'))
        bead(p,'Gilt',0,.239*s,0,.094,.013,32,False)
        bolt(p,'Gilt',0,.23*s,0,.07,s,12)
        bolt(p,'Iron',0,.268*s,0,.034,s,6)
        spin(p,start,-a,(0,0,HC),'Y')
    # Removable brass index, pinned into the lower right bezel at the original pickup.
    t=math.atan2(-1.02,1)
    start=len(p.v)
    rib(p,'Bronze',[(1.29,0,0),(1.55,0,0)],.055,.105)
    axle(p,'Copper',1.428,0,0,[(-.18,.068),(-.17,.082),(.17,.082),(.18,.068)],20)
    for s in SIDES:
        bolt(p,'BrightGold',1.428,.18*s,0,.049,s,6)
        petal(p,'Copper',(1.415,.17*s,0),(1.097,.17*s,0),.043,.017,(0,s,0))
    spin(p,start,-t,(0,0,HC),'Y')
    p.finish(out)


def clockwork(out):
    socle(out)
    gearing(out)
    dial(out)


TABLE=(11.65,-105.5,0)
# The CC advances under a lintel after its step-up sweep. The 1.02 m body,
# .34 m step, .03 m contact offset and the local paving all need headroom.
DESK_SOFFIT=1.495
DESK_SHELF=DESK_SOFFIT+.104
CRYPT_PIER=.85


def slip(p,width,length,seed,rows,grid=False,fold=False):
    """A pinned, slightly bowed notice. Local normal -Y, top at z=0."""
    rng=random.Random(seed)
    def pos(u,t,extra=0):
        sag=.008*t+.007*sin(pi*t)+.006*sin(3*pi*t)*t*t
        if fold:
            sag+=.067*t**8*(u+.66)
        return (u*width,-sag-extra,-t*length+.004*sin(8*u+seed)*t**8)
    p.loft('Parchment' if seed%3 else 'Linen',[
        [pos(u,t,eps) for eps,us in ((.001,range(7)),(-.001,range(6,-1,-1))) for l in us for u in [l/6-.5]]
        for t in (i/12 for i in range(13))])
    # Partition the thin folded end faces into ruled quads for FBX triangulation.
    ends=p.f[-2:]
    del p.f[-2:]
    key=p.ids.pop()
    p.ids.pop()
    for end in ends:
        for i in range(6):
            p.f.append((end[i],end[i+1],end[12-i],end[13-i]))
            p.ids.append(key)
    for i in range(rows):
        t=.18+.71*(i/(rows-1))
        left=-.38
        if i==0:
            left=-.24
        while left<.24:
            end=min(.37,left+rng.uniform(.13,.36))
            if i==0:end=.24
            p.path('Wine' if i==0 or (i==rows-1 and grid) else 'Ink',
                [pos(left,t,.0012),pos(end,t,.0012)],.004 if i==0 else rng.uniform(.001,.0024),
                profile=SQUARE,depth=.35)
            if i==0 or (not grid and rng.random()<.21):break
            left=end+rng.uniform(.02,.058)
    if grid:
        for u in (-.38,-.13,.19,.38):
            p.path('Wine',[pos(u,.26+i*.052,.0013) for i in range(13)],.0015,profile=SQUARE)
        for j in range(6):
            u=rng.choice((-.28,.03,.26))
            x,y,z=pos(u,.295+.076*j,.002)
            p.box('Ink',x,y,z,.017,.002,.007,0)
    for u in (-.331,.331):
        x,y,z=pos(u,.055)
        bolt(p,'Brass',x,y,z,.010,-1,8)
    if seed%2:
        x,y,z=pos(.244,.848,.002)
        bolt(p,'Wine',x,y,z,.024,-1,14)
        bolt(p,'Gilt',x,y-.012,z,.011,-1,7)


def registrar(out):
    p=Part('R08_C_RegistrarsDesk',TABLE,-pi/2)
    p.box('Ebony',.48,0,.702,2.39,.923,.041,.012,.043)
    p.box('Walnut',.48,0,.738,2.44,.95,.045,.01,.025)
    for i in range(5):
        p.box('Oak',.48,(i-2)*.184,.780,2.395,.1828,.02,.003)
    for s in SIDES:
        p.box('Bronze',.48,s*.47,.751,2.38,.013,.012,.002)
        # The north bay is open underneath at the marked hiding place.
        for j in SIDES:
            x,y=1.541*s,.343*j
            p.box('Walnut',x,y,.508,.158,.153,.211,.009,.023)
            p.box('Ebony',x,y,.04,.162,.163,.096,.012,.018)
            p.lathe('Walnut',x,y,0,[(0,.086),(.033,.099),(.06,.078),(.134,.072),(.153,.089),
                   (.172,.079),(.195,.055),(.288,.052),(.335,.061),(.351,.079),(.37,.076),
                   (.394,.087),(.418,.094),(.451,.089),(.487,.065),(.501,.081),(.53,.083)],20)
            for z,r in ((.032,.097),(.133,.086),(.343,.078),(.474,.077)):
                bead(p,'Bronze',x,y,z,r,.006,20)
            for a in circle(8):
                petal(p,'Honey',(x+.055*cos(a),y+.055*sin(a),.186),
                      (x+.06*cos(a),y+.06*sin(a),.337),.012,.006,(cos(a),sin(a),0),4)
        p.box('Walnut',1.541*s,0,.074,.091,.694,.059,.008)
        p.box('Walnut',1.541*s,0,.539,.119,.716,.142,.01)
        for q in (-.24,-.14,-.04,.06,.16,.26):
            p.box('Bronze',1.601*s,q,.579,.018,.021,.074,.004)
    p.box('Ebony',0,.337,.55,2.93,.072,.174,.008)
    # North bay: high document shelf over the recess. The writing board stays at .80.
    for x in (-1.545,-.675):
        for s in SIDES:
            p.box('Walnut',x,.343*s,.68,.112,.118,DESK_SOFFIT-.66,.009,.014)
            p.box('Bronze',x,.343*s,DESK_SOFFIT-.072,.137,.145,.068,.008,.016)
        p.box('Walnut',x,0,.701,.086,.849,DESK_SOFFIT-.70,.009,.01)
        p.box('Bronze',x,-.426,.724,.058,.012,DESK_SOFFIT-.754,.004)
        p.box('Ebony',x,-.434,.768,.042,.01,DESK_SOFFIT-.84,.003)
        for h in (.792,DESK_SOFFIT-.107):
            bolt(p,'Bronze',x,-.437,h,.013,-1,8)
        for j in SIDES:
            petal(p,'Honey',(x,-.439,1.096),(x,-.439,1.096+j*.258),
                  .017,.006,(0,-1,0),7)
        # Housed end grain visible inside the recess.
        for h in (.728,1.365):
            p.box('Walnut',x,-.012,h,.116,.716,.033,.005)
    for n in range(5):
        p.box('Oak' if n%2 else 'Walnut',-1.105+(n-2)*.163,.388,.624,
              .161,.041,.687,.004)
    p.box('Ebony',-1.105,.354,1.246,.86,.057,.065,.007)
    # Small return between the left bulletin-board stile and the outer pier.
    p.box('Walnut',-1.39,.387,1.29,.21,.041,DESK_SOFFIT-1.28,.006)
    p.box('Bronze',-1.39,.362,1.315,.132,.014,.115,.005,.023)
    p.box('Ebony',-1.39,.352,1.328,.108,.012,.089,.004,.016)
    for s in SIDES:
        bolt(p,'Bronze',-1.39+s*.033,.347,1.373,.012,-1,6)
    for s in SIDES:
        p.box('Bronze',-1.105+s*.319,.322,1.251,.118,.009,.047,.003)
        for j in SIDES:
            bolt(p,'Bronze',-1.105+s*.319+j*.035,.317,1.276,.009,-1,6)
    for s in SIDES:
        p.box('Walnut',-.64,.346*s,.011,.096,.093,.698,.009)
        for z in (.043,.487):
            p.box('Bronze',-.64,.346*s,z,.123,.119,.049,.006)
    p.box('Walnut',-1.161,-.101,DESK_SOFFIT,1.071,.738,.073,.011,.024)
    p.box('Oak',-1.161,-.101,DESK_SOFFIT+.07,1.042,.710,.034,.006)
    p.box('Bronze',-1.161,-.468,DESK_SOFFIT+.027,1.035,.014,.017,.004)
    p.box('Walnut',-1.161,-.427,DESK_SHELF,1.028,.033,.029,.006)
    for x in (-1.545,-.675):
        p.box('Walnut',x,.257,DESK_SOFFIT-.043,.089,.199,.066,.008)
        p.box('Bronze',x,.273,DESK_SOFFIT-.033,.093,.057,.049,.006)
        for h in (.683,1.206):
            bolt(p,'Bronze',x,-.405,h,.021,-1,8)
    for x in (-.583,.291,1.003,1.443):
        p.box('Walnut',x,-.026,.545,.032,.797,.167,.003)
        p.box('Bronze',x,-.026,.533,.088,.798,.017,.003)
    for i,(x,w) in enumerate(((-.146,.844),(.647,.687),(1.223,.409)),1):
        f=-.444-(.217 if i==2 else 0)
        for j in SIDES:
            p.box('Walnut',x+j*(w/2-.036),f+.324,.555,.037,.61,.127,.006)
        p.box('Oak',x,f+.317,.549,w-.068,.595,.024,.004)
        p.box('Walnut',x,f,.538,w,.051,.167,.008,.025)
        p.box('Ebony',x,f-.029,.559,w-.071,.021,.124,.006,.025)
        p.box('Oak',x,f-.04,.571,w-.097,.016,.103,.004,.02)
        for j in SIDES:
            bolt(p,'Bronze',x+j*(w/2-.094),f-.048,.622,.02,-1,8)
        axle(p,'Bronze',x,f,.632,[(-.05,.054),(-.062,.046),(-.074,.023),(-.092,.026)],16)
        band_first=len(p.ids)
        p.hoop('Bronze',x,f-.084,.595,.044,.007,22,7,.83)
        # A finger lifts the inside of the lower arc. Wear runs farther
        # along the inner radius than it does on the outside of the bail.
        p.finish_bands(band_first,1,[
            'Brass' if abs(i-16)<span else None
            for i in range(22) for span in (2,3,4,5,4,3,2)])
        bolt(p,'Brass',x,f-.085,.632,.022,-1,8)
    p.finish(out)

    p=Part('R08_C_RotaFrame',TABLE,-pi/2)
    for s in SIDES:
        x=s*1.242
        foot=.80 if s==1 else .668
        p.box('Walnut',x,.396,foot,.096,.118,2.835-foot,.012)
        p.box('Bronze',x,.396,foot,.147,.154,.05,.008)
        p.box('Bronze',x,.396,1.265,.145,.152,.168,.007)
        p.lathe('Bronze',x,.396,2.784,[(0,.071),(.045,.071),(.064,.042),(.101,.051),
               (.122,.044),(.149,.018)],12)
        p.ball('Gilt',(x,.396,2.931),.024,10,5)
        if s==-1:
            p.box('Walnut',x,.391,.647,.121,.104,.108,.009)
            p.box('Bronze',x,.336,.667,.107,.012,.061,.004)
        if s==1:rib(p,'Walnut',[(x,.01,.802),(x,.082,.846),(x,.387,1.286)],.039,.037,(1,0,0))
        for z in (foot+.046,1.344,2.702):
            bolt(p,'Gilt',x,.329,z,.024,-1)
    p.box('Ebony',0,.427,1.331,2.44,.063,1.389,.008)
    for i in range(13):
        p.box('Walnut' if i%3 else 'Oak',(i-6)*.183,.39,1.34,.181,.037,1.38,.004)
    for z in (1.299,2.686):
        p.box('Walnut',0,.392,z,2.603,.141,.114,.012)
        p.box('Bronze',0,.32,z+.038,2.531,.015,.028,.004)
        p.box('Gilt',0,.315,z+.046,2.519,.013,.007,.002)
    p.box('Bronze',0,.358,2.031,2.42,.04,.038,.005)
    for i in range(7):
        p.box('Ebony',(i-3)*.393,.359,1.401,.023,.031,1.284,.003)
    # A small iron lunette braces the notice frame. Motif repeats the chapter ring.
    for s in SIDES:
        rib(p,'Bronze',spline([(s*1.08,.397,2.765),(s*.716,.397,2.801),
              (s*.422,.397,2.935),(s*.17,.397,2.996)],6),.017,.019)
        for j in range(3):
            petal(p,'Bronze',(s*(.23+.15*j),.39,2.788),(s*(.39+.15*j),.385,2.93-.056*j),
                  .027,.014,(0,-1,0))
    p.hoop('Bronze',0,.399,2.868,.203,.022,36,8)
    for t in circle(12):
        tine(p,'Gilt',0,2.868,t,.394,.035,.19,.018,.02,.62)
    bolt(p,'Bronze',0,.413,2.868,.054,-1,12)
    p.finish(out)

    p=Part('R08_C_RotatingDuties',TABLE,-pi/2)
    for i in range(6):
        for j in range(2):
            if (i,j) in ((1,0),(3,1),(5,0)):continue
            a=len(p.v)
            slip(p,.293 if j else .325,.354 if i==j==0 else .432+(i%3)*.047,
                 2*i+j+1,8+i%4,j==1,i in (0,4))
            spin(p,a,(-1)**i*(.025+.011*j),((i-2.5)*.393,.37,2.602 if j else 1.972),'Y')
    p.finish(out)



def records(out):
    p=Part('R08_C_InterruptedRegister',TABLE,-pi/2)
    # Leather-bound registers with individual boards, spine bands and page edges.
    for j in range(4):
        v=len(p.v)
        w=.331-.018*j
        d=.414-.009*j
        p.box('Parchment',.004,0,.008,w-.022,d-.019,.052,.005)
        for h in (.018,.042):
            p.box('Linen',.007,0,h,w-.026,d-.016,.002,0)
        for h in (0,.057):
            p.box('Leather' if j%2 else 'Wine',0,0,h,w,d,.011,.004)
            p.box('Gilt',0,-d/2,h+.004,w-.037,.004,.002,0)
        p.path('Leather' if j%2 else 'Wine',[(-w/2,y,.034) for y in (-d*.5,d*.5)],.033,14,
               (1,0,0),depth=.53)
        for z in (-.156,-.109,.112,.16):
            p.path('Gilt',[(-w/2,y,.034) for y in (z,z+.012)],.035,14,(1,0,0),depth=.56)
        spin(p,v,(.022,-.05,.081,-.106)[j],(1.36,-.136,.80+j*.068))
    for i,(x,y,ang) in enumerate(((-.96,.021,.18),(-.914,-.041,.08),(-.945,-.026,-.034),
                                (-.35,-.105,-.354),(.098,.041,.114),(.70,-.05,-.072))):
        st=len(p.v)
        slip(p,.285,.341,i+5,12,i in (2,5))
        # Parchment lies on its reverse, the heading towards the wall.
        for v in range(st,len(p.v)):
            u,f,z=p.v[v]
            p.v[v]=(u,z+.165,-f*.26)
        spin(p,st,ang,(x,y,DESK_SHELF+.0002+i*.00062 if i<3 else .8002))
    # Rolled reserve notices and their tie bands rest against the raised lip.
    for i in range(3):
        x=-1.528+i*.109
        z=DESK_SHELF+.045
        p.path('Parchment' if i!=1 else 'Linen',[(x,y,z) for y in (-.399,.102-i*.028)],.045,20,(1,0,0))
        for v in (-.31,-.059):
            p.path('Wine',[(x,v,z),(x,v+.022,z)],.048,20,(1,0,0))
        # End grain spiral of the paper, visible above the retaining strip.
        p.path('Leather',[(x+r*cos(t),-.3998,z+r*sin(t)) for a in range(37)
                   for t,r in [(a*pi/8,.007+.00099*a)]],.00165,5)
    a=len(p.v)
    p.box('Leather',.377,-.319,.573,.5,.43,.045,.006)
    for i in range(6):
        p.box('Parchment' if i%2 else 'Linen',.384-i*.002,-.324-i*.009,.618+.003*i,
              .463-i*.009,.45,.003,.0008)
    for j in range(8):
        p.box('Ink',.383,-.59+.012*j,.636,.33-.05*(j%3),.0025,.001,0)
    p.box('Wine',.525,-.367,.635,.029,.448,.003,.001)
    p.lathe('Wine',.525,-.553,.637,[(0,.039),(.006,.042),(.009,.035)],18)
    bead(p,'Gilt',.525,-.553,.647,.024,.0025,20)
    spin(p,a,0,(.295,0,0))
    # A ribbon protrudes through the lifted lining, tying the loose schedule to its leaf.
    p.path('Wine',[(.717,y,z) for y,z in ((-.27,.637),(-.48,.64),(-.597,.657),
           (-.629,.683),(-.642,.714),(-.687,.714),(-.702,.68),(-.715,.626))],
           .014,ref=(1,0,0),profile=[(-.135,-1),(.135,-1),(.135,1),(-.135,1)])
    p.path('Wine',[(.717,-.225,.8007),(.717,-.159,.8007)],.014,
           ref=(1,0,0),profile=[(-.048,-1),(.048,-1),(.048,1),(-.048,1)])
    p.finish(out)

    p=Part('R08_C_PenAndSeal',TABLE,-pi/2)
    x,y=.329,.189
    p.box('Walnut',x,y,.8,.357,.181,.032,.006,.032)
    p.box('Bronze',x,y,.829,.329,.16,.008,.002,.028)
    p.lathe('Verdant',x+.064,y,.837,[(0,.062),(.014,.068),(.087,.064),(.108,.034),
            (.124,.032),(.127,.038),(.139,.035),(.139,.024),(.112,.024)],16)
    for z in (.855,.927,.967):
        bead(p,'Bronze',x+.064,y,z,.065 if z<.94 else .036,.004,18)
    p.lathe('Ink',x+.064,y,.956,[(0,.024),(.009,.024)],16)
    band_first=len(p.ids)
    p.lathe('Brass',x-.085,y,.837,[(0,.039),(.009,.039),(.019,.029),(.04,.017)],12)
    p.finish_bands(band_first,12,(None,None,'Bronze'))
    p.lathe('Walnut',x-.085,y,.87,[(0,.018),(.028,.017),(.073,.031),(.085,.029),(.091,.023)],16)
    p.path('Linen',spline([(x+.064,y,.961),(x+.109,y+.022,1.102),(x+.245,y+.071,1.341)],8),
           lambda t:.0045*(1-.74*t),7)
    for s in SIDES:
        for j in range(11):
            t=j/11
            a=(x+.11+.107*t,y+.022+.041*t,1.106+.196*t)
            b=(a[0]+.035+s*.027*sin(pi*t+.26),a[1]+.011,a[2]+.051-s*.018)
            petal(p,'Linen',a,b,.008,.002,(0,1,0),4)
    p.finish(out)


def lamps(out):
    p=Part('R08_C_OilEwers')
    for j in range(5):
        t=math.radians(68+3.2*j)
        r=11.90-.28*(j%2)
        x,y=(r*cos(t),r*sin(t)) if j!=1 else (3.6,11.30)
        z=.42+.06*(j%3) if j!=1 else .5
        a=len(p.v)
        ceramic=('Earth','Verdant','Earth','Basalt','Earth')[j]
        p.lathe(ceramic,0,0,0,[(h*z,b) for h,b in [(0,.108),(.026,.112),(.061,.107),(.103,.105),
              (.179,.126),(.307,.153),(.48,.169),(.596,.165),(.723,.141),(.84,.086),
              (.864,.08),(.92,.069),(.955,.078),(.98,.073)]],28)
        for h,b in ((.04,.111),(.22,.136),(.635,.161),(.81,.106),(.903,.076)):
            bead(p,'Patina' if h in (.04,.903) else 'Bronze',0,0,z*h,b,.006,28)
        band_first=len(p.ids)
        p.lathe('Bronze',0,0,z*.945,[(0,.078),(.014,.085),(.018,.085),(.024,.073),
                (.035,.061),(.038,.03),(.047,.023)],24)
        p.finish_bands(band_first,24,('Patina','Brass',None,None,'Patina','Brass'))
        p.ball('Brass',(0,0,.945*z+.053),(.02,.02,.016),12,6)
        handle=spline([(-.131,0,.70*z),(-.223,0,.716*z),(-.227,0,.875*z),(-.167,0,1.101*z),
                 (0,0,1.21*z),(.158,0,1.10*z),(.211,0,.866*z),(.139,0,.69*z)],5)
        band_first=len(p.ids)
        rib(p,'Bronze',handle,.013,.019)
        # Polishing follows the grip, stopping before the oxidised pivots.
        grip=(.46,.50,.54,.49,.52)[j]
        spread=.165 if j==1 else .109
        wear=[]
        for i in range(len(handle)-1):
            u=(i+.5)/(len(handle)-1)
            for face in range(8):
                angle=face*pi/4
                reach=abs(u-grip-.021*cos(angle))
                if abs(u-.5)>.404+.021*sin(angle):
                    wear.append('Patina')
                elif reach<spread*(1+.24*sin(angle)):
                    wear.append('Brass')
                else:
                    wear.append(None)
        p.finish_bands(band_first,1,wear)
        for s in SIDES:
            p.ball('Brass',(s*.144,0,.689*z),(.022,.042,.03),12,6)
        spout=spline([(0,-.12,.663*z),(0,-.175,.73*z),(0,-.187,.86*z),(0,-.223,.924*z)],5)
        p.path('Bronze',spout,lambda t:.046-.034*t+.009*t**6,14,(1,0,0))
        axis=(spout[-1]-spout[-2]).normalized()
        p.path('Iron',[spout[-1],spout[-1]+axis*.003],.014,12,(1,0,0))
        p.path('Brass',[spout[-1]-axis*.012,spout[-1]],.024,14,(1,0,0))
        if j==1:
            for n in range(3):
                cen=(.084+.018*n,.041-.006*n)
                p.path('Leather',[(cen[0]+(.112+.004*sin(5*t))*cos(t),
                       cen[1]+.111*sin(t),.002) for t in circle(44)[n*5:39-n]],
                       .006 if n==0 else .0035,6,(0,0,1),depth=.29)
            for t in circle(12):
                petal(p,'Brass',(.132*cos(t),.132*sin(t),.748*z),
                    (.169*cos(t),.169*sin(t),.452*z),.019,.007,(cos(t),sin(t),0),5)
        spin(p,a,t-pi/2+.28*sin(j*3.5),(x,y,0))
    p.finish(out)


def desk(out):
    registrar(out)
    records(out)
    lamps(out)



# Sixteen recesses only. Slot zero is the opening to R13.
SLOTS=range(1,17)
def crypt_origin(k,r=9.05):
    a=tau*k/17
    return V((-r*sin(a),-60.5+r*cos(a),-5.5)),a


def instance(out,masters,key,p,make):
    if key not in masters:
        make()
        p.finish(out)
        masters[key]=out[-1].data
    else:
        ob=bpy.data.objects.new(p.name,masters[key])
        ob.location=p.origin
        ob.rotation_euler.z=p.yaw
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)


def mould(p,k,profiles,y=0,seed=None,closed=False):
    # Each damaged arris has an actual set-back, with slanted facets down into the bevel.
    rings=[]
    for i,(z,w,d,c) in enumerate(profiles):
        poly=octrect(w,d,c)
        row=[]
        for j,(x,v) in enumerate(poly):
            row.append((x,v+y,z))
            if seed is None or j not in (0,2,4,6):continue
            X,Y=poly[j+1]
            rng=random.Random(seed+j*199)
            t=rng.uniform(.15,.81)
            sz=rng.uniform(.027,.072)
            delta=sz/math.hypot(X-x,Y-v)
            shift=rng.uniform(.012,.029)
            for q,s in ((-1,0),(-.33,.85),(.19,1),(.54,.24),(1,0)):
                u= t+delta*q
                a,b=ease(x,X,u),ease(v,Y,u)
                bite=shift*s*(.014 if i==0 else (.19 if i==1 else 1))
                row.append((a-math.copysign(bite,a) if j in (2,6) else a,
                            y+b-math.copysign(bite,b) if j in (0,4) else y+b,
                            z-bite*(.46 if i>=2 else .10)))
        rings.append(row)
    p.loft(k,rings,closed)
    if seed is not None and not closed:
        # Fan each end to a central point, including the narrow chip facets.
        ends=p.f[-2:]
        del p.f[-2:]
        idx=p.ids.pop()
        p.ids.pop()
        for face,z in zip(ends,(profiles[0][0],profiles[-1][0])):
            n=len(p.v)
            p.v.append((0,y,z))
            for i,b in enumerate(face):
                p.f.append((face[i-1],b,n))
                p.ids.append(idx)


def crypt_recess(p,side,stone):
    """Two bearing courses carved into the back of bays 05 and 12.
    Depth is measured towards the visitor. Both rebates cut away from
    the existing clearance plane, with solid backs behind the sunk beds.
    """
    lower=[]
    # Back, arris, foot and stopped chamfers of the basalt dado.
    for depth,w,b,t,c in ((-.458,.552,-CRYPT_PIER,.001,.027),
                          (-.165,.565,-CRYPT_PIER,.001,.036),
                          (-.148,.548,-.833,-.016,.031),
                          (-.148,.419,-.765,-.098,.069),
                          (-.169,.398,-.744,-.119,.057),
                          (-.193,.398,-.744,-.119,.057),
                          (-.219,.369,-.715,-.148,.042),
                          (-.242,.367,-.713,-.150,.041)):
        lower.append([(side*depth,.307+u,(b+t)*.5+v) for u,v in octrect(2*w,t-b,c)])
    band_first=len(p.ids)
    p.loft('Basalt',lower)
    p.finish_bands(band_first,8,(None,None,None,stone,None,None,None))

    upper=[]
    # Tangent shoulders rise to a blind arch. A narrow dark return is
    # protected inside the pale jamb, not a plate on the face of the wall.
    # Leave the existing outer tracery 3 mm proud of the rear surface.
    for depth,w,b,t,c,rise in ((-.464,.582,-.004,.658,.025,.006),
                               (-.178,.611,-.004,.665,.036,.009),
                               (-.153,.586,.021,.640,.029,.009),
                               (-.153,.390,.084,.582,.034,.224),
                               (-.177,.366,.108,.558,.022,.213),
                               (-.226,.361,.113,.553,.022,.209),
                               (-.226,.331,.143,.523,.019,.192),
                               (-.273,.311,.163,.503,.017,.181)):
        crown=[(w*cos(i*pi/8),t-rise*(1-sin(i*pi/8))) for i in range(9)]
        outline=[(-w,b+c),(-w+c,b),(w-c,b),(w,b+c)]+crown
        upper.append([(side*depth,.307+u,z) for u,z in outline])
    band_first=len(p.ids)
    p.loft(stone,upper)
    p.finish_bands(band_first,len(upper[0]),(None,'Basalt',None,None,'Basalt',None,'Basalt'))


def stone_case(p,style,alcove):
    # The rear hide marker actually lies within the original plan of bays 5 / 12.
    # Break the podium and lower wall into piers, preserving the upper load path.
    if alcove:
        for v,d in ((-.696,1.05),(.997,.429)):
            p.box('Basalt',0,v,-CRYPT_PIER,1.154,d,.089,.015,.065)
            p.box('Ashlar',0,v,-CRYPT_PIER+.083,1.065,d-.064,CRYPT_PIER-.14,.012,.047)
            # Bedded stone, two courses and a weathered lower torus under each bearing.
            mould(p,'Basalt',[(-.764,1.116,d-.023,.061),(-.74,1.119,d-.024,.062),
                  (-.705,1.084,d-.052,.051),(-.677,1.069,d-.058,.045)],v)
            p.box('Basalt',0,v,-.456,1.072,d-.057,.014,.003,.049)
            for s in SIDES:
                for sign in SIDES:
                    y=v+sign*(d*.5-.105)
                    # Continuous stopped chamfers with narrow flared imposts.
                    p.loft('Basalt',[[(s*.535+u,y+t,h) for u,t in octrect(.032,.072,.014)]
                                      for h in (-.663,-.121)])
                    for h,w0,w1 in ((-.67,.051,.042),(-.142,.042,.051)):
                        p.loft('Ashlar',[[(s*.54+u,y+t,z) for u,t in octrect(w,w+.046,.008)]
                                          for z,w in ((h,w0),(h+.041,w1))])
                    p.path('Bronze',[(s*.551,y,h) for h in (-.628,-.149)],.007,6,(1,0,0))
            if v<0:
                p.box('Basalt',0,v-d*.5+.034,-.645,.754,.024,.464,.01,.025)
                for j in (-1,0,1):
                    foil(p,'Ashlar',j*.231,v-d*.5+.017,-.413,.077,.01,4,16)
                    bolt(p,'Bronze',j*.231,v-d*.5+.014,-.413,.032,-1,8)
            p.box('Basalt',0,v,-.084,1.128,d-.035,.085,.009,.047)
            for j in SIDES:
                p.box('Bronze',j*.537,v,-.306,.017,d-.129,.04,.003)
        # Twin corbels step out over the approach without lowering its central clear height.
        idx=len(p.v)
        for sign in SIDES:
            x=.307*alcove
            side=sign*alcove
            corner=x+side*.506
            p.panel('Basalt',-.379,.235,[(corner+.052*side,.179),(corner-.075*side,.228),
                    (corner-.116*side,.379),(corner-.169*side,.512),(corner-.271*side,.591),
                    (corner-.356*side,.642),(corner-.36*side,.666),(corner+.082*side,.669)])
            p.path('Bronze',[(corner+side*u,-.497,z) for u,z in
                     ((-.056,.243),(-.098,.398),(-.157,.525),(-.241,.596),(-.334,.65))],.011,6)
            p.box('Ashlar',corner,-.394,.13,.142,.252,.085,.009,.019)
            for u in (-.04,0,.04):
                p.path('Basalt',[(corner+u,-.520,.155),(corner+u,-.520,.197)],.009,6)
            # A weathered rosette in the spandrel.
            foil(p,'Ashlar',corner-.028*side,-.496,.534,.065,.011,4,20)
            bolt(p,'Bronze',corner-.028*side,-.499,.534,.037,-1)
        spin(p,idx,alcove*pi/2)
    stone=('Ashlar','Basalt','Ashlar','Basalt')[style]
    alt='Ashlar' if stone=='Basalt' else 'Basalt'
    spans=[(-1.235,1.235)] if not alcove else [(-1.235,-.158),(.773,1.235)]
    for u,v in spans:
        y=(u+v)*.5
        d=v-u
        mould(p,'Basalt',[(0,1.154,d-.024,.073),(.019,1.198,d,.084),
               (.084,1.198,d,.084),(.112,1.144,d-.054,.076)],y,188+style)
        mould(p,alt,[(.11,1.121,d-.094,.072),(.129,1.1,d-.112,.065),
               (.14,1.059,d-.137,.057),(.156,1.054,d-.154,.052),
               (.179,1.076,d-.146,.062),(.198,1.052,d-.159,.054)],y)
        if alcove:
            p.box(stone,0,y,.191,.916,d-.183,.48,.017,.051)
    if not alcove:
        mould(p,stone,[(.193,.972,2.232,.063),(.218,.956,2.223,.065),
                (.242,.923,2.19,.047),(.632,.923,2.19,.047),(.671,.964,2.224,.063),
                (.705,.965,2.234,.065),(.705,.712,1.984,.037),(.197,.705,1.975,.038)],closed=True)
        p.box('Basalt',0,0,.195,.752,2.02,.052,.01)
    else:
        crypt_recess(p,alcove,stone)
        p.box('Basalt',0,0,.65,.961,2.227,.055,.011,.047)
    mould(p,'Basalt',[(.667,.986,2.247,.066),(.68,1.018,2.269,.068),
           (.694,1.016,2.274,.069),(.714,1.049,2.302,.071),
           (.735,1.049,2.302,.071),(.748,1.023,2.282,.069),(.748,.719,1.992,.047),
           (.667,.72,1.993,.049)],closed=True)
    # Small colonnades carved in the sides. Alternate the tracery between campaigns.
    for side in SIDES:
        start=len(p.v)
        for i in range(3):
            x=(i-1)*.622
            if alcove and side==alcove and (x*side>=0):continue
            # In local coordinates -Y faces away from the long side.
            r=.239
            crown=arch(x,-.466,.436,r,.18+.02*(style%2),5)
            shape=[(x-r,.268)]+[(X,Z) for X,Y,Z in crown]+[(x+r,.268)]
            p.panel(alt,-.463,.008,shape)
            p.path(stone,[(x-r,-.47,.256)]+crown+[(x+r,-.47,.256)],.022,5)
            for j in SIDES:
                p.box(alt,x+j*r,-.475,.417,.083,.054,.04,.007)
                p.box(stone,x+j*r,-.48,.239,.082,.062,.039,.006)
            if not i%2:
                # Bronze lifting bails with embedded anchor plates.
                for j in SIDES:
                    bolt(p,'Bronze',x+.122*j,-.469,.427,.045,-1,8)
                    bolt(p,'Patina',x+.122*j,-.491,.427,.02,-1,6)
                p.path('Bronze',[(x+u,-.504-.018*sin(t*pi/6),v) for t,(u,v) in enumerate(
                    ((-.122,.427),(-.15,.399),(-.125,.337),(0,.322),(.125,.337),(.15,.399),(.122,.427)))],
                    .014,7)
            else:
                foil(p,stone,x,-.478,.417,.117,.018,4 if style<2 else 3,20)
                bolt(p,'Patina',x,-.474,.421,.059,-1,10)
        spin(p,start,side*pi/2)
    for s in SIDES:
        x=s*.338
        p.box(alt,x,-1.106,.243,.107,.053,.384,.011,.022)
        for y in (.268,.582):
            p.box(stone,x,-1.121,y,.147,.075,.036,.005)
        for j in (-1,0,1):
            petal(p,stone,(x,-1.134,.309),(x+.059*j,-1.135,.565-abs(j)*.081),
                .025,.016,(0,-1,0),4)
    p.box('Basalt',0,-1.1,.233,.53,.028,.411,.012,.054)


def mandorla(t,w,h):
    return w*sin(t)*(1-.31*abs(cos(t))),h*cos(t)


def lid(p,style,broken):
    stone=('Basalt','Ashlar','Basalt','Ashlar')[style]
    alt='Ashlar' if stone=='Basalt' else 'Basalt'
    mould(p,stone,[(.748,1.05,2.32,.074),(.765,1.098,2.37,.085),(.803,1.098,2.37,.085),
                  (.817,1.078,2.346,.086)],seed=781+style)
    # 60 mm sunk channel below a worn coped edge.
    mould(p,'Basalt',[(.799,1.046,2.319,.073),(.828,1.024,2.293,.071),
           (.864,1.024,2.293,.071),(.877,1.052,2.317,.074)])
    mould(p,'Bronze',[(.842,1.031,2.302,.071),(.853,1.031,2.302,.071)])
    mould(p,stone,[(.873,1.075,2.34,.077),(.887,1.09,2.357,.087),(.914,1.086,2.354,.084),
           (.935,1.018,2.289,.084)],seed=547+style)
    mould(p,stone,[(.919,.97,2.241,.13),(.953,.922,2.19,.13),(.963,.865,2.14,.136)])
    # A double pointed field with a sunken ground, stone leaf ribs and a flattened bronze reliquary.
    p.loft(alt,[[(x,y,z) for t in circle(40) for x,y in [mandorla(t,w,h)]]
               for z,w,h in ((.96,.373,.969),(.973,.354,.953))])
    for w,h,b,k in ((.376,.984,.014,'Bronze'),(.331,.919,.011,stone)):
        p.path(k,[(*mandorla(t,w,h),.972) for t in circle(40)],b,6,(0,0,1),True)
    count=(8,6,5,4)[style]
    for a in circle(count):
        petal(p,stone,(.037*cos(a),.037*sin(a),.974),
              (.303*cos(a),.361*sin(a),.975),.216*3/count,.032,(0,0,1),6)
    rim(p,'Bronze',0,0,.983,[(.08,-.011),(.103,-.011),(.108,.012),(.095,.018),(.076,.017)],20,True)
    p.lathe('Patina',0,0,.974,[(0,.082),(.022,.081),(.036,.052),(.04,.036)],12)
    for t in circle(count):
        t+=pi/count
        petal(p,'Bronze',(.104*cos(t),.104*sin(t),.974),
              (.221*cos(t),.261*sin(t),.974),.017,.012,(0,0,1),4)
    p.lathe('Bronze',0,0,1.01,[(0,.031),(.007,.026),(.01,.012)],8)
    for sign in SIDES:
        p.path('Bronze',[(.482*sign,-.825,.938),(.487*sign,-.487,.937),(.487*sign,.487,.937),
                (.482*sign,.825,.938)],.007,6,(0,0,1))
    for s in SIDES:
        for j in SIDES:
            petal(p,stone,(.032*j,.329*s,.974),(.177*j,.621*s,.975),.044,.021,(0,0,1),5)
            petal(p,alt,(.344*j,.498*s,.964),(.266*j,.903*s,.965),.041,.013,(0,0,1),5)
            p.path('Bronze',[(j*u,s*v,.962) for u,v in
                ((.154,1.022),(.301,1.022),(.393,.927),(.393,.717))],.01,5,(0,0,1))
            p.lathe('Patina',.321*j,.922*s,.961,[(0,.034),(.012,.033),(.022,.017)],8)
        petal(p,stone,(0,.277*s,.974),(0,.838*s,.975),.067,.028,(0,0,1),6)
    # Bronze butterfly cramps used to mend a fracture. The last tomb has lost one wing.
    for j in SIDES:
        if broken and j==-1:continue
        x,y=j*.424,(-.37 if style%2 else -.512)
        p.loft('Patina',[[(x+u,y+v,z) for u,v in ((-.059,-.033),(0,-.016),(.059,-.032),
            (.059,.032),(0,.016),(-.059,.033))] for z in (.931,.966)])
        p.path('Basalt',[(x+u*j,y+v,.963) for u,v in ((.002,.01),(-.034,.084),(-.019,.12),
            (-.058,.206),(-.054,.272))],.003,4,(0,0,1))


def ordinal(p,k,x,y,z,h,metal='Ivory'):
    # Each horizontal line is symmetric. The same relief reads correctly after mirroring.
    rows=['X']*(k//10)+['V']*((k%10)//5)+['I'*(k%5)]*(k%5>0)
    r=.5*h/(1.32*len(rows)-.32)
    for i,row in enumerate(rows):
        v=z+(len(rows)-1-2*i)*r*1.32
        for fi,letter in enumerate(row):
            u=x+(fi-(len(row)-1)*.5)*r*.85
            if letter=='I':
                p.box(metal,u,y,v-r,.26*r,.007,2*r,0)
                for b in SIDES:
                    p.box(metal,u,y-.0005,v+b*.93*r-.075*r,.59*r,.007,.15*r,0)
            else:
                for s in SIDES:
                    p.panel(metal,y+s*.00035,.007,[(u+r*s*a,v+r*b)
                        for a,b in (((-.78,-1),(-.48,-1),(.81,1),(.52,1)) if letter=='X'
                                     else ((-.061,-1),(.12,-1),(1,1),(.68,1)))])


def registry(p,k):
    # Oxidised plates pinned to both the foot of the tomb and its original wall seat.
    for y,z,w,h in ((-1.124,.446+(CRYPT_PIER if k in (5,12) else 0),.481,.365),(1.899,.614,.558,.313)):
        p.box('Bronze',0,y+.007,z-h/2,w,.031,h,.005,.046)
        p.box('Patina',0,y-.012,z-h/2+.024,w-.046,.017,h-.048,.004,.034)
        p.box('Basalt',0,y-.02,z-h/2+.042,w*.56,.009,h-.084,.003,.013)
        ordinal(p,k,0,y-.026,z,min(h-.12,.192 if k%5!=4 else .148))
        for j in SIDES:
            for s in SIDES:
                bolt(p,'Bronze',j*(w/2-.067),y-.02,z+s*(h/2-.064),.016,-1,6)
            petal(p,'Bronze',(j*(w/2-.062),y-.022,z-.063),
                  (j*(w/2-.062),y-.022,z+.062),.024,.009,(0,-1,0),4)
    p.box('Basalt',0,1.933,.45,.617,.089,.332,.01,.041)


def clevis(p):
    # The shaft passes through the surveyed pivot. Raise only its bow above the lid.
    x,y=-.230432,.124247
    p.lathe('Bronze',x,y,.666,[(0,.025),(.014,.038),(.04,.038),(.054,.029),
           (.30,.026),(.316,.079),(.329,.09),(.343,.087),(.349,.057)],24)
    for z,r in ((1.014,.066),(1.023,.041)):
        bead(p,'Gilt',x,y,z,r,.006,24)
    for t in circle(6):
        p.lathe('Iron',x+.076*cos(t),y+.076*sin(t),1.006,[(0,.008),(.01,.008)],6)
    p.lathe('Copper',x,y,1.013,[(0,.036),(.016,.047),(.041,.04),(.052,.026)],8)
    n=len(p.v)
    p.hoop('Bronze',0,0,.055,.072,.013,24,8,.776)
    for s in SIDES:
        p.ball('Gilt',(s*.071,0,.055),.016,8,5)
    spin(p,n,-.56,(x,y,1.039))
    for j in SIDES:
        p.path('Cord',spline([(-.374,-.725,.975),(-.418,-.625,.971),
               (-.452,-.516,.958),(-.41,-.446,.969),(-.39,-.408,.973)],4),
               .004,6,(0,0,1))
        spin(p,len(p.v)-17*6,j*.011)
        p.lathe('Wine',-.417+j*.018,-.51+j*.023,.959,[(0,.027),(.01,.031),(.017,.021)],9,j*.25)
    # Polished drag on the uncovered stone rail, and remnants of the old seal below.
    for y in (-.72,-.66,.479,.552):
        idx=len(p.v)
        p.path('Ashlar',[(-.83,y,.748),(-.765,y-.016,.749),(-.706,y-.025,.749)],.003,5,(0,0,1))
        spin(p,idx,-.085)


def tombs(out):
    masters={}
    for quadrant in range(4):
        p=Part('R15_C_Registry_'+str(quadrant+1),CRYPT)
        for k in range(1+quadrant*4,5+quadrant*4):
            org,a=crypt_origin(k)
            style=(min(k,17-k)-1)//2
            notch={5:-1,12:1}.get(k,0)
            podium=org+V((0,0,CRYPT_PIER if notch else 0))
            body=Part('R15_S_Sarcophagus_%02d'%k,podium,a)
            instance(out,masters,('case',style,notch),body,lambda:stone_case(body,style,notch))
            centre=podium+Matrix.Rotation(a,3,'Z')@V((.34 if k==16 else 0,0,0))
            cover=Part('R15_C_CopedLid_%02d'%k,centre,a+(.085 if k==16 else 0))
            instance(out,masters,('lid',style,k==16),cover,lambda:lid(cover,style,k==16))
            if k==16:
                latch=Part('R15_C_BrokenSealXVI',centre,a+.085)
                clevis(latch)
                latch.finish(out)
            start=len(p.v)
            registry(p,k)
            spin(p,start,a,org-V(CRYPT))
        p.finish(out)



def niches(out):
    for j in range(4):
        p=Part('R15_C_VotiveBays_'+str(j+1),CRYPT)
        for k in range(j*4+1,j*4+5):
            center,a=crypt_origin(k,11)
            idx=len(p.v)
            # Original bronze saucer positions and stone boxes.
            p.lathe('Bronze',0,.33,.85,[(0,.08),(.009,.099),(.018,.095),(.021,.062),
                    (.038,.099),(.05,.111)],18)
            rim(p,'Patina',0,.33,.90,[(.069,-.006),(.109,-.004),(.115,.012),(.107,.018),(.089,.008)],18,True)
            x,y=.46,.4
            p.box('Basalt',x,y,.85,.262,.196,.038,.009,.022)
            p.box('Ashlar' if k%3 else 'Basalt',x,y,.88,.239,.177,.147,.009,.021)
            p.box('Bronze',x,y,1.018,.246,.184,.019,.004)
            p.box('Basalt',x,y,1.036,.264,.199,.046,.009,.024)
            for s in SIDES:
                p.box('Patina',x+s*.076,y,.871,.024,.202,.219,.005)
                bolt(p,'Bronze',x+s*.076,.30,.94,.012,-1,6)
            p.box('Bronze',x,.303,.961,.037,.023,.067,.005)
            bolt(p,'Patina',x,.291,.98,.012,-1)
            p.box('Ashlar',0,-.026,.796,1.636,.132,.054,.009,.058)
            # Stone archivolts, inset copper fillet and keystone.
            for r,b,matname in ((.799,.051,'Basalt'),(.863,.017,'Bronze')):
                p.path(matname,[(-r,-.045,.851)]+[(-r*cos(t),-.045,1.45+(r+.02)*sin(t))
                    for t in (l*pi/20 for l in range(21))]+[(r,-.045,.851)],b,6)
            for s in SIDES:
                p.box('Ashlar',.808*s,-.044,1.413,.19,.147,.081,.011,.027)
                p.box('Basalt',.808*s,-.041,.826,.18,.141,.113,.009,.022)
            p.panel('Ashlar',-.046,.147,[(-.075,2.206),(.075,2.206),(.124,2.378),(-.124,2.378)])
            bolt(p,'Patina',0,-.121,2.291,.046,-1,8)
            spin(p,idx,a,center-V(CRYPT))
        p.finish(out)


def palimpsest(out):
    # Recess XIV holds the sixteenth incumbent's records, not a further burial.
    org,a=crypt_origin(14,11)
    p=Part('R15_C_ArchiveXVI',org,a)
    x,y=.025772,.603
    for s in SIDES:
        p.box('Basalt',x+s*.189,y,.85,.062,.333,.044,.006,.014)
    p.box('Basalt',x,y,.885,.515,.348,.053,.01,.026)
    for j in SIDES:
        p.box('Ashlar',x+.23*j,y,.932,.049,.33,.142,.006,.017)
        p.box('Ashlar',x,y+.15*j,.932,.445,.035,.128,.004,.012)
        p.box('Bronze',x+.162*j,y-.162,.897,.034,.037,.154,.004)
        bolt(p,'Patina',x+.162*j,y-.18,1.015,.012,-1)
    p.box('Wine',x,y,.938,.429,.291,.052,.008)
    p.box('Basalt',x,.784,1.044,.518,.051,.335,.008,.033)
    p.box('Bronze',x,.755,1.074,.454,.016,.263,.005,.012)
    p.box('Patina',x,.743,1.088,.428,.015,.237,.004,.011)
    for s in SIDES:
        p.path('Bronze',[(x+s*.172,.738,1.087),(x+s*.172,.738,1.312)],.009,6)
        p.path('Bronze',[(x+s*.217,.613,1.038),(x+s*.229,.742,1.256)],.008,6)
        p.path('Bronze',[(x+s*.101,.758,1.049),(x+s*.195,.758,1.049)],.018,10)
    ordinal(p,16,x,.732,1.236,.143,'Parchment')
    # Rolled vellum and a snapped wax seal. Axis intersects R15-B.
    for y,z,rr in ((.561,1.039,.051),(.662,1.039,.045),(.49345,1.1,.042)):
        p.path('Parchment',[(x+u,y,z) for u in (-.201,.196)],rr,20,(0,0,1))
        for s in SIDES:
            p.path('Linen',[(x+s*u,y,z) for u in (.193,.206)],rr*.86,16,(0,0,1))
            p.path('Bronze',[(x+s*u,y,z) for u in (.206,.209)],rr*.53,14,(0,0,1))
            p.path('Cord',[(x+s*u,y,z) for u in (.106,.122)],rr+.003,16,(0,0,1))
    p.path('Wine',[(x-.014,.49345,1.1),(x+.014,.49345,1.1)],.046,20,(0,0,1))
    p.path('Wine',[(x,.46,1.123),(x,.444,1.094),(x-.039,.425,1.032),
            (x-.024,.424,.974)],.014,ref=(0,1,0),profile=[(-1,-.15),(1,-.15),(1,.15),(-1,.15)])
    bolt(p,'Wine',x-.014,.425,1.039,.035,-1,12)
    bolt(p,'Bronze',x-.014,.409,1.039,.022,-1,6)
    p.finish(out)

    p=Part('R15_C_HandoverRelief',org,a)
    # Shallow burnished gesso and worn mineral inlays. These are geometric silhouettes.
    archway=[(-.694,1.166)]+[(-.694*cos(i*pi/32),1.455+.698*sin(i*pi/32)) for i in range(33)]+[(.694,1.166)]
    p.panel('Ashlar',.869,.052,archway)
    p.path('Bronze',[(x,.838,z) for x,z in archway],.014,7)
    p.hoop('Patina',0,.843,1.781,.307,.013,40,6)
    for t in circle(16):
        tine(p,'Bronze',0,1.781,t,.841,.263,.375 if sin(t)>-.4 else .315,.024,.012,.22)
    # A lantern being passed: two unequal hands reach from sagging, banded sleeves.
    for j in SIDES:
        base=1.435 if j==-1 else 1.54
        p.panel('Patina' if j==-1 else 'Earth',.835,.021,[(j*u,base+v) for u,v in
                 ((.674,-.17),(.56,-.18),(.42,-.147),(.329,-.061),(.294,.061),
                  (.348,.099),(.522,.024),(.681,.002))])
        p.path('Bronze',[(j*u,.82,base+v) for u,v in
                ((.376,-.104),(.327,-.051),(.296,.066),(.322,.088))],.014,6)
        for i in range(3):
            petal(p,'Ashlar',(j*.368,.815,base-.037+i*.032),(j*.647,.825,base-.152+i*.063),
                .014,.005,(0,-1,0),5)
        # Carved sleeves are cuffed, fingertips tuck under the lamp shoe on the
        # receiving side. The opposite thumb overlaps the right-hand stile.
        p.path('Bronze',[(j*u,.81,base+v) for u,v in
            ((.398,-.111),(.349,-.054),(.317,.063),(.343,.081))],.006,6)
        for u,v in ((.359,-.069),(.333,-.01),(.326,.052)):
            bolt(p,'Ivory',j*u,.805,base+v,.011,-1,8)
        p.loft('Ivory',[[(j*u,y+r*cos(t),base+v+q*sin(t)) for t in circle(10)]
            for u,y,v,r,q in ((.34,.803,-.002,.015,.045),(.31,.80,.008,.024,.046),
                       (.263,.799,.023,.027,.054),(.22,.793,.029,.027,.055),
                       (.181,.791,.027,.022,.043),(.148,.792,.028,.014,.026))])
        for i in range(4):
            if j<0:
                arc=[(-.208,.797-.009*i,1.426+i*.017),(-.153,.793-.009*i,1.436+.012*i),
                     (-.102,.792-.009*i,1.455+.009*i),(-.062-.008*i,.791-.009*i,1.468+.005*i)]
            else:
                arc=[(.211,.796,1.529+.021*i),(.154,.781,1.549+.019*i),
                     (.109,.762,1.551+.019*i),(.078+.005*i,.757,1.548+.019*i)]
            p.path('Ivory',spline(arc,3),lambda t:.0124-.004*t,8)
            p.ball('Ivory',arc[-1],(.009,.009,.008),8,4)
        arc=([(-.269,.796,1.476),(-.206,.781,1.511),(-.150,.774,1.516),(-.113,.770,1.498)]
             if j<0 else [(.261,.782,1.584),(.216,.776,1.633),(.163,.766,1.656),(.112,.772,1.654)])
        p.path('Ivory',spline(arc,4),lambda t:.022-.012*t,9)
        p.ball('Ivory',arc[-1],.011,8,4)
    p.box('Bronze',0,.796,1.48,.226,.045,.033,.005)
    p.box('Patina',0,.801,1.513,.175,.036,.233,.004)
    for j in SIDES:
        p.box('Bronze',.084*j,.78,1.51,.021,.018,.238,.004)
    p.panel('Bronze',.791,.038,[(-.126,1.738),(.126,1.738),(.037,1.839),(-.037,1.839)])
    p.hoop('Bronze',0,.791,1.888,.061,.012,18,6)
    petal(p,'Parchment',(0,.78,1.538),(.028,.778,1.701),.045,.014,(0,-1,0))
    # Chips of exposed plaster interrupt the painted contours.
    rng=random.Random(1416)
    for i in range(29):
        x,z=rng.uniform(.38,.604)*rng.choice(SIDES),rng.uniform(1.373,1.533)
        r=rng.uniform(.004,.019)
        p.panel('Ashlar',.829,.032,[(x-r,z),(x-r*.46,z-r*.32),(x+r,z+r*.14),(x+r*.27,z+r)])
    p.finish(out)


def powder(out):
    p=Part('R15_C_SilverPowder',(-4.50,-57.9,-4.615),pi/3)
    p.lathe('Silver',0,0,0,[(0,.035),(.004,.04),(.009,.042),(.016,.04),(.098,.04),(.105,.042),
            (.113,.041),(.117,.035),(.117,.032),(.103,.032)],28)
    for z in (.013,.091,.108):
        bead(p,'Bronze',0,0,z,.041,.0027,26)
    p.lathe('Patina',0,0,.022,[(0,.041),(.061,.041)],20)
    for a in circle(8):
        petal(p,'Silver',(.041*cos(a),.041*sin(a),.028),
              (.041*cos(a),.041*sin(a),.078),.009,.002,(cos(a),sin(a),0),4)
    p.ball('Silver',(0,0,.104),(.033,.033,.015),18,8)
    rng=random.Random(15)
    for i in range(29):
        t,d=rng.uniform(0,tau),rng.uniform(.012,.033)
        p.lathe('Silver' if i%4 else 'Ivory',d*cos(t),d*sin(t),.108,[(0,.004),
                (rng.uniform(.008,.017),.001)],5,t)
    p.finish(out)
    p=Part('R15_C_CenserInlays',(-5.2*cos(pi/6),-57.9,-5.5),pi/3)
    # No change to the pre-existing altar envelope or approach.
    for j in SIDES:
        for q in SIDES:
            p.box('Bronze',j*.579,.247*q,.04,.079,.022,.718,.005)
            for z in (.074,.716):
                bolt(p,'Patina',j*.579,.255*q,z,.025,q,6)
        p.box('Basalt',0,.249*j,.095,1.031,.017,.615,.007,.01)
        for z in (.133,.666):
            p.path('Bronze',[(-.472,.264*j,z),(.472,.264*j,z)],.009,6)
        foil(p,'Bronze',0,.262*j,.401,.159,.017,4,32)
        petal(p,'Silver',(0,.267*j,.274),(.019,.267*j,.527),.057,.019,(0,j,0))
        for side in SIDES:
            for i in range(3):
                petal(p,'Patina',(side*(.19+i*.079),j*.26,.21),
                    (side*(.32+i*.065),j*.26,.59-.056*i),.034,.013,(0,j,0))
        p.box('Bronze',0,j*.328,.835,1.397,.012,.022,.004)
    p.finish(out)


def relics(out):
    niches(out)
    palimpsest(out)
    powder(out)



def _validate(out):
    bpy.context.view_layer.update()
    assert len({ob.name for ob in out})==len(out)
    totals={'R08':0,'R15':0}
    unique=set()
    for ob in out:
        room=ob.name[:3]
        mesh=ob.data
        assert ob.type=='MESH' and not ob.parent and not ob.modifiers
        assert min(ob.scale)>0 and ob.matrix_world.to_3x3().determinant()>0
        assert 0<len(mesh.materials)<=8 and all(m.name in PALETTE for m in mesh.materials)
        low,high=((-12.48,-118,0),(12.48,-93,5.05)) if room=='R08' else ((-12,-72.5,-5.5),(12,-48.5,-3.06))
        for bb in ob.bound_box:
            pt=ob.matrix_world@V(bb)
            assert all(a-.001<=v<=b+.001 for a,v,b in zip(low,pt,high)),(ob.name,pt)
        if mesh not in unique:
            mesh.calc_loop_triangles()
            assert all(t.area>1e-11 and t.normal.length>.998 for t in mesh.loop_triangles),ob.name
            assert all(f.normal.length>.998 for f in mesh.polygons),ob.name
            unique.add(mesh)
        totals[room]+=len(mesh.loop_triangles)
    for room,total in totals.items():
        assert 120000<=total<=220000,(room,total)
        assert 10<=sum(ob.name.startswith(room) for ob in out)<=50
    assert sum('Sarcophagus_' in ob.name for ob in out)==16
    assert sum('CopedLid_' in ob.name for ob in out)==16
    for k in SLOTS:
        body=bpy.data.objects['R15_S_Sarcophagus_%02d'%k]
        lid_ob=bpy.data.objects['R15_C_CopedLid_%02d'%k]
        mirror=bpy.data.objects['R15_S_Sarcophagus_%02d'%(17-k)]
        assert (body.location-V((-mirror.location.x,mirror.location.y,mirror.location.z))).length<1e-4
        assert abs((lid_ob.location-body.location).length-(.34 if k==16 else 0))<1e-4
    latch=bpy.data.objects['R15_C_BrokenSealXVI']
    pivot=latch.matrix_world@V((-.230432,.124247,.7))
    assert (pivot-V((3.4,-52,-4.8))).length<.00001,pivot
    print('Env60 checked',totals,len(out),'placements',len(unique),'distinct meshes')


def build():
    out=[]
    clockwork(out)
    desk(out)
    tombs(out)
    relics(out)
    _validate(out)
