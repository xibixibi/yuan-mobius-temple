"""V0.2 · 20  净足所和换轿间。入口 build()，不依赖外部网格、字体或贴图。

造型使用向东 x、向南 d、海拔 z 的米制型板。Piece.loft 在入库时只换一次 y 符号。
所有位置均以灯光开发版为准，保留涉水、干路、原楼梯、轿台及两间所有光源。
"""
from math import sin, cos, atan2, sqrt, hypot, pi, tau, radians, exp, copysign
import re
import bpy
from mathutils import Vector
import numpy as np

SWATCH = {
    'Ivory': (.71,.61,.46), 'Ashlar': (.5,.424,.345), 'Basalt': (.113,.124,.144),
    'Marble': (.67,.62,.53), 'Verdant': (.047,.107,.096),
    'Oak': (.179,.076,.026), 'Walnut': (.091,.034,.017), 'Ebony': (.047,.024,.019),
    'Honey': (.385,.191,.06), 'Leather': (.165,.067,.039), 'Bark': (.194,.103,.052),
    'Bronze': (.27,.145,.059), 'Gilt': (.53,.317,.107), 'Iron': (.081,.08,.09),
    'Copper': (.508,.184,.079), 'Brass': (.47,.26,.079), 'Patina': (.069,.198,.183),
    'Wine': (.215,.015,.027), 'Scarlet': (.416,.043,.035), 'Indigo': (.042,.062,.108),
    'Cord': (.405,.265,.157), 'Linen': (.72,.648,.51), 'Pearl': (.876,.812,.705),
    'Earth': (.31,.126,.067), 'Ink': (.024,.022,.032), 'Wax': (.74,.565,.316)
}

# Local closed sweep and orientation helpers also used by my 02 joinery.
def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*SWATCH[name], 1.)
    return m


def uv_project(me, xyz):
    """Metre-scale box projection in part space, independent of the final room shader."""
    def array(seq, attr, shape, dtype):
        a = np.empty(shape, dtype=dtype)
        seq.foreach_get(attr, a.ravel())
        return a

    n = len(me.polygons)
    normals = array(me.polygons, 'normal', (n, 3), np.float32)
    counts = array(me.polygons, 'loop_total', n, np.int32)
    vi = array(me.loops, 'vertex_index', len(me.loops), np.int32)
    axis = np.repeat(abs(normals).argmax(axis=1), counts)
    uv = np.column_stack((xyz[vi, np.where(axis == 0, 1, 0)],
                          xyz[vi, np.where(axis == 2, 1, 2)]))
    me.uv_layers.new(name='UVMap', do_init=False).data.foreach_set(
        'uv', np.ascontiguousarray(uv, dtype=np.float32).ravel())


class Piece:
    """One reusable joinery/stone assembly. Each loft is a closed shell."""
    def __init__(self):
        self.v, self.f, self.slots, self.ids = [], [], [], []
        self.first, self.shell = [], []

    def loft(self, rows, mat, loop=False, edges=None, paired=False):
        rows = list(rows)
        m, n, start = len(rows[0]), len(rows), len(self.v)
        assert m >= 3 and n >= 2 and all(len(r) == m for r in rows)
        self.first.append(start)
        fi = len(self.f)
        lut = []
        for j in range(m):
            key = (edges or {}).get(j, mat)
            if key not in self.slots:
                self.slots.append(key)
            lut.append(self.slots.index(key))
        for row in rows:
            self.v.extend((x, -d, z) for x, d, z in row)
        for i in range(n if loop else n - 1):
            a, b = start + i*m, start + ((i+1) % n)*m
            self.f.extend((a+j, a+(j+1) % m, b+(j+1) % m, b+j) for j in range(m))
            self.ids.extend(lut)
        if not loop:
            k = start + m*(n-1)
            if mat not in self.slots:
                self.slots.append(mat)
            if paired:
                # Corresponding front and lining vertices along a folded textile.
                assert not m%2
                for j in range(m//2-1):
                    rim = (j,j+1,m-2-j,m-1-j)
                    self.f.extend((tuple(start+a for a in rim[::-1]),tuple(k+a for a in rim)))
                    self.ids.extend([self.slots.index(mat)]*2)
            else:
                self.f += [tuple(range(start+m-1, start-1, -1)), tuple(range(k, k+m))]
                self.ids.extend([self.slots.index(mat)]*2)
        self.shell.extend([len(self.first)-1]*(len(self.f)-fi))

    def mesh(self, name, angle=36):
        # Orient *each* island by its own signed volume, even for mirrored sections.
        xyz = np.array(self.v, np.float64)
        count = np.fromiter(map(len, self.f), int)
        idx = np.fromiter((i for f in self.f for i in f), int)
        corner = np.cumsum(count)-count
        base = np.repeat(corner, count-2)
        mid = np.arange(len(base)) + np.repeat(2*np.arange(len(count))+1, count-2)
        shell = np.repeat(self.shell, count-2)
        ref = xyz[np.array(self.first)[shell]]
        a, b, c = (xyz[idx[k]]-ref for k in (base, mid, mid+1))
        vol = np.bincount(shell, np.einsum('ij,ij->i', a, np.cross(b, c))) / 6
        assert np.all(np.isfinite(xyz)) and np.all(abs(vol) > 1e-11), (name, min(abs(vol)), np.argmin(abs(vol)), self.v[self.first[np.argmin(abs(vol))]:][:12])
        faces = [f[::-1] if rev else f for f, rev in zip(self.f, vol[self.shell] < 0)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], faces, shade_flat=False)
        assert not me.validate(verbose=True), name
        for key in self.slots:
            me.materials.append(material(key))
        me.polygons.foreach_set('material_index', np.array(self.ids, np.int32))
        me.update()
        me.set_sharp_from_angle(angle=radians(angle))
        uv_project(me, xyz)
        me.update()
        return me


def lin(a, b, n):
    return [a+(b-a)*k/n for k in range(n+1)]


def circle(n, phase=0):
    return [(cos(phase+tau*k/n), sin(phase+tau*k/n)) for k in range(n)]


def rounded(w, h, v):
    """Symmetric eased strip section (half width, half height, chamfer)."""
    return [(-w, -h+v), (-w+v, -h), (w-v, -h), (w, -h+v),
            (w, h-v), (w-v, h), (-w+v, h), (-w, h-v)]



def local(pivot=(0,0,0), yaw=0):
    c,s = cos(yaw),sin(yaw)
    a,b,h = pivot
    return lambda x,y,z:(a+x*c+y*s,b-x*s+y*c,z+h)


def box(p, mat, center, size, r=.002, at=None, edges=None):
    a,b,h = center
    x,y,z = [q*.5 for q in size]
    r = min(r,x*.68,y*.68,z*.68)
    if not r:
        pts = [[(a+u*x,b+v*y,h+t*z) for u,v in ((1,1),(1,-1),(-1,-1),(-1,1))] for t in (-1,1)]
    else:
        pts = [[(a+u,b+v,h+t) for u,v in rounded(x-k,y-k,r-.54*k)]
               for k,t in ((r,-z),(0.,-z+r),(0.,z-r),(r,z))]
    if at:
        pts = [[at(*q) for q in row] for row in pts]
    p.loft(pts,mat,edges=edges)


def section(p, mat, profile, a,b, at, edges=None):
    p.loft([[at(i,j,t) for i,j in profile] for t in (a,b)],mat,edges=edges)


def turned(p,mat,profile,at,n=16,facets=None,phase=0):
    rings=circle(n,phase)
    p.loft([[at(r*c,r*s,z) for c,s in rings] for r,z in profile],mat,edges=facets)


def annulus(p,mat,profile,at,n=24,edges=None,phase=0):
    p.loft([[at(r*c,r*s,z) for r,z in profile] for c,s in circle(n,phase)],mat,True,edges)


def torus(p,mat,r,t,at,n=24,k=6):
    annulus(p,mat,[(r+t*u,t*v) for u,v in circle(k)],at,n)


def frame(a,b):
    base = Vector(a)
    w = (Vector(b)-base).normalized()
    v = Vector((0,0,1)) if abs(w.z)<.94 else Vector((0,1,0))
    u = v.cross(w).normalized()
    v = w.cross(u)
    return lambda x,y,z:tuple(base+u*x+v*y+w*z)


def tube(p,mat,pts,r,n=8,closed=False,initial=(0,0,1)):
    # Parallel transport preserves the cross section on sloping bends and hanging cords.
    path = [Vector(q) for q in pts]
    row = []
    v = Vector(initial)
    profile = circle(n,pi/n) if type(n)==int else n
    for i,q in enumerate(path):
        f = path[i-1] if i or closed else q
        g = path[(i+1)%len(path)] if closed or i<len(path)-1 else q
        w = ((q-f).normalized()+(g-q).normalized()).normalized()
        if abs(v.dot(w))>.994:
            v = w.orthogonal().normalized()
        u = v.cross(w).normalized()
        v = w.cross(u)
        R = r[i] if isinstance(r,list) else r
        row.append([tuple(q+u*(x*R)+v*(y*R)) for x,y in profile])
    p.loft(row,mat,loop=closed)


def lens(p,mat,at,w,h,bend=0,fluted=False):
    """Carved rib through a teardrop. Local Z points to the tip, +Y towards the viewer."""
    bp = [(0,.12),(.14,.76),(.32,1),(.61,.75),(.85,.33),(1,.048)]
    if fluted:
        bp=[(0,.19),(.17,.65),(.34,1),(.395,.64),(.59,.9),(.66,.48),(.795,.56),(1,.05)]
    p.loft([[at((x*q+bend*u*u)*w,(y*q+.14*sin(pi*u))*w,u*h)
             for x,y in [(-1,0),(0,-.22),(1,0),(.67,.25),(0,.56),(-.66,.25)]]
            for u,q in bp],mat)


def mount(name,mesh,xyz,yaw=0):
    assert len(name)<=55 and re.fullmatch('R0[23]_[SC]_[A-Za-z0-9]+',name),name
    assert name not in bpy.data.objects and 1<=len(mesh.materials)<=8,name
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    x,d,z=xyz
    ob.location=(x,-d,z)
    ob.rotation_euler.z=yaw
    return ob


def finish(p,name,xyz=(0,0,0),yaw=0,angle=39):
    return mount(name,p.mesh(name,angle),xyz,yaw)


