"""R06 • 神位与赐福厅。北面为正面；各部件均以实际承托面为局部起点。
在空场景中调用 build()。不处理原场景、灯光、文件导出或 Unity 导入。
"""
import math
from math import sin, cos, pi, sqrt, exp, tau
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
BASE = 9.05
PLINTH = .34
THRONE = (0, -113.50, BASE + .54 + PLINTH)
TABLE = .855  # Work surface. The two independent candle shelves remain at +1.08.
SIDES = (-1, 1)


def mat(k):
    m = bpy.data.materials.get(k)
    if m is None:
        m = bpy.data.materials.new(k)
        m.diffuse_color = (*PALETTE[k], 1)
        if k in ('Gilt', 'BrightGold', 'Bronze'):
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
    def __init__(self, name, origin=THRONE, yaw=0):
        self.name = 'R06_S_' + name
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
        assert re.fullmatch(r'R06_[SAB]_[A-Za-z0-9_]+', self.name) and len(self.name)<=55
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


def fire(p,x,y,z,r,main='Gilt',rim='BrightGold',fine=True):
    """双舌焰与悬心。内外两束反向卷曲，围住独立的菱形焰心。"""
    p.hoop(main,x,y,z,r,.062*r,56 if fine else 32,8 if fine else 6)
    if fine:
        p.hoop(rim,x,y+.03*r,z,.872*r,.017*r,56,6)
    tongues = (
        [(0,-.97),(-.42,-.74),(-.64,-.34),(-.54,.13),(-.31,.45),
         (-.26,.84),(-.02,1.26),(.03,.76),(.23,.34),(.12,.02)],
        [(.04,-.98),(.47,-.65),(.63,-.31),(.59,.063),(.52,.49),
         (.277,.119),(.25,-.20),(.12,-.49)],
        [(-.02,-.71),(-.31,-.40),(-.27,-.08),(-.10,.27),(-.12,.53)])
    for j,line in enumerate(tongues):
        pp = spline(xzline(x,y+r*.06,z,line,r),4 if fine else 2)
        def flame_width(t):
            # Taper just before each tight reversal of the flame.
            peak = (6/9,4/7,1)[j]
            notch = 1-.971*exp(-((t-peak)/.097)**2) if j<2 else 1
            return r*(.009+(.094 if j<2 else .063)*sin(pi*t)**.67)*notch
        p.path(main,pp,flame_width,8 if fine else 6,depth=.67)
    # Cast pins binding the separate ribbons and heart to the panel.
    for u,v,stop in [(-1,0,0),(1,0,0),(0,-1,0),(-.27,-.08,.06),(0,-.38,.08)]:
        p.path(main,[(x+u*r,y-.078,z+v*r),(x+u*r,y+stop*r,z+v*r)],
               .041*r,8,ref=(0,0,1))
    petal(p,rim,(x,y+.08*r,z-.73*r),(x,y+.08*r,z+.025*r),.141*r,.095*r)
    for i in range(12 if fine else 4):
        a = tau*i/(12 if fine else 4)
        if abs(sin(a)-1)<.001:
            continue
        size = 1.38 if i%3==0 else 1.17
        petal(p,main,(x+.98*r*cos(a),y,z+.98*r*sin(a)),
              (x+size*r*cos(a),y,z+size*r*sin(a)),r*.064,r*.055,n=4)


def column(p,x,y,z,h,r,stone='Marble',fillet='Gilt',steps=12):
    # The bell and the necking grow out of the shaft.
    p.lathe(stone,x,y,z,[(0,1.48*r),(.05*h,1.48*r),(.062*h,1.23*r),(.083*h,1.2*r),
        (.11*h,.95*r),(.41*h,r),(.82*h,.85*r),(.866*h,.85*r),(.92*h,1.4*r),
        (.94*h,1.5*r),(.967*h,1.5*r),(.98*h,1.6*r),(h,1.6*r)],steps)
    for f in (.106,.845):
        p.lathe(fillet,x,y,z+f*h,[(-.24*r,1.04*r),(-.14*r,1.18*r),
                                    (.12*r,1.18*r),(.24*r,1.04*r)],steps)


def altar(out):
    at = (0,-110.90,BASE)
    p = Part('Mensa',at)
    # A low central slab between two raised candle shelves.
    for k,z,w,d,h,b,c in [
        ('Verdant',0,3.20,1.50,.102,.013,.092),
        ('Marble',.096,3.135,1.446,.067,.012,.078),
        ('Gilt',.161,2.978,1.308,.013,.003,.062),
        ('Verdant',.173,2.908,1.220,.053,.009,.065),
        ('Marble',.223,2.823,1.156,.055,.01,.058),
        ('Verdant',.275,2.64,.98,.562,.014,.052),
        ('Marble',.835,2.785,1.11,.043,.008,.054),
        ('Verdant',.876,2.868,1.15,.065,.009,.059),
        ('Gilt',.935,2.918,1.184,.020,.003,.049),
        ('Marble',.95,3.00,1.25,.13,.017,.060)]:
        p.box(k,0,0,z,w,d,h,b,c)
    for s in SIDES:
        for x in (-1.247,-.802,-.354,.354,.802,1.247):
            column(p,x,s*.516,.265,.58,.043,steps=9)
        p.box('Gilt',0,s*.578,.903,2.697,.007,.009,.001)
        for x in (-1.025,-.578,.578,1.025):
            y = .499*s
            cap = arch(x,y,.526,.168,.244,7)
            p.panel('Basalt',y,.021,[(x-.168,.293)]+[(a,c) for a,_,c in cap]+[(x+.168,.293)])
            ring = [(x-.177,.523*s,.29)]+arch(x,.523*s,.526,.177,.261,8)+[(x+.177,.523*s,.29)]
            p.path('Marble',ring,.021,ref=(0,s,0),profile=RIB)
            foil(p,'Gilt',x,s*.514,.509,.116,.009,n=24,ratio=1.23)
            for a in circle(4):
                petal(p,'Marble',(x,.506*s,.509),(x+.117*cos(a),.508*s,.509+.133*sin(a)),.033,.019,(0,s,0),4)
        # End panels, turned towards the passages.
        for y in (-.38,0,.38):
            column(p,1.334*s,y,.265,.58,.045,steps=10)
        for y in (-.19,.19):
            p.path('Marble',[(1.344*s,u,z) for u,_,z in arch(y,0,.551,.18,.234,8)],
                   .019,ref=(s,0,0),profile=RIB)
            p.path('Gilt',[(1.328*s,y+.123*cos(a),.524+.176*sin(a)) for a in circle(28)],
                   .011,6,ref=(1,0,0),loop=True)
            petal(p,'Marble',(1.319*s,y,.391),(1.319*s,y,.66),.061,.023,(s,0,0))

    # The velvet lies between the two original candle clusters. The rolled end
    # turns over the bevel, clears the mouldings and carries a pointed orphrey.
    def linen(u,t):
        if t <= 1:
            return V((u*.329,ease(-.605,.608,t),1.086+.0014*cos(11*u+t)))
        if t <= 2:
            a = (t-1)*pi/2
            return V((u*.329,.608+.032*sin(a),1.054+.032*cos(a)))
        f = t-2
        fold = .010*sin(3*pi*u+.38*f)+.009*cos(5*pi*u-.3*f)
        return V((u*(.329-.036*f),.64+f*(.013+fold)+.017*sin(pi*f),
                  1.054-(.865-.155*abs(u)**1.24)*f))
    us = [j/20 for j in range(-20,21)]
    ts = [j/6 for j in range(6)]+[1+j/8 for j in range(8)]+[2+j/12 for j in range(13)]
    def strip(k,us,ts,base,th):
        rings = []
        for t in ts:
            a = min(1,max(0,t-1))*pi/2
            v = V((0,sin(a),cos(a)))
            rings.append([linen(u,t)+v*base for u in us]+[linen(u,t)+v*(base+th) for u in us[::-1]])
        p.loft(k,rings)
    strip('Indigo',us,ts,-.004,.006)
    for s in SIDES:
        strip('Gilt',[.838*s,.911*s],ts,.001,.003)
        strip('Bronze',[.757*s,.790*s],ts,.001,.003)
    for v in (.934,.97):
        strip('Gilt',us,[2+v,2+v+.012],.001,.003)
    for j in range(-12,13):
        a = linen(j/12,3)
        p.path('Gilt',[a,a+V((0,.002,-.018)),a+V((.002,.003,-.046-.004*cos(j)))],
               lambda t:.004+t*.002,5)
    p.box('Bronze',0,-.495,.34,.622,.025,.454,.007)
    foil(p,'Gilt',0,-.514,.56,.157,.014)
    # Keep the original moulding depths and respace the courses below the shelf.
    p.v = [(x,y,z*TABLE/1.08) for x,y,z in p.v]
    fire(p,0,.686,.469,.168)
    for side in SIDES:
        x = side*1.049
        for k,z,w,d,h,b in [('Verdant',TABLE-.004,.887,.897,.052,.011),
                            ('Gilt',.897,.86,.861,.014,.003),
                            ('Verdant',.909,.819,.825,.087,.014),
                            ('Bronze',.988,.857,.868,.025,.005),
                            ('Marble',1.008,.875,.895,.072,.011)]:
            p.box(k,x,-.03,z,w,d,h,b,.054)
        # Old wax runs and incomplete rings outside the living candle clusters.
        for j in range(2):
            cx,cy = x+side*(.173-.324*j),.351+.006*side-.007*j
            p.path('Wax',[(cx+(.037+.002*sin(7*a))*cos(a),cy+.033*sin(a),1.0806)
                          for a in [side*.62+u*.262 for u in range(19)]],
                   lambda t:.0028+.004*sin(pi*t)**2,6,ref=(0,0,1),depth=.45)
            p.ball('Wax',(cx+.059,cy+.018,1.08),(.012,.017,.003),8,4)
        p.path('Wax',spline([(x+.29*side,.365,1.08),(x+.274*side,.406,1.08),
                       (x+.269*side,.415,1.066),(x+.272*side,.417,1.035)],3),
               lambda t:.004+.007*(1-t),7,ref=(1,0,0))
        p.ball('Wax',(x+.272*side,.417,1.036),(.006,.006,.011),8,5)
    p.finish(out,39)


