"""R01. The raking breast is a single dressed limestone block.
The white flame, a tied laurel wreath and the two bracts above it are cut
in one continuous height field, then reduced with a residual normal bake.
Lengths in the relief drawing are millimetres.
"""
import numpy as np
from scipy.spatial import cKDTree, Delaunay
from scipy.ndimage import gaussian_filter, zoom, maximum_filter
from scipy.interpolate import CubicSpline
from PIL import Image
from models import out, norm
from shell import pieces, write, quad

N=1536
STEP=2304/N
ORIGIN=np.array([-1152.,2250.])
CUT=np.array([1137.,730.])
LOW,HIGH=2304.,4500.


def limit(k):
    return np.clip(k,0.,1.)


def sweep(h,controls,half,rise,kind,tilt=1.):
    # Work in the moving cross section of a drawn, arc-length fitted
    # spine. Each pass is a distinct cut, merged *before* retopology.
    controls=np.asarray(controls,float)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(controls,axis=0),axis=1))]
    curve=CubicSpline(s,controls,bc_type="natural")
    u=np.linspace(0,s[-1],max(int(s[-1]*1.4),48))
    centre=curve(u)
    lo=np.floor((centre.min(0)-ORIGIN-half*1.4)/STEP).astype(int).clip(0,N)
    hi=np.ceil((centre.max(0)-ORIGIN+half*1.4)/STEP).astype(int).clip(0,N)
    region=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
    y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
    points=ORIGIN+np.stack((x,y),-1)*STEP
    d,idx=cKDTree(centre).query(points)
    tangent=curve(u[idx],1)
    tangent/=np.maximum(.01,np.linalg.norm(tangent,axis=-1,keepdims=True))
    delta=points-centre[idx]
    t=limit((u[idx]+np.sum(tangent*delta,-1))/s[-1])
    bend=np.sin(np.pi*t)
    normal=delta[...,1]*tangent[...,0]-delta[...,0]*tangent[...,1]
    q=np.sign(normal)*np.maximum(abs(normal),d*(bend<.01))
    if kind=="blade":
        # Upturned tip, offset keel and two scalloped margins of a leaf.
        width=half*bend**.74*(.67+.58*t)*(
            1.+.043*np.sin(17.*t+tilt)+.035*np.sin(27.*t+tilt*4))
        a=q/np.maximum(width,.1)
        b=abs(a)
        keel=.26*np.exp(-a*a*79)-.12*np.exp(-((b-.186)/.091)**2)
        flank=.77+.21*np.sin(np.pi*b.clip(0,1))+.17*a.clip(-1,1)*tilt*(1.-1.75*t)
        score=((t-.173*b)*4.4+tilt*.11)%1.
        veins=.102*np.exp(-((score-.5)/.095)**2)*limit((b-.14)*5)
        lift=rise*(flank+keel-veins)*limit(1-a*a)**.63*bend**.68
    elif kind=="stalk":
        # A slightly hollowed spine which dies into the last leaf.
        a=q/(half*(1.-.58*t))
        lift=rise*(1.-.52*t)*limit(1-a*a)**1.65*(.73+.31*np.sin(2.36*a*tilt))
    elif kind=="flame":
        width=half*bend**.92*(1.23-.5*t)
        a=q/np.maximum(width,.1)
        rib=.5+.5*np.cos(5.72*(a-.21*np.sin(6*t)*tilt))
        hollow=np.exp(-((a-.47*tilt+.21*np.sin(4*t))/.098)**2)
        lift=rise*(.77+.33*rib-.19*hollow)*limit(1-a*a)**.76*bend**.81
    else:
        # A double selvedge undercut with a V chisel.
        a=q/np.maximum(.1,half*bend**.52)
        lift=rise*limit(1-a*a)**.56*(1.-.31*np.exp(-((abs(a)-.64)/.091)**2))*bend**.53
    h[region]=np.maximum(h[region],lift)


