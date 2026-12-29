"""R13 / R14. Closed solids in metres. X east, Y north, Z up.
Run build() once in an empty scene, with Blender脚本/src on sys.path.
"""
import math
import random
from math import sin, cos, pi, tau, sqrt
import bpy
import bmesh
from mathutils import Matrix, Vector as V
import kit2 as k
from kit import T, Rx, Ry, Rz, I4

Q = pi/2
MATERIALS = set('Ashlar Basalt Ivory Verdant Earth Oak Walnut Bark Ebony Honey Leather Iron Copper Bronze Brass Patina Silver Gilt Linen Cord Wine Indigo Parchment Ink Wax'.split())


def place(mesh, name, M):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = M
    return obj


class Part:
    """Batch disconnected solids by material. Local pivots allow real instancing."""
    def __init__(self):
        self.m = {}

    def __call__(self, mat):
        if mat not in self.m:
            assert mat in MATERIALS, mat
            self.m[mat] = k.MB()
        return self.m[mat]

    def finish(self, name, M=I4, sharp=34):
        assert 0 < len(self.m) <= 8, (name, self.m.keys())
        assert len(name.encode('ascii')) <= 55 and name not in bpy.data.objects
        vertices, faces, im = [], [], []
        me = bpy.data.meshes.new(name)
        for i, (mat, geom) in enumerate(self.m.items()):
            n = len(vertices)
            vertices.extend(geom.v)
            faces.extend(tuple(n+j for j in f) for f in geom.f)
            im.extend([i]*len(geom.f))
            me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        me.from_pydata(vertices, [], faces)
        me.polygons.foreach_set("material_index", im)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
        me.update()
        place(me, name, M)
        return me

    def box(self, mat, c, size, bevel=.004, M=I4):
        if bevel:
            k.cbox(self(mat), c, size, bevel, M)
        else:
            k.box(self(mat), c, size, M)

    def rod(self, mat, p, q, r, n=10, end=None, M=I4):
        k.cyl(self(mat), M@V(p), M@V(q), r, n, end)

    def bar(self, mat, p, q, w, h, bevel=.003, M=I4, up=(0,0,1)):
        k.beam(self(mat), M@V(p), M@V(q), w, h, bevel, M.to_3x3()@V(up))

    def turn(self, mat, profile, M=I4, n=24):
        k.lathe(self(mat), profile, n, M)

    def ring(self, mat, M, r, w, h, bevel=.002, n=48):
        a,b = r-w/2, r+w/2
        z = h/2
        f = min(w*.32,h*.32,bevel)
        if f:
            p = [(a,-z),(b-f,-z),(b,-z+f),(b,z-f),(b-f,z),(a,z)]
        else:
            p = [(a,-z),(b,-z),(b,z),(a,z)]
        self.turn(mat,p+[p[0]],M,n)

    def bolt(self, mat, M, r=.014, n=8, washer=None):
        if washer:
            self.turn(washer,[(r*1.51,-.002),(r*1.51,r*.19),(r*1.32,r*.32)],M,12)
        self.turn(mat,[(r,-.002),(r,r*.54),(r*.78,r*.78)],M,n)

    def wire(self, mat, pts, normal, radius, n=7, closed=False, M=I4):
        # Sweep with a fixed binormal. All caps and closed wraps are explicit.
        k.sweep(self(mat), [M@V(p) for p in pts], M.to_3x3()@V(normal),
                [(radius*cos(tau*i/n),radius*sin(tau*i/n)) for i in range(n)], closed=closed)

    def layers(self, mat, rings, M=I4):
        """Loft like-sized loops, with solid end caps."""
        count = len(rings[0])
        verts = [M@V(v) for row in rings for v in row]
        fs = []
        for i in range(len(rings)-1):
            for j in range(count):
                a,b = i*count+j, i*count+(j+1)%count
                fs.append((a,b,b+count,a+count))
        fs += [tuple(range(count-1,-1,-1)),tuple(range(len(verts)-count,len(verts)))]
        self(mat).add(verts,fs)


def segment(p, mat, M, r0,r1,start,end,z0,z1,bevel=.005,n=3,relief=None):
    # Individual voussoir with a recessed arris, front and back. Local plane XY.
    b=min(bevel,(r1-r0)*.25,(end-start)*r0*.22,(z1-z0)*.32)
    loops=[]
    for z, inset in [(z0,b),(z0+b,0),(z1-b,0),(z1,b)]:
        row=[]
        for radius,seq in [(r1-inset,range(n+1)),(r0+inset,range(n,-1,-1))]:
            for j in seq:
                a=start+inset/radius+(end-start-2*inset/radius)*j/n
                value = radius + (relief(a,radius) if relief else 0)
                row.append((value*cos(a),value*sin(a),z))
        loops.append(row)
    p.layers(mat,loops,M)


def scroll(p, mat, M, points, r=.008, axis=(0,0,1), n=8):
    p.wire(mat,[(x,y,0) for x,y in points],axis,r,n,M=M)


def wheel():
    # Local Z points down the shaft towards the south doorway.
    W=T(0,-41.55,-3.95)@Rx(Q)
    p=Part()
    p.turn('Bronze',[(.903,-.049),(.92,-.069),(.981,-.069),(1.009,-.056),
         (1.027,-.033),(1.027,.033),(1.009,.056),(.981,.069),(.92,.069),
         (.903,.049),(.903,-.049)],W,n=96)
    p.ring('Patina',W,.9,.023,.092,.004,96)
    p.ring('Iron',W,1.03,.02,.059,.006,96)
    for s in (-1,1):
        p.ring('Brass',W@T(0,0,s*.069),.936,.014,.01,.002,96)
        p.ring('Copper',W@T(0,0,s*.069),.978,.009,.007,.001,96)
    # Tapered forged spokes, square shoulders, turned timber handles with socket ferrules.
    for i in range(8):
        A=W@Rz(i*pi/4)
        p.layers('Bronze', [[(x,w*cos(a*pi/4),d*sin(a*pi/4)) for a in range(8)]
                  for x,w,d in [(.164,.091,.06),(.293,.062,.05),(.36,.04,.037),
                                (.748,.032,.029),(.83,.048,.038),(.915,.086,.052)]],A)
        H=A@Ry(Q)
        for x in (.306,.795):
            p.turn('Brass',[(.047,x-.016),(.057,x-.009),(.058,x+.007),(.047,x+.015)],H,12)
        p.turn('Iron',[(.057,1.009),(.063,1.045),(.045,1.06),(.04,1.086)],H,16)
        p.turn('Walnut' if i!=5 else 'Oak',[(.036,1.072),(.042,1.096),(.032,1.119),
               (.031,1.19),(.038,1.23),(.044,1.245),(.038,1.263)],H,16)
        p.turn('Brass',[(.044,1.058),(.049,1.063),(.049,1.073),(.042,1.08)],H,16)
        p.turn('Bronze',[(.045,1.242),(.046,1.254),(.036,1.27),(.019,1.28)],H,16)
        for s in (-1,1):
            F=A@T(.954,0,.067*s)@Rx(pi if s<0 else 0)
            p.box('Bronze',(0,0,.004),(.124,.094,.024),.007,F)
            p.bolt('Brass',F@T(0,0,.016),.021,6)
        # Split Y braces on the inner wheel. A small engraved index every half spoke.
        for side in (-1,1):
            arc=[(.626+.257*t,side*(.024+.145*t**1.75)) for t in (j/9 for j in range(10))]
            scroll(p,'Bronze',A,arc,.016)
        B=A@Rz(pi/8)
        for s in (-1,1):
            for m in (-1,0,1):
                p.box('Brass',(.956,0,s*.07),(.049 if m==0 else .023,.012,.008),0,B@Rz(.043*m))
    p.finish('R13_C_SluiceHelm')
    p=Part()
    p.turn('Iron',[(.082,-.176),(.166,-.176),(.206,-.132),(.218,-.085),
                       (.218,.085),(.206,.132),(.166,.176),(.082,.176),(.082,-.176)],W,48)
    for s in (-1,1):
        D=W@Rx(pi if s<0 else 0)
        p.ring('Bronze',D@T(0,0,.122),.19,.069,.048,.007,48)
        p.ring('Brass',D@T(0,0,.172),.139,.022,.024,.005,40)
        for i in range(8):
            p.bolt('Copper',D@Rz((i+.5)*pi/4)@T(.186,0,.145),.016,6)
    p.rod('Iron',(0,0,-.216),(0,0,.742),.083,24,M=W)
    p.bolt('Bronze',W@Rx(pi)@T(0,0,.21),.072,8)
    p.box('Brass',(0,-.073,-.158),(.037,.038,.143),.004,W)
    # Hollow pin socket, dog, short crank on the original switching side.
    K=W@Rz(-.685)
    p.bar('Iron',(.18,0,-.128),(.715,0,-.14),.074,.048,.009,K)
    p.rod('Bronze',(.711,0,-.27),(.711,0,-.098),.029,16,M=K)
    p.turn('Oak',[(.032,-.29),(.045,-.279),(.046,-.253),(.038,-.231),(.035,-.185),(.045,-.168)],K@T(.711,0,0),16)
    p.ring('Bronze',W@T(0,0,-.108),.302,.036,.039,.004,56)
    for i in range(8):
        A=W@Rz(i*pi/4)@T(.304,0,-.093)@Rx(pi)
        p.ring('Brass',A,.027,.019,.101,.003,14)
    p.finish('R13_C_HelmBossAndDog')