# The rear edge advances only 5 cm per course. This leaves 26 cm of going on
# the north approach without widening the original 3.0 by 2.1 m footprint.
TIERS = [(3.,2.1,0.), (2.5,1.79,-.105), (2.,1.48,-.21)]


def stairs(out):
    p = Part('Predella',(0,-113.50,BASE))
    for i,(w,d,y) in enumerate(TIERS):
        z = .18*i
        p.box('Verdant',0,y,z,w-.052,d-.048,.129,.009,.102)
        p.box('Gilt',0,y,z+.113,w-.028,d-.022,.012,.002,.107)
        p.box('Marble',0,y,z+.124,w,d,.056,.009,.118)
        # Brass threshold let into the pale tread, with returned corners.
        a,b = w/2-.058,d/2-.058
        p.path('Bronze',[(x,y+v,z+.179) for x,v in octrect(2*a,2*b,.093)],
               .008,ref=(0,0,1),loop=True,profile=[(-1,-1),(1,-1),(1,.36),(-1,.36)])
        for s in SIDES:
            for j in range(4-i):
                x = s*(.236+j*.315)
                p.panel('Gilt',y+d/2-.023,.006,[(x-.067,z+.062),(x,z+.093),
                                               (x+.067,z+.062),(x,z+.030)])
    p.finish(out)


def upholstery(p):
    # Filled rounded seat cushion with a double welt.
    p.loft('Scarlet',[[(u,v+.057,z) for u,v in rounded(w,d,r,6)] for z,w,d,r in
                   ((.356,.676,.517,.057),(.369,.721,.553,.058),(.391,.754,.584,.061),
                    (.42,.76,.592,.069),(.458,.746,.581,.077),(.479,.705,.545,.065),
                    (.488,.563,.42,.064),(.49,.305,.265,.047))])
    for z,w,d in ((.385,.751,.58),(.452,.755,.587)):
        p.path('Gilt',[(u,.057+v,z) for u,v in rounded(w,d,.075,7)],
               .0055,6,ref=(0,0,1),loop=True)

    # A slightly reclined upholstered back. Button dimples are in the surface,
    # followed by actual metal tacks. Both sides are closed into the wood.
    def tuck(x,z):
        a,b = (x/.147 + (z-.55)/.199),(x/.147 - (z-.55)/.199)
        d1,d2 = sin(pi*a*.5),sin(pi*b*.5)
        line = exp(-48*d1*d1)+exp(-48*d2*d2)
        return (-.146-.083*(z-.49) - .011*line - .021*exp(-11*(d1*d1+d2*d2))
                +.014*abs(d1*d2)-.019*(abs(x)/.358)**8)
    n = 48
    rings = []
    for j in range(73):
        z = .414+1.245*j/72
        w = .352-.016*((z-.95)/.71)**6
        pts = [(x,tuck(x,z),z) for x in [w*(2*i/n-1) for i in range(n+1)]]
        rings.append(pts+[(w,-.315,z),(-w,-.315,z)])
    p.loft('Wine',rings)
    for j in range(6):
        z = .55+.199*j
        for i in range(-2,3):
            if (i+j)%2:
                continue
            x = .147*i
            p.ball('Gilt',(x,tuck(x,z)+.011,z),(.016,.013,.016),10,5)
    for s in SIDES:
        p.path('Gilt',[(s*.345,-.166-.083*(z-.49),z) for z in (.452,1.65)],.008,8)
        for j in range(13):
            p.ball('Gilt',(s*.38,-.156-.084*j*.09,.533+j*.09),.008,7,4)


def throne(out):
    p = Part('Cathedra')
    # A joined and panelled wooden throne base. No change to the stone tiers.
    for k,z,w,d,h,b in [('Ebony',0,1.486,1.12,.069,.014),
                        ('Gilt',.064,1.445,1.093,.017,.004),
                        ('Walnut',.078,1.38,1.044,.178,.013),
                        ('Ebony',.251,1.451,1.09,.049,.009),
                        ('Gilt',.296,1.478,1.107,.014,.003),
                        ('Walnut',.307,1.489,1.121,.033,.006)]:
        p.box(k,0,-.018,z-PLINTH,w,d,h,b,.047)
    for s in SIDES:
        for x in (.22,.545):
            p.box('Ebony',s*x,.504,-.24,.209,.015,.127,.006)
            petal(p,'Gilt',(s*x-.091,.511,-.177),(s*x+.091,.511,-.177),.034,.009)
        p.box('Walnut',s*.674,-.02,-.267,.077,.94,.177,.01)
    for x in (-.395,.395):
        for y in (-.269,.277):
            p.box('Ebony',x,y,0,.161,.158,.07,.011)
            column(p,x,y,.067,.235,.055,'Walnut','Gilt',12)
            p.box('Walnut',x,y,.273,.16,.16,.086,.009)
        p.box('Walnut',x,0,.149,.065,.508,.102,.009)
    for y in (-.29,.305):
        p.box('Walnut',0,y,.177,.78,.063,.136,.01)
        for z in (.188,.267):
            p.box('Gilt',0,y+math.copysign(.032,y),z,.672,.009,.012,.002)
    p.box('Ebony',0,.016,.294,.967,.725,.066,.012)
    p.box('Gilt',0,.016,.326,.978,.733,.012,.003)
    p.box('Walnut',0,.016,.337,.948,.714,.042,.009)
    # Raised, padded footrest on two sleigh feet.
    for s in SIDES:
        p.box('Ebony',s*.235,.39,0,.073,.26,.066,.008)
    p.box('Walnut',0,.39,.045,.629,.281,.046,.007)
    p.box('Gilt',0,.39,.081,.633,.284,.013,.003)
    p.loft('Wine',[[(u,.39+v,z) for u,v in rounded(w,d,.036,4)] for z,w,d in
                   ((.093,.62,.272),(.116,.624,.275),(.134,.595,.244),(.141,.5,.2))])
    p.box('Walnut',0,-.351,.26,.924,.139,1.46,.018)
    p.box('Ebony',0,-.419,1.59,1.087,.149,.885,.013)
    for s in SIDES:
        x = s*.448
        # Pier, grip, carved knuckle and scroll brace.
        arm_start = len(p.v)
        column(p,x,.266,.36,.366,.052,'Walnut','Gilt',14)
        p.box('Ebony',x,-.016,.692,.15,.741,.077,.014)
        p.box('Gilt',x,-.01,.752,.157,.748,.014,.004)
        p.box('Walnut',x,-.015,.765,.161,.741,.056,.017)
        p.loft('Wine',[[(x+u,.015+v,z-.009*exp(-((v-.08)/.12)**2))
                 for u,v in rounded(w,d,.047,4)] for z,w,d in
                 ((.805,.141,.533),(.831,.151,.549),(.847,.132,.533),(.854,.103,.466))])
        # Splayed ivory-faced knuckles. The leaf stop reads end-on in the nave.
        p.path('Ivory',spline([(x,.299,.386),(x,.319,.516),(x,.335,.662),
                       (x,.388,.75),(x,.375,.811)],4),
               lambda t:.035+.032*t,10,ref=(1,0,0))
        p.ball('Gilt',(x,.418,.778),(.085,.048,.083),14,9)
        p.ball('Verdant',(x,.451,.778),(.054,.031,.052))
        p.path('Walnut',spline([(x,.24,.426),(x,.153,.583),(x,.005,.66),
                                  (x,-.15,.589),(x,-.25,.429)]),.044,10,ref=(1,0,0))
        p.path('Gilt',spline([(x+s*.04,.24,.426),(x+s*.04,.153,.583),
                               (x+s*.04,.005,.66),(x+s*.04,-.15,.589),
                               (x+s*.04,-.25,.429)]),.007,6,ref=(1,0,0))
        # Splay both arms towards the nave, leaving the tenons above the two
        # front legs. The lower brace, hand pad and knuckle share the same rake.
        for j in range(arm_start,len(p.v)):
            a,b,c = p.v[j]
            spread = .145*min(1,max(0,(b+.252)/.65))*min(1,max(0,(c-.39)/.305))
            p.v[j] = (a+s*spread,b,c)
        p.box('Walnut',x,-.29,.345,.148,.186,2.064,.013)
        p.path('Walnut',[(s*.375,-.215,.39),(s*.375,-.321,1.703)],.061,profile=RIB)
        column(p,s*.489,-.206,.827,1.569,.044,'Walnut','Gilt',14)
        p.box('Gilt',x,-.294,1.657,.171,.226,.027,.006)
    # The bolection moulding overlaps the upholstered panel.
    p.box('Walnut',0,-.263,1.629,.877,.147,.09,.016)
    p.box('Gilt',0,-.193,1.662,.772,.023,.021,.004)
    upholstery(p)
    p.finish(out,40)