def bud(h,x,y,r):
    i,j=np.rint(([x,y]-ORIGIN)/STEP).astype(int)
    k=int(r/STEP)+3
    v,w=np.mgrid[-k:k+1,-k:k+1]*STEP/r
    rr=np.hypot(v,w)
    top=.75*r*limit(1-rr**2)**.74*(1.-.36*np.exp(-((v-.15)**2+(w-.15)**2)*41))
    node=h[j-k:j+k+1,i-k:i+k+1]
    np.maximum(node,top,out=node)


def draw():
    h=np.zeros((N,N),np.float32)
    # Three separate tongues rise out of one coiled base. Keep a deep
    # recut at the heart to catch light from the fire and from the roof.
    sweep(h,[(-21,2519),(-60,2662),(-196,2790),(-256,2949),(-193,3134),
             (-182,3237)],91,49,"flame",-1)
    sweep(h,[(16,2524),(119,2665),(239,2803),(266,2978),(220,3112),(242,3246)],
          90,47,"flame")
    sweep(h,[(-4,2511),(46,2722),(46,2961),(-85,3180),(-97,3354),(23,3548)],
          124,68,"flame")
    sweep(h,[(-10,2527),(-17,2719),(-99,2912),(-84,3100)],63,56,"flame",-1)
    sweep(h,[(37,2774),(126,2924),(119,3088),(16,3243),(9,3356)],
          48,32,"flame",-1)
    # Draw each laurel leaf from a node on its own winding stem.
    branch=np.array([[-63,2467],[103,2514],[238,2567],[369,2656],[482,2794],
                     [550,2953],[560,3128],[505,3291],[427,3403]],float)
    leaves=[
        (1,221,2667,215,2595,32),(.71,269,2474,154,2468,32),
        (2,290,2690,260,2652,28),(1.82,422,2560,339,2521,41),
        (3,373,2796,361,2744,27),(2.86,546,2679,477,2610,40),
        (3.88,442,2973,410,2884,40),(3.70,636,2827,587,2742,38),
        (4.73,429,3065,446,2972,37),(4.53,699,2983,643,2889,43),
        (5.38,410,3183,467,3119,38),(5.23,702,3178,620,3098,40),
        (6.11,413,3260,454,3185,32),(6.11,644,3356,648,3230,39),
        (6.89,352,3348,385,3288,35),(6.94,553,3509,573,3417,38),
        (7.44,274,3410,372,3376,34),(7.27,346,3539,419,3453,40)]
    for side in [-1,1]:
        mirror=lambda pts:np.asarray(pts)*[side,1.]
        drift=side*np.array([0.,0.,3.,-4.,7.,11.,3.,-3.,0.])
        growth=branch.copy()
        growth[:,0]+=drift
        stalk=CubicSpline(np.arange(len(growth)),growth,bc_type="natural")
        sweep(h,mirror(growth),24,19,"stalk",side)
        for i,(k,x,y,u,v,w) in enumerate(leaves):
            root=stalk(k)
            tip=np.array([x+side*np.sin(i*2.317)*10,y+side*np.cos(4.32*i)*14])
            roll=(-1 if i%2 else 1)*side
            # An eased heel at each joint is fed by the branch below it.
            sweep(h,mirror([root-.09*(np.array([u,v])-root),(u,v),tip]),w+side*np.sin(i)*2,23+4*np.sin(5.471*i+side),"blade",roll)
        for k in [1.11,2.68,3.87,5.14,6.02,7.37]:
            base=stalk(k)
            for j,(r,b) in enumerate([(15,.26),(17,-.071),(13,.493)]):
                d=stalk(k,1)
                theta=np.arctan2(d[1],d[0])+b+(-.23 if j==1 else .21)
                px,py=base+(j*17+8)*np.array([np.cos(theta),np.sin(theta)])
                bud(h,side*px,py,r+np.sin(k+side))
        sweep(h,mirror([(0,2502),(97,2462),(167,2413),(262,2426)]),28,21,"ribbon",side)
        # Small folded bracts alongside the existing glazed rosette.
        sweep(h,mirror([(285,3818),(408,3862),(474,3988),(461,4120),(403,4210)]),
              14,15,"stalk",side)
        for a,b,c,r in [((311,3820),(435,3792),(517,3830),27),
                        ((399,3850),(521,3885),(562,3950),30),
                        ((450,3928),(404,3973),(390,4060),29),
                        ((466,3964),(541,4029),(552,4157),31),
                        ((460,4100),(380,4140),(341,4216),28),
                        ((458,4060),(452,4207),(348,4279),32)]:
            sweep(h,mirror([a,b,c]),r,19,"blade",side)
    sweep(h,[(-39,2444),(-12,2496),(21,2522),(42,2552)],30,29,"ribbon")
    sweep(h,[(39,2456),(5,2491),(-25,2515),(-50,2549)],26,27,"ribbon")
    return gaussian_filter(h,1.15)

