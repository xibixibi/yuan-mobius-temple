"""Arc-length joinery, R01. A positive cut height projects into the room.
Each rail has a continuous section. The cusp is the edge of a depressed field.
Material changes are shared edges, including the stringing at the mitres."""
import numpy as np
from math import pi,sin,cos,radians,ceil
from models import norm
from shell import pieces,write
R=7.44
N='walnut'; D='umber'; L='pear'; B='ArtWoodWalnut'
def sheet(mat,p,uv=None,grain=1,soft=True,prefer=None):
    p=np.asarray(p,float)
    x,y,z=p.transpose(2,0,1)
    if uv is None:
        u,v=(x,y) if grain==0 else (y,x)
        uv=np.stack([16+.65*u+shift,1.17*v+.3*shift],-1)
    if curved:
        a=x/R; r=R-z
        p=np.stack([np.sin(a)*r,y,np.cos(a)*r],-1)
    else:p=p*[1.,1.,-1.]
    m,n=p.shape[:2]
    f=np.arange(m*n).reshape(m,n)[:-1,:-1].reshape(-1,1)
    tri=np.vstack([f+[0,1,n],f+[n,1,n+1]])
    v=p.reshape(-1,3)
    t=v[tri]
    normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    keep=(normals**2).sum(1)>2.e-21
    tri=tri[keep];normals=normals[keep]
    if not len(tri):return
    if prefer is not None and np.sum(normals*prefer)<0:tri=tri[:,::-1];normals=-normals
    pts=np.zeros_like(v)
    for i in range(3):np.add.at(pts,tri[:,i],norm(normals))
    if soft and np.max(np.abs(p[0,0]-p[0,-1]))<1.e-7 and n>4:
        pts[::n]+=pts[n-1::n];pts[n-1::n]=pts[::n]
    ns=norm(pts)
    bad=(ns[tri].mean(1)*normals).sum(1)<=0
    if bad.any():
        v1=v[tri[bad]].reshape(-1,3);u1=np.asarray(uv).reshape(-1,2)[tri[bad]].reshape(-1,2)
        pieces.append((mat,v1,np.repeat(norm(normals[bad]),3,0),u1,np.arange(len(v1)).reshape(-1,3)))
        tri=tri[~bad]
    if len(tri):
        used,remap=np.unique(tri,return_inverse=True)
        pieces.append((mat,v[used],ns[used],np.asarray(uv).reshape(-1,2)[used],remap.reshape(-1,3)))

curved=True;shift=0.
def rows(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),-1)
def span(a,b,steps=None):
    return np.linspace(a,b,steps+1 if steps else max(2,1+ceil(abs(b-a)/.091)))
def rail(x0,x1,section,across=True):
    axis=span(x0,x1) if across else np.array([x0,x1])
    length=0
    for (a,b,_),(c,d,m) in zip(section,section[1:]):
        q=rows(axis,[[a],[c]],[[b],[d]]) if across else rows([[c],[a]],axis,[[d],[b]])
        ds=np.hypot(a-c,b-d)
        u=rows(16+shift+.65*axis,1.17*np.array([[length],[length+ds]])+shift*.31,0)[:,:,:2]
        # In this coordinate system +z is toward the eye before the bend.
        sheet(m,q[:,::-1],u[:,::-1])
        length+=ds
def edging(x,y,w,h,profile):
    # Return moulding on a 45 degree mitre, no corner blocks or overlapping rails.
    for s in [-1,1]:
        for vertical in [0,1]:
            r=b=None
            for inset,z,mat in profile:
                t=np.linspace(-1,1,2 if vertical else ceil(2*w/.09)+1)
                r=rows(x+s*(w-inset),y+t*(h-inset),z) if vertical else rows(x+t*(w-inset),y+s*(h-inset),z)
                if b is not None:
                    sheet(mat,[b,r] if (s==1)^bool(vertical) else [r,b],grain=vertical)
                b=r