# R02. Keep every old walking triangle, each candle and all seven reflective surfaces.
def pool():
    p=Piece()
    # The floor is an irregular bond. Cover the gaps BELOW the old paving and the
    # rolled coping, including the larger missing corners at the threshold.
    for side in (-1,1):
        box(p,'Basalt',(side*2.117,22,-.045),(.508,8.46,.076),.004)
        box(p,'Basalt',(0,22+side*4.036,-.045),(3.81,.39,.076),.004)
        for j in range(13):
            d=18.501+(j+.5)*6.998/13
            box(p,'Ashlar',(side*2.148,d,.0025),(.449,6.998/13-.005,.018),.003)
            for x in (2.007,2.056,2.304):
                box(p,'Verdant',(side*x,d,.0113),(.018 if x!=2.056 else .044,6.998/13-.009,.005),.002)
            if j in (1,4,8,11):
                at=local((side*2.173,d,.011))
                turned(p,'Bronze',[(.076,-.004),(.083,.001),(.077,.005)],at,28)
                torus(p,'Brass',.065,.004,lambda x,y,z:at(x,y,z+.005),24)
                for u in range(-2,3):
                    v=.021*u
                    box(p,'Basalt',(0,v,.005),(.107-4*v*v*7,.01,.004),.001,at)
        for j in range(7):
            x=(j-3)*.528
            box(p,'Ashlar',(x,22+side*4.059,.001),(.523,.361,.021),.004)
            box(p,'Verdant',(x,22+side*3.98,.011),(.522,.032,.005),.002)
            box(p,'Verdant',(x,22+side*4.165,.011),(.522,.016,.005),.002)
    finish(p,'R02_S_SpillBed',(0,0,13))
    # Ashlar seams and a dark glazed band just above the actual wave plane.
    p=Piece()
    band=[(.042,-.595),(.024,-.595),(.011,-.548),(.011,-.178),(-.004,-.158),
          (-.004,-.127),(-.010,-.123),(-.010,-.099),(-.004,-.093),(.001,-.084),
          (.002,-.041),(-.008,-.032),(-.009,-.019),(-.004,-.013),(.006,-.008),(.04,-.008)]
    lip={3:'Verdant',4:'Verdant',5:'Patina',6:'Patina',7:'Verdant',8:'Verdant',
         9:'Basalt',10:'Bronze',11:'Bronze',12:'Bronze',13:'Verdant'}
    for side in (-1,1):
        for j in range(14):
            a=18.5+j*.5
            section(p,'Basalt',band,a+.002,a+.498,lambda x,z,d:(side*(1.526+x),d,z),lip)
        for j in range(6):
            a=-1.55+j*3.1/6
            section(p,'Basalt',band[4:]+[(.04,-.168)],a+.002,a+3.1/6-.002,
                    lambda y,z,x:(x,22+side*(3.476+y),z),{i-4:m for i,m in lip.items()})
        # Actual steps of rooms_up.r02, from either bank towards the pool.
        # All three are below the opaque water. Carry the register up the
        # two side returns, keeping the whole wading line at the old levels.
        e=22-side*3.5
        for j in range(3):
            z=-.17-.15*j
            nose=.34*(j+1)
            prof=[(-.132,-.022),(-.132,.001),(-.119,.006),(-.094,.007),
                  (-.087,.004),(-.068,.004),(-.064,.007),(-.036,.009),
                  (-.019,.008),(-.006,.006),(.005,.002),(.013,-.006),
                  (.016,-.017),(.015,-.028),(.011,-.033),(.009,-.069),
                  (.003,-.077),(-.012,-.079),(-.023,-.027)]
            # Hollow-out in the worn path, with a leaded bronze anti-slip
            # key behind the arris. The short return is set into the riser.
            for k in range(3):
                a=-1.364+k*(2.728/3)
                rows=[]
                for x in lin(a+.002,a+.907,10 if k==1 else 5):
                    wear=exp(-4.4*(x-.058*side)**2)*(.004+.0006*sin(x*8+j))
                    rows.append([(x,e+side*(nose+v-wear*.7),
                                  z+h-wear*max(0,1+min(h,0)*16)) for v,h in prof])
                p.loft(rows,'Ivory',edges={1:'Ashlar',2:'Ashlar',3:'Verdant',
                         4:'Bronze',5:'Bronze',11:'Ashlar',12:'Ashlar',
                         13:'Basalt',14:'Verdant',15:'Verdant'})
            # Small check stones are seated on the old treads, backed into
            # the existing glazed fascia. Their caps remain visible above
            # z=12.865 even at the deepest return. No strips cross the water.
            top=(-.006,-.052,-.097)[j]
            for bank in (-1,1):
                def at(u,v,h):
                    return bank*(1.454+u),e+side*(nose+v),h
                toes=[(z-.016,.073,.137,-.171),(z+.008,.084,.148,-.171),
                      (top-.045,.084,.149,-.171),(top-.032,.089,.157,-.166),
                      (top-.012,.091,.162,-.165),(top,.083,.154,-.165)]
                p.loft([[at(u,offset+v,h) for u,v in rounded(w,b,.018)]
                        for h,w,b,offset in toes],'Ashlar',edges={0:'Verdant',6:'Verdant'})
                # A soft-edged saddle follows the nose and wraps down each step.
                cap=[(-.089,-.019),(-.089,.001),(-.076,.006),(-.051,.006),
                     (-.046,.004),(-.03,.004),(-.026,.008),(-.011,.008),
                     (-.003,.004),(.002,-.004),(.002,-.017),(-.004,-.025),
                     (-.019,-.029),(-.026,-.018)]
                section(p,'Marble',cap,-.087,.081,
                        lambda v,h,u:at(u,v,top+h),{3:'Bronze',4:'Bronze',
                          5:'Bronze',9:'Ivory',10:'Verdant',11:'Verdant'})
                # One, two, then three individually seated ivory lozenges.
                box(p,'Verdant',(-.004,-.2,top-.002),(.125,.193,.009),.004,at)
                for k in range(j+1):
                    v=-.2+(k-j*.5)*.056
                    section(p,'Ivory',[(-.052,0),(-.016,-.021),(.015,-.021),
                            (.052,0),(.014,.021),(-.014,.021)],-.002,.0055,
                            lambda x,y,h:at(x-.004,v+y,top+h))
                    section(p,'Bronze',[(-.017,0),(0,-.012),(.017,0),(0,.012)],
                            .004,.007,lambda x,y,h:at(x-.004,v+y,top+h))
    finish(p,'R02_S_VerdigrisTide',(0,0,13))
    # Inner border follows the original eight side stones. Keep candles and pier plinths clear.
    p=Piece()
    for j in range(8):
        a=-3.9+j*.975
        profile=[(-.03,.014),(-.035,.021),(-.035,.026),(-.032,.031),(-.027,.034),
                 (-.008,.034),(-.004,.031),(.001,.031),(.004,.034),(.132,.034),
                 (.136,.031),(.145,.031),(.148,.034),(.164,.034),(.171,.027),(.171,.014)]
        section(p,'Verdant',profile,a+.01,a+.965,lambda r,z,t:(r,t,z),
                {2:'Marble',3:'Marble',4:'Marble',5:'Ashlar',6:'Ashlar',8:'Verdant',
                 9:'Bronze',10:'Bronze',11:'Bronze',12:'Marble',13:'Marble'})
        for k in range(3):
            b=a+.16+k*.326
            # Split wave motif. Each ivory lozenge trails its own smaller green stone.
            for flip in (-1,1):
                pts=[(0.,-.143),(.016,-.117),(.034,-.070),(.038,-.028),(.032,.010),
                     (.011,.055),(.024,-.012),(.022,-.055),(.014,-.106)]
                section(p,'Marble',pts,.033,.036,
                        lambda x,y,h:(.066+flip*x,b+flip*y,h))
            section(p,'Bronze',[(0,-.042),(.011,-.003),(0,.042),(-.011,.003)],
                    .033,.037,lambda x,y,h:(.066+x,b+y,h))
    mesh=p.mesh('R02_CopingWave',34)
    for side in (-1,1):
        mount('R02_S_Wave'+('East' if side>0 else 'West'),mesh,(side*1.591,22,13),0 if side>0 else pi)
    p=Piece()
    for i in range(3):
        x0=(i-1)*3.1/3
        for u,w,m in ((.061,.021,'Verdant'),(.089,.012,'Bronze'),(.254,.018,'Verdant'),
                      (.218,.044,'Verdant'),(.178,.013,'Verdant')):
            box(p,m,(x0,u,.030),(1.009,w,.007),.002)
        for k in range(9):
            x=x0+(k-4)*.11
            section(p,'Ivory',[(0,-.019),(.047,0),(0,.019),(-.047,0)],.032,.0355,
                    lambda a,b,z:(x+a,.218+b,z))
    mesh=p.mesh('R02_ThresholdSet')
    for i in range(2):
        mount('R02_S_Threshold'+str(i),mesh,(0,25.5-7*i,13),pi*i)



def bench():
    """Stone corbels, three open pigeonholes and a shallow returned splashback."""
    p=Piece()
    for k in range(3):
        t=1.05*(k-1)
        half=.525 if k==1 else .560
        t+=.035*(k-1)
        profile=[(-.358,.402),(-.372,.412),(-.373,.425),(-.366,.432),
                 (-.37,.439),(-.396,.445),(-.401,.458),(-.398,.473),
                 (-.39,.48),(.385,.48),(.389,.478),(.389,.414),(.36,.402)]
        section(p,'Marble',profile,t-half+.002,t+half-.002,lambda x,z,d:(x,d,z),
                {0:'Verdant',1:'Verdant',2:'Verdant',3:'Bronze',4:'Ashlar'})
        box(p,'Verdant',(.354,t,.565),(.074,2*half-.005,.21),.009)
        box(p,'Ivory',(.317,t,.552),(.012,2*half-.052,.105),.004)
        box(p,'Ashlar',(.347,t,.691),(.103,2*half-.004,.05),.009)
        box(p,'Basalt',(.05,t,.049),(.653,2*half-.006,.104),.011)
        box(p,'Ashlar',(.055,t,.121),(.682,2*half-.004,.051),.005)
        box(p,'Verdant',(.045,t,.16),(.678,2*half-.006,.03),.006)
        box(p,'Basalt',(.351,t,.288),(.064,2*half-.004,.231),.005)
        # Sunk horizontal shelf, leaving room for a soap dish and rolled cloth.
        box(p,'Oak',(.023,t,.217),(.654,2*half-.094,.032),.005)
        box(p,'Bronze',(-.304,t,.215),(.009,2*half-.09,.022),.003)
        for side in (-1,1):
            # The stone soffit bears on the cantilevered legs, without blocking the recess.
            poly=[(0,.386),(.143,.378),(.252,.359),(.321,.326),
                  (.388,.284),(.428,.258),(.461,.249),(.511,.249),(.511,.407),(0,.407)]
            section(p,'Ashlar',poly,-.307,-.258,lambda d,z,x:(x,1.05*(k-1)+side*d,z))
    for j in range(4):
        d=(j-1.5)*1.05
        box(p,'Ashlar',(.065,d,.264),(.548,.115,.301),.009)
        path=[(-.352,.145),(-.352,.196),(-.293,.208),(-.273,.238),(-.273,.278),
              (-.289,.316),(-.321,.335),(-.354,.342),(-.36,.36),(-.372,.371),
              (-.372,.396),(-.347,.411),(-.159,.411),(-.159,.144)]
        section(p,'Ivory',path,d-.068,d+.068,lambda x,z,t:(x,t,z),
                {0:'Verdant',1:'Ashlar',7:'Ashlar',8:'Verdant',9:'Verdant',10:'Ashlar'})
        for i in range(3):
            lens(p,'Ashlar',lambda x,y,z:(-.273-y-.041*(z/.105)**3,d+x+.034*(i-1),.233+z),
                 .013,.105,.5*(i-1))
    mesh=p.mesh('R02_WashStand',37)
    for side,label in ((-1,'West'),(1,'East')):
        for j,t in enumerate((19.5,24.5)):
            mount('R02_S_Arcade'+label+str(j+1),mesh,(side*5.11,t,13),0 if side==1 else pi)


