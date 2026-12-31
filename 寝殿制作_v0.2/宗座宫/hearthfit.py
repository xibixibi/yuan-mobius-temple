"""R01. Hand-cut shoulder stones and ironwork, in L12 metres. Run after
refine and faience, before layout. All original dimensions are in metres.
Local front faces -Z. Positive depths on a carving are measured outwards.
"""
import numpy as np
from math import pi, tau, sin, cos, sqrt
from models import read, norm, out
from shell import pieces, write, quad, face
from faience import rosette, hood, jade, white, red

# Sweep neighbouring courses with one boundary, so meeting colours share
# the exact same cut. No uncut substrate runs behind a shallow reveal.
def strip(m,a,b,smooth=True,uv=None,closed=True,flip=False):
    a,b=np.asarray(a,float),np.asarray(b,float)
    n=len(a)
    assert n==len(b)
    count=n if closed else n-1
    t=np.arange(count)
    j=(t+1)%n
    u,v=a[j]-a[t],b[t]-a[t]
    d=norm(np.cross(u,v))
    e=norm(np.cross(b[j]-a[j],a[t]-a[j]))
    d=norm(d+e)
    if flip:d=-d
    if smooth:
        d1=norm(np.roll(d,1,axis=0)+d)
        d2=np.roll(d1,-1,axis=0)
        if not closed:d1[0],d2[-1]=d[0],d[-1]
    else:d1=d2=d
    # split at the seam for unwrapped materials
    p=np.stack([a[t],a[j],b[j],b[t]],axis=1).reshape((-1,3))
    normals=np.stack([d1,d2,d2,d1],axis=1).reshape((-1,3))
    if uv is None:uv=p[:,:2]+p[:,2:3]*[.65,.35]
    idx=(4*t[:,None]+np.array([0,1,3,3,1,2])).reshape((-1,3))
    if flip:idx=idx[:,::-1]
    pieces.append((m,p,normals,uv,idx))

def shoulder(x,y):
    # The moulding, green fillet, white border, red field and star share
    # one section cut into the block. The polished inlay is 6 mm below
    # the arris. All bearing faces are buff stone.
    a=np.linspace(0,tau,96,endpoint=False)
    uv=np.stack([np.cos(a),np.sin(a)],axis=1)
    sq=1/np.max(abs(uv),axis=1)
    def ring(r,z,square=False):
        if square:r=r*sq
        return np.column_stack((np.array([x,y])+np.asarray(r).reshape((-1,1))*uv,np.full(len(a),-z)))
    last=ring(.172,.131,True)
    def go(m,r,z,square=False):
        nonlocal last
        nxt=ring(r,z,square)
        strip(m,last,nxt,not square,flip=True)
        last=nxt
    for r,z in [(.172,.157),(.171,.161),(.168,.165),(.164,.167),(.154,.167),
                (.152,.166),(.149,.162),(.146,.161)]:
        go('stone',r,z,True)
    for m,r in [(jade,.126),(white,.119),(red,.105)]:go(m,r,.161,True)
    go(red,.102,.161)
    for m,r,z in [(white,.099,.162),('stone',.096,.165),('stone',.093,.166),
                  ('stone',.089,.166),('stone',.086,.165),('stone',.082,.161),
                  (jade,.077,.161)]:
        go(m,r,z)
    star=.052+.019*np.cos(8*a)
    go(jade,star,.161)
    go(white,star-.006,.161)
    go(red,.023,.161)
    go(white,.020,.161)
    go(jade,.017,.1625)
    go(jade,.011,.164)
    face(jade,last,[0,0,-1],last[:,:2])

def jamb(x):
    # Five round-ended, *concave* channels on one stone, including the
    # flat bearing at the iron sockets and the return into the casing.
    w=.174
    xx=[-w,-w,-w+.002,-w+.006]
    cut=[0]*len(xx)
    zz=[-.087,-.098,-.102,-.1035]
    for i in range(-2,3):
        for t in np.linspace(-pi/2,pi/2,15):
            xx.append(.061*i+.0225*sin(t))
            cut.append(.008*cos(t)**2)
            zz.append(-.1035)
    xx=np.array(xx+[w-.006,w-.002,w,w])
    cut=np.array(cut+[0]*4)
    zz=np.array(zz+[-.1035,-.102,-.098,-.087])
    prev=None
    for y,f in [(.444,0),(.467,0),(.476,.16),(.483,.48),(.49,.83),(.5,1),
                (1.406,1),(1.416,.82),(1.423,.48),(1.43,.16),(1.438,0),(1.451,0)]:
        p=np.column_stack((x+xx,np.full(len(xx),y),zz+cut*f))
        if prev is not None:strip('stone',prev,p,True,closed=False,flip=True)
        prev=p

def inlay():
    rosette(hood,0,3.992,1.015)
    for s in [-1,1]:
        shoulder(.981*s,1.761)
    # The upper frets sit flush with the flat fascia.
    for m,y,z,w,h in [(jade,2.259,-.2525,2.512,.041),(red,2.19,-.2214,2.438,.02)]:
        quad(m,[(x,y+dy,z) for x,dy in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]],(0,0,-1))
    for j in range(-12,13):
        quad(white,[(j*.1+t,2.259+v,-.25295) for t,v in [(-.028,0),(0,.014),(.028,0),(0,-.014)]],[0,0,-1])
    write('HearthRelief')