def transmission():
    # Pinion pitch diameter .42 m, 14 teeth. Rack face lies on its pitch tangent.
    P=T(0,-42.094,-3.95)@Rx(Q)
    p=Part()
    p.turn('Iron',[(.076,-.09),(.12,-.09),(.132,-.067),(.187,-.067),(.192,-.054),
                   (.192,.054),(.187,.067),(.132,.067),(.12,.09),(.076,.09),(.076,-.09)],P,56)
    for j in range(14):
        tooth=P@Rz(tau*j/14)
        p.layers('Bronze',[[(x,y,z) for y,z in [(-w,-h),(w,-h),(w,h),(-w,h)]]
                   for x,w,h in [(.18,.027,.059),(.203,.024,.06),(.229,.013,.057)]],tooth)
        if not j%2:
            for s in (-1,1):
                p.bolt('Brass',tooth@T(.157,0,s*.066)@Rx(0 if s>0 else pi),.012,6)
    # Ladder-tooth rack and keeper cheeks. The slider disappears into a slotted shoe.
    p.box('Iron',(.292,-42.094,-4.295),(.109,.144,2.88),.009)
    for j in range(-16,11):
        z=-3.95+(j+.5)*pi*.42/14
        k.prism(p('Bronze'),[(.25,z-.029),(.207,z-.021),(.196,z-.015),
                         (.196,z+.015),(.207,z+.021),(.25,z+.029)],-42.15,-42.038)
    for y in (-42.174,-42.014):
        p.box('Copper',(.289,y,-4.29),(.095,.018,2.82),.004)
        for i in range(10):
            p.bolt('Iron',T(.29,y+(-.008 if y<-42.1 else .008),-5.34+i*.246)@Rx(Q if y<-42.1 else -Q),.012)
    p.box('Bronze',(.295,-42.094,-2.847),(.19,.208,.071),.007)
    p.finish('R13_S_PinionAndRack')

    p=Part()
    for j,y in enumerate((-41.894,-42.236)):
        A=T(0,y,-3.95)
        p.ring('Bronze',A@Rx(Q),.119,.07,.134,.009,40)
        for direction in (-1,1):
            p.ring('Brass',A@T(0,direction*.065,0)@Rx(Q),.115,.043,.026,.004,36)
        p.box('Iron',(0,0,-.168),(.393,.121,.125),.015,A)
        p.box('Bronze',(0,0,.152),(.365,.12,.056),.01,A)
        for s in (-1,1):
            p.box('Iron',(.155*s,0,-.003),(.048,.117,.271),.008,A)
            p.bolt('Copper',A@T(.151*s,0,.179),.024,6,'Iron')
        p.box('Oak',(0,0,-.827),(.198,.154,1.21),.014,A)
        for z in (-.227,-.36,-1.311):
            p.box('Iron',(0,0,z),(.23,.176,.076),.008,A)
        for s in (-1,1):
            if s>0:
                continue
            p.bar('Iron',(.05*s,0,-.261),(.42*s,0,-1.451),.079,.085,.006,A)
        p.box('Basalt',(-.13,0,-1.475),(.758,.247,.113),.016,A)
        p.box('Iron',(-.133,0,-1.412),(.697,.214,.037),.005,A)
        for x in (-.437,.141):
            p.bolt('Bronze',A@T(x,0,-1.391),.026,6,'Iron')
    for z in (-5.418,-4.38,-3.562):
        p.box('Iron',(.39,-42.094,z),(.074,.464,.104),.008)
        for y in (-42.222,-41.966):
            p.box('Bronze',(.264,y,z),(.3,.072,.104),.009)
            p.bolt('Brass',T(.384,y,z+.051),.018,6)
    p.box('Iron',(.416,-42.094,-4.5),(.082,.156,1.958),.01)
    p.box('Iron',(.298,-42.09,-5.471),(.41,.5,.053),.008)
    p.finish('R13_S_AxlePedestals')

    # Cranked lifting crosshead below the slab returns to the historic stem at y=-42.58.
    p=Part()
    p.bar('Iron',(.299,-42.095,-5.635),(0,-42.58,-5.635),.141,.159,.008)
    p.rod('Iron',(0,-42.58,-7.01),(0,-42.58,-5.58),.068,18)
    for z in (-5.932,-6.066,-6.59,-6.84):
        p.turn('Bronze',[(.082,0),(.11,.016),(.11,.079),(.092,.101)],T(0,-42.58,z),20)
    p.box('Iron',(0,-42.641,-6.964),(.326,.252,.268),.024)
    p.bolt('Brass',T(0,-42.516,-6.956)@Rx(-Q),.061,8,'Iron')
    for s in (-1,1):
        p.bar('Iron',(s*.07,-42.54,-6.934),(s*1.24,-42.54,-7.253),.092,.105,.006)
        p.box('Bronze',(s*1.26,-42.565,-7.291),(.2,.147,.237),.012)
        p.bolt('Copper',T(s*1.26,-42.489,-7.251)@Rx(-Q),.036,6)
    p.finish('R13_S_GateYoke')

    p=Part()
    for j in range(13):
        x=(j-6)*.236
        p.box('Oak' if j%4 else 'Walnut',(x,-42.68,-7.608),(.232,.156,.828),.008)
    for s in (-1,1):
        x=s*1.612
        p.box('Iron',(x,-42.683,-8.052),(.132,.27,3.786),.014)
        for y in (-42.816,-42.541):
            p.box('Bronze',(s*1.562,y,-8.046),(.242,.062,3.769),.011)
        p.box('Patina',(s*1.636,-42.503,-8.04),(.036,.026,3.723),.005)
        for j in range(7):
            z=-9.286+.491*j
            p.box('Iron',(s*1.676,-42.718,z),(.216,.596,.114),.009)
            p.bolt('Bronze',T(s*1.681,-42.422,z)@Rx(-Q),.036,6,'Patina')
        p.box('Basalt',(s*1.81,-42.802,-8.11),(.296,.531,3.722),.028)
    for j,z in enumerate((-8.008,-7.803,-7.277)):
        p.box('Iron',(0,-42.581,z),(3.072,.058,.142 if j==2 else .087),.008)
        for i in range(-6,7):
            p.bolt('Bronze',T(i*.236,-42.553,z)@Rx(-Q),.019,7)
    # The weir lip touches the original water curtain at z=-8.05 without covering its face.
    p.box('Patina',(0,-42.58,-8.031),(3.031,.144,.037),.006)
    for x in (-1.23,-.64,0,.64,1.23):
        p.box('Iron',(x,-42.55,-7.561),(.083,.042,.81),.006)
        for z in (-7.925,-7.419):
            p.bolt('Copper',T(x,-42.53,z)@Rx(-Q),.023,6)
    p.finish('R13_S_OakGateAndShoes')