def pinnacle(p,x,y,z,h,r,k='Ivory',trim='Gilt',carve=True):
    """Octagonal gablet house with crocketed spire, seated on a coping stone."""
    p.lathe(k,x,y,z,[(v*h,f*r) for v,f in
        ((0,1.02),(.033,1.16),(.058,1.16),(.085,.90),(.275,.87),(.297,1.08),
         (.332,1.07),(.35,.85),(.389,.81),(.89,.105),(.909,.235),(.928,.245),(.998,.025))],
         8,pi/8)
    p.lathe(trim,x,y,z,[(.309*h,1.106*r),(.33*h,1.106*r)],8,pi/8)
    if not carve:
        return
    for a in circle(4):
        v = V((sin(a),cos(a),0))
        u = V((cos(a),-sin(a),0))
        c = V((x,y,z))
        p.path(k,[c+u*(r*t)+v*(r*.82)+V((0,0,h*s))
                  for t,s in ((-.438,.19),(0,.295),(.438,.19))],r*.103,5,ref=v)
        for i in range(3):
            t = .4+i*.139
            base = c+v*((.65-i*.19)*r)+V((0,0,t*h))
            petal(p,k,base,base+v*.54*r+V((0,0,.084*h)),.154*r,.147*r,v,3)


def baldachin(out):
    p = Part('Aureole')
    p.panel('Ebony',-.368,.164,[(-.54,1.62),(-.54,2.053)]+
            [(x,z) for x,_,z in arch(0,0,2.075,.54,.88,16)]+[(.54,1.62)])
    p.panel('Walnut',-.265,.061,[(-.474,1.72)]+
            [(x,z) for x,_,z in arch(0,0,2.104,.474,.727,15)]+[(.474,1.72)])
    for k,y,w,h,b in [('Walnut',-.28,.555,.875,.079),('Gilt',-.206,.508,.809,.016),
                      ('Gilt',-.227,.458,.715,.009)]:
        p.path(k,[(-w,y,1.69)]+arch(0,y,2.087,w,h,17)+[(w,y,1.69)],
               b,profile=RIB if k=='Walnut' else None)
    # A trefoil crown grows from the headrest. The flame belongs to the mensa.
    p.panel('Wine',-.207,.079,[(-.350,1.624)]+
            [(x,z) for x,_,z in arch(0,0,1.857,.35,.573,13)]+[(.350,1.624)])
    p.path('Gilt',[(-.355,-.177,1.667)]+arch(0,-.177,1.857,.355,.576,16)+
           [(.355,-.177,1.667)],.019,8)
    for j in (-1,0,1):
        petal(p,'Bronze',(j*.08,-.172,1.744),(j*.229,-.172,2.29-.3*abs(j)),.055,.04)
        petal(p,'Gilt',(j*.08,-.144,1.783),(j*.203,-.144,2.225-.276*abs(j)),.016,.013)
    for side in SIDES:
        p.box('Ebony',side*.521,-.348,.84,.265,.121,1.34,.024)
    for s in SIDES:
        p.box('Ebony',s*.58,-.345,.012,.177,.206,.208,.015)
        column(p,s*.58,-.347,.205,2.104,.067,'Walnut','Gilt',14)
        pinnacle(p,s*.58,-.347,2.30,.691,.116,'Walnut','Gilt',False)
        # Cantilever brackets hold up the projecting ends of the pierced fan.
        for yy in (-.32,-.19):
            p.path('Walnut',spline([(s*.586,yy,1.796),(s*.65,yy+.012,2.165),
                     (s*.801,yy+.08,2.354),(s*1.067,yy+.257,2.477)]),.053,profile=RIB)
        p.path('Gilt',spline([(s*.6,-.149,1.852),(s*.665,-.116,2.16),
               (s*.817,-.04,2.312),(s*1.08,.108,2.454)]),.012)
        p.path('Walnut',[(s*.585,-.372,2.222),(s*.567,-.092,2.385),
                          (s*.442,.098,2.785)],.056,profile=RIB)
    p.finish(out)
    p = Part('FanVault')
    # The outer arc projects into the room. Each pointed opening has a separate
    # soffit, two return curves and an open trefoil. Nothing is alpha-masked.
    def fan(q,t):
        a = math.radians(68)*q
        radius = ease(.571,1.236+.082*(1-q*q),t)
        return V((sin(a)*radius, -.284+.541*t-.074*t*t, 1.912+cos(a)*radius))
    # A solid, splayed oak soffit silhouettes the lower fan against the window.
    # The upper row of leaf openings is genuinely pierced.
    p.loft('Ebony',[[fan(j/24,t)+V((0,dy,0)) for t,dy in
                     ((-.05,-.06),(.49,-.06),(.49,.006),(-.05,.006))]
                    for j in range(-24,25)])
    for j in range(-5,6):
        q = j/5
        line = [fan(q,t/7) for t in range(8)]
        p.path('Walnut',line,.064 if j%5==0 else .036,profile=RIB)
        p.path('Gilt',[v+V((0,.031,0)) for v in line],.009,6)
        # Drops under the moulded lintel and small fleurons over it.
        u = fan(q,1)
        length = .201 if j==0 else (.182 if j%2==0 else .131)
        pinnacle(p,*u,length,.052,'Walnut','BrightGold',False)
        p.ball('Gilt',u,(.045,.047,.059),9,5)
    for t,r in ((.07,.055),(.46,.041),(1,.071)):
        arc = [fan(j/30,t) for j in range(-30,31)]
        p.path('Walnut',arc,r,profile=RIB)
        p.path('Gilt',[u+V((0,r,0)) for u in arc],.014,6)
    for j in range(-5,5):
        q = (j+.5)/5
        def point(v,t):
            return fan(q+.1*v,t)
        for s in SIDES:
            pp = [point(s*u,t) for u,t in
                     ((1,.54),(.94,.67),(.79,.783),(.53,.859),(.22,.941),(0,1.106))]
            p.path('Walnut',pp,.036,profile=RIB)
            p.path('Gilt',[v+V((0,.028,0)) for v in pp],.008,6)
            p.path('Gilt',[point(s*u,t) for u,t in
                   ((.965,.425),(.608,.371),(.265,.283),(.091,.149),(0,.058))],.012,6)
        p.path('Gilt',[point(.5*cos(a)*(1-.19*sin(3*a)),.637+.131*sin(a)*(1-.19*sin(3*a)))
                        for a in circle(24)],.011,6,loop=True)
        petal(p,'Gilt',point(0,.779),point(0,1.03),.028,.019)
        p.ball('Gilt',point(0,1.105),.031,8,5)
    p.finish(out,45)


SCREEN = (0,-115.211,8)


