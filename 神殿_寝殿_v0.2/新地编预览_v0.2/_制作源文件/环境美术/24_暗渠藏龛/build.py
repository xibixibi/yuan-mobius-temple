"""24 · R14 drain refuges. Positive local X enters the wall, Z is up.
All eight physical bays are present. The existing iron screens exchange sides.
"""
import bpy
import bmesh
from math import sin, cos, pi, tau
from mathutils import Vector, Matrix
from random import Random
import kit2 as k

STATIONS = (17.6, 21.6, 25.5, 29.2)
HALF = .62
WALL = 6.0
BED = -9.0
TOP = 1.70
LID = 1.214
FLOOR = -.012
BACK = .92
END = 1.08
START = -.095
FRONT = -.092
I = Matrix.Identity(4)
T = k.T


def spans():
    """Solid portions of the two half-metre walls between the survey openings."""
    return zip((14.3, *(s+HALF for s in STATIONS)), (*(s-HALF for s in STATIONS), 31.5))


def colliders():
    """Keep authoring coordinates for EnvAssembler. Boxes under C mirror once."""
    boxes = []
    def put(side,s,x0,x1,y0,y1,z0,z1,group='S'):
        def xyz(x,y,z): return [round(q,6) for q in (x,y,z)]
        boxes.append(dict(room='R14',group=group,yaw=0,
                      center=xyz(side*(WALL+(x0+x1)/2),-s+side*(y0+y1)/2,BED+(z0+z1)/2),
                      size=xyz(x1-x0,y1-y0,z1-z0)))
    for side in (-1,1):
        for a,b in spans():
            put(side,(a+b)/2,0,.50,-(b-a)/2,(b-a)/2,-.30,TOP)
        for j,s in enumerate(STATIONS):
            put(side,s,START,END,-.78,.78,-.30,FLOOR)
            put(side,s,BACK,END,-.78,.78,FLOOR,LID)
            for y in (-.69,.69):
                put(side,s,.012,BACK,y-.09,y+.09,FLOOR,LID)
            put(side,s,FRONT,END,-.78,.78,LID,TOP)
            put(side,s,-.252,FRONT,-.68,.68,1.164,TOP)
            # Original iron grilles still provide the barred part. Only their
            # new upper shoe moves with them. It is absent at the open bay.
            if side == (-1 if j%2==0 else 1):
                put(side,s,-.015,.075,-.62,.62,1.018,LID,'C')
    return boxes


