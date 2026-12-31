"""Shared R01 carved capitals in the AtticBase frame. Metres, front at -Z.
The leaf basket, scroll faces, astragals and abacus are ONE continuous shell.
Only the drum behind the ribs is buried in the springing. No stacked collars,
detached leaf skins, end caps on the scrolls, or hidden open ends.
"""
import numpy as np
from scipy.spatial import Delaunay
from scipy.interpolate import PchipInterpolator
from shell import pieces
from models import norm

def _sat(a):
    a = np.clip(a, 0., 1.)
    return a*a*(3.-2.*a)

def _bump(d):
    return np.exp(-d*d)

def _bell(t,h):
    """Relief-carved acanthus, a folded central keel and the two turned ears.
    The spiral is carved across the surface of the bell in its development.
    The eye and lip share the very same stone as the moulding above.
    """
    a=abs(t)
    # Projection on an arc of the bell. Preserve a full front face so the
    # scrolls read as paired lobes as seen from below, not applied ropes.
    radial=PchipInterpolator([5.444,5.50,5.57,5.66,5.74,5.795,5.816],
                           [.229,.231,.249,.285,.316,.346,.367])(h)
    body=radial+.022*_sat((h-5.49)/.16)*_sat((5.815-h)/.09)*_bump((a-.68)/.44)
    contour=0.
    # A staggered pair on each shoulder, with a wider central tongue. The
    # lobe edge falls away at each notch. Flutes spread from the springing.
    for centre,offset,span,half,lift in [
            (1.58,.032,.274,.249,.046),(1.204,.016,.226,.272,.056),
            (.83,.003,.159,.244,.038),(.445,.009,.151,.24,.041),
            (0.,0.,.326,.278,.086)]:
        u=(h-5.444-offset)/span
        A=np.clip(u,0.,1.)
        width=half*(.49+.59*np.sin(np.pi*.85*A)+.084*np.sin(5*np.pi*A))
        dx=(a-centre)/width
        v=A+.23*abs(dx)**2
        edge=_sat((1.-abs(dx))/.33)*_sat((1.03-v)/.14)
        rise=_sat(u/.77)*(.40+.60*_sat((u-.47)/.41))
        pad=.31*_sat(u/.43)*_sat((1.-u)/.27)
        mass=(rise+pad)*edge
        flute=.86+.18*_bump(dx/.134)-.13*_bump((abs(dx)-.22)/.134)
        flute+=.16*_bump((abs(dx)-.56)/.22)
        flute+=.09*np.cos(6.*np.pi*(u-.19*abs(dx)))*_sat(abs(dx)*2)
        contour=np.maximum(contour,lift*mass*flute)
    # Clockwise from the root of the right ear, mirrored about the centre.
    x=.335*(a-.704)
    y=h-5.689
    radius=np.hypot(x,y)
    phi=np.arctan2(x,y)
    D=0.
    for theta in [phi,phi+2*np.pi]:
        q=np.clip((theta+2.21)/8.34,0.,1.)
        r=.026+.132*(1-q)**1.41
        w=.018+.013*(1-q)
        b=(radius-r)/w
        gain=_sat((theta+2.21)/.53)*_sat((6.18-theta)/.72)
        shoulder=.034*_bump(b/1.32)+.020*_bump((b+.07)/.71)
        lip=.0085*_bump((b-.56)/.28)+.006*_bump((b+.72)/.27)
        D=np.maximum(D,(shoulder+lip)*gain)
    D+=.034*_bump(radius/.028)+.018*_bump(radius/.015)
    D+=.018*_bump(radius/.118)
    z=np.maximum(contour,D)+np.minimum(contour,D)*.22
    return body+z*_sat((h-5.444)/.027)*_sat((5.816-h)/.057)

def _bell_patch(ring):
    # Finer samples only on the visible deeply carved face. Every sample is
    # in the same (angle, height) chart. The two junctions match the turned
    # stone courses exactly.
    t=np.linspace(-1.84,1.84,139)
    h=np.linspace(5.444,5.816,46)[1:-1]
    T,H=np.meshgrid(t,h)
    keep=(abs(T)<1.12) | (H<5.76)
    samples=[np.c_[T[keep],H[keep]]]
    for y in [5.444,5.816]:
        samples.append(np.c_[ring,0.*ring+y])
    rear=ring[abs(ring)>1.855]
    for y in np.linspace(5.444,5.816,9)[1:-1]:
        samples.append(np.c_[rear,0.*rear+y])
    uv=np.unique(np.vstack(samples),axis=0)
    tri=Delaunay(uv*[.3,1.]).simplices[:,::-1]
    t,h=uv.T
    # Sculpting chisel radius of about 4 mm at the lip rolls off the tips
    # without changing the ring profile where the carving dies out.
    r=(_bell(t,h)*4.+_bell(t-.012,h)+_bell(t+.012,h)
       +_bell(t,h-.004)+_bell(t,h+.004))/8
    r=np.where((h==5.444)|(h==5.816),_bell(t,h),r)
    return np.c_[np.sin(t)*r,h,-np.cos(t)*r],tri,uv*[.31,1.]

def _seat(theta,h,r):
    # A softly squared impost with a recessed eight-point blossom. Reproduce
    # the original device on the exposed face without a pierced star prism.
    x=np.sin(theta)
    z=-np.cos(theta)
    exponent=2.+.16*_sat((h-5.817)/.058)*_sat((6.31-h)/.17)
    rr=r/np.power(abs(x)**exponent+abs(z)**exponent,1./exponent)
    d=np.hypot(theta*.39,h-5.959)
    a=np.arctan2(h-5.959,theta*.39)
    flower=.058+.007*np.cos(4*a)+.013*np.cos(8*a)
    rr-=.004*_sat((flower+.009-d)/.013)
    rr+=.021*_sat((flower-d)/.027)*(.76+.24*np.cos(8*a)*_sat((d-.009)/.021))
    rr+=.007*_bump(d/.012)
    return np.stack([x*rr,h+0*x,z*rr],-1)