def reredos(out):
    p = Part('ReredosStone',SCREEN)
    p.box('Basalt',0,0,.002,10.156,.404,4.085,.015)
    for k,z,w,d,h,b in [
        ('Verdant',0,10.33,.531,.235,.021),('Ivory',.234,10.28,.505,.093,.011),
        ('Verdant',1.059,10.286,.525,.144,.012),('Marble',1.197,10.291,.534,.078,.013),
        ('Gilt',1.27,10.22,.473,.021,.004),('Ivory',1.287,10.171,.441,.238,.01),
        ('Marble',1.522,10.22,.488,.103,.014),('Gilt',1.613,10.19,.462,.025,.005),
        ('Ivory',4.041,10.289,.486,.092,.012),('Verdant',4.13,10.319,.529,.093,.015),
        ('Gilt',4.22,10.349,.538,.022,.004),('Marble',4.241,10.372,.557,.091,.014)]:
        p.box(k,0,0,z,w,d,h,b)
    for j in range(-3,4):
        x = j*1.44
        p.box('Ivory' if abs(j)<=1 else 'Verdant',x,.213,1.625,1.393,.045,2.431,.012)
        p.box('Verdant',x,-.209,.334,1.398,.037,.728,.012)
        p.box('Ivory',x,-.208,1.629,1.393,.04,2.433,.01)
        p.box('Marble',x,-.226,.42,1.08,.034,.562,.017,.061)
        p.box('Basalt',x,-.244,.464,1.002,.017,.472,.007,.045)
        for side in SIDES:
            p.panel('Verdant',.224*side,.012,
                    [(x-.364,1.407),(x,1.297),(x+.364,1.407),(x,1.51)])
    # Taller pairs flank the central screen. The outer pinnacles stop
    # below the two candle chandeliers at z = 13.39 m.
    for i in range(4):
        for s in SIDES:
            x = s*(.72+1.44*i)
            p.box('Verdant',x,.011,0,.266,.554,1.568,.013,.042)
            p.box('Marble',x,.011,.16,.301,.558,.149,.012)
            p.box('Ivory',x,.007,1.618,.185,.507,2.49,.011,.029)
            p.box('Marble',x,.02,1.505,.252,.528,.166,.013)
            column(p,x,.289,1.654,2.383,.073,'Marble','Gilt',10)
            p.box('Marble',x,.031,3.982,.243,.532,.13,.016)
            if i==0:
                continue
            p.box('Ivory',x,.04,4.272,.331,.448,.18,.012,.05)
            pinnacle(p,x,.047,4.442,(.0,1.246,1.192,.792)[i],.168,
                     'Marble','Gilt',i<3)
            for side in SIDES:
                pinnacle(p,x+side*.159,.179,4.319,(.557,.932,.631,.418)[i],
                         .055,'Ivory','Gilt',False)
    p.finish(out)
    p = Part('ReredosTracery',SCREEN)
    for side in (1,-1):
        for j in range(-3,4):
            x = j*1.44
            def band(k,y,w,h,b,z0=1.617):
                sy = side*y
                p.path(k,[(x-w,sy,z0)]+arch(x,sy,2.929,w,h,12)+[(x+w,sy,z0)],
                       b,ref=(0,side,0),profile=RIB if side==1 and b>.04 else None,n=6)
            if side<0:
                # Restrained reverse face directly above the hiding place.
                band('Verdant',.233,.54,.91,.044)
                band('Gilt',.24,.461,.792,.009)
                foil(p,'Verdant',x,-.237,2.791,.386,.023,4,32,1.45)
                for a in circle(4):
                    petal(p,'Ivory',(x,-.222,2.791),
                          (x+.365*cos(a),-.226,2.791+.532*sin(a)),.102,.046,(0,-1,0))
                p.ball('Gilt',(x,-.26,2.791),(.065,.024,.065),10,5)
                continue
            if abs(j)<=1:
                # Quiet light stone behind the dark wood. Leave the window clear.
                if j:
                    band('Marble',.259,.525,.962,.036)
                    band('Ivory',.241,.432,.833,.016)
                continue
            band('Marble',.284,.541,1.016,.064)
            band('Gilt',.263,.464,.897,.012)
            cap = arch(x,.254,2.929,.44,.843,12)
            p.panel('Basalt',.247,.027,[(x-.44,1.686)]+
                    [(u,w) for u,_,w in cap]+[(x+.44,1.686)])
            for s in SIDES:
                cx = x+s*.219
                p.path('Ivory',[(cx-.21,.279,1.62)]+arch(cx,.279,2.714,.21,.448,8)
                      +[(cx+.21,.279,1.62)],.031,7)
                p.path('Gilt',[(cx-.16,.265,1.738)]+arch(cx,.265,2.703,.16,.331,7)
                      +[(cx+.16,.265,1.738)],.009,6)
                petal(p,'Verdant',(cx,.263,1.714),(cx,.263,2.903),.137,.062)
                petal(p,'Ivory',(cx,.31,2.051),(cx,.296,2.766),.043,.018)
            p.hoop('Ivory',x,.286,3.35,.226,.027,28,7)
            foil(p,'Gilt',x,.269,3.35,.145,.014,4,24)
            p.ball('Ivory',(x,.28,3.35),(.071,.045,.071),10,6)
            # Pierced gables rather than solid triangles against the lower lights.
            if abs(j)==2:
                continue
            high = .652
            for s in SIDES:
                line = [(x+s*v,.161,4.316+u*high) for v,u in
                        ((.636,0),(.498,.142),(.337,.248),(.172,.445),(.053,.728),(0,1))]
                p.path('Ivory',line,.041,profile=RIB)
                p.path('Gilt',[(a,.209,b) for a,_,b in line],.009,6)
            foil(p,'Ivory',x,.163,4.306+.201*high,.16,.026,3,24,high*1.25)
            pinnacle(p,x,.16,4.287+high,.254,.051,'Gilt','Gilt',False)
    p.finish(out,45)


STATUE_X = 2.88
STATUE_Y = -114.128
TOES = .624


def twin(out,p,angle):
    p.finish(out,angle)
    twin = out[-1].copy()
    twin.name = p.name.replace('East','West')
    twin.location.x = -STATUE_X
    twin.rotation_euler.z *= -1
    if 'Supplicant' in twin.name:
        twin.rotation_euler.z -= .14
    bpy.context.scene.collection.objects.link(twin)
    out.append(twin)


def pedestal(out):
    p = Part('EastPedestal',(STATUE_X,STATUE_Y,BASE))
    for k,levels in (
        ('Verdant',[(0,.623),(.021,.639),(.093,.639),(.119,.605),(.134,.576)]),
        ('Marble',[(.128,.575),(.137,.587),(.168,.587),(.188,.527),(.206,.515)]),
        ('Verdant',[(.195,.512),(.232,.478),(.425,.478),(.448,.511),(.463,.513)]),
        ('Gilt',[(.207,.515),(.219,.513),(.224,.50)]),
        ('Gilt',[(.439,.514),(.452,.516)]),
        ('Marble',[(.451,.51),(.471,.527),(.504,.562),(.512,.588),(.571,.588),(.584,.571)]),
        ('Ivory',[(.580,.539),(.605,.522),(TOES,.498)])):
        p.lathe(k,0,0,0,levels,8,pi/8)
    for a in circle(8):
        u = V((sin(a),cos(a),0))
        v = V((cos(a),-sin(a),0))
        c = u*.441+V((0,0,.329))
        p.path('Gilt',[c+v*x+V((0,0,z)) for x,z in
                      ((-.152,0),(0,.094),(.152,0),(0,-.094))],.011,6,ref=u,loop=True)
        petal(p,'Ivory',c-V((0,0,.071)),c+V((0,0,.071)),.044,.022,u,5)
    twin(out,p,39)