def gate_arch():
    # Segmental arch with the same centre of curvature as the original opening.
    p=Part()
    R=(2.4**2+1.25**2)/2.5
    half=math.asin(2.4/R)
    M=T(0,-40.42,-6-R)@Rx(Q)
    for i in range(23):
        a=Q-half+2*half*i/23
        b=a+half*2/23
        key=i==11
        segment(p,'Ashlar' if key else ('Verdant' if i in (0,4,7,16,22) else 'Basalt'),
                M,R-.353-(.066 if key else 0),R+.045,a+.002,b-.002,
                -.392 if key else -.342-.006*(i%4),.148,.013,3)
        if not key:
            segment(p,'Basalt',M,R+.042,R+.104,a+.001,b-.001,-.303,.081,.008,2)
    for s in (-1,1):
        for j in range(6):
            p.box('Verdant' if j in (0,1,5) else 'Basalt',(s*2.262,-40.325,-9.411+.373*j),
                  (.439,.55,.365),.022)
        p.box('Basalt',(s*2.31,-40.315,-7.277),(.568,.648,.179),.023)
        p.box('Ashlar',(s*2.31,-40.318,-7.189),(.55,.61,.039),.007)
        for j in range(9):
            for i in range(2):
                x=(2.535,3.17 if j%2 else 3.54,4.122)
                p.box('Basalt' if (i+2*j)%5 else 'Verdant',(s*(x[i]+x[i+1])*.5,-40.414,-8.866+.329*j),
                      (x[i+1]-x[i]-.013,.16,.317),.012)
    p.finish('R13_S_WeirVoussoirs')
    # Iron cramps clench the spandrels. Broken carbonate trails sit below individual joints.
    p=Part()
    rng=random.Random(130)
    for s in (-1,1):
        for x in (2.94,3.85):
            A=T(s*x,-40.322,-6.56)@Rx(-Q)
            p.box('Iron',(0,0,0),(.079,.583,.04),.011,A)
            p.box('Iron',(0,0,0),(.358,.076,.044),.009,A)
            p.bolt('Bronze',A@T(0,0,.025),.052,6,'Iron')
            for h in (-.213,.213):
                p.bolt('Iron',A@T(0,h,.02),.019,6)
        for j in (1,2,4,5):
            origin=-9.411+.373*j+.171
            for i in range(rng.randint(3,7)):
                x=s*(2.184+rng.random()*.247)
                p.rod('Ashlar' if i%3==0 else 'Patina',(x,-40.05,origin),
                      (x+.004,-40.048,origin-rng.uniform(.039,.25)),rng.uniform(.006,.015),6,.002)
    p.finish('R13_S_FineWeirCramps')


def handrails():
    # Retain the existing iron rails and collisions. Put a separate wear strip on each run.
    p=Part()
    p.bar('Bronze',(-4.112,-40.32,-4.412),(4.112,-40.32,-4.412),.088,.044,.011)
    p.bar('Iron',(-4.107,-40.32,-5.369),(4.107,-40.32,-5.369),.045,.047,.006)
    for s in (-1,1):
        p.bar('Bronze',(4.1*s,-40.40,-4.415),(4.1*s,-35.18,-7.917),.082,.05,.01)
        p.bar('Iron',(4.1*s,-40.40,-5.322),(4.1*s,-35.18,-8.822),.05,.038,.006)
        for j in range(1,7):
            y=-40.4+.87*j
            z=-5.5-3.5*j/6
            for dz in (.095,.538,.987):
                p.box('Bronze' if dz!=.538 else 'Iron',(4.1*s,y,z+dz),(.079,.079,.073),.008)
            p.box('Iron',(4.1*s,y,z-.035),(.102,.11,.227),.009)
        p.bar('Iron',(4.1*s,-40.32,-4.456),(4.1*s,-40.4,-4.456),.081,.083,.007)
    for i in range(10):
        A=T(-4.1+8.2*i/9,-40.32,-5.5)
        p.box('Iron',(0,-.041,.083),(.144,.242,.184),.012,A)
        for z in (.179,.55,.983):
            p.box('Bronze',(0,0,z),(.086,.086,.053),.007,A)
        p.bolt('Bronze',A@T(0,.084,.085)@Rx(-Q),.027,6,'Iron')
        if i in (0,9):
            p.turn('Bronze',[(.054,1.045),(.068,1.119),(.045,1.142),(.016,1.17)],A,10)
    p.finish('R13_S_RailShoesAndCaps')
    p=Part()
    # A small forged drop in each bay, not a sight screen at eye level.
    for i in range(9):
        A=T(-4.1+8.2*(i+.5)/9,-40.32,-5.16)@Rx(Q)
        for j in (-1,1):
            p.bar('Iron',(.425*j,.209,0),(0,-.202,0),.025,.03,.003,A)
        p.ring('Bronze',A@T(0,.042,0),.108,.022,.034,.003,20)
        p.box('Iron',(0,.181,0),(.027,.083,.025),.003,A)
        p.box('Iron',(0,-.14,0),(.027,.156,.025),.003,A)
    p.finish('R13_S_FineSpandrelDrops')


def cooperage():
    # One stave mesh shared across rooms. Hoop stations follow the barrel's bilge.
    p=Part()
    profile=[(.279,0),(.296,.089),(.321,.252),(.334,.467),(.321,.684),(.298,.851),(.284,.919)]
    R=random.Random(803)
    for i in range(16):
        x0=tau*i/16+.004
        x1=x0+tau/16-.008
        loop=[(r,z) for r,z in profile]+[(r-.029,z) for r,z in reversed(profile)]
        loop[6]=(.284,.919-R.uniform(0,.008))
        loop[7]=(.255,loop[6][1]-.003)
        loop.append(loop[0])
        k.lathe(p(['Oak','Bark','Oak','Walnut','Oak'][i%5]),loop,2,I4,x0,x1)
    p.turn('Ebony',[(.256,.034),(.259,.065)],I4,32)
    for i,(z,r,w) in enumerate(((.068,.292,.058),(.249,.322,.039),(.681,.322,.039),(.852,.299,.059))):
        d=.006 if i<2 else -.006
        p.turn('Iron',[(r-.011-d,z-w/2),(r+.008-d,z-w/2),(r+.012-d,z-w/2+.004),
                       (r+.012+d,z+w/2-.004),(r+.008+d,z+w/2),(r-.011+d,z+w/2),(r-.011-d,z-w/2)],I4,32)
        B=Rz(-1.4+i*.82)@T(r+.012,0,z)
        p.box('Iron',(0,0,0),(.014,.089,w*.92),.003,B)
        for k_ in (-1,1):
            p.bolt('Bronze',B@T(.007,k_*.024,0)@Ry(Q),.009)
    lid=Part()
    lid.ring('Walnut',T(0,0,.803),.251,.056,.029,.004,32)
    for i in range(-3,4):
        a=i*.071-.034; b=i*.071+.034
        x0=sqrt(.251**2-a*a); x1=sqrt(.251**2-b*b)
        k.plate(lid('Oak' if i%3 else 'Bark'),[(-x0,a),(x0,a),(x1,b),(-x1,b)],.816,.879)
    for y in (-.124,.124):
        lid.box('Walnut',(0,y,.885),(.39,.041,.021),.003)
        for x in (-.153,.153):
            lid.bolt('Iron',T(x,y,.895),.008)
    lid.bolt('Bark',T(.066,.011,.88),.035,14,'Iron')
    rows=[('R13_C_WestCask',-5.3,-33.4,.28,1),('R13_C_WestKeg',-4.7,-33,-.37,1),
          ('R13_C_RagTun',5.35,-34,1.25,0),('R14_C_DrainCask',-5.2,-27.3,-.64,1),
          ('R14_C_DrainKeg',-4.5,-27.5,.92,1)]
    for j,(name,x,y,a,cap) in enumerate(rows):
        A=T(x,y,-8.999)@Rz(a)
        if j==0:
            body=p.finish(name,A,32)
            top=lid.finish(name+'Lid',A)
        else:
            place(body,name,A)
            if cap:
                place(top,name+'Lid',A)