def washbowl():
    # The existing Ø.52 water discs intersect the rolled inner wall by 1 mm at +.180.
    p=Piece()
    foot=[(.102,0),(.159,0),(.167,.004),(.169,.011),(.159,.018),(.149,.023),
          (.127,.024),(.125,.012),(.102,.009)]
    annulus(p,'Bronze',foot,local(),40,{2:'Brass',3:'Brass'})
    contour=[(.10,.018,0),(.148,.018,0),(.169,.025,0),(.189,.04,.002),
             (.214,.061,.003),(.238,.092,.004),(.253,.121,.003),
             (.266,.153,.001),(.274,.172,0),(.284,.195,0),(.303,.201,0),
             (.322,.202,0),(.331,.206,0),(.333,.214,0),(.329,.22,0),
             (.324,.222,0),(.318,.217,0),(.298,.215,0),(.279,.21,0),
             (.27,.204,0),(.259,.18,0),(.249,.157,0),(.223,.103,0),
             (.204,.078,0),(.167,.050,0),(.14,.039,0),(.096,.039,0)]
    p.loft([[(c*(r+a*cos(tau*k/4)),s*(r+a*cos(tau*k/4)),z) for k,(c,s) in enumerate(circle(64))]
            for r,z,a in contour],'Copper')
    annulus(p,'Bronze',[(.267,.152),(.271,.148),(.279,.168),(.279,.177),
            (.274,.18),(.267,.169)],local(),48,{2:'Brass'})
    torus(p,'Brass',.304,.0035,local((0,0,.215)),48,5)
    # Repoussé leaves hug the hammered exterior between foot ring and rolled shoulder.
    for i,(u,v) in enumerate(circle(16)):
        def skin(x,y,z):
            r=.178+.88*z+.011*sin(z/.112*pi)+y
            return (r*u-v*x,r*v+u*x,.039+z)
        lens(p,'Bronze' if i%4==0 else 'Copper',skin,.024,.112)
    for side in (-1,1):
        # Twin bail handles cast onto riveted rosette ears, tangential to wall.
        for flip in (-1,1):
            at=lambda x,y,h:(flip*.067+x,side*(.264+h),.165+y)
            turned(p,'Bronze',[(.03,-.007),(.036,.009),(.035,.017),(.024,.021),(.014,.026)],at,12)
            turned(p,'Brass',[(.012,.024),(.012,.029),(.007,.035)],at,8)
        path=[(x,side*y,z) for x,y,z in [(-.067,.278,.16),(-.081,.304,.151),
              (-.088,.327,.14),(-.082,.356,.127),(-.058,.371,.122),(-.026,.379,.12),
              (.026,.379,.12),(.058,.371,.122),(.082,.356,.127),(.088,.327,.14),
              (.081,.304,.151),(.067,.278,.16)]]
        tube(p,'Bronze',path,.011)
        turned(p,'Brass',[(.01,-.038),(.015,-.032),(.014,-.028),(.017,0),(.014,.028),(.015,.032),(.01,.038)],
               lambda x,y,h:(h,side*(.379+x),.12+y),10)
    mesh=p.mesh('R02_ChasedCopper',48)
    for i,t in enumerate((18.45,19.5,20.55,23.45,24.5,25.55)):
        mount('R02_C_EwerBasin%02d'%(i+1),mesh,(5.08,t,13.48),(.043,-.09,.016,-.116,.06,-.031)[i])


def dipper():
    p=Piece()
    # The dipped cup projects above the real water. Its long handle bears on the inner rim.
    turned(p,'Copper',[(.028,.016),(.048,.022),(.076,.047),(.091,.078),(.096,.103),
        (.102,.113),(.099,.12),(.092,.122),(.089,.115),(.086,.082),(.072,.052),
        (.046,.031),(.024,.026)],local(),36)
    torus(p,'Brass',.096,.004,local((0,0,.118)),36)
    # Offset ferrule meets two points on the vessel and carries the handle across its lip.
    a=(-.074,0,.091)
    end=(-.627,0,.206)
    at=frame(a,end)
    turned(p,'Bronze',[(.022,-.011),(.03,.012),(.024,.044),(.012,.072),(.011,.187),
                        (.014,.216),(.017,.232),(.017,.284),(.021,.289),(.018,.312)],at,14)
    for y in (-1,1):
        tube(p,'Brass',[(-.055,y*.057,.058),(-.079,y*.04,.072),(-.096,y*.019,.103),(-.115,0,.117)],.009)
    turned(p,'Walnut',[(.015,.285),(.02,.307),(.026,.325),(.018,.354),(.017,.452),
               (.022,.563),(.03,.588),(.026,.612),(.019,.621)],at,18)
    for w,r in ((.319,.027),(.365,.019),(.55,.024),(.594,.031)):
        turned(p,'Brass',[(r-.003,w-.007),(r,w-.004),(r,w+.004),(r-.003,w+.006)],at,16)
    turned(p,'Bronze',[(.025,.61),(.022,.622),(.011,.641)],at,16)
    torus(p,'Brass',.027,.005,lambda x,y,z:at(x,z,y+.665),20)
    finish(p,'R02_C_DippingLadle',(5.10,20.50,13.572),-.48,47)


def soap_and_jars():
    p=Piece()
    # Under the lip of the fourth stand. A scoop mark and the lifted cover of the soap pot.
    turned(p,'Earth',[(.065,0),(.079,.003),(.095,.023),(.101,.046),(.098,.06),
                       (.101,.066),(.098,.072),(.089,.071),(.085,.052),(.069,.031),(.054,.022)],local(),36)
    torus(p,'Verdant',.098,.004,local((0,0,.056)),36)
    for j in range(4):
        r=.085-.019*j
        if j==0:
            rows=[[(x*r,y*r,.036) for x,y in circle(32)]]
        rows.append([(x*r,y*r,.066+.008*j/3-.016*exp(-((x*r+.038)**2+(y*r-.024)**2)/.0007)
                      +.002*cos(x*4+y*3)) for x,y in circle(32)])
    p.loft(rows,'Wax')
    turned(p,'Oak',[(.074,.001),(.099,.001),(.103,.008),(.101,.012),(.078,.02),
                    (.027,.022),(.016,.03),(.022,.04),(.017,.047)],local((-.039,.219,-.0014)),28)
    torus(p,'Bronze',.076,.003,local((-.039,.219,.0186)))
    finish(p,'R02_C_SoftSoap',(5,23.4,13.233),angle=47)
    p=Piece()
    # Two high-shouldered jugs frame the water service from a stone ledge over the centre bowl.
    box(p,'Verdant',(0,0,-.039),(.379,.86,.076),.009)
    box(p,'Ashlar',(-.005,0,-.021),(.401,.874,.036),.007)
    for sign in (-1,1):
        section(p,'Ivory',[(.19,-.07),(-.16,-.07),(-.147,-.122),(-.08,-.142),
                (.021,-.206),(.083,-.281),(.109,-.378),(.19,-.391)],
                .25*sign-.063,.25*sign+.063,lambda x,z,d:(x,d,z),{1:'Verdant'})
    for j,y0 in enumerate((-.198,.207)):
        sc=(1,.82)[j]
        at=lambda x,d,z:(x*sc,y0+d*sc,z*sc-.003)
        turned(p,'Bronze',[(.092,0),(.128,.004),(.132,.015),(.121,.029),(.073,.038),(.083,.062)],at,32)
        turned(p,'Copper' if j==0 else 'Verdant',[(.08,.041),(.12,.075),(.142,.123),(.146,.176),
               (.132,.229),(.104,.277),(.076,.3),(.061,.326),(.052,.363),
               (.051,.422),(.066,.45),(.069,.47),(.056,.471),(.044,.432),(.04,.372),(.05,.317)],at,40)
        for r,h in ((.132,.226),(.064,.327),(.06,.341),(.056,.417),(.069,.467)):
            torus(p,'Brass',r,.005,lambda x,d,z:at(x,d,z+h),28)
        tube(p,'Bronze',[at(x,0,z) for x,z in [( .115,.205),(.157,.216),(.19,.26),
             (.188,.333),(.159,.39),(.115,.423),(.067,.421),(.051,.393)]],
             [.014,.012,.016,.019,.015,.013,.012,.015],10)
        # Upturned spout with open bore.
        profile=[(-.093,.247,.044),(-.126,.282,.038),(-.15,.329,.029),(-.168,.388,.022),
                 (-.189,.421,.022),(-.217,.44,.027),(-.22,.45,.031),(-.22,.45,.022),
                 (-.217,.44,.018),(-.189,.421,.014),(-.168,.388,.014),(-.15,.329,.018)]
        p.loft([[at(x+r*c,d*r,z) for c,d in circle(16)] for x,z,r in profile],'Bronze')
        for c,t in circle(12):
            def petal(x,d,z):
                r=.115+.029*sin(pi*(z/.145+.07))+d
                return at(r*c-x*t,r*t+x*c,z+.081)
            lens(p,'Brass',petal,.013,.143)
    finish(p,'R02_C_Aquamaniles',(5.31,19.5,14.233),angle=48)


def folded(p,at,seed,mat):
    # A folded pad with a split front edge instead of a chamfered cuboid.
    profile=[(-.185,-.011),(-.18,-.018),(-.163,-.022),(-.085,-.022),
        (.038,-.022),(.164,-.021),(.191,-.016),(.2,-.009),
        (.198,-.004),(.185,.001),(.193,.004),(.195,.012),(.19,.017),
        (.174,.021),(.116,.022),(.032,.024),(-.062,.025),(-.135,.022),
        (-.173,.018),(-.187,.013),(-.19,.005)]
    rows=[]
    for d in [-.16,-.153,-.143,-.135,-.13,-.119,-.115,-.096,-.044,.008,.054,.096,.13,.153,.161]:
        t=abs(d)/.16
        rows.append([at(x*(1-.05*t**12)+.009*sin(16*d+seed)+.002*sin(x*24+seed),
            d+.004*sin(18*x+seed),z*(1-.52*t**14)+.0019*sin(4*seed+x*32+d*24))
            for x,z in profile])
    # Colored weft woven into the edge, crossing both layers of the fold.
    colors={'Pearl':'Cord','Linen':'Indigo'}
    m=colors[mat]
    start=len(p.ids)
    p.loft(rows,mat,edges={8:'Cord',9:'Cord'})
    if m not in p.slots:
        p.slots.append(m)
    for i in (3,5):
        a=start+i*len(profile)
        p.ids[a:a+len(profile)]=[p.slots.index(m)]*len(profile)


