"""Lost-wax and wrought fittings for R01. Profile sketches below are in mm.
The inherited L04 drawing and Env10 pivot manifest are the datums. This pass
replaces, rather than encloses, the previous bodies. References are the local
Met 1991.473.1 basin (lip, waist and pierced ears), 47.101.74 iron scrolls,
2009.58 lamp and 2025.347a-j astrolabe (drum, scale, bearing and suspension).
The reverse-face counterweight intentionally rises, as in Votive_R01_B.

Run after joinery/shell and before layout. No FBX, GLB or runtime edits.
"""
import json
from math import pi, tau, sin, cos
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
import models
from models import norm, write_mesh

X, Y, Z = np.eye(3)
parts=[]
def _add(mat,v,n,uv,tri):
    p=v[tri]
    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    if np.min(np.linalg.norm(cross,axis=-1))<1e-8:
        raise ValueError(('collapsed metal surface',mat))
    if np.min(np.sum(cross*n[tri].mean(1),axis=-1))<=0:
        raise ValueError(('inverted metal surface',mat))
    parts.append((mat,v*.001,n,uv,tri))

def _mesh(mat,rows,centre,loop=False,caps=False,tile=.0028):
    # Develop the strip along its cut edges, with welded seam normals.
    p=np.array(rows)
    # Bidirectional tangent weights keep a fine quirk from bleeding into
    # the adjacent long land when its two edges are sampled very closely.
    u=norm(np.roll(p,-1,axis=0)-p)
    dy=u+np.roll(u,1,axis=0)
    if not loop:
        dy[0]=u[0]
        dy[-1]=u[-2]
    dx=norm(np.roll(p,-1,1)-p)+norm(p-np.roll(p,1,1))
    normals=norm(np.cross(dx,dy))
    a,b,c=centre
    flip=np.dot(normals[a,b],c)<0
    if flip:normals=-normals
    if loop:
        p=np.concatenate([p,p[:1]],0)
        normals=np.concatenate([normals,normals[:1]],0)
    p=np.concatenate([p,p[:,:1]],1)
    normals=np.concatenate([normals,normals[:,:1]],1)
    nr,nc=p.shape[:2]
    section=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=1),axis=-1).mean(0))]
    run=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=-1).mean(1))]
    uv=np.stack(np.meshgrid(section*tile,run*tile),-1)
    row=np.arange(nr*nc).reshape(nr,nc)[:-1,:-1].ravel()[:,None]
    tri=np.stack([row+[0,1,nc],row+[nc,1,nc+1]],axis=1).reshape(nr-1,-1,3)
    if flip:tri=tri[:,:,::-1]
    names=[mat]*(nr-1) if isinstance(mat,str) else mat
    assert len(names)==nr-1
    tags=np.asarray(names)
    if tags.ndim==2:
        tri=tri.reshape(nr-1,nc-1,2,3)
    for k in dict.fromkeys(tags.ravel()):
        fs=tri[tags==k].reshape(-1,3)
        lut,idx=np.unique(fs,return_inverse=True)
        _add(k,p.reshape(-1,3)[lut],normals.reshape(-1,3)[lut],uv.reshape(-1,2)[lut],idx.ravel().reshape(-1,3))
    if caps:
        for i,invert in ((0,False),(-1,True)):
            ring=p[i,:-1]
            v=np.vstack([ring,ring.mean(0)])
            j=np.arange(nc-1)
            f=np.stack([j,(j+1)%len(j),np.full_like(j,len(j))],1)
            if invert==flip:f=f[:,::-1]
            n=norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]).sum(0))
            tang=norm(v[0]-v[-1])
            uv=(v-v[-1])@np.stack([tang,np.cross(n,tang)]).T*tile
            if tags.ndim==2:
                # The crescent has a concave chased edge. Cut ears in plane
                # instead of a centre fan that would cross the moulded lip.
                f=_endcap(uv[:-1])
                v=v[:-1]
                uv=uv[:-1]
            _add(names[i] if tags.ndim==1 else names[i][0],v,np.tile(n,(len(v),1)),uv,f)