class Course:
    def __init__(self):
        self.pieces = {}

    def mat(self, material):
        if material not in self.pieces:
            self.pieces[material]=k.MB()
        return self.pieces[material]

    def box(self,material,center,size,b=.004):
        if b:
            k.cbox(self.mat(material),center,size,b)
        else:
            k.box(self.mat(material),center,size)

    def brick(self,material,x0,x1,y0,y1,z0,z1,b=.008):
        """Six planar faces and 12 straight arrises, independent mortar gaps."""
        assert min(x1-x0,y1-y0,z1-z0)>2*b
        verts=[]
        for x,y,z in [(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]:
            ix=x+(b if x==x0 else -b)
            iy=y+(b if y==y0 else -b)
            iz=z+(b if z==z0 else -b)
            verts.extend(((x,iy,iz),(ix,y,iz),(ix,iy,z)))
        faces=[]
        for i in range(8):
            faces.append((3*i,3*i+1,3*i+2))
        for i,mask in enumerate((4,2,1)):
            u,v=[j for j in (0,1,2) if j!=i]
            for j in range(8):
                if j&mask: continue
                a,c=3*j,3*(j|mask)
                faces.append((a+u,a+v,c+v,c+u))
            for a in (0,mask):
                b1=1<<(2-u)
                b2=1<<(2-v)
                faces.append(tuple(3*j+i for j in (a,a+b2,a+b1+b2,a+b1)))
        self.mat(material).add(verts,faces)

    def stud(self,material,x,y,z,r=.013):
        k.lathe(self.mat(material),[(r,-.003),(r,.004),(r*.74,.009)],8,T(x,y,z)@k.Ry(-pi/2))

    def sector(self,material,front,back,r0,r1,a0,a1,n,chamfer=.004):
        """Wedged voussoir with dressed face and two tapered mortar joints."""
        verts,faces=[],[]
        row=2*(n+1)
        for x,b in ((front,chamfer),(front+chamfer,0),(back,0)):
            for r in (r0+b,r1-b):
                for j in range(n+1):
                    a=a0+b/r+(a1-a0-2*b/r)*j/n
                    verts.append((x,r*cos(a),1.212+r*sin(a)))
        order=list(range(n+1))+list(range(row-1,n,-1))
        for off in (0,row):
            for a,b in zip(order,order[1:]+order[:1]):
                faces.append(tuple(off+i for i in (a,b,b+row,a+row)))
        for off in (0,2*row):
            for j in range(n):
                faces.append(tuple(off+j+i for i in (0,1,n+2,n+1)))
        self.mat(material).add(verts,faces)

    def band(self,material,x,y,z,r,w,h,n=28):
        a,c=r-w/2,r+w/2
        k.lathe(self.mat(material),[(a,-h/2),(c,-h/2),(c,h*.28),(c-.003,h/2),
                                     (a,h/2),(a,-h/2)],n,T(x,y,z)@k.Ry(-pi/2))

    def make(self,name):
        vs,fs,mids=[],[],[]
        assert 0<len(self.pieces)<=8
        me=bpy.data.meshes.new(name)
        for i,(key,obj) in enumerate(self.pieces.items()):
            off=len(vs)
            vs.extend(obj.v)
            fs.extend(tuple(off+v for v in face) for face in obj.f)
            mids.extend([i]*len(obj.f))
            me.materials.append(bpy.data.materials.get(key) or bpy.data.materials.new(key))
        me.from_pydata(vs,[],fs)
        me.polygons.foreach_set('material_index',mids)
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=.59)
        me.update()
        return me


def attach(name,mesh,side,s):
    assert len(name.encode('ascii'))<=55 and name not in bpy.data.objects
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=(side*WALL,-s,BED)
    if side<0:
        ob.rotation_euler.z=pi


def quay_wall(side):
    """Replace only the old perforated panels. Recessed bed behind staggered blocks."""
    p=Course()
    rng=Random(2414+side)
    for i,(a,b) in enumerate(spans()):
        # The local origin lies at the midpoint of the original wall run.
        y0,y1=sorted((side*(22.9-b),side*(22.9-a)))
        p.box('Basalt',(.27,(y0+y1)*.5,.70),(.46,y1-y0,2.0),0)
        z=-.30
        for j,top in enumerate((.036,.265,.49,.706,.918,1.145,1.38,1.70)):
            step=.473 if j%2 else .518
            t=y0
            while y1-t>.03:
                width=step*rng.uniform(.91,1.095)
                if t==y0 and j%2: width*=.57
                stop=y1 if y1-t<width+.17 else t+width
                wet=j<2 or (j==2 and rng.random()<.16)
                face=rng.uniform(-.006,.002)
                p.brick('Verdant' if wet else 'Basalt',face,.058,t+.004,stop-.004,
                        z+.004,top-.004,rng.uniform(.005,.011))
                t=stop
            z=top
    return p.make('DrainBond24East' if side>0 else 'DrainBond24West')


def fanlight(p):
    """A radial drain head bridges the junction between the old vault and reveal."""
    p.brick('Basalt',-.252,.083,-.68,.68,1.164,1.236,.009)
    p.brick('Verdant',-.263,-.235,-.669,.669,1.188,1.216,.005)
    p.sector('Iron',-.206,-.065,.006,.664,0,pi,30,.001)
    for j in range(11):
        a=j*pi/11
        face=-.242 if j==5 else -.224-.005*cos(2.55*j)
        p.sector('Basalt' if j not in (2,8) else 'Verdant',face,-.11,
                 .279 if j==5 else .300,.675,a+.008,a+pi/11-.008,3,.007)
    p.sector('Verdant',-.238,-.193,.26,.304,0,pi,28,.005)
    p.sector('Patina',-.233,-.184,.246,.264,0,pi,28,.003)
    for j in range(-4,5):
        y=.054*j
        h=(.254**2-y**2)**.5
        p.box('Iron',(-.217,y,1.216+h/2),(.027,.016,h),.003)
    p.box('Patina',(-.233,0,1.315),(.026,.468,.028),.004)
    for j in (-3,0,3):
        p.stud('Bronze',-.245,.054*j,1.315,.011)
    for side in (-1,1):
        y=.567*side
        p.brick('Basalt',-.203,.074,y-.081,y+.081,1.103,1.183,.009)
        p.brick('Verdant',-.231,.065,y-.086,y+.086,1.139,1.168,.005)
        p.box('Iron',(-.253,y,1.201),(.038,.081,.105),.005)
        p.stud('Bronze',-.272,y,1.198,.018)


