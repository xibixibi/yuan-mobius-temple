"""The twelve-hour meridian. Fine fittings for the moon well, podium and nave."""
import bpy
from math import sin,cos,pi,tau
from mathutils import Vector
import kit2 as k
import kit
def output(prefix,batches):
    for n,m in batches.items():
        if not m.f:continue
        mat=bpy.data.materials.get(n) or bpy.data.materials.new(n)
        mesh=m.mesh(prefix+n,mat,angle=39)
        kit.put(prefix+n,mesh)
def ann(m,mat,r,w,z,h,M,n=144):
    a,b=r-w/2,r+w/2
    d=min(h*.35,w*.29)
    k.lathe(m[mat],[(a,z),(b,z),(b,z+h-d),(b-d,z+h),(a+d,z+h),(a,z+h-d),(a,z)],n,M)
def star(m,transform,out,inn,points=4,h=.006):
    p=[((out if i%2==0 else inn)*cos(i*pi/points),(out if i%2==0 else inn)*sin(i*pi/points)) for i in range(2*points)]
    k.plate(m,p,0,h,transform)
def grille():
    M=kit.T(0,-8.5,13)
    m={t:k.MB() for t in ('Gilt','Bronze','BrightGold','Midnight','Patina','Iron')}
    ann(m,'Bronze',1.175,.219,.018,.009,M)
    ann(m,'Midnight',1.176,.123,.025,.004,M)
    for r in [1.074,1.109,1.244,1.286,.545,.592]:
        ann(m,'Gilt' if r in [1.109,1.244,.545] else 'Bronze',r,.013,.010 if r<.7 else .023,.008,M)
    # Raised ring under the grille and visible into the central shaft.
    k.lathe(m['Iron'],[(1.055,-.49),(1.09,-.49),(1.09,-.024),(1.05,-.024),(1.05,-.09),(1.037,-.11),(1.042,-.14),(1.055,-.17),(1.055,-.49)],96,M)
    ann(m,'Patina',1.045,.023,-.21,.043,M,96)
    for i in range(12):
        a=tau*i/12
        S=M@kit.Rz(a)
        k.cbox(m['Gilt'],(.82,0,.012),(.468,.021,.010),.002,S)
        for r in [.617,.816,1.036]:
            B=S@kit.T(r,0,.013)
            k.lathe(m['Bronze'],[(.038,-.033),(.038,.002),(.029,.011)],10,B)
            k.lathe(m['BrightGold'],[(.016,.008),(.016,.013),(.012,.016)],6,B)
        # Forged lancet frames follow the clock spokes and leave an actual open aperture.
        L=S@kit.Rz(pi/12)
        for sign in [-1,1]:
            path=[]
            for j in range(18):
                t=j/17
                path.append(L@Vector((.57+.515*t,sign*.128*sin(pi*t)**.77,-.006)))
            k.sweep(m['Bronze'],path,(0,0,1),[(-.023,-.011),(.009,-.011),(.017,-.006),(.017,.006),(.009,.011),(-.023,.011)])
            if i%3==0:
                k.sweep(m['Gilt'],[v+Vector((0,0,.009)) for v in path],(0,0,1),[(.005,-.003),(.011,-.003),(.011,.003),(.005,.003)])
        # Four cardinal suns and eight astral studs, tiny inlaid minute marks.
        G=S@kit.T(1.176,0,.0288)
        star(m['Gilt'],G,.064 if i%3==0 else .052,.022,8 if i%3==0 else 4)
        k.lathe(m['BrightGold'],[(.014,.003),(.014,.009),(.011,.012)],10,G)
        for j in range(1,10):
            angle=j*tau/120
            Q=S@kit.Rz(angle)
            if j==5:
                star(m['Bronze'],Q@kit.T(1.175,0,.029),.036,.014)
                continue
            k.box(m['Gilt'],(1.212,0,.030),(.031 if j%2 else .041,.006,.004),Q)
        for j in range(2):
            F=S@kit.Rz((j+.5)*pi/12)@kit.T(1.267,0,.026)
            k.lathe(m['Bronze'],[(.012,0),(.012,.008),(.007,.012)],8,F)
    # Twin bronze lips follow the old figure-eight; raise one crossing above the other.
    for side in (-1,1):
        path=[]
        for j in range(128):
            t=tau*j/128; f=1+sin(t)**2
            p=Vector((.50*cos(t)/f,.575*sin(t)*cos(t)/f,0))
            d=Vector((.50*(-sin(t)*f-cos(t)*2*sin(t)*cos(t))/f**2,.575*(cos(2*t)*f-2*(sin(t)*cos(t))**2)/f**2,0)).normalized()
            path.append(M@(p+Vector((-d.y,d.x,0))*.018*side+Vector((0,0,.004+.010*(sin(t)+1)*.5))))
        k.sweep(m['Gilt'],path,(0,0,1),[(-.005,-.005),(.002,-.005),(.005,0),(.002,.005),(-.005,.005)],closed=True)
    output('R01_S_Grille',m)