def _endcap(uv):
    def det(a,b):
        return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    out=[]
    idx=list(range(len(uv)))
    if np.sum(det(uv,np.roll(uv,-1,axis=0)))<0: idx.reverse()
    while len(idx)>2:
        for j,i in enumerate(idx):
            l=idx[j-1]
            r=idx[(j+1)%len(idx)]
            a,b,c=uv[[l,i,r]]
            if det(b-a,c-a)<=1e-14:continue
            pts=uv[[k for k in idx if k not in (l,i,r)]]
            if np.any((det(b-a,pts-a)>=-1e-14)&(det(c-b,pts-b)>=-1e-14)&(det(a-c,pts-c)>=-1e-14)):
                continue
            out.append([l,i,r])
            idx.pop(j)
            break
        else:raise ValueError("non-simple end ring")
    return np.asarray(out)

def axes(direction):
    z=norm(np.asarray(direction,float))
    x=norm(X-z[0]*z) if abs(z[0])<.9 else Y
    return x,np.cross(z,x),z

def turn(base,axis,profile,m='bronze',count=40,closed=False,relief=None):
    # Hammered necks, moulding and everted lips in a single developed blank.
    x,y,z=axes(axis)
    a=np.arange(count)*tau/count
    r,h=np.array(profile,float).T
    r=np.broadcast_to(r[:,None],(len(r),count)).copy()
    h=np.broadcast_to(h[:,None],r.shape).copy()
    if relief is not None:relief(a,r,h)
    q=base+h[...,None]*z+r[...,None]*(np.cos(a[:,None])*x+np.sin(a[:,None])*y)
    j=np.argmax(r[:,0])
    guide=(j,0,x)
    _mesh(m,q,guide,loop=closed,caps=not closed)

def stroke(m,line,side,rx,ry=None,n=10,octave=1.,loop=False):
    # A moving smith's die. Exponents below 1 give a rounded rectangular
    # section; a round wire is reserved for the actual chain and suspension.
    p=np.asarray(line)
    tangent=norm(np.roll(p,-1,0)-np.roll(p,1,0) if loop else np.gradient(p,axis=0))
    b=norm(np.cross(tangent,side))
    a=np.cross(b,tangent)
    t=np.arange(n)*tau/n
    def shape(r):return np.sign(r)*abs(r)**octave
    offsets=np.array(rx)*a.T
    other=np.array(rx if ry is None else ry)*b.T
    w=offsets.T[:,None,:]*shape(np.cos(t))[:,None]+other.T[:,None,:]*shape(np.sin(t))[:,None]
    _mesh(m,p[:,None,:]+w,(len(p)//2,0,a[len(p)//2]),loop=loop,caps=not loop,tile=.005)

def forged(m,line,side,N=38):
    # Ordered stations with separate breadth and depth, rounded shoulders.
    data=np.asarray(line,float)
    x=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(data[:,:3],axis=0),axis=1))]
    l=np.linspace(0,x[-1],N)
    p=CubicSpline(x,data[:,:3],bc_type='natural',axis=0)(l)
    w=PchipInterpolator(x,data[:,3:],axis=0)(l)
    stroke(m,p,side,w[:,0],w[:,1],12,.46)

def oval(c,along,side,major,minor,r,m='brass',steps=32,n=10):
    t=np.arange(steps)*tau/steps
    p=c+(major*np.cos(t))[:,None]*along+(minor*np.sin(t))[:,None]*side
    stroke(m,p,np.cross(along,side),r,n=n,loop=True)

