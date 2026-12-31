"""F08 joinery, from the approved bookcase master. Measurements in mm.
Run on its own or as part of refine.py. Back and shelf seats stay on datum.
"""
import numpy as np
from math import sin,cos,tau,pi
from carving import tile,face,norm,pin,pieces,read,write_mesh

oak,dark,fruit,honey='walnut','umber','pear','amber'


def facet(m,points,direction,cross,axis,seed=.03):
    p=np.array(points,dtype=float)/1000
    # U follows the board grain even on returned arrises.
    u=p[:,axis]
    v=p[:,cross]+(.58*p[:,2] if 2 not in (cross,axis) else 0.)
    face(m,p,direction,np.column_stack([16+u*.65+seed,v*1.17+seed]))


def member(axis,lo,hi,profile,back,seed=0.):
    """A board including the moulded face, sides and end grain.
    Cross-section is traversed from left to right (bottom to top on a rail).
    """
    other=1-axis
    def pt(t,x,h):
        return (t,x,-h) if axis==0 else (x,t,-h)
    for a,b in zip(profile,profile[1:]):
        x,h,_=a
        X,H,m=b
        assert X>x and min(h,H)>back
        normal=np.zeros(3)
        normal[other]=h-H
        normal[2]=x-X
        facet(m,[pt(lo,x,h),pt(hi,x,h),pt(hi,X,H),pt(lo,X,H)],norm(normal),other,axis,seed)
        for t,s in [(lo,-1),(hi,1)]:
            facet(oak,[pt(t,x,h),pt(t,x,back),pt(t,X,back),pt(t,X,H)],s*np.eye(3)[axis],other,2,seed)
    for (a,h,_),s in [(profile[0],-1),(profile[-1],1)]:
        facet(oak,[pt(lo,a,back),pt(hi,a,back),pt(hi,a,h),pt(lo,a,h)],s*np.eye(3)[other],2,axis,seed)
    a,b=profile[0][0],profile[-1][0]
    facet(oak,[pt(lo,a,back),pt(hi,a,back),pt(hi,b,back),pt(lo,b,back)],[0,0,1],other,axis,seed)


def panel():
    # Core, from the central carved seed out to the mitred panel moulding.
    # There is no second disc, or flat panel hidden behind the wood inlay.
    tile(0,.451,-.210,.200,fruit,honey,1.,3)
    for i in range(4):
        a=i*pi/2
        u,v=cos(a),sin(a)
        axis=i%2
        def p(r,h,t):
            return [u*t-v*r,451+u*r+v*t,-h]
        for j in range(-18,18):
            def circle(t):
                return p(200*cos(t),210,200*sin(t))
            def base(t):
                return p(222,210,222*np.tan(t))
            t=j*tau/144
            q=t+tau/144
            facet(oak,[circle(t),circle(q),base(q),base(t)],(0,0,-1),0,1,.35)
        profile=[(222,210,oak),(224,210,dark),(226,210,fruit),(229,210,oak),
                 (232,209,dark),(235,209.6,oak),(239,211,oak),(242,214,oak),
                 (245,218,oak),(247,219,oak),(248.6,219.3,honey),(250.4,219.3,fruit),
                 (252,218.8,honey),(253,218,oak),(254,216,dark),(257,216,dark),
                 (261.5,219,oak),(264,219,oak)]
        for (r,h,_),(R,H,m) in zip(profile,profile[1:]):
            normal=norm(np.array([-v*(h-H),u*(h-H),r-R]))
            facet(m,[p(r,h,-r),p(r,h,r),p(R,H,R),p(R,H,-R)],normal,1-axis,axis,.137*i)
        facet(oak,[p(264,183,-264),p(264,183,264),p(264,219,264),p(264,219,-264)],(-v,u,0),2,axis)
    facet(oak,[(-264,187,-183),(264,187,-183),(264,715,-183),(-264,715,-183)],(0,0,1),0,1)
    # Two full height stiles, the rails terminate on their mortise shoulders.
    for axis,lo,hi,ranges in [(1,143,759,[(-338,-264),(264,338)]),
                              (0,-264,264,[(143,187),(715,759)])]:
        for a,b in ranges:
            member(axis,lo,hi,[(a,218,oak),(a+.5,219.8,oak),(a+1.5,220.8,oak),
                               (a+3,221,oak),(b-3,221,oak),(b-1.5,220.8,oak),
                               (b-.5,219.8,oak),(b,218,oak)],181,.04+a*.002)
    for x in (-320,320):
        for y in (165,737):
            pin(dark,[x/1000,y/1000,-.220],[x/1000,y/1000,-.2214],.0044,18,.004)