def cloths():
    for bay,origin in enumerate((19.5,24.5)):
        p=Piece()
        for j,(t,count) in enumerate((((-1.02,2),(-.11,4),(.835,3)),((-.86,4),(.095,4),(1.01,2)))[bay]):
            for i in range(count):
                seed=i+4*j+bay*13
                h=.021+i*.043
                if bay==1 and j==1 and i>1:
                    h+=.012
                at=local((.019+.031*cos(seed*3),t+.02*sin(7*seed+2),h),.1*sin(seed*5))
                folded(p,at,seed,'Linen' if (seed%3) else 'Pearl')
        finish(p,'R02_C_FoldedStack'+str(bay+1),(-5.1,origin,13.48),angle=58)
    p=Piece()
    # A strip of the discarded linen has caught under the new white stack.
    # Its worn corner hangs beyond the front roll of the bench.
    profile=[(-.164,.091),(-.043,.09),(.091,.09),(.201,.09),(.27,.086),(.308,.074),
             (.346,.047),(.38,.028),(.405,.021),(.421,.013),(.432,-.011),(.437,-.049),
             (.44,-.083),(.445,-.119),(.447,-.142),(.453,-.188),(.452,-.202),(.453,-.21)]
    rows=[]
    def old(u,i):
        x,z=profile[i]
        a=max(0,min(1,(i-4)/6))
        f=.015*sin(3*pi*u+i*.095)+.006*cos(5*pi*u)+.003*sin(8*pi*u-.14*i)
        return (x+a*f+.04*a*max(0,(i-12)/5)*u,.152*u+.018*a*sin(i*.15+2*u),
            z+.004*sin(5*u)+a*.024*(u+.28*sin(u*4))-.036*exp(-14*(u+.46)**2)*(i/17)**6)
    for i in range(len(profile)):
        row=[old(u,i) for u in lin(-1,1,30)]
        dx,dz=profile[min(i+1,len(profile)-1)]
        bx,bz=profile[max(i-1,0)]
        scale=.009/hypot(dx-bx,dz-bz)
        rows.append(row+[(x+(bz-dz)*scale,d,z+(dx-bx)*scale) for x,d,z in row[::-1]])
    p.loft(rows,'Linen',paired=True,edges={0:'Cord',30:'Cord',32:'Wine',58:'Wine'})
    # A half unpicked chain stitch, two surviving leaves and the pulled end of the thread.
    for i in (13,14):
        tube(p,'Wine',[tuple(Vector(old(u,i))+Vector((.009,0,0))) for u in lin(-.96,.04 if i==13 else -.31,22)],.0023,5)
    for k in (-.68,-.43):
        a,b,c=old(k,14)
        for s in (-1,1):
            tube(p,'Wine',[(a+.009,b,c),(a+.01,b+s*.013,c-.012),
                 (a+.01,b+s*.009,c-.019),(a+.009,b,c-.028)],.00195,5)
    a,b,c=old(-.31,14)
    tube(p,'Wine',[(a+.009+x,b+d,c+z) for x,d,z in [(0,0,0),(.013,.008,-.004),
         (.037,.012,-.033),(.031,.023,-.074),(.026,.038,-.079),(.027,.042,-.06),
         (.042,.021,-.061),(.049,.013,-.092),(.045,-.004,-.128),(.056,-.012,-.143)]],.0019,6)
    finish(p,'R02_C_MendedCorner',(-5.1,24.6,13.48),angle=65)

    p=Piece()
    for side in (-1,1):
        at=lambda x,y,z:(-.172+z,side*.529+x,y)
        turned(p,'Bronze',[(.052,-.006),(.068,.004),(.069,.018),(.054,.025),
               (.029,.034),(.021,.059),(.019,.139),(.032,.153),(.039,.174),(.029,.2)],at,14)
        torus(p,'Brass',.052,.004,lambda x,y,z:at(x,y,.026+z),16)
        turned(p,'Brass',[(.03,.548),(.044,.559),(.035,.573),(.026,.584),
                (.039,.597),(.026,.621),(.009,.632)],lambda x,y,z:(x,side*z,y),14)
    turned(p,'Oak',[(.027,-.571),(.027,.571)],lambda x,y,z:(x,z,y),18)
    mesh=p.mesh('R02_TowelRail')
    for bay,origin in enumerate((18.49,25.48)):
        mount('R02_C_BracketRail'+str(bay),mesh,(-5.328,origin,14.356))
        p=Piece()
        for j in range(2):
            seed=4*bay+j
            # From the short tail up over the round rail and down the longer damp side.
            path=[(-.053-.014*k,-.072-.422*k-.074*k*j,-1,k) for k in lin(1,0,7)]
            path += [(.027*sin(v),.027*cos(v),0,0) for v in lin(-pi*.5,pi*.5,10)]
            path += [(.052+.079*k,-.069-(.594-.088*j+.037*bay)*k,1,k)
                     for k in [0,.08,.17,.26,.37,.47,.56,.66,.8,.849,.864,.881,.91,.98,1]]
            rows=[]
            for i,(x,z,side,t) in enumerate(path):
                bx,bz=path[max(0,i-1)][:2]
                fx,fz=path[min(i+1,len(path)-1)][:2]
                norm=.006/hypot(bx-fx,bz-fz)
                row=[]
                for u in lin(-1,1,28):
                    a=3.25*pi*u+.37*seed+.47*t+.37*t*sin(pi*u)
                    wave=.019*sin(a)+.005*cos(2*a+.3)
                    row.append((x+wave*(.055+.95*t**.48)+.007*t*sin(6*t+u),
                       .236*(2*j-1)+.194*(1-.061*t)*u+.022*t*cos(4.3*u+seed)*.45,
                       z+t*(.014*cos(a)+.027*u*cos(seed+.4))+.003*sin(u*9+seed)))
                rows.append(row+[(x+(bz-fz)*norm,d,z+(fx-bx)*norm) for x,d,z in row[::-1]])
            start=len(p.ids)
            p.loft(rows,'Pearl' if j==bay else 'Linen',paired=True,edges={0:'Cord',27:'Cord',30:'Cord'})
            color='Wine' if seed%2 else 'Indigo'
            if color not in p.slots:
                p.slots.append(color)
            for row in (-6,-4):
                a=start+(len(rows)+row)*len(rows[0])
                p.ids[a:a+len(rows[0])]=[p.slots.index(color)]*len(rows[0])
        finish(p,'R02_C_DryingLinen'+str(bay),(-5.328,origin,14.356),angle=62)


# R03. Base flight: 28 rises in five metres, .30 m run. The top of the original
# hand rail is 1.061 m in vertical section above this pitch line.
def stairs():
    stone=Piece()
    wood=Piece()
    slope=5/8.4
    for side in (-1,1):
        p=stone
        def outer(x,z,t):
            return (side*(6.626+x),32.2+t,13-slope*t+z)
        # A deep stringer bridges the old gap between the treads and the outside wall.
        # Cope it around each bundled shaft instead of running through the round shafts.
        points=(.012,.86,1.102,1.826,2.61,3.49,4.34,5.15,6.11,6.77,7.494,8.39)
        for i,(a,b) in enumerate(zip(points,points[1:])):
            w=.07 if i in (2,9) else .375
            profile=[(-.005,-.39),(-.005,.089),(.001,.105),(.01,.11),(.01,.13),
                (-.009,.142),(-.011,.159),(-.006,.165),(.009,.172),(.014,.197),
                (.003,.215),(-.01,.227),(-.013,.252),(.003,.267),(.029,.28),(w,.28),(w,-.39)]
            section(p,'Ashlar',profile,a+.003,b-.003,outer,
                    {0:'Basalt',1:'Verdant',2:'Verdant',3:'Verdant',5:'Bronze',
                     10:'Ivory',11:'Ivory',12:'Ivory',13:'Ivory'})
        # Compensate for the bundled piers at 33 2/3 and 39 1/3.
        for t in (1.46667,7.13333):
            section(p,'Basalt',[(.05,-.36),(.05,.227),(.087,.239),(.36,.239),(.36,-.36)],
                    t-.36,t+.36,outer)
        def inner(x,z,t):
            return (side*(3.63+x),32.2+t,13-slope*t+z)
        for i in range(9):
            a=.9333333333*i
            # Shadow reveal against the tall blank spandrel and the tread edge.
            section(p,'Verdant',[(-.133,-.304),(-.16,-.287),(-.18,-.267),(-.18,-.222),
                (-.174,-.211),(-.174,-.179),(-.164,-.164),(-.142,-.164),(-.123,-.181)],
                max(.19,a+.004),a+.93,inner,{1:'Ashlar',2:'Ivory',4:'Bronze'})
            section(p,'Verdant',[(.14,.132),(.16,.147),(.16,.18),(.146,.193),(.134,.191)],
                    max(.17,a+.003),min(a+.93,8.28),inner,{2:'Bronze'})
        # The polished part is restricted to the grasped outside arris.
        p=wood
        hand=[(-.102,1.025),(-.119,1.044),(-.117,1.069),(-.092,1.087),
              (-.053,1.094),(.025,1.101),(.082,1.098),(.106,1.093),(.119,1.081),
              (.121,1.067),(.119,1.05),(.099,1.032)]
        section(p,'Walnut',hand,.0,8.331,inner,{1:'Bronze',2:'Bronze',6:'Oak',7:'Honey',8:'Oak',9:'Bronze'})
        for i in range(1,9):
            start=8.4*i/9
            section(p,'Bronze',[(x*1.035,1.059+1.18*(z-1.059)) for x,z in hand],
                    start-.014,start+.014,inner,{7:'Gilt'})
        # Close the lower return at the stone newel and bind its neck.
        turn=local((3.63*side,40.7,8))
        annulus(p,'Bronze',[(.168,1.352),(.21,1.344),(.212,1.362),(.185,1.39),
                (.168,1.401),(.149,1.395)],turn,16,{2:'Gilt'})
        for h,m in ((.117,'Verdant'),(1.064,'Bronze')):
            for j in (-1,1):
                box(p,m,(3.63*side+.201*j,40.7,8+h),(.012,.351,.046),.004)
                box(p,m,(3.63*side,40.7+.201*j,8+h),(.351,.012,.046),.004)
    section(p,'Walnut',[(-.105,-.018),(-.117,.002),(-.093,.023),(-.049,.032),(.073,.032),
               (.103,.022),(.114,.006),(.105,-.018)],-3.56,3.56,lambda y,z,x:(x,32.06+y,14.003+z),{1:'Bronze',4:'Oak'})
    finish(stone,'R03_S_PitchedStringers',angle=34)
    finish(wood,'R03_S_PolishedRail',angle=43)
    # Coordinate the lower dais with the litter's bronze shoes. Octagonal courses
    # remain below the old walk plane except for the narrow gilded setting-out line.
    p=Piece()
    annulus(p,'Verdant',[(2.04,.007),(2.059,.007),(2.063,.016),(2.063,.08),
             (2.058,.091),(2.05,.1),(2.037,.1)],local(),8,{3:'Bronze',4:'Brass'},pi/8)
    annulus(p,'Verdant',[(1.844,.15),(1.867,.15),(1.876,.168),(1.861,.191),(1.86,.249),
            (1.877,.26),(1.877,.279),(1.862,.291),(1.849,.297),(1.837,.284)],
            local(),8,{1:'Ashlar',2:'Ivory',5:'Bronze',6:'Gilt'},pi/8)
    annulus(p,'Verdant',[(1.537,.297),(1.736,.297),(1.736,.303),(1.724,.304),
            (1.708,.305),(1.57,.305),(1.553,.304),(1.537,.303)],
            local(),8,{2:'Bronze',3:'Brass',5:'Bronze',6:'Brass'},pi/8)
    for c,s in circle(8):
        for j in range(-4,5):
            at=lambda x,d,z:(c*(1.51+x)-s*(.14*j+d),s*(1.51+x)+c*(.14*j+d),z+.305)
            section(p,'Brass' if j==0 else 'Marble',[(0,-.06),(.044,0),(0,.06),(-.044,0)],-.003,.002,at)
            if j==0:
                section(p,'Verdant',[(0,-.031),(.021,0),(0,.031),(-.021,0)],0,.004,at)
    finish(p,'R03_S_LitterDais',(0,38.4,8),angle=31)


def rim_panel(p,at,w,h,wood,metal,old,seed):
    # Framed field, a chamfered fillet followed by a relief-cut lancet.
    box(p,wood,(0,0,0),(w,.047,h),.005,at)
    box(p,'Ebony',(0,.026,0),(w-.039,.012,h-.041),.004,at)
    box(p,'Oak' if not old else 'Walnut',(0,.033,0),(w-.071,.016,h-.073),.006,at)
    r=w*.337
    hh=h*.34
    half=[(r,.19*hh),(.96*r,.43*hh),(.81*r,.62*hh),(.48*r,.76*hh),
          (.18*r,.86*hh),(0,hh)]
    outline=[(-r,-hh),(r,-hh)]+half+[(-x,z) for x,z in half[-2::-1]]
    tube(p,metal,[at(x,.042,z) for x,z in outline],.009,6,True,Vector(at(0,1,0))-Vector(at(0,0,0)))
    # Scalloped tendril incised into the panel. Old wood has lost the gilded heel.
    for side in (-1,1):
        tip=.72*r*side
        tube(p,'Bronze',[at(tip*x,.042,z*hh) for x,z in
             [(0,-.68),(.07,-.42),(.39,-.27),(.8,-.20),(1,.00),(.93,.19),(.76,.24),(.59,.2)]],.006,5)
        lens(p,metal,lambda x,y,z:at(.40*tip+x+side*z*.62,.042+y,-.4*hh+z),.017,.097,0,True)
    lens(p,'Honey' if old else 'Gilt',lambda x,y,z:at(x,.043+y,-.29*hh+z),.032,hh*.92,0,True)
    if not old or seed%2:
        for i in (-1,1):
            for j in (-1,1):
                turned(p,metal,[(.011,.019),(.012,.027),(.008,.031)],lambda a,b,z:at(
                    a+i*(w*.5-.019),z,b+j*(h*.5-.019)),6)