def links(start,end,count,side,r,m='brass',eyes=(4.,4.)):
    # The eyes of the two end hardware pieces and the n alternating links
    # meet on their curved INNER bearing faces. No intersecting chain proxies.
    a,b=np.array(start),np.array(end)
    d=norm(b-a)
    a=a-eyes[0]*d
    b=b+eyes[1]*d
    pitch=np.linalg.norm(b-a)/count
    major=pitch*.5+r
    minor=major*.62
    assert minor>r*2.3
    for j in range(count):
        s=norm(side if j%2==0 else np.cross(d,side))
        oval(a+(b-a)*(j+.5)/count,d,s,major,minor,r,m,32,10)

def escutcheon(z,h,scale,m):
    # Trefoil terminals with a swept waist and a proud central arris.
    # Millimetre dimensions apply to the iron lamp bracket.
    cuts=np.array([[0,20],[33,21],[71,18],[86,17],[103,23],[115,38],
          [127,43],[136,42],[149,34],[158,21],[163,17],[169,16],
          [177,21],[185,22],[192,19],[199,10],[207,3]],float)
    sy=np.r_[-cuts[:0:-1,0],cuts[:,0]]
    heights=np.unique(np.r_[np.linspace(-207,207,101),sy].round(5))
    b=PchipInterpolator(sy,np.r_[cuts[:0:-1,1],cuts[:,1]])(heights)
    w=np.minimum(1.8,.22*b)
    sections=[]
    for v,s,t in zip(heights,b,w):
        # Raised central ridge tapered on both terminals.
        half=[(0,-14.-3*np.clip((198-abs(v))/28,0,1)),(.34*s,-14.5),
              (.62*s,-13),(s-t,-13),(s-.23*t,-12),(s,-10),
              (s,1.8),(s-.28*t,3.1),(s-t,3.4)]
        section=half+[(-x,y) for x,y in half[:0:-1]]
        sections.append([[x*scale,h+v*scale,z+d*scale] for x,d in section])
    _mesh(m,sections,(45,0,-Z),caps=True)

def rosette(c,axis,r,m='brass',n=8,count=64):
    # Single struck rosette washer and a forged head over its centre.
    def flower(t,d,v):
        p=np.cos(n*t)[None,:]
        d*=1+np.array([.13,.14,.14,.126,.073,.031,0.,0.])[:,None]*p
        v+=r*np.array([0,0,0,.025,.071,.023,0,0])[:,None]*p
    turn(np.array(c),axis,r*np.array([(.904,-.065),(.965,.006),(.97,.065),(.89,.124),
        (.67,.217),(.39,.19),(.29,.218),(.24,.23)]),m,count,relief=flower)
    turn(np.array(c),axis,r*np.array([(.26,.157),(.32,.205),(.308,.312),(.219,.407),(.076,.43)]),'gold' if m=='brass' else 'bronze',24)

def post(c,axis,r,l,m='brass',n=28):
    t=min(.22*r,.19*l)
    turn(np.asarray(c),axis,[(r-.8*t,0),(r,t*.6),(r,l-t),(r-.22*t,l-.34*t),(r-t,l)],m,n)

def cleat():
    escutcheon(208,215,1.,'iron')
    for h in [68,362]:
        post((0,h,197),Z,7,40,'iron')
        rosette((0,h,195),-Z,21,'brass')
    for h in [31,399]:
        rosette((0,h,195),-Z,12,'bronze',6,36)
    # Mortised tenon and a pair of spaced iron/bronze ferrules.
    for h,r in [(316,14),(108,13)]:
        turn((0,h,194),-Z,[(r*1.13,0),(r*1.26,2),(r*1.27,5),(r*1.19,7),
            (r,9),(.92*r,17),(.93*r,20),(r,21),(r,23),(.85*r,24)],'bronze',32)