def cloth():
    # Double layer with a rolled fold over the south rim, hanging clear of the desk.
    p=Part()
    W=T(5.35,-34,-9)
    nx=29
    def point(i,j):
        u=i/(nx-1)
        x=(u-.5)*.433
        dy=sqrt(.292**2-x*x)
        ripple=sin(7*pi*u+.55*sin(j*.35))*.012+sin(15*pi*u-.12*j)*.004
        if j<=6:
            t=j/6
            return (x,-dy*t,.84+.103*t+.024*sin(t*pi)+ripple*.64)
        if j<=12:
            a=Q*(j-6)/6
            # The hoop stands proud of the timber. Turn the wide edges around it.
            return (x,-dy-(.062+.019*abs(x/.217))*sin(a),.882+.061*cos(a)+ripple*.64)
        t=(j-12)/15
        xx=x*(1+.074*t)+.026*t*t
        fall=sqrt((.354+.029*sin(t*Q))**2-xx*xx)
        return (xx,-fall-ripple*(.65+.6*t),
                 .882-.468*t+.044*t*(sin(5*u)+.24*sin(15*u))+.007*sin(u*pi*4))
    # Extrude along the changing binormal so fabric has a visible edge and a watertight underside.
    A=[[V(point(i,j)) for i in range(nx)] for j in range(28)]
    vs=[]; fs=[]; N=nx*28
    for s in (-1,1):
        for j in range(28):
            for i in range(nx):
                tangent=A[min(27,j+1)][i]-A[max(0,j-1)][i]
                normal=(A[j][min(nx-1,i+1)]-A[j][max(0,i-1)]).cross(tangent).normalized()
                vs.append(A[j][i]+s*.0028*normal)
    for j in range(27):
        for i in range(nx-1):
            a=j*nx+i
            fs.extend([(a,a+1,a+1+nx,a+nx),(a+N,a+nx+N,a+nx+N+1,a+N+1)])
    border=list(range(nx))+[j*nx+nx-1 for j in range(1,28)]+list(range(N-2,N-nx-1,-1))+[j*nx for j in range(26,0,-1)]
    for a,b in zip(border,border[1:]+border[:1]):
        fs.append((a,b,b+N,a+N))
    p('Linen').add(vs,fs)
    for j in (24,26,27):
        p.wire('Cord' if j==27 else 'Indigo', [v+V((0,-.003,0)) for v in A[j]],(0,0,1),.004 if j!=24 else .002,6)
    for i,v in enumerate(A[-1]):
        p.rod('Cord',v,v+V((.003*sin(i),-.002,-.02-.012*sin(4*i))),.002,5,.001)
    p.turn('Verdant',[(.283,.814),(.282,.843)],I4,32)
    p.ring('Patina',T(0,0,.843),.259,.009,.003,.0008,36)
    p.finish('R13_C_DrippingLinen',W,44)


def watch_desk():
    # Top face z=-8.22 is the exact underside of the original brass lamp.
    M=T(4.88,-33.14,-9)
    p=Part()
    for j in range(4):
        p.box('Oak' if j%3 else 'Walnut',(-.237+.158*j,0,.744),(.155,1.065,.072),.005)
    for x in (-.236,.236):
        for y in (-.454,.454):
            F=T(x,y,0)
            p.box('Oak',(0,0,.367),(.082,.081,.702),.008,F)
            p.box('Iron',(0,0,.048),(.093,.092,.094),.005,F)
            p.box('Walnut',(0,0,.15),(.099,.096,.031),.004,F)
            p.box('Walnut',(0,0,.516),(.102,.097,.047),.006,F)
            p.bolt('Bronze',F@T(-.046,0,.065)@Ry(-Q),.012)
        p.box('Oak',(x,0,.236),(.045,.939,.057),.004)
    for y in (-.453,.453):
        p.box('Oak',(0,y,.603),(.51,.066,.19),.005)
        p.box('Walnut',(0,y,.216),(.51,.066,.077),.006)
        p.box('Iron',(0,y*1.1,.729),(.634,.034,.055),.005)
        for x in (-.243,.243):
            p.bolt('Iron',T(x,y,.779),.011)
    p.box('Ebony',(.247,0,.608),(.051,.881,.196),.005)
    p.box('Walnut',(-.251,0,.538),(.054,.89,.051),.005)
    for y in (-.31,.31):
        p.box('Oak',(-.023,y,.639),(.51,.041,.144),.006)
    p.box('Oak',(-.358,0,.627),(.039,.592,.147),.008)
    p.box('Walnut',(-.381,0,.627),(.016,.521,.099),.008)
    p.box('Bark',(-.141,0,.57),(.423,.563,.024),.002)
    for y in (-.274,.274):
        p.box('Oak',(-.141,y,.623),(.421,.021,.099),.003)
    for y in (-.099,.099):
        p.bolt('Bronze',T(-.39,y,.631)@Ry(-Q),.021,8,'Iron')
    p.wire('Brass',[(-.412,.1*cos(pi*j/14),.633-.056*sin(pi*j/14)) for j in range(15)],(1,0,0),.008)
    p.finish('R13_C_LamplighterDesk',M)
    p=Part()
    for j in range(4):
        p.box('Parchment',(-.19+.008*j,-.04*j,.585+.005*j),(.245,.246,.004),.001,T(0,0,0)@Rz(.055*j))
    # Shift sheets: filled lines, level ticks and one unfilled column, no invented text.
    F=T(.07,-.115,.781)@Rz(.135)
    for j in range(5):
        p.box('Parchment',(0,0,.002+j*.0036),(.305,.393,.0034),.001,F@Rz(.034*(j-4)))
    for x in (-.121,-.073,.075,.116):
        p.box('Ink',(x,0,.0185),(.0015,.343,.001),0,F)
    rng=random.Random(131)
    for j in range(10):
        y=.141-j*.031
        p.box('Ink',(0,y,.0186),(.239,.0012,.001),0,F)
        if j<7:
            for h in range(2):
                p.box('Ink',(-.013,y-.009-h*.009,.0187),(rng.uniform(.043,.116),.002,.0011),0,F)
            for i in range(1+j%4):
                p.box('Ink',(-.112+i*.009,y-.014,.019),(.002,.016,.001),0,F)
    p.bolt('Wax',F@T(.095,-.125,.019),.027,14)
    for j in range(3):
        p.box('Wine',(.096,-.126+j*.006,.0395),(.022,.0021,.0018),0,F)
    p.turn('Iron',[(.046,0),(.051,.009),(.048,.061),(.032,.08),(.032,.106),
                   (.022,.106),(.022,.066),(.041,.048),(.041,.009),(.046,0)],T(-.216,-.327,.78),20)
    p.ring('Brass',T(-.216,-.327,.876),.031,.011,.015,.002,20)
    p.rod('Ink',(-.216,-.327,.793),(-.216,-.327,.862),.024,16)
    p.rod('Honey',(-.219,-.329,.814),(-.179,-.372,1.059),.007,8,.004)
    p.rod('Bark',(-.224,-.13,.786),(-.184,.115,.786),.007,8,.004)
    p.finish('R13_C_FineShiftLedger',M)