def carriage(old,put):
    p=Piece()
    wood='Walnut' if old else 'Oak'
    metal='Bronze' if old else 'Brass'
    # Solid-mortised posts continue through the chassis to four ground pads.
    # A shorter, scarfed rear pair on the retired litter clears the masonry.
    for side in (-1,1):
        for end in (-1,1):
            base=local((side*.607,end*.721,0))
            box(p,'Bronze',(0,0,.023),(.142,.147,.057),.009,base)
            box(p,'Ebony',(0,0,.13),(.121,.119,.177),.009,base)
            box(p,metal,(0,0,.069),(.128,.128,.029),.005,base)
            for z,wide,h in ((.207,.143,.052),(.368,.127,.106),(.94,.12,.08),(1.739,.15,.095)):
                box(p,wood,(0,0,z),(wide,wide,h),.007,base)
            shaft=[(.056,.407),(.057,.437),(.051,.449),(.048,.473),(.042,.51),(.043,.807),
                   (.058,.842),(.053,.872),(.058,.889),(.057,.922),(.06,.976),(.063,1.009),
                   (.042,1.045),(.036,1.11),(.039,1.521),(.051,1.565),(.06,1.581),(.058,1.601),
                   (.052,1.609),(.059,1.65),(.072,1.69),(.071,1.727)]
            turned(p,'Oak' if old else wood,shaft,base,12,phase=pi/12)
            for z,r in ((.427,.061),(.877,.06),(1.007,.065),(1.597,.062),(1.658,.069)):
                turned(p,metal,[(r-.007,z-.012),(r,z-.007),(r,z+.005),(r-.006,z+.011)],base,12,phase=pi/12)
            # Flutes on the upper portion of the corner stile.
            for a,b in circle(4,pi/4):
                lens(p,'Honey' if old else metal,lambda x,y,z:base((.037+y)*a-x*b,(.037+y)*b+x*a,1.14+z),.012 if old else .009,.345)
    for end in (-1,1):
        # Through crossbeam, with an upturned saddle under each litter pole.
        box(p,wood,(0,end*.603,.213),(1.756,.135,.13),.009)
        box(p,'Ebony',(0,end*.754,.285),(1.375,.102,.115),.007)
        box(p,metal,(0,end*.802,.29),(1.32,.014,.017),.003)
        for s in (-1,1):
            section(p,wood,[(.653,.214),(.673,.505),(.706,.57),(.849,.57),
                 (.872,.544),(.848,.437),(.82,.339),(.816,.237)],
                 -.064,.064,lambda x,z,y:(s*x,end*.603+y,z),{1:'Leather',2:'Leather'})
            box(p,'Bronze',(s*.781,end*.603,.547),(.205,.168,.046),.007)
            for z in (.214,.469):
                turned(p,metal,[(.025,-.017),(.025,.004),(.021,.016),(.008,.02)],
                       lambda x,y,h:(s*(.864 if z<.3 else .844)+s*h,.603*end+x,z+y),10)
    for s in (-1,1):
        box(p,wood,(s*.61,0,.261),(.107,1.5,.147),.009)
        box(p,metal,(s*.664,0,.285),(.014,1.417,.016),.002)
        for z in (.381,.946,1.721):
            box(p,wood,(s*.61,0,z),(.109,1.433,.09),.006)
            box(p,'Honey' if old else metal,(s*.665,0,z+.014),
                (.015,1.406,.027 if old else .017),.003)
        for y in (-.241,.241):
            box(p,wood,(s*.611,y,.662),(.088,.057,.514),.004)
    for i in range(7):
        box(p,wood if i!=1 else 'Walnut',((i-3)*.165,0,.304),(.164,1.467,.057),.003)
    for z in (.38,.947,1.723):
        box(p,wood,(0,-.724,z),(1.2,.109,.093),.007)
        box(p,metal,(0,-.779,z+.018),(1.182,.009,.016),.002)
    box(p,wood,(0,.722,1.723),(1.17,.111,.093),.005)
    # Protect the exposed end grain with nailed-on bronze cheeks.
    for x in (-1,1):
        for y in (-1,1):
            box(p,'Bronze',(x*.846,y*.603,.212),(.065,.147,.14),.008)
            for s in (-1,1):
                turned(p,metal,[(.014,-.003),(.016,.004),(.009,.01)],
                       lambda u,v,w:(x*.846+u,y*.603+s*(.073+w),.214+v),8)
    put('Joinery',p,38)
    p=Piece()
    for s in (-1,1):
        for i in (-1,0,1):
            rim_panel(p,lambda x,d,z:(s*(.608+d),.458*i+x,.663+z),.434,.496,wood,metal,old,i+s)
    for i in (-1,1):
        rim_panel(p,lambda x,d,z:(i*.281+x,-.729-d,.665+z),.557,.49,wood,metal,old,i)
    put('Relief',p,39)


def seat(old,put):
    p=Piece()
    wood='Walnut' if old else 'Oak'
    trim='Bronze' if old else 'Brass'
    for side in (-1,1):
        for d in (-.571,-.393):
            turned(p,wood,[(.046,.325),(.05,.343),(.029,.37),(.032,.505),(.047,.542),(.046,.565)],
                   local((side*.423,d,0)),10)
        box(p,wood,(side*.46,-.46,.607),(.079,.35,.128),.006)
        # Padded armrest on two turned balusters.
        for y in (-.49,.044):
            bottom=.557
            if y>0:
                turned(p,wood,[(.048,.326),(.052,.353),(.033,.37),(.027,.498),(.035,.542),
                        (.029,.569)],local((side*.474,y,0)),12)
            turned(p,trim,[(.029,bottom),(.029,.655),(.019,.704),(.018,.861),(.032,.9),(.033,.935)],
                   local((side*.474,y,0)),12)
        box(p,'Leather',(side*.471,-.236,.937),(.096,.696,.075),.017)
    box(p,wood,(0,-.488,.584),(.983,.31,.08),.009)
    box(p,'Ebony',(0,-.362,.613),(.861,.056,.108),.007)
    box(p,trim,(0,-.333,.616),(.828,.012,.012),.003)
    # Curved cushion crown and a cord buried in the seam. The sitting hollow is
    # asymmetric, leaving the centre of the litter and the old hide marker clear.
    top='Wine' if not old else 'Leather'
    for back in (False,True):
        def at(x,y,h):
            return (x,-.582-h*.19+y,h+1.044) if back else (x,-.49+y,.686+h)
        width=.398
        length=.365 if back else .152
        rows=[]
        for x in lin(-1,1,26):
            row=[]
            for c,s in circle(28):
                y=copysign(abs(c)**.48,c)
                q=copysign(abs(s)**.45,s)
                if back:
                    row.append(at(x*width*(1-.078*y**6),
                       .068*q*(1-.48*x**10)-.013*cos(13*x)*max(0,q),length*y*(1-.073*x**8)))
                else:
                    row.append(at(x*width*(1-.07*y**6),length*y*(1-.072*x**8),
                        q*.072*(1-.4*x**10)-.025*max(0,q)*exp(-4*((x+.17)**2+(y-.1)**2))+.004*sin(9*x+4*y)))
            rows.append(row)
        p.loft(rows,top)
        outline=[]
        for a,b in circle(48):
            x=copysign(abs(a)**.29,a)
            y=copysign(abs(b)**.32,b)
            outline.append(at(width*x,0,length*y) if back else at(width*x,length*y,0))
        tube(p,'Cord',outline,.0065,6,True,(0,1,0) if back else (0,0,1))
    for x in (-.19,0,.19):
        for z in (.93,1.155):
            y=-.582-.19*(z-1.044)+.068-.013*cos(13*x/.398)
            turned(p,trim,[(.016,-.01),(.019,.001),(.012,.011)],lambda a,b,h:(x+a,y+h,z+b),10)
    # A real backboard behind the seat. The upper pierced fanlight remains open.
    box(p,wood,(0,-.694,1.179),(1.093,.038,.412),.007)
    put('Squab',p,48)


def poles(old,put):
    p=Piece()
    metal='Bronze' if old else 'Brass'
    for side in (-1,1):
        def axle(x,y,d):
            return (side*.771+x,d,.62+y)
        # The retired pair is cut back to the wall. Bronze sleeves and a scarf
        # joint replace the square clipped ends of the 82 degree baseline prop.
        rear=1.57 if old else 2.365
        front=2.227 if old else 2.365
        path=[(-rear,.042),(-rear+.42,.048),(-.85,.061),(-.665,.061),(.657,.061),
              (.88,.061),(front-.47,.047),(front,.042)]
        p.loft([[axle(x,y,t) for x,y in rounded(w,w*.94,w*.39)] for t,w in path],
               'Walnut' if old else 'Oak',edges={3:'Oak',4:'Honey',5:'Oak'} if old else None)
        for end,L in ((1,front),(-1,rear)):
            at=lambda x,y,d:axle(x,y,end*d)
            # Repeated gripping has polished the leather. The old bindings have slipped.
            p.loft([[at(x,y,L+d) for x,y in rounded(w,w*.953,w*.396)]
                    for d,w in [(-.524,.0535),(-.513,.057),(-.488,.057),
                      (-.455,.0535),(-.21,.051),(-.145,.05),(-.102,.049),(-.072,.044)]],
                    'Leather' if old else 'Honey',edges={4:'Oak',5:'Oak'})
            for t in (-.496,-.458,-.132,-.108):
                turned(p,metal if t in (-.496,-.108) else 'Cord',
                       [(r*(1 if t<-.3 else .93),L+t+h) for r,h in ((.056,-.01),(.066,-.006),(.066,.006),(.056,.009))],at,12)
            cap=[(.058,-.103),(.064,-.097),(.067,-.081),(.061,-.071),(.059,-.013),
                 (.064,-.004),(.064,.02),(.053,.028),(.05,.052),(.031,.069),(.019,.071)]
            turned(p,'Bronze',[(r,L+t) for r,t in cap],at,16)
            for t,r in ((-.081,.065),(.017,.063)):
                torus(p,metal,r,.004,lambda x,y,z:at(x,y,z+L+t),16,5)
            turned(p,metal,[(.022,L+.064),(.027,L+.072),(.019,L+.081),(.008,L+.085)],at,10)
            # Rigid socket plate, twin bindings seated below the saddle, leather strip beneath.
            def tie(x,y,d):
                return at(x,y,d+.603)
            for sign in (-1,1):
                pad=[(-.065,-.108),(-.075,-.094),(-.075,.034),(-.057,.068),
                     (.057,.068),(.075,.034),(.075,-.094),(.065,-.108)]
                p.loft([[tie(x,y,z+sign*.049) for x,y in pad] for z in (-.021,.021)],'Leather')
            for j in range(4):
                tilt=(.037*side*end if old else .004)
                loop=[tie(x,y-.026,(j-1.5)*.029+tilt*(y/.115)) for x,y in rounded(.096,.123,.046)]
                tube(p,'Cord' if old else 'Bronze',loop,.0145,7,True,(0,1,0))
            x=.095*side
            for u in (-1,1):
                # Two interlocking half-hitches and one descending tail on each socket.
                tube(p,'Cord', [tie(x+side*r,y,z*u) for r,y,z in (
                     (.002,-.076,-.036),(.021,-.063,-.023),(.025,-.021,-.031),
                     (.009,-.004,-.018),(.012,-.018,.007),(.031,-.043,.017),
                     (.02,-.065,.029),(.004,-.08,.049))],.011,7)
            length=.188 if old and side<0 else .13
            tube(p,'Cord',[tie(x+side*r,y,z) for r,y,z in
                 ((.013,-.036,0),(.035,-.073,.018),(.033,-.107,.025),
                  (.024,-.121,.018),(.014,-length,.02))],.009,6)
            if old:
                for i in range(3):
                    tube(p,'Cord',[tie(x+side*r,y-length,z+i*.004) for r,y,z in
                        ((.014,.009,.016),(.014+i*.005,-.015,.011),(.009+i*.007,-.035,.02))],.003,5)
    put('Bearers',p,41)