def lamp():
    forged('iron',[(0,316,179,9,9.5),(0,316,128,8,8),
           (0,329,47,7.1,6.7),(0,349,-38,6.3,5.8),(0,353,-85,6,5),
           (0,351,-99,5.4,4.75),(0,340,-110,4.7,4.2),(0,331,-111,4.4,4.1),
           (0,325,-108,4,3.5),(0,322,-102,3.4,2.8),(0,324,-99,2.5,1.35)],X,56)
    # Load-carrying diagonal and a second return forged into a decreasing
    # square scroll against the underside. The tip is drawn to a small leaf.
    forged('iron',[(0,108,179,7.4,7.5),(0,111,142,7,7),
           (0,135,109,6.1,6.25),(0,194,80,6,5.7),(0,274,43,5.5,5.4),
           (0,314,0,5.35,5),(0,330,-28,5.9,5.9),(0,344,-37,6,5.9)],X)
    forged('iron',[(0,198,78,4.9,5.6),(0,241,80,4.7,5.1),
           (0,267,102,4.6,4.3),(0,271,126,4.4,4),
           (0,255,147,4.3,3.9),(0,231,145,4,3.5),(0,221,128,3.7,3.35),
           (0,228,113,3.52,3.2),(0,242,114,3.6,3),(0,246,125,3,2.2),
           (0,244,129,2.75,1.27)],X,44)
    for y,z,axis,l,r in [(198,78,[0,.97,-.24],16,9.5),(345,-31,[0,.22,-.976],17,10.)]:
        post(np.array([0.,y,z])-norm(axis)*l*.5,norm(axis),r,l,'bronze')
    # A thick rolled lip around a hollow shallow bronze bowl. The oil has
    # a small meniscus at the side wall, an open centre and a charred wick.
    p=np.array([0.,0.,-90.])
    profile=[(35,49),(39,50),(40,51.8),(40,54),(38.75,55.5),(34.5,56.5),
        (30,59),(25,64),(23.8,67),(24,68.5),(26,69.5),(26,71),
        (24,72.5),(24,76.5),(27,80),(39,84),(52,91),(61,100),(66,109),
        (68.4,118),(69.2,123),(70.1,124),(70.4,126),(69.6,127),
        (70.1,130),(72,131),(73,132),(73.1,134),(72.2,135.5),
        (70.4,136),(68.9,135.5),(67.7,133),(66.4,122),(65,114),
        (62,107),(58,101),(53,96),(45,91),(36,87),(24,84),(12,83)]
    def chase(t,r,h):
        # Lift the ribs with a repoussé punch, taper them into the shoulder.
        q=np.sin(np.pi*np.clip((h-80)/42,0.,1.))**1.4
        q[32:]=0.
        r+=q*(1.72*(.5+.5*np.cos(16*t+.81*q))**2+.069*np.cos(32*t))
        r+=.14*np.sin(3*t)*np.clip((h-51)/40,0.,1.)
    turn(p,Y,profile,['brass' if i in (2,3,9,10,11,21,22,26,27,28,29) else 'bronze'
            for i in range(len(profile)-1)],96,relief=chase)
    turn(p,Y,[(64,116),(66.9,118),(67.,122),(66.4,121),(65.4,120.4),
             (63.,120.18),(58,120.11),(12,120.08),(8,120.18)],'oil',72)
    turn(p,Y,[(6.2,91),(7.5,92),(7.5,117),(8,120),(11,121),
        (11.2,122.2),(9.5,123.5),(7.8,124.3),(5,126),(4.1,127)],'brass',32)
    a=np.linspace(0,1,9)
    wick=np.stack([1.13*np.sin(tau*a),124.+18*a,.64*np.sin(tau*a+.1)*(1.-a)],1)
    stroke('ink',wick+p,X,3.11-1.4*a,n=16)
    # The master ring is hung over the open crook. Both side drops meet
    # reinforced cast eyes, with a bent root tenoned into the turned lug.
    oval(np.array([0.,346.4,-90.]),Y,X,13.5,14.6,2.4,'brass',40,12)
    for s in (-1,1):
        post(p+[s*66,122,0.],s*X,5.8,16,'bronze')
        rosette(p+[s*81,122,0.],s*X,6,'brass',6,36)
        oval(p+[s*76,131,0],Y,X,10,7,2.2,'bronze')
        # Contact points on the two ellipses, measured along the common
        # normal. Vertical endpoints would drive the links into each lug.
        links(p+[s*5.265,333.808,0],p+[s*74.301,140.701,0],5,Z,1.8,
              'brass',(2.4,2.2))

