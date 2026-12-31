"""F01 and D07. Velvet side and foot hangings, drafted in the bed's own frame.
The lining, selvages and bands are one tailored skin, never an overlaid copy.
Cloth stations record the cut at the tabs, gravity line, belt and heavy hem.
"""
import numpy as np
from math import pi, tau
from scipy.interpolate import PchipInterpolator, CubicSpline
from models import norm,write_mesh


def _grid(parts,q,m,uv=None,flip=False,loop=False):
    q=np.asarray(q,dtype=float)
    r,c=q.shape[:2]
    dx=np.gradient(q,axis=1);dy=np.gradient(q,axis=0)
    if loop:dx[:,0]=dx[:,-1]=q[:,1]-q[:,-2]
    nn=norm(np.cross(dx,dy))
    ii=np.arange(r*c).reshape(r,c)[:-1,:-1].ravel()[:,None]
    tri=np.vstack([ii+[0,1,c],ii+[1,c+1,c]])
    if uv is None:
        w=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=1),axis=2).mean(0))]
        h=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=2).mean(1))]
        uv=np.stack(np.meshgrid(w,h),-1)
    if flip:nn=-nn;tri=tri[:,::-1]
    pos=q.reshape(-1,3);nn=nn.reshape(-1,3);uv=uv.reshape(-1,2)
    if isinstance(m,str):parts.append((m,pos,nn,uv,tri))
    else:
        values=np.tile(np.broadcast_to(m,(r-1,c-1)).reshape(-1),2)
        for k in np.unique(values):
            ids,local=np.unique(tri[values==k],return_inverse=True)
            parts.append((str(k),pos[ids],nn[ids],uv[ids],local.reshape(-1,3)))


def _path(parts,ctrl,r,m='wine'):
    # Tightly laid cord, ends enter the bronze socket and braid knots.
    p=np.array(ctrl)
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    curve=CubicSpline(u,p,bc_type='natural')
    k=np.linspace(0,u[-1],len(p)*6)
    c=curve(k)
    axis=norm(curve(k,1))
    # Parallel transport avoids a quarter-turn where the knot changes direction.
    a=np.empty_like(c)
    v=np.eye(3)[np.argmin(abs(axis[0]))]
    for i,e in enumerate(axis):
        v=v-e*np.dot(e,v)
        a[i]=v=v/np.linalg.norm(v)
    b=np.cross(axis,a)
    t=np.linspace(0,tau,11)[None,:,None]
    q=c[:,None,:]+r*(a[:,None,:]*np.cos(t)+b[:,None,:]*np.sin(t))
    _grid(parts,q,m,loop=True)


def _drop(parts,x,h,z,scale):
    from passement import knot
    knot(parts,x,h,z,.11*scale,dense=True)


def _braid(parts,side,h,centre,w,d,depth):
    # Rolled lips on a broad textile tie. The inner and outer faces turn
    # continuously around the compressed bundle, with a slight bias in the weave.
    t=np.linspace(0,tau,73)
    half=.5*w
    row=[]
    for lift,pad in [(-.027,-.0015),(-.029,.001),(-.028,.003),(-.025,.004),(-.023,.003),(-.021,.002),
                     (-.016,.002),(-.014,.002),(-.012,.002),(.011,.002),(.013,.002),(.015,.002),
                     (.021,.002),(.023,.003),(.025,.004),(.028,.003),(.029,.001),(.027,-.0015),(-.027,-.0015)]:
        x=centre+(half+.005+pad)*np.cos(t)
        z=d+(depth+.004+pad)*np.sin(t)*(1+.31*np.cos(t)**2)
        y=h+lift+.007*np.cos(t)-.006*np.sin(t)
        row.append(np.stack([x,y,z],1))
    _grid(parts,row,np.array(['wine','silk','silk','silk','wine','wine','silk','velvet','velvet',
                               'velvet','silk','wine','wine','silk','silk','silk','wine','wine'])[:,None],flip=True,loop=True)
    # A small round knot on the outer face carries a pair of unequal pendent ends.
    cz=d+depth+.005
    for i in (-1,1):
        _path(parts,[(centre+i*.017,h+.019,cz-.003),(centre+i*.014,h+.006,cz+.011),
                     (centre-i*.009,h-.012,cz+.013),(centre-i*.009,h-.026,cz-.002)],.008)
        length=.151+.027*i if side else .129+.022*i
        endx=centre+.037*i
        _path(parts,[(centre+i*.006,h-.012,cz+.006),(centre+i*.029,h-.048,cz+.016),
                     (endx,h-.099,cz+.021),(endx,h-length,cz+.027)],.0047,'silk')
        _drop(parts,endx,h-length+.003,cz+.027,1.14 if side else 1.)