def chamber():
    p=Course()
    fanlight(p)
    # Floor extends under the walkway. The new lip is below the old slabs and
    # does not trigger a step-up while passing beneath the vault spring.
    p.box('Basalt',((START+END)/2,0,-.161),(END-START,1.56,.278),0)
    p.brick('Basalt',START,.17,-.61,.61,-.078,FLOOR,.008)
    for y in (-.260,.260):
        p.brick('Basalt',.166,.928,y-.257,y+.257,-.071,FLOOR,.006)
    for t in (-1,1):
        p.brick('Verdant',.166,.926,t*.568-.052,t*.568+.052,-.076,-.021,.007)
        # Side returns bear on the floor. Back face stays flush with module 80's map.
        p.box('Basalt',(.71,t*.72,.592),(.434,.12,1.25),0)
        for j in range(5):
            p.brick('Verdant' if j==0 else 'Basalt',.496,.935,t*.647-.027,t*.647+.027,
                    FLOOR+j*.246,FLOOR+(j+1)*.246-.007,.006)
    p.box('Basalt',(1.022,0,.595),(.116,1.556,1.25),0)
    rng=Random(242)
    for j in range(5):
        cuts=(-.652,-.334,.325,.652) if j%2 else (-.652,-.034,.652)
        for u,v in zip(cuts,cuts[1:]):
            p.brick('Verdant' if j==0 else 'Basalt',BACK,1.0,u+.004,v-.004,
                    FLOOR+j*.246,FLOOR+(j+1)*.246-.007,rng.uniform(.007,.011))
    # The lintel and roof are dressed on the underside. Thicker springers
    # engage both jambs, leaving the old rolled arch surround visible.
    p.box('Basalt',(.52,0,1.518),(1.12,1.56,.364),0)
    for j in range(4):
        a=.092+j*.248
        p.brick('Basalt',a,a+.242,-.749,.749,LID,1.363,.011)
    p.brick('Basalt',FRONT,.087,-.773,.773,LID,1.422,.014)
    p.brick('Verdant',-.103,-.033,-.743,.743,1.232,1.268,.006)
    for side in (-1,1):
        # Rail seats and upper bearing blocks are in the cheeks, not in the entrance.
        c=side*.574
        p.brick('Basalt',-.061,.216,c-.073,c+.073,1.082,1.228,.009)
        p.brick('Verdant',-.047,.202,c-.067,c+.067,1.059,1.115,.006)
        p.box('Iron',(-.074,c,1.156),(.031,.065,.146),.006)
        p.stud('Bronze',-.089,c,1.14,.017)
    return p.make('RefugeBody24')