def cradle():
    # The annular casting, raised rims and engraved scale are one closed
    # solid. Punched graduation cuts share vertices with the enamel ground.
    section=[(342,0),(342,-10),(344,-15),(348,-17),(405,-17),
         (411,-15),(415,-9),(415,7),(414,13),(411,19),(407,22),
         (402,22),(400,20),(399,17),(395,17),(390,17),(385,17),
         (380,17),(378,20),(375,21),(372,20),(370,16),
         (351,16),(350,19),(348,21),(345,21),(343,19),(342,13)]
    N=360
    tags=np.full((len(section),N),'bronze',dtype='<U6')
    tags[[1,5,9,10,11,18,19,24,25]]='brass'
    tags[13:17]='brass'
    # 60 divisions with a deeper cut every fifth. The remaining registers
    # are subdivided, like the hour ring of the retained 1462 instrument.
    def scale(t,r,h):
        j=np.arange(N)
        for k,L in [(13,6),(14,6),(15,12),(16,30)]:
            inset=(j%L==0)
            tags[k,inset]='iron'
            h[k,inset|np.roll(inset,1)]-=.94
        tags[21]='bronze'
        for q in range(12):
            # Fine pale pointers arise from the recessed web at the hours.
            h[21,(q*30+np.arange(-3,4))%N]+=[0,.47,1.84,2.4,1.84,.47,0]
    turn(np.zeros(3),-Z,section,tags,N,True,scale)
    for j in (1,2,4,5,7,8,10,11):
        a=j*pi/6
        rosette((361*cos(a),361*sin(a),-16),-Z,10.4,'brass',6,24)
    # Two flanged bearings carry the swinging meridian. A plain peened
    # shoulder on the far side and a keyed pin passing right through the boss.
    for side in (-1,1):
        p=np.array([side*375.,57.,0])
        turn(p,-Z,[(23,-27),(27,-26),(32,-23),(37,-17),(38,-11),
              (38,12),(37,19),(35,23),(31,25),(29,26),(25,27),(24,28)],
              ['bronze']*6+['brass']*3+['bronze']*2,44)
        rosette(p-27*Z,-Z,22,'brass',8,40)
    # The cast lower finial runs into the underside of the bearing annulus.
    drop(np.array([0.,-401.,0.]),-Y,.95)
    # Joint between bow and the top swivel. A perforated finial is seated
    # into a short ferrule drawn around the arch.
    post((0,409,0),Y,23,17,'brass',32)
    oval(np.array([0.,443.,0.]),Y,X,22.5,15.7,5.5,'bronze',36,12)

def drop(base,d,scale):
    def chasing(t,r,h):
        q=np.sin(np.pi*np.clip((h/scale-42.)/135.,0.,1.))
        r+=q**2*scale*2.8*np.cos(10*t+.22*q)
    profile=[(12,0),(16,4),(17,11),(16,16),(19,19),(22,21),(22,26),
           (19,30),(17,33),(16,40),(19,46),(25,52),(31,56),
           (35,61),(36,64),(36,67),(32,70),(34,76),(39,85),
           (42,97),(42,111),(40,122),(36,131),(30,141),
           (23,149),(17,155),(16,158),(17,163),(18,165),
           (18,169),(15,172),(9,176),(7,180),(10,186),
           (11,192),(9,198),(5,202),(2,203)]
    tags=['brass']*(len(profile)-1)
    tags[7:10]=['bronze']*3
    tags[16:26]=['silver']*10
    tags[32:]=['bronze']*5
    turn(base,d,np.array(profile)*scale,tags,50,relief=chasing)