def boss(x,y,r,variant=0,base=.006):
    # The field rises by less than 12 mm. Fluted petals, pearwood centre,
    # pinched ribs in the leaves. All annuli meet on a single boundary.
    t=np.linspace(0,2*pi,113)
    d=np.cos(8*t+variant*pi)
    alt=np.cos(4*t+variant*pi*.5)
    rr=.835+.096*d+.04*alt
    def ring(f,h):return rows(x+r*np.cos(t)*f,y+r*np.sin(t)*f,r*(h-.024)+base)
    a=ring(1.,.020)
    for f,h,mat in [(.98,.041,D),(.942,.048,L),(.912,.025,D),(.896,.012,N),
         (.69*rr+.203,.025,N),(.89*rr,.057+.018*d,B),
         (.75*rr,.076+.046*d+.018*alt,N),(.59*rr,.078+.047*d+.02*alt,N),(.457*rr,.063+.036*d,N),
         (.265,.048+.014*d,B),(.207,.045,D),(.179,.077,L),(.13,.112,L),(.055,.129,L),(0.,.131,L)]:
        b=ring(f,h)
        sheet(mat,[b,a])
        a=b

def medallion(x,y,w,h,alt=False,base=.001,small=False):
    # Veneer is bedded into the field, with a narrow boxwood key line.
    # An octagonal outside and a scalloped inside share the entire rim.
    t=np.linspace(0,2*pi,49 if small else 65)
    c=np.cos(t);s=np.sin(t)
    octagon=1/(np.maximum(abs(c),abs(s))+.41421356*np.minimum(abs(c),abs(s)))
    diamond=1/(abs(s)+abs(c))
    outline=(.07*octagon+.93*diamond) if alt else octagon
    v=outline
    def edge(q,z):return rows(x+w*q*c,y+h*q*s,base+z)
    ring=edge(v,-.0006)
    for f,z,m in [(1,.00046,D),(.98,.001,D),(.966,.001,L),(.948,.00065,D),
                  (.915,.00065,B),(.887,.00081,N),(.878,.00081,L),(.862,.00055,D),(.854,-.00065,D)]:
        cur=edge(f*v,z)
        sheet(m,[cur,ring]);ring=cur
    # Four mirror-cut leaves drawn together at one lozenge of heartwood.
    for k in range(4):
        a=k*pi/2
        t=np.linspace(0,1,13)
        taper=(np.sin(pi*t)**1.15)*(.105 if alt else .168)
        spine=.038*np.sin(pi*t)
        def cut(f,depth):
            u=.009+.71*t
            v=taper*f+spine
            return rows(x+w*(u*cos(a)-v*sin(a)),y+h*(u*sin(a)+v*cos(a)),
                        base-.00046+np.sin(pi*t)**.43*depth)
        last=cut(-1,0)
        for f,z,m in [(-.76,.0013,D),(-.16,.003,B),(-.045,.0044,N),(.01,.0037,L),
                      (.105,.0022,D),(.7,.0028,'pear' if not alt else N),(1.,0,D)]:
            q=cut(f,z);sheet(m,[q,last]);last=q

def tree(x,w):
    # The palm motif remains centred in the wide north and west bays.
    for s in [-1,1]:
        def stripe(x,y,b,z,mat,prev):
            q=rows(x,y+b,z)
            if prev is not None:sheet(mat,[q,prev] if s==1 else [prev,q])
            return q
        t=np.linspace(0,1,41)
        a=x+s*t*w*.875; b=.881+.243*t+.066*np.sin(t*4.65)
        last=None
        for delta,z,m in [(-.014,0,D),(-.011,.0021,D),(-.004,.0034,B),(0,.0038,L),(.006,.0027,N),(.011,.0,D)]:
            last=stripe(a,b,delta*(1-.76*t),z,m,last)
        for j,r in enumerate([.14,.31,.502,.683,.829]):
            for k in [-1,1]:
                root=x+s*r*w*.875
                y=.881+.243*r+.066*sin(r*4.65)
                t=np.linspace(0,1,13)
                alpha=(.2+.085*j)*k+.17
                u=.164*t*(1-.045*j)
                bend=np.sin(pi*t)
                last=None
                for f,z,m in [(-1.,0,D),(-.79,.0025,B),(-.16,.0044,N),(0,.0047,L),
                              (.115,.0026,D),(.75,.0029,B),(1.,0,D)]:
                    v=k*(.08*t+.009*bend)+.022*f*bend
                    q=rows(root+s*(u*cos(alpha)-v*sin(alpha)),y+v*cos(alpha)+u*sin(alpha),z*bend**.39)
                    if last is not None:sheet(m,[q,last] if s==1 else [last,q])
                    last=q
    boss(x,1.21,.099,1,.001)