def pin_tray():
    T0=T(-1.3,-42.2,-5.478)@Rz(.07)
    p=Part()
    p.box('Oak',(0,0,.013),(.438,.196,.037),.006)
    for s in (-1,1):
        p.box('Walnut',(0,.092*s,.042),(.441,.017,.053),.003)
        p.box('Iron',(.213*s,0,.044),(.019,.195,.055),.003)
        p.box('Leather',(.112*s,0,.037),(.042,.175,.013),.002)
        p.bolt('Bronze',T(s*.212,.041,.07),.009)
    p.turn('Iron',[(.01,-.172),(.022,-.14),(.022,.096),(.029,.098),(.03,.122),(.016,.134)],T(0,0,.07)@Ry(Q),14)
    p.ring('Bronze',T(.154,0,.07),.035,.013,.017,.002,24)
    for x in (-.156,.065):
        p.box('Brass',(x,0,.045),(.03,.061,.025),.003)
    p.finish('R13_C_FineGatePinCase',T0)


def headrace():
    # A short broken-bond return in the downstream reveal, clear of module 19.
    p=Part()
    rng=random.Random(1380)
    R=(2.4**2+1.25**2)/2.5
    half=math.asin(2.4/R)
    M=T(0,0,-6-R)@Rx(Q)
    for row in range(3):
        n=22+row%2
        for i in range(n):
            a=Q-half+2*half*i/n
            b=a+half*2/n
            segment(p,'Basalt' if rng.random()>.22 else 'Verdant',M,R-.32-rng.uniform(0,.019),R+.011,
                    a+.002,b-.002,40.578+.577*row,41.146+.577*row,.012,2)
        for side in (-1,1):
            for j in range(6):
                p.box('Verdant' if j<2 else 'Basalt',(side*2.231,-40.86-.577*row,-9.425+.36*j),
                      (.36,.563,.352),.014)
    p.finish('R13_S_ThroatLining')
    # Retaining shoes, high-water gauges and brass-headed float guides on each pier.
    p=Part()
    for side in (-1,1):
        J=T(2.293*side,-40.039,-9.449)
        p.box('Oak',(0,0,.708),(.212,.049,1.769),.008,J)
        p.box('Ebony',(0,.024,.733),(.148,.011,1.534),.004,J)
        for j in range(30):
            w=.118 if j%5==0 else (.075 if j%2 else .053)
            p.box('Brass' if j%5 else 'Ivory',(-side*(.057-w/2),.031,j*.05),
                      (w,.006,.012 if j%5==0 else .006),0,J)
        for h in (-.083,.488,1.554):
            p.box('Iron',(0,.012,h),(.252,.077,.048),.006,J)
            for x in (-.089,.089):
                p.bolt('Bronze',J@T(x,.05,h)@Rx(-Q),.013,6)
        for z in (-.125,1.449):
            p.bar('Bronze',(-side*.19,-.063,z),(-side*.19,.091,z),.047,.043,.005,J)
        p.rod('Bronze',(-side*.19,.079,-.118),(-side*.19,.079,1.449),.012,10,M=J)
        p.ring('Patina',J@T(-side*.19,.079,.009),.047,.052,.117,.009,18)
    p.finish('R13_S_TideStaff')
    # Cellar rope loosely coiled on the covered tun with a tucked end.
    p=Part()
    for layer in range(2):
        pts=[]
        for j in range(96):
            a=tau*3*j/95+layer*.6
            r=.094+.074*j/95
            pts.append((r*cos(a),.86*r*sin(a),.907+.02*layer+.003*cos(2*a)))
        p.wire('Cord',pts,(0,0,1),.011,8)
    for j in range(5):
        p.ring('Leather',T(.122,.015*j-.03,.919)@Rx(Q),.046,.008,.013,.001,12)
    p.finish('R13_C_FineMooringCoil',T(-4.7,-33,-9)@Rz(-.37))


def footbridge():
    # Keep the original 5.2 x 1.785 footprint. Nine continuous hewn boards bear on
    # transverse joists and two stringers seated in the bank masonry.
    M=T(0,-23,-9)
    p=Part()
    for side in (-1,1):
        y=side*.69
        p.box('Walnut',(0,y,-.196),(4.508,.205,.229),.014)
        p.box('Bark',(0,side*.875,-.069),(4.28,.089,.143),.009)
        for x in (-2.113,2.113):
            p.box('Basalt',(x,y,-.311),(.319,.345,.25),.021)
            p.box('Iron',(x,y,-.271),(.315,.256,.057),.006)
        for sx in (-1,1):
            for j in range(2):
                x=sx*(1.46+.267*j)
                p.bar('Oak',(sx*2.124,y,-.427),(x,y,-.216),.141,.144,.01)
                p.box('Iron',(x,side*.796,-.196),(.081,.024,.239),.005)
                p.bolt('Bronze',T(x,side*.807,-.181)@Rx(-side*Q),.026,6,'Iron')
    for x in (-1.847,-.63,.63,1.847):
        p.box('Oak',(x,0,-.039),(.141,1.735,.11),.006)
        for s in (-1,1):
            p.box('Iron',(x,s*.893,-.059),(.113,.071,.146),.009)
            p.bolt('Bronze',T(x,s*.927,-.045)@Rx(-s*Q),.017,6)
    p.finish('R14_C_TrestleAndBearingPockets',M)

    p=Part()
    rng=random.Random(1402)
    tops=[]
    for i in range(9):
        z=.084+rng.uniform(-.002,.002)
        y=(i-4)*.2
        w=.093+rng.uniform(-.002,.002)
        ends=[-2.595+rng.uniform(-.014,.015),2.595+rng.uniform(-.014,.015)]
        tops.append((y,z))
        loops=[]
        for j,x in enumerate([ends[0],-2.531,-2.13,-1.84,-1.2,-.63,0,.63,1.2,1.84,2.13,2.531,ends[1]]):
            wear=.004 if j in (0,12) else .001*abs(sin(i*x))
            top=z-wear
            left=-w+rng.uniform(-.001,.002)
            right=w+rng.uniform(-.002,.001)
            if (i,j) in ((1,0),(7,12),(3,1),(5,0)):
                right-=.023
            loops.append([(x,y+a,b) for a,b in [(left+.007,.014),(right-.007,.014),
                        (right,.022),(right,top-.006),(right-.008,top),(.01,top+.001),
                        (left+.007,top),(left,top-.007),(left,.024)]])
        p.layers(('Oak','Bark','Oak','Walnut','Oak','Bark','Oak','Oak','Walnut')[i],loops)
        # Scarf checks disappear to a point along the fibres.
        for s in (-1,1):
            v=y+rng.uniform(-.055,.055)
            x=s*2.516
            d=rng.uniform(.116,.529)
            k.plate(p('Ebony'),[(x,v-.005),(x-s*d*.45,v-.001),
                     (x-s*d,v+.013),(x-s*d*.4,v+.005),(x,v+.004)],z-.004,z+.0018)
        if i in (0,8):
            p.box('Verdant',(0,y+(-.079 if i==0 else .079),z-.005),(5.028,.012,.013),.002)
    p.finish('R14_C_WeatheredDeck',M,29)
    p=Part()
    for i,(y,z) in enumerate(tops):
        for j,x in enumerate((-2.337,-1.847,-.63,.63,1.847,2.337)):
            for hand in (-1,1):
                a=x+rng.uniform(-.021,.021)
                b=y+hand*.049+rng.uniform(-.006,.006)
                F=T(a,b,z+.0007)@Rz(rng.uniform(-.24,.24))
                p.turn('Ebony',[(.017,-.005),(.018,.001)],F,10)
                p.bolt('Iron' if j not in (0,5) else 'Bronze',F@T(0,0,-.002),.012,5)
        if i in (2,5,7):
            F=T(rng.choice([-1,1])*rng.uniform(.76,1.54),y,z+.002)@Rz(.016)
            k.plate(p('Walnut'),[(-.076,-.038),(0,-.019),(.076,-.038),
                    (.076,.038),(0,.019),(-.076,.038)],-.007,.001,F)
            for x in (-.049,.049):
                p.bolt('Honey',F@T(x,0,0),.007,8)
    for s in (-1,1):
        for y in (-.47,.47):
            A=T(s*2.483,y,.084)
            p.box('Iron',(0,0,.004),(.079,.768,.018),.004,A)
            # The burnished lip faces the approaching walker on each bank.
            p.box('Brass',(.027*s,0,.013),(.017,.758,.006),.002,A)
            for j in range(4):
                p.bolt('Brass',A@T(0,-.299+j*.199,.013),.013,6)
        for y in (-.8,.8):
            F=T(s*2.574,y,.025)
            p.box('Iron',(0,0,0),(.067,.121,.164),.005,F)
            p.bolt('Bronze',F@T(0,0,.081),.018)
    p.finish('R14_C_FineBridgeDogs',M)