def drain(index):
    """Small iron weep and damp mineral trail. Kept clear of the map in bay 2."""
    p=Course()
    side=1 if index in (0,3) else -1
    y=side*.401
    z=(.70,.86,.614,.76)[index]
    M=T(.908,y,z)@k.Ry(-pi/2)
    k.lathe(p.mat('Iron'),[(.119,-.018),(.121,.008),(.112,.012)],24,M)
    p.band('Patina',.891,y,z,.117,.027,.021)
    p.band('Bronze',.882,y,z,.101,.011,.009)
    for i in range(-2,3):
        radius=(.099**2-(.036*i)**2)**.5
        p.box('Bronze' if i==0 else 'Patina',(.89,y+.036*i,z),
              (.024,.011,2*radius+.012),.002)
    for j in range(4):
        a=pi/4+j*pi/2
        p.stud('Bronze',.881,y+.116*cos(a),z+.116*sin(a),.009)
    rng=Random(1240+index)
    for j in range(6):
        u=y+rng.uniform(-.068,.068)
        pts=[(.918,u+.009*sin(j+2*t),z-.111-t*(z-.13)/(6+j%3)) for t in range(7)]
        k.sweep(p.mat('Verdant' if j%3 else 'Patina'),pts,(1,0,0),
                [(-.003,-.004),(-.005,.005),(.005,.008),(.007,-.006)])
    # Small drain channel kept against the wall, outside the crouching lane.
    p.brick('Verdant',.786,.925,y-.131,y+.131,-.027,-.006,.003)
    for j in range(5):
        p.box('Iron',(.842,y+.042*(j-2),-.005),(.089,.016,.006),.001)
    for s in (-1,1):
        for j in range(5):
            h=FLOOR+.246*j
            p.brick('Basalt' if j>0 else 'Verdant',.012,.495,s*.614-.014,s*.614+.014,
                    h+.004,h+.241,.004)
        # Weathered dog irons secure a pair of worn lower returns.
        for u,depth in ((.198,.599),(.724,.619)):
            p.box('Iron',(u,depth*s,.242),(.042,.023,.148),.004)
            for height in (.195,.29):
                k.cyl(p.mat('Bronze'),(u,(depth-.007)*s,height),(u,(depth-.018)*s,height),.012,8,.009)
        # Four different amounts of silt, never a repeated decal across the floor.
        for i in range(7+index):
            x=rng.uniform(.19,.773)
            k.lathe(p.mat('Verdant' if i%3 else 'Earth'),
                    [(.012,-.012),(.011,.001),(.006,.005)],7,
                    T(x,s*rng.uniform(.564,.591),-.021)@k.Rz(rng.random()*pi))
    return p.make('RefugeWeep24_%02d'%index)


def grille_header():
    """Companion to the retained ironwork, only on the four barred bays."""
    p=Course()
    # Worn metal on the centre rail and the paired hand-width uprights.
    # Embed the return at the edge, leaving the rear (open) alcove clear.
    p.box('Silver',(.026,0,.581),(.031,1.203,.008),.0017)
    for s in (-1,1):
        for base,top in ((.151,.529),(.591,.969)):
            p.box('Silver',(.015,.24*s,(base+top)*.5),(.006,.013,top-base),.0014)
        p.box('Patina',(.006,.24*s,.56),(.016,.063,.076),.003)
        p.stud('Bronze',-.005,.24*s,.561,.014)
    for row in (1.048,1.183):
        p.box('Iron',(.03,0,row),(.065,1.246,.049),.006)
    p.box('Oak',(.046,0,1.118),(.051,1.23,.125),.008)
    for j in range(8):
        y=-.56+.16*j
        p.box('Iron',(-.001,y,1.105),(.024,.037,.166),.004)
        p.stud('Bronze',-.012,y,1.161,.012)
        p.stud('Bronze',-.012,y,1.051,.012)
    for s in (-1,1):
        p.box('Patina',(.023,.587*s,1.122),(.093,.063,.177),.006)
    p.box('Iron',(-.007,0,1.134),(.038,.173,.09),.006)
    p.stud('Bronze',-.024,0,1.138,.02)
    return p.make('ScreenTie24')


def build():
    body=chamber()
    weeps=[drain(j) for j in range(len(STATIONS))]
    header=grille_header()
    for side in (-1,1):
        hand='E' if side>0 else 'W'
        attach('R14_S_DrainWall'+hand,quay_wall(side),side,22.9)
        for j,s in enumerate(STATIONS):
            tag=hand+str(j+1)
            attach('R14_S_Refuge'+tag,body,side,s)
            attach('R14_S_FineWeep'+tag,weeps[j],side,s)
            if side==(-1 if j%2==0 else 1):
                attach('R14_C_ScreenTie'+tag,header,side,s)