def _tabs(parts,side,q):
    # Velvet tabs folded over the actual round timber rod. Each tab is a
    # strip, not a metallic peg touching the peaks of the heading.
    rad=.012 if side else .016
    height=2.772 if side else 2.777
    depth=1.131 if side else 1.423
    n=10 if side else 6
    for j in range(n):
        idx=int(round((j+.5)*(len(q)-1)/n))
        x,y,z=q[idx]
        y-=.009
        z-=.0004
        curve=[(y,z+.0007)]
        for t in np.linspace(-.40,pi+.40,14):
            curve.append((height-.00087+(rad+.0018)*np.sin(t),depth+(rad+.0018)*np.cos(t)))
        curve.append((y,z-.0007))
        v=[]
        # Closed thickness across the strap, tucked ends stitched into the header.
        hwidth=.012 if side else .009
        for (h,d),(dh,dd) in zip(curve,np.gradient(curve,axis=0)):
            length=np.hypot(dh,dd)
            section=[(-1.,0),(-.95,-.0009),(.95,-.0009),(1.,0),
                     (.95,.0009),(-.95,.0009),(-1.,0)]
            v.append([[x+f*hwidth,h+pad*dd/length,d-pad*dh/length] for f,pad in section])
        _grid(parts,v,'wine',loop=True)