def arch(x,w):
    # Cut a pair of cusped arches from one walnut panel. Nested cross sections
    # follow the spring line and die into the lower rail without butt-ended strips.
    y0=.658; y1=1.432
    t=np.linspace(0,1,49)
    f=np.sin(.5*pi*t)**2
    rise=np.sqrt(np.maximum(0.,1-f*f))
    def path(sign,off):
        a=abs(off)
        outer=1.025+(.367-a*1.07)*(rise*(1.07-.07*rise)-.094*f*(1-f))
        return x+sign*(w-.016-a)*f,outer
    for s in [-1,1]:
        def layer(m,a,b):sheet(m,[a,b] if s<0 else [b,a])
        # Border at the rail, the cove, a narrow light fillet and the ogee.
        X,U=path(s,0)
        edge=rows(X,U,.001)
        layer(B,edge,rows(X,y1,.001))
        old=edge
        for off,z,material in [(.003,.003,N),(.006,.0075,N),(.008,.008,L),(.010,.007,B),(.013,.0035,B),(.017,.002,D),(.019,.002,N),(.021,.004,N),(.026,.006,N)]:
            X,U=path(s,off)
            nxt=rows(X,U,z)
            layer(material,nxt,old)
            old=nxt
        # Two lancets share a short central pendant. Stop it on a rounded nose.
        def cusp(f):
            return 1.025+.119*np.sqrt(np.maximum(0,1-(f*2-1)**2))-.123*np.exp(-((f/.185)**1.42))
        v0=np.sin(pi*t/2)**2
        l=cusp(v0)
        vert=1.025
        for off,h,m in [(0,.006,N),(.003,.008,N),(.006,.009,L),(.008,.007,B),(.012,.002,B),(.018,-.002,D),(.022,-.003,N)]:
            # Offset the pointed cusp horizontally as it drops.
            v=v0*(w-.042-off)
            line=l-off*(1-v0**8)*(.92+.65*np.exp(-v0/.14))
            b=rows(x+s*v,line,h)
            if off==0:layer(N,b,old)
            else:layer(m,b,last)
            last=b
        layer(B,rows(x+s*v,y0,-.003),last)
        # A stopped cut at the bottom leaves the field housed behind the sill.
        rim=rows(x+s*v,y0,.001)
        seat=rows(x+s*v,y0,-.003)
        sheet(N,[seat,rim],prefer=[0,1,0])
        # Stiles inside the tracery are cut from the same section as the arch.
        for off,z,m in [(0,.001,B),(.003,.003,N),(.006,.0075,N),(.008,.008,L),(.010,.007,B),(.013,.0035,B),(.017,.002,D),(.019,.002,N),(.021,.004,N),(.026,.006,N),(.029,.008,N),(.032,.009,L),(.034,.007,B),(.038,.002,B),(.044,-.002,D),(.048,-.003,N)]:
            b=rows(x+s*(w-.016-off),[y0,vert],z)
            if off:layer(m,a,b)
            a=b
        # Outer margin at the frame.
        a=rows(x+s*(w-.016),[y0,vert],.001)
        b=rows(x+s*w,[y0,vert],.001)
        layer(B,b,a)
        layer(B,rows(x+s*w,[vert,y1],.001),rows(x+s*(w-.016),[vert,y1],.001))
    boss(x,1.254,.077)

def panel(x0,x1,style):
    global shift
    shift=(abs(x0*11.3145)+.71)%2.899
    x=(x0+x1)/2; w=(x1-x0)/2-.095
    edging(x,1.045,w,.387,[
        (-.059,.037,N),(-.055,.04,N),(-.05,.04,N),(-.048,.037,B),
        (-.046,.032,B),(-.043,.031,B),(-.04,.031,L),(-.034,.031,N),
        (-.031,.034,N),(-.027,.035,B),(-.024,.033,B),(-.02,.025,B),
        (-.014,.019,N),(-.009,.018,N),(-.005,.014,N),(-.003,.008,N),
        (-.002,.004,D),(0,.001,D)])
    if style=='a':arch(x,w)
    else:
        sheet(B,rows(span(x-w,x+w)[::-1],[[.658],[1.432]],.001))
        if style=='c' and w>.56:tree(x,w)
        else:medallion(x,1.042,min(.238,.72*w),.283,w>.305)