def masonry():
    from chimney import wall_z
    body=list(read('L12'))
    assert len(body)==138
    for i,(m,p,n,u,f) in enumerate(body):
        if 2<=i<=11 or 17<=i<=26 or i in (32,33) or i>=38:continue
        if 34<=i<=37:
            p=p.copy()
            p[:,2]=np.where(p[:,2]>.3,p[:,2]-.59,p[:,2])
        if i in (12,13,14,15,16,27,28,29,30,31):
            # Retain the Blender bevels. Only the hidden bearing against
            # the drum changes, ending the side return in the wall stone.
            p=p.copy()
            p[:,2]+=np.where(p[:,2]>.75,wall_z(p[:,0])-.79,0.)
        pieces.append(('kiln' if m in ['clay','leather'] else m,p,n,u,f))
    for s in [-1,1]:jamb(.981*s)
    lining()
    ash()
    write('L12')


def corners(w,d,b):
    x,y=w*.5,d*.5
    c=min(b,x*.74,y*.74)
    return np.array([(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c),(-x+c,-y),(x-c,-y)])

def rail(path,w,d,edge=.0016,m='iron',rounds=0,twist=None,ref=None):
    # Parallel transport a forged section, so the flats of a scroll remain flat.
    p=np.array(path,float)
    axis=norm(np.gradient(p,axis=0))
    if ref is None:ref=np.eye(3)[np.argmin(abs(axis).max(0))]
    A=norm(np.cross(ref,axis))
    B=np.cross(axis,A)
    t=np.linspace(0,1,len(p))
    if twist is not None:
        v=twist(t).reshape(-1,1)
        A,B=A*np.cos(v)+B*np.sin(v),B*np.cos(v)-A*np.sin(v)
    width=np.broadcast_to(w,t.shape)
    depth=np.broadcast_to(d,t.shape)
    f=np.arange(rounds)*tau/max(rounds,1)
    for i,q in enumerate(p):
        uv=np.column_stack([np.cos(f)*width[i]*.5,np.sin(f)*depth[i]*.5]) if rounds else corners(width[i],depth[i],edge)
        ring=q+uv[:,0:1]*A[i]+uv[:,1:2]*B[i]
        if i==0:face(m,ring,-axis[i],uv)
        else:strip(m,prev,ring,bool(rounds))
        prev=ring
    face(m,ring,axis[-1],uv)

def turned(x,y,z,section,m='iron',count=24,front=False):
    dirs=np.arange(count)*tau/count
    uv=np.column_stack([np.cos(dirs),np.sin(dirs)])
    a=np.array([0,0,-1]) if front else np.array([0,1,0])
    for i,(h,r) in enumerate(section):
        u,v=uv.T*r
        ring=np.column_stack([x+u,y-v,z-h+0*v]) if front else np.column_stack([x+u,y+h+0*v,z-v])
        if i==0:face(m,ring,-a,uv*r)
        else:strip(m,prev,ring)
        prev=ring
    face(m,ring,a,uv*r)

def rivet(x,y,z,r=.006):
    turned(x,y,z,[(-.003,r*.72),(0,r),(.26*r,r),(.55*r,.85*r),(.72*r,.57*r),(.78*r,.24*r)],count=24,front=True)

def billet(m,x,y,z,w,h,d,b=.003):
    # End face of a dressed ashlar, eased into the bed and rear joint.
    uv=corners(w,h,b)
    ring=lambda p,v:np.column_stack((np.array([x,y])+v,np.full(len(uv),p)))
    front=ring(z-d*.5,uv*[1-b*1.4/w,1-b*1.4/h])
    edge=ring(z-d*.5+b,uv)
    back=ring(z+d*.5,uv)
    face(m,front,[0,0,-1],front[:,:2])
    strip(m,front,edge,False)
    strip(m,edge,back,False)
    face(m,back,[0,0,1],back[:,:2])

