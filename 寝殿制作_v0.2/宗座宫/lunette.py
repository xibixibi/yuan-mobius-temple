"""Carved blind lunettes for the south portal, chamber service doors and leaves.
All stations lie on a single rising face, including the shell returns and
the pearwood string. No round stock or free-ended battens. Metres, Y up.
"""
import numpy as np
from models import norm
from shell import pieces, quad

dark, pale, stock, boxwood = 'umber', 'pear', 'ArtWoodWalnut', 'walnut'


def shellfield(*, front, shape, origin, offset, face, relief, ribs, rim, centre):
    """Intersect every ray with the same two ellipse segments as the reveal.

    origin is the centre of the half-rosette on the rail. shape gives the
    ellipse half-axes and lateral and vertical offset of the spring. Using
    inward-set ellipses instead of scaled chords keeps the shoulder and apex
    beads equally wide and leaves a real mitre where the two arches meet.
    """
    x0,y0 = origin
    rx,ry,s,h = shape
    miniature = offset == 0
    side = not s and not miniature
    count = ribs * (8 if miniature else 14)
    theta = np.linspace(0.,np.pi,count+1)
    # Wider central scallop, slightly narrower ones approaching the spring.
    a = theta - (.048 if s else .023)*np.sin(2*theta)
    x,y = np.cos(a),np.sin(a)
    x[count//2]=0.;y[0]=y[-1]=0.
    def reach(inset):
        w,b = 1/(rx-inset)**2,1/(ry-inset)**2
        A = w*x*x+b*y*y
        B = w*s*abs(x)+b*h*y
        C = w*s*s+b*h*h-1.
        return (np.sqrt(B*B-A*C)-B)/A
    limit = reach(rim)
    # Round the head of the middle scallop below the pointed join. Only the
    # moulding meets in a mitre; there is no seam down the carved field.
    w,b=rx-rim,ry-rim
    tangency=(b/w)**2*s*limit[count//2]/(limit[count//2]+h)
    lip_limit=limit-.05*tangency*np.maximum(0.,1.-abs(x)/.1)**2
    rows=[]; surface=[]; cuts=[]
    def station(r,d,m,uv='block'):
        v=np.stack([x*r,y*r,np.broadcast_to(face+d*relief,a.shape)],1)
        if rows:
            assert np.all((v[:,:2]**2).sum(1)>(rows[-1][:,:2]**2).sum(1))
        rows.append(v)
        surface.append(m);cuts.append(uv)
    if miniature:
        # Fully housed beneath the urn's carved flower at the spring.
        station(centre,.07,stock)
    else:
        # A demi-rosette cut into the solid boss. The inner moulding, seed
        # and shallow leaves all die into the same transverse rail.
        leaves=np.sin(theta*(7 if s else 5))**2
        station(0.,.98,pale)
        for t,d,m in [(.106,.94,pale),(.177,.76,pale),(.206,.61,stock),
                      (.26,.6,stock),(.33,.63+.115*leaves,boxwood),
                      (.55,.58+.317*leaves,boxwood),(.667,.51+.268*leaves,boxwood),
                      (.737,.435+.102*leaves,boxwood),(.776,.38,stock),
                      (.797,.47,dark),(.82,.66,stock),(.86,.731,boxwood),
                      (.89,.731,pale),(.933,.61,boxwood),(.967,.305,stock),
                      (.984,.134,dark),(1.,.11,dark)]:
            station(t*centre,d,m,'block' if t<.78 else 'boss')

    # Broad lobes with a shallow central gouge. The cut rolls over to a
    # scalloped arris before settling into the flat at the outer bead.
    lobe=np.abs(np.sin(theta*ribs))
    lip=.879+.089*lobe**.85
    flutes=lobe**1.26-.237*lobe**14
    if miniature:
        treads=[(.078,.09,.19),(.333,.17,.39),(.77,.27,.65),(.935,.26,.68),
                (.977,.196,.47),(1.,.08,.065)]
    else:
        treads=[(.033,.1,.085),(.104,.122,.183),(.3,.142,.31),(.62,.21,.495),
                (.794,.235,.603),(.895,.235,.652),(.956,.202,.632),(.984,.149,.42),
                (.995,.095,.216),(1.,.07,.064)]
    for t,v,d in treads:
        station(centre+(lip_limit-centre)*lip*t,v+d*flutes,pale if miniature else boxwood)
    station(centre+(lip_limit-centre)*(lip+.012),.041,stock)
    station(limit,.042,stock)

    # Cut the side-door wreath from a continuous narrow annulus. Pairs
    # share a centre vein recessed into the ground, with a turn at the crown.
    if side:
        p=theta/np.pi
        span=np.minimum(p,1-p)*14
        for j in range(-6,7):
            u=j/6
            t=span-.55*abs(u)
            blade=np.maximum(0.,1.-((np.mod(t+.35,1.)-.5)/.37)**2)
            leaf=blade**.85*np.sin(np.pi*abs(u))**.93
            d=.103+.462*leaf+.174*np.exp(-u*u*43)
            station(reach(rim-.003-(u+1)*.046),d,stock if abs(j)>5 else boxwood,'ring')
        rim-=.098

    # Stepped cove, one inset thread, and a rounded margin bedded in stone.
    profile=[(.04,.081,dark),(.10,.312,stock),(.166,.428,boxwood),(.222,.455,boxwood),
             (.284,.384,boxwood),(.329,.255,stock),(.409,.186,stock),
             (.495,.293,boxwood),(.535,.393,boxwood),(.586,.414,pale),
             (.65,.422,stock),(.704,.511,stock),(.769,.674,stock),
             (.833,.734,stock),(.905,.732,stock),(.946,.67,stock),(1.,.43,stock)]
    if miniature:
        profile=[(.05,.11,dark),(.17,.59,stock),(.323,.73,boxwood),(.464,.75,pale),
                 (.542,.66,stock),(.629,.34,stock),(.814,.42,stock),(.91,.368,stock),(1.,.11,stock)]
    for u,d,m in profile:
        station(reach(rim*(1-u)),d,m,'ring')
    points=np.stack(rows)
    # The two halves share points, but not the normals across the high mitre.
    # Average unit tangents to give narrow beads equal weight on both sides.
    dv=norm(np.diff(points,axis=0))
    rv=np.concatenate([dv[:1],norm(dv[:-1]+dv[1:]),dv[-1:]])
    half=count//2
    for lo,hi in [(0,half),(half,count)]:
        P=points[:,lo:hi+1]
        da=norm(np.diff(P,axis=1))
        av=np.concatenate([da[:,:1],norm(da[:,:-1]+da[:,1:]),da[:,-1:]],axis=1)
        centre_index=0 if lo else -1
        for j,cut in enumerate(cuts):
            if not s or cut!='ring':av[j,centre_index]=[-1.,0.,0.]
        N=norm(np.cross(rv[:,lo:hi+1],av))
        if not miniature:N[0]=[0.,0.,1.]
        N[:,:,2]*=front
        V=P*[1.,1.,front]+[x0,y0,0.]
        # Sensible grain direction even at the mitre. The field is cut from
        # matched upright slabs. The arch mouldings run along the curved bed.
        U=np.stack([P[:,:,1]*.65+16.137,abs(P[:,:,0])*1.17+.354],2)
        L=np.linalg.norm(np.diff(P[-1,:,:2],axis=0),axis=-1)
        along=np.r_[0.,L.cumsum()]*.65+16.329
        across=np.linalg.norm(P[:,:,:2],axis=2)-np.linalg.norm(P[-1:,:,:2],axis=2)
        W=np.stack([np.broadcast_to(along,across.shape),.472+across*1.17],2)
        B=np.stack([np.broadcast_to(a[lo:hi+1]*centre*.65+16.326,across.shape),
                    .127+np.linalg.norm(P[:,:,:2],axis=2)*1.17],2)
        vtx=np.arange(half)
        width=half+1
        tris=np.concatenate([np.stack([vtx,vtx+width,vtx+width+1],axis=1),
                             np.stack([vtx,vtx+width+1,vtx+1],axis=1)])
        i=1
        while i<len(V):
            j=i+1
            while j<len(V) and surface[j]==surface[i] and cuts[j]==cuts[i]:j+=1
            F=np.concatenate([tris+width*k for k in range(j-i)])
            if i==1 and not miniature:F=np.delete(F,np.s_[half:2*half],axis=0)
            if front<0:F=F[:,::-1]
            UV={'block':U,'ring':W,'boss':B}[cuts[i]]
            pieces.append((surface[i],V[i-1:j].reshape(-1,3),N[i-1:j].reshape(-1,3),
                           UV[i-1:j].reshape(-1,2),F))
            i=j
    # Return the half-shell's lower edge. In a tympanum this is the precise
    # top footprint of the transom. On a small panel it turns into the bed.
    edge=np.concatenate([points[::-1,-1],points[1:,0] if not miniature else points[:,0]])
    depth=face+1.047*relief
    for a,b in zip(edge,edge[1:]):
        xa,_,za=a;xb,_,zb=b
        v=[(xa+x0,y0,front*za),(xb+x0,y0,front*zb),(xb+x0,y0,front*depth),(xa+x0,y0,front*depth)]
        uv=[(16.26+.65*u,1.17*v+.68) for u,v in [(xa,za),(xb,zb),(xb,depth),(xa,depth)]]
        quad(stock,v,(0,1,0),uv)
    if miniature:
        # Return the actual outline of the scallop to the face of the panel.
        backing=-.00075
        for u,v in zip(points[-1],points[-1,1:]):
            normal=norm(np.array([v[1]-u[1],u[0]-v[0],0.]))
            quad(stock,[(x0+xp,y0+yp,d*front) for xp,yp,d in (u,v,(*v[:2],backing),(*u[:2],backing))],normal,
                 [(16.25+.65*t,1.17*d+.5) for t,d in [(u[0],u[2]),(v[0],v[2]),(v[0],backing),(u[0],backing)]])
        # A single mitred abacus stops the scallop and beds the two capitals.
        # The rail returns into the niche, hiding the exposed end grain.
        rows=[(0.,rx,depth,stock),(.002,rx+.002,depth+.001,stock),
              (.005,rx+.012,depth+.002,boxwood),(.009,rx+.026,depth+.002,boxwood),
              (.012,rx+.025,depth-.001,pale),(.017,rx+.023,depth-.0025,stock),
              (.023,rx+.024,depth-.001,stock),(.026,rx+.023,depth-.002,stock)]
        for (p,w,u,_),(q,k,v,m) in zip(rows,rows[1:]):
            yp,yq=y0-p,y0-q
            coords=[(-w,yp,u),(w,yp,u),(k,yq,v),(-k,yq,v)]
            quad(m,[(x+x0,y,z*front) for x,y,z in coords],norm(np.array([0.,v-u,(q-p)*front])),
                 [(16.28+x*.65,1.17*y+.11) for x,y,z in coords])
            for sg in (-1,1):
                cut=[(w,yp,u),(k,yq,v),(k,yq,backing),(w,yp,backing)]
                quad(m,[(x0+sg*x,y,z*front) for x,y,z in cut],norm(np.array([sg*(q-p),k-w,0.])),
                     [(16.28+z*.65,1.17*y+.11) for x,y,z in cut])
        quad(stock,[(x0+x,yq,z*front) for x,z in [(-k,v),(k,v),(k,backing),(-k,backing)]],(0,-1,0),
             [(16.28+x*.65,1.17*z+.11) for x,z in [(-k,v),(k,v),(k,backing),(-k,backing)]])
        return
    # Roll the upper and lower edges of the rail. The underside clears the
    # moving doors even where the astragal rounds out closest to the sill.
    def endx(y):
        return rx*np.sqrt(1-((h+y-y0)/ry)**2)-s
    # Crown of the moving pair is 2.580 m. Leave 1.6 mm above it, including
    # above the meeting stile when viewed along the depth of the reveal.
    scale=.836 if side else (y0-2.5816)/.064
    rail=[(0,depth,stock),(.002,depth+.002*scale,stock),(.006,depth+.003*scale,stock),
          (.01,depth+.002*scale,stock),(.014,depth-.002*scale,stock),
          (.017,depth-.003*scale,boxwood),(.021,depth-.003*scale,pale),
          (.024,depth-.006*scale,stock),(.029,depth-.009*scale,stock),
          (.051,depth-.009*scale,stock),(.058,depth-.012*scale,stock),
          (.061,depth-.015*scale,stock),(.064,depth-.024*scale,dark)]
    if side:rail.append((.067,face-.004,dark))
    else:rail.append((.064,0,stock))
    run=0.
    for (p,u,_),(q,v,m) in zip(rail,rail[1:]):
        yp,yq=y0-scale*p,y0-scale*q
        X,T=endx(yp),endx(yq)
        coords=[(-X,yp,u),(X,yp,u),(T,yq,v),(-T,yq,v)]
        stop=run+np.hypot(yp-yq,u-v)
        quad(m,[(x,y,z*front) for x,y,z in coords],norm(np.array([0.,v-u,(yp-yq)*front])),
             [(16.461+x*.65,1.17*t+.11) for x,t in [(-X,run),(X,run),(T,stop),(-T,stop)]])
        run=stop


def ogive():
    rx=1.321
    ry=1./np.sqrt(1-(.29/rx)**2)
    for f in (1,-1):
        shellfield(front=f,shape=(rx+.004,ry+.004,.29,.251),origin=(0.,2.651),
                   offset=.004,face=.042,relief=.045,ribs=13,rim=.112,centre=.178)


def service_head():
    shellfield(front=-1,shape=(.597,.597,0.,.024),origin=(0.,2.081),
               offset=.004,face=.097,relief=.029,ribs=11,rim=.165,centre=.122)


def conch(x,y,r,z):
    shellfield(front=-1,shape=(r*1.11,r*1.11,0.,0.),origin=(x,y),
               offset=0,face=-z+.0011,relief=.012,ribs=9,rim=.11*r,centre=.028)