def vestments(p):
    # Elliptical sections follow a shifted hip, a turned knee and a slight bow.
    # Folds have different wavelengths and converge at the belt.
    profile = spline([(0,.431,.359,.012),(.028,.443,.370,.012),(.112,.419,.346,.01),
        (.397,.353,.293,.004),(.69,.308,.259,.013),(.953,.291,.215,-.006),
        (1.225,.279,.201,-.018),(1.319,.245,.185,-.029),
        (1.47,.271,.200,-.017),(1.729,.321,.215,-.011),
        (1.825,.299,.195,-.016),(1.893,.193,.137,-.018),(1.956,.103,.084,.032)],3)
    rings = []
    for z,w,d,cy in profile:
        ring = []
        for a in circle(72):
            t = max(0,1-z/1.38)
            phi = a+.149*t*sin(3*a+.8)+.087*sin(3.4*z+.4)+.12*t
            f = (.52*cos(12*phi+.47)+.29*cos(7*phi-.89)+.175*cos(21*phi)
                 +.17*sin(15*phi-.98))
            # Broad flutes pool over a slightly advanced foot. Narrow secondary
            # cuts tighten the shadow between each pair of raised ridges.
            relief = ((.035+.067*t)*f - .049*t*exp(-((sin(6*phi+1.72))/.37)**2)
                     + .021*t*cos(8*phi+z*3.71))
            knee = exp(-((z-.61)**2/.062+(sin(a)+.427)**2/.064))
            x = (w+relief)*sin(a)+.025*sin(z*2.45)
            y = (d+relief+.06*knee)*cos(a)+cy
            height = z+.029*(sin(5*a+.4)+1)*max(0,1-z/.49)
            if z<.001:
                height=-.008
            ring.append((x,y,height))
        rings.append(ring)
    p.loft('Statuary',rings)
    # Carved turned hem follows the actual flutes rather than a level circle.
    p.path('Statuary',rings[4],.009,6,ref=(0,0,1),loop=True)
    # A single shoulder mantle. Three broad folds change depth from collarbone
    # to sternum. The return lies inside the gown; there are no nested tubes.
    shroud = []
    courses = [
        # radius in X/Y, shoulder height, drop on the chest
        (.253,.162,1.769,.346),(.355,.233,1.796,.396),(.394,.255,1.801,.401),
        (.405,.275,1.810,.399),(.413,.281,1.827,.386),(.418,.284,1.848,.373),
        (.413,.271,1.863,.334),(.402,.244,1.875,.298),(.391,.254,1.888,.294),
        (.369,.282,1.902,.288),(.350,.302,1.918,.27),(.319,.290,1.937,.23),
        (.302,.255,1.949,.208),(.297,.264,1.959,.205),(.286,.28,1.976,.193),
        (.257,.265,1.991,.174),(.229,.203,2.003,.144),(.189,.153,2.007,.086)]
    for j,(w,r,z0,drop) in enumerate(courses):
        ring=[]
        for a in circle(52):
            front=max(cos(a),0)
            side=sin(a)
            skew=.028*side*front*sin(.48*j+.5)
            flute=(.016*sin(7*a+.19*j)+.009*sin(11*a-.12*j))*side**2
            z=z0-drop*front**3.25+.043*skew+.027*side*front
            ring.append(((w+flute)*side,(r+flute+skew)*cos(a)-.021,z))
        shroud.append(ring)
    p.loft('Statuary',shroud)
    # Broad neck ending behind the jaw, embedded in the folded collar.
    p.loft('Statuary',[[(w*sin(a),cy+r*cos(a),z+.017*cos(a)) for a in circle(32)]
             for z,w,r,cy in spline([(1.825,.138,.122,.03),(1.923,.113,.109,.05),
                      (2.01,.093,.093,.076),(2.069,.094,.091,.084),(2.128,.111,.106,.102)],2)])
    # A twisted cincture, cut into the stone around the waist. The knot splits
    # into two unequal pendant ends with cut tassels. Recesses catch side light.
    for offset in (0,pi):
        line = []
        for a in circle(56):
            turn = 10*a+offset
            line.append(((.313+.007*sin(turn))*sin(a)-.005,
                         (.228+.007*sin(turn))*cos(a)-.007,
                         1.277-.107*max(0,cos(a))**5+.009*cos(turn)))
        p.path('Statuary',line,.0115,6,ref=(0,0,1),loop=True)
    p.ball('Statuary',(0,.211,1.173),(.056,.048,.047),11,6)
    for side in SIDES:
        z = .629+.072*side
        end = (.097*side,.298,z)
        p.path('Statuary',spline([(0,.224,1.181),(.056*side,.248,1.091),
                   (.078*side,.248,.915),end],5),.016,7)
        p.lathe('Statuary',end[0],end[1],z,[(-.155,.041),(-.149,.044),(-.126,.04),
                (-.052,.025),(-.041,.019),(-.028,.031),(-.021,.032),(.012,.017)],10)
        p.lathe('Gilt',end[0],end[1],z,[(-.053,.027),(-.04,.027)],10)


def devotional_head(p):
    """A continuous stone face with undercut details. X/Y/Z relative to neck pivot."""
    # Rows follow the seam of the lips, alar bases and closed lids. The sides
    # wrap behind the jaw to join a curved nape, all on the same closed shell.
    profile=[
        (1.982,.031,.148,.039),(1.991,.055,.152,.068),(2.005,.073,.153,.09),
        (2.024,.087,.151,.10),(2.048,.104,.143,.105),(2.078,.114,.141,.116),
        (2.119,.127,.141,.119),(2.152,.134,.14,.122),(2.185,.136,.141,.122),
        (2.214,.137,.143,.128),(2.243,.14,.141,.136),(2.289,.144,.134,.139),
        (2.326,.14,.123,.135),(2.365,.122,.112,.122),(2.399,.086,.103,.089),
        (2.415,.049,.102,.049),(2.422,.021,.101,.022)]
    def form(z):
        for i,(b,c) in enumerate(zip(profile,profile[1:])):
            if z<=c[0]:
                a=profile[max(0,i-1)]
                d=profile[min(i+2,len(profile)-1)]
                h=c[0]-b[0]
                t=(z-b[0])/h
                return [ease(b[j],c[j],t*t*(3-2*t))+h*t*(1-t)*(
                        (1-t)*(c[j]-a[j])/(c[0]-a[0])-t*(d[j]-b[j])/(d[0]-b[0]))
                        for j in range(1,4)]
        return profile[-1][1:]
    def g(x):
        return exp(-x*x)
    def sculpt(x,z):
        u=abs(x)
        # Shallow asymmetry in the arc of the lips and in the two orbits.
        lip_line=2.078+.0027*g(u/.011)-.0014*g((u-.026)/.013)+.011*x
        eye_line=2.186+.0065*((u-.057)/.04)**2+.064*(u-.057)+.011*x
        mouth=g((u/.049)**2)
        lid=g(((u-.057)/.04)**2)
        z+=mouth*g((z-2.078)/.024)*(lip_line-2.078)+lid*g((z-2.186)/.022)*(eye_line-2.186)
        w,cy,d=form(z)
        y=cy+d*sqrt(max(0,1-(x/w)**2))
        def at(cx,cz,r,h):
            return g((u-cx)/r)*g((z-cz)/h)
        # Mandible, chin pad, lower lip hollow, malar plane and temples.
        y+=.012*at(.02,2.021,.049,.019)-.007*at(.011,2.048,.044,.009)
        y+=.015*at(.082,2.151,.042,.039)-.007*at(.087,2.094,.028,.039)
        y-=.007*at(.124,2.205,.032,.038)
        y+=.008*at(.033,2.086,.036,.034)-.005*at(.049,2.077,.009,.008)
        # Eyelid rolls over the orbit and meets a shallow recessed lash line.
        y+=.018*at(.045,2.227+.006*sin(32*u),.056,.018)
        y-=.021*at(.058,2.196,.049,.025)
        v=z-eye_line
        y+=lid*(.018*g((v-.008)/.012)+.007*g((v+.008)/.008)
                -.007*g((v-.022)/.004)-.009*g(v/.0026))
        y-=.006*at(.021,2.188,.008,.008)
        # Keel, tip, alar wings, undercuts and the division between the nares.
        y+=.038*at(0,2.168,.018,.066)+.035*at(0,2.132,.022,.018)
        y+=.023*at(.024,2.126,.011,.011)-.005*at(.036,2.124,.005,.014)
        y-=.016*at(.018,2.119+.004*g((u-.022)/.008),.008,.0034)
        y+=.011*at(0,2.115,.007,.009)
        y+=.004*at(.009,2.102,.004,.009)-.003*at(0,2.103,.005,.009)
        # Paired peaks and a heavier lower lip. The seam is a recess in stone.
        v=z-lip_line
        y+=mouth*((.012+.004*g((u-.012)/.009))*g((v-.007)/.008)
                 +.015*g((v+.008)/.01)-.009*g(v/.0028))
        # Soften the lateral jaw angle and draw it up behind the chin.
        z+=.042*min(1,(u/max(.015,w))**3)*g((z-2.009)/.048)
        return (x,y-.109,z-2.122)
    levels=[1.982,1.991,2.002,2.014,2.025,2.035,2.045,2.052,2.058,
        2.063,2.068,2.072,2.075,2.077,2.078,2.08,2.083,2.086,2.09,2.094,2.099,
        2.105,2.111,2.115,2.118,2.12,2.122,2.124,2.128,2.133,2.138,2.144,
        2.151,2.158,2.166,2.173,2.178,2.182,2.184,2.186,2.188,2.19,2.193,
        2.198,2.202,2.206,2.21,2.215,2.222,2.23,2.239,2.25,2.264,2.28,
        2.302,2.324,2.344,2.363,2.38,2.397,2.412,2.422]
    rings=[]
    for z in levels:
        w,cy,d=form(z)
        row=[sculpt(w*(.58*t+.42*t**3),z) for t in (j/29 for j in range(-29,30))]
        # Temple tangent and rear skull are distant from the camera.
        for a in [i*pi/10 for i in range(1,10)]:
            row.append((w*cos(a),cy-d*sin(a)-.109,
                        z-2.122+.042*g((z-2.009)/.048)))
        rings.append(row)
    p.loft('Statuary',rings)