def hatch(h):
    # Use the same limestone colour as the L12 masonry. A recess catches
    # dust according to its neighbouring cut, independently of the light.
    rng=np.random.default_rng(30914)
    def grit(size):
        return zoom(rng.standard_normal((size,size),dtype=np.float32),N/size,order=1)
    broad=gaussian_filter(h,14)
    mid=gaussian_filter(h,4)
    cavity=np.maximum(0,broad-h)*.022+np.maximum(0,mid-h)*.05
    fleck=grit(894)
    chalk=grit(18)
    deposits=grit(125)
    pocks=limit((grit(714)-2.1)*.8)
    ao=np.exp(-cavity)
    grain=1.+.019*fleck+.038*chalk+.017*deposits-.183*pocks
    hue=ao[...,None]*grain[...,None]*np.array([217.,206.,186.],np.float32)
    Image.fromarray(np.uint8(np.clip(hue[::-1],0,255))).save(out/'HearthCarve.png')
    # The broad sweeps are in the triangles. Only bake the chisel scuffs,
    # narrow vein cuts and ridge turns that disappear upon reduction.
    grain=h-gaussian_filter(h,2.19)+.041*fleck+.072*deposits-.141*pocks
    dy,dx=np.gradient(grain,STEP)
    gain=.5/np.sqrt(dx*dx+dy*dy+1.)
    bake=np.dstack((.5-dx*gain,.5-dy*gain,.5+.036*deposits,.54-.15*pocks))
    Image.fromarray(np.uint8(np.clip(bake[::-1]*255,0,255))).save(out/'HearthCarveN.png')