def freight():
    p=Part()
    for i in range(5):
        x=(i-2)*.172
        for y in (-.331,.331):
            p.box('Oak' if i%2 else 'Bark',(x,y,.318),(.167,.034,.559),.004)
        p.box('Oak' if i!=1 else 'Bark',(x,0,.588),(.168,.64,.041),.004)
    for s in (-1,1):
        for z in (.069,.564):
            p.box('Walnut',(0,s*.348,z),(.914,.053,.088),.005)
            p.box('Walnut',(s*.444,0,z),(.053,.646,.088),.005)
        for y in (-.335,.335):
            p.box('Walnut',(s*.428,y,.32),(.079,.068,.638),.004)
            for z in (.069,.564):
                F=T(s*.428,y,z)
                p.box('Iron',(0,.034*(1 if y>0 else -1),0),(.085,.024,.092),.004,F)
                p.bolt('Bronze',F@T(0,.047*(1 if y>0 else -1),0)@Rx(-Q if y>0 else Q),.012,6)
        for j in range(4):
            p.box('Oak' if j else 'Bark',(s*.412,(j-1.5)*.156,.321),(.034,.152,.518),.004)
        p.bar('Oak',(-.37,s*.356,.115),(.37,s*.356,.514),.031,.074,.004)
        p.box('Iron',(s*.304,0,.611),(.041,.703,.017),.003)
        for hand in (-1,1):
            p.box('Iron',(s*.304,.351*hand,.545),(.041,.022,.148),.003)
            p.bolt('Iron',T(s*.304,.291*hand,.618),.013,6)
        p.wire('Cord',[(s*(.433+.057*sin(t)),.099*cos(t),.382-.081*sin(t))
                for t in (j*pi/14 for j in range(15))],(1,0,0),.013)
    p.box('Bark',(0,0,.028),(.869,.696,.061),.006)
    master=p.finish('R14_C_TransitChest',T(4.9,-24,-9)@Rz(.2))
    place(master,'R14_C_SpareChest',T(5,-23.2,-9)@Rz(-.2)@Matrix.Diagonal((.827,.872,.951,1)))
    p=Part()
    # Buckled leather keeper over the second lid.
    for y in (-.22,.22):
        p.box('Leather',(0,y,.591),(.727,.057,.019),.005)
        p.box('Brass',(.066,y,.608),(.082,.074,.013),.002)
        p.box('Leather',(.066,y,.616),(.057,.051,.008),.002)
        p.box('Brass',(.031,y,.622),(.045,.008,.006),.002)
    p.finish('R14_C_FineChestBelts',T(5,-23.2,-9)@Rz(-.2))


def arcade():
    # Five rib centres, as surveyed. No change to the tunnel, side walls or crawl openings.
    spring=-7.9
    r=(5.99**2+5.16**2)/(2*5.16)
    half=math.asin(5.99/r)
    C=T(0,0,spring+5.16-r)@Rx(Q)
    p=Part()
    # A smooth splay links the cuts to the full depth of the previous and next
    # voussoir. The bed stays on the original radius so the arch remains bonded.
    def recess(a,radius):
        angle=min(a,pi-a)
        t=max(0,min(1,(angle-.228)/.115,(.565-angle)/.113))
        return .36*t*t*(3-2*t) if radius<r-.2 else 0.

    for j in range(37):
        key=j==18
        a=Q-half+2*half*j/37
        b=a+2*half/37
        # Cut back the springer for the original candle cup and its flame.
        # Cut both hands as the candle is a C object and the rib stays fixed.
        throat = min(j,36-j)
        sub=5 if 1<=throat<=5 else 3
        segment(p,'Ashlar' if key else ('Basalt' if j%7 not in (1,3) else 'Verdant'),
                C,r-.399-(.062 if key else 0),r+.064,a+.001,b-.001,
                -.32-(.049 if key else .005*cos(j*4)),.322+(.058 if key else .005*sin(j*4)),.014,sub,recess)
        segment(p,'Verdant' if j%4 else 'Basalt',C,r-.426,r-.366,a+.0008,b-.0008,
                -.157,.157,.009,sub-1,recess)
    for s in (-1,1):
        for j in range(4):
            p.box('Basalt' if j in (1,2) else 'Verdant',(s*5.816,0,-8.86+j*.249),
                  (.404,.713,.241),.014)
        for h,w,d,z in ((.087,.46,.774,-8.056),(.047,.498,.8,-7.999),(.084,.544,.839,-7.94)):
            p.box('Basalt',(s*5.789,0,z),(w,d,h),.008)
        p.box('Verdant',(s*5.793,0,-8.914),(.499,.82,.19),.014)
    for j in range(5):
        name='R14_S_ArchOrder%02d'%(j+1)
        W=T(0,-15.2-3.825*j,0)
        if j==0:
            master=p.finish(name,W)
        else:
            place(master,name,W)
    # Secondary courses along the vault. Strong silhouette at the ribs, shallow joints in the fields.
    for kind in range(2):
        p=Part()
        rng=random.Random(2014+kind)
        for row in range(6):
            n=31+(row+kind)%2
            width=(3.825-.643)/6
            y=.322+row*width
            for i in range(n):
                a=Q-half+2*half*i/n
                b=a+2*half/n
                # The source vault remains behind the mortar joints.
                segment(p,'Basalt' if rng.random()<.91 else 'Verdant',C,r-rng.uniform(.021,.041),
                         r+.055,a+.00125,b-.00125,y+.007,y+width-.007,.008,2)
        for j in (kind,kind+2):
            name='R14_S_VaultBed%02d'%(j+1)
            M=T(0,-15.2-3.825*j,0)
            if j==kind:
                master=p.finish(name,M)
            else:
                place(master,name,M)
    # Copper stitching across existing cracks, and two forged candle risers reaching the original sockets.
    p=Part()
    for x,y in ((5.62,-19),(-5.62,-23),(5.62,-27)):
        s=1 if x>0 else -1
        A=T(x,y,-6.776)
        p.bar('Iron',(-.036*s,0,-.079),(-.24*s,0,-.01),.042,.043,.004,A)
        p.box('Iron',(-.085*s,0,-.066),(.294,.112,.06),.009,A)
        p.box('Bronze',(.02*s,0,-.059),(.156,.142,.19),.009,A)
        for j in (-1,1):
            p.bolt('Copper',A@T(-.06*s,j*.048,-.075)@Ry(-Q*s),.013,6)
    p.finish('R14_C_FineSconceKeys')
    # Hanger cradles for the original pipe on the west side.
    p=Part()
    for y in (-17,-20,-23,-26,-29):
        M=T(-5.65,y,-5.9)
        p.ring('Bronze',M@Rx(Q),.178,.033,.058,.005,20)
        p.bar('Iron',(-.012,0,-.168),(-.211,0,-.399),.052,.048,.006,M)
        p.box('Iron',(-.163,0,-.179),(.098,.099,.103),.007,M)
        p.bolt('Copper',M@T(-.114,0,-.18)@Ry(Q),.023,6)
    p.finish('R14_C_PipeSlings')


