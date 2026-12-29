"""The keeper's stitches. Work in metres, using solid cloth and codices on the pew backs."""
from math import sin, cos, pi, tau, tan, radians, sqrt, exp
from mathutils import Vector
from collections import defaultdict
from kit import T,Rx,Ry,Rz,put
import kit2 as k
import kit
import bpy
def store(prefix,m):
    for word,b in m.items():
        if not b.f:continue
        name=prefix+word
        mat=bpy.data.materials.get(word) or bpy.data.materials.new(word)
        mesh=b.mesh(name,mat,angle=41)
        import bmesh
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.dissolve_degenerate(bm,dist=.000008,edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        mesh.update();mesh.calc_loop_triangles()
        assert min(t.area for t in mesh.loop_triangles)>1e-11,name
        put(name,mesh)

def cord(b,path,r,axis,loop=False,n=6):
    pts=list(map(Vector,path))
    radii=r if isinstance(r,(tuple,list)) else [r]*len(pts)
    rows=[]
    for i,q in enumerate(pts):
        e=pts[(i+1)%len(pts)] if loop or i+1<len(pts) else q
        a=pts[i-1] if loop or i>0 else q
        t=(e-a).normalized()
        x=Vector(axis).cross(t)
        if x.length<.001:x=Vector((1,0,0)).cross(t)
        x.normalize(); y=t.cross(x)
        rows.append([q+radii[i]*(cos(j*tau/n)*x+sin(j*tau/n)*y) for j in range(n)])
    faces=[]
    for i in range(1,len(pts)+int(loop)):
        for j in range(n):
            a=(i-1)*n+j; g=(i-1)*n+(j+1)%n
            faces.append((a,g,(g+n)%(len(pts)*n),(a+n)%(len(pts)*n)))
    if not loop:faces.extend([tuple(reversed(range(n))),tuple(range((len(pts)-1)*n,len(pts)*n))])
    b.add([v for row in rows for v in row],faces)

def hours(m,side):
    # Centreline flanked by the eastern and western window reveals. Local
    # x is tangent, y points into the chamber, z points upwards.
    a=radians(29.95 if side>0 else 150.05)
    M=T(7.484*cos(a),-8.5+7.484*sin(a),17.72)@Rz(a+pi/2)
    H=2.29 if side>0 else 2.15
    rod=m['Bronze']
    for end in [-1,1]:
        x=end*.39
        k.cbox(rod,(x,0,.03),(.095,.069,.287),.012,M)
        k.cbox(rod,(x,.089,.0),(.053,.162,.062),.009,M)
        for z in (-.064,.118):k.ball(m['Gilt'],(x,.037,z),.011,8,5,M=M)
        k.lathe(rod,[(.026,0),(.029,.004),(.052,.028),(.045,.056),(.022,.079),(.015,.103),(.0021,.112)],14,M@T(x,.165,0)@Ry(end*pi/2))
        k.lathe(m['Gilt'],[(.034,.018),(.053,.019),(.053,.029),(.034,.03),(.034,.018)],14,M@T(x,.165,0)@Ry(end*pi/2))
    k.lathe(rod,[(.026,-.41),(.026,.41)],16,M@T(0,.165,0)@Ry(pi/2))
    def cloth(x,t,extra=0):
        u=x/.342
        v=t/H
        fold=.023*sin(10.3*u+side*.38+2.13*v)+.011*cos(17*u+3.7*v)*(.36+v)
        bow=.034*(1-u*u)*sin(pi*v)
        sag=.097*u*u*v+.024*sin(pi*v)*sin(u*2+side)+.014*sin(8*u+.2)*v*v
        return M@Vector((x*(.974+.043*v)+.025*side*v*v,.192+extra+bow+fold*sin(min(1,t/.365)*pi/2)+.004*cos(t*12+u),-t+sag))
    # Back and face share their hem. The fold is real and catches light on
    # its stitched side. The lower right corner has been turned up by hand.
    nx=44; ny=51; L=(nx+1)*(ny+1)
    pts=[];faces=[]
    def idx(i,j):return i*(ny+1)+j
    for depth in (.0,-.009):
        for i in range(nx+1):
            for j in range(ny+1):pts.append(cloth((2*i/nx-1)*.342,H*j/ny,depth))
    for i in range(nx):
        for j in range(ny):
            s=[idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1)]
            faces.extend((s,[x+L for x in reversed(s)]))
    rim=[idx(i,0) for i in range(nx)]+[idx(nx,j) for j in range(ny)]+[idx(i,ny) for i in range(nx,0,-1)]+[idx(0,j) for j in range(ny,0,-1)]
    for i,b in enumerate(rim):
        a=rim[i-1];faces.append([a,b,b+L,a+L])
    m['Indigo'].add(pts,faces)
    for y in (-.315,-.282,.282,.315):
        cord(m['Gilt' if abs(y)>.3 else 'Cord'],[cloth(y,H*i/52,.004) for i in range(53)],.006 if abs(y)>.3 else .004,M.to_3x3()@Vector((0,1,0)))
    for u in [-.28,-.112,.105,.277]:
        # An integral suspension loop returns behind the top seam.
        k.lathe(m['Indigo'],[(.025,-.04),(.034,-.04),(.034,.04),(.025,.04),(.025,-.04)],16,M@T(u,.165,0)@Ry(pi/2))
    front=M.to_3x3()@Vector((0,1,0))
    def stitch(col,fn,r=.005,n=45,loop=True):
        cord(m[col],[cloth(*fn(j*tau/n),.004) for j in range(n if loop else n+1)],r,front,loop,5)
    mid=H*.42
    for r in [.213,.235]:stitch('Gilt',lambda t:(r*cos(t),mid+r*sin(t)),.006,80)
    if side>0:
        # Radiating sunbursts stitched on the warps.
        for n in (8,4):
            def sun(t):
                r=.135+.046*cos(n*t) if n==8 else .072+.041*cos(n*t)
                return r*cos(t),mid+r*sin(t)
            stitch('Gilt',sun,.007,88)
    else:
        for r in [.136,.151]:stitch('Cord',lambda t:(r*cos(t),mid+r*sin(t)),.005,58)
        stitch('Gilt',lambda t:(.153*cos(t),mid+.071*sin(2*t)),.0082,77)
    for n,t in enumerate((.24,.489,H*.61,H*.74,H*.83)):
        for sign in [-1,1]:
            cx=sign*(.133 if n%2 else .064)
            def star(a):
                radius=.034+.015*cos(4*a)
                return cx+radius*cos(a),t+1.54*radius*sin(a)
            stitch('Gilt' if n%2 else 'Cord',star,.0053,28)
    # Border is sewn onto the same sagging field as the motif.
    for off in (.08,.109,.168):
        stitch('Gilt' if off>.1 else 'Cord',lambda t:((t/pi-1)*.316,H-off),.006,46,False)
    for i in range(23):
        x=.319*(i-11)/11
        p=cloth(x,H,-.003);end=.057+.024*cos(i*12.3+.3)+.012*sin(i*4.62)
        cord(m['Cord'],[p+Vector((.004*sin(i*j),.003*sin(j*i*.3),-.25*j*end+.002)) for j in range(5)],[.005,.006,.004,.006,.003],front,n=5)