def contour(h):
    from chimney import wall_z
    # Recover a continuous surface on a staggered adaptive grid, including
    # the uncut blank between leaves. Keep a land for the inset stones.
    slope=.329/2.196
    pitch=.407/2.196
    def width(y):
        return CUT[0]-pitch*(y-LOW)
    near=maximum_filter(h,11)>.069
    ix,iy=np.meshgrid(np.arange(0,N,4),np.arange(0,N,4))
    ix[::2]+=2
    keep=near[iy,ix] | ((iy%40==0)&((ix-2)%40==0))
    x=ORIGIN[0]+ix*STEP
    y=ORIGIN[1]+iy*STEP
    keep&=(abs(x)<width(y)-154)&(y>LOW+12)&(y<HIGH-12)
    ix,iy=ix[keep],iy[keep]
    extra=np.column_stack((x[keep],y[keep]))
    # A margin on either side is reserved for the inlaid border, whose
    # seams use precisely the same edge points as this unbroken slab.
    border=np.array([[-991,LOW],[991,LOW],[584,HIGH],[-584,HIGH]])
    xy=np.vstack((border,extra))
    tris=Delaunay(xy).simplices[:,::-1]
    hh=gaussian_filter(h,1.24)
    hy,hx=np.gradient(gaussian_filter(h,2.15),STEP)
    pos=np.column_stack((xy,-139+(xy[:,1]-LOW)*slope-np.r_[np.zeros(4),hh[iy,ix]]))*.001
    normals=np.column_stack((-np.r_[np.zeros(4),hx[iy,ix]],slope-np.r_[np.zeros(4),hy[iy,ix]],-np.ones(len(pos))))
    # Limit changes at acute creases so a shared normal cannot point
    # through the neighbouring tool mark. The high bake carries the rest.
    delta=pos[tris[:,1:]]-pos[tris[:,0:1]]
    gn=np.cross(delta[:,0],delta[:,1])
    for unused in range(5):
        score=(gn*norm(normals)[tris].mean(1)).sum(1)
        if np.all(score>0):break
        normals[np.unique(tris[score<=0]),:2]*=.45
    assert np.all(score>0)
    uv=((xy-ORIGIN)/STEP+.5)/N
    pieces.append(('HearthCarve',pos,norm(normals),uv,tris))
    # Return the strip of verd antique and its tiny lozenges into the
    # arris. The insert has no overlapping laminate or projecting side.
    from faience import jade, white
    def join(m,q,preferred):
        n=norm(np.cross(q[1]-q[0],q[3]-q[0]))
        if np.dot(n,preferred)<0:n=-n
        quad(m,q,n,q[:,:2])
    for side in [-1,1]:
        def point(d,r,y):
            return np.array([side*(width(y)-d),y,-139+(y-LOW)*slope-r])*.001
        def bar(d0,r0,d1,r1,m='stone'):
            q=np.array([point(d,r,y) for d,r,y in [(d0,r0,LOW),(d1,r1,LOW),(d1,r1,HIGH),(d0,r0,HIGH)]])
            join(m,q,[0,0,-1])
        bar(146,0,141,3)
        bar(141,3,137,3)
        last=LOW
        for i in range(10):
            y=2480+i*207
            for lo,hi in [(last,y-41),(y-41,y),(y,y+41)]:
                a,b=(0,0) if lo==last else ((0,15) if hi==y else (15,0))
                for d,s in [(100,-1),(137,1)]:
                    q=np.array([point(d,3,lo),point(118.5+s*a,3,lo),
                                point(118.5+s*b,3,hi),point(d,3,hi)])
                    join(jade,q,[0,0,-1])
            join(white,np.array([point(d,3,y+t) for d,t in [(118.5,-41),(103.5,0),(118.5,41),(133.5,0)]]),[0,0,-1])
            last=y+41
        join(jade,np.array([point(d,3,y) for d,y in [(100,last),(137,last),(137,HIGH),(100,HIGH)]]),[0,0,-1])
        for a,b,c,d in [(100,3,96,3),(96,3,90,0),(90,0,10,0),(10,0,4,-2),(4,-2,0,-9)]:
            bar(a,b,c,d)
        corners=np.array([point(0,-9,y) for y in [LOW,HIGH]])
        rear=corners.copy()
        rear[:,2]=wall_z(corners[:,0])
        join('stone',np.array([corners[0],corners[1],rear[1],rear[0]]),[side,0,0])
    backing=[]
    for y,w,s in [(LOW,1.137,-1),(HIGH,.73,1)]:
        z=(-139+(y-LOW)*slope+9)*.001
        x=np.linspace(-w,w,33)
        back=np.column_stack([x,x*0+y*.001,wall_z(x)])
        front=np.column_stack([x,x*0+y*.001,x*0+z])
        for i in range(len(x)-1):
            quad('stone',[front[i],front[i+1],back[i+1],back[i]],(0,s,0))
        backing.append(back)
    a,b=backing
    for i in range(len(a)-1):
        join('stone',np.array([a[i],a[i+1],b[i+1],b[i]]),[0,0,1])


def cut_hood(billet):
    h=draw()
    hatch(h)
    contour(h)
    for i in range(-13,14):
        billet('limestone',i*.087,2.126,-.204,.049,.065,.025,.0028)
    write('BayCarving')
