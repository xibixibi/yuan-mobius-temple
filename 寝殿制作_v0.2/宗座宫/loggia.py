"""R01 custom lavabo and the convex mirror's textile surround.

Build with python -B loggia.py before layout.py. Work in the flat development
of each wall bay: x = arc length on a 7.2 m radius, y = height above the
chamber datum, z = radius. Negative Z faces the viewer. Bend only at export.
"""
from math import pi, tau, ceil, sin, cos, radians, hypot
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
from models import out, norm, write_mesh
from carving import face, quad, box, pieces, pin, cord, leaf

R = 7.2
jade, red, white = 'ArtBayVerde', 'ArtBayRosso', 'ArtBayAlabaster'

def place_items(place):
    for name,yaw in [('ArtBayLavabo',-45.7), ('ArtBaySpecchio',-90.)]:
        a=radians(yaw)
        place(name,(R*sin(a),0,R*cos(a)),yaw)

    # Polar position at the top of each charred thread, inside the drip cup.
    for sign in (-1,1):
        phi=(.867*sign+.003)/R
        place('Wick',(-6.691*cos(phi),1.803,6.691*sin(phi)),-90.,no=True,
              tag='GlassWick'+str(sign))

def marble():
    # Continuously wrapping fine-grained matrices with thin mineral intrusions.
    # The three cuts differ in stone, direction, vein density and temperature.
    n=1024
    y,x=np.indices((n,n),dtype=np.float32)/n
    for i,(key,base,vein,freq) in enumerate([
        (jade,[53,86,75],[170,180,142],4),
        (red,[119,56,47],[211,167,126],5),
        (white,[224,211,187],[144,121,106],3)]):
        rng=np.random.default_rng(3870+i)
        def grain(k):
            matrix=rng.standard_normal((k,k),dtype='f')
            return map_coordinates(matrix,[y*k,x*k],order=3,mode='grid-wrap')
        broad=grain(4)
        med=grain(14)
        fine=grain(95)
        dust=grain(310)
        slip=.5*broad+.22*med+.09*grain(37)+.022*fine+.006*dust
        strata=(x*freq + y*(i*2-2) + slip)
        strand=np.abs(np.sin(strata*pi))
        veins=(.49*np.exp(-strand*30)+.17*np.exp(-strand*5))*(.82+.21*med)
        veins+=.19*np.exp(-np.abs(slip+.087*grain(23))*46)
        veins+=.27*np.exp(-np.abs(np.sin((1.8*slip+x*2+y*5)*pi))*32)
        if i==1:
            veins+=.37*np.clip((grain(154)-1.61)*2,0,1)
        if i==2:veins*=.61
        tone=(8*broad+6*med+5*fine+3*dust+rng.standard_normal((n,n),dtype='f')*3)
        color=np.array(base)+veins[:,:,None]*(np.subtract(vein,base))+tone[:,:,None]*(.5 if i==2 else 1.)
        Image.fromarray(np.uint8(np.clip(color,0,255))).save(out/(key+'.png'))

def export(key):
    bent=[]
    for name,v,n,uv,tris in pieces:
        x,y,r=np.array(v).T
        nx,ny,nz=np.array(n).T
        c=np.cos(x/R);s=np.sin(x/R)
        verts=np.column_stack([r*s,y,r*c-R])
        normals=norm(np.column_stack([c*nx*R/r+s*nz,ny,c*nz-s*nx*R/r]))
        bent.append((name,verts,normals,uv,tris))
    write_mesh(key,bent)
    pieces.clear()

def course(m,x,y,w,h,z,back):
    # Continuous curved courses, including both returns and reveals.
    left=x-w*.5;right=x+w*.5
    bottom=y-h*.5;top=y+h*.5
    assert w>0 and h>0 and z<back
    xx=np.linspace(left,right,1+ceil(w/.092))
    for a,b in zip(xx,xx[1:]):
        for t,sign in [(z,-1),(back,1)]:
            quad(m,[(a,bottom,t),(a,top,t),(b,top,t),(b,bottom,t)],(0,0,sign))
        for v,sign in [(bottom,-1),(top,1)]:
            quad(m,[(a,v,z),(b,v,z),(b,v,back),(a,v,back)],(0,sign,0))
    for t,sign in [(left,-1),(right,1)]:
        quad(m,[(t,bottom,z),(t,top,z),(t,top,back),(t,bottom,back)],(sign,0,0))