def hood(p):
    # The hood is one continuous stone shell. Rings turn back into a recessed
    # vault, so the aperture has an underside and a real overhanging brow.
    profile = [
        (-.197,.052,.109,2.185),(-.169,.136,.217,2.177),(-.112,.196,.291,2.185),
        (-.01,.226,.323,2.197),(.087,.236,.326,2.205),(.177,.233,.309,2.208),
        (.264,.218,.282,2.207),(.322,.203,.254,2.196),(.341,.198,.25,2.193),
        (.346,.188,.242,2.193),(.338,.175,.23,2.193),(.319,.166,.223,2.19),
        (.267,.161,.22,2.191),(.193,.14,.19,2.19),(.132,.105,.154,2.181),(.091,.058,.086,2.171)]
    rings = []
    for i,(y,w,h,z) in enumerate(profile):
        ring = []
        for a in circle(48):
            low = max(-cos(a),0)
            peak = max(cos(a),0)
            fold = (.013*sin(5*a+.48*y)+.009*cos(9*a-.9))*low
            ring.append(((w+fold+.03*low)*sin(a)*(1-.18*peak**3),
                y+.056*cos(a)-.038*sin(a)**2+.012*sin(4*a+.2),
                z+h*cos(a)+.04*peak**10-.065*low**3+.019*sin(a)))
        rings.append(ring)
    p.loft('Statuary',rings)
    p.path('Statuary',rings[7],.012,6,loop=True)
    # The nape is tucked below the mantle. A folded liner returns into the
    # hood behind the temples, leaving the lower jaw and throat unobstructed.
    p.hoop('Gilt',0,-.194,2.204,.354,.0165,48,8)
    p.hoop('Gilt',0,-.194,2.204,.39,.0075,48,6)
    for a in circle(12):
        petal(p,'Gilt',(.346*cos(a),-.194,2.204+.346*sin(a)),
              (.418*cos(a),-.194,2.204+.418*sin(a)),.023,.014,n=4)
    p.lathe('Gilt',0,-.194,1.77,[(0,.042),(.138,.027),(.196,.023)],10)


def sleeve(p,s):
    """One sleeve from the covered shoulder, around the elbow, and back
    through the cuff. The extended outer folds hang below the elbow."""
    rows=[]
    # x y z turn width depth fold weight
    stations=[(.228,-.027,1.873,-.19,.058,.067,.09),
              (.275,-.008,1.832,-.14,.105,.102,.23),
              (.294,.012,1.785,-.085,.129,.127,.51),
              (.312,.022,1.726,-.03,.138,.138,.81),
              (.336,.026,1.663,0,.146,.148,.95),
              (.347,.029,1.586,0,.145,.152,1)]
    # Bend in the vertical plane from elbow towards the palms.
    def center(a):
        r=.179
        return (.352-.594*r*(1-cos(a)),.032+.805*r*(1-cos(a)),1.516-r*sin(a))
    bends=22
    for i in range(bends+1):
        t=i/bends
        a=2.39*t
        # Gather the underside with the crook. The outside of the upper
        # arm is full; the flattened taper starts just beyond the elbow.
        turn=exp(-((t-.57)/.225)**2)
        stations.append((*center(a),a,.139-.022*t-.011*turn,.146-.04*t+.006*turn,1.0))
    forearm=len(stations)-1
    end=V(center(2.39))
    direction=V((-.594*sin(2.39),.805*sin(2.39),-cos(2.39)))
    # Outside, turned edge and hollow return, measured along the forearm.
    for dist,w,h,amt in [(.019,.116,.106,1),(.042,.113,.106,1),(.065,.112,.104,.97),
            (.089,.112,.101,.91),(.133,.101,.093,.76),
            (.147,.098,.092,.64),(.153,.104,.097,.56),(.165,.105,.097,.56),
            (.172,.097,.089,.56),(.177,.097,.089,.58),(.181,.104,.096,.57),
            (.19,.104,.096,.56),(.196,.101,.093,.55),(.199,.094,.087,.50),
            (.198,.086,.08,.49),(.19,.083,.077,.47),(.16,.08,.076,.52),
            (.111,.076,.072,.49),(.075,.059,.06,.24)]:
        stations.append((*(end+(dist+.012*s*min(1.,dist/.155))*direction),2.39,w,h,amt))
    for j,(x,y,z,a,w,h,amp) in enumerate(stations):
        row=[]
        # A continuous pattern coordinate follows the upper arm, the bend,
        # then the length of the forearm. The rolled hem doubles back inside.
        shaft=max(0.,(V((x,y,z))-end).dot(direction)) if j>forearm else 0.
        track= a if j>=6 else -(z-1.516)*4.3
        track+=shaft*5.65
        flare=max(0.,min(1.,(track-1.76)/1.39))
        flare=flare*flare*(3-2*flare)
        for phase in circle(44):
            outward=cos(phase)
            inward=sin(phase)
            low=.5*(1-inward)
            theta=phase+.157*track+.19*low+.078*sin(2*phase+.53*track)
            # Long folds are dragged diagonally towards the wrist. Vary the
            # section between the triceps, hanging bag and close inner lining.
            corr=amp*(.012*cos(5*theta+.16*s)+.007*sin(8*theta+.3)-
                   .012*exp(-(sin(3*theta+.37)/.37)**2))
            side=max(0.,outward)
            crook=(.66*side+.47*max(0.,inward))**1.45
            # Three unequal pinched folds fan from the inside seam. Each
            # has a plump upstream lip, a tucked valley and a shallow return.
            bias=.071*s+.16*sin(phase+.33*s)
            squeeze=0.
            for cut,slope,depth,width in ((.46,.72,.027,.154),
                                           (1.31,.26,.033,.169),
                                           (2.09,-.52,.029,.145)):
                d=(track-cut-slope*inward-bias)/width
                squeeze+=depth*(.78*exp(-((d+1.15)/.94)**2)-exp(-(d/.77)**2)
                               +.39*exp(-((d-1.16)/1.31)**2))
            corr+=crook*squeeze
            # The two long diagonal tucks share a pinch near the inner seam.
            # Their ends splay down over the outward-facing side of the elbow.
            spread=max(0.,.82*outward-.52*inward)**1.55
            for q,d in ((track-.89-.79*inward+.054*s,.023),
                        (track-1.56+.51*inward-.076*s,.018)):
                corr+=d*spread*(.86*exp(-((q+.186)/.181)**2)
                                -exp(-(q/.139)**2)+.31*exp(-((q-.23)/.21)**2))
            # Sweeping tension lines cross the outside face. Break up the
            # elbow outline with an offset triangular hanging fold and a V cut.
            hang=exp(-((track-1.38)/.97)**2)
            sweep=phase-.01-.48*sin(track+.29)
            corr+=hang*.016*exp(-((2*sin(sweep/2))/.29)**2)
            ridge=math.atan2(sin(phase+.57-.39*sin(track*1.85)),
                             cos(phase+.57-.39*sin(track*1.85)))
            corr+=hang*(.026*exp(-(ridge/.273)**2)-.021*exp(-((ridge-.346)/.213)**2))
            # A long shallow ridge over the triceps dies into the outer pleat.
            outer=2*sin((phase+.23+.37*track)/2)
            corr+=exp(-((track+.02)/.87)**2)*(.021*exp(-(outer/.32)**2)
                           -.016*exp(-((outer+.35)/.24)**2))
            tension=(track-1.72+.635*outward+.15*s)
            corr-=low**3*.022*exp(-(tension/.19)**2)
            corr+=low**3*.019*exp(-((tension-.29)/.27)**2)
            # Tension across the front of the forearm relaxes at the cuff.
            pull=track-2.52-.335*inward+.035*s
            front=max(0.,.8*outward-.56*inward)
            if j<=forearm+5:
                corr+=front*amp*(.026*exp(-((pull+.208)/.189)**2)
                             -.023*exp(-(pull/.124)**2)+.018*exp(-((pull-.18)/.146)**2))
                # A second shallower crease catches the hanging drape beyond
                # the elbow. Keep a clean radius where the lining folds back.
                tuck=track-1.98-.32*inward+.125*s
                corr+=front*hang*(.018*exp(-((tuck+.17)/.19)**2)
                                  -.021*exp(-(tuck/.132)**2))
            # Leave clearance at the inner bend; the compressions must not
            # reverse the surface normal when the arm changes direction.
            u=(w+corr)*outward
            v=(h+corr)*inward
            if v>.129 and j<=forearm:
                v=.129+.03*math.tanh((v-.129)/.03)
            drop=(.136*exp(-((track-1.50-.21*outward)/.82)**2)+.013)*low**2*amp
            drop+=low**3*hang*(.031*sin(phase*3+track*.45+.33*s)-.012*outward)
            # Offset and turn the cuffs with the unequal roots of the hands.
            radial=x+.805*u-.594*v*cos(a)+.017*flare
            depth=y+.594*u+.805*v*cos(a)+flare*(.003+.006*s)
            height=z+v*sin(a)-drop+flare*.003*s
            row.append(V((s*radial,depth,height)))
        rows.append(row)
    # Ease the oblique cuts in the crook, leaving the crisp relief of the
    # rolled edge and its hollow return untouched.
    eased=list(rows)
    for i in range(2,forearm+2):
        row=rows[i]
        eased[i]=[q*.58+(rows[i-1][j]+rows[i+1][j])*.105+
                  (row[j-1]+row[(j+1)%len(row)])*.105 for j,q in enumerate(row)]
    p.loft('Statuary',eased)