def cap(old,put):
    p=Piece()
    # Beaded moulding returns around the corner posts.
    for side in (-1,1):
        for x,y,w,d in ((.625*side,0,.135,1.553),(0,.723*side,1.205,.136)):
            box(p,'Walnut',(x,y,1.795),(w,d,.099),.008)
            box(p,'Bronze',(x,y,1.762),(w+.012,d+.012,.022),.004)
        for end in (-1,1):
            at=local((.61*side,.728*end,0))
            turned(p,'Bronze',[(.062,1.695),(.077,1.72),(.079,1.78),(.069,1.82),(.063,1.854)],at,12)
    # Curved pavilion vs. the older, lower ridge canopy with leather-bound oak boards.
    contour=([(1.788,.727,.822),(1.815,.822,.929),(1.854,.84,.947),
              (1.877,.827,.931),(1.904,.782,.89),(1.924,.69,.837),
              (1.957,.56,.772),(2.005,.437,.689),(2.069,.309,.59),
              (2.143,.212,.489),(2.19,.13,.403),(2.207,.085,.358)] if old else
             [(1.788,.731,.826),(1.815,.844,.964),(1.851,.867,.985),
              (1.875,.854,.972),(1.893,.825,.937),(1.915,.721,.817),
              (1.947,.654,.752),(1.997,.579,.672),(2.065,.522,.61),
              (2.141,.475,.553),(2.207,.414,.484),(2.257,.349,.409),
              (2.304,.262,.307),(2.336,.191,.216),(2.354,.14,.155),
              (2.385,.1,.119)])
    def cross(w,h):
        return rounded(w,h,w*.303)
    shell=[[(x,d,z) for x,d in cross(w,h)] for z,w,h in contour]
    p.loft(shell,'Walnut' if old else 'Wine')
    if old:
        # Follow the full octagonal flare. A chord between courses 1 and 3
        # disappears inside course 2. Planed oak below a rolled metal lip
        # gives the retired chair a readable silhouette in the night light.
        rim=[(1.808,.769,.884),(1.808,.807,.919),(1.818,.838,.946),
             (1.83,.851,.958),(1.842,.853,.961),(1.848,.851,.958),
             (1.873,.843,.952),(1.884,.837,.943),(1.895,.813,.92),
             (1.907,.781,.893),(1.888,.766,.872),(1.844,.805,.909)]
        p.loft([[(*cross(w,h)[j],z) for z,w,h in rim] for j in range(8)],
               'Bronze',True,{1:'Oak',2:'Honey',3:'Brass',4:'Oak',5:'Honey',
                              6:'Brass',7:'Brass',8:'Oak'})
    else:
        for i,(a,b) in enumerate(((1,3),(3,4))):
            p.loft([[(x*q,d*q,z) for q in (1.008,.979) for x,d,z in
                    ([shell[a][j],shell[b][j]] if q>1 else [shell[b][j],shell[a][j]])]
                    for j in range(8)],'Bronze' if i==0 else 'Brass',True)
    metal='Brass' if old else 'Gilt'
    for i in range(8):
        pts=[row[i] for row in shell[3:]]
        tube(p,metal,pts,.019 if old else .016,7,initial=(0,1,0))
        # Hand-laid bronze straps meet the boss at the top.
        if i%2==1:
            continue
        mid=[tuple(.5*(Vector(row[i])+Vector(row[i+1]))) for row in shell[4:]]
        tube(p,'Leather' if old else 'Bronze',mid,.022,8)
        for k in range(1,len(mid)-1,2):
            x,d,z=mid[k]
            turned(p,metal,[(.021,z-.006),(.022,z+.02),(.011,z+.032)],local((x,d,0)),8)
    for side in (-1,1):
        for end in (-1,1):
            at=local((side*.675,end*.775,0))
            turned(p,'Bronze',[(.046,1.844),(.058,1.884),(.047,1.916),
                   (.028,1.939),(.035,1.958),(.016,1.989)],at,12)
            if not old or side*end>0:
                turned(p,metal,[(.015,1.978),(.029,2.015),(.02,2.047),(.005,2.078)],at,10)
    if old:
        box(p,'Bronze',(0,0,2.217),(.199,.778,.072),.013)
        for end in (-1,1):
            at=local((0,end*.341,0))
            turned(p,'Bronze',[(.057,2.244),(.079,2.271),(.067,2.299),(.032,2.316),
                 (.026,2.355),(.04,2.37),(.009,2.433)],at,14)
        tube(p,'Brass',[(0,d,2.248+.135*(1-(d/.33)**2)) for d in lin(-.33,.33,16)],.012,8)
    else:
        turned(p,'Bronze',[(.148,2.35),(.16,2.372),(.157,2.4),(.116,2.438),(.096,2.45),
                          (.083,2.48),(.107,2.494),(.112,2.513),(.065,2.544)],local(),32)
        torus(p,'Gilt',.151,.009,local((0,0,2.389)),32)
        # Open reliquary crown with a three-dimensional flame, readable in silhouette.
        torus(p,'Gilt',.164,.017,lambda x,y,h:(x,h,2.674+y),40,8)
        for i in (-1,1):
            lens(p,'Brass',lambda x,y,z:(x+i*(.151+.074*sin(z*19)),y,2.549+z),.031,.206,.2*i,True)
        for i in range(3):
            at=local((0,0,2.508),i*tau/3)
            p.loft([[at(r*co+.038*sin(t*5)*t,r*si+.05*sin(pi*t)*.77,t*.27)
                     for co,si in circle(12)] for t,r in
                     ((0,.018),(.2,.046),(.36,.048),(.59,.031),(.8,.019),(1,.002))],'Gilt')
    put('Pavilion',p,42)


def textiles(old,put):
    p=Piece()
    # A gathered tab at the rail spreads into a catenary, narrows at the tie
    # and opens again at knee height. Edging is part of the same cloth shell.
    def hanging(cross,nu,nv,thick,mat,accent,order,bands=(-2,),bound=True):
        rows=[]
        for t in (lin(0,1,nv) if isinstance(nv,int) else nv):
            row=[cross(u,t) for u in lin(0,1,nu)]
            back=[(x,y-thick,z) for x,y,z in row[::-1]]
            rows.append([order(*q) for q in row+back])
        slots={0:accent,2:accent,nu-1:accent,nu+1:accent,nu+3:accent,nu*2:accent}
        if not bound:
            slots={nu:accent,2*nu+1:accent}
        start=len(p.ids)
        p.loft(rows,mat,paired=True,edges=slots)
        for t in bands:
            a=start+(len(rows)+t)*len(rows[0])
            p.ids[a:a+len(rows[0])]=[p.slots.index(accent)]*len(rows[0])
    main='Wine' if not old else 'Scarlet'
    border='Gilt' if not old else 'Cord'
    for side in (-1,1):
        loose=old and side==1
        def folds(u,t):
            sag=.078 if loose else .018
            v=.521 if not old else .446+.112*side
            b=exp(-((t-v)/(.209 if loose else .157))**2)
            w=(.322 if loose else .314)*(1-.66*b)*(1-.405*t**1.55)
            a=.554-.004*t+.041*b
            x=a-w*(1-u)
            ripple=u*7.8*pi+.68*sin(pi*t)+.5*t+(.51 if old else .24)*side
            y=.756+(.033*sin(ripple)+.005*cos(2*ripple))*(1-.66*b)+.037*sin(pi*t)**2-.027*b
            y+=.039*t*t*(u-.2)+.015*(1-u)*sin(2*pi*t)
            z=1.717-(1.298-sag*side)*t-.013*sin(pi*u)*t**3+.016*t**4*cos(ripple)
            z+=.014*(1-u)*b*side if old else .006*(1-u)*b
            return (x,y,z)
        hanging(folds,32,25,.009,main,border,lambda x,y,z:(side*x,y,z))
        # Double-braided tie, pinned to the stile, weight at the low point.
        t=.521 if not old else .446+.112*side
        for dz in (.011,-.013):
            path=[]
            for u,v in circle(20):
                path.append((side*(.53+u*.111),.779+.078*v,folds(.5,t)[2]+dz+.04*u-.014*v))
            tube(p,'Cord' if old else 'Brass',path,.0125,7,True)
        x=.51*side
        z=folds(.5,t)[2]-.015
        tube(p,'Cord',[(x,.85,z),(x+.065*side,.882,z-.032),(x+.086*side,.887,z-.118),
                       (x+.075*side,.888,z-.191)],.009,7)
        at=local((x+.075*side,.888,z-.191))
        turned(p,'Bronze',[(.016,-.048),(.029,-.026),(.021,-.011),(.009,.013)],at,12)
        p.loft([[at(r*(1+.094*(-1)**j)*a,r*(1+.094*(-1)**j)*b,h+.009*a)
                for j,(a,b) in enumerate(circle(20))] for r,h in
                ((.017,-.039),(.024,-.056),(.026,-.098),(.039,-.158))],'Cord')
        # Keep a continuous blackout lining behind the three separate falls.
        # Ease the last few centimetres of cloth towards the grooves in
        # the head and sill, clear of the arms of the padded seat.
        turn=.35+side*.049 if old else .008+side*.095
        def orient(d,x,z):
            return side*x,d,z
        def sidefall(u,t):
            seat=sin(pi*t)
            wave=tau*(5.13*u+.31*sin(tau*u+turn)+.12*t*side)
            tuck=max(0,min(1,(1.418*abs(u-.5)-.642)/.049))
            tuck=tuck*tuck*(3-2*tuck)
            easing=max(0,min(1,(min(t,1-t)-.05)/.040))
            x=.565+easing*(.541+.006*seat*sin(wave)-.565)
            x=x*(1-tuck)+.602*tuck
            z=1.728-.768*t+(.042*sin(tau*(u+turn))-.01*cos(wave))*seat*t*t
            return (1.418*(u-.5),x,z)
        falls=(0,.05,.091,.122,.175,.348,.524,.728,.866,.896,.908,.95,1)
        hanging(sidefall,72,falls,.008,'Wine','Cord' if old else 'Brass',
                orient,bands=(-4,),bound=False)
        # Back light: full-length pressed pleats with their weight straight
        # down. The slot in the sill retains the lower hem of this panel.
        def pleat(u,t):
            wave=tau*((3.48 if old else 4.12)*u+.063*sin(pi*t)+.089*t*side)
            amp=.454+.536*sin(pi*t)**.52
            return (-.645+.426*u,.585+amp*(.018*cos(wave)-.003*cos(2*wave)),
                    1.711-.735*t+.023*sin(pi*u)*sin(pi*t))
        levels=(*lin(0,.843,13),.881,.895,.932,.958,1)
        braid='Cord' if old else 'Brass'
        hanging(pleat,36,levels,.007,main,braid,orient,bands=(-5,),bound=False)
        # Centre light: a cord lifts the middle of the hem into a pair of
        # weighted swags. The loose ends stay low. Horizontal compression
        # folds accumulate immediately above the pickup, behind the tracery.
        grip=(14+side*(3 if old else -1))/28
        def hoist(u,t):
            span=abs(u-grip)/(grip if u<grip else 1-grip)
            tension=(1-span**.72)**1.39
            lift=.117 if old else .211
            z=1.712-t*(.608+.055*side*(u-.5)-lift*tension)
            phase=tau*(t*2.55+t*t*1.28-.36*span+.29*tension)
            x=.583+.013*t*sin(phase)+.006*cos(4*pi*u+.39*t)
            return (.426*(u-.5),x,z)
        short=(*lin(0,.83,18),.875,.912,.952,.977,1)
        hanging(hoist,28,short,.007,'Scarlet',braid,orient,bands=(-3,),bound=False)
        d0,_,h0=hoist(grip,1)
        # Rolled edge and the braided lifting loop. Both ends of
        # the loop go into the top beam. Its bight turns under the corded hem.
        tube(p,braid,[orient(*hoist(u,1)) for u in lin(0,1,28)],.007,7)
        def strap(x,z):
            return orient(d0,x,z)
        tube(p,'Cord' if old else 'Brass',[strap(x,z) for x,z in
              ((.574,1.703),(.572,1.678),(.553,1.645),(.553,h0+.037),(.558,h0-.002),
               (.571,h0-.013),(.594,h0-.013),(.605,h0+.002),(.607,h0+.035),
               (.607,1.646),(.604,1.70))],1.,rounded(.0047,.012,.002),
               initial=(0,1,0))
        # Forward light: pull the entire leading edge towards the corner
        # stile. The tension fan converges at the half hitch, then drops
        # open again below it. The old chair's working knot has slipped.
        tied=.617+side*.073 if old else .552-side*.029
        def gather(u,t):
            pinch=exp(-((t-tied)/(.232 if old else .192))**2)
            width=.422*(1-(.574 if old else .689)*pinch)
            fan=tau*(3.18*u+.221*(t-tied)+turn+.216*sin(pi*t)*(1-u))
            slack=(1-.634*pinch)*min(1,.30+4.2*t)
            x=.584+(.019*sin(fan)+.003*cos(2*fan))*slack
            z=1.712-.666*t-.046*(1-u)*t*t+.016*t*t*cos(pi*u)
            return (.645-(1-u)*width,x,z)
        pull=(*lin(0,.872,22),.909,.952,.974,1)
        hanging(gather,32,pull,.007,'Scarlet',braid,orient,bands=(-3,),bound=False)
        # The bare edge faces the centre bay. Roll its hem and attach the
        # binding to the stile with a recessed bronze stud.
        tube(p,braid,[orient(*gather(0,t)) for t in pull],.007,7)
        left,_,zh=gather(0,tied)
        for dz in (-.008,.008):
            path=[orient(d,x,zh+dz+.106*(d-left)) for d,x in
                 ((.653,.628),(.613,.604),(left+.024,.603),(left-.003,.596),
                  (left-.008,.582),(left+.001,.565),(left+.034,.56),
                  (.602,.561),(.641,.576),(.653,.606))]
            tube(p,braid,path,.0081,7,True)
        zh+=.106*(.647-left)
        turned(p,'Bronze',[(.019,.614),(.024,.634),(.018,.648),(.009,.654)],
               lambda u,v,h:orient(.647+u,h,zh+v),10)
        # Offset the bias of each cut but keep the three bronze drops seated
        # at the troughs of the pelmet. A worn left-hand return hangs lower.
        heights=(.114,.099,.135) if old else (.091,.129,.101)
        def swag(u,t):
            d=1.403*(u-.5)
            k=min(2,max(0,int((d+.648)/.432)))
            v=max(0,min(1,(d+.648)/.432-k))
            skew=(.12,-.066,.081)[k]*side
            scallop=sin(pi*(v+skew*sin(pi*v)))**.81
            h=.079+(heights[k]+.009*side*(k-1))*scallop
            wave=pi*(16.2*u+.52*sin(tau*(u+turn))+.26*t)
            return (d,.675+.011*sin(wave)+.023*t+.006*scallop,
                    1.766-h*t-.006*t*cos(wave))
        hanging(swag,60,(0,.25,.53,.77,.912,1),.008,'Wine',border,lambda d,x,z:(side*x,d,z))
    # A soft, three-lobed festoon above the access opening.
    def head(u,t):
        wave=sin(pi*u)
        a=sin(8*pi*u+.8*wave)
        return (1.173*(u-.5),.813+.015*a+.035*t*wave+.011*sin(6*pi*t),
                1.759-t*(.083+.098*wave+.049*abs(sin(3*pi*u)))-.009*a)
    hanging(head,42,7,.009,main,border,lambda x,y,z:(x,y,z))
    put('Damask',p,65)