def border(m,x,y,w,h,z,b,d):
    for sign in [-1,1]:
        course(m,x+sign*(w-b)/2,y,b,h,z,z+d)
        course(m,x,y+sign*(h-b)/2,w-2*b,b,z,z+d)

def rim(m,x,y,z,r0,r1,z1=None,start=0,end=tau,steps=48):
    # The same section can continue around a lunette, a bronze collar or a boss.
    if z1 is None:z1=z
    for j in range(steps):
        a=start+(end-start)*j/steps;b=start+(end-start)*(j+1)/steps
        def p(t,r,d):return np.array([x+r*cos(t),y+r*sin(t),d])
        q=[p(a,r0,z),p(b,r0,z),p(b,r1,z1),p(a,r1,z1)]
        def n(t):return norm(np.array([(z1-z)*cos(t),(z1-z)*sin(t),r0-r1]))
        quad(m,q,[n(a),n(b),n(b),n(a)])

def profile(x,y,rows,arc=pi,n=64):
    for (r,z,_),(rr,zz,m) in zip(rows,rows[1:]):
        rim(m,x,y,z,r,rr,zz,0,arc,n)

def ornament(x,y,z,r,m,shadow,k=6):
    def plane(a):
        def fn(u,v,h):return [x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,z-h]
        return fn
    for j in range(k):
        leaf(plane(j*tau/k),.06*r,0,.9*r,0,.214*r,m,shadow,.05*r,2)
    pin(shadow,(x,y,z+.003),(x,y,z-.09*r),r*.19,16,r*.13)
    pin(m,(x,y,z-.085*r),(x,y,z-.18*r),.132*r,16,.06*r)

def shell():
    # A concave shell sliced in eleven lobes. Petals meet the spring line
    # in a narrow stone cord. The curve is deeper at the centre than the lip.
    Y=2.104
    course('stone',0,1.605,1.892,1.208,7.144,7.54)
    n=11
    def petal(t,u):
        r=.031+(.765-.021*cos(t*2*pi))*u
        th=pi*t/n
        d=7.074-.166*u*u-.055*sin(pi*t)**2*u-.019*sin(u*pi)
        return np.array([r*cos(th),Y+r*sin(th),d])
    def normal(t,u):
        return norm(np.cross(petal(t+.001,u)-petal(t-.001,u),petal(t,u+.001)-petal(t,u-.001)))
    ts=np.linspace(0,n,n*10+1)
    for a,b in zip(ts,ts[1:]):
        for i in range(11):
            lo=i/11;hi=(i+1)/11
            params=[(a,lo),(a,hi),(b,hi),(b,lo)]
            quad(white,[petal(*v) for v in params],[normal(*v) for v in params])
        u,v=petal(a,1),petal(b,1)
        quad('cream',[u,v,[*v[:2],7.126],[*u[:2],7.126]],(cos((a+b)*.5*pi/n),sin((a+b)*.5*pi/n),0))
    # Dark green spandrel shows in the scallops. The outer stone rolls and
    # fine russet fillet meet the heads of the two pilasters, not the ceiling.
    profile(0,Y,[(.016,7.11,None),(.818,7.11,jade),(.818,6.911,white),
        (.836,6.887,'cream'),(.852,6.887,white),(.87,6.903,white),(.877,6.916,red),
        (.906,6.914,red),(.925,6.893,'limestone'),(.94,6.881,'cream'),
        (.969,6.881,white),(.986,6.916,'limestone'),(.986,7.539,'stone')],pi,80)
    for j in range(1,24):
        a=j*pi/24
        pin(white,(.891*cos(a),Y+.891*sin(a),6.918),
            (.891*cos(a),Y+.891*sin(a),6.903),.011,8,.005)
    course('cream',0,Y,2.058,.055,6.84,7.155)
    course('limestone',0,Y-.042,2.008,.032,6.876,7.155)
    course('stone',0,Y-.084,1.966,.054,6.92,7.15)
    course(red,0,Y-.084,1.984,.024,6.911,6.924)
    course('cream',0,Y-.12,1.978,.018,6.9,7.167)
    pin('limestone',(0,Y+.03,7.099),(0,Y+.03,6.837),.115,40,.095)
    ornament(0,Y+.03,6.838,.091,'cream',white,8)