def bail():
    # At this bay the bottom of the picture rebate is 878 mm above the
    # original trunnion axis. Anchor in the unpainted masonry below it,
    # with clear stone above the backplate. No fastening crosses a painting.
    escutcheon(449,600,1.11,'bronze')
    for h in (437,762):
        post((0,h,429),Z,12,63,'iron')
        rosette((0,h,434),-Z,24.5,'brass')
    for h in (549,698):
        turn((0,h,437),-Z,[(32,0),(32,11),(30,15),(23,17),(21,21),
                  (21,32),(23,35),(23,41),(19,46)],'brass',40)
    # Tapered cast bracket with an iron spine, a lower arch and an open
    # rolled foliate return. The end boss is pierced for the chain swivel.
    forged('bronze',[(0,698,403,16,14),(0,717,346,14.5,15),
              (0,746,250,13.5,13),(0,774,108,12,11),
              (0,786,29,11,10),(0,786,-2,12,12)],X)
    forged('bronze',[(0,549,402,15,14),(0,552,309,12,14),
              (0,566,233,10,11),(0,596,185,10,10),
              (0,651,145,10,9),(0,718,107,9.5,9.5),
              (0,756,55,10,11),(0,766,14,12,12)],X)
    forged('brass',[(0,623,166,6.9,8),(0,661,195,7.1,7),
              (0,678,236,6.5,6),(0,674,282,6,6.1),
              (0,640,304,6,6),(0,605,287,5.6,5),
              (0,602,255,5.4,5),(0,620,241,5.2,4),
              (0,640,251,5.6,3),(0,639,266,5,1.7)],X,56)
    turn((0,788,0),Y,[(14,-55),(17,-51),(16,-47),(14,-43),(16,-39),
        (23,-32),(25,-25),(26,-16),(25,5),(28,8),(27,12),(24,15),
        (21,16),(19,19),(16,26),(9,32),(5,35),(2,36)],
        ['brass']*3+['bronze']*6+['brass']*3+['bronze']*5,44)
    rosette((0,779,-25),-Z,14,'brass',8,32)
    oval(np.array([0.,719.,0.]),Y,X,22.5,15.7,5.5,'bronze',36,12)
    links([0,465.5,0],[0,696.5,0],5,Z,4.9,'brass',(5.5,5.5))

def meridian(reverse):
    # A true elliptical plate on A and a crossed lemniscate on B. Their
    # high and low pivots stand off the back of the calibrated hour ring.
    t=np.arange(128)*tau/128
    if reverse:
        v=np.stack([292*np.sin(t)*np.cos(t)-16*np.cos(t)**2,
                    33+284*np.cos(t),79+26*np.sin(t)],1)
    else:v=np.stack([205*np.sin(t),33+284*np.cos(t),51+0*t],1)
    stroke('bronze',v,Z,6.8,11.,12,.39,True)
    for sign in (-1,1):
        height=sign*330
        gap=79 if reverse else 51
        x=-16 if reverse else 0
        forged('bronze',[(x,sign*353,0,13,12),(x,sign*353,gap*.5,11,11),
                       (x,height,gap,10,10),(x,33+284*sign,gap,9,9)],X,20)
    y=-97 if reverse else 104
    post((0,-251,25),Y,5.3,568,'brass',20)
    for s in (-1,1):
        height=33+284*s
        if reverse:
            forged('bronze',[(0,height,19,9,9),(0,height,30,10,10),
                          (-8,height,57,9,9),(-16,height,gap,9,9)],Y,12)
        else:
            post((0,height,19),Z,10,gap-14,'brass',24)
    post((0,y,-4),Z,14.8,33,'bronze',28)