def fence():
    # A removable low fender. Tenons at the rail junctions take peened
    # pins. Each leaf bends out of a collared pair of forged flat bars.
    for s in [-1,1]:
        x=s*.649
        # Toe and heel spread into a forged shoe.
        for d in [-1,1]:
            path=[(x,y,z*d) for z,y in [(0,.055),(.036,.054),(.064,.049),(.083,.037),(.109,.017),(.131,.013),(.144,.013)]]
            rail(path,[.049,.039,.029,.023,.017,.019,.018],[.046,.043,.04,.039,.045,.056,.058],ref=(1,0,0))
            billet('iron',x,.005,d*.132,.064,.01,.045,.003)
        billet('iron',x,.072,0,.068,.064,.069,.005)
        rail([(x,.1,0),(x,.409,0)],.035,.035,.003)
        for y in [.094,.364]:
            billet('iron',x,y,0,.057,.053,.055,.003)
            rivet(x,y,-.028,.009)
        turned(x,.383,0,[(0,.026),(.004,.029),(.011,.027),(.017,.019),(.024,.014),
            (.027,.015),(.032,.02),(.036,.024),(.039,.024),(.041,.021),
            (.046,.020),(.051,.0195),(.061,.016),(.069,.011),(.079,.002)],count=32)
    for y in [.094,.364]:
        billet('iron',0,y,0,1.255,.026,.027)
        for x in [-.487,-.324,-.162,0,.162,.324,.487]:
            rivet(x,y,-.013,.0057)
    for i in range(-3,4):
        x=.162*i
        path=[(x,y,0) for y in np.linspace(.105,.353,26)]
        rail(path,.014,.014,.0016,twist=lambda t:np.pi*.5*(1-np.cos(np.pi*t)))
        for y in [.115,.222,.343]:
            billet('iron',x,y,0,.027,.018,.024,.002)
        # Leaf-shaped scrolls springing from the same strap, forged down at tips.
        for s in [-1,1]:
            pts=[]
            for t in np.linspace(0,1,9,endpoint=False):
                pts.append([x+s*(.010+.044*t*t),.218-.071*(2*t-t*t),0])
            for t in np.linspace(0,1,31):
                a=-pi/2+tau*.89*t;r=.022*(1-.76*t)
                pts.append([x+s*(.054+r*cos(a)),.169+r*sin(a),0])
            rail(pts,np.linspace(.008,.004,len(pts)),.012,.0008,ref=(0,0,1))
    write('L11')

def dogs():
    for s in [-1,1]:
        x=.262*s
        # The billet bears on the full horizontal top flat, at 154 mm.
        billet('iron',x,.136,.003,.045,.036,.439,.003)
        for z in [-.221,.211]:
            for side in [-1,1]:
                foot=[(x+side*r,h,z) for r,h in [(0,.125),(.022,.118),(.049,.104),(.065,.084),(.074,.063),(.079,.036),(.086,.018),(.1,.011),(.116,.011)]]
                rail(foot,[.034,.032,.029,.025,.022,.02,.018,.016,.015],.036,.002)
                billet('iron',x+.107*side,.006,z,.044,.012,.048)
            billet('iron',x,.128,z,.058,.055,.049,.004)
            if z<0:rivet(x,.128,z-.024,.009)
        z=-.221
        # The two andirons are a handed pair. A tapered leaf curls
        # out of the front cheek under a peened shoulder.
        key=np.linspace(0,1,39)
        a=tau*.79*key-1.89
        rad=.069-.058*key
        coil=np.column_stack([x+s*(.075+rad*np.cos(a)),.482+rad*np.sin(a),np.full_like(a,z)])
        spoke=np.vstack([[x+s*.011,.394,z],[x+s*.023,.412,z],[x+s*.033,.418,z],[x+s*.044,.418,z],coil])
        rail(spoke,np.linspace(.018,.005,len(spoke)),np.linspace(.02,.007,len(spoke)),.0016,ref=(0,0,1))
        rail([(x,h,z) for h in [.148,.19,.388,.535,.563]],[.041,.029,.025,.028,.039],[.041,.029,.025,.028,.039],.004)
        for h in [.167,.531]:
            turned(x,h,z,[(0,.022),(.003,.027),(.008,.027),(.011,.021),(.015,.021),(.019,.024),(.023,.018)])
        turned(x,.560,z,[(0,.024),(.011,.022),(.02,.018),(.03,.019),(.037,.023),(.049,.032),(.063,.036),
            (.066,.037),(.069,.036),(.071,.033),(.074,.033),(.076,.035),
            (.080,.035),(.085,.033),(.094,.028),(.103,.019),(.116,.005)],count=36)
    pieces[:]=[('HearthCast',*q) for m,*q in pieces]
    write('L10')

def mark_iron(start, stamp):
    """Material-local tags for wear. Keep the regular iron slot and microcut."""
    for i in range(start,len(pieces)):
        mat,p,n,uv,f=pieces[i]
        assert mat=='iron'
        pieces[i]=(mat,p,n,np.column_stack([p[:,0]+stamp,p[:,1]]),f)