def flute(x,y,w,h,z,mat,edge):
    # Three sunk reeds in a single member. The flute ends curve up into
    # the surrounding arris and the outer lip returns to the backing.
    t=np.linspace(-1,1,55)
    v=np.array([-1.,-.976,-.953,-.941,.941,.953,.976,1.])[:,None]
    a=abs(t)
    recess=.0078*np.sin(1.5*pi*(t+1))**2
    sink=recess*np.array([0,.32,.87,1,1,.87,.32,0])[:,None]
    for i in range(len(v)-1):
        p=np.stack(np.broadcast_arrays(x+t*w*.47,y+h*.5*v[i:i+2],z+sink[i:i+2]),-1)
        for j in range(len(t)-1):
            q=p[:,j:j+2].reshape(-1,3)[[0,2,3,1]]
            n=norm(np.cross(q[1]-q[0],q[3]-q[0]))
            u=np.stack([16+q[:,1]*.65,q[:,0]*1.17],1)
            quad(mat,q,n,u)
    for s in [-1,1]:
        for (a,r),(b,t) in zip([(.47,z),(.5,z+.003)],[(.5,z+.003),(.5,z+.053)]):
            quad(edge,[(x+s*d*w,y+j*h/2,v) for d,v,j in [(a,r,-1),(a,r,1),(b,t,1),(b,t,-1)]],norm(np.array([s*(t-r),0,-(b-a)*w])))
    for d in [-1,1]:
        quad(mat,[(x+b*w*.47,y+d*h*.5,z+v) for b,v in [(-1,0),(1,0),(1,.053),(-1,.053)]],(0,d,0))

def inset(x):
    # One limestone slab. All coloured beds share the same depth, including
    # the frame and the six-leaf porphyry insert. No facing-disc stack.
    a=np.linspace(0,tau,97);c,s=np.cos(a),np.sin(a)
    y=1.498
    def ring(w,d,h=None):
        if h is not None:
            r=np.minimum(w/(abs(c)+1e-10),h/(abs(s)+1e-10))
        else:r=w
        return np.stack(np.broadcast_arrays(x+c*r,y+s*r,d),1)
    last=ring(.342,7.144,.372)
    def go(m,r,d,h=None):
        nonlocal last
        q=ring(r,d,h)
        for i in range(len(a)-1):
            f=np.array([last[i],q[i],q[i+1],last[i+1]])
            quad(m,f,norm(np.cross(f[1]-f[0],f[3]-f[0])))
        last=q
    go('limestone',.342,7.087,.372);go('limestone',.335,7.078,.365)
    go(white,.319,7.078,.349);go('limestone',.314,7.083,.344)
    go(jade,.296,7.083,.326);go(white,.281,7.083,.311)
    go(red,.275,7.083,.305);go(white,.211,7.083)
    go(jade,.201,7.084);go('cream',.19,7.079)
    go('cream',.184,7.078);go(jade,.178,7.083)
    lobes=np.sin(3*a)**2
    go(jade,.068+.091*lobes,7.083)
    go('cream',.061+.091*lobes,7.082)
    go(white,.054+.085*lobes,7.076-.005*lobes)
    go(white,.043,7.077)
    go('cream',.038,7.08)
    go(red,.031,7.077);go(red,.024,7.075)
    face(red,last[:-1],(0,0,-1),last[:-1,:2])

