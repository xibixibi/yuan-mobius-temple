"""23 · R06 三座忏悔亭。build() 向独立空场景加入纯 C 组可通行木作。

局部 u 向观察者右侧，d 指向侧廊，Blender Y=-d。原亭中心轴 x=±11.25。
门口在 d≈.55，藏点在 d=.05，门槛顶 8.09。两侧闭合，中央可蹲行。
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
    'Cord': (.405,.265,.157), 'Linen': (.72,.648,.51), 'Pearl': (.876,.812,.705), 'Parchment': (.72,.54,.302),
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
    assert len(name)<=55 and re.fullmatch('R06_C_[A-Za-z0-9]+',name),name
    assert name not in bpy.data.objects and 1<=len(mesh.materials)<=8,name
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    x,d,z=xyz
    ob.location=(x,-d,z)
    ob.rotation_euler.z=yaw
    return ob



# Identical transforms to rooms_a.confess. Only the furnishing layer mirrors.
BAYS = ((-1,92.,59), (1,98.5,60), (-1,105.,61))
FACING=(0,1,0)


def bead(p,m,path,r,closed=False,at=None):
    tr=at or local()
    tube(p,m,[tr(*v) for v in path],r,6,closed,
         Vector(tr(0,1,0))-Vector(tr(0,0,0)))


def lancet(x,w,h,rise,n=9):
    """The two arch centres are on the springing line; w is the half span."""
    a=(rise**2-w**2)/(2*w)
    left=[(x+a-(w+a)*cos(t),h+(w+a)*sin(t)) for t in lin(0,atan2(rise,a),n)]
    return left+[(2*x-u,z) for u,z in left[-2::-1]]


def band(p,m,path,profile,d,edges=None,at=None,loop=False):
    """Mitred, multi-material interior moulding along a vertical path."""
    tr=at or local()
    def perp(a,b):
        x,z=b[0]-a[0],b[1]-a[1]
        return Vector((-z,x)).normalized()
    rows=[]
    for i,q in enumerate(path):
        a=perp(path[i-1],q) if i or loop else None
        b=perp(q,path[(i+1)%len(path)]) if i+1<len(path) or loop else None
        u=a if b is None else b if a is None else (a+b)/(1+a.dot(b))
        rows.append([tr(q[0]+u.x*v,d+w,q[1]+u.y*v) for v,w in profile])
    p.loft(rows,m,loop,edges)


def panel(p,at,w,h,mat='Walnut',pin='Oak'):
    """Fielded timber panel with one edge left in deep shadow."""
    p.loft([[at(x,d,z) for x,z in rounded(w/2-k,h/2-k,.016)]
            for k,d in ((0,-.011),(0,.001),(.009,.007),(.021,.007),(.034,.018))],mat)
    corners=[(-w/2+.027,-h/2+.027),(-w/2+.027,h/2-.027),
             (w/2-.027,h/2-.027),(w/2-.027,-h/2+.027)]
    band(p,pin,corners,[(-.005,.007),(.006,.007),(.006,.013),(-.005,.013)],0,at=at,loop=True)


def frame_work():
    p=Piece()
    # Enclose the pier base in a shallow rebate. The player walks on the same
    # low central planks all the way from the nosing to the listening recess.
    box(p,'Ebony',(0,.147,.025),(2.455,.891,.068),.009)
    for j in range(-4,5):
        box(p,'Oak' if j%3 else 'Walnut',(.266*j,.158,.071),(.264,.895,.038),.0035)
    section(p,'Oak',[(-.041,.009),(.018,.009),(.034,.027),(.034,.064),(.027,.078),
                   (.012,.09),(-.046,.09)],-1.225,1.225,lambda d,z,x:(x,.591+d,z),{3:'Honey',4:'Honey'})
    box(p,'Bronze',(0,.586,.089),(2.401,.014,.005),.0012)
    # Pier nose at d=-.315 at floor and -.420 above the plinth. No boxing across stone.
    box(p,'Walnut',(0,-.365,1.496),(2.367,.066,2.462),.006)
    section(p,'Oak',[(-.285,.073),(-.305,.073),(-.305,.115),(-.338,.159),
                   (-.338,.322),(-.287,.322),(-.281,.314),(-.281,.102)],
            -1.185,1.185,lambda d,z,x:(x,d,z),{5:'Honey'})
    for i in (-1,1):
        # Upper/lower outriggers tie each corner to stone, clear of the existing window sill.
        for z in (.286,1.385,2.461):
            box(p,'Iron',(i*1.056,-.744,z),(.161,.018,.18),.004)
            box(p,'Walnut',(i*1.056,-.544,z),(.103,.4,.115),.005)
            box(p,'Iron',(i*1.056,-.697,z),(.122,.041,.132),.004)
            section(p,'Oak',[(-.711,-.038),(-.651,-.038),(-.374,-.195),
                         (-.374,-.26),(-.439,-.23)],-.035,.035,
                    lambda d,h,x:(i*1.056+x,d,z+h))
        box(p,'Oak',(i*1.16,.084,1.382),(.082,.897,2.679),.007)
        side=lambda u,d,z:(i*(1.2+d),.082+u,z)
        panel(p,lambda x,y,z:side(x,y,z+.54),.745,.787)
        panel(p,lambda x,y,z:side(x,y,z+1.796),.745,1.511)
        for z in (.119,.999,2.576):
            box(p,'Walnut',(0,.007,z),(.918,.047,.091),.006,side)
        for s in (-1,1):
            box(p,'Walnut',(s*.399,.005,1.357),(.072,.046,2.427),.004,side)
        # The outer panels carry paired long, shallow leaf reliefs.
        for j in (-1,1):
            x0=j*.164
            shape=[(x0-.125,1.136)]+lancet(x0,.125,2.21,.225,5)+[(x0+.125,1.136)]
            band(p,'Ebony',shape,rounded(.011,.008,.003),.019,at=side,loop=True)
            lens(p,'Oak',lambda x,y,z:side(x0+x,.02+y,1.253+z),.04,.996,.13*j,True)
        # Inter-bay partitions: closed low boards, working grille at whisper level.
        box(p,'Oak',(i*.526,.111,.443),(.058,.79,.713),.005)
        box(p,'Oak',(i*.526,.111,2.147),(.058,.79,1.137),.005)
        box(p,'Walnut',(i*.526,-.211,1.195),(.069,.163,.82),.005)
        box(p,'Walnut',(i*.526,.385,1.195),(.069,.242,.82),.005)
        for z in (.797,1.579):
            box(p,'Walnut',(i*.526,.074,z),(.095,.511,.068),.004)
        for y in (-.141,.264):
            box(p,'Oak',(i*.526,y,1.182),(.08,.049,.712),.004)
        for n in range(7):
            box(p,'Bronze',(i*.526,-.091+.051*n,1.188),(.022,.014,.73),0)
        for z in (.975,1.185,1.395):
            box(p,'Walnut',(i*.526,.064,z),(.032,.39,.028),.003)
    # A roof tie, square cornice and pitched shoulders; back stays clear of the column.
    for z,ww,depth,h,m in ((2.644,2.402,.936,.136,'Walnut'),(2.725,2.478,.966,.051,'Oak'),
                 (2.764,2.509,.978,.036,'Bronze'),(2.809,2.569,1.008,.061,'Walnut'),
                 (2.861,2.627,1.037,.05,'Oak')):
        box(p,m,(0,.164,z),(ww,depth,h),.009)
    return p.mesh('R06_BoothJoinery',36)


def grille(p,at,w,h,step):
    """Lapped diamond battens clipped to a rectangular timber rebate."""
    for s in (-1,1):
        for j in range(-12,13):
            offset=j*step
            lo=max(-w,-h-offset)
            hi=min(w,h-offset)
            if hi-lo<.035:
                continue
            a=at(s*lo,.009*s,lo+offset)
            b=at(s*hi,.009*s,hi+offset)
            tube(p,'Oak' if s>0 else 'Walnut',[a,b],1.,rounded(.012,.009,.003),initial=FACING)
    for j in range(-2,3):
        for k in range(-5,6):
            u,v=j*step/2,k*step/2
            if (k-j)%2 or abs(u)>=w-.01 or abs(v)>=h-.01:
                continue
            turned(p,'Bronze',[(.008,.014),(.009,.019),(.006,.025)],
                   lambda x,y,z:at(u+x,z,v+y),6)


def doors():
    p=Piece()
    for s in (-1,1):
        c=s*.854
        box(p,'Oak',(c,.524,.497),(.58,.077,.81),.006)
        panel(p,lambda x,d,z:(c+x,.562+d,.514+z),.484,.656)
        for z,h,m in ((.147,.084,'Walnut'),(.864,.072,'Walnut'),(.91,.031,'Honey'),
                      (1.927,.071,'Walnut'),(1.97,.035,'Honey')):
            box(p,m,(c,.54,z),(.588,.117,h),.004)
        grille(p,lambda x,d,z:(c+x,.535+d,1.405+z),.26,.487,.142)
        for j in (-1,1):
            box(p,'Oak',(c+.238*j,.549,1.411),(.058,.075,1.022),.005)
            lens(p,'Honey',lambda x,d,z:(c+x+.147*j,.581+d,.295+z),.022,.427,-.24*j,True)
            for z in (.219,.803):
                turned(p,'Bronze',[(.015,.571),(.014,.58),(.01,.584)],
                    lambda x,y,d:(c+x+.201*j,d,z+y),8)
        # Cut double-ogee leaf echoes the inlaid ends of the pews across the aisle.
        for f in (-1,1):
            path=[(c+f*x,z) for x,z in [(0,.278),(.031,.378),(.101,.489),(.108,.534),
                                (.092,.607),(.041,.653),(0,.738)]]
            band(p,'Ebony',path,rounded(.009,.005,.002),.579)
        lens(p,'Honey',lambda x,d,z:(c+x,.582+d,.378+z),.047,.264)
        # The upper light is blind; the latticed middle stays open to candlelight.
        box(p,'Ebony',(c,.5,2.285),(.588,.083,.642),.004)
        arc=[(c-.252,1.962)]+lancet(c,.252,2.145,.37,8)+[(c+.252,1.962)]
        band(p,'Oak',arc,[(-.027,-.02),(.023,-.02),(.031,.014),(.026,.023),(.012,.023),
                         (0,.036),(-.017,.036),(-.024,.028)],.556,{3:'Honey',5:'Walnut'})
        for sign in (-1,1):
            a=c+.103*sign
            branch=[(a-.098,1.971)]+lancet(a,.098,2.1,.145,5)+[(a+.098,1.971)]
            band(p,'Walnut',branch,rounded(.014,.016,.004),.553,{3:'Honey'})
        torus(p,'Bronze',.079,.011,lambda a,b,h:(a+c,.55+h,2.327+b),18)
        for a,b in circle(4):
            lens(p,'Gilt',lambda x,y,z:(c+x*b+(z+.008)*a,.545+y,2.327-x*a+b*(z+.008)),.017,.068)
    return p.mesh('R06_BoothLattice',38)


def canopy():
    p=Piece()
    for side in (-1,1):
        for inner,x0 in enumerate((1.153,.526)):
            x=side*x0
            at=local((x,.533,0))
            box(p,'Oak',(x,.51,1.378),(.105,.111,2.59),.006)
            for z,w,h,m in ((.128,.151,.083,'Walnut'),(.331,.135,.334,'Oak'),
                     (.515,.141,.046,'Bronze'),(1.973,.144,.106,'Oak'),
                     (2.074,.155,.102,'Walnut')):
                box(p,m,(x,.556,z),(w,.152,h),.006)
            front=lambda a,b,z:at(a,b+.067,z)
            turned(p,'Walnut',[(.068,.531),(.069,.558),(.05,.583),(.047,.629),(.041,.671),
                (.037,1.783),(.045,1.818),(.053,1.839),(.053,1.867),(.057,1.891),
                (.068,1.91),(.071,1.941)],front,12,phase=pi/12)
            for r,z in ((.064,.565),(.052,.626),(.05,1.823),(.06,1.881)):
                turned(p,'Bronze',[(r-.008,z-.013),(r,z-.008),(r,z+.006),(r-.006,z+.012)],
                       front,10,phase=pi/10)
            for sign in (-1,1):
                lens(p,'Honey',lambda a,b,z:front(a+sign*.022,.033+b,.668+z),.009,1.118,.18*sign)
            # Chamfered octagonal pinnacle and crocketed stem.
            turned(p,'Oak',[(.073,2.879),(.081,2.906),(.069,2.95),(.044,2.966),
                       (.043,3.038),(.033,3.083),(.007,3.174 if inner else 3.128)],at,8,phase=pi/8)
            turned(p,'Bronze',[(.047,3.015),(.054,3.023),(.052,3.037),(.041,3.046)],at,8,phase=pi/8)
            for z in (2.198,2.526):
                box(p,'Oak',(x,.556,z),(.121,.115,.23),.005)
            box(p,'Honey',(x,.581,2.365),(.042,.058,.129),.004)
            # Small turned collars and a carved fin relieve the plain top blocks.
            for h in (2.309,2.417):
                turned(p,'Bronze',[(.036,h-.017),(.042,h-.009),(.042,h+.004),(.035,h+.013)],
                       lambda a,b,z:(x+a,.584+b,z),8,phase=pi/8)
            lens(p,'Honey',lambda a,b,z:(x+a,.613+b,z+2.437),.029,.128,0,True)
    # Three orders of moulding over the open centre bay. A rebated pelmet supports the rod.
    c=lancet(0,.474,1.99,.607,12)
    band(p,'Oak',c,[(-.024,-.038),(.069,-.038),(.071,.017),(.056,.028),(.038,.028),
                 (.026,.038),(.013,.033),(.002,.046),(-.017,.046),(-.024,.036)],.583,
                 {3:'Walnut',4:'Ebony',6:'Bronze',7:'Honey'})
    for s in (-1,1):
        face=[(s*u,z) for u,z in c[12:]]+[(s*.511,1.99),(s*.511,2.636),(0,2.636)]
        section(p,'Walnut',face,.484,.564,lambda u,z,d:(u,d,z))
        for j in range(2):
            lens(p,'Oak',lambda x,y,z:(s*(.416-j*.067+x),.564+y,2.419+j*.055+z),
                 .021,.165-.057*j,.49,True)
    # Raised central gable with a sawn oak backing and a lower returning cap.
    gable=[(-.611,2.867),(-.611,2.931),(-.451,3.024),(-.259,3.243),
           (-.083,3.491),(0,3.535),(.083,3.491),(.259,3.243),(.451,3.024),(.611,2.931),(.611,2.867)]
    section(p,'Walnut',gable,-.332,.509,lambda x,z,d:(x,d,z))
    band(p,'Oak',gable[1:-1],[(-.026,-.702),(.034,-.702),(.034,.057),(.029,.067),
          (.006,.067),(-.003,.054),(-.021,.053)],.531,{3:'Honey',4:'Bronze'})
    for side in (-1,1):
        for j,(u,Z) in enumerate(((.481,3.023),(.33,3.168),(.19,3.361))):
            lens(p,'Oak',lambda x,y,z:(side*(u+x),.545+y,Z-.029+z),.036,.116,.97,True)
        # Outboard cornice retains only a thin vine, with exposed end grain.
        bead(p,'Bronze',[(side*(.643+.564*t),.638,2.681+.023*sin(t*tau)) for t in lin(0,1,14)],.009)
        for u in (.75,.915,1.087):
            lens(p,'Honey',lambda x,y,z:(side*u+x,.635+y,2.655+z),.017,.049,.46)
    turned(p,'Bronze',[(.052,3.524),(.067,3.559),(.051,3.585),(.026,3.614),
                        (.031,3.641),(.005,3.712)],local((0,.503,0)),10)
    return p.mesh('R06_BoothCanopy',38)


def badge():
    p=Piece()
    # Original flame and ring, moved to the tympanum to free the old solid door.
    def face(x,y,z):
        return (x,.515+z,3.083+y)
    turned(p,'Ebony',[(.211,-.018),(.223,.007),(.211,.02),(.177,.041)],face,32)
    torus(p,'Bronze',.209,.014,lambda x,y,z:face(x,y,z+.019),32)
    torus(p,'Gilt',.162,.008,lambda x,y,z:face(x,y,z+.041),32)
    for i,(u,v) in enumerate(circle(12)):
        turned(p,'Gilt',[(.008,.022),(.011,.03),(.006,.036)],
               lambda x,y,z:face(x+.19*u,y+.19*v,z),7)
    for f in (-1,1):
        lens(p,'Gilt',lambda x,y,z:face(x+.031*f+.014*f*sin(21*z),z-.101,y+.042),
             .047,.219 if f==-1 else .162,-.53*f)
    for f in (-1,1):
        for j in range(2):
            at=lambda x,y,z:face(f*(.212+x+z*(1.46 if j else .82)),z+(-.187 if j else -.144),y-.008)
            lens(p,'Bronze',at,.027,.107,-.31,True)
    return p.mesh('R06_BoothFlameSeal',41)


def seating():
    p=Piece()
    # Two supported seats inside the closed bays. Their fittings remain visible
    # through the diagonal doors and the narrower grille beside the ear.
    for s in (-1,1):
        x=s*.843
        for j in (-1,1):
            section(p,'Walnut',[(-.243,.082),(-.152,.082),(-.14,.271),(.014,.398),
                 (.126,.419),(.151,.465),(-.241,.465)],-.031,.031,
                 lambda d,z,u:(x+u+j*.183,d,z))
        box(p,'Oak',(x,-.057,.461),(.502,.418,.061),.007)
        box(p,'Wine',(x,-.071,.51),(.477,.38,.063),.015)
        box(p,'Oak',(x,.279,.127),(.48,.158,.08),.006)
        box(p,'Leather',(x,.28,.182),(.477,.145,.048),.011)
        box(p,'Walnut',(x,.083,.907),(.629,.145,.038),.008)
        for t in (-1,1):
            section(p,'Oak',[(.276,.896),(.15,.896),(.162,.867),(.208,.844),
                  (.239,.796),(.247,.741),(.276,.731)],.054,.108,
                  lambda u,z,y:(x+t*u,y,z))
        box(p,'Leather',(x,.086,.937),(.465,.134,.032),.007)
    # Raised misericord in the centre, hinged up for kneeling. Fits behind d=-.267.
    # Its pivot, four strap screws and folded brackets carry the sprung seat.
    hinge=len(p.v)
    box(p,'Oak',(0,-.266,.788),(.754,.044,.394),.009)
    box(p,'Leather',(0,-.235,.796),(.721,.036,.353),.013)
    box(p,'Walnut',(0,-.265,.542),(.832,.073,.108),.007)
    turned(p,'Bronze',[(.019,-.426),(.019,.426)],lambda x,y,z:(z,-.218+x,.575+y),12)
    for i in (-1,1):
        at=lambda a,b,t:(i*.281+t,-.218+a,.575+b)
        turned(p,'Honey',[(.029,-.053),(.035,-.047),(.035,.048),(.029,.053)],at,12)
        box(p,'Bronze',(i*.281,-.235,.518),(.078,.042,.117),.005)
        for z in (.49,.539):
            turned(p,'Gilt',[(.009,-.22),(.011,-.209),(.007,-.205)],
                   lambda x,y,d:(i*.281+x,d,z+y),7)
    p.v[hinge:]=[(x,d+.085,z) for x,d,z in p.v[hinge:]]
    # A broad rolled seam and upholstery tacks soften the folded seat.
    seam=[(-.328,-.159),(-.342,-.145),(-.342,.145),(-.328,.159),
          (.328,.159),(.342,.145),(.342,-.145),(.328,-.159)]
    band(p,'Oak',seam,rounded(.004,.005,.002),-.302,loop=True,
         at=lambda x,d,z:(x,d,.796+z))
    for a in (-.311,-.15,0,.15,.311):
        for z in (.663,.93):
            turned(p,'Bronze',[(.007,-.305),(.008,-.3),(.006,-.2965),(.003,-.295)],
                   lambda x,y,d:(a+x,d,z+y),7)
    for s in (-1,1):
        # The wrap pivots on the hinge pin and returns over the underside.
        box(p,'Bronze',(s*.281,-.301,.611),(.051,.032,.069),.004)
        turned(p,'Gilt',[(.008,-.293),(.009,-.283),(.006,-.279)],
               lambda u,v,d:(s*.281+u,d,.631+v),7)
    # Over the ear, a pierced shoulder carries an arm pad and small prayer ledge.
    for i in (-1,1):
        box(p,'Oak',(i*.454,.037,.823),(.099,.366,.059),.006)
        box(p,'Leather',(i*.451,.043,.862),(.094,.365,.032),.008)
        for n in (-1,1):
            section(p,'Walnut',[(.414,.808),(.497,.808),(.497,.639),(.47,.659),
                    (.463,.718),(.449,.756),(.42,.779)],-.017,.017,
                    lambda x,z,d:(i*x,n*.123+.034+d,z))
    panel(p,lambda u,d,z:(u,-.325+d,1.817+z),.829,1.445)
    for i in (-1,1):
        path=[(i*x,z) for x,z in ((0,1.255),(.066,1.404),(.216,1.529),
               (.239,1.689),(.203,1.839),(.109,1.925),(0,2.067))]
        band(p,'Oak',path,rounded(.013,.009,.003),-.306,{4:'Honey'})
    lens(p,'Honey',lambda x,y,z:(x,-.303+y,1.437+z),.058,.422,.12,True)
    return p.mesh('R06_BoothMisericord',40)


def textile(k):
    p=Piece()
    # A folded strip has real return edges. Warp stripes are sewn into the same
    # quads as the velvet, so the galloon follows every gathered fold.
    def cloth(fun,nu,nv,border,hems,lining=.008):
        rows=[]
        for j in range(nv+1):
            surface=[fun(u,j/nv) for u in lin(0,1,nu)]
            rows.append(surface+[(x,d-lining,z) for x,d,z in surface[::-1]])
        before=len(p.ids)
        edges={i:border for i in (0,2,nu-1,nu+1,2*nu-2,2*nu)}
        p.loft(rows,'Wine',edges=edges,paired=True)
        for j in hems:
            n=before+(nv+j)*len(rows[0])
            p.ids[n:n+len(rows[0])]=[p.slots.index(border)]*len(rows[0])

    # Valance and curtain share a round lintel rod. The lower part is rolled
    # up on a lighter baton and retained at the ends by straps.
    turned(p,'Bronze',[(.019,-.493),(.019,.493)],lambda a,b,t:(t,.438+a,2.199+b),12)
    for i in (-1,1):
        turned(p,'Gilt',[(.031,.423),(.045,.445),(.036,.478),(.024,.502)],
               lambda a,b,t:(i*t,.438+a,2.199+b),10)
        box(p,'Walnut',(i*.485,.429,2.213),(.072,.097,.129),.005)
    # Rolled centre panel. The worn middle booth hangs half a hand lower.
    def hem(x):
        return (1.595,1.498,1.638)[k]+(.044,.065,-.039)[k]*x-.046*(1-(x/.454)**2)
    def fly(u,t):
        x=.902*(u-.5)
        sag=(1-4*(u-.5)**2)
        y=.483+(.02*sin(17*pi*u+.35*t)+.006*cos(8*pi*u))*(1-.69*t)
        y+=.022*sin(t*pi)+.012*sin(4*pi*t+.51*sag)
        return (x,y,2.204+t*(hem(x)-2.204)+.017*sag*sin(3*pi*t))
    cloth(fly,34,10,'Bronze',(-1,))
    # One hand-couched scallop across the moving fold profile. Sample the actual
    # rows, not the continuous wave, to keep stitches down in the valleys.
    def surface(u,t):
        i=min(33,int(34*u))
        j=min(9,int(10*t))
        def row(j):
            return Vector(fly(i/34,j/10)).lerp(Vector(fly((i+1)/34,j/10)),34*u-i)
        return row(j).lerp(row(j+1),10*t-j)
    for n in range(3):
        point=[]
        for u in lin(0,1,15):
            f=.11+.26*(n+u)
            x,d,z=surface(f,.64+.148*sin(pi*u)**.8)
            point.append((x,d+.002,z))
        bead(p,'Gilt',point,.0042)
        x,d,z=surface(.24+.26*n,.793)
        lens(p,'Gilt',lambda a,b,h:(x+a,d+.002+b,z+h),.013,.062,.1)
    # Backing occupies the crown, between the curtain pole and the cornice.
    box(p,'Walnut',(0,.426,2.417),(.985,.058,.41),.004)
    band(p,'Bronze',lancet(0,.37,2.225,.308,7),rounded(.012,.009,.003),.46)
    for i in (-1,1):
        a=.172*i
        band(p,'Honey',lancet(a,.149,2.205,.151,6),rounded(.012,.008,.003),.465)
    for j in range(9):
        x=.102*(j-4)
        torus(p,'Bronze',.031,.006,lambda a,b,y:(x+y,.451+a,2.201+b),10,5)
        box(p,'Scarlet',(x,.472,2.168),(.033,.027,.056),.004)
    rod=[(x,.494,hem(x)) for x in lin(-.462,.462,18)]
    tube(p,'Wine',rod,.056,14)
    for s in (-1,1):
        x=.36*s
        lo=hem(x)
        box(p,'Leather',(x,.533,(lo+2.184)*.5),(.035,.018,2.184-lo),.003)
        box(p,'Bronze',(x,.546,lo+.113),(.051,.012,.05),.003)
        box(p,'Leather',(x,.552,lo+.113),(.038,.009,.032),.002)
        for a in (.0,.016):
            torus(p,'Cord',.057,.007,lambda u,v,h:(x+a+h-.008,.494+u,lo+v),16,5)
        turned(p,'Bronze',[(.029,.454),(.034,.46),(.016,.478)],
               lambda a,b,t:(s*t,.494+a,hem(.46*s)+b),10)
    for sign in (-1,1):
        # A slack return and a tightly gathered return differ from booth to booth.
        gather=(.57,.46,.614)[k]+.043*sign
        length=(2.002,1.924,1.982)[k]-.038*sign
        def drape(u,t):
            b=exp(-((t-gather)/.155)**2)
            w=(.123+.086*(1-t)**4+.009*sin(4*k+sign))*(1-.56*b)
            x=.489-(1-u)*w-.014*t+.012*b
            wave=5.2*pi*u+.45*sin(pi*t)+sign*.33*k
            d=.414+(.029*sin(wave)+.006*cos(2*wave))*(1-.6*b)+.036*t+.011*sin(6*t+sign)
            z=2.196-length*t-.021*t**3*sin(wave)+.023*(u-.5)*t**2
            return sign*x,d,z
        cloth(drape,19,20,'Cord' if k==1 else 'Gilt',(-1,))
        # Trap a loop of braid between each stile and its return. The tassel
        # hangs outside the usable width and cannot cut across the kneeling bay.
        x=.468*sign
        y=.443
        z=2.196-length*gather
        for h in (-.009,.01):
            tube(p,'Cord',[(x+.071*a,y+.055*b,z+.021*sign*a+h) for a,b in circle(14)],.011,6,True)
        tube(p,'Cord',[(x,.494,z-.007),(x+.017*sign,.513,z-.022),
             (x,.523,z-.064),(x-.023*sign,.529,z-.15)],.007,6)
        eye=local((x-.023*sign,.529,z-.15))
        turned(p,'Bronze',[(.013,-.048),(.025,-.025),(.019,-.01),(.006,.005)],eye,10)
        p.loft([[eye(a*r*(1+.124*(-1)**j),b*r*(1+.124*(-1)**j),t+.007*a)
               for j,(a,b) in enumerate(circle(16))] for t,r in
               ((-.035,.014),(-.058,.022),(-.094,.022),(-.144,.035))],'Cord')
    return p.mesh('R06_BoothVelvet%d'%k,64)


def keepsakes(k):
    p=Piece()
    # A thumb polish on the shelf, rubbed floor patches, a folded prayer leaf,
    # replaced seat straps or a short mended red binding cord. No readable text.
    s=(-1,1,-1)[k]
    for i in (-1,1):
        for j in range(2+k):
            x=i*(.12+.015*j)
            z=.0913
            at=local((x,.152+j*.019,z),i*(.036-.01*j))
            section(p,'Honey',[(0,-.104),(.002,-.064),(.003,.012),(-.001,.092),(-.002,.031)],
                    -.002,0,at)
    for i in range((1,3,2)[k]):
        for a in (-1,1):
            turned(p,'Bronze',[(.013,.089),(.014,.093),(.01,.096)],
                   local((a*(.27+.047*i),.586,0)),8)
    if k==0:
        at=local((s*.448,.014,.878),.064)
        box(p,'Parchment',(0,0,.005),(.095,.163,.01),.002,at)
        box(p,'Parchment',(.011,-.022,.013),(.069,.116,.007),.002,at)
        box(p,'Wine',(.009,.023,.016),(.081,.013,.004),.001,at)
        turned(p,'Wine',[(.012,.016),(.014,.021),(.01,.026)],lambda x,y,z:at(x+.002,y+.022,z),10)
    elif k==1:
        for i in (-1,1):
            box(p,'Leather',(.256*i,-.304,.793),(.032,.009,.324),.004)
            for z in (.651,.921):
                turned(p,'Brass',[(.006,-.308),(.009,-.296),(.005,-.293)],
                       lambda a,b,d:(a+.256*i,d,z+b),7)
        box(p,'Oak',(.343,-.307,1.283),(.065,.015,.262),.005)
        for i in (-1,1):
            turned(p,'Iron',[(.009,-.315),(.011,-.296),(.007,-.292)],
                   lambda a,b,d:(a+.343,d,1.283+.09*i+b),8)
    else:
        tube(p,'Wine',[(s*(.444+.029*cos(t)),.01+.082*sin(t),.882+.002*cos(3*t))
             for t in lin(0,tau,28)[:-1]],.006,7,True)
        tube(p,'Wine',[(-.448,.09,.881),(-.434,.127,.882),(-.426,.211,.878),
                (-.43,.234,.853),(-.439,.238,.787),(-.425,.229,.742)],.0045,6)
        turned(p,'Brass',[(.008,.722),(.011,.731),(.006,.746)],local((-.425,.229,0)),8)
    return p.mesh('R06_BoothSignsOfUse%d'%k,40)


def build():
    common = [('OakCarcass',frame_work()), ('DiamondScreens',doors()), ('Gable',canopy()),
              ('Tympanum',badge()), ('ListeningSeat',seating())]
    for k,(sx,s,id_) in enumerate(BAYS):
        for part,mesh in common+[('GatheredCloth',textile(k)),('FineWear',keepsakes(k))]:
            mount('R06_C_'+part+str(id_),mesh,(11.25*sx,s,8.),-sx*pi/2)
    bpy.context.view_layer.update()


    _validate([bpy.data.objects['R06_C_'+part+str(num)]
               for _,_,num in BAYS
               for part in [label for label,_ in common]+['GatheredCloth','FineWear']])


def _validate(items):
    total=0
    meshes=set()
    for ob in items:
        me=ob.data
        assert ob.type=='MESH' and ob.parent is None and ob.matrix_world.determinant()>.999
        assert re.fullmatch('R06_C_[A-Za-z0-9]+',ob.name) and len(ob.name)<56
        assert 1<=len(me.materials)<=8 and all(m.name in SWATCH for m in me.materials)
        side,s,key=BAYS[int(ob.name[-2:])-59]
        for corner in ob.bound_box:
            x,y,z=ob.matrix_world @ Vector(corner)
            assert 10.535<=side*x<=12.005 and abs(y+s)<1.33 and 7.98<z<11.74,(ob.name,x,y,z)
        total+=len(me.loops)-2*len(me.polygons)
        if me in meshes:
            continue
        meshes.add(me)
        me.calc_loop_triangles()
        area=np.empty(len(me.loop_triangles),np.float32)
        me.loop_triangles.foreach_get('area',area)
        assert area.size and np.isfinite(area).all() and min(area)>1e-10,me.name
        n=np.empty((len(me.polygons),3),np.float32)
        me.polygons.foreach_get('normal',n.ravel())
        assert (np.sum(n**2,axis=1)>.99).all(),me.name
        # Every edge is used twice and traversed in opposite directions.
        a=np.empty(len(me.loops),np.int32)
        edges=np.empty_like(a)
        me.loops.foreach_get('vertex_index',a)
        me.loops.foreach_get('edge_index',edges)
        count=np.empty(len(me.polygons),np.int32)
        me.polygons.foreach_get('loop_total',count)
        b=np.arange(len(a))+1
        b[count.cumsum()-1]-=count
        assert np.all(np.bincount(edges)==2) and not np.any(np.bincount(edges,a-a[b])),me.name
    assert len(items)==21 and len(meshes)==11 and total<=120000
    print('ENV23',len(items),'instances',len(meshes),'unique meshes',total,'triangles')
