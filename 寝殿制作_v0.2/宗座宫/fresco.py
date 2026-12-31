"""R01. A bent plaster bed and a continuous cut stone surround.
Coordinates before wrapping are arc length, elevation and radius, in metres.
The painting shares the arch, jamb and sill vertices. The two lower
corners are mitred on the developed elevation, including the entire return.
"""
import numpy as np
from math import pi
from models import norm, write_mesh

R, W, Y, B, H = 7.278, 2.545, 17.260, 16.882, 1.365
BACK = 7.542
# Profile offsets at each arris. One winding all the way from the plaster
# rebate through the red fillet and corona to the outer limestone return.
MOULD = [(0,R),(.004,7.271),(.010,7.267),(.016,7.266),
         (.027,7.266),(.030,7.263),(.033,7.255),(.040,7.246),
         (.050,7.240),(.062,7.237),(.108,7.237),(.114,7.239),
         (.120,7.244),(.125,7.253),(.127,7.258),(.131,7.260),
         (.143,7.260),(.149,7.263),(.158,7.274),(.163,7.288),
         (.164,7.300),(.164,BACK)]
COUNT=52

def panel(parts,k):
    rotation=k*pi/4
    order=[6,7,3,0,1,2,5,4][k]
    def world(x,y,r):
        t=rotation+np.asarray(x)/R
        return np.column_stack([r*np.sin(t),np.broadcast_to(y,np.shape(t)),r*np.cos(t)])
    def inward(x):
        t=rotation+x/R
        return np.column_stack([-np.sin(t),np.zeros_like(t),-np.cos(t)])
    def strip(m,a,b,rev=False,uv=None,ns=None):
        n=len(a)
        if ns is None:
            ns=norm(np.cross(np.gradient((a+b)*.5,axis=0),b-a))
            if rev:ns=-ns
        if uv is None:
            run=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
            uv=np.column_stack([np.tile(run,2),np.r_[np.zeros(n),np.linalg.norm(b-a,axis=1)]])
        idx=np.arange(n-1)[:,None]
        f=np.vstack([idx+[0,1,n],idx+[1,n+1,n]])
        parts.append((m,np.vstack([a,b]),ns if len(ns)==2*n else np.vstack([ns,ns]),uv,f[:,::-1] if rev else f))
    # Sample equal angles on the arch and equal lengths on the sill.
    # Their shared painted surface interpolates developed arc length.
    bays=np.linspace(-1.,1.,2*COUNT+1)
    t=bays*(pi/2)
    u=np.sin(t)
    elev=Y+H*np.cos(t)
    dx,dy=norm(np.column_stack([H*u,W*np.cos(t)])).T
    def head(d,r):
        x,y=W*u+dx*d,elev+dy*d
        if k!=2:return world(np.r_[-W-d,x,W+d],np.r_[B-d,y,B-d],r)
        # The unpainted bay has no horizontal border. Both springers
        # turn out into the solid shafts, on a common tangent, before
        # meeting the adjacent panels.
        feet=np.linspace(1,0,13)[:-1]
        shift=.126*feet**2
        rise=Y-.205*np.sin(.5*pi*feet)
        rr=r+.106*feet**2
        return world(np.r_[-W-d-shift,x,W+d+shift[::-1]],
                     np.r_[rise,y,rise[::-1]],np.r_[rr,np.full_like(x,r),rr[::-1]])
    def foot(d,r):
        return world((W+d)*bays,B-d,r)
    def mosaic(lo,hi):
        # Stone tesserae partition the green field. The diamonds and ground
        # share edges and normals, not decals or a second floating surface.
        d0,r=lo
        d1,_=hi
        a=foot(*lo);b=foot(*hi)
        s=(d0+d1)/2
        h=(np.arange(COUNT)[:,None]+np.array([.146,.854])).ravel()*2/COUNT-1
        mid=world((W+s)*h,B-s,r)
        n=len(a)
        v=np.vstack((a,b,mid))
        ns=norm(-v*[1,0,1])
        uv=np.column_stack([W*np.r_[bays,bays,h],v[:,1]-B])
        groups={'sage':[],'ochre':[],'cream':[]}
        for tile in range(COUNT):
            j=tile*2
            tl,tc,tr=j,j+1,j+2
            bl,bc,br=j+n,j+n+1,j+n+2
            l=j+2*n
            rt=l+1
            groups['sage'].extend([(tl,tc,l),(tl,l,bl),(bl,l,bc),
                                   (tc,tr,rt),(rt,tr,br),(rt,br,bc)])
            groups['ochre' if tile%2 else 'cream'].extend([(tc,rt,bc),(tc,bc,l)])
        for m,fs in groups.items():
            ids,f=np.unique(np.ravel(fs),return_inverse=True)
            parts.append((m,v[ids],ns[ids],uv[ids],f.reshape(-1,3)))
    if k!=2:
        def atlas(y,sample):
            return np.column_stack([.5+.492*sample,1-.25*(order%4+1)+.003+.244*(y-B)/(Y+H-B)])
        strip('Paint'+str(order//4),foot(0,R),world(W*u,elev,R),True,
              np.vstack([atlas(np.full_like(bays,B),bays),atlas(elev,u)]),inward(W*np.r_[bays,u]))
    for j,(lo,hi) in enumerate(zip(MOULD,MOULD[1:])):
        m='ArtBayRosso' if j==3 else ('cream' if j in (8,9,10) else 'limestone')
        strip(m,head(*lo),head(*hi),True)
        if k!=2:
            if j==9:mosaic(lo,hi)
            else:strip(m,foot(*lo),foot(*hi))
    if k==2:
        # The soffit and the two buried end cuts are solid stone.
        strip('limestone',head(0,BACK),head(0,R),True)
        for sign in (-1,1):
            offsets,rr=np.array(MOULD[:-1]).T
            end=sign*(W+offsets+.126)
            line=world(end,Y-.205,rr+.106)
            back=world(end,Y-.205,BACK+.106)
            # One continuous edge on the back. No T junctions on the caps.
            v=np.vstack((back[0],line,back[-1]))
            j=np.arange(1,len(v)-1)
            f=np.column_stack((j*0,j,j+1))
            if sign<0:f=f[:,::-1]
            parts.append(('limestone',v,np.tile([0.,-1.,0.],(len(v),1)),v[:,::2],f))
        strip('limestone',head(*MOULD[-1]),head(0,BACK),True)
    else:
        strip('limestone',foot(*MOULD[-1]),head(*MOULD[-1])[1:-1])

def build():
    parts=[]
    for k in range(8):
        start=len(parts)
        panel(parts,k)
        # Test all seven painted bays and the open arch over the hearth.
        # The two former HoursShoulder corbels belonged to the retired
        # banner rod, so the surround itself needs a complete return.
        panel_parts=parts[start:]
        verts=np.vstack([v for _,v,_,_,_ in panel_parts])
        offsets=np.cumsum([0]+[len(v) for _,v,_,_,_ in panel_parts])
        idx=np.vstack([p[-1]+n for p,n in zip(panel_parts,offsets)])
        _,weld=np.unique(verts.round(7),axis=0,return_inverse=True)
        tri=weld.ravel()[idx]
        edges=np.stack((tri,np.roll(tri,-1,1)),axis=-1).reshape(-1,2)
        counts=np.unique(np.sort(edges,axis=-1),axis=0,return_counts=True)[1]
        assert np.all(counts==2) and len(np.unique(edges,axis=0))==len(edges), k
        radii=np.linalg.norm(verts[:,::2],axis=1)
        assert np.max(radii)>7.50 and np.min(radii)<R, k
    write_mesh('Stories',parts)
