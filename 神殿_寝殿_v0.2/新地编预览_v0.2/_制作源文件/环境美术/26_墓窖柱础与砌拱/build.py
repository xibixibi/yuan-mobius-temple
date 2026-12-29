"""The inner and outer courses in the ossuary. Structural shell mounts only."""
import bpy, bmesh, kit, kit2 as k
from math import sin,cos,tau,pi,radians
from mathutils import Vector
from collections import defaultdict
from kit import T,Rz,Rx,Ry

def flush(prefix,group):
    for mat,b in group.items():
        label=prefix+mat
        mesh=b.mesh(label,bpy.data.materials.get(mat) or bpy.data.materials.new(mat),angle=35)
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.dissolve_degenerate(bm,dist=.000002,edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
        assert min(t.area for t in mesh.loop_triangles)>1e-11,label
        kit.put(label,mesh)

def belt(b,M,r,z,width,depth,n=24):
    k.lathe(b,[(r-.008,z-width/2),(r+depth*.61,z-width/2),(r+depth,z-width*.28),
         (r+depth,z+width*.28),(r+depth*.61,z+width*.5),(r-.008,z+width*.5),
         (r-.008,z-width/2)],n,M)

def colonnade(radius,n):
    m=defaultdict(k.MB)
    for i in range(n):
        angle=(i+.5)*tau/n+pi*.5
        M=T(0,-60.5,-5.50)@Rz(angle)@T(radius,0,0)
        # Wear at the foot. A split, fluted drum slips over the original
        # limestone. Its eight ribs pick up the arrises of the plinth.
        profile=[(.215,.327),(.249,.327),(.264,.351),(.265,.379),(.245,.405),
                 (.242,.544),(.242,.553),(.22,.569),(.215,.327)]
        k.lathe(m['Verdant' if n==8 else 'Basalt'],profile,24,M)
        belt(m['Bronze'],M,.245,.548,.025,.011)
        belt(m['Basalt'],M,.234,1.505,.101,.019)
        belt(m['Bronze'],M,.239,1.557,.026,.014)
        belt(m['Verdant'],M,.31,1.641,.034,.009,32)
        # The old capital is a faceted shell. A closed bell follows its
        # underside to support the overhanging abacus, then dies into the band.
        bell=[(.263,1.636),(.309,1.636),(.314,1.656),(.303,1.671),
              (.300,1.691),(.306,1.712),(.323,1.729),(.348,1.742),
              (.356,1.754),(.358,1.772),(.349,1.783),(.341,1.791),
              (.340,1.807),(.351,1.818),(.355,1.834),(.263,1.834),(.263,1.636)]
        k.lathe(m['Ashlar'],bell,32,M)
        belt(m['Bronze'],M,.347,1.781,.016,.010,32)
        # Each engaged marble fillet has a tapered foot and a carved stop.
        for j in range(8):
            f=M@Rz(tau*j/8)
            low=f@Vector((.235,0,.534))
            high=f@Vector((.224,0,1.47))
            k.cyl(m['Ashlar'],low,high,.024,6,.017)
            if j%2==0:
                k.ball(m['Bronze'],(.253,0,1.50),.019,6,4,(.68,1.24,1.7),f)
        # Spring cracks have been pinned with metal bars, staggered every
        # other bay so that the long sight line does not repeat a single tile.
        for s in [-1,1]:
            f=M@Rz(0 if s==1 else pi)@T(.284,0,1.870)
            k.cbox(m['Bronze'],(.079,0,.0),(.021,.194,.084),.006,f)
            k.ball(m['Gilt'],(.091,0,0),.029,8,5,(.55,1,1),f)
    flush('R15_S_'+('Inner' if n==8 else 'Outer')+'Drums',m)

def voussoirs(radius,inner,span,rise,spring,n):
    m=defaultdict(k.MB)
    chain=k.arch2d(span,rise,10)
    for i in range(n):
        a=pi/2+tau*i/n
        for side in (-1,1):
            home=radius if side>0 else inner
            # The original bays are laid out by arc length on the inside.
            def pt(x,z,thickness):
                phi=a+x/inner
                return ((home+side*thickness)*cos(phi),-60.5+(home+side*thickness)*sin(phi),spring+z)
            for j,(l,r) in enumerate(zip(chain,chain[1:])):
                ll=(l[0]*.975+r[0]*.025,l[1]*.975+r[1]*.025)
                rr=(l[0]*.025+r[0]*.975,l[1]*.025+r[1]*.975)
                wide=.152 if abs((j+.5)-len(chain)/2+.5)<1.01 else .105
                def course(low,high,t0,t1,mat):
                    points=[]
                    for th in (t0,t1):
                        for (x,z),h in ((ll,low),(rr,low),(rr,high),(ll,high)):
                            points.append(pt(x*(1+2*h/span),z*(1+h/rise),th))
                    m[mat].add(points,[(0,1,2,3),(7,6,5,4),(0,4,5,1),
                                       (1,5,6,2),(2,6,7,3),(3,7,4,0)])
                course(-.012,wide,-.037,.048,'Ashlar' if (i+j*7)%11 else 'Basalt')
                course(.016,.038,.041,.058,'Verdant')
        # A keyed join above each true opening. Gunmetal core, aged bright lip.
        for side in (-1,1):
            M=T(0,-60.5,spring+rise+.078)@Rz(a)@T(radius if side>0 else inner,0,0)
            f=M@Rz(pi if side<0 else 0)
            k.cbox(m['Basalt'],(.064,0,0),(.058,.155,.162),.01,f@Rx(pi/4))
            k.lathe(m['Bronze'],[(.03,.068),(.069,.082),(.073,.095),(.064,.105),
                    (.028,.106),(.03,.068)],12,f@Ry(pi/2))
            k.ball(m['Gilt'],(.106,0,0),.032,8,5,(.50,1,1),f)
    flush('R15_S_'+('Shaft' if n==8 else 'Ambulatory')+'Wedges',m)

def shaft_lining():
    # The descending stair meets the inner arcade between -2.55 and -0.62.
    # Complete the blind side of the wall behind the existing stair treads.
    m=defaultdict(k.MB)
    M=T(0,-60.5,0)
    k.lathe(m['Basalt'],[(2.466,-2.64),(2.763,-2.64),(2.763,-.56),(2.466,-.56),(2.466,-2.64)],128,M)
    for j in range(7):
        z0=-2.604+.295*j
        for i in range(24):
            a=(i+.5*(j%2))*tau/24
            r=2.432+.006*cos(i*3.13+j*2.74)
            k.lathe(m['Ashlar' if (i+5*j)%13 else 'Basalt'],
                    [(r+.014,z0+.004),(2.52,z0+.004),(2.52,z0+.291),
                     (r+.014,z0+.291),(r,z0+.279),(r,z0+.014),(r+.014,z0+.004)],
                    5,M,a+.0017,a+tau/24-.0017)
    for z in (-2.545,-.626):
        k.lathe(m['Ashlar'],[(2.473,z-.067),(2.481,z+.065),(2.395,z+.064),
            (2.387,z+.041),(2.382,z-.025),(2.418,z-.052),(2.473,z-.067)],128,M)
        k.lathe(m['Bronze'],[(2.383,z-.011),(2.388,z+.01),(2.378,z+.01),
            (2.374,z-.002),(2.383,z-.011)],128,M)
    # Trim visible on the crypt side of the arcade, no protrusion on the stair.
    k.lathe(m['Ashlar'],[(2.711,-2.585),(2.911,-2.69),(2.921,-2.64),(2.94,-2.61),
            (2.898,-2.553),(2.87,-2.508),(2.75,-2.48),(2.711,-2.585)],128,M)
    k.lathe(m['Bronze'],[(2.936,-2.615),(2.941,-2.614),(2.943,-2.598),
            (2.913,-2.591),(2.936,-2.615)],128,M)
    flush('R15_S_StairLining',m)

def build():
    shaft_lining()
    colonnade(2.64,8)
    colonnade(6.60,16)
    voussoirs(2.85,2.42,1.45,.62,-3.45,8)
    voussoirs(6.86,6.34,tau*6.60/16-.62,.72,-3.50,16)