def prayer_plane(z,y):
    # Shared sweep of the contact surface. The fingertips turn back towards the
    # face, while the tucked thumbs and the heels carry a slight opposite cant.
    # A slight turn of the paired palms reveals the finger cascade from
    # the nave. Let that turn die out completely before the original cuffs.
    f=max(0.,min(1.,(z-1.569)/.153))
    cant=f*f*(3-2*f)
    return (.0082*sin((z-1.737)*14.4)+(.066+.288*cant)*(y-.464)
            -.0042*exp(-((z-1.773)/.036)**2)+.004*cant*max(0.,(z-1.752)/.14))


def pad(s,x,y,z,gap=.00035):
    # Round the edge of the pressure plane without crossing the other hand.
    d=x-gap
    return (prayer_plane(z,y)+s*(gap+.5*(d+sqrt(d*d+.00000225))),y,z)


def hands(p,s):
    """The wrist, palm, webs and four fingers share edges. The opposing
    thumb has a broad thenar root inserted beside the radial wrist."""
    rings=[]
    # Webs share edges with adjacent fingers. Carve the small recesses in
    # these surfaces instead of drawing seams or attaching separate knuckles.
    divisions=6
    span=4*divisions
    ring=2*(span+1)
    if 'Ivory' not in p.labels:
        p.labels.append('Ivory')
    stone=p.labels.index('Statuary')
    warm=p.labels.index('Ivory')
    section=[
        (.153,.325,1.436,.061,.069,.002),(.129,.358,1.485,.056,.065,.003),
        (.108,.389,1.526,.051,.059,.004),(.089,.416,1.565,.043,.053,.005),
        (.079,.429,1.584,.039,.051,.006),(.068,.439,1.602,.037,.051,.007),
        (.06,.445,1.615,.037,.051,.008),(.052,.451,1.632,.041,.056,.008),
        (.043,.457,1.657,.043,.062,.008),(.04,.464,1.681,.039,.066,.009),
        (.038,.47,1.708,.035,.067,.009),(.038,.473,1.73,.031,.067,.010),
        (.038,.474,1.744,.027,.067,.011),(.037,.475,1.755,.023,.067,.011)]
    for j in [0,1,2,3,4,5,6]+[6.5+n*.5 for n in range(14)]:
        lo=int(j)
        cx,cy,z,w,h,skew=[ease(a,b,j-lo) for a,b in
                         zip(section[lo],section[min(lo+1,len(section)-1)])]
        row=[]
        for sign in (1,-1):
            for i in (range(span+1) if sign==1 else range(span,-1,-1)):
                u=2*i/span-1
                f=min(1,max(0,(j-8)/5))
                l=(1-f)*sin(u*1.486)+f*u
                thick=sqrt(max(0,1-l*l))
                # A dorsal tendon at each metacarpal with a hollow in between.
                knuckle=sin(i*pi/divisions)**2
                thick=ease(thick,.37+.52*knuckle,f*f)
                ridge=.0032*knuckle*f
                # Styloid landmarks are offset in height. The load crosses the
                # wrist obliquely, with hollows above the two pads at its heel.
                wrist=exp(-((z-1.60)/.053)**2)
                styloid=.006*exp(-((z-1.596)/.014)**2-((u-.64)/.27)**2)
                scaphoid=.005*exp(-((z-1.621)/.019)**2-((u+.52)/.31)**2)
                heel=exp(-((z-1.659)/.037)**2)
                eminence=heel*(.007*exp(-((u+.495)/.39)**2)+.004*exp(-((u-.58)/.32)**2))
                basin=.006*exp(-((z-1.696)/.031)**2-(u/.47)**2)
                x=cx+skew*l+sign*(w*thick+eminence+ridge)
                x+=styloid+scaphoid if sign>0 else basin
                x-=(1-.34*sign)*.0073*exp(-((z-1.724)/.044)**2)
                # Taper from the broad metacarpals into the four round digital
                # bases before separating at the webs. Pull the ulnar edge in
                # with the little finger so that it has no projecting shelf.
                metacarpal=.025+.0044*(i/divisions-.5)
                halfwidth=.0047+(.0134-.0015*u)*knuckle**.63
                x=ease(x,metacarpal+sign*halfwidth,f**2.45)
                lag=exp(-((z-1.631)/.099)**2)
                y=cy+h*l+s*(.009*lag+.0028)+.006*sign*wrist*thick
                height=z+.011*sign*thick*(1-f)-f*(.011*u*u+.005*u+.007*(1-knuckle))
                height+=s*(.009*lag+.0013)+.0065*l*lag+.005*f
                height-=.0075*f*exp(-((u-.726)/.251)**2)
                # Four heads of unequal prominence, a short groove towards
                # the web and the curved border of the radial eminence.
                if sign>0:
                    ridge=exp(-((j-11.9+.46*u)/1.13)**2)
                    split=exp(-((j-11.7)/1.3)**2)
                    x+=.0057*ridge*knuckle**.70-.0034*split*(1-knuckle)**3
                    x+=.0024*exp(-((z-1.686)/.047)**2)*knuckle**2
                    radial=(u+.51+.18*sin((z-1.636)*28))
                    x-=.0042*exp(-(radial/.121)**2-((z-1.681)/.041)**2)
                y+=.0024*f*knuckle*max(0,u)
                height-=.0035*f*f*(1-knuckle)*(.54+.4*cos(3*pi*u+.21*s))
                row.append(pad(s,x,y,height,.00055+.0035*max(0,l)*heel))
        rings.append(row)
    p.loft('Statuary',rings)
    p.f.pop()
    p.ids.pop()
    start=len(p.v)-ring
    def bridge(a,b,t,position):
        assert len(a)==len(b)
        for j in range(len(a)):
            p.f.append((a[j-1],a[j],b[j],b[j-1]))
            # The freshly exposed concave stone reads slightly warmer.
            web=t<.222 and ((position>0 and j in (0,1)) or (position<3 and j in (6,7)))
            p.ids.append(warm if web else stone)
    for i in range(4):
        base=divisions*i
        prev=([start+base+k for k in range(divisions+1)]+
              [start+ring-1-base-k for k in range(divisions,-1,-1)])
        # Small flexion at the distal joints, varied lengths and fingertip pads.
        length=(.122,.135,.123,.104)[i]
        width=(.017,.0172,.0164,.0146)[i]
        # Stations bracket each condyle, the compressed skin beside it,
        # the distal pad and the bevel of the integral, unpainted nail.
        # The shaft tapers continuously. The extensor tendon and the two
        # condyles below it change relief locally, never around a full ring.
        profile=((.063,1.053),(.109,1.033),(.159,.994),(.238,.952),(.314,.928),
                 (.358,.922),(.393,.919),(.413,.917),(.426,.916),(.439,.915),
                 (.455,.913),(.48,.908),(.512,.9),(.559,.882),(.623,.858),
                 (.66,.849),(.684,.844),(.699,.842),(.715,.84),(.729,.838),
                 (.751,.834),(.78,.828),(.805,.823),(.83,.822),(.875,.807),
                 (.91,.779),(.941,.736),(.963,.61),(.984,.436),(.996,.254),(1,.116))
        # Independent proximal and distal proportions. The opposing hands
        # flex by slightly different amounts as the fingertips meet.
        proximal=(-.037,.014,-.006,-.035)[i]+.005*s
        distal=(-.023,.012,-.008,-.019)[i]-.004*s
        lean=(.019,.011,-.014,-.022)[i]+.004*s
        load=(.94,1.,.86,.72)[i]
        for t,scale in profile:
            r=width*scale
            # The little and ring fingers release first. Offsets are taken up
            # by each middle phalanx, with no sideways displacement at its web.
            curl=.0026*sin(2.25*pi*t+.39*i)*sin(pi*t)
            x=ease(.025+.0044*i,(.0074,.0079,.0105,.0155)[i],t)
            x+=curl+.0029*sin(pi*t)-.0027*exp(-((t-.845)/.096)**2)
            x+=(.0058,.003,-.0003,-.0055)[i]*sin(pi*t)**1.4
            y=.42475+.0335*i-.025*t**1.7+.003*(i-1)*t+s*(.0043-.0016*t)
            y+=.0024*max(0.,(i-1.5)*.5)*(1-t)+.0028*(i-1.5)*sin(pi*t)
            z=1.756+length*t-(.006,.001,.003,.014)[i]+s*(.0034+.0006*t)
            z+=(.0037,.0014,-.0011,-.0038)[i]*sin(pi*t)
            if i==3:
                z+=.0048*(1-t)**3
            q=len(p.v)
            sides=2*(divisions+1)
            for k in range(sides):
                a=(k-divisions/2)*tau/sides
                ca,sa=cos(a),sin(a)
                back=max(0,ca)
                pip=t-.435
                dip=t-.712
                # Sweep each joint obliquely across the back and let it
                # fall away along the flanks. Do not move the web or tip.
                sweep=(proximal+lean*sa-.013*sa*sa)*exp(-(pip/.17)**2)
                sweep+=(distal-.68*lean*sa-.007*sa*sa)*exp(-(dip/.117)**2)
                # Rounded heads, slightly off-centre tendon and short,
                # shallow folds confined to the back of each knuckle.
                head=exp(-((pip+.017)/.085)**2)
                tip=exp(-((dip+.013)/.061)**2)
                tendon=exp(-((sa-.13*s)/.52)**2)*exp(-((t-.44)/.312)**4)
                bone=(.00245*head+.00173*tip)*(.81+.34*sa*sa)+.00067*tendon
                fold=.00087*exp(-((pip-.009+.007*sa)/.024)**2-((sa+.16*s)/.64)**2)
                fold+=.00056*exp(-((dip-.008-.006*sa)/.021)**2-((sa-.15*s)/.59)**2)
                tonic=load*back**1.31*(bone-fold)
                side=load*(.00129*head+.00086*tip)*(.82+.18*ca+.11*sa*s)
                nail=exp(-((t-.874)/.074)**6)
                cuticle=.00048*exp(-((t-.806-.012*sa*sa)/.022)**2)
                plane=nail*(.0018*back**2+.0007*back*sa*sa)-cuticle*back**3
                xx=x+r*ca+tonic+plane
                yy=y+(.906*r+side)*sa
                zz=z+.0011*sa+.0014*back*sin(pi*t)+.0011*ca*nail
                zz+=length*sweep*sin(pi*t)**.56
                p.v.append(pad(s,xx,yy,zz,.00024+.0001*i))
            edge=list(range(q,q+sides))
            bridge(prev,edge,t,i)
            prev=edge
        p.f.append(tuple(prev))
        p.ids.append(p.labels.index('Statuary'))
    # A pronated thumb sweeps from the thenar mound to the index pad.
    # The broad base sits inside the palm. A tapering sulcus above the
    # saddle separates the soft web from the proximal bone in silhouette.
    thumb=spline([(.052,.434,1.611,.016),(.052,.427,1.63,.028),
                  (.057,.419,1.646,.034),(.060,.411,1.663,.035),
                  (.061,.399,1.678,.029),(.056,.391,1.696,.025),
                  (.046,.383,1.711,.0235),(.032,.376,1.729,.0188),
                  (.023,.374,1.74,.0197),(.017,.375,1.754,.0166),
                  (.014,.378,1.764,.006)],3)
    rows=[]
    for x,y,z,r in thumb:
        row=[]
        for a in circle(20):
            ca,sa=cos(a),sin(a)
            base=exp(-((z-1.656)/.033)**2)
            crease=z-1.68+.008*sa+.003*s
            radial=max(0.,ca+.32*sa)
            groove=.0057*exp(-(crease/.009)**2)*radial**2
            joint=.0027*exp(-((z-1.695)/.009)**2)*max(0.,ca)
            tip=.0017*exp(-((z-1.738+.004*sa)/.004)**2)*radial
            xx=x+r*ca+.005*base*ca+joint-groove-tip
            yy=y+r*(1.045+.097*base)*sa+s*.004
            row.append(pad(s,xx,yy,z+.004*ca+s*.008,.00063))
        rows.append(row)
    before=len(p.f)
    p.loft('Statuary',rows)
    for j,(_,_,z,_) in enumerate(thumb[:-1]):
        for k in range(20):
            a=tau*(k+.5)/20
            if cos(a)>.31 and abs(z-1.678+.008*sin(a)+.003*s)<.0046:
                p.ids[before+j*20+k]=warm