def dais():
    m={t:k.MB() for t in ('Gilt','Bronze','Verdant','Marble','Ivory')}
    M=kit.T(0,-4.15,13)
    for i,(r,bottom,h) in enumerate([(2.850,.002,.142),(2.500,.17,.136)]):
        # The plinth is a many-sided drum: flank stones sit just proud of its core.
        k.lathe(m['Verdant'],[(r-.005,bottom),(r+.009,bottom),(r+.009,bottom+h),(r-.005,bottom+h),(r-.005,bottom)],160,M)
        for b in [bottom+.005,bottom+h-.024]:
            ann(m,'Bronze',r+.006,.028,b,.019,M,160)
            ann(m,'Gilt',r+.019,.008,b+.006,.006,M,160)
        for j in range(56):
            a=tau*j/56
            X=M@kit.Rz(a)
            f=X@kit.T(r+.010,0,bottom+.5*h)@kit.Ry(pi/2)
            star(m['Gilt'],f,.048 if j%2==0 else .034,.014,4)
            k.lathe(m['Bronze'],[(.010,.001),(.011,.006),(.008,.012)],8,f)
        # Pale nosing with an inlaid green line and a cut brass lip.
        t=.150 if i==0 else .31
        ann(m,'Marble',r-.063,.149,t-.010,.015,M,160)
        ann(m,'Verdant',r-.097,.029,t+.004,.003,M,160)
        ann(m,'Bronze',r-.077,.010,t+.004,.004,M,160)
        if i==0:
            for j in range(56):
                t0=tau*j/56; t1=tau*(j+1)/56
                q=[(rr*cos(a),rr*sin(a)) for rr,a in [(2.53,t0+.001),(2.69,t0+.001),(2.69,t1-.001),(2.53,t1-.001)]]
                k.plate(m['Ivory' if j%2 else 'Verdant'],q,.142,.170,M)
    output('R01_S_Dais',m)
def inlay():
    # Short tessellated borders beside the nave runner. Interrupted at crossings to keep movement cues clear.
    m={t:k.MB() for t in ('Gilt','Marble','Verdant','Bronze')}
    for side in (-1,1):
        for y1,y2 in [(79.2,82.8),(84.0,92.72),(94.02,102.18),(104.22,106.87)]:
            x=1.598*side;length=y2-y1;n=round(length/.39)
            k.box(m['Verdant'],(x,-.5*(y1+y2),8.002),(.193,length,.014))
            for dx in (-.090,.090):
                k.box(m['Bronze'],(x+dx,-.5*(y1+y2),8.01),(.012,length,.006))
            for j in range(n):
                y=-y1-(j+.5)*length/n
                M=kit.T(x,y,8.008)
                k.plate(m['Marble'],[(.078,0),(0,.147),(-.078,0),(0,-.147)],0,.003,M)
                star(m['Verdant'],M@kit.T(0,0,.002),.046,.020,h=.003)
                if j%2==0:star(m['Gilt'],M@kit.T(0,0,.004),.034,.009,h=.003)
    output('R06_S_FineNaveBand',m)