def poker():
    # The centre prong hangs a third tool between the two existing loads.
    # The eye bears on the prong, not on the end collar of the tool.
    x=.010
    hook=[(.087,.047),(.080,.019),(.067,-.014),(.062,-.029),
          (.0607,-.041),(.0638,-.052),(.072,-.061),(.085,-.066),(.091,-.066)]
    rail([(x,y,z) for y,z in hook],
         [.019,.017,.015,.014,.014,.014,.013,.011,.007],.014,rounds=20)
    turned(x,.087,.038,[(-.001,.014),(.006,.016),(.009,.014),(.014,.009)],front=True)
    mark_iron(0,67)
    begin=len(pieces)
    eye(x,.05580,-.041,.014)
    turned(x,.033,-.041,[(-.009,.006),(-.006,.008),(-.002,.008),(.003,.005)])
    # A turned grip with a small palm swell, swaged ferrules and a square
    # shank drawn out to a chisel point with a forged return for raking.
    profile=[(-.202,.006),(-.198,.009),(-.194,.009),(-.191,.007),
             (-.179,.006),(-.173,.009),(-.17,.011),(-.164,.011),
             (-.161,.009),(-.155,.008),(-.124,.009),(-.086,.0095),
             (-.052,.008),(-.044,.009),(-.041,.011),(-.037,.011),
             (-.034,.009),(-.028,.007),(-.020,.006),(.025,.006),(.027,.005)]
    turned(x,0,-.041,profile,count=24)
    h=np.linspace(-.704,-.20,34)
    p=np.column_stack([x+.005*np.exp(-((h+.704)/.053)**2),h,-.041+.028*(h+.20)])
    size=np.interp(h,[-.704,-.689,-.65,-.252,-.2],[.0028,.011,.014,.011,.012])
    rail(p,size,.012,.0014,twist=lambda t:pi*np.clip((t-.65)/.34,0.,1.),ref=(0,0,1))
    spur=[(0,-.635),(.008,-.631),(.016,-.621),(.020,-.612),(.021,-.604)]
    rail([(x+dx,y,-.053) for dx,y in spur],[.015,.012,.009,.006,.002],
         [.012,.012,.010,.007,.003],.0012,ref=(0,0,1))
    mark_iron(begin,66)

def rack():
    from scipy.interpolate import PchipInterpolator
    # Through-pins and rounded prongs line up with the rings of the tongs
    # and shovel in seat.settle. The webs sit against the flats of the jamb.
    for s in [-1,1]:
        x=s*.092
        # Swaged wall straps narrow to a neck before each raised nail seat.
        yy=[.001,.007,.016,.026,.037,.045,.053,.063,.074,.101,.112,.122,.130,.138,.149,.159,.168,.174]
        ww=[.007,.021,.038,.047,.043,.031,.026,.030,.044,.044,.030,.026,.031,.043,.047,.038,.021,.007]
        heights=np.linspace(yy[0],yy[-1],57)
        rail([(x,h,.064) for h in heights],PchipInterpolator(yy,ww)(heights),.015,.0025,ref=(0,0,1))
        for y in [.026,.148]:
            turned(x,y,.056,[(-.001,.013),(.001,.0155),(.004,.014),(.005,.012)],count=20,front=True)
            rivet(x,y,.0515,.010)
            turned(x,y,.063,[(-.029,.0045),(.001,.0045)],count=12,front=True)
        path=[(x,y,z) for y,z in [(.087,.049),(.08,.037),(.07,.007),(.065,-.019),
              (.0613,-.033),(.0607,-.041),(.0613,-.048),(.067,-.056),(.073,-.062),(.085,-.066),(.091,-.066)]]
        t=np.linspace(0.,10.,41)
        curve=PchipInterpolator(np.arange(11),path)(t)
        diameter=PchipInterpolator(np.arange(11),[.021,.019,.017,.015,.014,.014,.014,.014,.013,.012,.009])(t)
        rail(curve,diameter,diameter,rounds=22)
        # Peened collar and two side cheeks lock the hook into the strap.
        turned(x,.087,.058,[(-.001,.019),(.003,.021),(.007,.020),(.021,.017),
               (.023,.020),(.026,.020),(.029,.016),(.03,.01)],count=20,front=True)
        for dx in [-.021,.021]:
            rivet(x+dx,.087,.031,.0055)
    # Upset ends of the cross rail run into the rivet shoulders.
    rail([(x,.087,.043) for x in [-.138,-.13,-.12,-.103,-.081,-.068,-.05,.05,.068,.081,.103,.12,.13,.138]],
         [.011,.023,.027,.025,.025,.025,.018,.018,.025,.025,.025,.027,.023,.011],.024,.003,ref=(0,0,1))
    poker()
    write('L13')

def flame():
    # R01 is a depth-bounded participating medium, not view-aligned ribbons.
    # Dimensions and centre correspond to the object-space box in Hearth.shader.
    # Twenty-one small hot grains have their own trajectories in the same pass.
    centre=np.array([0.,.531,0.])
    half=np.array([.458,.531,.239])
    for j in range(3):
        e=np.eye(3)[(j+1)%3]*half
        f=np.eye(3)[(j+2)%3]*half
        for s in (-1,1):
            n=np.eye(3)[j]*s
            o=centre+n*half
            quad('fire',[o+e+f,o-e+f,o-e-f,o+e-f],n,[(8,0),(9,0),(9,1),(8,1)])
    rng=np.random.default_rng(112)
    for j in range(21):
        theta=np.arange(5)*tau/5
        r=rng.uniform(.0008,.0024)
        h=rng.uniform(.002,.012)
        ring=np.column_stack([r*np.sin(theta),theta*0,r*np.cos(theta)])
        for i in range(5):
            for s in (-1,1):
                a,b=ring[i],ring[(i+1)%5]
                c=np.array([.36*s*h,s*h,0])
                face('fire',[a,b,c],norm(np.cross(b-a,c-a))*s,[(j+20,0)]*3)
    write('Embers')