def hardware():
    # Riveted bosses and a pivot between projecting lugs. The bail thickens
    # at the grip and narrows to the two forged returns at the spindle.
    cx=-.301
    cy=.491
    def boss(x,y,r):
        for a,b,m,u,v in [(220,222,'bronze',1,1),(222,223,'bronze',1,.94),
                           (223,224,'bronze',.94,.76),(224,225,'bronze',.76,.68),
                           (225,226,'bronze',.68,.43)]:
            pin(m,[x,y,-a*.001],[x,y,-b*.001],r*u,24,r*v)
    for s in [-1,1]:
        x=cx+s*.023
        boss(x,cy,.012)
        pin('bronze',[x,cy,-.225],[x,cy,-.238],.0049,14,.006)
        for a,b,r,q in [(0,.003,.006,.006),(.003,.005,.006,.004),(.005,.006,.004,.002)]:
            pin('bronze',[cx+s*(.026+a),cy,-.238],[cx+s*(.026+b),cy,-.238],r,16,q)
        pin('bronze',[cx+s*.012,cy,-.238],[cx+s*.025,cy,-.238],.0063,18)
    pin('bronze',[cx-.026,cy,-.238],[cx+.026,cy,-.238],.0038,18)
    def point(t):
        return np.array([cx-.015*cos(t)-.012*cos(t)*sin(t)**2*2,cy-.064*sin(t)**2,-.238-.004*sin(t)**2])
    loops=[]
    for t in np.linspace(0,pi,57):
        v=point(t)
        d=norm(point(min(t+.001,pi))-point(max(t-.001,0.)))
        n=norm(np.cross(d,[0,0,1]))
        b=np.cross(n,d)
        radius=.0036+.0016*sin(t)**11+.0018*np.exp(-((sin(t)-.84)/.057)**2)
        for a in np.arange(12)*tau/12:
            normal=n*cos(a)+b*sin(a)
            loops.append((v+radius*normal,normal,(t*.64,a/tau)))
    p,n,uv=map(np.array,zip(*loops))
    k=np.arange(len(p)-12);j=k+1-12*(k%12==11)
    idx=np.vstack([np.column_stack([k,j,k+12]),np.column_stack([k+12,j,j+12])])
    if np.dot(np.cross(p[1]-p[0],p[12]-p[0]),n[0])<0:idx=idx[:,::-1]
    pieces.append(('bronze',p,n,uv,idx))
    # Two rebated, short pin hinges on the reveal.
    for y in (.248,.654):
        for a,b,r,q in [(-38,-33,3,5),(-33,-30,5,5),(-30,-10,4,4),(-10,10,4.3,4.3),
                        (10,30,4,4),(30,33,5,5),(33,38,5,3)]:
            pin('bronze',[.339,y+a*.001,-.222],[.339,y+b*.001,-.222],r*.001,16,q*.001)
        for a,b in [(321,339),(339,350)]:
            d=221 if a==321 else 231
            pin('bronze',[a*.001,y,-.222],[b*.001,y,-d*.001],.003,14)


def frame():
    profile=[(340.5,223,oak),(341,226,oak),(342,227,oak),(344,228,oak),(349,228,oak),
             (351,230,oak),(354,236,oak),(358,239,oak),(361,239,honey),(362,237,dark),
             (363,237,dark),(364,239,oak),(366.5,241,oak),(369,242.5,oak),
             (371,242.5,fruit),(373,242.5,oak),(376,240.7,oak),(380,240,oak)]
    profile+=[(768-a,h,m) for (a,h,_),(_,_,m) in zip(profile[-2::-1],profile[:0:-1])]
    for s in (-1,1):
        pts=profile if s==1 else [(-a,h,profile[min(i+1,len(profile)-1)][2])
                                   for i,(a,h,_) in reversed(list(enumerate(profile)))]
        for lo,hi in [(141,761),(826,3130)]:
            member(1,lo,hi,pts,189,.12*s)
    for k in range(5):
        y=1194+384*k
        member(0,-340.5,340.5,[(y+a,h,m) for a,h,m in
            [(3,214.1,oak),(6,216,dark),(8,216.3,oak),(9,217,oak),(11,220,oak),
             (13,221,oak),(14,221.2,honey),(15.6,221.2,fruit),(17,221,honey),
             (20,219.5,oak),(23,215.8,oak),(25,216,oak),(29,216,oak)]],213.3,.18*k)
    for y,z,w in [(776,237,429),(3172,227,423),(91,225.6,414)]:
        member(0,-w,w,[(a+y,z+h,m) for a,h,m in
           [(0,.2,oak),(2,1,dark),(4,1,dark),(8,1.8,oak),(12,4.8,oak),(16,7.5,oak),
            (20,8.3,oak),(23,8.3,honey),(25,8.3,fruit),(26.5,8,oak),
            (29,6,oak),(30,4,dark),(32,4,dark),(34,5,oak),(36,5,oak)]],z-.5,y*.001)


def bookcase():
    parts=list(read('F08'))
    assert len(parts)==43 and not pieces
    # Keep reference shelf seats, carcass, plinth, cap and back. The old
    # ornament, applied posts and thick medallion are replaced in full.
    body=[]
    for i in [0,1,2,3,4,30,31,32,33,34,35,36,37,40]:
        m,p,n,u,t=parts[i]
        axis=1 if i in (30,31,40) else 0
        # Separate end-grain UV charts. A single front projection otherwise
        # reduces both ends of every shelf board to a line, even in close-up.
        dominant=np.abs(n[t].mean(1)).argmax(1)
        for direction in np.unique(dominant):
            along=axis if direction!=axis else 2
            across=3-along-direction
            ids,indices=np.unique(t[dominant==direction],return_inverse=True)
            uv=np.column_stack([16+p[ids,along]*.65+.19*i,p[ids,across]*1.17+.07*i])
            body.append((m,p[ids],n[ids],uv,indices.reshape(-1,3)))
    panel()
    hardware()
    frame()
    write_mesh('F08',body+pieces)
    pieces.clear()


if __name__=='__main__':
    bookcase()