def rays(reverse):
    # Polished compass rose, softly ridged along the rays. The piercing
    # between adjacent points is rounded, with a fine recessed brass border.
    y=-97 if reverse else 104
    rx,ry=(128,142) if reverse else (208,216)
    theta=[]
    for j in range(8):
        a=np.array([0.,.026,.057,.108,.19,.29,.43,.63,.82,1.])
        theta.extend((j+np.r_[-a[:0:-1],a[:-1]]*.5)*pi/4)
    t=np.array(theta)
    q=t*4/pi
    k=np.rint(q)
    b=2.*abs(q-k)
    weight=np.where(k%2,.655,1.)
    centre=.338
    profile=PchipInterpolator([0,.027,.068,.118,.28,.56,.89,1.],
                              [1.,.987,.90,.782,.489,.182,.023,0])(b)
    r=centre+(weight-centre)*profile
    fold=.46+.54*(1.-b)**2
    rows=[]
    # radius of station, fractional depth, centreline height
    for section,h,bulge in [(0,-.16,0),(.79,-.16,0),(.96,-.15,0),
            (.994,-.12,0),(1,-.071,0),(.99,-.045,.12),(.944,-.03,.23),
            (.909,-.021,.27),(.893,-.022,.20),(.866,-.012,.27),
            (.747,.03,.42),(.408,.123,.73),(.17,.185,.88),(.058,.23,.82),
            (.0,.244,.71)]:
        w=.158+(r-.158)*section
        p=rx*w*np.sin(t)
        z=-rx*(h+.087*bulge*fold)-32.
        rows.append(np.stack([p,y+ry*w*np.cos(t),z],1))
    # Leave a true central bearing hole for the raised rose.
    _mesh(['bronze','bronze','brass','brass','brass','gold','gold','bronze',
           'brass','brass','brass','brass','brass','gold','bronze'],
           rows,(11,2,-Z),loop=True)
    radius=rx*.199
    turn((0,y,4),-Z,[(radius*.86,0),(radius*.93,4),(radius*.92,rx*.301+32),
        (radius*.99,rx*.305+32),(radius,rx*.317+32),(radius*.91,rx*.33+32)],
         'bronze',48)
    rosette((0,y,-rx*.33-28),-Z,radius*.81,'brass',8)

def lunette(reverse):
    # Raised rounded silver brooch, closed back and rolled brass edge. Set
    # into two cast sockets on the flanks. A single curved cheek, no fan caps.
    sign=1 if reverse else -1
    t=np.linspace(-pi/2,pi/2,101)
    inner=183. if reverse else 203.
    outer=260. if reverse else 303.
    u=np.cos(t)
    w=np.sin(t)
    mid=57+sign*(outer+inner)*.5*u
    half=5.+.5*(outer-inner)*u**1.47
    rows=[]
    # Belt section, as viewed edge on. The back stays clear of the
    # inclined meridian; two lips are cast into the body of the crescent.
    course=[(-1,0),(-.96,4),(-.89,6),(-.81,6),(-.77,4),(-.71,4.7),
            (-.60,6.8),(-.37,9.),(-.16,10),(0.,10.4),(.24,10),
            (.50,8),(.708,5),(.744,4),(.805,5.8),(.889,5.85),
            (.947,4),(.990,1),(1,-2),(.972,-5),(.883,-7),
            (.51,-9),(0,-10),(-.48,-9),(-.89,-7),(-.98,-4)]
    for frac,depth in course:
        z=-15-depth*(.6+1.9*u)
        rows.append(np.stack([(300+sign*frac*half)*w,mid+frac*half*u,z],1))
    palette=['brass']*5+['silver']*8+['brass']*7+['silver']*5+['brass']
    # Rotate chart from contour rows to endpoint rows. Adjacent strips
    # share the very same bearing at every course. Socket closes the tips.
    q=np.transpose(rows,(1,0,2))
    # The broad faces are never flat even where the point is drawn out.
    _mesh(np.tile(palette,(len(q)-1,1)),q,(50,9,-Z),caps=True)
    for side in [-1,1]:
        c=np.array([side*285.,57.,-15.])
        turn(c,side*X,[(11,0),(14,3),(15,5),(15,12),(17,14),
            (17,19),(16,22),(11,26),(10,30),(9,51),(11,57),(15,60),
            (15,65),(12,69),(12,94)],'brass',32)
        # Back of the pin is anchored at z=0 in the flange.
        post((side*361.,57.,-14.),Z,14,26,'bronze',20)
    # A curved index and its short plunger point toward the new register.
    r=np.array([-373.,57.,-40.])
    post(r+7*Z,-Z,12,14,'bronze',24)
    index=np.linspace(.0,.21,10)
    if reverse:
        xy=np.stack([-375+270*index,57+0*index,-44+0*index],1)
    else:xy=np.stack([-375*np.cos(index)+57*np.sin(index),57*np.cos(index)+375*np.sin(index),-44+0*index],1)
    stroke('brass',xy,Z,4.5,np.linspace(10.,5.,len(xy)),12,.39)
    post(xy[-1],Z,4.5,37,'bronze',24)

