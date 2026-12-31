"""Hand-set fireclay lining for the east hearth, metre units.
UV + 4*batch selects a firing tint, negative U is the mortar bed. The two
periodic 1024 maps are baked in physical millimetres over a 510 mm sample.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image, ImageDraw
from models import norm, out
from shell import pieces, quad
TILE=.510


def bake_clay():
    rng=np.random.default_rng(53134)
    n=1024
    y,x=np.mgrid[0:n,0:n].astype(np.float32)
    def field(k):
        a=rng.standard_normal((k,k),dtype=np.float32)
        return map_coordinates(a,[y*(k/n),x*(k/n)],order=1,mode='grid-wrap')
    def sat(a):
        return np.clip(a,0.,1.)
    bloom=field(7)
    grog=field(34)
    oxide=field(68)
    sand=field(334)
    tooth=field(n)
    pores=sat(1.43*(field(233)+.32*sand+.19*tooth-1.63))
    chips=sat(2.3*(field(91)+.13*tooth-1.70))
    flecks=sat((field(511)-1.06)*1.47)
    # Short branching hairline cracks. No regular cell partition, and no
    # cracks drawn across texture seams. Broad chips widen near the root.
    draft=Image.new('L',(n,n))
    draw=ImageDraw.Draw(draft)
    def crack(start,theta,count,weight,branch=False):
        pt=np.array(start)
        for j in range(count):
            theta+=rng.normal(0,.34)
            stop=pt+rng.uniform(2,6)*np.array([np.cos(theta),np.sin(theta)])
            if stop.min()<6 or stop.max()>n-6:break
            a=weight*(1.-.68*j/count)*rng.uniform(.6,1.)
            draw.line([tuple(pt),tuple(stop)],int(a*255),2 if a>.55 else 1)
            if not branch and rng.random()<.075:
                crack(stop,theta+rng.choice([-1,1])*.92,rng.integers(3,10),a*.76,True)
            pt=stop
    for j in range(15):
        crack(rng.uniform(45,n-45,2),rng.uniform(0,6.28),rng.integers(8,37),rng.uniform(.51,1.))
    veins=gaussian_filter(np.asarray(draft,dtype='f')/255,.61,mode='wrap')
    pit=pores+.73*chips+1.65*veins
    # Trowelled face, exposed grog and sparse pale mineral grains. The
    # albedo is sRGB. Normal XY, cavity and polish are linear RGBA.
    height=.21*grog+.144*oxide+.072*sand+.058*tooth+.071*flecks-.51*pit
    gain=1.+.083*bloom+.076*grog+.065*oxide+.085*sand+.061*tooth-.58*pit
    dye=np.array([147.,110.,85.])*gain[...,None]
    dye+=np.array([4.,8.,11.])*(oxide+.51*grog)[...,None]
    dye+=np.array([30.,34.,40.])*flecks[...,None]
    dy,dx=np.gradient(np.pad(height,1,mode='wrap'),TILE*1000/n)
    dx,dy=dx[1:-1,1:-1],dy[1:-1,1:-1]
    inv=.5/np.sqrt(1.+dx*dx+dy*dy)
    grot=np.dstack((.5-dx*inv,.5-dy*inv,.52-.55*pit+.095*grog,
                    .50+.17*sand+.085*oxide+.06*tooth-.31*pores))
    Image.fromarray(np.uint8(np.clip(dye[::-1],4,241))).save(out/'kiln.png')
    Image.fromarray(np.uint8(255*sat(grot[::-1]))).save(out/'KilnN.png')


def lining_stones():
    rng=np.random.default_rng(79524)
    # A real U-shaped bed. Mortar rises to within 1.9–2.8 mm of the faces,
    # so an oblique view sees a grey joint and catches the arris above it.
    def joint(plane,n):
        v=np.array(plane)
        q=v[:,[2 if n[0] else 0,1]]/TILE
        quad('kiln',v,n,q+[-8.,0])
    for s in (-1,1):
        joint([(s*.7631,h,z) for h,z in [(.219,.181),(2.034,.181),(2.034,.6306),(.219,.6306)]],[-s,0,0])
    joint([(x,h,.6306) for x,h in [(-.7631,.219),(.7631,.219),(.7631,2.034),(-.7631,2.034)]],[0,0,-1])

    def brick(a,b,bottom,top,side):
        # Developed coordinates run along the back wall and turn onto
        # either cheek. A chipped arris has different offsets on each fold.
        w,h=b-a,top-bottom
        assert w>.055 and h>.092
        uv=np.array([(x,y) for x,y in
            [(.011,0),(.05,0),(.19,0),(.37,0),(.58,0),(.78,0),(.94,0),(.99,0),
             (1,.024),(1,.15),(1,.44),(1,.73),(1,.94),(1,.983),
             (.987,1),(.93,1),(.79,1),(.59,1),(.41,1),(.22,1),(.06,1),(.015,1),
             (0,.979),(0,.89),(0,.62),(0,.32),(0,.12),(0,.027)]])
        n=len(uv)
        # Keep corner tangents ordered for small closers. Disturb the
        # face independently from the bed, without changing its joint width.
        face=(uv-.5)*[w,h]
        face+=rng.uniform(-.0004,.0004,face.shape)
        z=rng.uniform(-.00062,.00064)
        wear=rng.uniform(.00064,.0018,n)
        if rng.random()<.68:
            j=rng.choice([0,7,8,13,14,21,22,27])
            wear[j]+=rng.uniform(.0012,.0041)
            wear[(j+1)%n]+=.00062
        axy=face*(1.-2.*wear[:,None]/min(w,h))
        def ring(xy,depth):
            return np.column_stack([xy,np.broadcast_to(depth,n)])
        rings=[ring(axy*.64,z+rng.uniform(-.00033,.00033,n)),
               ring(axy,z+rng.uniform(-.00027,.00027,n)+wear*.14),
               ring((face+axy)*.5,z+wear*.44),
               ring(face,z+wear*1.04),ring(face,.017)]
        v=np.vstack([np.array([[0.,0.,z-.00011]]),*rings,[[0.,0.,.017]]])
        i=np.arange(n)+1
        j=np.roll(i,-1)
        groups=[np.column_stack((i,i*0,j))]
        for k in range(4):
            groups.extend([np.column_stack((i,j,i+n))+k*n,np.column_stack((j,j+n,i+n))+k*n])
        groups.append(np.column_stack((i+4*n,j+4*n,i*0+len(v)-1)))
        f=np.vstack(groups)
        # Independent back normals keep the underside of the bed crisp.
        pt=v[f]
        normal=norm(np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0]))
        ns=np.zeros_like(v)
        for k in range(3):np.add.at(ns,f[:,k],normal)
        ns=norm(ns)
        # Firing batch is constant across a complete brick. Developed UV
        # always stays in its assigned 4-wide bin, including a rotated reveal.
        st=v[:,:2]/TILE+rng.uniform(.5,1.5,2)
        st[:,0]+=4*rng.integers(1,21)
        v+=np.array([(a+b)*.5,(top+bottom)*.5,0.])
        if side:
            turn=np.array([[0,0,-side],[0,1,0],[side,0,0]])
            v[:,0]*=-side
            ns[:,0]*=-side
            if side==1:f=f[:,::-1]
            v=v@turn+[side*.7605,0,0]
            ns=ns@turn
        else:v[:,2]+=.628
        pieces.append(('kiln',v,ns,st,f))

    def course(j,side,start,stop,lines,bottom,top):
        boundaries=[start,*[t+rng.uniform(-.003,.003) for t in lines],stop]
        for a,b in zip(boundaries,boundaries[1:]):
            gap=.00143+rng.uniform(-.00016,.00016)
            brick(a+gap,b-gap,bottom+gap,top-gap,side)
    heights=np.linspace(.22,2.025,17)
    heights[1:-1]+=rng.uniform(-.0014,.0014,15)
    for j,(bottom,top) in enumerate(zip(heights,heights[1:])):
        # Alternate the through brick at each internal corner.
        run=j%2==0
        rear=.779 if run else .759
        lines=np.arange(-3.,4.)*.224 if run else np.arange(-2.5,3.)*.224
        course(j,0,-rear,rear,lines,bottom,top)
        for side in [-1,1]:
            course(j,side,.181,.6265 if run else .646,
                   [.405] if run else [.295,.519],bottom,top)