def bark():
    """One atlas for all three split billets, their end grain and the ash bed.
    Rectangles match HearthBarkUV. Only exposed seams carry incandescent alpha.
    """
    from scipy.ndimage import zoom, gaussian_filter
    from scipy.spatial import cKDTree
    from PIL import Image
    rgb=np.empty((2048,1024,4),np.uint8)
    relief=np.empty((2048,1024,3),np.uint8)
    rng=np.random.default_rng(3941)
    def sat(a):return np.clip(a,0,1)
    def blend(a,b,k):return a+(b-a)*sat(k)[:,:,None]
    def patch(x0,y0,W,H,log,end=False,bed=False):
        y,x=np.mgrid[0:1:complex(H),0:1:complex(W)]
        def grain(a,b):
            return zoom(rng.normal(size=(a,b)),[H/a,W/b],order=2,mode='reflect')
        grit=grain(H,W)
        fleck=grain(63,99)
        wind=grain(17,13)
        cloud=grain(5,7)
        # Longitudinal fibres bend around knots, then fragment into
        # shorter charcoal scales near the live centre of each split.
        knx,kny=[(.287,.72),(.668,.27),(.733,.658)][log]
        knot=np.hypot((x-knx)*4,y-kny)
        fibres=grain(138,22)
        wave=y+.023*cloud+.011*wind+.134*np.exp(-knot*knot*22.)
        strand=np.sin(473*wave+2.*fibres)
        if end:
            # The flat is at v=.213, the pith is slightly off centre.
            dx,dy=(x-.493+.019*log)*.907,y-.24
            angle=np.arctan2(dy,dx)
            r=np.hypot(dx,dy)+.003*fleck+.012*wind+.01*np.sin(4*angle)
            ring=np.sin(r*196+2.7*cloud+1.3*wind)
            split=np.zeros_like(x)
            for a in rng.uniform(.1,3.08,6):
                gap=abs(np.sin(angle-a)+.027*wind+.011*fleck)
                split=np.maximum(split,sat(1.09-gap*39)*sat((r-.138+.054*cloud)*7))
            pale=np.array([128.,86.,53.])
            tint=blend(pale,np.array([51.,42.,34.]),(r-.294)*3.16+.21*wind)
            tint*=(1.+.101*ring+.078*grit-.76*split+.16*cloud)[:,:,None]
            ember=.09*split*sat(.53+.35*wind)
            elev=.09*ring-.76*split+.061*grit
        else:
            x1=x+.01*cloud+.004*wind+.001*fleck
            y1=y+.012*wind+.009*cloud+.003*fleck
            nx,ny=(37,13) if bed else (17,11)
            cells=cKDTree(rng.uniform((-1,-1),(nx+1,ny+1),(round(nx*ny*1.36),2)))
            d,ind=cells.query(np.stack([nx*x1,ny*y1],-1),2)
            width=d[:,:,1]-d[:,:,0]
            edge=sat(1-width*5.3)
            fissure=sat(1-width*15.5)
            hot=sat(1.16-abs(x-.485)*2.43+.151*cloud+.11*wind)
            openSeam=sat(.39+.54*cloud+.21*wind)
            ash=sat(.26+.39*wind+.18*fleck+.31*cloud)
            if bed:
                # Powder outside the fire line, cracked clinker closer in.
                radius=np.hypot((x-.5)*2.93,(y-.5)*2.76)
                hot=sat(1.45-radius+.22*wind+.094*cloud)
                ash=sat(.92-.83*hot+.24*wind+.14*grit)
                charred=np.ones_like(hot)
                openSeam=sat(.72+.39*cloud+.15*wind)
                fibres=.55*grit
                strand*=0
            else:
                # The top split is newest. The two lower faces have burned
                # away further and retain pale islands between the checks.
                charred=sat([.37,.45,.19][log]+.77*hot+.17*wind+.08*fibres)
                ash=sat((ash-.065*log)*charred)
            # Small ledges of pale ash are broken by dark checks. Deep
            # narrow fissures expose the core through cooler carbon.
            wood=np.array([121.,78.,44.])*(1.+.118*grit+.129*wind+.17*fibres+.084*strand)[:,:,None]
            coal=blend(np.array([41.,35.,31.]),np.array([147.,137.,119.]),ash**1.85)
            coal*=(1.+.14*grit+.106*fleck+.11*fibres-.68*edge+.057*strand)[:,:,None]
            tint=blend(wood,coal,charred)
            ember=(fissure+.17*edge+.058*sat(wind))*hot*openSeam*(1.-.31*ash)
            if bed:
                ember+=hot*sat(.29*wind+.19*cloud+.17*fleck-.12)*(1.-ash)
            elev=(.14*fibres+.066*strand+.055*grit+.071*wind
                  +charred*(.14*ash-.73*edge-.37*fissure+.09*fleck))
        # Bake slopes from the same carbon relief. UV Y increases upwards
        # in the shader. Keep both channels centred on a flat ash patch.
        sy,sx=np.gradient(gaussian_filter(elev,.82))
        n=norm(np.stack([-sx*3.17,-sy*3.17,np.ones_like(sx)],-1))
        area=np.s_[y0:y0+H,x0:x0+W]
        rgb[area]=np.uint8(np.clip(np.dstack((tint,255*sat(gaussian_filter(ember,.63)))),0,255))
        relief[area]=np.uint8(255*sat(n*.5+.5)+.5)
    for j in range(3):
        patch(0,j*448,1024,448,j)
        x0,x1=round(1024*j/3),round(1024*(j+1)/3)
        patch(x0,1728,x1-x0,320,j,end=True)
    patch(0,1344,1024,384,0,bed=True)
    for name,data in [('HearthBark',rgb),('HearthBarkN',relief)]:
        Image.fromarray(np.ascontiguousarray(data[::-1])).save(out/(name+'.png'))