def votaries(out):
    pedestal(out)
    p = Part('EastSupplicant',(STATUE_X,STATUE_Y,BASE+TOES),.378)
    vestments(p)
    hood(p)
    for s in SIDES:
        sleeve(p,s)
        hands(p,s)
    twin(out,p,64)
    # The same head turns slightly towards the seat when the room changes.
    # Only its transform changes. Both states and both statues share one mesh.
    bodies=out[-2:]
    h=Part('EastBowedFace')
    h.name='R06_A_EastBowedFace'
    devotional_head(h)
    h.finish(out,77)
    source=out[-1]
    bpy.context.view_layer.update()
    for side,body in zip((1,-1),bodies):
        for state in ('A','B'):
            ob=source if side==1 and state=='A' else source.copy()
            if ob is not source:
                bpy.context.scene.collection.objects.link(ob)
                out.append(ob)
            ob.name='R06_'+state+'_'+('East' if side==1 else 'West')+'BowedFace'
            ob.location=body.matrix_world@V((0,.109,2.122))
            ob.rotation_euler=(-.152 if state=='A' else -.034,.021*side,
                               body.rotation_euler.z+side*(.012 if state=='A' else .203))


def validate(out):
    """Production checks on the actual tessellation before the parent exporter runs."""
    bpy.context.view_layer.update()
    assert 10 <= len(out) <= 60 and len(set(o.name for o in out)) == len(out)
    triangles = 0
    checked = set()
    for o in out:
        me = o.data
        assert o.type == 'MESH' and not o.parent and not o.modifiers
        assert all(v>0 for v in o.scale) and 1<=len(me.materials)<=8
        for v in o.bound_box:
            x,y,z = o.matrix_world @ V(v)
            assert (abs(x)<5.42 and -115.513<=y<=-110.149 and 7.999<=z<=14.85), o.name
        if me not in checked:
            me.calc_loop_triangles()
            assert all(t.area > 1e-10 and .999<t.normal.length<1.001
                       for t in me.loop_triangles), o.name
            assert all(.999<n.vector.length<1.001 for n in me.corner_normals), o.name
            checked.add(me)
        triangles += len(me.loop_triangles)
    # Geometry in the two face groups is mutually exclusive at runtime.
    active = [sum(len(o.data.loop_triangles) for o in out if o.name[4] in ('S',state))
              for state in ('A','B')]
    print('Active triangles A/B:',active)
    # World7 hand pass: count the two placed figures, not just the unique mesh.
    figures=[o.data for o in out if o.name.endswith('Supplicant')]
    assert len(figures)==2 and figures[0]==figures[1]
    added=sum(len(me.loop_triangles)-28910 for me in figures)
    assert 0 <= added <= 20000 and max(active)==204640+added, (active,added)
    print('R06 sanctuary:',len(out),'objects,',len(checked),'unique meshes,',
          triangles,'triangles,',sum(len(o.data.materials) for o in out),'material slots')


def build():
    """Create only the three replacement assemblies and their paired votaries."""
    out = []
    altar(out)
    stairs(out)
    throne(out)
    baldachin(out)
    reredos(out)
    votaries(out)
    validate(out)