def _badge(ring,profile):
    # Cut the rosette into the front of the fascia. Extra angular samples
    # stay within 10 cm of the flower. Match both surrounding beds exactly.
    t=np.linspace(-.237,.237,37)
    plane=[]
    for i,(h,r) in enumerate(profile):
        if i in (0,len(profile)-1):
            u=ring
        elif i%6==1:
            u=np.r_[ring[abs(ring)>.28],t]
        else:
            u=t
        plane.append(np.c_[u,0*u+h,0*u+r])
    a=np.vstack(plane)
    tri=Delaunay(a[:,:2]*[.39,1.]).simplices[:,::-1]
    return _seat(*a.T),tri,a[:,:2]*[.31,1.]

def _turn(ring,profile):
    t,h=np.meshgrid(ring,[p[0] for p in profile])
    r=np.array([p[1] for p in profile])[:,None]
    p=_seat(t,h,r)
    k=t.shape[1]
    f=np.arange(t.size).reshape(t.shape)[:-1,:-1].reshape(-1,1)
    tri=np.vstack((f+[0,k,1],f+[1,k,k+1]))
    # Use the developed section on the astragals and below the lip.
    # Projecting just height would collapse the horizontal fillet UVs.
    steps=np.linalg.norm(np.diff(profile,axis=0),axis=1)
    length=np.r_[0.,np.cumsum(steps)]
    v=profile[0][0]+length*(profile[-1][0]-profile[0][0])/length[-1]
    return p.reshape(-1,3),tri,np.c_[t.ravel()*.31,np.repeat(v,k)]

def _plug(ring,h,r,top):
    v=_seat(ring,h,r)
    i=np.arange(len(v)-1)
    f=np.stack([i,i+1,np.full_like(i,len(v))],1)
    v=np.vstack([v,[0,h,0]])
    return v,f[:,::-1] if top else f,v[:,[0,2]]

def _emit(parts):
    # Weld the coursing and the angle seam in position space, including
    # normals. UV islands split in the invisible wall return only.
    indices=[];pos=[];tex=[];count=0
    for v,f,uv in parts:
        indices.append(f+count);pos.append(v);tex.append(uv);count+=len(v)
    v=np.vstack(pos)
    uv=np.vstack(tex)
    tri=np.vstack(indices)
    _,weld=np.unique(v.round(7),axis=0,return_inverse=True)
    face=weld[tri]
    edges=np.stack((face,np.roll(face,-1,axis=1)),axis=-1).reshape(-1,2)
    _,uses=np.unique(np.sort(edges,axis=-1),axis=0,return_counts=True)
    assert np.all(uses==2) and len(np.unique(edges,axis=0))==len(edges)
    p=v[tri]
    normals=norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]))
    acc=np.zeros_like(v)
    for i in range(3):
        e0=norm(p[:,(i+1)%3]-p[:,i])
        e1=norm(p[:,(i+2)%3]-p[:,i])
        w=np.arccos(np.clip((e0*e1).sum(1),-1.,1.))
        np.add.at(acc,weld[tri[:,i]],normals*w[:,None])
    ns=norm(acc[weld])
    assert (np.linalg.norm(ns,axis=1)>.99).all()
    assert np.all(np.sum(normals*ns[tri].mean(1),axis=1)>0.)
    # Keep the developed grain through the scrolls at grazing incidence.
    pieces.append(('limestone',v,ns,uv+[32.,0.],tri))

def crown():
    # A full visible half and each return have ~1 mm silhouette tolerance.
    half=np.r_[np.linspace(0,1.925,24),np.linspace(2.10,np.pi,8)]
    ring=np.r_[-half[:0:-1],half]
    neck=[(5.153,.248),(5.153,.259),(5.155,.264),(5.160,.267),
          (5.17,.267),(5.176,.265),(5.182,.259),(5.187,.254),
          (5.203,.254),(5.206,.259),(5.21,.262),(5.23,.262),
          (5.236,.259),(5.24,.25),(5.25,.243),(5.264,.241),
          (5.289,.247),(5.305,.256),(5.319,.263),(5.334,.265),
          (5.348,.264),(5.364,.257),(5.381,.245),(5.395,.237),
          (5.403,.237),(5.409,.245),(5.414,.247),(5.429,.247),
          (5.437,.244),(5.441,.237),(5.444,.229)]
    abacus=[(5.816,.367),(5.826,.377),(5.839,.391),(5.849,.396),
          (5.861,.397),(5.868,.395),(5.873,.39)]
    band=[(5.873,.39)]+[(h,.39) for h in np.linspace(5.88,6.038,25)]+[(6.045,.39)]
    top=[(6.045,.39),(6.051,.399),(6.061,.413),(6.073,.417),(6.118,.417),(6.129,.413),
          (6.142,.397),(6.144,.383),(6.146,.368),(6.156,.364),
          (6.175,.36),(6.207,.341),(6.263,.306),(6.309,.274),
          (6.362,.25),(6.415,.212),(6.486,.168)]
    _emit([_plug(ring,5.153,.248,False),_turn(ring,neck),
           _bell_patch(ring),_turn(ring,abacus),_badge(ring,band),
           _turn(ring,top),_plug(ring,6.486,.168,True)])

