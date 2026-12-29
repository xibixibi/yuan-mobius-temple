"""32 · 高窗与木作。固定建筑，世界米制，独立入口 build()。

壁面型板坐标 (u, d, z) 的 d 始终朝室内。所有承托按现有窗、墙与梁底定位。
由清单替换授课厅旧屋架，保留原望板、玻璃与窗框。木纹沿构件放样方向展开。
"""
from math import atan2, cos, sin, hypot, radians, tau, pi, sqrt
import re
import bpy
import numpy as np
from mathutils import Vector

PALETTE = {
    'Walnut':(.089,.035,.017), 'Oak':(.175,.076,.031), 'Ebony':(.036,.019,.014),
    'Bronze':(.253,.115,.034), 'Iron':(.062,.058,.052),
    'Ashlar':(.49,.405,.293), 'Ivory':(.702,.625,.48), 'Basalt':(.101,.09,.08)
}
BOTH=(-1,1)
U=(1,0,0)
D=(0,1,0)
Z=(0,0,1)


def eased(a,b,c):
    return [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),
            (a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]


class Frame:
    """A batch of solid sweeps. ax is a map from a wall or joint to world space."""
    def __init__(self):
        self.ax=lambda x,y,z:(x,y,z)
        self.v,self.f,self.mats,self.ids=[],[],[],[]
        self.uv,self.island,self.starts=[],[],[]

    def loft(self,mat,rows,ed=None):
        n=len(rows[0])
        assert n>=3 and len(rows)>1 and all(len(q)==n for q in rows)
        v=len(self.v)
        self.starts.append(v)
        def face(idx,uv,m):
            if m not in self.mats:
                self.mats.append(m)
            self.f.append(idx)
            self.uv.append(uv)
            self.ids.append(self.mats.index(m))
            self.island.append(len(self.starts)-1)
        # Unwrap in metres along the member and around a typical cross section.
        shape=list(map(Vector,rows[len(rows)//2]))
        width=[0.]
        for a,b in zip(shape,shape[1:]+shape[:1]):
            width.append(width[-1]+(b-a).length)
        h=0.
        for i,row in enumerate(rows):
            self.v.extend(self.ax(*p) for p in row)
            if not i:
                continue
            h0=h
            h+=sum((Vector(a)-Vector(b)).length for a,b in zip(row,rows[i-1]))/n
            idx=v+(i-1)*n
            for j in range(n):
                a,b=idx+j,idx+(j+1)%n
                face((a,b,b+n,a+n),((width[j],h0),(width[j+1],h0),(width[j+1],h),(width[j],h)),
                     (ed or {}).get(j,mat))
        for k,rev in ((0,-1),(len(rows)-1,1)):
            p=list(map(Vector,rows[k]))
            normal=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
            a=(p[1]-p[0]).normalized()
            b=normal.cross(a)
            uv=[((q-p[0]).dot(a),(q-p[0]).dot(b)) for q in p]
            face(tuple(range(v+k*n,v+k*n+n))[::rev],uv[::rev],mat)

    def put(self,name,origin):
        xyz=np.asarray(self.v,dtype=np.float64)-origin
        sizes=np.fromiter(map(len,self.f),int)
        corner=np.cumsum(sizes)-sizes
        idx=np.fromiter((i for f in self.f for i in f),int)
        first=np.repeat(corner,sizes-2)
        mid=np.arange(len(first))+np.repeat(2*np.arange(len(sizes))+1,sizes-2)
        islands=np.repeat(self.island,sizes-2)
        ref=xyz[np.array(self.starts)[islands]]
        a,b,c=(xyz[idx[i]]-ref for i in (first,mid,mid+1))
        vol=np.bincount(islands,np.einsum('ij,ij->i',a,np.cross(b,c)))/6.
        assert np.min(abs(vol))>1e-11 and np.isfinite(xyz).all()
        rev=vol[self.island]<0
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(xyz.tolist(),[],[f[::-1] if r else f for r,f in zip(rev,self.f)],shade_flat=False)
        assert not mesh.validate(verbose=True)
        for k in self.mats:
            m=bpy.data.materials.get(k)
            if not m:
                m=bpy.data.materials.new(k)
                m.diffuse_color=(*PALETTE[k],1)
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.asarray(self.ids,np.int32))
        mesh.update()
        mesh.set_sharp_from_angle(angle=radians(39))
        uv=np.array([v for r,f in zip(rev,self.uv) for v in (f[::-1] if r else f)],np.float32)
        assert np.isfinite(uv).all()
        mesh.uv_layers.new(name='UVMap',do_init=False).data.foreach_set('uv',uv.ravel())
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.location=origin
        return ob


def spar(p,m,a,b,w,h,c=.014,axis=D,stop=False,ed=None):
    # Planed arrises terminate short of the shoulders at both mortises.
    a,b=Vector(a),Vector(b)
    v=(b-a).normalized()
    k=v.cross(Vector(axis)).normalized()
    j=k.cross(v).normalized()
    r=min(c*.35,.007)
    length=(b-a).length
    e=min(.08,length*.17)
    joints=[(0,c),(length,c)]
    if stop:
        joints=[(0,r),(.61*e,r),(1.54*e,c),(length-1.54*e,c),(length-.61*e,r),(length,r)]
    assert 0<c<min(w,h)*.5 and k.length>.9
    p.loft(m,[[a+v*t+j*x+k*y for x,y in eased(w/2,h/2,f)] for t,f in joints],ed)


def block(p,m,at,size,c=.008):
    x,y,z=at
    w,d,h=size
    c=min(c,min(size)*.33)
    p.loft(m,[[(x+i,y+j,z+k) for i,j in eased(w*.5-q,d*.5-q,c-q*.58)]
              for k,q in ((-h/2,c),(-h/2+c,0),(h/2-c,0),(h/2,c))])


def pin(p,o,r=.029,axis=D,m='Bronze',n=8):
    # A domed head forged from a polygonal blank, countersunk into the strap.
    a=Vector(axis).normalized()
    b=a.orthogonal().normalized()
    c=a.cross(b)
    p.loft(m,[[Vector(o)+r*(z*a+q*(cos(t*tau/n)*b+sin(t*tau/n)*c)) for t in range(n)]
              for z,q in ((-.29,.87),(.14,1),(.54,.65))])


def knee(p,m,start,heel,end,width,depth,axis=D,n=9):
    # Curved timber cut from a natural knee. The haunch thickens at the ends.
    a,b,c=map(Vector,(start,heel,end))
    widthdir=Vector(axis)
    rows=[]
    for t in (i/n for i in range(n+1)):
        at=(1-t)**2*a+2*t*(1-t)*b+t*t*c
        side=((1-t)*(b-a)+t*(c-b)).cross(widthdir).normalized()
        w=width*(.95+.21*(2*t-1)**2)
        h=depth*(.81+.57*(2*t-1)**2)
        rows.append([at+widthdir*u+side*v for u,v in eased(w/2,h/2,min(.022,w*.14))])
    p.loft(m,rows)


def leaf(p,x,d,z,w,h,relief,sweep=0,m='Ivory'):
    # The outside of the leaf rolls under the impost, the stem penetrates
    # the console. A folded crest and two cut shoulders catch grazing light.
    rows=[]
    for t,width,depth in ((0,.17,0),(.24,.67,.16),(.46,1,.38),(.53,.64,.45),
                          (.73,.93,.79),(.84,.88,1),(.96,.52,.94),(1,.11,.73)):
        row=[]
        for u,v in ((0,-.54),(-1,.02),(-.38,.11),(0,.39),(.38,.11),(1,.02)):
            row.append((x+u*w*width+sweep*sin(2.06*t),d+relief*(depth+v),z+t*h))
        rows.append(row)
    p.loft(m,rows)


def console(p,x,top,w=.45,h=.67,reach=.38,carve=True):
    # The heel is let into the masonry. The set-off is flush with the timber above.
    course=[(0,.52,.31),(.08,.66,.39),(.25,.69,.43),(.52,.77,.57),
            (.71,.87,.82),(.76,.94,.93),(.82,.86,.87),(.90,1,1),(1,1,1)]
    p.loft('Ashlar',[[(x+i,(a*reach-.065)*.5+j,top+(t-1)*h)
              for i,j in eased(w*b/2,(a*reach+.065)/2,.018)] for t,b,a in course],
              {0:'Basalt'} if not carve else None)
    if carve:
        leaf(p,x,reach*.29,top-.96*h,.223*w,.786*h,.478*reach)
        for s in BOTH:
            leaf(p,x+s*w*.122,reach*.295,top-.867*h,.104*w,.61*h,
                 reach*.346,s*w*.199,'Ashlar')


def tieplate(p,x,d,z,span=.46):
    # Half-lapped wrought straps, with blunted spear ends.
    p.loft('Iron',[[(x+u,d+v,z+q*span) for u,v in eased(w,.013,.005)]
             for q,w in ((-.50,.016),(-.391,.062),(-.312,.051),(.319,.051),(.43,.057),(.5,.019))])
    for f in (-.321,.227):
        pin(p,(x,d+.012,z+span*f),.027)


def label(p,half,spring,rise,kind):
    # Two-centred curve of kit.arch2d. Each radial layer mitres at the
    # centre plane, so there is neither overlap nor a hole at the point.
    c=(rise*rise-half*half)/(2*half)
    R=half+c
    great=kind=='great'
    school=kind=='school'
    dark=kind=='smoke'
    tsize=.266 if great else .144 if school else .175
    rr=.083 if dark else .015
    mat='Basalt' if dark else 'Ashlar'
    depth=.167 if great else .085 if school else .112
    def course(sign,r,d,t):
        angle=atan2(sqrt((R+r)**2-c*c),c)*t
        return sign*((R+r)*cos(angle)-c),d,spring+(R+r)*sin(angle)
    for sign in BOTH:
        n=8 if great else 5 if school else 6
        # A continuous label bead wraps in front of the jointed stones.
        bead=[(.71,.84),(.76,1.16),(.82,1.29),(.96,1.29),(1,1.14),(1,.6),(.79,.56)]
        p.loft('Ashlar' if dark else 'Ivory',
            [[course(sign,rr+r*tsize,depth*d,i/(n*3)) for r,d in bead] for i in range(n*3+1)])
        for k in range(n):
            a,b=(k+.008)/n,(k+.992)/n
            # Chamfer both radial and circumferential cut edges.
            rows=[]
            for t,e in ((a,.081),((k+.041)/n,0),((k+.5)/n,0),((k+.959)/n,0),(b,.081)):
                band=[(.067,-.018),(.067,.57),(.16,.81),(.33,.81),(.39,.99),
                      (.82,.99),(.94,.8),(.94,-.018)]
                rows.append([course(sign,rr+tsize*r,depth*(d-e) if d>0 else d,t) for r,d in band])
            p.loft(mat if k%3!=1 or school else 'Ashlar' if dark else 'Ivory',rows)
        x=sign*(half+rr+tsize*.53)
        block(p,mat,(x,depth*.625,spring-.042),(tsize,depth*1.45,.116),.012)
        if great or kind=='side':
            h=spring-(14.19 if great else 11.49)
            # Stacked jambs with a returned internal ovolo.
            for j in range(3):
                bottom=spring-h+j*h/3
                block(p,'Ashlar',(x,depth*.472,bottom+h/6),
                      (tsize*.88,depth*1.16,h/3-.009),.012)
            spar(p,'Ivory',(x+sign*tsize*.27,depth*.98,spring-h),
                 (x+sign*tsize*.27,depth*.98,spring-.063),
                 depth*.47,tsize*.305,tsize*.10)
        else:
            # Short stops clear of the panes, compasses and door aperture.
            block(p,'Ashlar',(x,.028,spring-.154),(tsize*.696,.106,.15),.015)
            pin(p,(x,.08,spring-.154),tsize*.176,m='Basalt')


def sill(p,great=False):
    h,span,reach=(14.2,3.56,.392) if great else (11.50,2.24,.279)
    fall=.283 if great else .21
    # Sloping weathering on top. Re-entrant quirk below catches a line of shadow.
    section=[(-.074,-.994),(.64,-.994),(.775,-.81),(.775,-.67),(.725,-.63),
             (.725,-.56),(.873,-.53),(.995,-.348),(.995,-.161),(.929,-.095),(-.074,-.025)]
    p.loft('Ashlar',[[(s*span*.5,reach*d,h+dz*fall) for d,dz in section] for s in BOTH],
           {3:'Basalt',4:'Basalt',6:'Ivory',7:'Ivory'})
    for sign in BOTH:
        x=sign*span*.354
        console(p,x,h-fall+.02,.438 if great else .326,.743 if great else .478,reach*.868,great)
    if great:
        # A carved central cantilever takes the mullion load.
        console(p,0,h-fall+.022,.55,1.04,.416)
    else:
        for s in BOTH:
            leaf(p,s*span*.354,.064,h-fall-.432,.084,.38,.134)


def rack(p,x,level):
    # Brass flag poles are retained at d=.100. Two short cranked sockets
    # pick them up beyond the cloth edges and hang from the new oak lintel.
    for i in BOTH:
        u=x+i*.625
        block(p,'Iron',(u,.049,level+.143),(.061,.129,.29),.008)
        spar(p,'Bronze',(u-.033,.10,level+.03),(u+.033,.10,level+.03),.084,.081,.021)
        pin(p,(u,.118,level+.124),.018)


def butterfly(p,x,d,z):
    # A shallow split following the grain, arrested by two differently sized
    # dovetailed keys. The keys cover the fault and are held by driven pegs.
    fissure=[(-.693,.004,.001),(-.362,-.009,.004),(-.198,-.006,.008),
             (-.058,.001,.007),(.067,-.008,.006),(.121,.002,.007),
             (.378,.006,.004),(.477,.017,.001)]
    p.loft('Ebony',[[(x+a,d+u,z+q+v) for u,v in
                     ((-.007,-f),(.002,-f*.84),(.002,f*.84),(-.007,f))]
                   for a,q,f in fissure])
    for a,k in ((-.293,1),(.164,.79)):
        # Tapered throat and slightly battered lips.
        p.loft('Oak',[[(x+a+u*k,d+v,z+h*k) for u,v in eased(w,.009,.003)]
                for h,w in ((-.09,.06),(-.081,.064),(-.009,.032),
                             (.009,.032),(.078,.057),(.086,.052))])
        for s in BOTH:
            pin(p,(x+a,d+.008,z+s*.056*k),.012,m='Walnut',n=6)


def gable(p,school,front):
    # End truss bears on the gable, with the crown tight under the sloping roof closer.
    high=17.30 if school else 21.20
    width=6 if school else 10
    slope=(4.6 if school else 6.6)/width
    def roof(x):
        return high-.262-slope*abs(x)
    for s in BOTH:
        spar(p,'Walnut',(s*(width-.15),.108,roof(width-.15)),(0,.108,roof(0)),
             .268,.324,.031,stop=True)
    if school:
        # The raised tie leaves the old door crest visible on the teaching end.
        spar(p,'Walnut',(-5.85,.127,12.309),(5.85,.127,12.309),.294,.24,.026,stop=True)
        # Keep the repaired face proud of the post shoulders.
        butterfly(p,3.384 if front else -2.937,.274,12.297)
        spar(p,'Oak',(-5.83,.277,12.394),(5.83,.277,12.394),.035,.052,.011)
        spar(p,'Oak',(-5.76,.129,12.162),(5.76,.129,12.162),.24,.068,.018)
        for s in BOTH:
            for u in (1.6,5.47):
                console(p,s*u,11.784,.389,.563,.316,True)
                spar(p,'Oak',(s*u,.131,11.756),(s*u,.131,roof(u)+.032),
                     .301,.238,.026,stop=True)
                tieplate(p,s*u,.287,12.32,.538)
            # Two wind braces spring outwards above the slates. The lower
            # shoulders finish well above the chalkboards and shelf crowns.
            knee(p,'Walnut',(s*1.62,.109,12.57),(s*2.68,.109,14.77),
                 (s*3.52,.109,roof(3.52)),.208,.202)
            knee(p,'Oak',(s*5.39,.122,12.3),(s*4.28,.122,12.47),
                 (s*3.72,.122,roof(3.72)),.19,.146)
            knee(p,'Oak',(s*1.475,.116,12.397),(s*1.455,.116,14.31),
                 (s*.105,.116,14.56),.198,.186,n=14)
            pin(p,(s*3.51,.241,roof(3.51)-.066),.041)
            # Haunched corbels supporting the long tie over each bay.
            for j in BOTH:
                a=1.61 if j==1 else 5.47
                knee(p,'Oak',(s*a,.116,11.806),(s*(a+.28*j),.116,12.079),
                     (s*(a+.867*j),.116,12.209),.215,.14,n=6)
        spar(p,'Walnut',(0,.124,14.406),(0,.124,roof(0)),.281,.256,.027,stop=True)
        spar(p,'Walnut',(-1.81,.112,14.538),(1.81,.112,14.538),.241,.203,.028,stop=True)
        tieplate(p,0,.265,14.632,.396)
        # Flush shoulders into the rake, leaving the stone wall as infill.
        for s in BOTH:
            knee(p,'Oak',(s*1.595,.119,14.527),(s*1.199,.119,15.27),
                 (s*.111,.119,15.944),.19,.155,n=7)
        if front:
            # The original openwork crest stands 58 mm off the wall.
            # A recessed timber field sits behind it with a proud bronze lip.
            p.loft('Walnut',[[(r*cos(i*tau/48),d,13.35+r*sin(i*tau/48))
                             for i in range(48)] for r,d in
                             ((.828,-.021),(.884,.009),(.897,.056),(.869,.095),
                              (.827,.097),(.81,.084),(.798,.053),(.779,.052))])
            # Four blind dowels end within the original bronze ring at d=.058.
            for i in range(4):
                x,z=.701*cos(i*pi/2),13.35+.701*sin(i*pi/2)
                p.loft('Bronze',[[(x+.009*cos(j*tau/8),d,z+.009*sin(j*tau/8))
                                  for j in range(8)] for d in (.046,.062)])
            for r,d,m in [(.844,.095,'Bronze'),(.874,.084,'Oak')]:
                # Independent turned bead; the joint is scarfed at six o'clock.
                rings=[]
                for i in range(49):
                    a=(i+.006)*((tau-.012)/48)-pi/2
                    rings.append([((r+u)*cos(a),d+v,13.35+(r+u)*sin(a))
                                  for u,v in ((-.01,-.01),(.01,-.01),(.013,.005),
                                              (.004,.013),(-.008,.011),(-.013,.004))])
                p.loft(m,rings)
        else:
            # North has no school seal. A longer central king piece braces the bay.
            spar(p,'Oak',(0,.104,12.393),(0,.104,14.471),.205,.177,.019,stop=True)
    elif front:
        label(p,1.4,16.2,2.4,'great')
        sill(p,True)
        spar(p,'Walnut',(-2.89,.116,19.085),(2.89,.116,19.085),.266,.243,.029,stop=True)
        spar(p,'Oak',(0,.11,19.10),(0,.11,roof(0)),.244,.249,.023,stop=True)
        tieplate(p,0,.257,19.179)
        for s in BOTH:
            for x,z,w in ((2.029,12.905,.333),(4.588,12.119,.365),(8.075,11.896,.325)):
                console(p,s*x,z,.534,.827,.403)
                spar(p,'Oak',(s*x,.136,z-.025),(s*x,.136,roof(x)+.06),.302,w,.042,stop=True)
                spar(p,'Walnut',(s*x,.287,z+.195),(s*x,.287,roof(x)-.21),.044,.074,.012)
                tieplate(p,s*x,.31,z+.293,.497)
                pin(p,(s*x,.289,roof(x)-.141),.056)
            # High and low flag lintels follow the rake, with open spandrels.
            for lo,hi,flag,z in ((2.03,4.59,3.,16.5),(4.58,7.67,6.4,15.6)):
                spar(p,'Walnut',(s*lo,.116,z+.323),(s*hi,.116,z+.323),.255,.217,.027,stop=True)
                spar(p,'Oak',(s*lo,.239,z+.357),(s*hi,.239,z+.357),.045,.049,.012)
                rack(p,s*flag,z)
                knee(p,'Oak',(s*(lo+.086),.109,z+.396),
                     (s*(lo+.404),.109,z+.969),(s*(hi-.54),.109,roof(hi-.54)),
                     .206,.194)
                tieplate(p,s*lo,.313,z+.347)
            knee(p,'Walnut',(s*8.035,.088,13.14),(s*8.29,.088,14.25),
                 (s*9.629,.088,roof(9.629)),.2,.243)
            knee(p,'Oak',(s*2.014,.109,17.899),(s*1.894,.109,18.701),
                 (s*1.103,.109,19.042),.21,.184)
            # Paired shoulders run from the long posts to the low lintel.
            for j in BOTH:
                x=6.33+j*1.669
                knee(p,'Oak',(s*x,.111,12.32),(s*(x-.19*j),.111,13.47),
                     (s*(x-.73*j),.111,15.91),.184,.164,n=9)
    else:
        # Unfenestrated return wall. A broad arch frames the approach from the stair.
        spar(p,'Walnut',(-7.62,.138,15.941),(7.62,.138,15.941),.308,.326,.036,stop=True)
        spar(p,'Oak',(0,.112,15.832),(0,.112,roof(0)),.26,.315,.034,stop=True)
        tieplate(p,0,.302,15.987,.63)
        butterfly(p,-2.481,.292,15.954)
        for s in BOTH:
            for x,h in ((4.443,12.717),(8.132,12.116)):
                console(p,s*x,h,.556,.839,.423)
                spar(p,'Oak',(s*x,.137,h-.022),(s*x,.137,roof(x)),.296,.377,.041,stop=True)
                tieplate(p,s*x,.294,h+.279)
            knee(p,'Oak',(s*4.43,.127,12.876),(s*3.735,.127,15.511),
                 (s*.155,.127,15.929),.262,.328,n=14)
            knee(p,'Oak',(s*8.12,.128,13.254),(s*7.566,.128,15.298),
                 (s*4.605,.128,15.945),.246,.253,n=12)
            spar(p,'Walnut',(s*4.43,.112,15.929),(s*.059,.112,19.165),.231,.288,.031,stop=True)
            tieplate(p,s*4.443,.296,15.915,.603)


def hammer(p,school):
    """A short projecting beam, curved brace and strut to the first purlin."""
    eave,z,r,foot,w=(12.70,12.254,1.20,11.097,.216) if school else (14.6,14.092,2.,12.285,.294)
    head=eave+(.9 if school else 1.30)
    h=.27 if school else .365
    console(p,0,foot,.403 if school else .514,.526 if school else .751,.345 if school else .411)
    spar(p,'Walnut',(0,.118,foot-.018),(0,.118,eave-.097),
         w+.04,.292,.034,U,True)
    # Diminishing tenon into the plate and a stopped chamfer on the soffit.
    spar(p,'Oak',(0,-.056,z),(0,r+.272,z),w+.037,h,.03,U,True)
    knee(p,'Oak',(0,.185,foot+.168),(0,.331,z-.39),
         (0,r-.036,z-.042),w*.86,w*.91,U,11)
    spar(p,'Walnut',(0,r,z+.049),(0,r,head-.055),w*.926,w*.972,.025,U,True)
    spar(p,'Oak',(0,.119,eave-.18),(0,r,head-.091),w*.79,.161,.021,U,True)
    # Through pins and straps folded around the actual tenon, both faces.
    for side in BOTH:
        for d,z0 in ((.188,foot+.244),(.164,z),(r,z)):
            dx=(w+.038)*.5
            pin(p,(side*(dx-.001),d,z0),.032,(side,0,0),'Bronze')
        spar(p,'Iron',(side*(w+.03)*.5,r,z-h*.5+.008),
             (side*w*.466,r,z+.323),.014,.109,.003,U)
        pin(p,(side*(w*.477+.007),r,z+.238),.031,(side,0,0))
    # Carved end grain and a small weight under the hammer post.
    block(p,'Walnut',(0,r+.274,z),(w+.063,.064,h+.03),.013)
    for i in BOTH:
        pin(p,(0,r+.306,z+i*h*.25),.025)
    pin(p,(0,r+.306,z),.043,m='Oak')
    p.loft('Oak',[[(q*cos(i*tau/8+pi/8),r+q*sin(i*tau/8+pi/8),z-h*.5+a) for i in range(8)]
            for q,a in ((.019,-.267),(.091,-.18),(.073,-.124),(.081,-.109),
                        (.114,-.08),(.12,-.044),(.103,-.026),(.09,.013))],
            {0:'Walnut',4:'Walnut'})
    block(p,'Iron',(0,r,head-.184),(w,.98*w,.066),.009)


def stirrup(p,school):
    # Existing corbels in front of the windows end at eave - 2.20. Carry
    # them from the plate with a forged stirrup inside their existing width.
    top=12.7 if school else 14.6
    base=top-2.2
    block(p,'Iron',(0,.14,base+.035),(.236,.264,.067),.008)
    spar(p,'Iron',(0,.258,base+.012),(0,.29,top-.153),
         .026,.084,.005,stop=True)
    for k in (.109,.622,1.245,1.843):
        pin(p,(0,.271+.016*k,base+k),.021)
    # Two flushed kerfs rather than an enlarged projection over the glazing.
    for h in (.079,.462):
        block(p,'Bronze',(0,.137,base+h),(.245,.266,.035),.006)


def school_truss(p,side):
    # The centres of the five glazed bays are 2.8 m apart. The four
    # principal trusses transfer roof loads into the piers between them.
    p.ax=lambda u,d,z:(side*(6-d),-70.5-u,z)
    for offset in (.09,1.2,2.4,3.6,4.8):
        z=12.56+.766667*offset
        spar(p,'Walnut',(-7.48,offset,z),(7.48,offset,z),.182,.21,.017,D)
    for j in range(31):
        u=.491*(j-15)
        spar(p,'Oak',(u,-.033,12.75),(u,5.95,17.293),.088,.119,.012,U)
    if side>0:
        # Tie for the heads of both chandeliers, with their original chains.
        spar(p,'Walnut',(-7.461,6.,16.048),(7.461,6.,16.048),.213,.244,.024,D)
        for u in (-3.3,1.9):
            block(p,'Iron',(u,6.,16.038),(.097,.234,.265))
            pin(p,(u,6.,15.906),.046,(0,0,-1))
    for s in (66.3,69.1,71.9,74.7):
        p.ax=lambda u,d,z:(side*(6-d),-s-u,z)
        hammer(p,True)
        spar(p,'Oak',(0,.01,12.575),(0,6,17.158),.235,.328,.026,U,True)
        knee(p,'Walnut',(0,1.2,12.43),(0,1.853,14.273),(0,4.333,14.968),
             .198,.232,U,13)
        spar(p,'Oak',(0,2.865,14.981),(0,6.,14.981),.256,.284,.022,U)
        for d,z in ((3.177,14.981),(1.235,13.441)):
            for t in BOTH:
                pin(p,(t*.121,d,z),.043,(t,0,0))
        if side>0:
            spar(p,'Walnut',(0,6.,14.676),(0,6.,17.14),.247,.249,.029,U,True)
            block(p,'Iron',(0,6.,14.809),(.26,.26,.084))
            p.loft('Oak',[[(r*cos(i*tau/8),6.+r*sin(i*tau/8),z) for i in range(8)]
                for r,z in ((.036,14.329),(.14,14.461),(.102,14.562),(.149,14.603),(.127,14.71))])
            for t in BOTH:pin(p,(t*.13,6.,14.965),.054,(t,0,0))


def flank(p,side,school):
    width=6 if school else 10
    def seat(s):
        p.ax=lambda u,d,z:(side*(width-d),-s-u,z)
    if school:
        for s in (64.9,67.7,70.5,73.3,76.1):
            seat(s)
            label(p,.75,11.2,1.3,'school')
        school_truss(p,side)
    else:
        for s in (48.6,59.4):
            seat(s)
            sill(p)
            label(p,.85,13.,1.50,'side')
        for s in (48.,60.):
            seat(s)
            stirrup(p,False)
        for s in (47.15,60.85):
            seat(s)
            hammer(p,False)
        for s in (52.,56.):
            seat(s)
            console(p,0,12.43,.487,.711,.368)
            tieplate(p,0,.267,12.728)
        for s in (51.,57.2):
            seat(s)
            for j in BOTH:
                x=j*.565
                block(p,'Iron',(x,.069,14.271),(.074,.164,.197),.008)
                spar(p,'Bronze',(x-.026,.12,14.23),(x+.026,.12,14.23),.078,.091,.016)
                pin(p,(x,.15,14.336),.021)


def kitchen(posts):
    p=Frame()
    if posts:
        # Existing longitudinal bearers span the stone floor and carry
        # transverse 340 mm joists. The new knees brace the other axis.
        for x in BOTH:
            for station in (49.5,53.5):
                p.ax=lambda u,d,z:(3.2*x+u,-station+d,z)
                for h,w in ((5.749,.327),(6.235,.336)):
                    block(p,'Iron',(0,0,h),(w,w,.073),.012)
                    for s in BOTH:
                        pin(p,(s*(w/2-.002),0,h),.028,(s,0,0),'Bronze')
                # Square-to-octagon bearing pad, with a charred fillet.
                p.loft('Oak',[[(u,d,z) for u,d in eased(a,b,c)]
                            for z,a,b,c in ((6.271,.148,.158,.03),(6.331,.192,.18,.045),
                           (6.391,.199,.19,.057),(6.438,.244,.205,.061),(6.493,.251,.21,.053))])
                for s in BOTH:
                    knee(p,'Walnut',(s*.101,0,5.819),(s*.387,0,6.505),
                         (s*1.227,0,6.855),.173,.212,n=10)
                    spar(p,'Ebony',(s*.422,0,6.818),(s*1.371,0,6.818),.226,.091,.016)
                    for j in BOTH:
                        for a,h in ((.16,5.945),(1.143,6.809)):
                            pin(p,(s*a,j*.097,h),.032,(0,j,0),'Iron')
                # Clamped lap at the top of the original lengthwise girder.
                for s in BOTH:
                    spar(p,'Iron',(s*.169,-.11,6.569),(s*.169,.11,6.569),
                         .023,.157,.006,U)
                    for j in BOTH:
                        pin(p,(s*.181,j*.072,6.58),.023,(s,0,0))
    else:
        # The stair openings end at s=51.7. Set the short ledger beyond
        # the entire return, and keep the edge of the flue clear of wood.
        for side in BOTH:
            p.ax=lambda u,d,z:(side*(8-d),-u,z)
            spar(p,'Walnut',(52.31,.114,6.681),(57.016,.114,6.681),.263,.259,.025,stop=True)
            spar(p,'Ebony',(52.36,.231,6.605),(56.972,.231,6.605),.062,.073,.014)
            for s in (52.50,54.50,56.50):
                console(p,s,6.564,.369,.486,.289,False)
                tieplate(p,s,.252,6.689,.259)
                # Smoked timber laid across stone and drawn into each joist end.
                spar(p,'Oak',(s,.018,6.705),(s,.518,6.829),.185,.119,.016,U)
        p.ax=lambda u,d,z:(u,-57+d,z)
        label(p,.85,5.30,1.10,'smoke')
        # A short trimmer over the kitchen doorway, between the two hoods.
        # The two blocks carry the ceiling joist at d=.50, clear of the flues.
        spar(p,'Walnut',(-2.052,.137,6.828),(2.052,.137,6.828),.284,.209,.026,stop=True)
        spar(p,'Ebony',(-1.993,.263,6.762),(1.993,.263,6.762),.045,.055,.013)
        butterfly(p,-.437,.279,6.837)
        for s in BOTH:
            x=s*1.742
            console(p,x,6.024,.356,.418,.305,False)
            spar(p,'Oak',(x,.114,6.005),(x,.114,6.819),.273,.236,.024,stop=True)
            knee(p,'Walnut',(x,.131,6.093),(s*1.567,.131,6.571),
                 (s*.924,.131,6.756),.203,.157,n=8)
            spar(p,'Oak',(x,.109,6.751),(x,.653,6.751),.247,.128,.019,U)
            tieplate(p,x,.282,6.839,.162)
            pin(p,(x,.246,6.129),.03,m='Iron')
    return p



def validate(nodes):
    bpy.context.view_layer.update()
    bounds={'R04':(10.13,45.89,62.11,10.76,21.27),
            'R05':(6.13,62.89,78.11,10.50,17.37),
            'R09':(8.13,45.89,57.11,5.02,7.176)}
    for room,(x,a,b,lo,hi) in bounds.items():
        obs=[ob for ob in nodes if ob.name.startswith(room)]
        count=0
        for ob in obs:
            assert re.fullmatch(room+'_S_[A-Za-z0-9_]+',ob.name) and len(ob.name)<=55
            assert not ob.modifiers and not ob.parent and min(ob.scale)>0
            me=ob.data
            assert 1<=len(me.materials)<=8 and all(mat.name in PALETTE for mat in me.materials)
            assert len(me.uv_layers)==1 and len(me.polygons)
            pts=np.array([ob.matrix_world@v.co for v in me.vertices])
            assert (abs(pts[:,0]).max()<x and a<-pts[:,1].max() and -pts[:,1].min()<b
                    and lo<pts[:,2].min() and pts[:,2].max()<hi), (ob.name,pts.min(0),pts.max(0))
            me.calc_loop_triangles()
            areas=np.empty(len(me.loop_triangles),np.float32)
            me.loop_triangles.foreach_get('area',areas)
            assert min(areas)>1e-10 and np.isfinite(areas).all(),(ob.name,min(areas))
            assert all(v.normal.length>.99 for v in me.vertices)
            # The two faces of each edge must traverse it in opposite directions.
            v=np.empty(len(me.loops),np.int32)
            e=np.empty_like(v)
            me.loops.foreach_get('vertex_index',v)
            me.loops.foreach_get('edge_index',e)
            n=np.empty(len(me.polygons),np.int32)
            me.polygons.foreach_get('loop_total',n)
            nxt=np.arange(len(v))+1
            nxt[n.cumsum()-1]-=n
            assert np.all(np.bincount(e)==2) and not np.any(np.bincount(e,v-v[nxt]))
            print(ob.name,len(areas),'tris',len(me.materials),'slots',pts.min(0),pts.max(0))
            count+=len(areas)
        print('32',room,len(obs),'objects',count,'triangles')
        assert 0<len(obs)<=4 and 0<count<=60000,(room,count)


def build():
    nodes=[]
    for room,school,north,south,z in [('R04',False,46.,62.,14.),('R05',True,63.,78.,12.)]:
        for front in (False,True):
            p=Frame()
            station=south if front else north
            p.ax=lambda u,d,h:(u,-station+(d if front else -d),h)
            gable(p,school,front)
            name='SouthGable' if front else 'NorthGable'
            nodes.append(p.put(room+'_S_'+name,(0,-station,z)))
        for side in BOTH:
            p=Frame()
            flank(p,side,school)
            name='EavesEast' if side>0 else 'EavesWest'
            nodes.append(p.put(room+'_S_'+name,(side*(6 if school else 10),-(north+south)/2,z)))
    nodes.append(kitchen(True).put('R09_S_PostHeads',(0,-51.5,6.20)))
    nodes.append(kitchen(False).put('R09_S_SmokeLedgers',(0,-55,6.20)))
    validate(nodes)