def glazing(old,put):
    # Slender gothic timber tracery casts shadows onto the side silk. The centre
    # of each fanlight stays open; a separate pierced grille closes only the rear.
    p=Piece()
    metal='Bronze' if old else 'Gilt'
    for side in (-1,1):
        for j in range(-1,2):
            y=j*.432
            for i in (-1,1):
                pts=[(side*.635,y+i*x,z) for x,z in
                      ((.215,.983),(.215,1.327),(.203,1.403),(.17,1.461),(.128,1.496),
                       (.079,1.511),(.036,1.538),(0,1.586))]
                tube(p,'Honey' if old else 'Oak',pts,.022,8,initial=(1,0,0))
                tube(p,'Brass' if old else metal,[(x+side*.019,d,z) for x,d,z in pts],
                     .008 if old else .006,6,initial=(1,0,0))
                if j==0:
                    lens(p,'Brass',lambda x,d,z:(side*(.658+d),i*.068+x+i*.47*z,1.51+z),.017,.119,.37*i,True)
        for y in (-.43,0,.43):
            # Drop on the curved pelmet's lower edge.
            turned(p,'Bronze',[(.006,1.488),(.019,1.52),(.012,1.533),(.009,1.564),
                   (.015,1.597),(.011,1.612)],local((side*.698,y,0)),8)
    box(p,'Walnut',(0,-.704,1.389),(1.14,.056,.043),.005)
    for i in range(-3,4):
        a=i*.146
        tube(p,metal,[(a+x,-.714,z) for x,z in ((0,1.402),(.066,1.526),(0,1.675),(-.066,1.526))],
             .01,6,True,(0,1,0))
    # One sculpted flame seal at the crest and a matching one on the outside back.
    for side,z,r,d in ((1,1.698,.068,.87),(-1,1.17,.161,-.728)):
        at=lambda x,y,h:(x,d+side*h,y+z)
        turned(p,'Bronze',[(r*.82,-.034),(r*1.05,-.012),(r,.009),(.83*r,.016)],at,24)
        torus(p,metal,r*.914,.008,lambda x,y,h:at(x,y,.014+h),28)
        lens(p,metal,lambda x,y,w:at(x,w-r*.65,.018+y),r*.31,r*1.35,.24)
        if side<0:
            for k in (-1,1):
                tube(p,metal,[(k*(.152+.343*t),-.726,z+.068*sin(2*pi*t)) for t in lin(0,1,14)],.009,6)
    put('Tracery',p,41)


CHAIRS=[((0,38.4,8.30),.12,'Procession'),((-5.1,31.30,13),radians(101),'Retired')]


def chairs():
    for old,(anchor,angle,label) in enumerate(CHAIRS):
        def put(name,part,angle_sharp):
            finish(part,'R03_C_'+label+name,anchor,angle,angle_sharp)
        carriage(old,put)
        seat(old,put)
        poles(old,put)
        cap(old,put)
        textiles(old,put)
        glazing(old,put)


def barricade():
    p=Piece()
    # Broken litters were laid across two carpenter's horses on the closed flight.
    # Their downhill legs are two rises longer than their uphill legs.
    def spar(a,b,width,depth,m,split=False):
        length=(Vector(b)-Vector(a)).length
        f=frame(a,b)
        points=rounded(width/2,depth/2,.005)
        rows=[[f(x,y,t) for x,y in points] for t in (.0,length-.121 if split else length)]
        if split:
            rows.append([f(x,y,length+.033*cos(i*2.7)) for i,(x,y) in enumerate(points)])
            for i in range(5):
                x=(i-2)*width*.17
                p.loft([[f(x+dx*w,depth*.18*sin(i*5)+dy*w,t)
                        for dx,dy in ((-.008,-.009),(.01,-.011),(.009,.012),(-.007,.003))]
                        for w,t in ((1,length-.051),(.81,length+.006),(.12,length+.033+i*.024))],'Honey')
        p.loft(rows,m)
    for k,x in enumerate((-6.147,-4.243)):
        top=13.62-.186*k
        for s,z,offset in ((32.362,12.812,.042),(32.96,12.455,-.042)):
            spar((x+offset,s,z),(x+offset,32.649,top+.058),.093,.122,'Oak')
        box(p,'Walnut',(x,32.647,top-.048),(.206,.217,.187),.009)
        box(p,'Iron',(x,32.647,top+.029),(.218,.24,.045),.004)
        for t in (-1,1):
            turned(p,'Bronze',[(.029,-.023),(.034,.006),(.02,.018)],
                   lambda a,b,h:(x+a,32.647+t*(.11+h),top-.048+b),10)
        for i in range(4):
            v=top-.161-i*.023
            tube(p,'Cord',[(x+a,32.652+b,v+.146*a) for a,b in rounded(.11,.155+.008*i,.055)],.013,7,True)
    spar((-6.487,32.645,13.767),(-4.026,32.645,13.524),.149,.152,'Walnut',True)
    spar((-6.314,32.794,12.891),(-4.157,32.794,13.736),.053,.145,'Bark',True)
    spar((-4.105,32.859,12.787),(-6.256,32.859,13.676),.083,.123,'Oak',True)
    for x,z in ((-6.159,13.619),(-4.239,13.682),(-5.278,13.268),(-4.27,12.858),(-6.133,12.97)):
        turned(p,'Iron',[(.014,-.18),(.014,.001),(.022,.009),(.021,.016)],lambda a,b,h:(x+a,32.904+h,z+b),8)
    # Remnant of the retainer stitched round a fractured spar.
    for i in range(6):
        tube(p,'Cord',[(-5.27+(i-3)*.024+x*.59,32.83+y,13.281+x)
             for x,y in rounded(.154,.097,.041)],.0125,6,True,(1,0,0))
    finish(p,'R03_C_SplinteredHorse',angle=36)
    # A wooden jack under the north end of the forward grip. Chisel-cut wedge
    # half driven beneath the jack at R03-A, with a loop through its projecting end.
    p=Piece()
    section(p,'Honey',[(-.202,-.008),(.127,-.008),(.142,.026),(.124,.119),
              (.089,.121),(-.196,.027)],-.062,.062,lambda d,z,x:(x,d,z),{2:'Bark'})
    section(p,'Oak',[(-.169,.027),(-.166,.134),(.021,.134),(.016,.094)],
            -.065,.065,lambda d,z,x:(x,d,z))
    tube(p,'Cord',[(.062*cos(t),.117+.14*sin(t),.061+.014*cos(t*2))
         for t in lin(0,pi,14)],.007,7)
    turned(p,'Bronze',[(.013,-.074),(.015,-.064),(.011,.064),(.016,.074)],
           lambda a,b,t:(t,.117+a,.062+b),10)
    box(p,'Walnut',(0,-.084,.15),(.156,.222,.052),.006)
    turned(p,'Oak',[(.077,.172),(.068,.209),(.043,.228),(.037,.435),(.055,.463),
               (.061,.499),(.066,.508)],local((0,-.082,0)),12)
    box(p,'Leather',(0,-.082,.529),(.145,.182,.069),.009)
    for h in (.194,.467):
        turned(p,'Bronze',[(.059,h-.012),(.071,h-.007),(.071,h+.009),(.059,h+.014)],
               local((0,-.082,0)),12)
    finish(p,'R03_C_HeelWedge',(-4.0,32.0,13),angle=36)


TAG=(-5.10,30.50,14.60)
TAG_YAW=.96