def counterweight(reverse):
    # The opposite face reverses the load direction. This is the original
    # narrative cue, not an additional floating ornament.
    end=np.array([511.,57.,-33.])
    turn((394,57,-16),X,[(17,0),(19,14),(20,20),(18,25),(15,29),(12,41),
         (11,57),(12,78),(14,83),(17,86),(17,91),(13,94),(13,117)],'brass',32)
    post((511,57,-36),Z,12,33,'bronze',28)
    d=norm(np.array([-.175,1.,0.]) if reverse else -Y)
    right=np.cross(d,Z)
    oval(end+d*12,d,right,17,13,4.,'brass')
    l=end+d*29
    u=end+d*259
    links(l,u,5,Z,3.85,'bronze')
    oval(u+d*15,d,right,15,11.,4.,'brass')
    drop(u+d*25,d,1.27)

def jewel(reverse):
    meridian(reverse)
    rays(reverse)
    lunette(reverse)
    counterweight(reverse)

def install(plan, place):
    # Use the current FBX manifest only as a mount schedule. Leave unrelated
    # rooms, the physics hulls and the two existing Inlay transforms intact.
    path=models.base/'寝殿制作_v0.2/U/Assets/Environment/Models/Env10.json'
    db=json.loads(path.read_text('utf-8-sig'))
    mounts={o['name']:o for o in db['objects'] if o['room']=='R01' and o['lod']==0}
    for side in ('East','West'):
        pivot=mounts['R01_A_PolarStar'+side]
        for key in ('A_PolarStar','B_BoundStar','S_Cantilever','S_MoonCradle','S_SwivelChain'):
            name='R01_'+key+side
            assert np.allclose(mounts[name]['position'],pivot['position'])
            assert np.allclose(mounts[name]['rotation'],pivot['rotation'])
            if name not in plan['retire']:plan['retire'].append(name)
        p=np.array(pivot['position'])-[0.,13.,-8.5]
        yaw=float(np.degrees(2*np.arcsin(pivot['rotation'][1])))
        place('MoonFrame',p,yaw,fix=True)
        for key in ('PolarJewel','BoundJewel'):
            place(key+('West' if side=='West' else ''),p,yaw,fix=True)

def build():
    parts.clear()
    cleat()
    write_mesh('SconceCleat',parts)
    parts.clear()
    lamp()
    write_mesh('L04',parts)
    parts.clear()
    cradle()
    bail()
    write_mesh('MoonFrame',parts)
    parts.clear()
    for code,reverse in [('PolarJewel',False),('BoundJewel',True)]:
        jewel(reverse)
        write_mesh(code,parts)
        # Explicitly reflect the West index and counterbalance. No negative
        # transform scale under the A/B transition parents.
        sign=np.array([-1,1,1])
        mirror=[(m,p*sign,n*sign,u,f[:,::-1]) for m,p,n,u,f in parts]
        write_mesh(code+'West',mirror)
        parts.clear()

if __name__=='__main__':
    build()
