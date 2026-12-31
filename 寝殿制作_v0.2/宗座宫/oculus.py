"""Eight-bay lantern for R01. Editable plan in metres, in the room frame.

Make with vaultcraft.py. Cartoons are laid out in X,Z in the glazing plane.
Different panes share the very same cut, solder crest and return. The obverse
and reverse of the pierced ornament are modelled, including the half twist.
"""
import numpy as np
from math import pi, sin, cos
from scipy.spatial import Delaunay

import vaultcraft as v
from models import norm, write_mesh

TAU = 2*pi
DOWN = np.array([0.,-1.,0.])
BLUE = "MaiolicaBlu"
LEVEL = 11.797
STEP = pi/4


def radial(t):
    return np.stack([np.cos(t), np.sin(t)], axis=-1)


def polar(r,t):
    return radial(t)*r


def xyz(xz,y):
    return np.stack(np.broadcast_arrays(xz[...,0], y, xz[...,1]), axis=-1)


def arc(r,a,b,n):
    return polar(r, np.linspace(a,b,n+1))


def curve(a,b,c,d,n=12):
    t = np.linspace(0,1,n+1)[:,None]
    return (1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d


def cartoon():
    """One lancet and two flanking half lancets. The centre window is
    reserved for the two-colour metalwork. Mirror the paired shoulders
    across each axis, with the darker sails shared by adjacent bays.
    """
    da = STEP/2
    low, high, outer = .578,.967,1.063
    A, B = polar(low,0.), polar(low,da)
    C, D = polar(high,0.), polar(high,da)
    E, F = polar(.818,.249), polar(.815,.119)
    G, H = polar(.666,0.), polar(.909,0.)
    bottom, top = arc(low,0,da,9), arc(high,0,da,12)
    foot = curve(A,[.647,.060],[.635,.185],E)
    head = curve(E,[.89,.198],[.904,.063],C)
    inner = curve(G,[.738,.048],[.715,.081],F)
    flame = curve(F,[.866,.109],[.882,.026],H)
    ray = curve(F,[.799,.146],[.799,.173],E,6)
    shoulder = curve(B,[.643,.234],[.708,.249],E)
    fold = curve(E,[.826,.264],[.859,.307],D,10)
    step = lambda x,y: np.array([x,y])
    def line(*edges):
        return np.round(np.vstack([e[:-1] for e in edges]),8)
    def pair(*edges):
        a = line(*edges, *(e[::-1]*[1,-1] for e in edges[::-1]))
        return a
    # Each polygon travels the circumference of one piece of blown glass.
    half = [
        (2, line(step(A,G),inner,ray,foot[::-1])),
        (1, line(flame,step(H,C),head[::-1],ray[::-1])),
        (3, line(bottom,shoulder,foot[::-1])),
        (6, line(fold,top[::-1],head[::-1])),
    ]
    reflection = np.array([[cos(STEP),sin(STEP)],[sin(STEP),-cos(STEP)]])
    middle = np.vstack([shoulder[:-1],fold[:-1],fold[:0:-1]@reflection,shoulder[:0:-1]@reflection])
    for i in range(8):
        a = STEP*i
        rotate = np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
        for hand in [-1,1]:
            for dye,points in half:
                yield dye,points*[1,hand]@rotate
        yield 4, pair(inner,flame)@rotate
        yield 2 if i%2 else 1, middle@rotate
        for a0,a1,k in [(-da,-da/2,3),(-da/2,da/2,5 if i%2 else 4),(da/2,da,3)]:
            yield k, line(arc(high,a0,a1,round((a1-a0)*12/da)),step(polar(high,a1),polar(outer,a1)),
                          arc(outer,a1,a0,round((a1-a0)*12/da)),step(polar(outer,a0),polar(high,a0)))@rotate
    yield 0,arc(low,0,TAU,144)[:-1]


def triangulate(points):
    # The directed boundary of the retained triangles must be identical
    # to the outline. Fall back to ear clipping at a re-entrant corner.
    if len(points) > 110:
        return np.array([[0,i,i+1] for i in range(1,len(points)-1)])
    tri = Delaunay(points).simplices
    a,b = points,np.roll(points,-1,axis=0)
    x,y = points[tri].mean(axis=1).T[:,:,None]
    odd = (a[:,1]>y) != (b[:,1]>y)
    cross = (b[:,0]-a[:,0])*(y-a[:,1])-(b[:,1]-a[:,1])*(x-a[:,0])
    tri = tri[(odd & ((cross > 0) == (b[:,1]>a[:,1]))).sum(1)%2 == 1]
    if len(tri)!=len(points)-2:
        return v.cap_faces(xyz(points,0))[0]
    return tri


def leadlights(bank, glass):
    # Shared crest, rolled edge, recessed web, narrower outside return.
    # Both flanges of the H overlap the glass, with clearance at its edge.
    profile = np.array([(0,-.0136),(.0042,-.013),(.0066,-.011),(.0071,-.008),
                      (.0064,-.0061),(.002,-.0055),(.002,.0055),(.0055,.0058),
                      (.006,.008),(.0047,.010),(0,.0107)])
    contacts = {}
    area_sum = 0.
    for j,(dye,loop) in enumerate(cartoon()):
        a = np.round(loop,6) + 0.
        area = np.linalg.det(np.stack((a,np.roll(a,-1,0)),axis=1)).sum()*.5
        if area<0:
            a=a[::-1]
        area_sum+=abs(area)
        idx=np.arange(len(a))
        other=(idx+1)%len(a)
        edge=norm(a[other]-a)
        left=edge[:,::-1]*[-1,1]
        miter=norm(left+np.roll(left,1,0))
        miter/=np.sum(miter*left,axis=1)[:,None]
        for k in idx:
            key=tuple(a[k])+tuple(a[other[k]])
            reverse=key[2:]+key[:2]
            if reverse in contacts:
                del contacts[reverse]
            else:
                assert key not in contacts
                contacts[key]=1
        # Solder the came as a continuous solid around all the cut pieces.
        # A shared ridge edge is used exactly twice, in opposite windings.
        p=xyz(a[:,None]+miter[:,None]*profile[:,0,None],LEVEL+profile[:,1])
        faces=np.vstack([np.c_[idx,other,idx+len(a)],np.c_[idx+len(a),other,other+len(a)]])
        for q in range(len(profile)-1):
            vs=np.vstack([p[:,q],p[:,q+1]])
            normals=norm(np.cross(vs[other]-vs[idx],vs[idx+len(a)]-vs[idx]))
            n=norm(normals+np.roll(normals,1,0))
            v.add(bank,"iron",vs,np.vstack([n,n]),vs[:,[0,2]],faces)
        # The hand-rolled glass is inset in a separate, closed volume.
        xy=a+miter*.0024
        f=triangulate(xy)
        # Check that even the tightest soldering corner retains a real
        # shoulder. The outer lip mustn't turn inside out at the miter.
        lip=a+miter*np.max(profile[:,0])
        assert np.min(((lip[other]-lip)*edge).sum(1))>.0003
        thickness = .0046+.00049*cos(j*2.399)
        pts=xyz(xy,LEVEL-thickness)
        pts2=xyz(xy,LEVEL+thickness)
        uv=np.c_[idx*0+dye,idx*0+.5+.5*sin(j*11.73)]
        n=np.tile(DOWN,(len(a),1))
        v.add(glass,"VLTGlass",pts,n,uv,f)
        v.add(glass,"VLTGlass",pts2,-n,uv,f[:,::-1])
        side=norm(np.roll(edge,1,0)+edge)
        n=xyz(side[:,::-1]*[1,-1],0)
        v.add(glass,"VLTGlass",np.vstack([pts,pts2]),np.vstack([n,n]),np.vstack([uv,uv]),faces[:,::-1])
    assert abs(area_sum-pi*1.063**2)<.0008
    assert len(contacts)==192, (len(contacts),list(contacts)[:4])
    for a,b,c,d in contacts:
        assert abs(np.hypot(a,b)-1.063)<.00001
        t=np.array([[a,b],[c,d]])
        points=np.vstack([xyz(t,LEVEL-.0136),xyz(t,LEVEL+.0107)])
        ns=norm(xyz(t,0))
        v.add(bank,"iron",points,np.vstack([ns,ns]),points[:,[0,2]],np.array([[2,1,0],[3,1,2]]))
    print("Lantern glazing",j+1,"cut panes, projected area",round(area_sum,4))

def turn(bank,profile,mats,n=192,origin=(0,0,0),up=DOWN,x=(1.,0.,0.)):
    """Section specified as radius and depth along a local axis."""
    x,up = np.asarray(x),np.asarray(up)
    t = np.arange(n)*TAU/n
    span = np.outer(np.cos(t),x)+np.outer(np.sin(t),np.cross(up,x))
    r,h = np.asarray(profile).T
    v.loft(bank,origin+span[:,None]*r[:,None]+up*h[:,None],mats,loop=True,bevel=43)


def drum(bank):
    # The rib shoes bell out towards each arris. Gilt water leaves in
    # midnight enamel occupy the recessed fascia between the two rolls.
    # The outer return joins the actual 1.20 m aperture in the vault.
    stone,pale,brass,gilt = "stone","limestone","brass","gold"
    profile = [
        (1.047,11.762,brass),(1.040,11.758,gilt),(1.039,11.741,gilt),
        (1.047,11.727,brass),(1.052,11.713,stone),(1.057,11.624,pale),
        (1.068,11.534,pale),(1.094,11.439,stone),(1.114,11.400,brass),
        (1.124,11.390,gilt),(1.126,11.378,stone),(1.121,11.357,pale),
        (1.105,11.334,pale),(1.102,11.303,pale),(1.111,11.27,pale),
        (1.132,11.246,pale),(1.159,11.233,pale),(1.177,11.233,brass),
        (1.189,11.241,gilt),(1.194,11.252,gilt),(1.195,11.265,brass),
        (1.206,11.277,BLUE),(1.437,11.277,brass),(1.447,11.268,gilt),
        (1.449,11.250,gilt),(1.459,11.240,brass),(1.474,11.238,stone),
        (1.485,11.249,pale),(1.493,11.279,pale),(1.502,11.300,stone),
        (1.523,11.311,stone),(1.546,11.313,pale),(1.579,11.327,pale),
        (1.603,11.352,pale),(1.612,11.381,pale),(1.614,11.445,stone),
        (1.604,11.567,stone),(1.486,11.862,stone),(1.424,11.955,pale),
        (1.400,11.971,pale),(1.274,11.971,pale),(1.208,11.932,stone),
        (1.081,11.930,stone),(1.052,11.891,stone),(1.048,11.833,brass),
        (1.045,11.816,brass),(1.049,11.808,brass),(1.079,11.808,brass),
        (1.079,11.7855,brass),(1.05,11.7855,brass)]
    r,h = np.array([q[:2] for q in profile]).T
    t = np.arange(256)*TAU/256
    # Quirk in the voussoir joints, all of the leaf beds remain flat.
    t = np.sort(np.r_[t,(np.arange(16)+.5)*TAU/16+.005,(np.arange(16)+.5)*TAU/16-.005])
    swell = (.5-.5*np.cos(8*t[:,None]))**3
    w = np.clip((r-1.493)/.12,0,1)
    joint = np.maximum(0,-np.cos(16*t[:,None]))**500
    joints = joint*np.where((r>1.48)|(r<1.187),.003,0.)
    radial_grid = r+.142*swell*w+joints*(r<1.11)
    height = h-.061*swell*w+joints*(r>=1.11)
    p = xyz(radial(t)[:,None]*radial_grid[...,None],height)
    v.loft(bank,p,[m for _,_,m in profile],loop=True,bevel=46.)
    # The new reveal traps the cames at their rim. Each polar bearing
    # below carries one end of the twisted ribbon on the glazing frame.
    assert LEVEL-.0136 < h[-1] < LEVEL-.006 # press against metal, clear the lights
    turn(bank,[(.555,-11.787),(.554,-11.761),(.545,-11.744),
              (.549,-11.727),(.558,-11.719),(.581,-11.719),(.592,-11.726),
              (.599,-11.749),(.596,-11.787)],["bronze","brass","gold","gold","brass",
              "gold","brass","bronze","bronze"])
    turn(bank,[(.957,-11.785),(.955,-11.762),(.959,-11.754),(.969,-11.751),
              (.977,-11.757),(.978,-11.786)],["bronze","brass","gold","gold","brass","bronze"])
    for i in range(8):
        # Radial saddle bars track the narrow returns between lancets.
        # Three-sided shoulders fit over the lead webs without continuing
        # the lime stone through the coloured lights.
        axis = radial(i*STEP+STEP/2)
        p = np.array([[.592,11.762],[.619,11.759],[.735,11.763],[.86,11.765],
                      [.946,11.761],[.960,11.762]])
        mult = [.018,.017,.009,.011,.017,.018]
        profile = np.array([[-1,-.025],[-1,.004],[-.7,.012],[-.25,.015],
                            [.25,.015],[.7,.012],[1,.004],[1,-.025]])
        q = xyz(p[:,0,None]*axis,p[:,1])
        side = xyz(axis[::-1]*[1,-1],0)
        grid=q[:,None]+np.multiply.outer(mult,profile[:,0])[...,None]*side+profile[:,1,None]*DOWN
        v.loft(bank,grid,["bronze","brass","brass","gold","brass","brass","bronze","bronze"])


def knot(bank):
    """The rectangular section has a receded blue champlevé line on each
    lip. Opposite faces exchange at the seam. The underpass takes most of
    the half turn where the eye can follow both edges of the rolled band.
    """
    t = np.arange(256)*TAU/256
    a = np.sin(t)
    path = np.c_[.524*a,11.678-.054*np.cos(t),.221*np.sin(2*t)]
    side,up = v.frame(path,DOWN,True)
    roll = .5*t-.31*np.sin(t)+.25*np.sin(2*t)-.14*np.sin(3*t)
    u = side*np.cos(roll[:,None])+up*np.sin(roll[:,None])
    z = up*np.cos(roll[:,None])-side*np.sin(roll[:,None])
    # Opposed burnished arrises over a thick yellow bronze core.
    half = [(-1.,0.,"brass"),(-.985,.44,"gold"),(-.893,.744,"gold"),
            (-.748,.772,"brass"),(-.686,.665,BLUE),(-.548,.689,"brass"),
            (-.47,.858,"gold"),(0,1.04,"gold"),(.47,.858,"brass"),
            (.548,.689,BLUE),(.686,.665,"brass"),(.748,.772,"gold"),
            (.893,.744,"gold"),(.985,.44,"brass")]
    cross = np.array([p[:2] for p in half])
    w,h = np.vstack([cross,-cross]).T
    taper = .039+.010*a*a+.003*np.cos(t)
    p = path[:,None]+(u*taper[:,None])[:,None]*w[:,None]+z[:,None]*(h*.020)[:,None]
    assert p[:,:,1].max()<11.78
    assert np.max(p[0,:,1])+.045 < np.min(p[len(p)//2,:,1])
    v.loft(bank,p,[m for x,y,m in half]*2,loop=True,bevel=44.,shift=len(half))
    for sign in [-1,1]:
        # Lugs run down from the bezel, covering only the ribbon's outer edge.
        turn(bank,[(.014,.004),(.039,.004),(.042,.014),(.039,.038),(.032,.055),
                   (.031,.072),(.028,.078),(.021,.081),(.014,.078)],
             ["bronze","brass","brass","gold","brass","gold","gold","brass","bronze"],
             36,origin=[sign*.57,11.728,0.])
        rivet(bank,[sign*.57,11.649,0.],DOWN,[1.,0.,0.],.020,.012,"brass")


def rivet(bank,centre,axis,x,radius,height,mat,n=32):
    # The button centre may be glazed. Its undercut sits inside the setting.
    t = np.arange(n)*TAU/n
    ring = np.outer(np.cos(t),x)+np.outer(np.sin(t),np.cross(axis,x))
    p = np.array([centre+ring*(radius*w)+np.asarray(axis)*(height*d)
                  for w,d in [(.86,-.81),(1,-.18),(.974,.22),(.83,.53),(.57,.82),(.31,.969)]])
    v.loft(bank,p,mat,bevel=45.)


def blossom(bank,centre,up,x,radius,depth,cabochon,n):
    """A deeply cut boss, with the lobes and flutes carved from one block.
    The return sinks into the web beneath the polylobed perimeter.
    """
    centre,x,up=map(np.asarray,(centre,x,up))
    angle=np.arange(n)*TAU/n
    # Each fluted lobe curls back at the shoulder. The undercut on the
    # outer edge makes the profile legible from the springing below.
    b,l,t,g = "brass","limestone","stone","gold"
    if radius<.16:
        t,l = "bronze","brass"
    # Base radius, depth, two amplitudes and the following face's finish.
    profile=[
        (.119,.69,0,0,b),(.195,.78,0,0,b),(.224,.795,0,0,g),
        (.263,.752,0,0,b),(.278,.682,0,0,t),(.302,.652,.005,.021,l),
        (.369,.67,.019,.091,l),(.47,.614,.038,.145,l),
        (.579,.513,.05,.183,l),(.655,.473,.077,.141,l),
        (.694,.489,.10,.104,g),(.737,.53,.114,.092,g),
        (.78,.546,.127,.072,b),(.831,.493,.134,.049,t),
        (.861,.402,.139,.042,l),(.855,.33,.137,.011,t),
        (.78,.262,.117,.018,t),(.749,.226,.11,.013,b),
        (.8,.193,.098,0,g),(.828,.149,.094,0,t),
        (.841,.084,.091,0,t),(.814,-.16,.08,0,t),(.119,-.16,0,0,t)]
    r,d,dr,dd=np.array([p[:4] for p in profile]).T
    petal=.5+.5*np.cos(8.*angle[:,None]+.86*r)
    flutes=.28*petal+.72*np.sin(pi*.78*petal)**2
    span=np.outer(np.cos(angle),x)+np.outer(np.sin(angle),np.cross(up,x))
    pos=centre+radius*span[:,None]*(r+dr*petal)[...,None]+depth*up*(d+flutes*dd)[...,None]
    v.loft(bank,pos,[p[-1] for p in profile],loop=True,bevel=55)
    rivet(bank,centre+depth*.778*up,up,x,radius*.205,depth*.218,cabochon,n//2)


def keys(bank,src):
    elements = v.parts(src["StellarCartography"])
    seat = np.array([s.mean(0) for s in elements[-26:-2:3]])
    assert np.max(abs(np.hypot(seat[:,0],seat[:,2])-4.35))<1.e-4
    # The apex of the north boss carries the original headboard eye.
    # Register the foot to the actual projected ellipse, not a flat ceiling.
    for i,anchor in enumerate(seat):
        radial3=norm(anchor*[1,0,1])
        x=np.cross([0,1,0],radial3)
        r,h,nr,ny=v.section(5.631)
        centre=r*radial3+[0,h,0]
        up=-nr*radial3+[0,-ny,0]
        lip=centre+.188*up
        assert abs(lip[1]-10.252)<.003 and abs(np.linalg.norm(lip[[0,2]])-4.35)<.003
        blossom(bank,centre,up,x,.271,.188,"brass" if not i else BLUE,96)
    anchor=elements[-1].mean(0)
    assert np.allclose(anchor,[0,10.135,4.35])
    turn(bank,[(.008,-.025),(.032,-.016),(.036,.025),(.032,.054),
               (.027,.073),(.022,.081),(.008,.082)],
         ["brass","gold","brass","bronze","gold","brass","bronze"],36,origin=anchor+[0,.119,0])
    t = np.arange(16)*TAU/16
    turn(bank,np.c_[.043+.011*np.cos(t),.011*np.sin(t)],"bronze",56,
         origin=anchor,up=(0,0,1))


def wreath(bank):
    r,h=1.3215,11.277
    # The eight palmettes sit over the ribs. The sprays grow both ways
    # from each palmette, meeting in a small, chased seed on the bay axis.
    turn(bank,[(r-.009,-h-.002),(r-.009,-h+.006),(r-.005,-h+.012),
               (r+.004,-h+.013),(r+.009,-h+.006),(r+.009,-h-.002)],
         ["bronze","brass","gold","brass","brass","bronze"])
    for i in range(8):
        a=(i+.5)*STEP
        blossom(bank,xyz(polar(r,a),h),DOWN,xyz(radial(a),0),.109,.067,BLUE,64)
        rivet(bank,xyz(polar(r,i*STEP),h-.011),DOWN,[1.,0.,0.],.026,.015,"gold",20)
        for hand in [-1,1]:
            for k in range(3):
                for sign in [-1,1]:
                    # Laurel veins are folds in the leaf itself. The basal
                    # shoulders are wider and the tips turn back into enamel.
                    u=np.array([0.,.11,.25,.40,.55,.71,.83,.93,1.])
                    span=np.array([.062,.32,.72,.946,1.,.86,.57,.308,.039])
                    start=.093+k*.124 + (.015 if sign>0 else 0.)
                    end=start+.160-.008*k
                    arcpos=start+(end-start)*u
                    mid=sign*(.005+(.089-.005*k)*u+.014*np.sin(pi*u))
                    width=(.029-.002*k)*span
                    profile=np.array([[-1.,-.006],[-.986,.003],[-.78,.010],[-.49,.013],
                                      [-.154,.009],[0,.015],[.174,.010],[.59,.014],
                                      [.892,.008],[1,.002],[1.,-.006]])
                    rad=r+mid[:,None]+width[:,None]*profile[:,0]
                    arcangle=a+hand*arcpos[:,None]/r
                    y=h-np.where(profile[:,1]>0,profile[:,1]+(.018-.002*k)*span[:,None],profile[:,1])
                    points=xyz(radial(arcangle)*rad[...,None],y)
                    v.loft(bank,points,["bronze","brass","gold","brass","gold",
                           "gold","brass","gold","brass","bronze","bronze"],bevel=46)


def build(bank,src):
    panes=[]
    crown=[]
    old=v.positions(src["OculusGlass"])
    lead=v.positions(src["RoseLeadwork"])
    assert np.linalg.norm(old[:,[0,2]].mean(axis=0))<.0001
    assert abs(np.ptp(old[:,0])-2.166)<.0002
    assert abs(lead[:,1].min()-11.654)<.002
    for fn,params in [(keys,(src,)),(drum,()),(wreath,()),(knot,()),(leadlights,(panes,))]:
        group=[]
        fn(group,*params)
        print(fn.__name__,sum(len(i[4]) for i in group))
        v.verify(group)
        # Keep the compact crown out of the much larger wall-to-wall
        # renderer so standing views below the window can cull it as a unit.
        (bank if fn is keys else crown).extend(group)
    v.verify(panes)
    write_mesh("VLTCrown",v.packed(crown))
    write_mesh("VLTGlass",v.packed(panes))