def _drape(side=True):
    parts=[]
    # Hanger positions, slung folds beneath the tabs, crushed band, lower skirt.
    # Cross-sections are deliberately not a repeated analytic waveform.
    if side:
        belt=1.49
        spec=np.array([
         [.033,.023,.984,1.222,.051],
         [.101,.020,.969,1.221,.049],
         [.285,.018,.941,1.218,.046],
         [.553,.015,.913,1.215,.044],
         [.775,.015,.902,1.213,.041],
         [1.040,.058,.774,1.202,.044],
         [1.305,.107,.481,1.199,.039],
         [1.419,.128,.327,1.199,.036],
         [1.462,.133,.263,1.199,.030],
         [1.519,.133,.263,1.199,.030],
         [1.604,.123,.349,1.194,.037],
         [1.849,.075,.652,1.193,.048],
         [2.225,.027,.886,1.183,.045],
         [2.555,.011,1.017,1.145,.031],
         [2.731,0.,1.061,1.131,.018]])
        density=93;sub=74
    else:
        belt=1.168
        spec=np.array([
         [.036,.774,.361,1.420,.034],
         [.407,.776,.351,1.418,.035],
         [.794,.803,.312,1.419,.035],
         [1.025,.848,.212,1.424,.033],
         [1.106,.867,.173,1.427,.029],
         [1.137,.873,.148,1.427,.026],
         [1.198,.873,.148,1.427,.026],
         [1.280,.863,.183,1.424,.030],
         [1.696,.789,.314,1.418,.036],
         [2.231,.751,.393,1.415,.034],
         [2.570,.738,.422,1.415,.026],
         [2.728,.738,.423,1.414,.012]])
        density=69;sub=68
    lo,hi=spec[0,0],spec[-1,0]
    # Edge knots and depth come from the same cut as the faces. Separate
    # material IDs on the same topology give the gold braid a true return.
    knots=np.linspace(0,1,density)
    levels=np.r_[lo,lo+.004,lo+.012,lo+.016,lo+.034,np.linspace(lo+.049,hi-.026,sub),hi-.016,hi-.005,hi]
    # The belt follows a slight diagonal. Keep the first expanding tuck on
    # each side beyond its rolled edge, with dedicated transverse cuts.
    levels=np.sort(np.r_[levels[abs(levels-belt)>.096],
                         belt+np.array([-.086,-.064,-.047,-.038,-.025,0,.025,.038,.047,.064,.086])])
    u,h=np.meshgrid(knots,levels)
    ctr,width,d,dep=PchipInterpolator(spec[:,0],spec[:,1:])(h).transpose(2,0,1)
    lim=lambda f:np.clip(f,0,1)
    jacket=lim((abs(h-belt)-.043)/.048)
    bind=PchipInterpolator(spec[:,0],spec[:,1:])(belt)
    ctr,width,d,dep=[v* (1-jacket)+jacket*t for t,v in zip([ctr,width,d,dep],bind)]
    top=lim((h-(hi-.224))/.224)
    release=lim((belt-h-.074)/(belt-lo-.074))
    low=lim((lo+.42-h)/.42)**1.38
    # Uneven tucks, nested half-folds and a little longitudinal drift.
    if side:
        crease=[0,.041,.083,.157,.192,.23,.267,.344,.417,.451,.481,.529,.606,.659,.702,.785,.826,.846,.874,.942,1.]
        depth=[-.11,.62,-.75,1.,-.21,.23,-.64,.79,-.95,-.27,-.42,.84,-.8,.53,.78,-.84,.07,-.18,.57,-.83,.15]
    else:
        crease=[0,.08,.157,.281,.34,.427,.48,.576,.667,.709,.792,.885,.957,1.]
        depth=[-.23,.83,-.78,.89,.19,-.35,-.62,.92,-.93,-.38,.64,-.67,.78,.06]
    q=u+(u-u*u)*(.126*release-.114*top+.048*np.exp(-((h-belt+.48)/.25)**2)*(2*u-1))
    folds=PchipInterpolator(crease,depth)(q)
    # The narrow waist fits the belt's inner ellipse. At release, the
    # external edges recover less slowly than the heavier middle pleats.
    clamp=lim((abs(h-belt)-.041)/.101)
    mid=2*u-1
    folds*=(1.-clamp)*np.sqrt(np.maximum(.07,1-mid**2))+clamp
    folds+=clamp*(1-top)*(.156*np.exp(-((q-.377)/.066)**2)-.214*np.exp(-((q-.281)/.073)**2))
    # Cut two genuine revers at the selvedges. Each free end rolls more
    # than 180 degrees and returns behind the face. The folds open out at
    # ankle height, pinch flat under the belt and narrow again at the tabs.
    free=1.-np.exp(-((abs(h-belt).clip(.031)-.031)/.23)**2)
    fullness=(.55+.45*free)*(1-.48*top)
    R=(.011 if side else .008)+(.021 if side else .015)*free*(1-.57*top)
    drop=(.014 if side else .010)+(.022 if side else .016)*free*(1-.55*top)
    drop*=1.-.32*top
    transition=lim((np.minimum(u,1-u)-.014)/(.058 if side else .078))
    transition=transition**2*(3-2*transition)
    folds*=.88+.10*free
    # Compress the waist and keep the first tuck in front of the return.
    # Gravity relaxes the open fold below each pocket. A changing bias
    # prevents the grazing silhouette from reading as a straight ruler.
    ease=free*(1.-top)
    layer=drop*(1.+.075*mid+.11*ease*np.sin(h*7+mid*2))
    d+=ease*(.009*np.sin(h*5.25+mid*2)+.004*np.sin(h*9.1+mid*4))
    z=d+dep*folds*transition+layer*(1.-transition)
    x=ctr+(width-2*R)*(u-.5)
    # Individual pockets at the rail and a bias pull toward the hook.
    ntabs=10 if side else 6
    x-=.002*top*np.sin(ntabs*pi*2*u)
    x+=.013*(1-u)*np.exp(-((h-belt)/.26)**2)*clamp*(1 if not side else -.7)
    y=h+low*(.022*mid*mid-.013*mid+.017*folds*transition-.012*np.exp(-((u-.25)/.14)**2))
    y-=top*(.006+.009*np.cos(ntabs*pi*u)**2)
    # Give compacted folds a finite bend radius before forming the lining.
    from scipy.ndimage import gaussian_filter1d
    z=gaussian_filter1d(z,1.35,axis=1,mode='nearest')
    panel=np.stack([x,y,z],2)
    def turn(s):
        j=0 if s<0 else -1
        a=np.array([.19,.40,.62,.83,1.04,1.21,1.33,1.49,1.73,1.97,2.23,2.52,2.82,3.10,3.34,3.54])
        a=a[None,:]
        # Keep the thickness of the small turn at the belt inside the braid.
        rx=R[:,j,None]*(1+.09*ease[:,j,None]*np.sin(6*h[:,j,None]+s))
        rz=layer[:,j,None]*(.71+.29*free[:,j,None])
        xx=x[:,j,None]+s*rx*np.sin(a)
        yy=y[:,j,None]+.005*low[:,j,None]*(1.-np.cos(a))
        zz=z[:,j,None]-rz*(1.-np.cos(a))
        return np.stack([xx,yy,zz],2)
    left,right=turn(-1),turn(1)
    q=np.concatenate([left[:,::-1],panel,right],axis=1)
    # Offset across the local section rather than in world depth. Limit the
    # seam allowance in tight bends by the local radius of curvature.
    tangent=norm(np.gradient(q[:,:,[0,2]],axis=1))
    normal=np.stack([-tangent[...,1],0*tangent[...,0],tangent[...,0]],2)
    half=.00155+.00105*free[:,:1]+.0012*low[:,:1]
    allowance=half+np.zeros(q.shape[:2])
    allowance[:,:16]+=.00085*fullness[:,:1]
    allowance[:,-16:]+=.00085*fullness[:,:1]
    allowance[:4]+=[[.0002],[.0016],[.0010],[.0004]]
    turns=np.linalg.norm(np.diff(tangent,axis=1),axis=2)
    clearance=np.linalg.norm(np.diff(q[:,:,[0,2]],axis=1),axis=2)/(turns+1e-7)
    limit=np.minimum(np.c_[clearance[:,0],clearance],np.c_[clearance,clearance[:,-1]])
    allowance=np.minimum(allowance,.46*limit)
    # At the tie, mould the lip into the actual braid section. Round the
    # last 3 mm of compression to retain the individual small tucks.
    dx=(q[:,:,0]-bind[0])/(bind[1]*.5+.0035)
    dz=(q[:,:,2]-bind[2])/((bind[3]+.0025)*(1+.31*dx**2))
    stretch=np.hypot(dx,dz)
    relief=.999-(.0021+.00045*side)*np.hypot(dx/(bind[1]*.5+.0035),dz/(bind[3]+.0025))
    ratio=1.-(1.-jacket[:,0,None])*np.maximum(stretch-relief,0)/np.maximum(.1,stretch)
    for i,c in [(0,bind[0]),(2,bind[2])]:
        q[:,:,i]=c+(q[:,:,i]-c)*ratio
    f=q+normal*allowance[:,:,None]
    r=q-normal*allowance[:,:,None]
    # Map embroidery by developed distance, including both rolled lips.
    arc=np.linalg.norm(np.diff(q,axis=1),axis=2).mean(0)
    tile=np.stack(np.meshgrid(np.r_[0,arc.cumsum()],levels),-1)*3.21
    cloth=np.full((len(levels)-1,len(arc)),'wine',dtype='<U8')
    for a,b in [(0,1),(3,4),(7,9),(10,11)]:
        cloth[:,a:b]=cloth[:,-b:(-a or None)]='silk'
    cloth[:,4:6]=cloth[:,-6:-4]='velvet'
    cloth[[0,2,-1],:]='silk'
    cloth[1,1:-1]='velvet'
    _grid(parts,f,cloth,tile)
    _grid(parts,r,'velvet',tile,flip=True)
    for edge,flip in [(0,False),(-1,True)]:
        # Rounded, corded lower hem with two lines of stitching.
        c=q[edge]
        off=f[edge]-c
        axis=np.array([0,1 if flip else -1,0])
        turn=np.linspace(pi,0,6)[:,None,None]
        welt=c+np.cos(turn)*off+np.sin(turn)*axis*allowance[edge,:,None]
        _grid(parts,welt,'piping' if flip else 'silk',flip=flip)
        _grid(parts,np.stack([r[:,edge],f[:,edge]]),'piping',flip=not flip)
        # Close each rounded corner clear across the hem cord.
        for j in (0,-1):
            end=welt[:,j]
            k=np.arange(1,len(end)-1)
            t=np.stack([0*k,k,k+1],1)
            out=norm(end[0]-welt[0,1 if j==0 else -2])
            if np.dot(np.cross(end[1]-end[0],end[2]-end[0]),out)<0:
                t=t[:,::-1]
            parts.append(('piping',end,np.tile(out,(len(end),1)),end[:,:2]*3,t))
    _tabs(parts,side,panel[-1])
    _braid(parts,side,belt,*bind)
    return parts