def manuals(m):
    # Book ledges set into the proud backs, with pinned cheek pieces.
    # Top rail projects to 0.389; the lip of each rack ends at 0.386.
    lean=tan(radians(11))
    anchors=[(-1,1,-1,.12),(1,2,-1,.33),(1,4,1,.2),(-1,5,1,.0),(1,6,-1,.57),(-1,6,1,.1),(-1,8,-1,.28),(1,10,-1,.6),(-1,10,1,.48)]
    row=[85.55,88,89.53,91.06,92.59,95.15,96.73,98.31,99.89,101.47]
    for index,(side,number,pos,wear) in enumerate(anchors):
        # Upper ledge is below elbow and wholly within the rear rail / kneeler.
        X=side*2.93+pos*.26375
        z=.665
        M=T(X,-row[number-1]+.205+(z-.43)*lean+.041,8+z)@Rx(-radians(11))
        k.cbox(m['Walnut'],(0,.034,.0),(.38,.082,.024),.004,M)
        k.cbox(m['Oak'],(0,.067,.044),(.365,.014,.064),.004,M)
        for s in [-1,1]:
            k.cbox(m['Walnut'],(s*.177,.03,.036),(.022,.077,.115),.005,M)
            k.cbox(m['Bronze'],(s*.135,-.004,.03),(.023,.012,.128),.002,M)
            for dz in (-.02,.079):k.ball(m['Brass'],(s*.135,.004,dz),.006,7,4,M=M)
            k.ball(m['Brass'],(s*.154,.074,.048),.006,7,4,M=M)
        k.cbox(m['Brass'],(0,.074,.065),(.335,.002,.004),.0007,M)
        for j in range(1+int(index in (1,3,7))):
            hand=(-1 if j else 1)
            x=(hand*.075 if index in (1,3,7) else .051*cos(2.23*index))
            w=.063 if j or index in (3,7) else .072
            h=.183+wear*.028+.019*sin(1.34*index+3*j)
            Q=M@T(x,.034,.012)
            tone=['Leather','Wine','Indigo','Leather','Wine'][(index+2*j)%5]
            k.cbox(m['Parchment'],(.002,.0,h/2),(2*w-.011,.032,h-.015),.003,Q)
            for e in [-1,1]:k.cbox(m[tone],(0,.019*e,h/2),(2*w,.007,h),.002,Q)
            k.cbox(m[tone],(-w+.002,0,h/2),(.014,.044,h),.005,Q)
            for y in [.016,h-.017]:
                k.cbox(m['Bronze'],(-w+.003,.0,y),(.018,.047,.007),.002,Q)
            for s in [-1,1]:
                k.cbox(m['Brass'],(s*(w-.012),.0225,h/2),(.002,.0016,h-.024),.0004,Q)
                k.cbox(m['Brass'],(0,.0225,.5*h+s*(h*.5-.012)),(2*w-.022,.0016,.002),.0004,Q)
            k.cbox(m['Bronze'],(w-.008,.023,.5*h),(.029,.0045,.016),.0015,Q)
            if index%3==0:
                k.cbox(m['Scarlet'],(.014,.0,h-.004),(.017,.013,.005),.001,Q)
                k.cbox(m['Scarlet'],(.014,.012,h),(.017,.027,.002),.0008,Q)
                k.cbox(m['Scarlet'],(.014,.025,h-.03),(.017,.002,.062),.0008,Q)
            else:
                p=[Q@Vector((.031*cos(t),.024,.549*h+.022*sin(2*t))) for t in [tau*j/28 for j in range(28)]]
                cord(m['Brass'],p,.0024,Q.to_3x3()@Vector((0,1,0)),True,5)

def build():
    reg=defaultdict(k.MB)
    for s in [-1,1]:hours(reg,s)
    store('R01_S_StitchedHours',reg)
    books=defaultdict(k.MB)
    manuals(books)
    store('R06_C_FinePrayerBooks',books)