def run(a,b,divs,design):
    global shift
    x0,x1=np.radians([a,b])*R
    coords=np.radians(divs)*R
    # End-grain shoulders are housed inside the full-height stiles.
    shift=(a*.17)%1.31
    rail(x0,x1,[(.478,-.074,N),(.478,.028,N),(.481,.043,D),(.496,.051,D),
        (.501,.052,N),(.505,.05,N),(.513,.042,B),(.521,.037,B),
        (.556,.037,N),(.559,.036,N),(.563,.036,L),(.568,.036,N),
        (.583,.043,N),(.597,.043,N),(.603,.037,N)])
    rail(x0,x1,[(1.487,.037,N),(1.493,.043,N),(1.504,.043,B),(1.515,.035,B),
        (1.531,.035,N),(1.539,.038,N),(1.546,.046,N),(1.55,.045,D),
        (1.554,.063,'stone'),(1.558,.067,'stone'),(1.57,.067,'stone'),(1.572,.067,'ArtBayVerde'),
        (1.591,.067,'ArtBayVerde'),(1.593,.067,'stone'),(1.597,.074,'stone'),
        (1.602,.081,'stone'),(1.61,.082,'stone'),(1.618,.078,'stone'),(1.62,.074,'stone'),(1.62,-.073,'stone')])
    # Full-section mortised stiles. End posts finish against masonry.
    for i,xx in enumerate(coords):
        prof=[(-.036,.037,N),(-.032,.042,N),(-.028,.043,N),(-.024,.04,B),
              (-.021,.04,B),(-.017,.044,N),(.017,.044,N),(.021,.04,N),
              (.024,.04,B),(.028,.043,B),(.032,.042,N),(.036,.037,N)]
        left,right=prof[0],prof[-1]
        if i==0:prof=[(0,-.069,N),(0,.034,N),(.004,.044,N)]+prof[6:]
        if i==len(coords)-1:prof=prof[:6]+[(-.004,.044,N),(0,.034,N),(0,-.069,N)]
        rail(.603,1.487,[(a+xx,z,m) for a,z,m in prof],False)
    for a,b,s in zip(coords,coords[1:],design):panel(a,b,s)
    # Continuous tenon backing and the rebates at the two exposed ends.
    rail(x0,x1,[(1.62,-.058,N),(.476,-.058,N)])
    for i,xx in enumerate([x0,x1]):
        for l,h in [(.478,.603),(1.487,1.62)]:
            q=rows(xx,[[l],[h]],[-.065,.034])
            sheet(N,q if i==0 else q[:,::-1])
def build(trial=False):
    # Tangencies measured from R01_Wainscot*. The portal reveal and the two
    # 19.4 degree lamp bays are left clear exactly as in the authored shell.
    runs=[([-20.83,-13.74,-6.54,6.54,11.12,16.56],'ajcja'),
          ([-20.83,-13.74,-6.54,6.54,13.74,20.83],'ajcja'),
          ([-16.56,-11.12,-6.54,6.54,13.74,20.83],'ajcja'),
          ([-20.83,-14.48,-8.02,-1.62,4.69,11.12,16.56],'jajcaj'),
          ([-16.56,-11.12,-4.69,1.62,8.02,14.48,20.83],'jacjaj'),
          ([-20.83,-15.08,-9.50],'ja')]
    for j,(divs,design) in enumerate(runs):
        if trial and j!=1:continue
        run(divs[0],divs[-1],divs,design)
        if j==5:run(9.50,20.83,[9.50,15.08,20.83],'aj')
        write('Join'+str(j))
def place_all(plan,place,trial=False):
    for i,(a,j) in enumerate([(90,0),(45,1),(0,1),(-45,1),(-90,2),(-135,3),(180,5),(135,4)]):
        if trial and i!=1:continue
        plan['retire'].append('R01_S_CurvedWainscot%02d'%(i+1))
        place('Join'+str(j),yaw=a,fix=True)
if __name__=='__main__':
    import sys
    build('--sample' in sys.argv)