def _move(parts,s,offset):
    return [(m,v*s+offset,n*s,uv,t[:,::-1] if np.prod(s)<0 else t)
            for m,v,n,uv,t in parts]


def side_drapes():
    parts=_move(_drape(),[1,1,1],[0,-.568,-1.05])
    write_mesh('D07',parts)


def front_drapes():
    from holdback import build
    build()
    parts=_drape(False)
    pair=[]
    for sign in [-1,1]:
        from holdback import eye
        half=list(parts)
        eye(half)
        pair.extend(_move(half,[sign,1,-1],[0,0,0]))
    return pair



def face_back(parts,p,facing,lining,thickness=.0045,edge='wine'):
    """Sewn back of a panel already drafted on its face.
    Use the surface's local normal through the turns. The reinforced
    bottom welt and folded vertical allowances continue into the lining.
    """
    q=np.asarray(p)
    n=norm(np.cross(np.gradient(q,axis=1),np.gradient(q,axis=0)))
    flip=np.dot(n.mean((0,1)),facing)<0
    w=np.ones(q.shape[:2])
    w[-1]*=1.30
    w[:,[0,-1]]*=1.14
    back=q+(-1 if not flip else 1)*n*(w*thickness)[...,None]
    _grid(parts,back,lining,flip=not flip)
    for i in (0,-1):
        _grid(parts,np.stack([back[i],q[i]]),edge,flip=(i==-1)!=flip)
        _grid(parts,np.stack([back[:,i],q[:,i]]),edge,flip=(i==0)!=flip)