def well():
    # The 14 m bore belongs to the lower room. Recessed collars pick up
    # light in raking view and leave an unobstructed 1.95 m clear diameter.
    m={t:k.MB() for t in ('Basalt','Iron','Bronze','Patina','Verdant')}
    M=kit.T(0,-8.5,0)
    for j,z in enumerate([12.40,12.13,11.62,10.46,8.08,5.10,2.22,-.38,-1.56]):
        r=1.049 if j in [0,8] else 1.081
        k.lathe(m['Basalt' if j in (0,8) else 'Verdant'],[(1.129,z-.095),(r+.014,z-.068),(r,z-.016),(r,z+.043),(r+.014,z+.070),(1.129,z+.099),(1.129,z-.095)],64,M)
        ann(m,'Iron' if j%2 else 'Bronze',r,.030,z+.006,.038,M,64)
        if j not in (0,2,7,8): continue
        for i in range(12):
            a=tau*(i+.5*(j%2))/12
            X=M@kit.Rz(a)
            k.cbox(m['Iron'],(r-.015,0,z+.025),(.024,.088,.122),.006,X)
            k.ball(m['Patina' if (i+j)%3==1 else 'Bronze'],(r-.028,0,z+.025),.022,8,4,M=X)
    output('R14_S_OculusDrum',m)
def candelabra():
    # The primary ring, five suspension points, drops, wax and fire remain in
    # the reviewed assembly. These are clipped brass fillets and enamel panels
    # matching all 8 cups of each template, reused in both aisles.
    for label,R,rows in [('High',.78,range(6)),('Low',.62,(0,2,4))]:
        m={t:k.MB() for t in ('Gilt','Bronze','Patina','Verdant')}
        I=kit.T(0,0,0)
        ann(m,'Gilt',R+.036,.024,.003,.017,I,64)
        ann(m,'Gilt',R+.036,.024,.152,.017,I,64)
        k.lathe(m['Verdant'],[(R+.012,.035),(R+.018,.036),(R+.018,.132),(R+.012,.133),(R+.012,.035)],64,I)
        for i in range(16):
            a=tau*(i+.5)/16
            F=kit.Rz(a)@kit.T(R+.020,0,.084)@kit.Ry(pi/2)
            star(m['Gilt'],F,.064,.021,4,.01)
            k.ball(m['Patina' if i%2 else 'Bronze'],(0,0,.014),.021,8,4,M=F)
        for i in range(8):
            x=kit.Rz(tau*i/8)@kit.T(R+.01,0,0)
            k.lathe(m['Bronze'],[(.041,.20),(.064,.218),(.077,.236),(.078,.245),(.067,.246),(.055,.231),(.041,.208),(.041,.20)],12,x)
            k.lathe(m['Gilt'],[(.015,-.127),(.035,-.11),(.035,-.10),(.020,-.084),(.015,-.127)],8,x)
        meshes=[]
        for n,b in m.items():
            if not b.f:continue
            mat=bpy.data.materials.get(n) or bpy.data.materials.new(n)
            meshes.append((n,b.mesh('Lantern'+label+n,mat,angle=38)))
        for i in rows:
            z=13.30+.25*(i%2) if label=='High' else 12.40
            for hand in [-1,1]:
                pt=(hand*(4.55 if label=='High' else 8.9),-82.25-i*6.5,z)
                for n,mesh in meshes:
                    o=bpy.data.objects.new('R06_S_FineLamp'+label+n+str(i)+('W' if hand<0 else 'E'),mesh)
                    bpy.context.scene.collection.objects.link(o)
                    o.location=pt
def build():
    grille()
    dais()
    inlay()
    well()
    candelabra()