def fuel():
    bark()
    # The supported flats stay at y=0 and the apex at 97 mm across the
    # bearing points; the ends and bark ridges take a broken edge.
    n=38
    a=np.linspace(0,pi,n+1)
    x=np.r_[-.359,-.356,np.linspace(-.351,.351,45),.356,.358]
    for j,p in enumerate(x):
        shape=(np.sin(63*p+8*a)+.71*np.sin(3*a+25*p)+.63*np.cos(5*p+27*a))
        z=.0744*np.cos(a)*(1.-.027*np.abs(shape)*np.sin(a))
        y=.097*np.sin(a)*(1.-.095*np.abs(shape)*np.cos(a)**2)
        # Neither dog nor the log above may be propped up by a splinter.
        end=max(0,(abs(p)-.295)/.064)
        z*=1.-end*end*.045
        y*=1.-end*end*.073
        ring=np.column_stack([p+.0044*shape*end**2,y,z])
        if j:
            u=(x[j-1]+.359)/.717*.96+.02
            v=(p+.359)/.717*.96+.02
            uv=np.array([[(u,t),(u,t+.55/n),(v,t+.55/n),(v,t)] for t in .05+np.arange(n)*.55/n]).reshape(-1,2)
            strip('HearthBark',prev,ring,True,uv,closed=False,flip=True)
            quad('HearthBark',[prev[0],prev[-1],ring[-1],ring[0]],(0,-1,0),
                 [(u,.52),(u,.59),(v,.59),(v,.52)])
        if j in (0,len(x)-1):
            centre=ring.mean(0)
            centre[1]=.032
            # Split end grain closes all the way across the flat.
            for idx in range(n+1):
                pts=np.stack((centre,ring[idx],ring[(idx+1)%(n+1)]))
                normal=norm(np.cross(pts[1]-pts[0],pts[2]-pts[0]))
                if (j==0)==(normal[0]>0):normal=-normal
                face('HearthBark',pts,normal,[.5,.72]+pts[:,[2,1]]*2.48)
        prev=ring
    write('L14')


def ash():
    # The ash bed spreads from the fire line and dies away into the floor.
    # Broken, partly buried pieces read hot at their ends and cool on top.
    rng=np.random.default_rng(525)
    theta=np.linspace(0,tau,85,endpoint=False)
    for ri,r in enumerate([1.0,.88,.68,.44,.21,.025]):
        span=1.+.126*np.sin(3*theta+1.84)+.056*np.cos(7*theta+.71)
        x=.471*r*span*np.cos(theta)
        z=.286+.148*r*span*np.sin(theta)
        h=.219+.021*(1-r*r)+rng.uniform(0,.004,len(x))*r*(1-r)
        ring=np.column_stack((x,h,z))
        if ri:strip('HearthBark',prev,ring,True,flip=True)
        prev=ring
    hub=ring.mean(0)
    for i,a in enumerate(ring):
        v=np.vstack((a,ring[i-1],hub))
        face('HearthBark',v,(0,1,0),v[:,[0,2]])
    for i in range(126):
        x,z=rng.uniform(-.447,.447),rng.uniform(-.142,.163)
        if abs(x)>.093 and abs(z)>.143:continue
        if (x/.442)**2+(z/.189)**2>1.:continue
        r=rng.uniform(.012,.052)
        a=np.arange(9)*tau/9+rng.uniform(0,1)
        uv=np.column_stack((np.cos(a),np.sin(a)))*rng.uniform(.73,1.12,(9,1))
        p=np.array([x,.219,.285+z])
        lo=p+np.column_stack([r*uv[:,0],np.zeros(9),-r*uv[:,1]*.70])
        hi=p+np.column_stack([r*uv[:,0]*.74,r*rng.uniform(.39,.94,9),-r*uv[:,1]*.48])
        cap=p+[0,1.01*r,0]
        centre=rng.uniform((.18,.10),(.85,.48))
        def tex(v):return centre+(v[:,[0,2]]-p[[0,2]])*1.85
        t=np.arange(9)
        j=(t+1)%9
        quads=np.stack([lo[t],lo[j],hi[j],hi[t],],axis=1).reshape(-1,3)
        strip('HearthBark',lo,hi,False,tex(quads))
        for k,l in zip(t,j):
            tri=np.array([hi[k],hi[l],cap])
            face('HearthBark',tri,norm(np.cross(tri[1]-tri[0],tri[2]-tri[0])),tex(tri))