def wash():
    # F05's stone lip tops out at 0.988 m, across ±1.83 m of arc.
    # Masonry foundation of the dossal. Each return reaches past the
    # curved carcase (R=6.963) to the shell, under both stone wings.
    for lower,upper,w,depth,stone in [
        (.024,.116,3.594,6.94,white),(.116,.146,3.578,6.946,white),
        (.146,.16,3.553,6.946,'cream'),(.16,.183,3.532,6.945,white),
        (.183,.828,3.498,6.942,'limestone'),(.828,.85,3.512,6.941,white),
        (.85,.876,3.537,6.941,'cream'),(.876,.926,3.557,6.94,white),
        (.926,.98799,3.571,6.949,white)]:
        course(stone,0,.5*(lower+upper),w,upper-lower,depth,7.54)
    course('limestone',0,1.588,1.871,1.048,7.167,7.532)
    course(white,0,1.02,3.57,.064,6.799,7.54)
    course('cream',0,1.064,3.51,.024,6.836,7.48)
    course(red,0,1.097,3.46,.042,6.87,7.43)
    course(white,0,1.135,3.48,.034,6.854,7.48)
    course(jade,0,1.57,1.691,.923,7.067,7.175)
    border(white,0,1.558,1.572,.788,7.045,.019,.029)
    border(red,0,1.558,1.512,.731,7.052,.015,.017)
    # Separate the two alcove wings with fluted, red-stone pilasters.
    for sign in [-1,1]:
        x=sign*.898
        course(white,x,1.555,.188,.866,6.948,7.226)
        flute(x,1.562,.146,.671,6.917,red,white)
        for y,w,h,d,m in [(1.181,.251,.075,6.867,white),(1.228,.224,.023,6.854,'cream'),
                           (1.888,.224,.036,6.868,white),(1.932,.243,.057,6.878,'limestone'),
                           (1.968,.263,.023,6.863,'cream')]:
            course(m,x,y,w,h,d,7.185)
        wing=1.336*sign
        course('limestone',wing,1.509,.753,.829,7.128,7.54)
        inset(wing)
        course('limestone',wing,1.882,.769,.066,6.977,7.53)
        course(jade,wing,1.927,.775,.028,6.966,7.53)
        course('cream',wing,1.966,.821,.052,6.916,7.53)
    shell()
    export('ArtBayLavabo')

def textile(m,x,y,w,h,r,fold=.011):
    # Stretch the top and bottom over rails and relax just the central field.
    nx,ny=48,14
    def pt(u,v):
        pleat=sin(pi*v)*(sin(u*tau*7)+.41*cos(u*tau*12-.35*v)+.15*sin(u*tau*21+.6))
        return np.array([x+(u-.5)*w,y+(v-.5)*h,r-fold*pleat])
    def unit(u,v):
        return norm(np.cross(pt(u,v+.001)-pt(u,v-.001),pt(u+.001,v)-pt(u-.001,v)))
    for k in range(nx):
        for j in range(ny):
            uv=[(a/nx,b/ny) for a,b in ((k,j),(k,j+1),(k+1,j+1),(k+1,j))]
            quad(m,[pt(*v) for v in uv],[unit(*v) for v in uv],uv)

def prop(x):
    # The paired sockets support the dressing lights. They hang on the
    # lower stiles, free of F06's rotating mirror, flowers and jewellery casket.
    course('bronze',x,1.522,.10,.412,7.036,7.099)
    for y in [1.324,1.72]:
        pin('bronze',(x,y,7.079),(x,y,7.021),.067,24,.054)
        pin('brass',(x,y,7.021),(x,y,7.006),.021,16,.008)
    pin('bronze',(x,1.47,7.063),(x,1.47,6.691),.019,14)
    pin('bronze',(x,1.338,7.052),(x,1.471,6.817),.015,12)
    for y,yy,a,b,m in [(1.349,1.38,.007,.031,'brass'),(1.38,1.427,.034,.016,'bronze'),
                       (1.427,1.50,.023,.024,'bronze'),(1.498,1.51,.035,.038,'brass'),
                       (1.51,1.536,.039,.104,'bronze'),(1.536,1.548,.104,.11,'brass'),
                       (1.548,1.557,.11,.107,'bronze'),(1.557,1.58,.047,.032,'bronze'),
                       (1.58,1.628,.029,.031,'bronze'),(1.628,1.637,.036,.035,'brass'),
                       (1.635,1.79,.024,.022,'wax'),(1.79,1.793,.022,.018,'wax'),
                       (1.793,1.797,.018,.011,'wax')]:
        pin(m,(x,y,6.691),(x,yy,6.691),a,24,b)
    pin('umber',(x,1.795,6.691),(x+.003,1.81,6.691),.0028,7,.002)
    for dr in [.09,.217,.251]:
        pin('brass',(x,1.47,6.691+dr),(x,1.47,6.702+dr),.027,16)