def tally():
    p=Piece()
    # The discarded tally has the same flame as the active litter, a broken
    # cancellation seal, five notches and a vacant rectangular cartouche on its back.
    silhouette=[(-.078,-.117),(-.066,-.142),(-.022,-.148),(0,-.136),(.026,-.149),
                (.063,-.139),(.078,-.117),(.078,.101),(.049,.128),(.019,.129),
                (.012,.143),(-.012,.143),(-.019,.129),(-.049,.128),(-.078,.101)]
    section(p,'Oak',silhouette,-.013,.013,lambda x,z,d:(x,d,z),{1:'Honey',2:'Honey',3:'Honey'})
    box(p,'Walnut',(0,-.014,-.011),(.127,.007,.208),.003)
    for i in (-1,1):
        for h in (-.116,.091):
            box(p,'Bronze',(0,i*.014,h),(.156,.009,.011),.002)
        for x in (-.061,.061):
            turned(p,'Brass',[(.006,.017),(.007,.021),(.004,.024)],lambda u,v,h:(x+u,i*h,.09+v),8)
        torus(p,'Bronze',.013,.004,lambda u,v,h:(u,i*(.014+h),.116+v),16)
    torus(p,'Brass',.041,.004,lambda u,v,h:(u,-.019+h,.018+v),24)
    lens(p,'Brass',lambda u,v,h:(u,-.019-v,h-.012),.018,.066,.18)
    for i in range(5):
        box(p,'Honey',(-.044+.022*i,-.019,-.079+.004*(i%2)),(.006,.005,.028),.002)
    box(p,'Cord',(0,.013,-.014),(.116,.006,.179),.002)
    for x in (-1,1):
        for y in (-1,1):
            box(p,'Wine',(.048*x,.016,-.014+.077*y),(.014,.003,.009),.0008)
    # A torn wax seal and the two cut tails are retained even before the variant imprint.
    for sign in (-1,1):
        path=[(.046+.026*cos(t),.017,.055+.024*sin(t)) for t in
             lin(.07+(sign+1)*pi*.5,pi-.06+(sign+1)*pi*.5,12)]
        tube(p,'Wine',path,.006,7)
    for j in (-1,1):
        tube(p,'Wine',[(x,.022,h) for x,h in [(.046,.078),(.056,.05),(.063,.037),
             (.078,.036),(.091,.024),(.099+j*.009,.006),(.099+j*.014,-.026-j*.01)]],.0035,6)
    # Real pierced hanger loop, tied through a bolt beneath the west eave.
    torus(p,'Brass',.023,.004,lambda u,v,h:(h,u,.136+v),20)
    for i in (-1,1):
        tube(p,'Cord',[(i*.003,u,z) for u,z in [(.006,.152),(.003,.167),(-.001,.181),
             (-.005,.19),(-.004,.211)]],.004,6)
    turned(p,'Bronze',[(.009,.183),(.019,.19),(.021,.197),(.011,.207),(.009,.248)],local(),12)
    finish(p,'R03_C_SurrenderTally',TAG,TAG_YAW,42)


def tally_imprint(back=False):
    """Variant insert for the A/B owner. Returns (mesh, position, yaw); no scene object.
    Hand-cut 礼毕 in two small seal squares. An X-reflected C mesh would reverse writing.
    """
    p=Piece()
    strokes=[
        [[(-.65,.9),(-.43,.71)],[(-.94,.51),(-.25,.54),(-.51,.14),(-.96,-.19)],
         [(-.57,.16),(-.58,-.91)],[(-.48,.08),(-.16,-.19)],
         [(.19,.91),(.16,-.57),(.24,-.77),(.74,-.76),(.91,-.65),(.92,-.35)]],
        [[(-.66,.91),(-.66,.12),(-.19,.25)],[(-.62,.62),(-.22,.62)],
         [(.17,.91),(.16,.22),(.24,.13),(.69,.13),(.82,.25),(.84,.39)],
         [(.76,.76),(.26,.51)],[(-.91,-.31),(.91,-.31)],[(0,.009),(0,-.92)]]]
    for index,paths in enumerate(strokes):
        for path in paths:
            tube(p,'Ink',[(x*.030,.0166,.026-index*.08+z*.033) for x,z in path],.00265,5,initial=(0,1,0))
    return (p.mesh('R03_TallySeal',40),(-TAG[0] if back else TAG[0],-TAG[1],TAG[2]),
            -TAG_YAW if back else TAG_YAW)


def pier_bands():
    # A carved overflow scale on the existing two columns. Outer radius never
    # exceeds the original octagonal plinth. No hardware protrudes into the dry lane.
    p=Piece()
    annulus(p,'Verdant',[(.455,.048),(.466,.048),(.469,.057),(.469,.084),
            (.466,.09),(.458,.09)],local(),8,{1:'Bronze',3:'Bronze'},pi/8)
    foot=[(.231,.45),(.277,.452),(.282,.467),(.277,.48),(.264,.486),
          (.26,.499),(.258,.519),(.249,.526),(.243,.533),(.237,.674),(.228,.675)]
    annulus(p,'Verdant',foot,local(),48,{1:'Ashlar',2:'Ivory',3:'Ivory',4:'Bronze',6:'Ashlar'})
    annulus(p,'Bronze',[(.228,.663),(.244,.664),(.248,.671),(.246,.681),(.24,.688),
                        (.228,.688)],local(),48,{2:'Brass'})
    for a,b in circle(16):
        def at(x,y,z):
            r=.241+y-.002*(z/.132)
            return a*r-b*x,b*r+a*x,.529+z
        lens(p,'Ivory',at,.032,.129,.025)
        for s in (-1,1):
            tube(p,'Bronze',[at(s*(.043-.014*cos(t)),.002,.006+.113*t/pi)
                             for t in lin(0,pi,6)],.0045,5)
    # The original room column has a short break where the bell begins.
    annulus(p,'Verdant',[(.223,2.329),(.246,2.329),(.254,2.34),(.256,2.374),
        (.269,2.383),(.263,2.399),(.225,2.399)],local(),48,{1:'Bronze',3:'Ashlar'})
    annulus(p,'Bronze',[(.317,2.421),(.33,2.423),(.33,2.435),(.317,2.438)],local(),48)
    mesh=p.mesh('R02_SplashRing',46)
    for x in (-2.35,2.35):
        mount('R02_S_PoolPier'+('E' if x>0 else 'W'),mesh,(x,22,13))


def embroidery():
    # Close-up distinctions: a shaped bronze vine on the ceremonial hood,
    # saddle-stitched repairs and the scar of a missing ornament on the retired one.
    for old,(anchor,angle,label) in enumerate(CHAIRS):
        p=Piece()
        for front in (-1,1):
            # Piecewise linear depth on the broad panels of the canopy.
            profile=([(1.904,.890),(1.924,.837),(1.957,.772),(2.005,.689),
                      (2.069,.590),(2.143,.489),(2.19,.403)] if old else
                     [(1.893,.937),(1.915,.817),(1.947,.752),(1.997,.672),
                      (2.065,.61),(2.141,.553),(2.207,.484),(2.257,.409)])
            def skin(x,y,z):
                for (h,q),(k,r) in zip(profile,profile[1:]):
                    if h<=z<=k:
                        return x,front*(q+(z-h)*(r-q)/(k-h)+y),z
                raise ValueError(z)
            if old:
                # Torn and restitched diagonal leather patch. Cut ends, two rows of needle holes.
                p.loft([[skin(.26-.43*t+v,.002+w,1.93+.227*t)
                         for v,w in rounded(.061,.009,.003)] for t in lin(0,1,17)],'Leather')
                for j in range(14):
                    for sign in (-1,1):
                        t=(j+.5)/14
                        tube(p,'Cord',[skin(.26-.43*u+.045*sign,.009+y,1.93+.227*u)
                            for u,y in ((t-.019,-.006),(t-.014,.006),(t+.016,.006),(t+.02,-.006))],.0027,5)
                for j in range(3):
                    x=-.247+.045*j
                    turned(p,'Iron',[(.009,-.011),(.01,.002),(.006,.006)],
                           lambda u,v,h:skin(x+u,h,1.984+v),8)
            else:
                for side in (-1,1):
                    pts=[skin(x*side,.003,z) for x,z in
                          ((.006,1.929),(.097,1.934),(.195,1.963),(.264,2.009),(.268,2.045),
                           (.235,2.068),(.192,2.064),(.168,2.044),(.178,2.022),(.197,2.02))]
                    tube(p,'Bronze',pts,.009,7)
                    for j,(x0,z0,lean,L) in enumerate(((.049,1.931,.62,.102),(.105,1.947,.59,.113),
                            (.273,2.018,.27,.089),(.051,2.037,.17,.118))):
                        lens(p,'Gilt',lambda x,y,z:skin(side*(x0+lean*z)+x,y+.001,z0+z),
                             .018,L,.15,True)
                lens(p,'Gilt',lambda x,y,z:skin(x,.002+y,1.959+z),.036,.23,0,True)
        # Paired rolled cuffs keep the centre of each grip smoother than the shaft.
        for side in (-1,1):
            for end in (1,-1):
                length=(2.227 if end==1 else 1.57) if old else 2.365
                for i in range(4):
                    y=length-.425+i*.024
                    outline=rounded(.054,.051,.022)
                    tube(p,'Cord' if old else 'Leather',[(side*.771+x,end*(y+.082*x),.62+z)
                         for x,z in outline],.0045,5,True,(0,1,0))
        finish(p,'R03_C_'+label+'Cuffs',anchor,angle,42)


def _validate(nodes):
    bpy.context.view_layer.update()
    stats={'R02':[0,0],'R03':[0,0]}
    seen=set()
    for o in nodes:
        me=o.data
        room=o.name[:3]
        assert 0<o.matrix_world.to_3x3().determinant() and o.type=='MESH'
        low,high=((16.5,27.5) if room=='R02' else (27.5,45.5))
        for co in o.bound_box:
            x,y,z=o.matrix_world@Vector(co)
            assert abs(x)<(5.6 if room=='R02' else 7.55) and low<-y<high and 7.38<z<19,(o.name,x,y,z)
        stats[room][0]+=1
        stats[room][1]+=len(me.loops)-2*len(me.polygons)
        if me in seen:
            continue
        seen.add(me)
        assert all(mat.name in SWATCH for mat in me.materials)
        assert len(me.polygons) and len(me.uv_layers)
        me.calc_loop_triangles()
        area=np.empty(len(me.loop_triangles),np.float32)
        me.loop_triangles.foreach_get('area',area)
        assert np.all(np.isfinite(area)) and area.min()>1e-10,(me.name,area.min())
        normals=np.empty((len(me.polygons),3),np.float32)
        me.polygons.foreach_get('normal',normals.ravel())
        assert np.all(np.sum(normals**2,axis=1)>.99),me.name
        # Every geometric island is closed; both incident faces traverse a shared
        # edge in opposite directions. Check winding before Unity sees triangulation.
        v=np.empty(len(me.loops),np.int32)
        e=np.empty_like(v)
        me.loops.foreach_get('vertex_index',v)
        me.loops.foreach_get('edge_index',e)
        n=np.empty(len(me.polygons),np.int32)
        me.polygons.foreach_get('loop_total',n)
        to=np.arange(len(v))+1
        to[n.cumsum()-1]-=n
        assert np.all(np.bincount(e)==2) and not np.any(np.bincount(e,v-v[to])),me.name
    for room,(count,tri) in stats.items():
        assert 10<=count<=50 and 120000<=tri<220000,(room,count,tri)
        print('ENV20', room, count, 'meshes placed,',tri,'triangles')


def build():
    initial=set(bpy.context.scene.objects)
    pool()
    pier_bands()
    bench()
    washbowl()
    dipper()
    soap_and_jars()
    cloths()
    stairs()
    chairs()
    embroidery()
    barricade()
    tally()
    _validate(set(bpy.context.scene.objects)-initial)