def lining():
    from fireclay import lining_stones
    lining_stones()
    # Smoke throat above the fireback. The lintel returns to the breast,
    # leaving a real open shaft to the smoke chamber against the rear wall.
    for s in [-1,1]:
        billet('stone',s*.981,1.7195,-.104,.398,.401,.076,.004)
        billet('kiln',s*.693,1.985,.413,.185,.638,.427,.003)
    billet('kiln',0,2.117,.571,1.204,.374,.115,.003)
    billet('kiln',0,1.932,.167,1.559,.201,.098,.004)
    billet('kiln',0,2.175,.776,1.574,.258,.512,.003)
    # Return the jamb to the same depth as the intrados. The rear arris
    # of the return shares its spring exactly with the first firebrick.
    # Without this continuation the ends of the vault project into space.
    for s in [-1,1]:
        def course(y):
            return np.array([(s*x,y,z) for x,z in [(.782,-.153),(.7605,.183),(.795,.183),(.795,-.139)]])
        a,b=course(.22),course(1.519)
        for j in [0,1,2,3]:
            k=(j+1)%4
            q=[a[j],b[j],b[k],a[k]]
            normal=norm(np.cross(b[j]-a[j],a[k]-a[j]))*(-s)
            quad('stone',q,normal)
        face('stone',a,(0,-1,0),a[:,[0,2]])
        face('stone',b,(0,1,0),b[:,[0,2]])
    # Seventeen dressed voussoirs, each sharing an eased silhouette with
    # its neighbours. Quoins bear on the existing impost at y=1.519.
    divisions=17
    def point(t,r,z):
        x=.782*((1-r)*sin(t*pi*.5)+r*t)
        y=(1-r)*(1.519+.284*cos(t*pi*.5))+r*2.04
        return np.array([x,y,z])
    for j in range(divisions):
        a=j*2/divisions-1
        b=(j+1)*2/divisions-1
        z=-.157-(.012 if j==8 else 0)
        def outline(margin,z,r):
            lo,hi=a+margin,b-margin
            t=np.linspace(lo,hi,7)
            return np.array([point(k,r,z) for k in t]+[point(hi,1-r,z),point(lo,1-r,z)])
        front=outline(.003,z,.013)
        lip=outline(0,z+.004,0)
        back=outline(0,.183,0)
        back[:,0]*=.7605/.782
        strip('stone',front,lip,False)
        strip('stone',lip,back,False)
        # Join the concave lower arris to a straight head joint.
        for facepts,sgn in [(front,-1),(back,1)]:
            for i in range(6):
                def cap(j):return facepts[-1]+j*(facepts[-2]-facepts[-1])/6
                q=np.array([facepts[i],facepts[i+1],cap(i+1),cap(i)])
                quad('stone',q,(0,0,sgn),q[:,:2])

def fireback():
    for i,(_,p,n,u,f) in enumerate(read('L15')):
        # Retain the relief of flames and shield cast into this solid.
        # The outer scrolls on the old plate were separate loose loops.
        if i in {0,1,16,17}:continue
        pieces.append(('HearthCast',p,n,u,f))
    write('L15')

def eye(x,y,z,width=.016):
    # Closed, forge-welded eye. Its inner crown sits on the hook.
    a=np.arange(16)*tau/16
    for t in np.linspace(0,tau,49):
        p=np.column_stack([x+(width+.004*np.cos(a))*cos(t),
                y+(.016+.004*np.cos(a))*sin(t),z+.0047*np.sin(a)])
        if t:strip('iron',prev,p,True,flip=True)
        prev=p


def tongs():
    from scipy.interpolate import PchipInterpolator
    # Two handed jaws lap each other at the pivot, on opposite sides
    # of a single pin. Each terminates in a hammered, widened nib.
    for s in [-1,1]:
        y=np.array([0.,.003,.012,.027,.045,.064,.182,.302,.343,.356,.366,.385,.423,.531,.563,.601,.613,.621])
        x=np.array([.017,.017,.02,.026,.032,.032,.018,.012,.007,0,-.007,-.017,-.032,-.051,-.047,-.026,-.013,0])
        p=PchipInterpolator(y,x)
        heights=np.unique(np.r_[y,np.arange(.007,.62,.007)])
        heights=heights[np.r_[True,np.diff(heights)>.0003]]
        # The moving grip ends short of the hanging collar. Only the
        # opposite arm carries the eye, leaving the two handles free.
        if s==1:heights=heights[heights<=.602]
        shank=np.column_stack([-.007+s*p(heights),heights,-s*(.0054*np.exp(-((heights-.356)/.04)**2)+
                                                              .0048*np.exp(-((heights-.621)/.018)**2))])
        width=np.interp(heights,[0,.003,.012,.027,.045,.336,.352,.363,.383,.486,.561,.621],
                        [.006,.011,.011,.011,.008,.009,.019,.015,.011,.011,.01,.009])
        depth=np.interp(heights,[0,.003,.012,.028,.045,.302,.486,.551,.621],[.012,.022,.031,.025,.012,.01,.013,.013,.009])
        width*=1+.28*np.exp(-((heights-.506)/.056)**2)
        rail(shank,width,depth,.0026,ref=(0,0,1))
        if s==1:
            tip=shank[-1]
            turned(*tip,[(-.004,.005),(0,.007),(.003,.007),(.005,.005),(.006,.003)])
    # Lap joint, washers on both sides of the arms and a through-rivet.
    turned(-.007,.356,0,[(-.014,.005),(.014,.005)],count=28,front=True)
    for s in [-1,1]:
        turned(-.007,.356,s*.012,[(-.0017,.010),(-.001,.013),(.001,.013),(.0018,.010)],count=32,front=True)
    rivet(-.007,.356,-.0137,.0075)
    turned(-.007,.610,0,[(0,.011),(.003,.013),(.007,.011),(.01,.008),(.014,.006)],count=28)
    eye(-.007,.638,0,.018)
    mark_iron(0,65)
    write('L08')