def water_tools():
    p=Part()
    M=T(4.9,-30.4,-9)@Rz(.084)
    # An inspection cover flush with the quay. Hook lies between the two staple pockets.
    p.box('Basalt',(0,0,-.006),(.648,.81,.047),.012)
    p.box('Iron',(0,0,.021),(.569,.741,.027),.008)
    for i in range(-4,5):
        p.box('Verdant',(.058*i,0,.035),(.052,.654,.011),.002)
    for x in (-.236,.236):
        for y in (-.339,.339):
            p.bolt('Bronze',T(x,y,.034),.016,6)
        p.ring('Iron',T(x,.166,.052)@Ry(Q),.056,.014,.022,.003,18)
        p.box('Bronze',(x,.166,.047),(.045,.053,.032),.006)
    p.finish('R14_C_DrainLid',M)
    p=Part()
    F=M@T(0,0,.062)@Rz(-.31)
    p.rod('Iron',(0,-.213,0),(0,.196,0),.016,12,.013,F)
    p.rod('Walnut',(-.115,.192,0),(.115,.192,0),.021,14,M=F)
    for s in (-1,1):
        p.ring('Brass',F@T(s*.099,.192,0)@Ry(Q),.021,.009,.019,.002,14)
    p.box('Iron',(0,.19,0),(.047,.054,.045),.008,F)
    p.bolt('Bronze',F@T(0,.192,.022),.013,6)
    for j in range(5):
        p.ring('Cord',F@T(0,.081+.014*j,0)@Rx(Q),.017,.009,.013,.002,12)
    # Continuous recurved pick with narrowing tip.
    loops=[]
    for j in range(19):
        a=pi*1.165*j/18
        r=.016 if j<12 else .016-.012*(j-12)/6
        loops.append([(.065-(.065+r*cos(tau*i/10))*cos(a),-.206-(.065+r*cos(tau*i/10))*sin(a),
                       r*sin(tau*i/10)) for i in range(10)])
    p.layers('Iron',loops,F)
    # Loft above was built in the same local frame as the handle.
    p.finish('R14_C_FineGateHook')

    # The map remains a single folded fragment at the open recess, high on its rear cheek.
    # The short oilskin pouch is out of the crouching envelope.
    M=T(-6.876,-21.6,-8.402)@Ry(Q)
    p=Part()
    p.box('Oak',(0,0,-.021),(.238,.519,.06),.008,M)
    p.box('Leather',(.022,0,.033),(.185,.452,.048),.008,M)
    for j in range(3):
        p.box('Parchment',(-.049,.012*j,.056+.004*j),(.226,.36,.004),.001,M@Rz(-.032*j))
    for i in range(2):
        pts=[(-.119+.069*j/12,.13*cos(j*.21+i*1.29),.069) for j in range(13)]
        p.wire('Ink',pts,(0,0,1),.002,5,M=M)
    p.box('Leather',(.046,0,.079),(.122,.439,.023),.006,M)
    for y in (-.155,.155):
        p.box('Cord',(.006,y,.093),(.219,.029,.012),.003,M)
        p.bolt('Bronze',M@T(.038,y,.099),.011)
    p.finish('R14_C_FineOilskinChart')


def growth():
    # Original phosphorescent beads and emission stay intact. Non-emissive raised
    # rosettes sit between them, keyed to the bank's inner plane x=2.04.
    p=Part()
    rng=random.Random(914)
    for side,y0,length,n in [(1,-19.4,.682,22),(1,-24.61,.352,9),
                              (-1,-17.09,.46,13),(-1,-28.32,.268,7)]:
        for _ in range(n):
            u=rng.uniform(-1,1)
            y=y0+u*length
            z=-9.432+rng.uniform(.018,.143)*(1-.48*abs(u))
            x=side*2.047
            for j in range(4):
                a=rng.random()*tau
                size=rng.uniform(.038,.097)
                F=T(x,y,z)@Rx(a)@Rz(Q*side)
                # Stubby cupped blades arch away from the mortar; base points inward.
                p.layers('Patina' if j==0 else 'Verdant',
                         [[(r+dx,t+dy,dz+bend) for dx,dy,dz in [(0,0,-w),(w*.45,0,0),(0,0,w),(-w*.45,0,0)]]
                          for r,t,w,bend in [(0,0,.007,0),(.005,size*.41,.017,.005),
                                         (.009,size*.83,.012,.004),(.01,size,.002,0)]], F)
    # Tiny mineral runs below the seam, keeping all water highlights free.
    for s in (-1,1):
        for j in range(1,14):
            y=-14.5-j*(17/14)
            for i in range(3):
                a=y+rng.uniform(-.14,.14)
                p.rod('Verdant',(s*2.039,a,-9.092),(s*2.039,a,-9.35+rng.uniform(-.06,.1)),
                    .011,6,.003)
    p.finish('R14_C_FineBanksideMoss')


def dais():
    O=T(0,-8.5,-9)
    p=Part()
    # Wrap around the retained stone drum. Guarantee clearance for the five old
    # stepping stones, the 12 candles on r=1.82 and the original lamp foot r=.52.
    for i in range(36):
        a=tau*(i+.5)/36
        b=a+tau/36
        if abs(cos((a+b)*.5))<.38 and sin((a+b)*.5)<0:
            continue
        segment(p,'Verdant' if i%5 in (0,2) else 'Basalt',I4,2.222,2.259+.006*sin(i),
                a+.002,b-.002,-.323,-.117,.012,3)
        segment(p,'Basalt',I4,2.139,2.223,a+.002,b-.002,-.132,-.043,.008,3)
        segment(p,'Basalt' if i%5 else 'Verdant',I4,2.021,2.167,a+.002,b-.002,-.051,.008,.006,3)
    p.ring('Verdant',T(0,0,.064),1.552,.034,.122,.007,128)
    p.ring('Bronze',T(0,0,.044),1.57,.016,.018,.003,128)
    p.ring('Bronze',T(0,0,.147),1.551,.025,.025,.004,128)
    for j in range(24):
        a=tau*j/24
        segment(p,'Basalt' if j%3 else 'Verdant',I4,1.432,1.562,a+.0015,a+tau/24-.0015,.119,.173,.006,5)
    p.finish('R14_S_TidalDrum',O)
    p=Part()
    # Top pair of meridians on the stone, never a second upright lamp.
    for rad,w in ((.64,.158),(1.329,.183)):
        p.ring('Bronze',T(0,0,.164),rad,w,.02,.004,144)
        p.ring('Verdant',T(0,0,.173),rad,w-.029,.009,.002,144)
        for side in (-1,1):
            p.ring('Brass',T(0,0,.177),rad+side*(w/2-.017),.012,.008,.002,144)
    for i in range(12):
        a=tau*i/12
        A=Rz(a)
        segment(p,'Basalt' if i%3 else 'Verdant',I4,.721,1.235,a+.008,a+tau/12-.008,.155,.168,.003,6)
        p.box('Bronze',(.98,0,.165),(.543,.024,.019),.004,A)
        p.box('Gilt',(.98,0,.175),(.495,.009,.004),0,A)
        for r in (.642,1.329):
            F=A@T(r,0,.177)
            star=[((.078 if j%2==0 else .029)*cos(j*pi/4),
                   (.078 if j%2==0 else .029)*sin(j*pi/4)) for j in range(8)]
            k.plate(p('Gilt' if i%3==0 else 'Bronze'),star,-.003,.004,F)
            p.bolt('Brass',F@T(0,0,.004),.015)
        for j in range(1,5):
            p.box('Brass',(1.355,0,.179),(.073 if j%2 else .045,.008,.005),0,A@Rz(j*tau/60))
        # Sinuous cusps reference the iron grille above. Opposing petals meet at a binding pin.
        F=A@Rz(pi/12)
        for s in (-1,1):
            profile=[(.724+.51*t,s*.121*(sin(pi*t)**.85)*(1+.29*cos(pi*t)))
                     for t in (j/16 for j in range(17))]
            scroll(p,'Bronze',F@T(0,0,.173),profile,.009,n=6)
        p.ring('Bronze',F@T(.933,0,.17),.069,.016,.013,.003,24)
        p.ring('Brass' if i%3==1 else 'Patina',F@T(.934,0,.174),.047,.008,.008,.002,20)
        p.bolt('Bronze',F@T(.934,0,.168),.021,8)
    p.finish('R14_S_TwelvePetalMeridians',O)
    p=Part()
    for i in range(12):
        A=Rz(tau*(i+.5)/12)@T(1.82,0,.004)
        p.ring('Verdant',A,.105,.064,.014,.003,28)
        p.ring('Bronze',A@T(0,0,.007),.093,.022,.017,.002,32)
        p.ring('Brass',A@T(0,0,.019),.085,.007,.009,.002,24)
        for s in (-1,1):
            p.bolt('Bronze',A@T(0,s*.123,.01),.011,6)
        # Small uneven flows around the untouched wax cylinders.
        for j in range(3):
            h=Rz(i*2.38+2.05*j)
            p.turn('Wax',[(.021,.002),(.019,.008),(.01,.009)],A@h@T(.047,0,0),8)
    p.finish('R14_S_FineCandleWells',O)


