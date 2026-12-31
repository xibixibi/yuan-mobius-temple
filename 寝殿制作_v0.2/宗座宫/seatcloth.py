"""Upholstery for the reading alcove and writing chair. Y is vertical.
The cushions share their tailoring, but each is cut for a specific seat.
Flat compressed soles, a bulging boxing, a trapped cord and a gathered crown
are joined along the same cuts. No independent rings or capsule meshes.
"""
from math import pi,tau
import numpy as np
from joinery import pieces
from models import norm

CUT={
    # half width, half depth, rear offset, support, top, dye, welt
    'F13':(1.437,.344,6.512,.379,.482,'blue','indigo'),
    'F14':(.286,.274,-.037,.365,.470,'blue','indigo'),
    'F15':(.305,.209,0.,.211,.310,'blue','piping'),
    'F16':(.222,.197,-.024,.367,.455,'velvet','silk')
}

def round_panel(u,v,w,d,r):
    # Corner map preserves straight edges. The centre of a straight section
    # maps isometrically; only the last r metres turn into a quarter seam.
    x=u*w;z=v*d
    hx=np.maximum(0,abs(x)-(w-r))/r
    hz=np.maximum(0,abs(z)-(d-r))/r
    return (x-np.sign(x)*r*hx*(1-np.sqrt(1-.5*hz*hz)),
            z-np.sign(z)*r*hz*(1-np.sqrt(1-.5*hx*hx)))

def pad(key):
    from bedvelvet import _grid
    w,d,pos,h,H,m,t=CUT[key]
    arc=key=='F13'
    phase=int(key[1:])*.93
    def coords(near):
        r=.058/near
        return np.r_[np.linspace(-1,-1+r,7)[:-1],
                     np.linspace(-1+r,1-r,1+2*round((near-.058)/.021)),
                     np.linspace(1-r,1,7)[1:]]
    u,v=np.meshgrid(coords(w),coords(d))
    idx=np.arange(u.size).reshape(u.shape)
    rim=np.r_[idx[0,:-1],idx[:-1,-1],idx[-1,:0:-1],idx[:0:-1,0]]
    def xyz(x,y,z):
        if arc:
            a=x/6.18
            return np.stack([(pos+z)*np.sin(a),y,(pos+z)*np.cos(a)-6.485],axis=-1)
        return np.stack([x,y,z+pos],axis=-1)
    def cut(delta):
        x,z=round_panel(u,v,w+delta,d+delta,.047+.52*delta)
        # The boxing is softened by uneven filling. Hand-packed corner welts
        # draw in a few millimetres on the diagonal instead of making pills.
        x+=u*.0022*np.sin(23*z+phase)*(.53+.47*v)
        z+=v*(.0021*np.sin(17*x+phase)+.0014*np.cos(32*x-3*z+phase))
        return x,z
    x,z=cut(-.033)
    # Each seam feeds a family of angled fan wrinkles on the crown. The
    # deeper, longer crease faces the occupant and short darts run behind.
    low=(x-.011)**2/(.196**2)+(z+.004)**2/(.128**2)
    centre=np.exp(-low) if not arc else np.exp(-((abs(x)-.548)/.28)**2-(z/.198)**2)
    shape=.0043*np.sin(11*x+phase)*np.cos(15*z-1.2)+.0016*np.sin(23*x-8*z+phase)
    height=H+.007-.019*centre+shape-.011*(abs(u)**4+abs(v)**4)
    if arc:
        # Three small compressed pockets are seated at the measured D08
        # contacts; the tucked backs and loose cushions remain in place.
        stamp=np.clip(np.minimum((z-.093)/.04,(.267-z)/.036),0,1)
        width=np.minimum(abs(x),abs(abs(x)-.884))
        stamp*=np.clip((.257-width)/.047,0,1)
        height=height*(1-stamp)+(.482+.00038*np.sin(42*x)*np.sin(18*z))*stamp
    creases=np.zeros_like(x)
    def g(s):return np.exp(-s*s)
    for a,b,c in [(-.75,.21,.52),(-.364,-.135,.47),(.18,.19,.37),(.678,-.224,.63)]:
        q=(u-a-b*(1+v))*(12 if not arc else 22)
        creases+=.0056*(g(q)-.42*g(q+1.4))*g((v+1)/c)
        q=(v+a-.27*b*(1-abs(u)))*10.
        creases+=.0043*(g(q)-.4*g(q-1.18))*g((abs(u)-1)/(.105 if arc else c*.51))
    height-=creases
    # Start with the top and return over the boxing to a compressed sole.
    # The stitch line moves with the stuffing at both curved corners.
    _grid(pieces,xyz(x,height,z),m,np.stack([x*3.1,z*3.1],2),flip=True)
    cap=height.ravel()[rim]
    ripple=np.sin(30*x+17*z+phase)+.41*np.sin(44*x-39*z)
    ripple=ripple.ravel()[rim]
    hdiff=H-h
    layers=[(-.033,1.),(-.020,.954),(-.010,.88),(-.0037,.77),
            (0.,.64),(.0001,.578),(-.0018,.547),(.0004,.531),(.0029,.517),
            (.0036,.486),(.003,.46),(.0001,.446),(-.002,.432),
            (.0006,.378),(.001,.238),(-.0018,.125),(-.007,.060),
            (-.015,.018),(-.027,0.)]
    rows=[];uv=[]
    x0=x.ravel()[rim];z0=z.ravel()[rim]
    ud=np.r_[0,np.cumsum(np.hypot(np.diff(np.r_[x0,x0[0]]),np.diff(np.r_[z0,z0[0]])))]
    for offset,b in layers:
        px,pz=cut(offset)
        xx=px.ravel()[rim];zz=pz.ravel()[rim]
        fraction=(h+hdiff*b+(cap-H)*b**2.83+
                  np.sin(pi*b)*(.0026*ripple-.0034*np.cos(13*zz+phase)))
        row=xyz(xx,fraction,zz)
        rows.append(np.vstack([row,row[0]]))
        uv.append(np.column_stack([ud*3.18,np.r_[fraction,fraction[0]]*3.35]))
    band=np.full((len(layers)-1,1),m,dtype='<U12')
    band[7:12]=t
    _grid(pieces,np.asarray(rows),band,np.asarray(uv),flip=False,loop=True)
    # Support face follows the actual curved board, including its front edge.
    _grid(pieces,xyz(px,np.full_like(px,h),pz),m,np.stack([px*2.93,pz*2.93],2))