def shovel():
    # Develop a single curled steel sheet, with a gently bowed lip and
    # returns down both sides, and close the edge around all four sides.
    u=np.r_[-1,-.981,-.947,-.899,np.linspace(-.82,.82,35),.899,.947,.981,1]
    x=np.interp(u,[-1,-.981,-.947,-.899,.899,.947,.981,1],[-1,-.987,-.964,-.918,.918,.964,.987,1])
    v=np.r_[0.,.009,.02,np.linspace(.065,.88,17),.92,.945,.975,.988,1.]
    rims=[]
    for t in v:
        w=.086-.025*t*t+.003*sin(pi*t)
        y=.163*t-.024*(np.abs(u)**3)*t*t+.012*(np.abs(u)**4)*(1.-t)
        y+=.00085*np.exp(-((u+.47)/.068)**2)*np.exp(-t/.053)
        z=.023-(.032+.012*t)*np.abs(u)**11-.014*(1.-t)**3-.007*u*u
        mid=np.column_stack([w*x,y,z])
        tangent=norm(np.gradient(mid,axis=0))
        d=(.00072+.00085*min(1,t/.023))*norm(np.cross(tangent,[0,1,0]))
        front,back=mid-d,mid+d
        if t:
            strip('iron',last[0],front,True,closed=False,flip=True)
            strip('iron',last[1],back,True,closed=False)
        last=(front,back)
        rims.append(last)
    for i in [0,-1]:
        strip('iron',*rims[i],True,closed=False,flip=(i==-1))
        side=np.array(rims)[:,:,i,:]
        strip('iron',side[:,0],side[:,1],True,closed=False,flip=(i==0))
    stem=[(.103,.019,.005,.005),(.121,.018,.031,.009),(.14,.016,.051,.011),
          (.148,.015,.052,.011),(.155,.014,.046,.011),(.169,.010,.026,.014),
          (.181,.005,.019,.017),(.193,.003,.016,.016)]
    stem.extend((h,.002,.013,.013) for h in np.linspace(.208,.449,32))
    neck=np.array([(0,h,z) for h,z,_,_ in stem])
    rail(neck,*np.array(stem).T[2:],.002,ref=(0,0,1),
         twist=lambda t:pi*np.clip((t-.51)/.37,0,1))
    turned(0,.445,.002,[(0,.008),(.004,.011),(.01,.011),(.013,.008),
           (.022,.0078),(.055,.010),(.092,.011),(.128,.009),
           (.137,.008),(.144,.008),(.147,.010),(.154,.009),(.157,.006)],count=32)
    for x in [-.015,.015]:rivet(x,.145,.011,.005)
    for y in [.186,.457,.579]:
        turned(0,y,.002,[(0,.009),(.002,.0115),(.004,.012),(.006,.011),(.009,.009)])
    neck=[(0,.588,.002),(.0003,.6,.002),(.0018,.628,-.001),(.003,.650,-.003),(.003,.665,-.004)]
    rail(neck,[.016,.014,.012,.012,.008],[.016,.014,.012,.012,.008],rounds=20,ref=(0,0,1))
    turned(.003,.640,-.003,[(0,.006),(.002,.008),(.006,.008),(.008,.006),(.016,.006),(.02,.005)],count=24)
    eye(.003,.680,-.004)
    mark_iron(0,64)
    write('L09')


def check_hooks():
    """Check the upper inner arc of each eye on the top of its own prong.
    Requires the current layout, including its two-degree hanging pitch.
    """
    import json
    from seat import item, mesh, local, envelopes
    plan=json.loads((out/'layout.json').read_text('utf-8'))
    hook=item(plan,'L13')
    for k in ['L08','L09']:
        a=item(plan,k)
        v=local(a,hook)
        t=mesh(k)[1]
        keep=(v[t][:,:,1]>.05).all(1)
        _,_,g=envelopes(a,hook,.043,.082,220,load=(v,t[keep]))
        delta=np.min(g)*1000
        assert -.5<=delta<=.5, (k,delta)
        print(f'{k} eye to L13 prong: {delta:.3f} mm')

def main():
    from fireclay import bake_clay
    bake_clay()
    from hoodcarve import cut_hood
    cut_hood(billet)
    inlay()
    masonry()
    dogs()
    fence()
    rack()
    tongs()
    shovel()
    fuel()
    fireback()
    flame()

if __name__=='__main__':
    import sys
    if '--check' in sys.argv:check_hooks()
    else:main()