def causeway():
    # The top and the central walking band remain the original stones.
    p=Part()
    for i in range(5):
        A=T(0,-14.4+.86*i,-9)
        for s in (-1,1):
            p.box('Verdant' if i in (1,4) else 'Basalt',(s*.789,0,-.101),(.153,.828,.203),.011,A)
            p.box('Bronze',(s*.743,0,.001),(.019,.798,.009),.003,A)
            for y in (-.264,.264):
                p.box('Bronze',(.801*s,y,-.017),(.128,.043,.049),.005,A)
                p.box('Bronze',(.865*s,y,-.077),(.024,.043,.133),.005,A)
                p.bolt('Iron',A@T(.866*s,y,-.102)@Ry(Q*s),.016,6,'Patina')
            # Splayed pedestal down through the waterline under each step.
            p.box('Basalt',(.557*s,0,-.413),(.313,.567,.352),.033,A)
            p.box('Verdant',(.557*s,0,-.289),(.402,.648,.119),.014,A)
    p.finish('R14_S_CausewayCorbels')
    # Two thick threshold saddles and their incised location crosses at the fork.
    p=Part()
    for s in (-1,1):
        M=T(s*1.56,-15.42,-9)
        for h in (-1,1):
            p.box('Basalt',(0,.507*h,-.126),(1.532,.134,.255),.01,M)
            p.box('Bronze',(0,.481*h,.002),(1.527,.015,.009),.002,M)
        for x in (-.39,.39):
            F=M@T(x,0,-.007)
            p.ring('Bronze',F,.122,.032,.018,.003,32)
            p.ring('Verdant',F,.092,.032,.015,.002,24)
            for j in range(4):
                p.box('Bronze',(.141,0,.008),(.127,.021,.009),.002,F@Rz(Q*j))
    p.finish('R14_S_ChannelThreshold')


def ratchet():
    # Prevent back-driving under gate load. Pawl pivot is secured to the near
    # bearing cap by a forged outrigger. The small lever carries a captive lanyard.
    F=T(0,-41.782,-3.95)@Rx(Q)
    p=Part()
    p.ring('Iron',I4,.232,.115,.057,.007,72)
    p.ring('Bronze',I4,.128,.094,.083,.006,48)
    p.ring('Brass',T(0,0,-.028),.23,.012,.009,.002,64)
    for j in range(24):
        A=Rz(tau*j/24)
        k.plate(p('Bronze'),[(.279,-.038),(.324,.018),(.322,.027),(.277,.036)],-.023,.023,A)
        if j%3==0:
            p.bolt('Copper',A@T(.252,0,-.027)@Rx(pi),.012,6)
    p.ring('Iron',I4,.174,.035,.046,.003,40)
    p.box('Iron',(-.302,-.175,.104),(.315,.074,.083),.007)
    p.bar('Iron',(-.427,-.169,.114),(-.117,-.421,.114),.048,.057,.004)
    p.rod('Bronze',(-.401,-.177,-.041),(-.401,-.177,.147),.034,18)
    p.bolt('Brass',T(-.401,-.177,-.04)@Rx(pi),.023,6)
    k.plate(p('Iron'),[(-.606,-.258),(-.394,-.209),(-.355,-.161),
        (-.302,-.065),(-.285,-.035),(-.357,-.056),(-.42,-.144),(-.617,-.214)],-.021,.021)
    p.ring('Bronze',T(-.601,-.236,0),.044,.018,.053,.003,20)
    for i in range(10):
        L=T(-.606,-.287-.058*i,0)@Ry(i%2*Q)
        pts=[(.018*cos(a),.039*sin(a)) for a in (tau*j/14 for j in range(14))]
        p.wire('Iron' if i<9 else 'Bronze',[(x,y,0) for x,y in pts],(0,0,1),.005,6,True,L)
    p.ring('Bronze',T(-.606,-.9,0),.073,.021,.023,.004,32)
    p.finish('R13_S_RatchetAndRelease',F)


def wet_courses(room,start,end,count):
    """Dark worn inner lips on the existing channel kerbs, not a new floor."""
    p=Part()
    step=(end-start)/count
    rng=random.Random(count*80)
    for s in (-1,1):
        for j in range(count):
            y=start+(j+.5)*step
            # Leave both approaches to the island and the timber seats clear.
            if room=='R14' and (y<16.1 or abs(y-23)<1.41):
                continue
            A=T(s*2.04,-y,-9)@Rz(pi if s<0 else 0)
            w=step*.5-.014
            loss=rng.uniform(-.22,.22)
            rows=[]
            for t in (-w,-w+.039,loss-.093,loss-.026,loss+.012,loss+.077,w-.032,w):
                e=.019 if abs(t)==w else .0
                h=.035-e-.009*max(0.,1-abs(t-loss)/.092)
                gap=.012 if abs(t-loss)<.044 and j%3 else 0.
                rows.append([(x,t,z) for x,z in [(.094,-.139),(-.006,-.139),
                    (-.017,-.112),(-.017,-.022+e),(.004+gap,h-.009),(.039+gap,h),(.117,h),(.142,.012-e),(.142,-.035)]])
            p.layers('Verdant' if j%4!=1 else 'Basalt',rows,A)
            # A broken damp band sits just above the normal waterline. The top is
            # irregular and kept off the existing luminous flecks.
            row=[]
            for i in range(13):
                t=(2*i/12-1)*w
                z=-.254+rng.uniform(-.058,.069)+.029*sin(i*1.44+j)
                row.append([(0.016,t,-.487),(-.009,t,-.487),(-.009,t,z-.012),(-.003,t,z),(.016,t,z)])
            p.layers('Verdant',row,A)
            if j%4==2:
                for t in (w-.14,w+.167):
                    p.bolt('Iron',A@T(.077,t,.035),.013,6,'Bronze')
                p.box('Bronze',(.076,w+.014,.036),(.061,.402,.011),.002,A)
    p.finish(room+'_S_WaterStainedQuoins')


def build():
    wheel()
    transmission()
    ratchet()
    gate_arch()
    handrails()
    cooperage()
    cloth()
    watch_desk()
    pin_tray()
    headrace()
    footbridge()
    freight()
    arcade()
    water_tools()
    growth()
    dais()
    causeway()
    wet_courses('R13',32,43,9)
    wet_courses('R14',14.5,31.5,14)