def pediment():
    # A low segmental walnut hood with a paired leaf scroll. Keep the top
    # below the existing narrative frieze, leaving a band of clear masonry.
    def arch(t):
        return 3.025+.341*(1-t*t)
    for i in range(40):
        a=i/20-1;b=a+.05
        u,v=arch(a),arch(b)
        quad('walnut',[(a,3.006,7.166),(a,u,7.166),(b,v,7.166),(b,3.006,7.166)],(0,0,-1))
        for h,hh,r,rr,m in [(0,.014,7.166,7.075,'umber'),(.014,.044,7.075,7.075,'pear'),
                            (.044,.055,7.075,7.042,'walnut'),(.055,.083,7.042,7.042,'walnut'),
                            (.083,.084,7.042,7.53,'walnut')]:
            pts=np.array([(a,u+h,r),(a,u+hh,rr),(b,v+hh,rr),(b,v+h,r)])
            quad(m,pts,norm(np.cross(pts[1]-pts[0],pts[3]-pts[0])))
    for sign in [-1,1]:
        box('walnut',sign,3.057,7.286,.041,.109,.489)
        def at(x,y,h):return [x*sign,y,7.167-h]
        def root(t):return .13+.661*t,3.075+.112*sin(t*pi*.92)
        cord('pear',[at(*root(t),.003) for t in np.linspace(0,1,26)],.009)
        for j in range(5):
            t=j*.16+.048
            x,y=root(t)
            leaf(at,x,y,.091,.133*(1-t),.033*(1-.44*t),'pear','maple',.014,3)
            if j>=1:leaf(at,x,y,.109,-.099*(1-.28*t),.027,'pear','walnut',-.013,2)
    pin('umber',(0,3.198,7.17),(0,3.198,7.128),.145,44,.14)
    pin(red,(0,3.198,7.132),(0,3.198,7.109),.124,44,.119)
    ornament(0,3.198,7.109,.112,'maple','pear',8)

def mirror():
    course('walnut',0,1.932,1.956,2.177,7.233,7.54)
    # Mount the lining above the writing surface, behind its bronze pivots.
    textile('indigo',0,1.499,1.547,1.201,7.185,.017)
    border('umber',0,1.50,1.59,1.253,7.104,.056,.146)
    border('pear',0,1.50,1.49,1.153,7.109,.015,.087)
    # A continuous beaded arc unifies the independent feet, wheel and wall.
    for r,r1,m in [(.477,.492,'pear'),(.492,.537,'walnut'),(.537,.543,'maple'),(.543,.556,'pear')]:
        rim(m,0,1.518,7.128,r,r1,7.128,0,tau,80)
    rim('umber',0,1.518,7.241,.477,.477,7.128,0,tau,80)
    rim('umber',0,1.518,7.128,.556,.556,7.241,0,tau,80)
    for j in range(24):
        t=j*pi/12
        pin('maple',(.513*cos(t),1.518+.513*sin(t),7.132),
            (.513*cos(t),1.518+.513*sin(t),7.114),.012,8,.006)
    textile('T02',0,2.556,1.53,.765,7.175,.005)
    border('walnut',0,2.556,1.651,.885,7.094,.071,.171)
    border('pear',0,2.556,1.53,.765,7.076,.021,.114)
    for y,w,h,r,m in [(.867,1.98,.052,7.066,'walnut'),(.905,1.908,.031,7.078,'pear'),
                        (2.096,1.934,.048,7.062,'walnut'),(2.129,1.95,.021,7.057,'pear'),
                        (2.148,1.97,.022,7.01,'walnut'),(2.963,1.971,.052,7.038,'walnut'),
                        (3.002,2.033,.029,7.004,'pear'),(3.032,2.1,.037,6.978,'umber')]:
        course(m,0,y,w,h,r,7.43)
    for sign in [-1,1]:
        x=.867*sign
        course('walnut',x,1.912,.186,2.028,7.081,7.241)
        for y,h in [(1.501,1.125),(2.551,.698)]:
            flute(x,y,.131,h,7.056,"walnut","umber")
            for t in [-1,1]:
                course('pear',x,y+t*h*.5,.171,.021,7.041,7.123)
        prop(x)
    pediment()
    export('ArtBaySpecchio')

if __name__=='__main__':
    marble()
    wash()
    mirror()

